"""The scenario language, its cases, the hash classes and the verdict lookup.

``craft.build.machines.scenario`` is what the harness loop says to the game
and how it reads the answers back, and every piece of it is a pure value:
steps that digest to the same hex on every platform, cases turned through
the eight frames exactly as the lower tier turns a schematic, the hash
arithmetic that says which sites a verdict covers, and the loaders that
read a family fixture as ``proven.py`` reads it. None of it runs the game,
so all of it is held here, and so is what the game itself answered, from
the fixtures the bench vendored: the JVM's own hashes and wire-set orders
at the 272 sites of one execution (``bench.json``'s ``hash_samples``), and
every committed family fixture read by both loaders as it was written and
as the shipped ``proven.py`` holds it. Format 2's steps name items, which
are held here to the item registry, read from the game's own data, and the
scenario digests the fixtures hold are held to come out where they were. A
layout holding block entities and entities, built here as the contents
values write them, is held to digest to what they hold as the game reads
them, and to turn with its layout; which hoppers race in the order the game
ticks block entities is held to the jar's own rules; and a bench file a
session recorded is read as every family fixture is, then held to the
shipped table and refused where a pass shows nothing the machine does.
"""

from __future__ import annotations

import copy
import functools
import hashlib
import itertools
import json
import os
import pickle
import random
import collections.abc
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import block_facts, block_registry, item_registry, iteminfo
from heaton_voxel.craft.build.machines import HopperRun, LampSwitch, proven, rigs
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.layout import layout_digest, layout_text
from heaton_voxel.craft.build.machines.scenario import (
    FACINGS, FRAMES, Case, Delay, Drop, Expect, Grow, Holds, Lying, Press, Pulse, Put,
    Sample, Scenario, SetTime, Snapshot, Step, Still, Unchanged, Use, Wait, WaitUntil,
    Wake)
from heaton_voxel.craft.contents import Contents, Occupant, Stack
from heaton_voxel.craft.errors import IllegalBlock, IllegalItem
from heaton_voxel.craft.geometry import COMPASS, Frame
from heaton_voxel.craft.noise import cell_hash
from heaton_voxel.nbt import (NBTError, TagByte, TagCompound, TagFloat, TagInt,
                              TagIntArray, TagList, TagString)
from heaton_voxel.schem import Schematic
from heaton_voxel.snbt import to_snbt

DV = 5141

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: Where the vendored family fixtures are committed.
MACHINES = os.path.join(ROOT, "fixtures", "machines")


@functools.lru_cache(maxsize=None)
def _committed(path: str) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


def shipped(name: str):
    """``fixtures/machines/<name>`` as committed, parsed afresh from bytes
    this module reads once, so a test may change what it is handed."""
    return json.loads(_committed(os.path.join(MACHINES, name)).decode("utf-8"))


#: The family fixtures committed, by file name: the three phase 1 vendored;
#: ``itemways.json``, HopperRun and its twin, which phase 2 added; and
#: ``motion.json``, the piston rigs, and ``pistons.json``,
#: RetractableBridge and its twin, which phase 3 added; and ``doors.json``,
#: PistonDoor(2, 2) and its twin, and ``sorters.json``, ItemSorter and its
#: twin, which the first machines added; and ``sensors.json``, ObserverTap
#: and its twin, ``lights.json``, SwitchedLights and NightLights and their
#: twins, and ``clocks.json``, RepeaterClock, HopperClock and DaylightClock
#: and their twins, which the core set's lighting and clocks added; and
#: ``entrances.json``, HatchEntrance and HiddenDoor and their twins,
#: ``doors3.json``, PistonDoor3 and its twin, and ``locks.json``,
#: CombinationLock and its twin, which the core set's doors and lock added;
#: and ``smelters.json``, SmelterArray and its twin, ``canes.json``,
#: CaneFarm and its twin, and ``gourds.json``, GourdFarm of pumpkins and of
#: melons and the pumpkin farm's twin, which the core set's smelter and
#: farms added; and ``flyers.json``, FlyingMachine and its twin, and
#: ``displays.json``, SevenSegment and its twin, which the core set's
#: flying machine and display added; and ``jebs.json``, JebDoor and its
#: twin, ``vaults.json``, VaultDoor and its twin, ``paintings.json``,
#: PaintingDoor and its twin, and ``bookkeys.json``, BookKey's lamps and
#: door and the lamps' twin, which the later track's fifth group, the rest
#: of the doors, added; and ``flipflops.json``, TFlipFlop with its lamp and
#: without and the lamp's twin, ``memories.json``, MemoryArray's toggle and
#: latch rows and the latch's twin, ``rams.json``, Ram and its twin, and
#: ``adders.json``, Calculator and its twin, which the later track's sixth
#: group, memory and arithmetic, added; and ``lifts.json``, PistonElevator
#: and its twin, ``doors4.json``, PistonDoor4 and its twin, and
#: ``bolts.json``, PistonBolt and its twin, which the later track's seventh
#: group, elevators, bolts and the big door, added; and ``notes.json``,
#: NoteSequencer and its twin, ``shows.json``, FireworkShow and its twin,
#: and ``bamboos.json``, BambooFarm and its twin, which the later track's
#: eighth group, music, fireworks and bamboo, added; and ``droppers.json``,
#: DropperElevator and its twin, and ``harvesters.json``, PistonHarvester
#: and its twin, which the later track's ninth group, up and across a row,
#: added; and ``stations.json``, CartStation and its twin, and
#: ``halls.json``, TradingHall and its twin, which the later track's tenth
#: group, a cart that comes home and villagers that stay, added; and
#: ``unloads.json``, UnloadStation and its twin, ``stores.json``,
#: StorageHall and its twin, and ``bombers.json``, Bomber and its twin,
#: which the later track's eleventh group, unload, store, and the bomber,
#: added; and ``streams.json``, ItemStream and its twin, and
#: ``bubbles.json``, BubbleLift and its twin, which the later track's
#: twelfth group, streams and bubble lifts, added; and ``elevators.json``,
#: BubbleElevator and its twin, and ``fields.json``, WaterHarvestField and
#: its twin, which the later track's thirteenth group, a water elevator and
#: a field the water harvests, added; and ``cookers.json``, ChickenCooker
#: and its twin, ``pens.json``, CrammingPen and its twin, and
#: ``shears.json``, ShearStation and its twin, which the later track's
#: fourteenth group, chickens, cows and sheep, added; and
#: ``apiaries.json``, HoneyStation and its twin, and ``timbers.json``,
#: TreeFarm and its twin, which the later track's fifteenth group, honey
#: and timber, added; and ``grinders.json``, SpawnerGrinder and its twin,
#: and ``towers.json``, MobTower and its twin, which the later track's
#: sixteenth group, the spawner and the tower, added; and
#: ``ironworks.json``, IronFarm and its twin, and ``portals.json``,
#: PortalGoldFarm and its twin, which the later track's seventeenth group,
#: the iron farm and the portal, added; and ``alus.json``, Alu and its twin,
#: which the later track's eighteenth group, the arithmetic unit, added. The
#: capture fixture the twelfth group's water was read off,
#: ``captured/captures.json``, is none of these: it stands in a directory of
#: its own, and no capture is a verdict.
#: A phase that vendors a family adds it here.
FAMILY_FILES = ("adders.json", "alus.json", "amenities.json", "apiaries.json",
                "bamboos.json", "bench.json", "bolts.json", "bombers.json",
                "bookkeys.json", "bubbles.json", "canes.json", "clocks.json",
                "cookers.json", "displays.json", "doors.json", "doors3.json",
                "doors4.json", "droppers.json", "elevators.json",
                "entrances.json", "fields.json", "flipflops.json",
                "flyers.json", "gourds.json", "grinders.json", "halls.json",
                "harvesters.json", "ironworks.json", "itemways.json",
                "jebs.json", "lifts.json", "lights.json", "locks.json",
                "memories.json", "motion.json", "notes.json", "paintings.json",
                "parts.json", "pens.json", "pistons.json", "portals.json",
                "rams.json", "sensors.json", "shears.json", "shows.json",
                "smelters.json", "sorters.json", "stations.json",
                "stores.json", "streams.json", "timbers.json", "towers.json",
                "unloads.json", "vaults.json")


def shipped_names() -> list:
    """The file name of every committed family fixture, sorted, each of
    :data:`FAMILY_FILES` among them: a family gone fails the test that
    asked, never shortens its loop, since nothing reads a fixture's absence
    as a pass: silence is never approval."""
    names = sorted(name for name in os.listdir(MACHINES) if name.endswith(".json"))
    missing = [name for name in FAMILY_FILES if name not in names]
    if missing:
        raise AssertionError(f"fixtures/machines/ holds no {', '.join(missing)}: a "
                             f"committed family fixture is gone")
    return names


@functools.lru_cache(maxsize=None)
def loaded(name: str) -> tuple:
    """``(read_verdicts(path), read_cases(path))`` of the committed fixture
    ``name``: each loader reading the file once per module. Its verdicts
    are immutable; a test changes no record's ``measures``."""
    path = os.path.join(MACHINES, name)
    return sc.read_verdicts(path), sc.read_cases(path)


LEVER = "minecraft:lever[face=floor,facing=east,powered=false]"
DUST_X = "minecraft:redstone_wire[east=side,north=none,power=0,south=none,west=side]"
DUST_WS = "minecraft:redstone_wire[east=none,north=none,power=0,south=side,west=side]"
DUST_NE = "minecraft:redstone_wire[east=side,north=side,power=0,south=none,west=none]"
REPEATER = "minecraft:repeater[delay=1,facing=west,locked=false,powered=false]"
LAMP = "minecraft:redstone_lamp[lit=false]"

#: ``bench.lamp_line``, the bench's own first self-test
#: (``fixtures/machines/bench.json``): a stone floor under a lever, four
#: dust, a repeater and a lamp.
LAMP_LINE = {(0, 1, 1): LEVER, (1, 1, 1): DUST_X, (2, 1, 1): DUST_X,
             (3, 1, 1): DUST_WS, (3, 1, 2): DUST_NE, (4, 1, 2): REPEATER,
             (5, 1, 2): LAMP}


def lamp_line(repeater=REPEATER) -> Schematic:
    layout = Schematic.new(6, 2, 3, DV)
    for x in range(6):
        for z in range(3):
            layout.set_block(x, 0, z, BlockState("minecraft:stone"))
    for cell, state in LAMP_LINE.items():
        layout.set_block(*cell, BlockState.parse(repeater if state == REPEATER else state))
    return layout


def toggle() -> Scenario:
    """``bench.lamp_line``'s scenario, as ``tools/probe_machines.py``'s
    ``toggle`` writes it for the bench."""
    return Scenario("toggle", [
        Wake(), Use((0, 1, 1)),
        Expect((5, 1, 2), {"lit": "true"}, within=8, name="lit"),
        Use((0, 1, 1)),
        Expect((5, 1, 2), {"lit": "false"}, within=12, name="dark"),
        Snapshot("end")])


#: One of every step, each with a field off its default where it has one.
EVERY_STEP = (
    Use((0, 1, 1)), Use("lever"), Press((1, 0, 2)),
    Drop((0, 0, 0), "minecraft:stone"), Drop("plate", "minecraft:stone", 3),
    Pulse((2, 1, 2), 4), SetTime(13000), Wait(20),
    Wake(), Wake(settle=0, changes=None), Wake(settle=5, changes=2),
    Snapshot("rest"),
    Expect((5, 1, 2), {"lit": "true"}), Expect("lamp", block="minecraft:redstone_lamp"),
    Expect((5, 1, 2), {"lit": "false"}, block="minecraft:redstone_lamp", within=12,
           name="dark"),
    Unchanged("rest"), Unchanged("rest", block_entities=True, name="same"),
    WaitUntil((5, 1, 2), {"lit": "true"}, timeout=8, name="lit_after"),
    WaitUntil((5, 1, 2), None, timeout=0, name="any", block="minecraft:redstone_lamp"),
    Delay(((0, 1, 1), {"powered": "true"}), ((5, 1, 2), {"lit": "true"}), 2,
          timeout=42),
    Delay(("lever", {"powered": "true"}), ("lamp", {"lit": "true"}), 0, timeout=1,
          name="delay_1"),
    Sample([(0, 0, 0), (1, 0, 0)], every=2, ticks=40, name="clock"),
    Sample(["lamp"], every=1, ticks=1, name="one"),
    Put((0, 0, 0), "minecraft:stone"), Put("hopper", "minecraft:stone", 3, slot=4),
    Holds((0, 0, 1), None, 0),
    Holds("chest", "minecraft:stone", 64, within=640, name="all_in"),
    Lying((1, 0, -2), (6, 1, 2), "minecraft:stone", 1),
    Lying("spill", (6, 1, 2), None, 0, within=40, name="spilled"),
    Grow((0, 2, 0), (0, 4, 2), 40),
    Grow("bed", (2, 3, 0), 600, until=("stem", "minecraft:attached_pumpkin_stem")),
)


class StepTests(unittest.TestCase):
    def test_each_step_keeps_its_fields(self):
        drop = Drop((1, 2, 3), "minecraft:stone", 7)
        self.assertEqual((drop.at, drop.item, drop.count), ((1, 2, 3), "minecraft:stone", 7))
        self.assertEqual((Pulse([1, 2, 3], 9).at, Pulse((1, 2, 3), 9).ticks), ((1, 2, 3), 9))
        self.assertEqual(SetTime(0).time, 0)
        self.assertEqual(Wait(240000).ticks, 240000)
        self.assertEqual((Wake().settle, Wake().changes), (20, 0))
        expect = Expect((5, 1, 2), {"lit": "true"}, block="minecraft:redstone_lamp",
                        within=4, name="lit_after")
        self.assertEqual((expect.at, expect.props, expect.block, expect.within,
                          expect.name, expect.measure),
                         ((5, 1, 2), {"lit": "true"}, "minecraft:redstone_lamp", 4,
                          "lit_after", "lit_after"))
        self.assertIsNone(Expect((0, 0, 0), {"lit": "true"}).measure)
        unchanged = Unchanged("rest", block_entities=True, name="same")
        self.assertEqual((unchanged.since, unchanged.block_entities, unchanged.name),
                         ("rest", True, "same"))
        wait_until = WaitUntil((1, 1, 1), {"powered": "true"}, timeout=6, name="fired")
        self.assertEqual((wait_until.timeout, wait_until.measure), (6, "fired"))
        delay = Delay(((0, 1, 1), {"powered": "true"}), ((5, 1, 2), {"lit": "true"}), 2,
                      timeout=42, name="delay_1")
        self.assertEqual(delay.first, ((0, 1, 1), {"powered": "true"}))
        self.assertEqual(delay.then, ((5, 1, 2), {"lit": "true"}))
        self.assertEqual((delay.ticks, delay.timeout, delay.measure), (2, 42, "delay_1"))
        sample = Sample([[0, 0, 0], (1, 0, 0)], every=2, ticks=40, name="clock")
        self.assertEqual(sample.cells(), ((0, 0, 0), (1, 0, 0)))
        self.assertEqual((sample.every, sample.ticks, sample.name), (2, 40, "clock"))

    def test_props_come_back_as_a_new_mapping_in_name_order(self):
        expect = Expect((0, 0, 0), [("powered", "true"), ("facing", "north")])
        props = expect.props
        self.assertEqual(list(props), ["facing", "powered"])
        props["facing"] = "south"
        self.assertEqual(expect.props["facing"], "north")
        self.assertEqual(expect, Expect((0, 0, 0), {"facing": "north", "powered": "true"}))

    def test_an_empty_props_with_a_block_reads_as_none(self):
        self.assertEqual(Expect((0, 0, 0), {}, block="minecraft:stone"),
                         Expect((0, 0, 0), block="minecraft:stone"))
        self.assertIsNone(Expect((0, 0, 0), {}, block="minecraft:stone").props)

    def test_every_step_writes_json_and_reads_it_back(self):
        for step in EVERY_STEP:
            with self.subTest(step=step):
                data = json.loads(json.dumps(step.to_json()))
                self.assertEqual(Step.from_json(data), step)
                self.assertEqual(type(step).from_json(data), step)
                self.assertIsInstance(data[0], str)
                self.assertEqual(data[0], step.op)

    def test_a_parameter_at_its_default_is_left_out(self):
        self.assertEqual(Wake().to_json(), ["wake", {}])
        self.assertEqual(Wake(changes=None).to_json(), ["wake", {"changes": None}])
        self.assertEqual(Wake(settle=20, changes=3).to_json(), ["wake", {"changes": 3}])
        self.assertEqual(Expect((5, 1, 2), {"lit": "true"}).to_json(),
                         ["expect", {"at": [5, 1, 2], "props": {"lit": "true"}}])
        self.assertEqual(Drop((0, 0, 0), "minecraft:stone").to_json(),
                         ["drop", {"at": [0, 0, 0], "item": "minecraft:stone"}])
        self.assertEqual(Unchanged("rest").to_json(),
                         ["expect", {"unchanged_since": "rest"}])
        self.assertEqual(Delay(((0, 0, 0), {"a": "b"}), ((1, 0, 0), {"c": "d"}), 0,
                               timeout=1).to_json(),
                         ["delay", {"first": {"at": [0, 0, 0], "props": {"a": "b"}},
                                    "then": {"at": [1, 0, 0], "props": {"c": "d"}},
                                    "ticks": 0, "timeout": 1}])

    def test_keys_and_props_are_written_in_name_order(self):
        written = Expect((0, 0, 0), {"z": "1", "a": "2"}, within=3, name="n").to_json()
        self.assertEqual(list(written[1]), ["at", "name", "props", "within"])
        self.assertEqual(list(written[1]["props"]), ["a", "z"])

    def test_every_refusal_names_the_step_and_its_field(self):
        cell = (0, 0, 0)
        cases = [
            (lambda: Use((0, 0)), "Use: at"),
            (lambda: Use((0, 0, 0.5)), "Use: at"),
            (lambda: Use((True, 0, 0)), "Use: at"),
            (lambda: Press("Lever"), "Press: at"),
            (lambda: Press("_lever"), "Press: at"),
            (lambda: Drop(cell, "Stone"), "Drop: item"),
            (lambda: Drop(cell, 5), "Drop: item"),
            (lambda: Drop(cell, "minecraft:stone", 0), "Drop: count"),
            (lambda: Drop(cell, "minecraft:stone", 65), "Drop: count"),
            (lambda: Put((0, 0), "minecraft:stone"), "Put: at"),
            (lambda: Put(cell, "Stone"), "Put: item"),
            (lambda: Put(cell, None), "Put: item"),
            (lambda: Put(cell, "minecraft:stone", 0), "Put: count"),
            (lambda: Put(cell, "minecraft:stone", 65), "Put: count"),
            (lambda: Put(cell, "minecraft:stone", slot=27), "Put: slot"),
            (lambda: Put(cell, "minecraft:stone", slot=-1), "Put: slot"),
            (lambda: Holds("Chest", None, 0), "Holds: at"),
            (lambda: Holds(cell, "minecraft:stik", 1), "Holds: item"),
            (lambda: Holds(cell, None, -1), "Holds: count"),
            (lambda: Holds(cell, None, 100001), "Holds: count"),
            (lambda: Holds(cell, None, 0, within=240001), "Holds: within"),
            (lambda: Holds(cell, None, 0, name="Full"), "Holds: name"),
            (lambda: Lying((0, 0), cell, None, 0), "Lying: corner1"),
            (lambda: Lying(cell, "_spill", None, 0), "Lying: corner2"),
            (lambda: Lying(cell, cell, "minecraft:water", 1), "Lying: item"),
            (lambda: Lying(cell, cell, None, 100001), "Lying: count"),
            (lambda: Lying(cell, cell, None, 0, within=-1), "Lying: within"),
            (lambda: Lying(cell, cell, None, 0, name="2nd"), "Lying: name"),
            (lambda: Pulse(cell, 0), "Pulse: ticks"),
            (lambda: Pulse(cell, 1201), "Pulse: ticks"),
            (lambda: SetTime(-1), "SetTime: time"),
            (lambda: SetTime(24001), "SetTime: time"),
            (lambda: Wait(0), "Wait: ticks"),
            (lambda: Wait(240001), "Wait: ticks"),
            (lambda: Wake(settle=1201), "Wake: settle"),
            (lambda: Wake(settle=-1), "Wake: settle"),
            (lambda: Wake(changes=-1), "Wake: changes"),
            (lambda: Wake(changes=1.0), "Wake: changes"),
            (lambda: Snapshot("Rest"), "Snapshot: name"),
            (lambda: Snapshot("_rest"), "Snapshot: name"),
            (lambda: Snapshot(""), "Snapshot: name"),
            (lambda: Expect(cell), "Expect asks nothing"),
            (lambda: Expect(cell, {}), "Expect asks nothing"),
            (lambda: Expect(cell, {"lit": True}), "Expect: props"),
            (lambda: Expect(cell, "lit=true"), "Expect: props"),
            (lambda: Expect(cell, [("lit", "true"), ("lit", "false")]), "twice"),
            (lambda: Expect(cell, {"lit": "true"}, within=240001), "Expect: within"),
            (lambda: Expect(cell, {"lit": "true"}, within=-1), "Expect: within"),
            (lambda: Expect(cell, block="redstone_lamp"), "Expect: block"),
            (lambda: Expect(cell, {"lit": "true"}, name="Lit"), "Expect: name"),
            (lambda: Unchanged("rest", block_entities=1), "Unchanged: block_entities"),
            (lambda: Unchanged("2rest"), "Unchanged: since"),
            (lambda: WaitUntil(cell, None, timeout=1, name="x"), "WaitUntil asks nothing"),
            (lambda: WaitUntil(cell, {"a": "b"}, timeout=240001, name="x"),
             "WaitUntil: timeout"),
            (lambda: WaitUntil(cell, {"a": "b"}, timeout=1, name=None), "WaitUntil: name"),
            (lambda: Delay(cell, (cell, {"a": "b"}), 0, timeout=1), "Delay: first"),
            (lambda: Delay((cell, {}), (cell, {"a": "b"}), 0, timeout=1), "Delay: first"),
            (lambda: Delay((cell, {"a": "b"}), ("A", {"a": "b"}), 0, timeout=1),
             "Delay: then"),
            (lambda: Delay((cell, {"a": "b"}), (cell, {"a": "b"}), -1, timeout=1),
             "Delay: ticks"),
            (lambda: Delay((cell, {"a": "b"}), (cell, {"a": "b"}), 0, timeout=0),
             "Delay: timeout"),
            (lambda: Sample([], every=1, ticks=1, name="s"), "Sample: cells"),
            (lambda: Sample([cell] * 65, every=1, ticks=1, name="s"), "Sample: cells"),
            (lambda: Sample((1, 2, 3), every=1, ticks=1, name="s"), "Sample: a cell"),
            (lambda: Sample([cell], every=0, ticks=1, name="s"), "Sample: every"),
            (lambda: Sample([cell], every=1, ticks=0, name="s"), "Sample: ticks"),
            (lambda: Sample([cell], every=1, ticks=1, name="_s"), "Sample: name"),
        ]
        for make, words in cases:
            with self.subTest(words=words):
                with self.assertRaises(NBTError) as caught:
                    make()
                self.assertIn(words, str(caught.exception))

    def test_no_op_is_reserved_since_format_five_brought_spawn_and_player(self):
        self.assertEqual(sc._RESERVED, {})
        for op, kind in (("spawn", sc.Spawn), ("player", sc.Stand)):
            with self.subTest(op=op):
                with self.assertRaises(NBTError) as caught:
                    Step.from_json([op, {}])
                self.assertIn(f"step {op!r} needs the parameter", str(caught.exception))
                self.assertNotIn("reserved", str(caught.exception))
                self.assertIs(sc._BY_OP[op], kind)

    def test_what_format_one_does_not_hold_is_refused(self):
        refusals = [
            (["sweep", {}], "no step 'sweep'"),
            (["use", {"at": [0, 0, 0], "hand": "main"}], "no parameter 'hand'"),
            (["pulse", {"at": [0, 0, 0]}], "needs the parameter 'ticks'"),
            (["use", [0, 0, 0]], "params are a JSON object"),
            (["use"], "[op, params]"),
            ({"use": {"at": [0, 0, 0]}}, "[op, params]"),
            (["delay", {"first": [[0, 0, 0], {"a": "b"}], "then": {"at": [0, 0, 0],
                                                                 "props": {"a": "b"}},
                        "ticks": 1, "timeout": 2}], "first is an object"),
            (["expect", {"unchanged_since": "rest", "at": [0, 0, 0]}],
             "no parameter 'at'"),
        ]
        for data, words in refusals:
            with self.subTest(data=data):
                with self.assertRaises(NBTError) as caught:
                    Step.from_json(data)
                self.assertIn(words, str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Use.from_json(["press", {"at": [0, 0, 0]}])
        self.assertIn("not a Use", str(caught.exception))
        with self.assertRaises(NBTError):
            Expect.from_json(["expect", {"unchanged_since": "rest"}])
        self.assertEqual(Unchanged.from_json(["expect", {"unchanged_since": "rest"}]),
                         Unchanged("rest"))

    def test_steps_are_values(self):
        self.assertEqual(Use((0, 1, 1)), Use([0, 1, 1]))
        self.assertNotEqual(Use((0, 1, 1)), Press((0, 1, 1)))
        self.assertEqual(len({Use((0, 1, 1)), Use((0, 1, 1)), Press((0, 1, 1))}), 2)
        self.assertNotEqual(Use((0, 1, 1)), ("use", (0, 1, 1)))
        for step in EVERY_STEP:
            with self.subTest(step=step):
                self.assertEqual(hash(step), hash(Step.from_json(step.to_json())))
                self.assertIs(copy.copy(step), step)
                self.assertIs(copy.deepcopy(step), step)
                self.assertEqual(pickle.loads(pickle.dumps(step)), step)
                with self.assertRaises(AttributeError):
                    step.extra = 1
        with self.assertRaises(AttributeError):
            Use((0, 0, 0))._at = (1, 1, 1)

    def test_the_stimuli_are_the_steps_that_work_a_machine(self):
        stimuli = {type(step) for step in EVERY_STEP if step.stimulus}
        self.assertEqual(stimuli, {Use, Press, Pulse, Drop, SetTime, Put, Grow})
        # Format 5's stimuli, which EVERY_STEP (format 4's) does not hold.
        self.assertEqual(set(sc.STIMULI), stimuli | {
            sc.Spawn, sc.Discard, sc.Hurt, sc.UseItem, sc.Ride, sc.Effect, sc.Raid,
            sc.Place})

    def test_a_repr_reads_as_the_constructor(self):
        for step in EVERY_STEP:
            with self.subTest(step=step):
                self.assertEqual(eval(repr(step), vars(sc)), step)


class ScenarioTests(unittest.TestCase):
    def test_a_scenario_keeps_its_name_and_steps(self):
        scenario = toggle()
        self.assertEqual(scenario.name, "toggle")
        self.assertEqual(len(scenario.steps), 6)
        self.assertIsInstance(scenario.steps, tuple)
        self.assertEqual(repr(scenario), "Scenario('toggle', 6 steps)")

    def test_resolved_puts_each_port_cell_in_place(self):
        scenario = Scenario("on_off", [
            Snapshot("rest"), Wake(), Use("lever"),
            Expect("lamp", {"lit": "true"}, within=4, name="lit_after"),
            Delay(("lever", {"powered": "true"}), ("lamp", {"lit": "true"}), 2,
                  timeout=42),
            Sample(["lamp", (9, 9, 9)], every=1, ticks=4, name="row")])
        self.assertEqual(scenario.ports(), ("lamp", "lever"))
        ports = {"lever": (0, 0, 0), "lamp": (10, 0, 11)}
        resolved = scenario.resolved(ports)
        self.assertEqual(resolved.ports(), ())
        self.assertEqual(resolved.cells(), ((0, 0, 0), (10, 0, 11), (0, 0, 0), (10, 0, 11),
                                            (10, 0, 11), (9, 9, 9)))
        as_ports = [SimpleNamespace(name=name, cell=cell) for name, cell in ports.items()]
        self.assertEqual(scenario.resolved(as_ports), resolved)
        with self.assertRaises(NBTError) as caught:
            scenario.resolved({"lever": (0, 0, 0)})
        self.assertIn("'lamp'", str(caught.exception))
        self.assertIn("lever", str(caught.exception))

    def test_mapped_sends_every_cell_and_every_props_mapping_through(self):
        scenario = Scenario("s", [
            Use((1, 0, 0)),
            Expect((2, 0, 0), {"facing": "north"}, block="minecraft:repeater"),
            WaitUntil((3, 0, 0), {"lit": "true"}, timeout=4, name="w"),
            Delay(((4, 0, 0), {"facing": "east"}), ((5, 0, 0), {"powered": "true"}), 2,
                  timeout=9, name="d"),
            Sample([(6, 0, 0), (7, 0, 0)], every=1, ticks=2, name="row")])
        asked = []

        def props(mapping, block):
            asked.append((dict(mapping), block))
            return {key: value.upper() for key, value in mapping.items()}

        mapped = scenario.mapped(lambda c: (c[0] + 10, c[1], c[2] - 1), props)
        self.assertEqual(mapped.cells(), tuple((x + 10, 0, -1) for x in range(1, 8)))
        self.assertEqual(asked, [({"facing": "north"}, "minecraft:repeater"),
                                 ({"lit": "true"}, None),
                                 ({"facing": "east"}, None),
                                 ({"powered": "true"}, None)])
        self.assertEqual(mapped.steps[1].props, {"facing": "NORTH"})
        self.assertEqual(mapped.steps[3].first[1], {"facing": "EAST"})
        self.assertEqual(mapped.steps[3].then[1], {"powered": "TRUE"})
        self.assertEqual(scenario.mapped(lambda c: c), scenario)
        with self.assertRaises(NBTError):
            scenario.mapped(lambda c: (0, 0))
        with self.assertRaises(NBTError):
            scenario.mapped(lambda c: c, lambda p, b: {"lit": 1})
        with self.assertRaises(NBTError) as caught:
            Scenario("p", [Use("lever")]).mapped(lambda c: c)
        self.assertIn("lever", str(caught.exception))

    def test_cells_are_every_cell_in_step_order(self):
        self.assertEqual(toggle().cells(), ((0, 1, 1), (5, 1, 2), (0, 1, 1), (5, 1, 2)))

    def test_length_bounds_the_ticks_the_steps_take(self):
        self.assertEqual(toggle().length(), 20 + 8 + 12)
        self.assertEqual(Scenario("p", [Pulse((0, 0, 0), 30), Wait(5)]).length(), 30)
        self.assertEqual(Scenario("p", [Wait(5), Pulse((0, 0, 0), 3), Wait(5)]).length(),
                         10)
        self.assertEqual(Scenario("s", [Sample([(0, 0, 0)], every=1, ticks=100,
                                               name="s"), Wait(1)]).length(), 100)
        self.assertEqual(Scenario("t", [Snapshot("a"), Unchanged("a")]).length(), 0)

    def test_refused_as_made(self):
        cases = [
            (lambda: Scenario("s", []), NBTError, "no steps"),
            (lambda: Scenario("S", [Wait(1)]), NBTError, "name"),
            (lambda: Scenario("s", [Wait(1), "wait"]), TypeError, "step 1"),
            (lambda: Scenario("s", [Step()]), TypeError, "step 0"),
            # What Holds and Lying share is no step either.
            (lambda: Scenario("s", [Wait(1), sc._CountStep()]), TypeError,
             "step 1 is not a step value"),
            (lambda: Scenario("s", [Snapshot("a"), Snapshot("a")]), NBTError,
             "two snapshots"),
            (lambda: Scenario("s", [Unchanged("a"), Snapshot("a")]), NBTError,
             "no earlier step"),
            (lambda: Scenario("s", [Expect((0, 0, 0), {"a": "b"}, name="m"),
                                    WaitUntil((0, 0, 0), {"a": "b"}, timeout=1,
                                              name="m")]), NBTError, "'m'"),
            (lambda: Scenario("s", [Expect((0, 0, 0), {"a": "b"}, name="m"),
                                    Delay(((0, 0, 0), {"a": "b"}), ((0, 0, 0),
                                                                    {"a": "b"}), 0,
                                          timeout=1, name="m")]), NBTError, "'m'"),
            (lambda: Scenario("s", [Sample([(0, 0, 0)], every=1, ticks=1, name="r"),
                                    Sample([(0, 0, 0)], every=1, ticks=1, name="r")]),
             NBTError, "two samples"),
            (lambda: Scenario("s", "wait"), TypeError, "steps"),
        ]
        for make, kind, words in cases:
            with self.subTest(words=words):
                with self.assertRaises(kind) as caught:
                    make()
                self.assertIn(words, str(caught.exception))

    def test_unnamed_observations_may_repeat(self):
        scenario = Scenario("s", [Snapshot("a"), Expect((0, 0, 0), {"a": "b"}),
                                  Expect((0, 0, 0), {"a": "b"}), Unchanged("a"),
                                  Unchanged("a")])
        self.assertEqual(len(scenario.steps), 5)

    def test_the_digest_of_toggle_is_pinned(self):
        self.assertEqual(toggle().digest(),
                         "65e1cf5560c225116e37b7b22591101fc1152ad50d27269aae0018528d20538d")

    def test_the_digest_is_the_canonical_json_after_its_header(self):
        import hashlib
        text = json.dumps({"steps": [step.to_json() for step in toggle().steps]},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(toggle().digest(), hashlib.sha256(
            b"heaton-voxel scenario 1\n" + text.encode()).hexdigest())

    def test_any_one_step_changed_changes_the_digest(self):
        base = toggle()
        changed = [Wake(settle=21), Use((0, 1, 2)),
                   Expect((5, 1, 2), {"lit": "true"}, within=9, name="lit"),
                   Press((0, 1, 1)),
                   Expect((5, 1, 2), {"lit": "false"}, within=12, name="dim"),
                   Snapshot("finish")]
        digests = {base.digest()}
        for index, step in enumerate(changed):
            steps = list(base.steps)
            steps[index] = step
            digests.add(Scenario("toggle", steps).digest())
        self.assertEqual(len(digests), 1 + len(changed))

    def test_the_scenarios_own_name_is_not_in_its_digest(self):
        self.assertEqual(Scenario("flick", toggle().steps).digest(), toggle().digest())
        self.assertNotEqual(Scenario("flick", toggle().steps), toggle())

    def test_a_port_left_unresolved_has_no_digest(self):
        with self.assertRaises(NBTError) as caught:
            Scenario("s", [Use("lever")]).digest()
        self.assertIn("lever", str(caught.exception))

    def test_json_round_trip_and_its_refusals(self):
        scenario = Scenario("all", [step for step in EVERY_STEP
                                    if not isinstance(step, (Unchanged, Snapshot))
                                    and step.measure is None
                                    and not isinstance(step, Sample)]
                            + [Snapshot("rest"), Unchanged("rest")])
        data = json.loads(json.dumps(scenario.to_json()))
        self.assertEqual(Scenario.from_json(data), scenario)
        for bad in ({"name": "s"}, {"name": "s", "steps": [], "x": 1},
                    {"name": "s", "steps": "wait"}, ["s", []]):
            with self.subTest(bad=bad):
                with self.assertRaises(NBTError):
                    Scenario.from_json(bad)

    def test_the_scenarios_the_other_parts_write(self):
        """LampSwitch's ``on_off``, as ``LampSwitch.scenarios`` writes it,
        and a rig in the rig verbs, each made, digested and read back."""
        lever, lamp = (0, 0, 0), (10, 0, 11)
        on_off = Scenario("on_off", (
            Snapshot("rest"), Wake(), Expect(lamp, {"lit": "false"}), Use(lever),
            Expect(lamp, {"lit": "true"}, within=4, name="lit_after"), Wait(20),
            Expect(lamp, {"lit": "true"}), Snapshot("on"), Use(lever), Wait(1),
            Expect(lamp, {"lit": "true"}),
            Expect(lamp, {"lit": "false"}, within=10, name="dark_after"), Wait(4),
            Unchanged("rest")))
        self.assertEqual(on_off.length(), 20 + 4 + 20 + 1 + 10 + 4)
        self.assertEqual([s.measure for s in on_off.steps if s.measure],
                         ["lit_after", "dark_after"])
        self.assertEqual(Scenario.from_json(json.loads(json.dumps(on_off.to_json()))),
                         on_off)
        self.assertRegex(on_off.digest(), "^[0-9a-f]{64}$")
        rig = sc.compile_rig_steps([
            ("wake", 0), ("expect", (0, -2, 0), {"lit": "false"}, 0),
            ("press", (0, 0, 0)), ("expect", (0, -2, 0), {"lit": "true"}, 2),
            ("expect", (0, -2, 0), {"lit": "false"}, 30)])
        self.assertEqual(Scenario.from_json(rig.to_json()).digest(), rig.digest())

    def test_a_scenario_is_a_value(self):
        self.assertEqual(toggle(), toggle())
        self.assertEqual(hash(toggle()), hash(toggle()))
        self.assertEqual(pickle.loads(pickle.dumps(toggle())), toggle())
        scenario = toggle()
        self.assertIs(copy.deepcopy(scenario), scenario)
        self.assertIs(copy.copy(scenario), scenario)
        with self.assertRaises(AttributeError):
            toggle().name = "other"


# --------------------------------------------------------------------------
# Cases
# --------------------------------------------------------------------------

#: Sixteen markers, one a cell, for following cells through a turn.
MARKERS = tuple(f"minecraft:{color}_wool" for color in (
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black"))


def margined(layout: Schematic) -> Schematic:
    """``layout`` inside one cell of air on every side."""
    width, height, length = layout.size
    out = Schematic.new(width + 2, height + 2, length + 2, layout.data_version)
    for y in range(height):
        for z in range(length):
            for x in range(width):
                out.set_block(x + 1, y + 1, z + 1, layout.get_block(x, y, z))
    return out


def turned(schematic: Schematic, facing: str, mirrored: bool) -> Schematic:
    flipped = schematic.flipped("x") if mirrored else schematic
    return flipped.rotated(90 * FACINGS.index(facing))


def find(schematic: Schematic, name: str) -> list:
    width, height, length = schematic.size
    return [(x, y, z) for y in range(height) for z in range(length) for x in range(width)
            if schematic.get_block(x, y, z).name == name]


class CaseTests(unittest.TestCase):
    def test_eight_cases_share_one_pin_and_place_eight_layouts(self):
        layout = lamp_line()
        cases = sc.compile_cases("bench.lamp_line", "bench", layout, [toggle()])
        self.assertEqual(len(cases), 8)
        self.assertEqual([(c.facing, c.mirrored) for c in cases], list(FRAMES))
        self.assertEqual({c.pin for c in cases}, {sc.schematic_digest(layout)})
        self.assertEqual(len({c.placed for c in cases}), 8)
        for case in cases:
            with self.subTest(frame=(case.facing, case.mirrored)):
                self.assertEqual(case.placed, sc.schematic_digest(case.layout))
                self.assertEqual(case.layout_size, case.layout.size)
                self.assertEqual((case.rule, case.family, case.expect),
                                 ("bench.lamp_line", "bench", "pass"))
                self.assertEqual(case.local, toggle())
                self.assertEqual(case.scenario.name, "toggle")
                self.assertEqual(case.scenario.digest() == case.local.digest(),
                                 (case.facing, case.mirrored) == ("south", False))
        self.assertEqual(cases[0].placed, cases[0].pin)

    def test_frames_first_then_scenarios_in_order(self):
        other = Scenario("again", toggle().steps)
        cases = sc.compile_cases("bench.lamp_line", "bench", lamp_line(),
                                 [toggle(), other], frames=FRAMES[:2])
        self.assertEqual([(c.facing, c.local.name) for c in cases],
                         [("south", "toggle"), ("south", "again"),
                          ("west", "toggle"), ("west", "again")])

    def test_dust_or_a_piston_makes_a_layout_positional(self):
        self.assertTrue(sc.compile_cases("bench.lamp_line", "bench", lamp_line(),
                                         [toggle()], frames=FRAMES[:1])[0].positional)
        quiet = Schematic.new(3, 2, 1, DV)
        quiet.set_block(0, 1, 0, BlockState.parse(LEVER))
        quiet.set_block(1, 1, 0, BlockState("minecraft:stone"))
        quiet.set_block(2, 1, 0, BlockState.parse(LAMP))
        scenario = Scenario("s", [Wake()])
        self.assertFalse(sc.compile_cases("quiet", "bench", quiet, [scenario],
                                          frames=FRAMES[:1])[0].positional)
        for block in ("minecraft:piston", "minecraft:sticky_piston",
                      "minecraft:piston_head", "minecraft:moving_piston"):
            with self.subTest(block=block):
                quiet.set_block(1, 1, 0, BlockState(block))
                self.assertTrue(sc.compile_cases("quiet", "bench", quiet, [scenario],
                                                 frames=FRAMES[:1])[0].positional)

    def test_the_reference_is_the_low_corner_of_the_cells(self):
        boxed = Schematic.new(5, 4, 6, DV, fill="minecraft:structure_void")
        boxed.set_block(1, 1, 2, BlockState("minecraft:stone"))
        boxed.set_block(3, 2, 4, BlockState("minecraft:stone"))
        boxed.set_block(2, 3, 3, BlockState("minecraft:air"))
        cases = sc.compile_cases("boxed", "bench", boxed, [Scenario("s", [Wake()])])
        self.assertEqual(cases[0].reference, (1, 1, 2))
        self.assertEqual(cases[0].size, (3, 2, 3))
        for case in cases:
            with self.subTest(frame=(case.facing, case.mirrored)):
                stones = find(case.layout, "minecraft:stone")
                self.assertEqual(case.reference, tuple(map(min, zip(*stones))))
                self.assertEqual(sorted(case.size), [2, 3, 3])

    def test_a_cell_lands_where_the_lower_tiers_turn_takes_it(self):
        """Commutation: a marker set at a scenario cell of the unturned
        layout, margin cells included, lands under ``Schematic.flipped`` and
        ``rotated`` at the cell the case compiled it to."""
        layout = lamp_line()
        origin = (0, 1, 0)
        width, height, length = layout.size
        local = [(-1, -2, -1), (width - 1, 0, length - 1), (0, 0, 0), (4, 0, 1),
                 (width, 0, -1), (-1, height - 1, length), (2, -1, 1), (3, 0, length)]
        scenario = Scenario("cells", [Sample(local, every=1, ticks=1, name="all")])
        cases = sc.compile_cases("bench.lamp_line", "bench", layout, [scenario],
                                 origin=origin)
        unturned = margined(layout)
        for marker, cell in zip(MARKERS, local):
            unturned.set_block(*(c + o + 1 for c, o in zip(cell, origin)),
                               BlockState(marker))
        for case in cases:
            frame = (case.facing, case.mirrored)
            moved = turned(unturned, *frame)
            for marker, compiled in zip(MARKERS, case.scenario.cells()):
                with self.subTest(frame=frame, marker=marker):
                    self.assertEqual(find(moved, marker),
                                     [tuple(c + 1 for c in compiled)])
            self.assertEqual(moved.size, tuple(n + 2 for n in case.layout.size))

    def test_the_layout_turns_as_a_frame_turns_its_states(self):
        layout = lamp_line()
        cells = sc.layout_cells(layout)
        for case in sc.compile_cases("bench.lamp_line", "bench", layout, [toggle()]):
            frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
            mapping = Scenario("c", [Sample(list(cells), every=1, ticks=1, name="c")])
            compiled = sc.compile_cases("bench.lamp_line", "bench", layout, [mapping],
                                        frames=[(case.facing, case.mirrored)])[0]
            for (cell, state), moved in zip(cells.items(), compiled.scenario.cells()):
                with self.subTest(frame=(case.facing, case.mirrored), cell=cell):
                    self.assertEqual(case.layout.get_block(*moved),
                                     frame.state(state.canonical()))

    def test_a_property_left_at_its_default_turns_with_the_rest(self):
        layout = Schematic.new(1, 2, 1, DV)
        layout.set_block(0, 0, 0, BlockState("minecraft:smooth_stone"))
        layout.set_block(0, 1, 0, BlockState("minecraft:repeater"))
        full = BlockState("minecraft:repeater").canonical()
        self.assertEqual(full.properties["facing"], "north")
        for case in sc.compile_cases("bare", "bench", layout, [Scenario("s", [Wake()])]):
            with self.subTest(frame=(case.facing, case.mirrored)):
                frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
                self.assertEqual(case.layout.get_block(0, 1, 0), frame.state(full))
        bare = sc.compile_cases("bare", "bench", layout, [Scenario("s", [Wake()])])
        self.assertEqual(bare[1].layout.get_block(0, 1, 0).properties["facing"], "east")
        self.assertEqual(bare[0].pin, sc.compile_cases(
            "bare", "bench", turned(layout, "south", False), [Scenario("s", [Wake()])],
            frames=FRAMES[:1])[0].pin)

    def test_props_turn_as_a_frame_turns_a_states_properties(self):
        """An Expect's props and both halves of a Delay naming ``facing``
        turn under a quarter turn and under a mirror as ``Frame.state``
        turns the properties a state carries."""
        layout = lamp_line()
        scenario = Scenario("facing", [
            Expect((4, 1, 2), {"facing": "west", "powered": "false"},
                   block="minecraft:repeater"),
            WaitUntil((3, 1, 2), {"north": "side", "east": "side"}, timeout=2,
                      name="dust"),
            Delay(((4, 1, 2), {"facing": "north"}), ((0, 1, 1), {"facing": "east"}), 2,
                  timeout=42, name="d")])
        for case in sc.compile_cases("bench.lamp_line", "bench", layout, [scenario]):
            frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
            expect, wait, delay = case.scenario.steps
            with self.subTest(frame=(case.facing, case.mirrored)):
                self.assertEqual(expect.props, frame.state(BlockState(
                    "minecraft:repeater", {"facing": "west", "powered": "false"}))
                    .properties)
                self.assertEqual(wait.props, frame.state(BlockState(
                    "minecraft:redstone_wire", {"north": "side", "east": "side"}))
                    .properties)
                self.assertEqual(delay.first[1], frame.state(BlockState(
                    "minecraft:repeater", {"facing": "north"})).properties)
                self.assertEqual(delay.then[1], frame.state(BlockState(
                    "minecraft:lever", {"facing": "east"})).properties)
        west, mirrored_south = (sc.compile_cases("bench.lamp_line", "bench", layout,
                                                 [scenario], frames=[frame])[0]
                                for frame in (("west", False), ("south", True)))
        self.assertEqual((west.scenario.steps[2].first[1], west.scenario.steps[2].then[1]),
                         ({"facing": "east"}, {"facing": "south"}))
        self.assertEqual((mirrored_south.scenario.steps[2].first[1],
                          mirrored_south.scenario.steps[2].then[1]),
                         ({"facing": "north"}, {"facing": "west"}))

    def test_the_refusals_of_a_compilation(self):
        layout = lamp_line()
        width, height, length = layout.size
        woken = Scenario("s", [Wake(), Use((0, 1, 1))])
        entity_layout = lamp_line()
        entity_layout.entities.append(TagCompound({"id": TagString("minecraft:pig")}))
        chest_layout = lamp_line()
        chest_layout.set_block(0, 1, 0, BlockState("minecraft:chest"))
        chest_layout.set_block_entity(0, 1, 0, TagCompound({"id": TagString(
            "minecraft:chest")}))
        leftover = lamp_line()
        leftover.set_block(0, 1, 0, BlockState("minecraft:stone", {"pointing": "north"}))
        refusals = [
            (dict(layout="not a schematic"), "Schematic"),
            (dict(layout=entity_layout), "entity 0 does not read"),
            (dict(layout=chest_layout), "the block entity at (0, 1, 0) is a "
             "minecraft:chest block entity as stored at DataVersion 5141, which no "
             "case here reads"),
            (dict(frames=[("up", False)]), "frame"),
            (dict(frames=[("south", 1)]), "frame"),
            (dict(frames=[("south", False), ("south", False)]), "twice"),
            (dict(frames=[]), "no frame"),
            (dict(scenarios=[]), "needs a scenario"),
            (dict(scenarios=[woken, Scenario("s", [Wake()])]), "two scenarios"),
            (dict(scenarios=["s"]), "not a Scenario"),
            (dict(scenarios=[Scenario("s", [Use("lever")])]), "ports"),
            (dict(family="parts", scenarios=[Scenario("s", [Use((0, 1, 1)), Wake()])]),
             "before a Wake(changes=0)"),
            (dict(family="parts", scenarios=[Scenario("s", [Wake(changes=1),
                                                             Use((0, 1, 1))])]),
             "before a Wake(changes=0)"),
            (dict(family="parts", scenarios=[Scenario("s", [Pulse((0, 0, 0), 2)])]),
             "before a Wake(changes=0)"),
            (dict(family="parts", expect="varies"), "varies"),
            (dict(family="parts", scenarios=[Scenario("s", [Wake(changes=None)])]),
             "changes=None"),
            # A case's executions run staggered in one level with one clock:
            # the clock is set once, first, or not at all.
            (dict(family="parts", scenarios=[Scenario("s", [Wake(), SetTime(13000)])]),
             "step 1, SetTime(13000), sets the clock after the scenario has begun"),
            (dict(family="parts", scenarios=[Scenario("s", [SetTime(18000), Wake(),
                                                             SetTime(6000)])]),
             "step 2, SetTime(6000), sets the clock"),
            (dict(family="parts", scenarios=[Scenario("s", [SetTime(18000),
                                                             Use((0, 1, 1)), Wake()])]),
             "step 1, Use((0, 1, 1)), is a stimulus before a Wake(changes=0)"),
            (dict(expect="passes"), "expect"),
            (dict(scenarios=[Scenario("s", [Expect((width + 1, 0, 0), {"a": "b"})])]),
             "outside"),
            (dict(scenarios=[Scenario("s", [Expect((0, -2, 0), {"a": "b"})])]),
             "outside"),
            (dict(origin=(0, 2, 0),
                  scenarios=[Scenario("s", [Expect((0, height - 1, 0), {"a": "b"})])]),
             "outside"),
            (dict(pin="0" * 64), "not the digest"),
            (dict(pin="ABC"), "pin"),
            (dict(layout=leftover), "pointing=north"),
            (dict(rule="two words"), "rule"),
            (dict(family="Bench"), "family"),
        ]
        for change, words in refusals:
            arguments = dict(rule="bench.lamp_line", family="bench", layout=layout,
                             scenarios=[woken])
            arguments.update(change)
            keywords = {key: arguments.pop(key) for key in
                        ("origin", "expect", "frames", "pin") if key in arguments}
            with self.subTest(change=sorted(change)):
                with self.assertRaises(NBTError) as caught:
                    sc.compile_cases(arguments["rule"], arguments["family"],
                                     arguments["layout"], arguments["scenarios"],
                                     **keywords)
                self.assertIn(words, str(caught.exception))

    def test_what_a_compilation_allows(self):
        layout = lamp_line()
        width, height, length = layout.size
        margin = Scenario("m", [Expect((width, height, length), {"a": "b"}),
                                Expect((-1, -1, -1), {"a": "b"})])
        self.assertEqual(len(sc.compile_cases("r", "parts", layout, [margin])), 8)
        quiet = Scenario("q", [Snapshot("rest"), Wake(), Use((0, 1, 1)),
                               Unchanged("rest")])
        self.assertEqual(len(sc.compile_cases("r", "parts", layout, [quiet],
                                              expect="fail")), 8)
        # The clock set as step 0 sets the stage, before the first wake.
        dusk = Scenario("dusk", [SetTime(18000), Wait(21), Snapshot("night"), Wake(),
                                 Use((0, 1, 1)), Unchanged("night")])
        cases = sc.compile_cases("r", "parts", layout, [dusk], expect="fail")
        self.assertEqual(len(cases), 8)
        self.assertEqual({case.local for case in cases}, {dusk})
        self.assertEqual(cases[0].scenario.digest(), dusk.digest())
        bench = Scenario("b", [Pulse((1, 1, 1), 4), Wait(8), Snapshot("after")])
        self.assertEqual(len(sc.compile_cases("bench.x", "bench", layout, [bench],
                                              expect="varies", frames=FRAMES[:1])), 1)
        leftover = lamp_line()
        leftover.set_block(0, 1, 0, BlockState("minecraft:stone", {"pointing": "north"}))
        self.assertEqual(len(sc.compile_cases("r", "bench", leftover, [bench],
                                              frames=FRAMES[:1])), 1)
        self.assertEqual(sc.compile_cases("r", "bench", layout, bench,
                                          frames=FRAMES[:1])[0].local, bench)

    def test_a_case_made_directly_refuses_the_same(self):
        case = sc.compile_cases("bench.lamp_line", "bench", lamp_line(), [toggle()],
                                frames=[("west", True)])[0]
        fields = dict(rule=case.rule, family=case.family, facing=case.facing,
                      mirrored=case.mirrored, pin=case.pin, layout=case.layout,
                      placed=case.placed, local=case.local, scenario=case.scenario,
                      expect=case.expect)
        self.assertEqual(Case(**fields), case)
        chest = case.layout.rotated(0)
        chest.set_block_entity(0, 0, 0, TagCompound({"id": TagString("minecraft:chest")}))
        woken_late = Scenario("toggle", [Use((0, 1, 1)), Wake(), Expect(
            (5, 1, 2), {"lit": "true"}, within=8, name="lit"), Use((0, 1, 1)), Expect(
            (5, 1, 2), {"lit": "false"}, within=12, name="dark"), Snapshot("end")])
        refusals = [
            (dict(placed="0" * 64), "digests to"),
            (dict(pin="pin"), "pin"),
            (dict(layout=chest), "the block entity at (0, 0, 0) is a "
             "minecraft:chest block entity as stored at DataVersion 5141, which no "
             "case here reads"),
            (dict(layout="layout"), "Schematic"),
            (dict(facing="up"), "frame"),
            (dict(mirrored=1), "frame"),
            (dict(family="parts", expect="varies"), "varies"),
            (dict(family="parts", local=woken_late, scenario=woken_late),
             "before a Wake(changes=0)"),
            (dict(scenario=Scenario("other", case.scenario.steps)), "not its scenario"),
            (dict(scenario=Scenario("toggle", case.scenario.steps[:-1])),
             "not its scenario"),
            (dict(local=Scenario("toggle", [Wake(), Use("lever")]),
                  scenario=Scenario("toggle", [Wake(), Use("lever")])), "ports"),
            (dict(scenario=Scenario("toggle", [Wake(), Use((9, 1, 1)), *toggle().steps[2:]])),
             "outside"),
            (dict(local="toggle"), "Scenario"),
            (dict(expect=None), "expect"),
            (dict(rule=""), "rule"),
        ]
        for change, words in refusals:
            with self.subTest(change=sorted(change)):
                with self.assertRaises(NBTError) as caught:
                    Case(**{**fields, **change})
                self.assertIn(words, str(caught.exception))

    def test_a_case_is_immutable_and_unhashable(self):
        layout = lamp_line()
        first = sc.compile_cases("bench.lamp_line", "bench", layout, [toggle()])
        second = sc.compile_cases("bench.lamp_line", "bench", layout, [toggle()])
        self.assertEqual(first, second)
        self.assertNotEqual(first[0], first[1])
        with self.assertRaises(TypeError):
            hash(first[0])
        with self.assertRaises(AttributeError):
            first[0].expect = "fail"
        self.assertEqual(pickle.loads(pickle.dumps(first[3])), first[3])
        self.assertIn("bench.lamp_line", repr(first[4]))
        self.assertIn("mirrored", repr(first[4]))

    def test_a_case_holds_its_own_copy_of_its_layout(self):
        """A case made from a schematic keeps a copy, and hands out copies:
        neither the schematic it was given nor one read off it can move its
        layout away from its pin and ``placed``."""
        compiled = sc.compile_cases("bench.lamp_line", "bench", lamp_line(), [toggle()],
                                    frames=FRAMES[:1])[0]
        given = compiled.layout
        case = Case(compiled.rule, compiled.family, compiled.facing, compiled.mirrored,
                    compiled.pin, given, compiled.placed, compiled.local,
                    compiled.scenario, compiled.expect)
        granite = BlockState("minecraft:granite")
        given.set_block(5, 0, 0, granite)
        self.assertNotEqual(sc.schematic_digest(given), case.placed)
        self.assertEqual(sc.schematic_digest(case.layout), case.placed)
        read = case.layout
        self.assertIsNot(read, case.layout)
        read.set_block(5, 0, 0, granite)
        self.assertEqual(case.layout.get_block(5, 0, 0).name, "minecraft:stone")
        self.assertEqual(sc.schematic_digest(case.layout), case.placed)
        self.assertEqual(case, compiled)

    def test_a_cases_id_is_its_rule_frame_pin_and_scenario(self):
        import hashlib
        cases = sc.compile_cases("bench.lamp_line", "bench", lamp_line(), [toggle()])
        for case in cases:
            key = f"bench.lamp_line|{case.facing}|{case.mirrored}|{case.pin}|" \
                  f"{toggle().digest()}"
            self.assertEqual(case.id, "m" + hashlib.sha256(key.encode()).hexdigest()[:15])
        self.assertEqual(len({case.id for case in cases}), 8)
        self.assertTrue(all(len(case.id) == 16 for case in cases))


class DigestTests(unittest.TestCase):
    def worked(self, facing: str) -> Schematic:
        layout = Schematic.new(1, 2, 1, DV)
        layout.set_block(0, 0, 0, BlockState("minecraft:smooth_stone"))
        layout.set_block(0, 1, 0, BlockState("minecraft:repeater", {"facing": facing}))
        return layout

    def test_the_two_worked_examples(self):
        self.assertEqual(sc.schematic_digest(self.worked("west")),
                         "d46e703328ff3ad54f9bd2036079043f48b39b393cf63512380b3b6156e89427")
        self.assertEqual(sc.schematic_digest(self.worked("north")),
                         "f0611b14f63b66b86bdde14b859081d3d32dec396632c404c861923891398574")
        self.assertEqual(layout_text(sc.layout_cells(self.worked("west"))),
                         "heaton-voxel circuit layout 1\nsize 1 2 1\n"
                         "0 0 0 minecraft:smooth_stone\n0 1 0 minecraft:repeater"
                         "[delay=1,facing=west,locked=false,powered=false]\n")

    def test_the_lamp_line_is_pinned(self):
        self.assertEqual(sc.schematic_digest(lamp_line()),
                         "dbb585a4a6421044909949194c5f6e9a1c956ab5831a58eef46cf09c97311819")

    def test_layout_cells_are_the_blocks_in_y_z_x_order(self):
        layout = Schematic.new(2, 2, 2, DV, fill="minecraft:structure_void")
        layout.set_block(1, 1, 0, BlockState("minecraft:stone"))
        layout.set_block(0, 0, 1, BlockState("minecraft:glass"))
        layout.set_block(1, 0, 1, BlockState("minecraft:cave_air"))
        layout.set_block(0, 1, 1, BlockState("minecraft:air"))
        cells = sc.layout_cells(layout)
        self.assertEqual(list(cells), [(0, 0, 1), (1, 1, 0)])
        self.assertEqual(cells[(0, 0, 1)], BlockState("minecraft:glass"))

    def test_one_content_has_one_digest(self):
        base = lamp_line()
        expected = sc.schematic_digest(base)
        backward = Schematic.new(6, 2, 3, DV)
        for cell, state in reversed(list(sc.layout_cells(base).items())):
            backward.set_block(*cell, state)
        self.assertNotEqual(backward.palette, base.palette)
        bare = lamp_line()
        bare.set_block(4, 1, 2, BlockState("minecraft:repeater", {"facing": "west"}))
        bare.set_block(5, 1, 2, BlockState("minecraft:redstone_lamp"))
        older = lamp_line()
        older.data_version = 4903
        moved = lamp_line()
        moved.offset = (100, -60, 7)
        for fill in ("minecraft:air", "minecraft:structure_void", "minecraft:void_air"):
            with self.subTest(fill=fill):
                padded = Schematic.new(10, 5, 7, DV, fill=fill)
                for cell, state in sc.layout_cells(base).items():
                    padded.set_block(cell[0] + 2, cell[1] + 1, cell[2] + 3, state)
                self.assertEqual(sc.schematic_digest(padded), expected)
        for other in (backward, bare, older, moved):
            self.assertEqual(sc.schematic_digest(other), expected)

    def test_one_property_changed_moves_the_digest(self):
        changed = lamp_line()
        changed.set_block(4, 1, 2, BlockState.parse(REPEATER.replace("delay=1", "delay=2")))
        self.assertNotEqual(sc.schematic_digest(changed), sc.schematic_digest(lamp_line()))

    def test_a_raw_block_entity_an_unread_entity_or_no_block_is_refused(self):
        """A chest's block entity holding its type alone is no block entity
        the game stores -- it saves its empty ``Items`` and ``components``
        beside it -- so it reads raw, and a pig with no ``Pos`` stands
        nowhere: neither is pinned. The chest as the game stores it empty
        is."""
        chest = lamp_line()
        chest.set_block(0, 1, 0, BlockState("minecraft:chest"))
        chest.set_block_entity(0, 1, 0, TagCompound({"id": TagString("minecraft:chest")}))
        with self.assertRaises(NBTError) as caught:
            sc.schematic_digest(chest)
        self.assertIn("the block entity at (0, 1, 0) is a minecraft:chest block entity "
                      "as stored at DataVersion 5141, which no case here reads",
                      str(caught.exception))
        chest.set_block_entity(0, 1, 0, Contents.chest().nbt(DV))
        self.assertNotEqual(sc.schematic_digest(chest), sc.schematic_digest(lamp_line()))
        pig = lamp_line()
        pig.entities.append(TagCompound({"id": TagString("minecraft:pig")}))
        with self.assertRaises(NBTError) as caught:
            sc.schematic_digest(pig)
        self.assertIn("entity 0 does not read", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            sc.layout_cells(Schematic.new(2, 2, 2, DV, fill="minecraft:structure_void"))
        self.assertIn("at least one block", str(caught.exception))
        with self.assertRaises(TypeError):
            sc.layout_cells({(0, 0, 0): BlockState("minecraft:stone")})


class RigStepTests(unittest.TestCase):
    def test_each_verb_compiles_to_its_step(self):
        steps = [("wake", 0), ("use", (0, 0, 0)), ("press", (1, 0, 0)),
                 ("drop", (0, 0, 0), "minecraft:stone", 1),
                 ("expect", (0, -2, 0), {"lit": "true"}, 20),
                 ("delay", (2, 0, 0), {"powered": "true"}, (1, 0, 0), {"lit": "true"}, 2),
                 ("expect", (0, -2, 0), {"lit": "false"}, 0)]
        self.assertEqual(sc.compile_rig_steps(steps), Scenario("rig", [
            Wake(changes=0), Use((0, 0, 0)), Press((1, 0, 0)),
            Drop((0, 0, 0), "minecraft:stone", 1),
            Expect((0, -2, 0), {"lit": "true"}, within=20),
            Delay(((2, 0, 0), {"powered": "true"}), ((1, 0, 0), {"lit": "true"}), 2,
                  timeout=42, name="delay_1"),
            Expect((0, -2, 0), {"lit": "false"})]))
        self.assertEqual(sc.compile_rig_steps([("wake", 3)], name="twin").steps,
                         (Wake(changes=3),))
        self.assertEqual(sc.compile_rig_steps([("wake", 3)], name="twin").name, "twin")

    def test_each_delay_step_is_a_named_measure(self):
        lever, lamp = (-1, 1, 0), (1, 0, 0)
        scenario = sc.compile_rig_steps([
            ("wake", 0), ("use", lever),
            ("delay", lever, {"powered": "true"}, lamp, {"lit": "true"}, 4),
            ("use", lever),
            ("delay", lever, {"powered": "false"}, lamp, {"lit": "false"}, 6)])
        delays = [step for step in scenario.steps if isinstance(step, Delay)]
        self.assertEqual([(d.name, d.ticks, d.timeout, d.measure) for d in delays],
                         [("delay_1", 4, 44, "delay_1"), ("delay_2", 6, 46, "delay_2")])

    def test_a_verb_it_does_not_have_is_refused_by_name(self):
        for step, words in ((("pulse", (0, 0, 0), 4), "'pulse'"),
                            (("wake",), "is 2 long"),
                            (("expect", (0, 0, 0), {"lit": "true"}), "is 4 or 5 long"),
                            ("wake", "naming its verb"),
                            ((), "naming its verb")):
            with self.subTest(step=step):
                with self.assertRaises(NBTError) as caught:
                    sc.compile_rig_steps([("wake", 0), step])
                self.assertIn(words, str(caught.exception))
                self.assertIn("rig step 1", str(caught.exception))

    def test_a_rig_runs_in_the_identity_frame_alone(self):
        layout = Schematic.new(3, 2, 1, DV)
        layout.set_block(0, 0, 0, BlockState("minecraft:stone"))
        layout.set_block(0, 1, 0, BlockState.parse(LEVER))
        layout.set_block(1, 0, 0, BlockState("minecraft:stone"))
        layout.set_block(2, 0, 0, BlockState.parse(LAMP))
        steps = sc.compile_rig_steps([("wake", 0), ("use", (0, 0, 0)),
                                      ("expect", (2, -1, 0), {"lit": "true"}, 2)])
        cases = sc.compile_cases("part_lever_on_down", "parts", layout, [steps],
                                 origin=(0, 1, 0), frames=(("south", False),))
        self.assertEqual(len(cases), 1)
        self.assertEqual((cases[0].facing, cases[0].mirrored), ("south", False))
        self.assertEqual(cases[0].placed, cases[0].pin)
        self.assertEqual(cases[0].scenario.cells(), ((0, 1, 0), (2, 0, 0)))


# --------------------------------------------------------------------------
# Format 2: the item steps, the format, and the rig verbs
# --------------------------------------------------------------------------

#: A cell, for the item steps' tests.
CELL = (0, 0, 0)


@functools.lru_cache(maxsize=None)
def stacking(size: int) -> str:
    """The first item, by id, one stack of which holds ``size`` by default:
    read from the item registry, which ``tools/generate_item_registry.py``
    writes from the game's own data, and never named here."""
    return min(item for item in item_registry.ITEM_IDS
               if item != item_registry.EMPTY_ITEM
               and item_registry.max_stack_size(item) == size)


@functools.lru_cache(maxsize=None)
def most_slots() -> int:
    """The most slots any one block's container has: read from
    ``block_facts``, which ``tools/probe_block_shapes.py`` writes from the
    block entities the game itself makes."""
    return max(found[1] for found in map(block_facts.block_entity_of,
                                         sorted(block_registry.BLOCK_IDS))
               if found is not None)


class ItemStepTests(unittest.TestCase):
    """The three steps format 2 adds -- a player's put, what a container
    holds and what lies loose in a box -- and a drop held to a stack. Every
    item a step names goes through the item checks, so what one stack holds
    is the item registry's answer, the game's own data, and an item the
    game lacks is refused in the checks' own words."""

    def test_a_put_keeps_its_fields_and_works_the_machine(self):
        put = Put((1, 2, 3), "minecraft:stone", 5, slot=4)
        self.assertEqual((put.op, put.at, put.item, put.count, put.slot),
                         ("put", (1, 2, 3), "minecraft:stone", 5, 4))
        plain = Put([1, 2, 3], "minecraft:stone")
        self.assertEqual((plain.at, plain.count, plain.slot), ((1, 2, 3), 1, 0))
        self.assertTrue(put.stimulus)
        self.assertIn(Put, sc.STIMULI)
        self.assertIsNone(put.measure)
        self.assertEqual(put.cells(), ((1, 2, 3),))
        self.assertEqual(Scenario("p", [Wake(), put]).length(), 20)
        ported = Scenario("p", [Put("hopper", "minecraft:stone", 2, slot=1)])
        self.assertEqual(ported.ports(), ("hopper",))
        self.assertEqual(ported.resolved({"hopper": (4, 0, 4)}).steps,
                         (Put((4, 0, 4), "minecraft:stone", 2, slot=1),))
        # A stimulus, so a machine's case wakes before it, as before any.
        with self.assertRaises(NBTError) as caught:
            sc._at_rest_rule("parts", "pass", Scenario("p", [put, Wake()]), "case r")
        self.assertIn("before a Wake(changes=0)", str(caught.exception))
        sc._at_rest_rule("parts", "pass", Scenario("p", [Wake(), put]), "case r")

    def test_a_holds_keeps_its_fields_and_counts_every_item_for_none(self):
        holds = Holds((2, 0, 3), "minecraft:stone", 64, within=640, name="all_in_chest")
        self.assertEqual((holds.op, holds.at, holds.item, holds.count, holds.within,
                          holds.name, holds.measure),
                         ("holds", (2, 0, 3), "minecraft:stone", 64, 640, "all_in_chest",
                          "all_in_chest"))
        every = Holds((0, 0, 1), None, 0)
        self.assertEqual((every.item, every.count, every.within, every.name,
                          every.measure), (None, 0, 0, None, None))
        self.assertNotEqual(every, Holds((0, 0, 1), "minecraft:stone", 0))
        self.assertFalse(holds.stimulus)
        self.assertEqual(holds.cells(), ((2, 0, 3),))
        self.assertEqual(Holds(CELL, None, 100000).count, 100000)
        self.assertEqual(Scenario("h", [Wake(), holds, every]).length(), 20 + 640)
        # No stimulus: a machine's case may ask one before it wakes.
        sc._at_rest_rule("parts", "pass", Scenario("h", [every, Wake()]), "case r")

    def test_a_lying_keeps_any_two_corners_as_its_box_low_and_high(self):
        low, high = (1, 0, -2), (6, 1, 2)
        lying = Lying((6, 1, -2), (1, 0, 2), "minecraft:stone", 1, within=40,
                      name="spilled")
        self.assertEqual((lying.op, lying.low, lying.high, lying.item, lying.count,
                          lying.within, lying.name, lying.measure),
                         ("lying", low, high, "minecraft:stone", 1, 40, "spilled",
                          "spilled"))
        self.assertEqual(lying.cells(), (low, high))
        self.assertFalse(lying.stimulus)
        # Every pair of opposite corners, either way round, is one step.
        found = set()
        for corner in itertools.product(*zip(low, high)):
            other = tuple(a + b - c for a, b, c in zip(low, high, corner))
            found.add(Lying(corner, other, None, 0))
            found.add(Lying(other, corner, None, 0))
        self.assertEqual(found, {Lying(low, high, None, 0)})
        self.assertEqual(Lying(CELL, CELL, None, 0).cells(), (CELL, CELL))
        # A port's name keeps the corners as given until it is resolved.
        ported = Lying((9, 9, 9), "spill", None, 0)
        self.assertEqual((ported.low, ported.high), ((9, 9, 9), "spill"))
        resolved, = Scenario("l", [ported]).resolved({"spill": (0, 2, 0)}).steps
        self.assertEqual((resolved.low, resolved.high), ((0, 2, 0), (9, 9, 9)))

    def test_each_writes_the_json_of_format_two_and_reads_it_back(self):
        """A step of each kind as format 2 writes it: a parameter at its
        default left out, a holds' and a lying's count always written, the
        keys sorted. The texts are this library's own, pinned as the format
        writes them."""
        written = (
            (Put((0, 0, 0), "minecraft:iron_ingot", 64),
             ["put", {"at": [0, 0, 0], "count": 64, "item": "minecraft:iron_ingot"}]),
            (Holds((2, 0, 3), "minecraft:iron_ingot", 64, within=640,
                   name="all_in_chest"),
             ["holds", {"at": [2, 0, 3], "count": 64, "item": "minecraft:iron_ingot",
                        "name": "all_in_chest", "within": 640}]),
            (Holds((0, 0, 1), None, 0), ["holds", {"at": [0, 0, 1], "count": 0}]),
            (Lying((1, 0, -2), (6, 1, 2), "minecraft:stone", 1, within=40,
                   name="spilled"),
             ["lying", {"count": 1, "from": [1, 0, -2], "item": "minecraft:stone",
                        "name": "spilled", "to": [6, 1, 2], "within": 40}]),
        )
        for step, data in written:
            with self.subTest(step=step):
                self.assertEqual(step.to_json(), data)
                self.assertEqual(list(step.to_json()[1]), sorted(data[1]))
                self.assertEqual(Step.from_json(json.loads(json.dumps(data))), step)
                self.assertEqual(type(step).from_json(data), step)
        self.assertEqual(Step.from_json(["lying", {"count": 0, "from": [6, 1, 2],
                                                   "to": [1, 0, -2]}]),
                         Lying((1, 0, -2), (6, 1, 2), None, 0))
        refusals = [
            (["put", {"item": "minecraft:stone"}], "step 'put' needs the parameter 'at'"),
            (["put", {"at": [0, 0, 0]}], "step 'put' needs the parameter 'item'"),
            (["holds", {"at": [0, 0, 0]}], "step 'holds' needs the parameter 'count'"),
            (["lying", {"count": 0, "from": [0, 0, 0]}],
             "step 'lying' needs the parameter 'to'"),
            (["put", {"at": [0, 0, 0], "item": "minecraft:stone", "within": 2}],
             "step 'put' has no parameter 'within' in scenario format 5"),
            (["holds", {"at": [0, 0, 0], "count": 0, "slot": 1}], "no parameter 'slot'"),
            (["lying", {"at": [0, 0, 0], "count": 0, "from": [0, 0, 0],
                        "to": [0, 0, 0]}], "no parameter 'at'"),
        ]
        for data, words in refusals:
            with self.subTest(data=data):
                with self.assertRaises(NBTError) as caught:
                    Step.from_json(data)
                self.assertIn(words, str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            Put.from_json(["holds", {"at": [0, 0, 0], "count": 0}])
        self.assertIn("not a Put", str(caught.exception))

    def test_a_parameter_at_its_default_is_left_out(self):
        """The defaults left out of the JSON and the repr alike, each repr
        reading back as its constructor: this library's own texts, pinned
        as the format writes them."""
        bare = ["put", {"at": [0, 0, 0], "item": "minecraft:stone"}]
        self.assertEqual(Put(CELL, "minecraft:stone").to_json(), bare)
        self.assertEqual(Put(CELL, "minecraft:stone", 1, slot=0).to_json(), bare)
        self.assertEqual(Put(CELL, "minecraft:stone", 2, slot=3).to_json(),
                         ["put", {"at": [0, 0, 0], "count": 2, "item": "minecraft:stone",
                                  "slot": 3}])
        self.assertEqual(Holds(CELL, "minecraft:stone", 1).to_json(),
                         ["holds", {"at": [0, 0, 0], "count": 1,
                                    "item": "minecraft:stone"}])
        self.assertEqual(Holds(CELL, None, 0, within=0, name=None).to_json(),
                         ["holds", {"at": [0, 0, 0], "count": 0}])
        self.assertEqual(Lying(CELL, CELL, None, 0).to_json(),
                         ["lying", {"count": 0, "from": [0, 0, 0], "to": [0, 0, 0]}])
        for step, text in (
                (Put(CELL, "minecraft:stone"), "Put((0, 0, 0), 'minecraft:stone')"),
                (Put(CELL, "minecraft:stone", 2, slot=3),
                 "Put((0, 0, 0), 'minecraft:stone', 2, slot=3)"),
                (Holds(CELL, None, 0), "Holds((0, 0, 0), None, 0)"),
                (Lying((1, 1, 1), CELL, None, 0, within=3),
                 "Lying((0, 0, 0), (1, 1, 1), None, 0, within=3)")):
            with self.subTest(step=text):
                self.assertEqual(repr(step), text)
                self.assertEqual(eval(text, vars(sc)), step)

    def test_an_item_is_kept_as_the_whole_id_the_item_checks_give(self):
        """A bare name is minecraft's, as the game's own reader takes one,
        and each step keeps and writes the whole id the checks give back:
        the one the driver keys every total by and refuses any other."""
        whole = "minecraft:stone"
        for name in ("stone", ":stone", whole):
            with self.subTest(name=name):
                self.assertEqual(iteminfo.check_item(name), whole)
                steps = (Put(CELL, name), Drop(CELL, name), Holds(CELL, name, 1),
                         Lying(CELL, CELL, name, 1))
                self.assertEqual([step.item for step in steps], [whole] * 4)
                self.assertEqual([step.to_json()[1]["item"] for step in steps],
                                 [whole] * 4)
                self.assertEqual(steps, (Put(CELL, whole), Drop(CELL, whole),
                                         Holds(CELL, whole, 1), Lying(CELL, CELL, whole, 1)))
        self.assertEqual(Scenario("d", [Drop(CELL, "stone")]).digest(),
                         Scenario("d", [Drop(CELL, whole)]).digest())

    def test_a_put_is_refused_by_its_stack_its_slot_and_the_item_checks(self):
        """Each refusal beside the put one field away from it, which is
        made, so a refusal of everything fails here."""
        sixteen, single = stacking(16), stacking(1)
        self.assertEqual(Put(CELL, "minecraft:stone", 64).count, 64)
        with self.assertRaises(NBTError) as caught:
            Put(CELL, "minecraft:stone", 65)
        self.assertEqual(str(caught.exception), "Put: count is 1 to 64 for "
                         "minecraft:stone, a stack of it holding 64, not 65")
        self.assertEqual(Put(CELL, sixteen, 16).count, 16)
        with self.assertRaises(NBTError) as caught:
            Put(CELL, sixteen, 17)
        self.assertEqual(str(caught.exception), f"Put: count is 1 to 16 for {sixteen}, "
                         f"a stack of it holding 16, not 17")
        self.assertEqual(Put(CELL, single).count, 1)
        for count in (2, 0, -1, 1.0, True, "1", None):
            with self.subTest(count=count):
                with self.assertRaises(NBTError) as caught:
                    Put(CELL, single, count)
                self.assertEqual(str(caught.exception), f"Put: count is 1 to 1 for "
                                 f"{single}, a stack of it holding 1, not {count!r}")
        # The slot: 0 to 26, the slots of the largest container one block has.
        self.assertEqual(most_slots(), 27)
        self.assertEqual(Put(CELL, "minecraft:stone", slot=most_slots() - 1).slot, 26)
        for slot in (most_slots(), -1, 1.0, False):
            with self.subTest(slot=slot):
                with self.assertRaises(NBTError) as caught:
                    Put(CELL, "minecraft:stone", slot=slot)
                self.assertEqual(str(caught.exception), f"Put: slot is a whole number "
                                 f"from 0 to 26, not {slot!r}")
        # An item the game lacks: the checks' own refusal, its words, kind,
        # faults and suggestions, with the step and its field named first.
        with self.assertRaises(IllegalItem) as checked:
            iteminfo.check_item("minecraft:stik")
        with self.assertRaises(IllegalItem) as caught:
            Put(CELL, "minecraft:stik")
        refused, said = caught.exception, checked.exception
        self.assertEqual(str(refused), f"Put: item: {said}")
        self.assertEqual((refused.kind, refused.suggestions, refused.faults),
                         (said.kind, said.suggestions, said.faults))
        self.assertEqual(refused.kind, "item")
        self.assertIn("minecraft:stick", refused.suggestions)
        self.assertEqual(Put(CELL, "minecraft:stick").item, "minecraft:stick")
        # A block named as an item, told the item it makes; the empty
        # stack's item; and a name that is no text.
        block = "minecraft:redstone_wire"
        with self.assertRaises(IllegalItem) as caught:
            Put(CELL, block)
        self.assertEqual(caught.exception.suggestions[0], item_registry.item_of(block))
        with self.assertRaises(IllegalItem):
            Put(CELL, item_registry.EMPTY_ITEM)
        with self.assertRaises(NBTError) as caught:
            Put(CELL, 7)
        self.assertNotIsInstance(caught.exception, IllegalItem)
        self.assertEqual(str(caught.exception), "Put: item is an item's id, not 7")

    def test_a_holds_or_a_lying_is_refused_naming_its_field(self):
        """Each refusal beside the step one field away from it, which is
        made."""
        pairs = (
            (lambda: Holds(CELL, None, 100000), lambda: Holds(CELL, None, 100001),
             "Holds: count is a whole number from 0 to 100000, not 100001"),
            (lambda: Holds(CELL, None, 0), lambda: Holds(CELL, None, -1),
             "Holds: count is a whole number from 0 to 100000, not -1"),
            (lambda: Holds(CELL, None, 0, within=240000),
             lambda: Holds(CELL, None, 0, within=240001), "Holds: within"),
            (lambda: Holds(CELL, None, 0, name="full"),
             lambda: Holds(CELL, None, 0, name="Full"), "Holds: name"),
            (lambda: Holds("chest", None, 0), lambda: Holds("Chest", None, 0), "Holds: at"),
            (lambda: Lying(CELL, CELL, None, 100000), lambda: Lying(CELL, CELL, None, 100001),
             "Lying: count is a whole number from 0 to 100000, not 100001"),
            (lambda: Lying(CELL, CELL, None, 0, within=240000),
             lambda: Lying(CELL, CELL, None, 0, within=240001), "Lying: within"),
            (lambda: Lying(CELL, CELL, None, 0, name="spilled"),
             lambda: Lying(CELL, CELL, None, 0, name="_spilled"), "Lying: name"),
            (lambda: Lying((0, 0, 0), CELL, None, 0), lambda: Lying((0, 0), CELL, None, 0),
             "Lying: corner1"),
            (lambda: Lying(CELL, "spill", None, 0), lambda: Lying(CELL, "Spill", None, 0),
             "Lying: corner2"),
        )
        for accepted, refused, words in pairs:
            with self.subTest(words=words):
                accepted()
                with self.assertRaises(NBTError) as caught:
                    refused()
                self.assertIn(words, str(caught.exception))
        with self.assertRaises(IllegalItem) as checked:
            iteminfo.check_item("minecraft:stik")
        for make, field in ((lambda item: Holds(CELL, item, 1), "Holds: item"),
                            (lambda item: Lying(CELL, CELL, item, 1), "Lying: item")):
            with self.subTest(field=field):
                self.assertEqual(make("minecraft:stick").item, "minecraft:stick")
                with self.assertRaises(IllegalItem) as caught:
                    make("minecraft:stik")
                self.assertEqual(str(caught.exception), f"{field}: {checked.exception}")
                self.assertEqual(caught.exception.suggestions,
                                 checked.exception.suggestions)

    def test_a_drop_is_held_to_a_stack(self):
        sixteen, single = stacking(16), stacking(1)
        self.assertEqual(Drop(CELL, sixteen, 16).count, 16)
        with self.assertRaises(NBTError) as caught:
            Drop(CELL, sixteen, 17)
        self.assertEqual(str(caught.exception), f"Drop: count is 1 to 16 for {sixteen}, "
                         f"a stack of it holding 16, not 17")
        self.assertEqual(Drop(CELL, single).count, 1)
        with self.assertRaises(NBTError):
            Drop(CELL, single, 2)
        self.assertEqual(Drop(CELL, "minecraft:stone", 64).count, 64)
        with self.assertRaises(IllegalItem) as caught:
            Drop(CELL, "minecraft:stik")
        self.assertTrue(str(caught.exception).startswith("Drop: item: "))
        # What a plate rig drops, one stone, is written as it always was.
        self.assertEqual(Drop((0, 1, 0), "minecraft:stone", 1).to_json(),
                         ["drop", {"at": [0, 1, 0], "item": "minecraft:stone"}])

    def test_mapped_sends_their_cells_through_and_no_props(self):
        """Each step held whole after the mapping, every field of it off its
        default, so a field the mapping lost or set back to its default is
        told apart."""
        scenario = Scenario("s", [
            Put((1, 0, 0), "minecraft:stone", 2, slot=1),
            Holds((2, 0, 0), "minecraft:iron_ingot", 4, within=3, name="held"),
            Lying((3, 0, 0), (4, 1, 1), "minecraft:stone", 5, within=6, name="lies")])
        asked = []

        def props(mapping, block):
            asked.append((mapping, block))
            return mapping

        mapped = scenario.mapped(lambda c: (-c[0], c[1], c[2] + 5), props)
        self.assertEqual(asked, [])
        self.assertEqual(mapped.steps, (
            Put((-1, 0, 5), "minecraft:stone", 2, slot=1),
            Holds((-2, 0, 5), "minecraft:iron_ingot", 4, within=3, name="held"),
            Lying((-4, 0, 5), (-3, 1, 6), "minecraft:stone", 5, within=6,
                  name="lies")))
        # The corners went to (-3, 0, 5) and (-4, 1, 6), and are the box's
        # low and high corners again.
        lying = mapped.steps[2]
        self.assertEqual((lying.low, lying.high), ((-4, 0, 5), (-3, 1, 6)))
        self.assertEqual(scenario.mapped(lambda c: c), scenario)

    def test_resolved_puts_each_ports_cell_in_place_and_keeps_every_field(self):
        """Each step held whole once its ports are cells, every field of it
        off its default; a Lying whose corners were both ports is taken low
        and high once they are cells."""
        scenario = Scenario("ported", [
            Put("hopper", "minecraft:iron_ingot", 3, slot=2),
            Holds("chest", "minecraft:iron_ingot", 7, within=9, name="held"),
            Lying("spill_a", "spill_b", "minecraft:stone", 5, within=6,
                  name="spilled")])
        self.assertEqual(scenario.ports(), ("chest", "hopper", "spill_a", "spill_b"))
        resolved = scenario.resolved({"hopper": (4, 0, 4), "chest": (2, 0, 3),
                                      "spill_a": (6, 1, 2), "spill_b": (1, 0, -2)})
        self.assertEqual(resolved.ports(), ())
        self.assertEqual(resolved.steps, (
            Put((4, 0, 4), "minecraft:iron_ingot", 3, slot=2),
            Holds((2, 0, 3), "minecraft:iron_ingot", 7, within=9, name="held"),
            Lying((1, 0, -2), (6, 1, 2), "minecraft:stone", 5, within=6,
                  name="spilled")))
        lying = resolved.steps[2]
        self.assertEqual((lying.low, lying.high), ((1, 0, -2), (6, 1, 2)))

    def test_a_lying_box_stays_a_box_in_eight_turns(self):
        """Commutation for a box: every cell between a Lying's corners,
        margin cells among them, marked in the unturned layout lands under
        the lower tier's ``Schematic.flipped`` and ``rotated`` inside the
        box the case compiled, and fills it."""
        layout = lamp_line()
        low, high = (0, 0, -1), (5, 2, 2)
        scenario = Scenario("box", [Lying((5, 0, -1), (0, 2, 2), None, 0)])
        unturned = margined(layout)
        for cell in itertools.product(*(range(a, b + 1) for a, b in zip(low, high))):
            unturned.set_block(*(c + 1 for c in cell), BlockState(MARKERS[0]))
        cases = sc.compile_cases("box", "bench", layout, [scenario])
        self.assertEqual(len(cases), 8)
        for case in cases:
            frame = (case.facing, case.mirrored)
            lying, = case.scenario.steps
            with self.subTest(frame=frame):
                self.assertTrue(all(a <= b for a, b in zip(lying.low, lying.high)))
                box = set(itertools.product(*(range(a + 1, b + 2) for a, b in
                                              zip(lying.low, lying.high))))
                self.assertEqual(len(box), 6 * 3 * 4)
                self.assertEqual(set(find(turned(unturned, *frame), MARKERS[0])), box)

    def test_named_holds_and_lying_are_observations_a_scenario_names_once(self):
        named = (Expect(CELL, {"lit": "true"}, name="m"), Unchanged("rest", name="m"),
                 WaitUntil(CELL, {"lit": "true"}, timeout=1, name="m"),
                 Delay((CELL, {"a": "b"}), (CELL, {"c": "d"}), 0, timeout=1, name="m"),
                 Holds(CELL, None, 0, name="m"), Lying(CELL, CELL, None, 0, name="m"))
        for first, second in itertools.permutations(named, 2):
            if not isinstance(first, (Holds, Lying)) and not isinstance(
                    second, (Holds, Lying)):
                continue
            with self.subTest(first=first, second=second):
                with self.assertRaises(NBTError) as caught:
                    Scenario("s", [Snapshot("rest"), first, second])
                self.assertIn("names two observations 'm'", str(caught.exception))
        unnamed = [Holds(CELL, None, 0), Holds(CELL, None, 0), Lying(CELL, CELL, None, 0),
                   Lying(CELL, CELL, None, 0)]
        self.assertEqual(len(Scenario("s", unnamed).steps), 4)
        measured = Scenario("s", [Holds(CELL, None, 0, within=7, name="held"),
                                  Lying(CELL, CELL, None, 0, within=5, name="lies"),
                                  Put(CELL, "minecraft:stone")])
        self.assertEqual([step.measure for step in measured.steps], ["held", "lies", None])
        # Their windows are held in sequence, as an expect's is.
        self.assertEqual(measured.length(), 12)


class FormatTests(unittest.TestCase):
    """Format 2 is format 1's steps and three more, format 3 is format 2's
    and :class:`Still`, format 4 is format 3's and :class:`Grow`, format 5
    is format 4's and the entities', the player's, the world's and the
    clock's steps, and none moves a digest: the header a scenario's
    digest is taken after has said ``scenario 1`` since format 1. So the
    scenarios the game was given before it digest as they did -- to the
    digests the vendored fixtures hold, read here and never written -- and
    a later format's step moves the digest of a scenario it joins, as any
    step does."""

    def test_the_format_is_five_and_its_digest_is_taken_after_format_ones_header(self):
        self.assertEqual(sc.SCENARIO_FORMAT, 5)
        scenario = Scenario("carry", [
            Snapshot("rest"), Wake(), Put((0, 0, 0), "minecraft:iron_ingot", 64),
            Holds((2, 0, 3), "minecraft:iron_ingot", 64, within=640, name="all_in_chest"),
            Holds((0, 0, 1), None, 0), Lying((1, 0, -2), (6, 1, 2), None, 0),
            Unchanged("rest", block_entities=True)])
        text = json.dumps({"steps": [step.to_json() for step in scenario.steps]},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(scenario.digest(), hashlib.sha256(
            b"heaton-voxel scenario 1\n" + text.encode("ascii")).hexdigest())
        read = Scenario.from_json(json.loads(json.dumps(scenario.to_json())))
        self.assertEqual((read, read.digest()), (scenario, scenario.digest()))

    def test_lamp_switchs_scenario_digests_as_the_game_was_given_it(self):
        """Every case ``amenities.json`` vendored -- the switch, its twin
        and its cross-run on the casing class's second member, in all eight
        frames -- was asked the one scenario LampSwitch writes, and its
        digest is the one the fixture holds."""
        records = shipped("amenities.json")["cases"]
        given = {scenario.name: scenario
                 for scenario in LampSwitch(casing="minecraft:stone").scenarios()}
        self.assertEqual({record["rule"] for record in records},
                         {"lamp_switch", "lamp_switch_twin", "lamp_switch_cross"})
        self.assertEqual({record["scenario_name"] for record in records}, set(given))
        for record in records:
            with self.subTest(rule=record["rule"],
                              frame=(record["facing"], record["mirrored"])):
                self.assertEqual(given[record["scenario_name"]].digest(),
                                 record["scenario"])
        on_off = given["on_off"]
        joined = Scenario("on_off", on_off.steps + (Holds(LampSwitch.LAMP, None, 0),))
        self.assertNotEqual(joined.digest(), on_off.digest())

    def test_the_bench_toggles_digest_is_the_fixtures(self):
        records = [record for record in shipped("bench.json")["cases"]
                   if record["scenario_name"] == "toggle"]
        self.assertEqual({record["rule"] for record in records},
                         {"bench.lamp_line", "bench.lamp_line_twin"})
        for record in records:
            with self.subTest(rule=record["rule"],
                              frame=(record["facing"], record["mirrored"])):
                self.assertEqual(toggle().digest(), record["scenario"])
        joined = Scenario("toggle", toggle().steps + (Put((0, 1, 1), "minecraft:stone"),))
        self.assertNotEqual(joined.digest(), toggle().digest())

    def test_put_is_a_step_now_and_so_are_the_ops_once_reserved(self):
        data = ["put", {"at": [0, 0, 0], "item": "minecraft:stone"}]
        self.assertEqual(Step.from_json(data), Put((0, 0, 0), "minecraft:stone"))
        self.assertEqual(Put.from_json(data), Put((0, 0, 0), "minecraft:stone"))
        self.assertNotIn("put", sc._RESERVED)
        with self.assertRaises(NBTError) as caught:
            Step.from_json(["put", {}])
        self.assertIn("step 'put' needs the parameter 'at'", str(caught.exception))
        self.assertNotIn("reserved", str(caught.exception))
        for op in ("spawn", "player"):
            with self.subTest(op=op):
                self.assertNotIn(op, sc._RESERVED)
                with self.assertRaises(NBTError) as caught:
                    Step.from_json([op, {}])
                self.assertIn(f"step {op!r} needs the parameter", str(caught.exception))
                self.assertNotIn("reserved", str(caught.exception))
        self.assertNotIn("random_tick", sc._RESERVED)
        self.assertEqual(Step.from_json(["random_tick", {"from": [0, 0, 0], "to": [0, 2, 0],
                                                         "ticks": 40}]),
                         Grow((0, 0, 0), (0, 2, 0), 40))
        with self.assertRaises(NBTError) as caught:
            Step.from_json(["sweep", {}])
        for op in ("'sweep'", "holds", "lying", "put", "use", "expect"):
            self.assertIn(op, str(caught.exception))


class RigVerbTests(unittest.TestCase):
    """The fourteen verbs a rig's steps are written in: the six the phase-1
    rigs spoke, which compile to the steps they always did, seven more for
    what a container holds, what lies loose, a wait, a snapshot and a
    comparison with one, and ``still``, format 3's, for a box no piston is
    moving in. Each verb's tuple is exactly one of its lengths, and the
    five that may name their measure take the name last."""

    #: Each verb with its lengths, in the order ``rigs.STEP_VERBS`` lists
    #: them: the format's own table of the verbs.
    LENGTHS = (("wake", (2,)), ("use", (2,)), ("press", (2,)), ("drop", (4,)),
               ("delay", (6,)), ("expect", (4, 5)), ("put", (5,)), ("holds", (5, 6)),
               ("block", (4, 5)), ("lies", (6, 7)), ("wait", (2,)),
               ("snapshot", (2,)), ("unchanged", (2,)), ("still", (2, 3)))

    #: How a refusal says each verb's lengths.
    SAID = {(2,): "2", (4,): "4", (5,): "5", (6,): "6", (4, 5): "4 or 5",
            (5, 6): "5 or 6", (6, 7): "6 or 7", (2, 3): "2 or 3"}

    #: One tuple of each verb at its shortest, each made after a snapshot
    #: named ``before``.
    SHORT = {
        "wake": ("wake", 0), "use": ("use", (0, 0, 0)), "press": ("press", (1, 0, 0)),
        "drop": ("drop", (0, 0, 0), "minecraft:stone", 1),
        "delay": ("delay", (0, 0, 0), {"powered": "true"}, (1, 0, 0), {"lit": "true"}, 2),
        "expect": ("expect", (1, 0, 0), {"lit": "true"}, 2),
        "put": ("put", (0, 1, 0), "minecraft:stone", 1, 0),
        "holds": ("holds", (0, 0, 0), "minecraft:stone", 1, 4),
        "block": ("block", (1, 0, 0), "minecraft:shulker_box", 10),
        "lies": ("lies", (6, 1, 2), (1, 0, -2), "minecraft:stone", 1, 40),
        "wait": ("wait", 16), "snapshot": ("snapshot", "rest"),
        "unchanged": ("unchanged", "before"), "still": ("still", 20)}

    def test_the_fourteen_verbs_are_written_out(self):
        """The verbs, in order, written out here and nowhere else: the
        rigs module's table is held equal to the format's, and both to this
        list."""
        verbs = ("wake", "use", "press", "drop", "delay", "expect", "put", "holds",
                 "block", "lies", "wait", "snapshot", "unchanged", "still")
        self.assertEqual(len(verbs), 14)
        self.assertEqual(tuple(sc._RIG_VERBS), verbs)
        self.assertEqual(rigs.STEP_VERBS, verbs)
        self.assertEqual(tuple(verb for verb, _ in self.LENGTHS), verbs)

    def test_the_motion_rigs_names_are_the_rigs_modules_own(self):
        for name in ("motion_cases", "MOTION_TRAVELS", "MOTION_HELD",
                     "MOTION_TWIN_FAILS"):
            with self.subTest(name=name):
                self.assertIn(name, rigs.__all__)
        self.assertIsInstance(rigs.motion_cases(), tuple)
        self.assertIs(rigs.motion_cases(), rigs.motion_cases())
        for table in (rigs.MOTION_TRAVELS, rigs.MOTION_HELD, rigs.MOTION_TWIN_FAILS):
            self.assertIsInstance(table, collections.abc.Mapping)
        # The rigs of family parts stay the 146.
        self.assertEqual(len(rigs.cases()), 146)

    def test_each_of_the_fourteen_verbs_compiles_to_its_step(self):
        self.assertEqual(tuple(sc._RIG_VERBS.items()), self.LENGTHS)
        named = [("expect", (1, 0, 0), {"lit": "true"}, 2, "lit"),
                 ("holds", (0, 0, 0), "minecraft:stone", 1, 4, "pulled"),
                 ("block", (1, 0, 0), "minecraft:shulker_box", 10, "placed"),
                 ("lies", (6, 1, 2), (1, 0, -2), "minecraft:stone", 1, 40, "spilled"),
                 ("still", 30, "settled")]
        # A put and a drop with each field off its step's default, so a verb
        # that passed one of them on as its default is told apart.
        off_default = [("put", (0, 1, 0), "minecraft:iron_ingot", 3, 2),
                       ("drop", (0, 0, 0), "minecraft:iron_ingot", 5)]
        steps = ([("snapshot", "before")] + [self.SHORT[verb] for verb, _ in self.LENGTHS]
                 + named + off_default)
        self.assertEqual(sc.compile_rig_steps(steps, name="every"), Scenario("every", [
            Snapshot("before"), Wake(changes=0), Use((0, 0, 0)), Press((1, 0, 0)),
            Drop((0, 0, 0), "minecraft:stone", 1),
            Delay(((0, 0, 0), {"powered": "true"}), ((1, 0, 0), {"lit": "true"}), 2,
                  timeout=42, name="delay_1"),
            Expect((1, 0, 0), {"lit": "true"}, within=2),
            Put((0, 1, 0), "minecraft:stone", 1, slot=0),
            Holds((0, 0, 0), "minecraft:stone", 1, within=4),
            Expect((1, 0, 0), block="minecraft:shulker_box", within=10),
            Lying((1, 0, -2), (6, 1, 2), "minecraft:stone", 1, within=40),
            Wait(16), Snapshot("rest"), Unchanged("before", block_entities=True),
            Still(timeout=20),
            Expect((1, 0, 0), {"lit": "true"}, within=2, name="lit"),
            Holds((0, 0, 0), "minecraft:stone", 1, within=4, name="pulled"),
            Expect((1, 0, 0), block="minecraft:shulker_box", within=10, name="placed"),
            Lying((1, 0, -2), (6, 1, 2), "minecraft:stone", 1, within=40,
                  name="spilled"),
            Still(timeout=30, name="settled"),
            Put((0, 1, 0), "minecraft:iron_ingot", 3, slot=2),
            Drop((0, 0, 0), "minecraft:iron_ingot", 5)]))

    def test_each_verb_is_exactly_one_of_its_lengths(self):
        for verb, lengths in self.LENGTHS:
            short = self.SHORT[verb]
            self.assertEqual(len(short), lengths[0], verb)
            forms = [short] + ([short + ("named",)] if len(lengths) == 2 else [])
            for form in forms:
                with self.subTest(verb=verb, length=len(form)):
                    compiled = sc.compile_rig_steps([("snapshot", "before"), form])
                    self.assertEqual(len(compiled.steps), 2)
            for length in (lengths[0] - 1, lengths[-1] + 1):
                bad = (short + ("named", "again"))[:length]
                with self.subTest(verb=verb, length=length):
                    with self.assertRaises(NBTError) as caught:
                        sc.compile_rig_steps([("snapshot", "before"), bad])
                    self.assertIn(f"rig step 1, {verb!r}, is {self.SAID[lengths]} "
                                  f"long, not {length}", str(caught.exception))

    def test_a_verb_it_does_not_have_is_refused_naming_the_fourteen(self):
        listed = ("a rig's verbs are wake, use, press, drop, delay, expect, put, holds, "
                  "block, lies, wait, snapshot, unchanged, still")
        for step in (("pulse", (0, 0, 0), 4), ("lying", (0, 0, 0), (1, 1, 1), None, 0, 0),
                     ("sample", (0, 0, 0)), ("Wake", 0), ("time", 13000)):
            with self.subTest(verb=step[0]):
                with self.assertRaises(NBTError) as caught:
                    sc.compile_rig_steps([("wake", 0), step])
                self.assertIn(f"rig step 1 names the verb {step[0]!r}", str(caught.exception))
                self.assertIn(listed, str(caught.exception))

    def test_a_long_form_names_its_measure_and_unchanged_compares_block_entities(self):
        lever, lamp = (-1, 1, 0), (1, 0, 0)
        scenario = sc.compile_rig_steps([
            ("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"),
            ("expect", lamp, {"lit": "false"}, 0), ("holds", (0, 0, 0), None, 0, 0),
            ("use", lever), ("delay", lever, {"powered": "true"}, lamp, {"lit": "true"}, 2),
            ("holds", (0, 0, 0), "minecraft:stone", 1, 4, "pulled"),
            ("delay", lever, {"powered": "true"}, lamp, {"lit": "true"}, 2),
            ("lies", (0, 0, 0), (2, 1, 2), None, 0, 0, "spilled"),
            ("block", (1, 0, 0), "minecraft:shulker_box", 10, "placed"),
            ("expect", lamp, {"lit": "true"}, 0, "lit")])
        self.assertEqual([step.measure for step in scenario.steps if step.measure],
                         ["delay_1", "pulled", "delay_2", "spilled", "placed", "lit"])
        self.assertEqual(scenario.steps[2], Unchanged("rest", block_entities=True))
        for name in (None, "Lit", "", 3):
            with self.subTest(name=name):
                with self.assertRaises(NBTError) as caught:
                    sc.compile_rig_steps([("wake", 0),
                                          ("expect", lamp, {"lit": "true"}, 2, name)])
                self.assertIn("rig step 1: name", str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            sc.compile_rig_steps([
                ("wake", 0), ("holds", (0, 0, 0), None, 0, 0, "delay_1"),
                ("delay", lever, {"powered": "true"}, lamp, {"lit": "true"}, 2)])
        self.assertIn("names two observations 'delay_1'", str(caught.exception))

    def test_a_phase_one_rig_compiles_to_the_steps_the_game_was_given(self):
        """Every rig ``parts.json`` vendored compiles, through the thirteen
        verbs, to the scenario whose digest the fixture holds for it, so no
        verdict pinned to a rig's scenario has moved; and a verb format 2
        added, appended to one, moves its digest as any step does."""
        built = {rig.id: rig for rig in rigs.cases()}
        records = shipped("parts.json")["cases"]
        self.assertGreaterEqual(len(records), 54)
        for record in records:
            with self.subTest(rule=record["rule"]):
                self.assertIn(record["rule"], built, "a vendored record names a rig "
                              "the rigs module no longer builds")
                steps = built[record["rule"]].steps
                self.assertEqual(sc.compile_rig_steps(steps).digest(), record["scenario"])
                self.assertNotEqual(sc.compile_rig_steps(steps + (("wait", 1),)).digest(),
                                    record["scenario"])


# --------------------------------------------------------------------------
# Format 3: Still, and the poses it gives
# --------------------------------------------------------------------------

#: The scenario digests the game was given for LampSwitch's ``on_off`` and
#: HopperRun's ``carry``, as ``amenities.json`` and ``itemways.json`` record
#: them: format 3 moves neither.
ON_OFF_DIGEST = "e7f30f8e7346833b02e1be398890b9e8b2730d7ac8e17655dfb240b33b1bd408"
CARRY_DIGEST = "91845595bdc6da90684d227a8e4bd383f5744c4d5b4563b6adc562fffe17a704"


class StillTests(unittest.TestCase):
    """:class:`Still`, format 3's one step: a value with a timeout and an
    optional name, no cell, an observation and never a stimulus, which a
    scenario names once among its observations and which moves no digest
    of a scenario that does not hold it."""

    def test_it_is_a_value_equal_and_hashable_by_its_fields(self):
        self.assertEqual(Still(timeout=20), Still(timeout=20))
        self.assertNotEqual(Still(timeout=20), Still(timeout=21))
        self.assertNotEqual(Still(timeout=20), Still(timeout=20, name="out"))
        self.assertNotEqual(Still(timeout=20), Wait(20))
        self.assertEqual(len({Still(timeout=20), Still(timeout=20),
                              Still(timeout=20, name="out")}), 2)
        step = Still(timeout=40, name="extended")
        self.assertEqual((step.timeout, step.name, step.measure, step.op, step.stimulus),
                         (40, "extended", "extended", "still", False))
        self.assertIsNone(Still(timeout=0).measure)
        self.assertIs(copy.deepcopy(step), step)
        self.assertEqual(pickle.loads(pickle.dumps(step)), step)
        with self.assertRaises(AttributeError):
            step.extra = 1
        self.assertEqual(eval(repr(step), vars(sc)), step)
        self.assertEqual(repr(Still(timeout=20)), "Still(timeout=20)")

    def test_it_writes_its_json_its_name_left_out_at_none(self):
        self.assertEqual(Still(timeout=20).to_json(), ["still", {"timeout": 20}])
        self.assertEqual(Still(timeout=20, name="out").to_json(),
                         ["still", {"name": "out", "timeout": 20}])
        for step in (Still(timeout=0), Still(timeout=240000, name="settled")):
            with self.subTest(step=step):
                data = json.loads(json.dumps(step.to_json()))
                self.assertEqual(Step.from_json(data), step)
                self.assertEqual(Still.from_json(data), step)
        refusal(self, lambda: Still.from_json(["wait", {"ticks": 3}]),
                "describes a Wait, not a Still")
        refusal(self, lambda: Step.from_json(["still", {}]),
                "step 'still' needs the parameter 'timeout'")
        refusal(self, lambda: Step.from_json(["still", {"timeout": 2, "at": [0, 0, 0]}]),
                "step 'still' has no parameter 'at' in scenario format 5")

    def test_its_refusals_name_its_field(self):
        for value in (240001, -1, True, 2.0, "20", None):
            with self.subTest(timeout=value):
                refusal(self, lambda: Still(timeout=value),
                        f"Still: timeout is a whole number from 0 to 240000, not "
                        f"{value!r}")
        for value in ("Out", "", 3):
            with self.subTest(name=value):
                refusal(self, lambda: Still(timeout=1, name=value), "Still: name")
        with self.assertRaises(TypeError):
            Still(20)

    def test_it_names_no_cell_and_holds_one_tick_past_its_timeout(self):
        step = Still(timeout=20)
        self.assertEqual(step.cells(), ())
        self.assertEqual(step._span(), (21, 0))
        scenario = Scenario("s", [Wake(), Use("lever"), step])
        self.assertEqual(scenario.cells(), ("lever",))
        self.assertEqual(scenario.resolved({"lever": (0, 1, 0)}).steps[2], step)
        self.assertEqual(scenario.resolved({"lever": (0, 1, 0)})
                         .mapped(lambda c: (c[0] + 1, c[1], c[2])).steps[2], step)
        self.assertEqual(scenario.length(), 20 + 21)

    def test_it_is_an_observation_and_no_stimulus(self):
        self.assertIn(Still, sc._OBSERVATIONS)
        self.assertNotIn(Still, sc.STIMULI)
        self.assertIn("still", sc._OBSERVATION_OPS)
        self.assertNotIn("still", sc._STIMULUS_OPS)
        self.assertEqual(sc.TRAVELS, ("extend", "retract"))
        self.assertEqual(sc.SCENARIO_FORMAT, 5)

    def test_a_format_two_scenarios_digest_is_what_it_was(self):
        on_off, = LampSwitch(casing="minecraft:stone").scenarios()
        carry, = HopperRun(casing="minecraft:stone").scenarios()
        self.assertEqual((on_off.name, on_off.digest()), ("on_off", ON_OFF_DIGEST))
        self.assertEqual((carry.name, carry.digest()), ("carry", CARRY_DIGEST))
        joined = Scenario("on_off", on_off.steps + (Still(timeout=20),))
        self.assertNotEqual(joined.digest(), ON_OFF_DIGEST)

    def test_a_scenario_of_a_still_digests_apart_from_another_timeout(self):
        def scenario(timeout, name=None):
            return Scenario("s", [Wake(), Use((0, 1, 0)),
                                  Still(timeout=timeout, name=name), Snapshot("out")])
        self.assertEqual(scenario(20).digest(), scenario(20).digest())
        self.assertNotEqual(scenario(20).digest(), scenario(21).digest())
        self.assertNotEqual(scenario(20).digest(), scenario(20, "out").digest())
        text = json.dumps({"steps": [step.to_json() for step in scenario(20).steps]},
                          sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        self.assertEqual(scenario(20).digest(), hashlib.sha256(
            b"heaton-voxel scenario 1\n" + text.encode("ascii")).hexdigest())

    def test_two_observations_named_alike_one_a_still_are_refused(self):
        for steps in ([Still(timeout=1, name="out"),
                       Expect((0, 0, 0), {"lit": "true"}, name="out")],
                      [Still(timeout=1, name="out"), Still(timeout=2, name="out")],
                      [Holds((0, 0, 0), None, 0, name="out"),
                       Still(timeout=2, name="out")]):
            with self.subTest(steps=steps):
                refusal(self, lambda: Scenario("s", steps),
                        "scenario 's' names two observations 'out'")
        # Unnamed, two may stand in one scenario, as two unnamed Expects may.
        Scenario("s", [Still(timeout=1), Still(timeout=1)])


class GrowTests(unittest.TestCase):
    """:class:`Grow`, format 4's step: random ticks for a box, op
    ``random_tick``, a stimulus. Its corners are kept low and high as
    :class:`Lying` keeps them, its ``until`` is ``(cell, block id)``, and
    it maps, resolves and writes as every step does."""

    UNTIL = ((1, 1, 0), "minecraft:attached_pumpkin_stem")

    def test_it_writes_its_json_and_reads_it_back(self):
        plain = Grow((0, 4, 2), (0, 2, 0), 40)
        self.assertEqual(plain.to_json(), ["random_tick", {"from": [0, 2, 0], "ticks": 40,
                                                           "to": [0, 4, 2]}])
        until = Grow((0, 1, 0), (2, 2, 0), 600, until=self.UNTIL)
        self.assertEqual(until.to_json(), ["random_tick", {
            "from": [0, 1, 0], "ticks": 600, "to": [2, 2, 0],
            "until": {"at": [1, 1, 0], "block": "minecraft:attached_pumpkin_stem"}}])
        for step in (plain, until, Grow("bed", "top", 2, until=("stem", "minecraft:stone"))):
            with self.subTest(step=step):
                data = json.loads(json.dumps(step.to_json()))
                self.assertEqual(Step.from_json(data), step)
                self.assertEqual(Grow.from_json(data), step)
                self.assertEqual(list(data[1]), sorted(data[1]))
                self.assertEqual(eval(repr(step), vars(sc)), step)
                self.assertEqual(pickle.loads(pickle.dumps(step)), step)
        self.assertEqual((until.low, until.high, until.ticks, until.until),
                         ((0, 1, 0), (2, 2, 0), 600, self.UNTIL))
        self.assertIsNone(plain.until)

    def test_its_refusals_name_its_field(self):
        # A growth of 1 ends in the tick after its step without ticking it.
        for value in (0, 1, 240001, True, 2.0, None):
            with self.subTest(ticks=value):
                refusal(self, lambda: Grow((0, 0, 0), (0, 1, 0), value),
                        f"Grow: ticks is a whole number from 2 to 240000, not {value!r}")
        self.assertEqual(Grow((0, 0, 0), (0, 1, 0), 2).ticks, 2)
        self.assertEqual(Grow((0, 0, 0), (0, 1, 0), 240000).ticks, 240000)
        # An until block the game lacks is refused here, with the nearest
        # spellings, not by the driver inside a launched game.
        with self.assertRaises(IllegalBlock) as caught:
            Grow((0, 0, 0), (0, 1, 0), 5, until=((0, 1, 0), "minecraft:pumkin"))
        self.assertIn("Grow: until's block: minecraft:pumkin is not a block the game has",
                      str(caught.exception))
        self.assertEqual(caught.exception.suggestions[0], "minecraft:pumpkin")
        refusal(self, lambda: Step.from_json(["random_tick", {
            "from": [0, 0, 0], "to": [0, 0, 0], "ticks": 5,
            "until": {"at": [0, 0, 0], "block": "minecraft:not_a_block"}}]),
                "minecraft:not_a_block is not a block the game has")
        refusal(self, lambda: Grow("Bed", (0, 1, 0), 1), "Grow: low")
        refusal(self, lambda: Grow((0, 0, 0), (0, 1), 1), "Grow: high")
        for until in ((0, 0, 0), "stem", ((0, 0, 0),), {"at": (0, 0, 0)}):
            with self.subTest(until=until):
                refusal(self, lambda: Grow((0, 0, 0), (0, 1, 0), 1, until=until),
                        "Grow: until is (cell, block id)")
        refusal(self, lambda: Grow((0, 0, 0), (0, 1, 0), 1, until=((0, 0, 0), "stone")),
                "Grow: until's block is an id of the form namespace:path")
        refusal(self, lambda: Grow((0, 0, 0), (0, 1, 0), 1, until=((0, 0), "minecraft:a")),
                "Grow: until's cell")
        refusal(self, lambda: Step.from_json(["random_tick", {"from": [0, 0, 0],
                                                              "to": [0, 0, 0]}]),
                "step 'random_tick' needs the parameter 'ticks'")
        refusal(self, lambda: Step.from_json(["random_tick", {
            "from": [0, 0, 0], "to": [0, 0, 0], "ticks": 1, "until": [[0, 0, 0], "a:b"]}]),
                "its until is a JSON object of 'at' and 'block'")
        refusal(self, lambda: Step.from_json(["random_tick", {
            "from": [0, 0, 0], "to": [0, 0, 0], "ticks": 1, "every": 2}]),
                "step 'random_tick' has no parameter 'every' in scenario format 5")

    def test_it_is_a_stimulus_that_runs_beside_the_steps(self):
        step = Grow((0, 1, 0), (1, 1, 2), 40)
        self.assertTrue(step.stimulus)
        self.assertIn(Grow, sc.STIMULI)
        self.assertIn("random_tick", sc._STIMULUS_OPS)
        self.assertNotIn(Grow, sc._OBSERVATIONS)
        self.assertIsNone(step.measure)
        self.assertEqual(step._span(), (0, 40))
        self.assertEqual(Scenario("g", [Wake(), step, Wait(8)]).length(), 20 + 40)
        self.assertEqual(Scenario("g", [Wake(), step, Wait(80)]).length(), 20 + 80)
        # Held by the at-rest rule as any stimulus: after a Wake(changes=0).
        layout = lamp_line()
        refusal(self, lambda: sc.compile_cases("r", "parts", layout, [Scenario("g", [step])],
                                               frames=(("south", False),)),
                "is a stimulus before a Wake(changes=0)")
        woken = sc.compile_cases("r", "parts", layout, [Scenario("g", [Wake(), step])],
                                 frames=(("south", False),))
        self.assertEqual(len(woken), 1)

    def test_corners_are_kept_low_and_high_and_ports_resolve(self):
        self.assertEqual(Grow((2, 0, 3), (0, 4, 1), 5), Grow((0, 0, 1), (2, 4, 3), 5))
        ported = Grow((9, 9, 9), "spill", 5, until=("stem", "minecraft:stone"))
        self.assertEqual((ported.low, ported.high), ((9, 9, 9), "spill"))
        self.assertEqual(set(ported.cells()), {(9, 9, 9), "spill", "stem"})
        resolved, = Scenario("g", [ported]).resolved(
            {"spill": (0, 2, 0), "stem": (1, 1, 1)}).steps
        self.assertEqual((resolved.low, resolved.high, resolved.until),
                         ((0, 2, 0), (9, 9, 9), ((1, 1, 1), "minecraft:stone")))
        self.assertEqual(Grow((0, 0, 0), (1, 1, 1), 2).cells(), ((0, 0, 0), (1, 1, 1)))

    def test_it_turns_through_all_eight_frames(self):
        """Compiled through each frame, a Grow's corners and its until cell
        go where a Use at each of those cells goes, the corners taken low
        and high again, its block and ticks as given, and the turned step
        writes and reads back."""
        low, high, until = (0, 1, 0), (5, 1, 2), (3, 1, 2)
        scenario = Scenario("grow", [Wake(), Use(low), Use(high), Use(until),
                                     Grow(high, low, 40, until=(until, "minecraft:pumpkin"))])
        cases = sc.compile_cases("bench.grow", "bench", lamp_line(), [scenario])
        self.assertEqual([(c.facing, c.mirrored) for c in cases], list(FRAMES))
        for case in cases:
            with self.subTest(frame=(case.facing, case.mirrored)):
                _, a, b, c, grow = case.scenario.steps
                self.assertEqual(grow.low, tuple(map(min, a.at, b.at)))
                self.assertEqual(grow.high, tuple(map(max, a.at, b.at)))
                self.assertEqual(grow.until, (c.at, "minecraft:pumpkin"))
                self.assertEqual(grow.ticks, 40)
                self.assertEqual(Step.from_json(json.loads(json.dumps(grow.to_json()))),
                                 grow)
                self.assertEqual(case.local.steps[4], scenario.steps[4])
        self.assertEqual(len({case.scenario.steps[4] for case in cases}), 8)

    def test_a_scenario_without_one_digests_as_it_did(self):
        """Format 4 adds a step and moves no digest: a scenario written in
        earlier formats' steps digests to what the fixtures hold (held for
        every committed record by ``tests/test_probe_machines.py``), and a
        Grow joined to one moves it, as any step does."""
        on_off, = LampSwitch(casing="minecraft:stone").scenarios()
        self.assertEqual(on_off.digest(), ON_OFF_DIGEST)
        joined = Scenario("on_off", on_off.steps + (Grow((0, 0, 0), (0, 0, 0), 2),))
        self.assertNotEqual(joined.digest(), ON_OFF_DIGEST)


class PoseTests(unittest.TestCase):
    """:meth:`Scenario.poses`: a snapshot is a pose where the nearest
    earlier step that is neither a snapshot nor an observation read at once
    is a :class:`Still`, so every step between them is done in the tick the
    Still ends."""

    LEVER, LAMP = (0, 1, 0), (1, 1, 0)

    def test_a_snapshot_right_after_a_still_is_a_pose(self):
        scenario = Scenario("s", [Wake(), Use(self.LEVER),
                                  Still(timeout=20, name="extended"), Snapshot("out")])
        self.assertEqual(scenario.poses(), ((2, 3, "out"),))

    def test_observations_read_at_once_may_stand_between(self):
        at_once = (Expect(self.LAMP, {"lit": "true"}),
                   Expect(self.LAMP, block="minecraft:redstone_lamp", name="lit"),
                   Unchanged("rest"), Holds((0, 0, 0), None, 0),
                   Lying((0, 0, 0), (1, 1, 1), None, 0), Snapshot("between"))
        for step in at_once:
            with self.subTest(step=step):
                scenario = Scenario("s", [Snapshot("rest"), Use(self.LEVER),
                                          Still(timeout=20), step, Snapshot("out")])
                found = scenario.poses()
                self.assertEqual(found[-1], (2, 4, "out"))
                if isinstance(step, Snapshot):
                    self.assertEqual(found, ((2, 3, "between"), (2, 4, "out")))
        scenario = Scenario("s", [Use(self.LEVER), Still(timeout=20),
                                  Expect(self.LAMP, {"lit": "true"}),
                                  Holds((0, 0, 0), None, 0), Snapshot("a"),
                                  Snapshot("b")])
        self.assertEqual(scenario.poses(), ((1, 4, "a"), (1, 5, "b")))

    def test_a_step_that_holds_or_works_the_machine_breaks_it(self):
        between = (Wait(1), Use(self.LEVER), Wake(),
                   Expect(self.LAMP, {"lit": "true"}, within=5),
                   WaitUntil(self.LAMP, {"lit": "true"}, timeout=8, name="lit"),
                   Holds((0, 0, 0), None, 0, within=3),
                   Lying((0, 0, 0), (1, 1, 1), None, 0, within=1),
                   Sample([self.LAMP], every=1, ticks=4, name="clock"),
                   Pulse(self.LEVER, 2))
        for step in between:
            with self.subTest(step=step):
                scenario = Scenario("s", [Use(self.LEVER), Still(timeout=20), step,
                                          Snapshot("out")])
                self.assertEqual(scenario.poses(), ())

    def test_a_scenario_without_a_still_has_none(self):
        self.assertEqual(toggle().poses(), ())
        self.assertEqual(Scenario("s", [Snapshot("first"), Wake()]).poses(), ())
        on_off, = LampSwitch(casing="minecraft:stone").scenarios()
        self.assertEqual(on_off.poses(), ())

    def test_indices_and_names_in_step_order(self):
        """The bridge's shape (``pistons._toggle``): a snapshot one tick after the use is
        no pose, being read while the deck moves; the two after each Still
        are."""
        lever, deck = self.LEVER, (0, 3, 1)
        scenario = Scenario("toggle", [
            Wake(), Use(lever), Wait(1), Snapshot("mid"),
            Still(timeout=40, name="extended"),
            Expect(deck, block="minecraft:slime_block"), Snapshot("out"),
            Use(lever), Still(timeout=40, name="retracted"), Snapshot("back")])
        self.assertEqual(scenario.poses(), ((4, 6, "out"), (8, 9, "back")))

    def test_a_rigs_steps_compile_to_the_same_poses(self):
        scenario = sc.compile_rig_steps([
            ("wake", 0), ("use", self.LEVER), ("still", 20, "extended"),
            ("block", self.LAMP, "minecraft:piston_head", 0), ("snapshot", "out"),
            ("use", self.LEVER), ("still", 20, "retracted"),
            ("block", self.LAMP, "minecraft:air", 0, "arm_gone"), ("snapshot", "back")])
        self.assertEqual(scenario.poses(), ((2, 4, "out"), (6, 8, "back")))
        self.assertEqual([step.measure for step in scenario.steps if step.measure],
                         ["extended", "retracted", "arm_gone"])


# --------------------------------------------------------------------------
# Format 2: layouts with contents, and ticker order
# --------------------------------------------------------------------------

FLOOR = "minecraft:smooth_stone"
HOPPER_EAST = "minecraft:hopper[enabled=true,facing=east]"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"


def hopper_holds() -> Contents:
    """What :func:`stocked`'s hopper holds: three iron ingots, at the
    cooldown the game leaves an idle hopper holding."""
    return Contents.hopper([Stack("iron_ingot", 3)], cooldown=0)


def frame_holds() -> Occupant:
    """:func:`stocked`'s item frame: hung on the block to its north, holding
    an iron ingot turned 3."""
    return Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)


def cart_holds() -> Occupant:
    """:func:`stocked`'s hopper minecart, holding 64 iron ingots."""
    return Occupant.minecart("hopper", [Stack("iron_ingot", 64)])


def stocked(data_version: int = DV, *, entities: bool = True) -> Schematic:
    """A 2x2x2 layout holding contents, each block entity and entity what
    the contents values write at ``data_version`` (``Contents.nbt``,
    ``Occupant.nbt``): smooth stone under a hopper facing east into an
    empty chest, the hopper holding :func:`hopper_holds`; and, where
    ``entities``, :func:`frame_holds` hung on the chest's south face at
    ``(1, 1, 1)`` and :func:`cart_holds` on the floor at ``(0, 1, 1)``."""
    layout = Schematic.new(2, 2, 2, data_version)
    for x in range(2):
        for z in range(2):
            layout.set_block(x, 0, z, BlockState(FLOOR))
    layout.set_block(0, 1, 0, BlockState.parse(HOPPER_EAST))
    layout.set_block(1, 1, 0, BlockState.parse(CHEST))
    layout.block_entities[(0, 1, 0)] = hopper_holds().nbt(data_version)
    layout.block_entities[(1, 1, 0)] = Contents.chest().nbt(data_version)
    if entities:
        layout.entities.append(frame_holds().nbt(data_version, cell=(1, 1, 1)))
        layout.entities.append(cart_holds().nbt(data_version, cell=(0, 1, 1)))
    return layout


def stocked_tails() -> tuple:
    """``(block_entities, entities)``: the tails :func:`stocked`'s layout
    text carries, each made here from the values themselves."""
    frame, cart = frame_holds(), cart_holds()
    return ({(0, 1, 0): f"minecraft:hopper {hopper_holds().canonical()}",
             (1, 1, 0): f"minecraft:chest {Contents.chest().canonical()}"},
            [((1, 1, 1), f"{frame.kind} north {frame.canonical()}"),
             ((0, 1, 1), f"{cart.kind} - {cart.canonical()}")])


def refusal(test, call, *words) -> str:
    """The NBTError ``call()`` raises, each of ``words`` held to be in it."""
    with test.assertRaises(NBTError) as caught:
        call()
    message = str(caught.exception)
    for word in words:
        test.assertIn(word, message)
    return message


class ContentsCaseTests(unittest.TestCase):
    """Layouts holding block entities and entities, built here as the
    contents values write them at 26.4 (``Contents.nbt``,
    ``Occupant.nbt``): a layout digests to what its contents hold as the
    game reads them (``Contents.read``, ``Occupant.read``), a raw read or
    one at a DataVersion nothing was read from the game at is refused
    naming it, the contents turn with the layout through the eight frames,
    and a put or a count is made of a container of the layout, refused
    otherwise in the words a case gives. Each refusal is held beside the
    layout or case one field away, which is taken."""

    def test_a_layout_digests_what_its_contents_hold(self):
        """``schematic_digest`` is the layout text's digest with each block
        entity's tail its kind and canonical text and each entity's its
        kind, the side a frame hangs on (``-`` for a cart) and its
        canonical text, anchored where it stands: the identity a circuit's
        ``layout_digest`` keeps, held here on values the contents module
        wrote. The tails and the text are this library's own."""
        layout = stocked()
        cells = sc.layout_cells(layout)
        self.assertEqual(list(cells), [(0, 0, 0), (1, 0, 0), (0, 0, 1), (1, 0, 1),
                                       (0, 1, 0), (1, 1, 0)])
        tails, anchors = stocked_tails()
        expected = layout_digest(cells, block_entities=tails, entities=anchors)
        self.assertEqual(sc.schematic_digest(layout), expected)
        lines = layout_text(cells, block_entities=tails, entities=anchors).splitlines()
        self.assertEqual(lines[0], "heaton-voxel circuit layout 2")
        self.assertEqual([line.split(" ", 5)[:5] for line in lines[-4:]],
                         [["block_entity", "0", "1", "0", "minecraft:hopper"],
                          ["block_entity", "1", "1", "0", "minecraft:chest"],
                          ["entity", "0", "1", "1", cart_holds().kind],
                          ["entity", "1", "1", "1", frame_holds().kind]])
        # Each part of what it holds moves the pin.
        for change in (lambda s: s.block_entities.__setitem__(
                           (0, 1, 0), Contents.hopper(cooldown=0).nbt(DV)),
                       lambda s: s.entities.pop(),
                       lambda s: s.entities.__setitem__(0, frame_holds().with_on(
                           "south").nbt(DV, cell=(1, 1, 1)))):
            moved = stocked()
            change(moved)
            self.assertNotEqual(sc.schematic_digest(moved), expected)
        # Its floor alone, which keeps no block entity, is the layout of
        # format 1 it always was; its hopper and chest with nothing stored
        # for them are refused (test_a_block_that_keeps_a_block_entity_holds_one).
        bare = stocked(entities=False)
        bare.block_entities.clear()
        for cell in ((0, 1, 0), (1, 1, 0)):
            bare.set_block(*cell, BlockState("minecraft:air"))
        floor = sc.layout_cells(bare)
        self.assertEqual(list(floor), list(cells)[:4])
        self.assertEqual(sc.schematic_digest(bare), layout_digest(floor))
        self.assertEqual(layout_text(floor).splitlines()[0], "heaton-voxel circuit layout 1")

    def test_the_pin_is_of_what_is_meant_not_of_a_games_bytes(self):
        """The block entities 26.2 stores, read at 26.2, pin the layout 26.4's
        pin: a layout's digest says what it holds, which both games read
        alike, never the bytes either writes. The renderings differ, which
        ``rendering_digest`` says (below)."""
        older, newer = stocked(4903, entities=False), stocked(DV, entities=False)
        self.assertEqual(sc.schematic_digest(older), sc.schematic_digest(newer))
        furnace = {version: Schematic.new(1, 1, 1, version) for version in (4903, DV)}
        for version, layout in furnace.items():
            layout.set_block(0, 0, 0, BlockState("minecraft:furnace"))
            layout.block_entities[(0, 0, 0)] = Contents.furnace(
                input=Stack("raw_iron", 8)).nbt(version)
        self.assertNotEqual(to_snbt(furnace[4903].block_entities[(0, 0, 0)]),
                            to_snbt(furnace[DV].block_entities[(0, 0, 0)]))
        self.assertEqual(sc.schematic_digest(furnace[4903]),
                         sc.schematic_digest(furnace[DV]))
        self.assertNotEqual(sc.rendering_digest(furnace[4903]),
                            sc.rendering_digest(furnace[DV]))

    def test_the_contents_are_read_as_copies_in_order(self):
        layout = stocked()
        expected = sc.schematic_digest(layout)
        held = sc.layout_block_entities(layout)
        self.assertEqual(list(held), [(0, 1, 0), (1, 1, 0)])
        self.assertEqual({cell: to_snbt(tag) for cell, tag in held.items()},
                         {cell: to_snbt(tag) for cell, tag in layout.block_entities.items()})
        held[(0, 1, 0)]["TransferCooldown"] = TagInt(5)
        standing = sc.layout_entities(layout)
        self.assertEqual([to_snbt(tag) for tag in standing],
                         [to_snbt(tag) for tag in layout.entities])
        standing[0]["Facing"] = TagByte(2)
        standing.pop()
        self.assertEqual(sc.schematic_digest(layout), expected)
        backward = stocked()
        backward.block_entities = dict(reversed(list(backward.block_entities.items())))
        self.assertEqual(list(sc.layout_block_entities(backward)), [(0, 1, 0), (1, 1, 0)])
        self.assertEqual(sc.schematic_digest(backward), expected)
        for call in (sc.layout_block_entities, sc.layout_entities, sc.rendering_digest):
            with self.assertRaises(TypeError):
                call({(0, 0, 0): BlockState(FLOOR)})

    def test_a_raw_read_is_refused_naming_each(self):
        """A block entity or an entity holding what its value would not
        write reads raw, and no layout pins a raw read: the refusal names
        every one, where it stands and that no case here reads it."""
        layout = stocked()
        layout.block_entities[(0, 1, 0)]["unread"] = TagByte(1)
        layout.entities[0]["unread"] = TagByte(1)
        message = refusal(self, lambda: sc.schematic_digest(layout),
                          "the block entity at (0, 1, 0) is a minecraft:hopper block "
                          "entity as stored at DataVersion 5141, which no case here reads",
                          "the entity at (1, 1, 1) is a minecraft:item_frame as stored "
                          "at DataVersion 5141, which no case here reads")
        self.assertNotIn("(1, 1, 0)", message)
        pig = stocked(entities=False)
        pig.entities.append(TagCompound({"id": TagString("minecraft:pig")}))
        refusal(self, lambda: sc.schematic_digest(pig), "entity 0 does not read",
                "'Pos'")
        nameless = stocked(entities=False)
        nameless.block_entities[(1, 1, 0)] = TagCompound({"Items": TagList([], 10)})
        refusal(self, lambda: sc.schematic_digest(nameless),
                "the block entity at (1, 1, 0) does not read", "'id'")
        # Refused at both of a case's compile paths, naming the rule.
        refusal(self, lambda: sc.compile_cases("stocked", "bench", layout,
                                               [Scenario("s", [Wake()])]),
                "rule stocked: ", "which no case here reads")
        self.assertEqual(len(sc.compile_cases("stocked", "bench", stocked(),
                                              [Scenario("s", [Wake()])],
                                              frames=FRAMES[:1])), 1)

    def test_a_dataversion_nothing_was_read_at_is_refused(self):
        """What a block entity holds was read from the game at 26.2, 26.3
        and 26.4, and an entity only inside 26.4's test server: anything
        stored at another DataVersion is refused, naming where it was read:
        at 26.3's an entity is refused while the block entities beside it
        are read."""
        older = stocked(DV, entities=False)
        older.data_version = 4671
        refusal(self, lambda: sc.schematic_digest(older),
                "the block entity at (0, 1, 0) is a hopper stored at DataVersion "
                "4671, and what a hopper holds was read from the game only at "
                "DataVersion 4903 (26.2), 5023 (26.3), 5136 (26.4) and 5141 (26.4.1)",
                "the block entity at (1, 1, 0) is a chest stored at DataVersion 4671")
        framed = stocked(5023, entities=False)
        framed.entities.append(frame_holds().nbt(DV, cell=(1, 1, 1)))
        message = refusal(
            self, lambda: sc.schematic_digest(framed),
            "the entity at (1, 1, 1) is an item frame stored at DataVersion "
            "5023, and what an item frame holds was read from the game only at "
            "DataVersion 5141 (26.4.1), inside its test server")
        self.assertNotIn("the block entity at", message)
        framed.entities.clear()
        self.assertEqual(sc.schematic_digest(framed),
                         sc.schematic_digest(stocked(DV, entities=False)))

    def test_a_block_entity_is_the_one_its_block_holds(self):
        cases = (
            ((0, 0, 0), "the block entity at (0, 0, 0) is a chest, and the "
                        "minecraft:smooth_stone there holds no block entity"),
            ((0, 1, 0), "the block entity at (0, 1, 0) is a chest, and the "
                        "minecraft:hopper there holds a hopper"),
            ((1, 1, 1), "the block entity at (1, 1, 1) stands in a cell the layout "
                        "holds no block in"),
        )
        for cell, words in cases:
            with self.subTest(cell=cell):
                layout = stocked(entities=False)
                layout.block_entities[cell] = Contents.chest().nbt(DV)
                refusal(self, lambda: sc.schematic_digest(layout), words)
        copper = stocked(entities=False)
        copper.set_block(1, 1, 0, BlockState("minecraft:copper_chest"))
        self.assertNotEqual(sc.schematic_digest(copper),
                            sc.schematic_digest(stocked(entities=False)))

    def test_a_block_that_keeps_a_block_entity_holds_one(self):
        """A block that keeps a block entity, stored with none, is refused,
        naming its cell and state: the game places a layout's block with no
        block entity data and makes it a fresh one (``StructureTemplate``
        and ``LevelChunk.setBlockState``, javap 26.3), so a hopper stored
        bare and one stored with the template's fresh hopper would place
        alike and digest apart. Every such cell is named, the comparator's,
        which holds no items, too, and at both of a case's compile paths,
        naming the rule. A moving piston keeps one the game never makes
        (``MovingPistonBlock.newBlockEntity``, javap 26.3), so placed bare
        it stands as its layout says, and its blocks alone pin it. The
        words and the layout text are this library's own."""
        def standing(block, held=None) -> Schematic:
            """Stone under ``block``, stored with ``held``'s block entity."""
            layout = Schematic.new(1, 2, 1, DV)
            layout.set_block(0, 0, 0, BlockState("minecraft:stone"))
            layout.set_block(0, 1, 0, BlockState.parse(block))
            if held is not None:
                layout.set_block_entity(0, 1, 0, held.nbt(DV))
            return layout

        lone = standing("minecraft:hopper[enabled=true,facing=down]")
        words = ("(0, 1, 0) holds minecraft:hopper[enabled=true,facing=down], whose block "
                 "keeps a block entity, and none is stored: placing the layout makes it "
                 "a fresh one, and no pin would say what that holds")
        refusal(self, lambda: sc.schematic_digest(lone), words)
        fresh = standing("minecraft:hopper[enabled=true,facing=down]", Contents.hopper())
        self.assertEqual(sc.schematic_digest(fresh), layout_digest(
            sc.layout_cells(fresh),
            block_entities={(0, 1, 0): f"minecraft:hopper {Contents.hopper().canonical()}"}))
        # Each bare one named, in (y, z, x) order, beside what else is refused.
        bare = stocked(entities=False)
        bare.block_entities.clear()
        bare.set_block(1, 0, 1, BlockState.parse(
            "minecraft:comparator[facing=north,mode=compare,powered=false]"))
        bare.entities.append(TagCompound({"id": TagString("minecraft:pig")}))
        message = refusal(self, lambda: sc.schematic_digest(bare),
                          "(1, 0, 1) holds minecraft:comparator[facing=north,mode=compare,"
                          "powered=false], whose block keeps a block entity, and none is "
                          "stored", f"(0, 1, 0) holds {HOPPER_EAST}, whose block keeps",
                          f"(1, 1, 0) holds {CHEST}, whose block keeps",
                          "entity 0 does not read")
        self.assertLess(message.index("(1, 0, 1) holds"), message.index("(0, 1, 0) holds"))
        self.assertLess(message.index("(0, 1, 0) holds"), message.index("(1, 1, 0) holds"))
        refusal(self, lambda: sc.compile_cases("lone", "bench", lone,
                                               [Scenario("s", [Wake()])]),
                "rule lone: ", words)
        case = sc.compile_cases("fresh", "bench", fresh, [Scenario("s", [Wake()])],
                                frames=FRAMES[:1])[0]
        refusal(self, lambda: Case("lone", "bench", "south", False, case.pin, lone,
                                   case.placed, case.local, case.scenario, "pass"),
                "case lone: ", words)
        # The moving piston, the one the game makes none for.
        moving = standing("minecraft:moving_piston")
        self.assertEqual(sc.schematic_digest(moving), layout_digest(sc.layout_cells(moving)))

    def test_the_contents_turn_with_the_layout_in_every_frame(self):
        """``_canonical`` keeps the block entities and the entities, so each
        frame's layout holds the hopper's and the chest's block entities,
        as written, in the cells the two turned to; the frame hung on the
        chest's face it turned to; and the hopper minecart, read as
        written -- its yaw, which a turn turns with the layout, is play the
        game sets as the cart moves -- in the cell over the floor block it
        turned to, beside the hopper as the frame is beside the chest,
        since a turn keeps the layout's own offsets. Each frame's layout
        digests to its ``placed``, and every frame pins the unturned
        layout, contents and all."""
        layout = stocked()
        written = {name: to_snbt(layout.block_entities[cell]) for name, cell in
                   (("minecraft:hopper", (0, 1, 0)), ("minecraft:chest", (1, 1, 0)))}
        scenario = Scenario("s", [Wake(), Put((0, 1, 0), "iron_ingot", 2, slot=1),
                                  Holds((1, 1, 0), None, 0)])
        cases = sc.compile_cases("stocked", "parts", layout, [scenario])
        self.assertEqual({case.pin for case in cases}, {sc.schematic_digest(layout)})
        self.assertEqual(len({case.placed for case in cases}), 8)
        for case in cases:
            frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
            turned = case.layout
            with self.subTest(frame=(case.facing, case.mirrored)):
                stands = {name: find(turned, name)[0] for name in written}
                self.assertEqual(sorted(turned.block_entities), sorted(stands.values()))
                for name, cell in stands.items():
                    self.assertEqual(to_snbt(turned.block_entities[cell]), written[name])
                read = {placed.occupant.kind: placed for placed
                        in (Occupant.read(tag, DV) for tag in turned.entities)}
                self.assertEqual(len(turned.entities), 2)
                hung, cart = read[frame_holds().kind], read[cart_holds().kind]
                self.assertEqual(hung.occupant, frame_holds().with_on(
                    frame.heading("north")))
                dx, dz = COMPASS[hung.occupant.on]
                self.assertEqual((hung.cell[0] + dx, hung.cell[1],
                                  hung.cell[2] + dz), stands["minecraft:chest"])
                self.assertEqual(cart.occupant, cart_holds())
                self.assertEqual(cart.cell, tuple(
                    hopper + frame_cell - chest for hopper, frame_cell, chest
                    in zip(stands["minecraft:hopper"], hung.cell,
                           stands["minecraft:chest"])))
                self.assertEqual(turned.get_block(cart.cell[0], cart.cell[1] - 1,
                                                  cart.cell[2]), BlockState(FLOOR))
                self.assertEqual(sc.schematic_digest(turned), case.placed)
                self.assertEqual((case.scenario.steps[1].at, case.scenario.steps[2].at),
                                 (stands["minecraft:hopper"], stands["minecraft:chest"]))
                self.assertEqual(case, sc.compile_cases(
                    "stocked", "parts", layout, [scenario],
                    frames=[(case.facing, case.mirrored)])[0])

    def test_a_case_holds_its_contents_as_given(self):
        """A case keeps a copy of the layout's block entities and entities
        exactly as given -- a frame's stored yaw too, which a turn of no
        quarters through the lower tier would rewrite into [-180, 180) --
        and hands out copies of that. Two layouts the game reads alike but
        whose bytes differ pin one layout and are two cases: what each was
        handed differs."""
        layout = stocked()
        case = sc.compile_cases("stocked", "bench", layout, [Scenario("s", [Wake()])],
                                frames=FRAMES[:1])[0]
        given = case.layout
        self.assertEqual([to_snbt(tag) for tag in given.entities],
                         [to_snbt(tag) for tag in layout.entities])
        given.block_entities[(0, 1, 0)]["TransferCooldown"] = TagInt(4)
        given.entities.clear()
        self.assertEqual(sc.schematic_digest(case.layout), case.placed)
        self.assertEqual(sc.rendering_digest(case.layout), sc.rendering_digest(layout))
        self.assertEqual(pickle.loads(pickle.dumps(case)), case)
        east = stocked(entities=False)
        east.entities.append(frame_holds().with_on("west").nbt(DV, cell=(1, 1, 1)))
        self.assertEqual(list(east.entities[0]["Rotation"]), [270.0, 0.0])
        wrapped = stocked(entities=False)
        wrapped.entities.append(frame_holds().with_on("west").nbt(DV, cell=(1, 1, 1)))
        wrapped.entities[0]["Rotation"][0] = TagFloat(-90.0)
        rest = [Scenario("s", [Wake()])]
        kept, other = (sc.compile_cases("stocked", "bench", value, rest,
                                        frames=FRAMES[:1])[0]
                       for value in (east, wrapped))
        self.assertEqual(to_snbt(kept.layout.entities[0]), to_snbt(east.entities[0]))
        self.assertEqual((kept.pin, kept.placed), (other.pin, other.placed))
        self.assertNotEqual(kept, other)
        self.assertNotEqual(sc.rendering_digest(kept.layout),
                            sc.rendering_digest(other.layout))
        # A block entity likewise: a chest's stored x, a position Contents.read
        # sets aside, pins one layout, and the two are two cases.
        stored_at = stocked(entities=False)
        stored_at.block_entities[(1, 1, 0)]["x"] = TagInt(1)
        bare, stored = (sc.compile_cases("stocked", "bench", value, rest,
                                         frames=FRAMES[:1])[0]
                        for value in (stocked(entities=False), stored_at))
        self.assertEqual((bare.pin, bare.placed), (stored.pin, stored.placed))
        self.assertNotEqual(bare, stored)

    def test_a_put_or_a_count_is_made_of_a_container_of_the_layout(self):
        """A put goes into a container of the layout's, and a count is of
        one: each refused at another cell or slot in the words a case
        gives, naming the step and its cell as written, in every frame.
        The game's one-slot containers, the decorated pot and the jukebox,
        keep block entities no contents case reads, so no layout holds one
        (a block that keeps one is stored with it, or refused); the words
        for one slot are held on the check itself."""
        layout = stocked(entities=False)
        layout.set_block(1, 1, 1, BlockState("minecraft:furnace"))
        layout.set_block_entity(1, 1, 1, Contents.furnace().nbt(DV))
        refusals = [
            (Put((0, -1, 0), "iron_ingot"),
             "case stocked: step 1 puts into (0, -1, 0), where the layout holds "
             "minecraft:smooth_stone, which holds no items"),
            (Put((0, 0, 0), "iron_ingot", slot=5),
             "case stocked: step 1 puts into slot 5 of the minecraft:hopper at "
             "(0, 0, 0), which has 5 slots, 0 to 4"),
            (Put((1, 0, 1), "iron_ingot", slot=3),
             "case stocked: step 1 puts into slot 3 of the minecraft:furnace "
             "at (1, 0, 1), which has 3 slots, 0 to 2"),
            (Holds((0, 1, 0), None, 0),
             "case stocked: step 1 counts what (0, 1, 0) holds, outside the "
             "layout's 2x2x2 box"),
            (Holds((0, 0, 1), None, 0),
             "case stocked: step 1 counts what (0, 0, 1) holds, where the layout "
             "holds no block"),
            (Put((-1, 0, 0), "iron_ingot"),
             "case stocked: step 1 puts into (-1, 0, 0), outside the layout's "
             "2x2x2 box"),
        ]
        accepted = [Put((0, 0, 0), "iron_ingot", slot=4),
                    Put((1, 0, 0), "iron_ingot", 64, slot=26),
                    Put((1, 0, 1), "iron_ingot"),
                    Holds((1, 0, 0), "iron_ingot", 0, within=4, name="none"),
                    Holds((0, 0, 0), None, 3),
                    Lying((-1, 1, -1), (2, 1, 2), None, 0)]
        for frame in FRAMES:
            for step, words in refusals:
                with self.subTest(frame=frame, step=step):
                    refusal(self, lambda: sc.compile_cases(
                        "stocked", "parts", layout, [Scenario("s", [Wake(), step])],
                        origin=(0, 1, 0), frames=[frame]), words)
            for step in accepted:
                with self.subTest(frame=frame, step=step):
                    case, = sc.compile_cases(
                        "stocked", "parts", layout, [Scenario("s", [Wake(), step])],
                        origin=(0, 1, 0), frames=[frame])
                    self.assertEqual(case.local.steps[1], step)
        case = sc.compile_cases("stocked", "parts", layout,
                                [Scenario("s", [Wake(), accepted[0]])],
                                origin=(0, 1, 0), frames=[("north", True)])[0]
        fields = dict(rule=case.rule, family=case.family, facing=case.facing,
                      mirrored=case.mirrored, pin=case.pin, layout=case.layout,
                      placed=case.placed, local=case.local, scenario=case.scenario,
                      expect=case.expect)
        self.assertEqual(Case(**fields), case)
        moved = case.scenario.steps[1]
        wide = Scenario("s", [Wake(), Put(moved.at, "iron_ingot", slot=7)])
        refusal(self, lambda: Case(**{**fields, "local": Scenario(
            "s", [Wake(), Put((0, 0, 0), "iron_ingot", slot=7)]), "scenario": wide}),
                "case stocked: step 1 puts into slot 7 of the minecraft:hopper at "
                "(0, 0, 0), which has 5 slots, 0 to 4")
        # One slot, a decorated pot's (block_entity_of): slot 0 alone.
        pot = stood({(0, 0, 0): "minecraft:decorated_pot[cracked=false,facing=north,"
                                "waterlogged=false]"})
        sc._contained(Scenario("s", [Put((0, 0, 0), "iron_ingot")]),
                      Scenario("s", [Put((0, 0, 0), "iron_ingot")]), pot, "case pot")
        put = Scenario("s", [Put((0, 0, 0), "iron_ingot", slot=1)])
        refusal(self, lambda: sc._contained(put, put, pot, "case pot"),
                "case pot: step 0 puts into slot 1 of the minecraft:decorated_pot at "
                "(0, 0, 0), which has 1 slot, 0")


#: The hopper states the ticker layouts are built of, by the way each faces.
HOPPER = {facing: f"minecraft:hopper[enabled=true,facing={facing}]"
          for facing in ("down", "north", "south", "west", "east")}

#: The ticker order's sentence, after what it names.
TICKER_WHY = ("in the order the game ticks block entities, which a world sets as "
              "it loads a chunk and no hash class covers; only the bench runs such "
              "a layout until a run can vary that order")


def stood(states: dict) -> Schematic:
    """A layout of exactly the cells ``states`` maps to state text, its low
    corner at ``(0, 0, 0)``, every other cell of its box a structure
    void."""
    width, height, length = (max(cell[axis] for cell in states) + 1 for axis in range(3))
    layout = Schematic.new(width, height, length, DV, fill="minecraft:structure_void")
    for cell, text in states.items():
        layout.set_block(*cell, BlockState.parse(text))
    return layout


#: Layouts the game's ticker order cannot change, by what each is: a line of
#: hoppers handing on into a chest; HopperRun's shape, five hoppers round a
#: corner on their casing into a chest; a hopper pushed into by one hopper
#: and draining itself into a chest; two single chests side by side, one fed
#: and one drained; fed and drained the same way, two halves that are no
#: double chest -- facing apart, both left, a chest's half beside a trapped
#: chest's, or a single chest beside the left half that would pair with it
#: were it a right half; and a hopper drained by the hopper under it whose
#: own push meets no container.
UNORDERED = {
    "chain": {(0, 0, 0): HOPPER["east"], (1, 0, 0): HOPPER["east"],
              (2, 0, 0): HOPPER["east"], (3, 0, 0): CHEST},
    "hopper run": {**{cell: FLOOR for cell in ((0, 0, 0), (0, 0, 1), (0, 0, 2),
                                               (0, 0, 3), (1, 0, 3), (2, 0, 3))},
                   (0, 1, 0): HOPPER["south"], (0, 1, 1): HOPPER["south"],
                   (0, 1, 2): HOPPER["south"], (0, 1, 3): HOPPER["east"],
                   (1, 1, 3): HOPPER["east"], (2, 1, 3): CHEST},
    "self-draining": {(0, 0, 0): HOPPER["east"], (1, 0, 0): HOPPER["east"],
                      (2, 0, 0): CHEST},
    "two single chests": {(0, 1, 0): HOPPER["east"], (1, 1, 0): CHEST,
                          (2, 1, 0): CHEST, (2, 0, 0): HOPPER["down"]},
    "halves facing apart": {
        (0, 1, 0): HOPPER["east"], (2, 0, 0): HOPPER["down"],
        (1, 1, 0): "minecraft:chest[facing=north,type=left,waterlogged=false]",
        (2, 1, 0): "minecraft:chest[facing=south,type=right,waterlogged=false]"},
    "two left halves": {
        (0, 1, 0): HOPPER["east"], (2, 0, 0): HOPPER["down"],
        (1, 1, 0): "minecraft:chest[facing=north,type=left,waterlogged=false]",
        (2, 1, 0): "minecraft:chest[facing=north,type=left,waterlogged=false]"},
    "a chest beside a trapped chest": {
        (0, 1, 0): HOPPER["east"], (2, 0, 0): HOPPER["down"],
        (1, 1, 0): "minecraft:chest[facing=north,type=left,waterlogged=false]",
        (2, 1, 0): "minecraft:trapped_chest[facing=north,type=right,waterlogged=false]"},
    "a single chest beside a left half": {
        (0, 1, 0): HOPPER["east"], (2, 0, 0): HOPPER["down"],
        (1, 1, 0): "minecraft:chest[facing=south,type=single,waterlogged=false]",
        (2, 1, 0): "minecraft:chest[facing=south,type=left,waterlogged=false]"},
    "a drained hopper pushing into stone": {
        (0, 1, 0): HOPPER["east"], (1, 1, 0): FLOOR, (0, 0, 0): HOPPER["south"]},
}

#: Layouts where it can, each with the sentence that names it: a chest
#: pushed into by one hopper and pulled from by another; two hoppers into
#: one chest; two into a decorated pot, a container of one slot; a hopper
#: whose own push races a hopper pulling from it; a double chest fed
#: through one half and drained through the other; the bench's own race,
#: two locked hoppers pushing into a third; and a hopper stored facing up,
#: which no hopper takes, read as the game loads it, facing down into a
#: chest another hopper feeds.
ORDERED = {
    "fed and drained": (
        {(0, 1, 0): HOPPER["east"], (1, 1, 0): CHEST, (1, 0, 0): HOPPER["down"]},
        "two hoppers act on the minecraft:chest at (1, 1, 0) -- (1, 0, 0) pulls "
        "from it, (0, 1, 0) pushes into it -- " + TICKER_WHY),
    "two into one": (
        {(0, 0, 0): HOPPER["east"], (1, 0, 0): CHEST, (2, 0, 0): HOPPER["west"]},
        "two hoppers act on the minecraft:chest at (1, 0, 0) -- (0, 0, 0) pushes "
        "into it, (2, 0, 0) pushes into it -- " + TICKER_WHY),
    "two into a pot": (
        {(0, 0, 0): HOPPER["east"], (2, 0, 0): HOPPER["west"],
         (1, 0, 0): "minecraft:decorated_pot[cracked=false,facing=north,waterlogged=false]"},
        "two hoppers act on the minecraft:decorated_pot at (1, 0, 0) -- (0, 0, 0) "
        "pushes into it, (2, 0, 0) pushes into it -- " + TICKER_WHY),
    "push against a pull": (
        {(0, 1, 0): HOPPER["east"], (1, 1, 0): CHEST, (0, 0, 0): HOPPER["south"]},
        "two hoppers act on the minecraft:hopper at (0, 1, 0) -- its own push into "
        "the minecraft:chest at (1, 1, 0), and (0, 0, 0) pulling from it -- "
        + TICKER_WHY),
    "double chest": (
        {(0, 1, 0): HOPPER["east"], (2, 0, 0): HOPPER["down"],
         (1, 1, 0): "minecraft:chest[facing=north,type=left,waterlogged=false]",
         (2, 1, 0): "minecraft:chest[facing=north,type=right,waterlogged=false]"},
        "two hoppers act on the double minecraft:chest at (1, 1, 0) and (2, 1, 0) "
        "-- (2, 0, 0) pulls from it, (0, 1, 0) pushes into it -- " + TICKER_WHY),
    "bench race": (
        {**{(x, 0, z): "minecraft:stone" for x in range(5) for z in range(3)},
         (0, 1, 1): "minecraft:lever[face=floor,facing=north,powered=true]",
         (4, 1, 1): "minecraft:lever[face=floor,facing=north,powered=true]",
         (1, 1, 1): "minecraft:hopper[enabled=false,facing=east]",
         (3, 1, 1): "minecraft:hopper[enabled=false,facing=west]",
         (2, 1, 1): HOPPER["down"]},
        "two hoppers act on the minecraft:hopper at (2, 1, 1) -- (1, 1, 1) pushes "
        "into it, (3, 1, 1) pushes into it -- " + TICKER_WHY),
    "a facing no hopper takes": (
        {(0, 1, 0): "minecraft:hopper[enabled=true,facing=up]", (0, 0, 0): CHEST,
         (1, 0, 0): HOPPER["west"]},
        "two hoppers act on the minecraft:chest at (0, 0, 0) -- (1, 0, 0) pushes "
        "into it, (0, 1, 0) pushes into it -- " + TICKER_WHY),
}


#: A furnace of each kind, facing south.
FURNACES = ("minecraft:furnace[facing=south,lit=false]",
            "minecraft:smoker[facing=south,lit=false]",
            "minecraft:blast_furnace[facing=south,lit=false]")


class FurnaceTickerTests(unittest.TestCase):
    """A furnace's three faces: a hopper over it reaches slot 0 alone, one
    beside it slot 1 alone and one under it pulls slots 2 and 1
    (``AbstractFurnaceBlockEntity``, javap 26.3), so one hopper on each is
    no race, in every turn and hand, while two on one face are, and so is
    the same three round a chest."""

    @staticmethod
    def fed(furnace, *, beside=("west",)) -> dict:
        """A furnace at (1, 1, 1) with a hopper over it pushing down, one
        under it pulling and pushing east into a chest, and one beside it on
        each side of ``beside`` pushing in."""
        cells = {(1, 1, 1): furnace, (1, 2, 1): HOPPER["down"],
                 (1, 0, 1): HOPPER["east"], (2, 0, 1): CHEST}
        for side in beside:
            dx, dz = COMPASS[side]
            toward = {"north": "south", "south": "north", "west": "east",
                      "east": "west"}[side]
            cells[(1 + dx, 1, 1 + dz)] = HOPPER[toward]
        return cells

    def test_one_hopper_on_each_face_is_no_race_in_every_frame(self):
        for furnace in FURNACES:
            for side in ("north", "south", "west", "east"):
                layout = stood(self.fed(furnace, beside=(side,)))
                for facing, mirrored in FRAMES:
                    with self.subTest(furnace=furnace, side=side,
                                      frame=(facing, mirrored)):
                        self.assertIsNone(sc.ticker_ordered(turned(layout, facing,
                                                                   mirrored)))
        # Fewer faces fed is no race either.
        only = {(1, 1, 1): FURNACES[0], (1, 2, 1): HOPPER["down"],
                (1, 0, 1): HOPPER["east"], (2, 0, 1): CHEST}
        self.assertIsNone(sc.ticker_ordered(stood(only)))

    def test_two_hoppers_on_one_face_keep_their_sentence(self):
        for furnace in FURNACES:
            name = furnace.split("[")[0]
            with self.subTest(furnace=furnace):
                self.assertEqual(
                    sc.ticker_ordered(stood(self.fed(furnace, beside=("west", "east")))),
                    f"four hoppers act on the {name} at (1, 1, 1) -- (1, 0, 1) pulls from "
                    f"it, (0, 1, 1) pushes into it, (2, 1, 1) pushes into it, (1, 2, 1) "
                    f"pushes into it -- " + TICKER_WHY)
                for facing, mirrored in FRAMES:
                    turned_layout = turned(stood(self.fed(furnace, beside=("north", "south"))),
                                           facing, mirrored)
                    self.assertIsNotNone(sc.ticker_ordered(turned_layout))

    def test_slot_one_reached_from_the_side_or_below_is_named(self):
        """Slot 1 takes fuel, or an empty bucket while it holds none, and
        lets an empty or a water bucket out through the bottom
        (``canPlaceItem``, ``canTakeItemThroughFace``, javap 26.3), and a wet
        sponge finished over an empty bucket fills it (``burn``): so
        ``_furnace_slot_one`` names each furnace a hopper beside it pushing
        in, or one under it, reaches, which the probe asks before a wet
        sponge is brought to one; a hopper over it alone reaches no slot 1,
        and the docstring bounds the furnace's exemption by it."""
        for furnace in FURNACES:
            for facing, mirrored in FRAMES:
                with self.subTest(furnace=furnace, frame=(facing, mirrored)):
                    layout = turned(stood(self.fed(furnace)), facing, mirrored)
                    found = sc._furnace_slot_one(layout)
                    self.assertEqual(len(found), 1)
                    self.assertEqual(sc.layout_cells(layout)[found[0]].name,
                                     furnace.split("[")[0])
        over = {(1, 1, 1): FURNACES[0], (1, 2, 1): HOPPER["down"]}
        self.assertEqual(sc._furnace_slot_one(stood(over)), [])
        away = {(1, 1, 1): FURNACES[0], (0, 1, 1): HOPPER["west"]}
        self.assertEqual(sc._furnace_slot_one(stood(away)), [])
        under = {(1, 1, 1): FURNACES[0], (1, 0, 1): HOPPER["east"]}
        self.assertEqual(sc._furnace_slot_one(stood(under)), [(1, 1, 1)])
        side = {(1, 1, 1): FURNACES[0], (0, 1, 1): HOPPER["east"]}
        self.assertEqual(sc._furnace_slot_one(stood(side)), [(1, 1, 1)])
        self.assertEqual(sc._furnace_slot_one(stood(self.fed(CHEST))), [])
        self.assertEqual(sc._SLOT_ONE_TURNER, "minecraft:wet_sponge")
        words = " ".join(sc.ticker_ordered.__doc__.split())
        self.assertIn("no race for what it smelts and burns", words)
        self.assertIn("or an empty bucket while it holds none", words)
        self.assertIn("only an empty bucket or a water bucket", words)

    def test_the_same_faces_round_a_chest_race(self):
        self.assertEqual(
            sc.ticker_ordered(stood(self.fed(CHEST))),
            "three hoppers act on the minecraft:chest at (1, 1, 1) -- (1, 0, 1) pulls "
            "from it, (0, 1, 1) pushes into it, (1, 2, 1) pushes into it -- " + TICKER_WHY)

    def test_a_smelter_array_is_no_race(self):
        """Three furnaces in a row, each fed ore from above and fuel from
        behind, their outputs pulled into a line of hoppers to one chest,
        as the core set's smelter array stands."""
        cells = {(3, 0, 1): CHEST}
        for k in range(3):
            cells.update({(k, 2, 1): HOPPER["down"], (k, 1, 1): FURNACES[0],
                          (k, 1, 0): HOPPER["south"], (k, 0, 1): HOPPER["east"]})
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                self.assertIsNone(sc.ticker_ordered(turned(stood(cells), facing, mirrored)))


class TickerTests(unittest.TestCase):
    """``ticker_ordered`` over layouts built here: a hopper acts when the
    game ticks its block entity, in an order a world sets as it loads a
    chunk, so a layout where two hoppers race over one container is named
    and every other is None, in every turn and hand. Which hoppers race is
    read off the jar (``HopperBlockEntity``, ``ChestBlock``,
    ``DoubleBlockCombiner``, javap 26.3); the sentences are this library's
    own words."""

    def test_a_line_that_only_hands_on_is_not_ordered(self):
        for name, states in UNORDERED.items():
            with self.subTest(name=name):
                self.assertIsNone(sc.ticker_ordered(stood(states)))

    def test_hoppers_racing_over_one_container_are_named(self):
        for name, (states, sentence) in ORDERED.items():
            with self.subTest(name=name):
                self.assertEqual(sc.ticker_ordered(stood(states)), sentence)
        # Three into one: every hopper acting on it named, in (y, z, x) order.
        three = {(0, 1, 0): HOPPER["east"], (1, 1, 0): CHEST, (2, 1, 0): HOPPER["west"],
                 (1, 2, 0): HOPPER["down"]}
        self.assertEqual(sc.ticker_ordered(stood(three)),
                         "three hoppers act on the minecraft:chest at (1, 1, 0) -- "
                         "(0, 1, 0) pushes into it, (2, 1, 0) pushes into it, "
                         "(1, 2, 0) pushes into it -- " + TICKER_WHY)

    def test_the_first_container_in_yzx_order_is_named(self):
        """Where hoppers race over more than one container, the sentence
        names the first in ``(y, z, x)`` order, the order a layout keeps.
        Each layout here holds two races, a chest with a hopper pushing into
        it from each side, and each race alone is named as itself; together,
        the sentence names the lower of two races one above the other; of
        two on one row, the one further north though further east, which
        ``(y, x, z)``, ``(x, y, z)`` and ``(x, z, y)`` would not; and of two
        at one x, the lower though further south, which ``(z, y, x)`` and
        ``(z, x, y)`` would not. A double chest stands in that order at its
        first half, so a race over a chest that comes between its halves is
        named after it."""

        def race(chest, along: str) -> tuple:
            """``(cells, sentence)``: a chest at ``chest`` with a hopper
            pushing into it from each side along the ``along`` axis, x or
            z, and the sentence that names it, its hoppers in ``(y, z, x)``
            order."""
            x, y, z = chest
            if along == "x":
                low, high = ((x - 1, y, z), "east"), ((x + 1, y, z), "west")
            else:
                low, high = ((x, y, z - 1), "south"), ((x, y, z + 1), "north")
            cells = {low[0]: HOPPER[low[1]], chest: CHEST, high[0]: HOPPER[high[1]]}
            return cells, (f"two hoppers act on the minecraft:chest at {chest} -- "
                           f"{low[0]} pushes into it, {high[0]} pushes into it -- "
                           + TICKER_WHY)

        for first, second in ((((1, 0, 0), "x"), ((1, 2, 0), "x")),
                              (((2, 0, 0), "x"), ((0, 0, 1), "z")),
                              (((1, 0, 2), "x"), ((1, 1, 0), "x"))):
            named, sentence = race(*first)
            other, other_sentence = race(*second)
            with self.subTest(named=first[0], other=second[0]):
                self.assertEqual(sc.ticker_ordered(stood(named)), sentence)
                self.assertEqual(sc.ticker_ordered(stood(other)), other_sentence)
                self.assertEqual(sc.ticker_ordered(stood({**other, **named})), sentence)
        # A chest facing west pairs its right half with the left half south of
        # it, and the race at (4, 0, 0) comes between the two in (y, z, x).
        double = {(1, 0, 0): "minecraft:chest[facing=west,type=right,waterlogged=false]",
                  (1, 0, 1): "minecraft:chest[facing=west,type=left,waterlogged=false]",
                  (2, 0, 0): HOPPER["west"], (2, 0, 1): HOPPER["west"]}
        between, between_sentence = race((4, 0, 0), "x")
        self.assertEqual(sc.ticker_ordered(stood(between)), between_sentence)
        self.assertEqual(sc.ticker_ordered(stood({**between, **double})),
                         "two hoppers act on the double minecraft:chest at (1, 0, 0) "
                         "and (1, 0, 1) -- (2, 0, 0) pushes into it, (2, 0, 1) pushes "
                         "into it -- " + TICKER_WHY)

    def test_a_turn_or_a_hand_changes_no_answer(self):
        """The game's own turn of a layout moves its hoppers with their
        facings, so whether two race is the same in all eight frames, and
        the sentence names as many hoppers."""
        layouts = {**{name: (states, None) for name, states in UNORDERED.items()},
                   **ORDERED}
        for name, (states, sentence) in layouts.items():
            base = sc._canonical(stood(states))
            for facing, mirrored in FRAMES:
                with self.subTest(name=name, frame=(facing, mirrored)):
                    found = sc.ticker_ordered(turned(base, facing, mirrored))
                    self.assertEqual(found is None, sentence is None)
                    if sentence is not None:
                        self.assertEqual(found.split(" -- ")[0].split(" hoppers ")[0],
                                         sentence.split(" hoppers ")[0])
                        self.assertTrue(found.endswith(TICKER_WHY))

    def test_a_mapping_of_cells_answers_as_its_schematic(self):
        for name, (states, sentence) in ORDERED.items():
            with self.subTest(name=name):
                cells = {cell: BlockState.parse(text) for cell, text in states.items()}
                self.assertEqual(sc.ticker_ordered(cells), sentence)
        bare = {(0, 0, 0): BlockState("minecraft:hopper", {"facing": "east"}),
                (1, 0, 0): BlockState("minecraft:chest"),
                (1, 1, 0): BlockState("minecraft:hopper")}
        self.assertTrue(sc.ticker_ordered(bare).startswith(
            "two hoppers act on the minecraft:chest at (1, 0, 0) -- (0, 0, 0) pushes "
            "into it, (1, 1, 0) pushes into it"), "a bare hopper faces down")
        for wrong in ([(0, 0, 0)], {(0, 0, 0): "minecraft:hopper"}, "layout"):
            with self.subTest(wrong=wrong):
                with self.assertRaises(TypeError):
                    sc.ticker_ordered(wrong)
        with self.assertRaises(NBTError):
            sc.ticker_ordered({(0, 0): BlockState("minecraft:hopper")})



def tapped(states: dict, tiles: dict) -> Schematic:
    """:func:`stood`'s layout of ``states`` with a block entity stored at
    each cell of ``tiles``: a contents value as it writes itself at
    :data:`DV`, or a tag stored as it is."""
    layout = stood(states)
    for cell, held in tiles.items():
        layout.block_entities[cell] = (held if isinstance(held, TagCompound)
                                       else held.nbt(DV))
    return layout


#: A tap: P at (0, 1, 0) pushing east into S at (1, 1, 0), which pushes east
#: into a chest, and F under S pulling from it, its own push south into
#: smooth stone; every hopper stored idle, S and P empty, F holding stock.
TAP_STATES = {(0, 1, 0): HOPPER["east"], (1, 1, 0): HOPPER["east"], (2, 1, 0): CHEST,
              (1, 0, 0): HOPPER["south"], (1, 0, 1): FLOOR}
TAP_TILES = {(0, 1, 0): Contents.hopper(cooldown=0), (1, 1, 0): Contents.hopper(cooldown=0),
             (2, 1, 0): Contents.chest(),
             (1, 0, 0): Contents.hopper([Stack("iron_ingot", 41)], cooldown=0)}

#: What ``ticker_ordered`` said of the tap before it knew one, and still
#: says wherever one of its conditions fails.
TAP_SENTENCE = ("two hoppers act on the minecraft:hopper at (1, 1, 0) -- (1, 0, 0) pulls "
                "from it, (0, 1, 0) pushes into it -- " + TICKER_WHY)


def tap_with(states=None, tiles=None, *, without=()) -> tuple:
    """``(states, tiles)``: the tap's, each updated by the mapping given,
    with the cells of ``without`` taken out of both."""
    cells = {**TAP_STATES, **(states or {})}
    held = {**TAP_TILES, **(tiles or {})}
    for cell in without:
        cells.pop(cell, None)
        held.pop(cell, None)
    return cells, held


def raw_hopper(items=()) -> TagCompound:
    """An idle hopper's block entity that ``Contents.read`` reads raw: its
    first stack, where there is one, carrying ``minecraft:damage``, which no
    contents case reads, and with none, a ``LootTable`` beside its keys."""
    tag = Contents.hopper(list(items), cooldown=0).nbt(DV)
    if items:
        tag["Items"][0]["components"] = TagCompound([("minecraft:damage", TagInt(1))])
    else:
        tag["LootTable"] = TagString("minecraft:chests/simple_dungeon")
    assert Contents.read(tag, DV).raw
    assert Contents.read(tag, DV).kind == "minecraft:hopper"
    return tag


def drained_tap(stock, gate=None) -> tuple:
    """``(states, tiles)``: the tap a block higher, F at ``(1, 1, 0)``
    holding ``stock``, and with ``gate`` a hopper's contents, a hopper G
    under F, pulling from it and pushing west into smooth stone."""
    states = {(x, y + 1, z): text for (x, y, z), text in TAP_STATES.items()}
    tiles = {(x, y + 1, z): held for (x, y, z), held in TAP_TILES.items()}
    tiles[(1, 1, 0)] = Contents.hopper(stock, cooldown=0)
    if gate is not None:
        states.update({(1, 0, 0): HOPPER["west"], (0, 0, 0): FLOOR})
        tiles[(1, 0, 0)] = gate
    return states, tiles


#: What ``ticker_ordered`` says of :func:`drained_tap`'s layout where it is
#: no tap.
DRAINED_SENTENCE = ("two hoppers act on the minecraft:hopper at (1, 2, 0) -- (1, 1, 0) pulls "
                    "from it, (0, 2, 0) pushes into it -- " + TICKER_WHY)


class TapTests(unittest.TestCase):
    """The tap: a hopper S pushed into by one hopper and pulled from by the
    hopper under it, F, whose items go where they go in every order the game
    ticks the three in, read from what the layout stores beside its states.
    ``ticker_ordered`` names no tap, and names it as before wherever one of
    the five conditions fails or cannot be read."""

    def test_a_tap_alone_is_no_race_in_every_turn_and_hand(self):
        """The tap is None in all eight frames, its tiles turned with it; S
        stored holding an item keeps a sentence in all eight, so each frame
        reads the tiles at their turned cells."""
        base = sc._canonical(tapped(*tap_with()))
        loaded = sc._canonical(tapped(*tap_with(tiles={
            (1, 1, 0): Contents.hopper([Stack("iron_ingot", 1)], cooldown=0)})))
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                self.assertIsNone(sc.ticker_ordered(turned(base, facing, mirrored)))
                found = sc.ticker_ordered(turned(loaded, facing, mirrored))
                self.assertIsNotNone(found)
                self.assertTrue(found.startswith("two hoppers act on the "
                                                 "minecraft:hopper at "), found)
                self.assertTrue(found.endswith(TICKER_WHY))
        self.assertEqual(sc.ticker_ordered(tapped(*tap_with())), None)

    def test_a_fresh_hopper_and_an_unsaid_enabled_are_a_tap(self):
        """A ``TransferCooldown`` of 0 or less is idle: the game's fresh -1
        (``Contents.hopper()``) as much as 0; and ``enabled`` left unsaid is
        its default, true, as the game loads it."""
        fresh = tap_with(tiles={(1, 1, 0): Contents.hopper(),
                                (1, 0, 0): Contents.hopper([Stack("iron_ingot", 41)])})
        self.assertIsNone(sc.ticker_ordered(tapped(*fresh)))
        unsaid = tap_with(states={(1, 1, 0): "minecraft:hopper[facing=east]",
                                  (1, 0, 0): "minecraft:hopper[facing=south]"})
        self.assertIsNone(sc.ticker_ordered(tapped(*unsaid)))

    def test_a_line_of_three_taps_is_no_race(self):
        """A lead hopper and three stream hoppers handing on east into a
        chest, a filter under each stream hopper: three taps, each the next
        one's pusher, None in every frame."""
        states = {(0, 1, 0): HOPPER["east"], (4, 1, 0): CHEST}
        tiles = {(0, 1, 0): Contents.hopper(cooldown=0), (4, 1, 0): Contents.chest()}
        for x in (1, 2, 3):
            states.update({(x, 1, 0): HOPPER["east"], (x, 0, 0): HOPPER["south"],
                           (x, 0, 1): FLOOR})
            tiles.update({(x, 1, 0): Contents.hopper(cooldown=0),
                          (x, 0, 0): Contents.hopper([Stack("iron_ingot", 41)],
                                                     cooldown=0)})
        line = tapped(states, tiles)
        self.assertEqual(sc.ticker_ordered(stood(states)),
                         "two hoppers act on the minecraft:hopper at (1, 1, 0) -- (1, 0, 0) "
                         "pulls from it, (0, 1, 0) pushes into it -- " + TICKER_WHY,
                         "with no tiles stored, the first tap keeps its sentence")
        base = sc._canonical(line)
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                self.assertIsNone(sc.ticker_ordered(turned(base, facing, mirrored)))

    def test_a_tap_beside_a_race_keeps_the_race(self):
        """The race after the tap in ``(y, z, x)`` order is named, where
        before the tap was."""
        race = {(0, 1, 3): HOPPER["east"], (1, 1, 3): CHEST, (2, 1, 3): HOPPER["west"]}
        held = {(0, 1, 3): Contents.hopper(cooldown=0), (1, 1, 3): Contents.chest(),
                (2, 1, 3): Contents.hopper(cooldown=0)}
        sentence = ("two hoppers act on the minecraft:chest at (1, 1, 3) -- (0, 1, 3) "
                    "pushes into it, (2, 1, 3) pushes into it -- " + TICKER_WHY)
        self.assertEqual(sc.ticker_ordered(tapped(*tap_with(race, held))), sentence)
        self.assertEqual(sc.ticker_ordered(tapped(race, held)), sentence)

    def test_a_condition_that_fails_keeps_the_sentence(self):
        """Each of the five conditions broken, or left unreadable, one at a
        time: the sentence the layout had before there was a tap."""
        three = ("three hoppers act on the minecraft:hopper at (1, 1, 0) -- (1, 0, 0) "
                 "pulls from it, (0, 1, 0) pushes into it, (1, 1, 1) pushes into it -- "
                 + TICKER_WHY)
        head = ("two hoppers act on the minecraft:hopper at (1, 1, 0) -- its own push "
                "into the minecraft:chest at (2, 1, 0), and (1, 0, 0) pulling from it -- "
                + TICKER_WHY)
        stock = [Stack("iron_ingot", 41)]
        variants = {
            # (1): nobody pushes into S, whose push races the pull.
            "a head hopper with a filter under it": (tap_with(without=[(0, 1, 0)]), head),
            # (1): a second pusher.
            "two pushers": (tap_with({(1, 1, 1): HOPPER["north"]},
                                     {(1, 1, 1): Contents.hopper(cooldown=0)}), three),
            # (2)
            "an S that pushes into nothing": (
                tap_with({(2, 1, 0): FLOOR}, without=()), TAP_SENTENCE),
            # (3)
            "a chest over S": (tap_with({(1, 2, 0): CHEST}, {(1, 2, 0): Contents.chest()}),
                               TAP_SENTENCE),
            # (4)
            "an F that pushes into a container": (
                tap_with({(1, 0, 1): CHEST}, {(1, 0, 1): Contents.chest()}), TAP_SENTENCE),
            "an S stored enabled=false": (
                tap_with({(1, 1, 0): "minecraft:hopper[enabled=false,facing=east]"}),
                TAP_SENTENCE),
            "an F stored enabled=false": (
                tap_with({(1, 0, 0): "minecraft:hopper[enabled=false,facing=south]"}),
                TAP_SENTENCE),
            # (5)
            "an S stored holding an item": (
                tap_with(tiles={(1, 1, 0): Contents.hopper([Stack("iron_ingot", 1)],
                                                           cooldown=0)}), TAP_SENTENCE),
            "an F stored at a cooldown of 8": (
                tap_with(tiles={(1, 0, 0): Contents.hopper(stock, cooldown=8)}),
                TAP_SENTENCE),
            "an S stored at a cooldown of 1": (
                tap_with(tiles={(1, 1, 0): Contents.hopper(cooldown=1)}), TAP_SENTENCE),
            "an S with no tile stored": (tap_with(), TAP_SENTENCE),
            "an F with no tile stored": (tap_with(), TAP_SENTENCE),
            "an S stored as a chest's block entity": (
                tap_with(tiles={(1, 1, 0): Contents.chest()}), TAP_SENTENCE),
            "an S whose block entity names no type": (
                tap_with(tiles={(1, 1, 0): TagCompound([("TransferCooldown", TagInt(0))])}),
                TAP_SENTENCE),
            "an S whose block entity reads raw": (
                tap_with(tiles={(1, 1, 0): raw_hopper()}), TAP_SENTENCE),
            "an F whose block entity reads raw": (
                tap_with(tiles={(1, 0, 0): raw_hopper(stock)}), TAP_SENTENCE),
        }
        variants["an S with no tile stored"][0][1].pop((1, 1, 0))
        variants["an F with no tile stored"][0][1].pop((1, 0, 0))
        variants["an S that pushes into nothing"][0][1].pop((2, 1, 0))
        for name, ((states, tiles), sentence) in variants.items():
            layout = tapped(states, tiles)
            with self.subTest(name=name):
                self.assertEqual(sc.ticker_ordered(layout), sentence)
            base = sc._canonical(layout)
            for facing, mirrored in FRAMES:
                with self.subTest(name=name, frame=(facing, mirrored)):
                    self.assertIsNotNone(sc.ticker_ordered(turned(base, facing, mirrored)))

    def test_a_hopper_pushing_into_F_keeps_the_sentence(self):
        """F turned west, its push into smooth stone, is still a tap; with a
        hopper pushing into F from the south, which can bring F off its
        cooldown in the tick S pushes on, it is not."""
        west = tap_with({(1, 0, 0): HOPPER["west"], (0, 0, 0): FLOOR},
                        without=[(1, 0, 1)])
        self.assertIsNone(sc.ticker_ordered(tapped(*west)))
        fed = ({**west[0], (1, 0, 1): HOPPER["north"]},
               {**west[1], (1, 0, 1): Contents.hopper(cooldown=0)})
        self.assertEqual(sc.ticker_ordered(tapped(*fed)), TAP_SENTENCE)

    def test_a_full_filter_drained_by_a_hopper_under_it_is_no_tap(self):
        """A full F takes nothing until the hopper under it makes room, on
        that hopper's own schedule, so with one under it the sentence stands
        at any of its cooldowns; an F with room, as a sorter's filter of 41
        and four named ones over its locked gate, and a full F nothing
        drains, stay taps. A stack's size is its item's: five of 16 ender
        pearls are full."""
        full = [Stack("iron_ingot", 64)] * 5
        pearls = [Stack("ender_pearl", 16)] * 5
        gate = Contents.hopper(cooldown=7)
        sorter = [Stack("iron_ingot", 41)] + [Stack("stone", 1).named(f"{i}")
                                              for i in range(4)]
        locked = drained_tap(sorter, Contents.hopper([Stack("iron_ingot", 1)],
                                                     cooldown=0))
        locked[0][(1, 0, 0)] = "minecraft:hopper[enabled=false,facing=west]"
        keeps = {
            "full, the hopper under it at a cooldown of 7": drained_tap(full, gate),
            "full, the hopper under it at a cooldown of 8":
                drained_tap(full, Contents.hopper(cooldown=8)),
            "full, the hopper under it idle":
                drained_tap(full, Contents.hopper(cooldown=0)),
            "full of ender pearls, a hopper under it": drained_tap(pearls, gate),
        }
        taps = {
            "full, nothing under it": drained_tap(full),
            "a stack short of its size, a hopper under it":
                drained_tap([Stack("iron_ingot", 64)] * 4 + [Stack("iron_ingot", 63)], gate),
            "a slot empty, a hopper under it":
                drained_tap([Stack("iron_ingot", 64)] * 4, gate),
            "a sorter's filter over its locked gate": locked,
        }
        for name, (states, tiles) in keeps.items():
            layout = tapped(states, tiles)
            with self.subTest(name=name):
                self.assertEqual(sc.ticker_ordered(layout), DRAINED_SENTENCE)
            base = sc._canonical(layout)
            for facing, mirrored in FRAMES:
                with self.subTest(name=name, frame=(facing, mirrored)):
                    self.assertIsNotNone(sc.ticker_ordered(turned(base, facing, mirrored)))
        for name, (states, tiles) in taps.items():
            layout = tapped(states, tiles)
            with self.subTest(name=name):
                self.assertIsNone(sc.ticker_ordered(layout))
            base = sc._canonical(layout)
            for facing, mirrored in FRAMES:
                with self.subTest(name=name, frame=(facing, mirrored)):
                    self.assertIsNone(sc.ticker_ordered(turned(base, facing, mirrored)))

    def test_a_mapping_of_bare_states_shows_no_tap(self):
        """A mapping holds no block entity, so the tap given as one keeps its
        sentence, as the same cells stored with no tiles do."""
        cells = {cell: BlockState.parse(text) for cell, text in TAP_STATES.items()}
        self.assertEqual(sc.ticker_ordered(cells), TAP_SENTENCE)
        self.assertEqual(sc.ticker_ordered(stood(TAP_STATES)), TAP_SENTENCE)


class RenderingTests(unittest.TestCase):
    """``rendering_digest``: what the game is handed of a layout's block
    entities and entities, which a layout's pin, taken over what they are
    meant to hold, does not say. Its text is this library's own, pinned
    here as the function documents it."""

    def test_a_layout_holding_neither_has_none(self):
        self.assertIsNone(sc.rendering_digest(lamp_line()))
        self.assertIsNone(sc.rendering_digest(stood({(0, 0, 0): HOPPER["east"]})))

    def test_the_text_is_each_block_entity_then_each_entity(self):
        layout = stocked()
        text = "".join(
            [f"0 1 0 {to_snbt(layout.block_entities[(0, 1, 0)])}\n",
             f"1 1 0 {to_snbt(layout.block_entities[(1, 1, 0)])}\n"]
            + [f"{to_snbt(tag)}\n" for tag in layout.entities])
        self.assertEqual(sc.rendering_digest(layout),
                         hashlib.sha256(text.encode("utf-8")).hexdigest())

    def test_the_block_entities_come_in_y_z_x_order_of_their_cells(self):
        """Each block entity's line comes in ``(y, z, x)`` order of its cell,
        whatever order the schematic keeps them in: a chest at ``(1, 0,
        0)``, a hopper at ``(0, 0, 1)`` and a barrel at ``(0, 1, 0)``, three
        cells every other order of the axes puts in another order."""
        layout = stood({(1, 0, 0): CHEST, (0, 0, 1): HOPPER["north"],
                        (0, 1, 0): "minecraft:barrel[facing=up,open=false]"})
        chest, hopper, barrel = (Contents.chest().nbt(DV), hopper_holds().nbt(DV),
                                 Contents.barrel().nbt(DV))
        layout.block_entities = {(0, 0, 1): hopper, (0, 1, 0): barrel, (1, 0, 0): chest}
        text = (f"1 0 0 {to_snbt(chest)}\n0 0 1 {to_snbt(hopper)}\n"
                f"0 1 0 {to_snbt(barrel)}\n")
        self.assertEqual(sc.rendering_digest(layout),
                         hashlib.sha256(text.encode("utf-8")).hexdigest())

    def test_a_fresh_uuid_and_the_order_of_a_mapping_move_nothing(self):
        expected = sc.rendering_digest(stocked())
        named = stocked()
        named.entities[1]["UUID"] = TagIntArray([1, 2, 3, 4])
        backward = stocked()
        backward.block_entities = dict(reversed(list(backward.block_entities.items())))
        for layout in (named, backward):
            self.assertEqual(sc.rendering_digest(layout), expected)
        for change in (lambda s: s.entities.reverse(),
                       lambda s: s.block_entities[(0, 1, 0)].__setitem__(
                           "TransferCooldown", TagInt(-1)),
                       lambda s: s.entities[0]["Rotation"].__setitem__(
                           0, TagFloat(180.0))):
            moved = stocked()
            change(moved)
            self.assertNotEqual(sc.rendering_digest(moved), expected)


# --------------------------------------------------------------------------
# Hash classes
# --------------------------------------------------------------------------


def java_hash(x: int, y: int, z: int) -> int:
    """``Vec3i.hashCode`` step by step, every operation wrapped as the JVM
    wraps an int."""
    def wrap(value):
        value &= 0xFFFFFFFF
        return value - (1 << 32) if value & 0x80000000 else value
    return wrap(wrap(wrap(y + wrap(z * 31)) * 31) + x)


def footprint_offsets(size) -> list:
    width, height, depth = size
    return [dx + 31 * dy + 961 * dz for dy in range(-1, height + 1)
            for dz in range(-1, depth + 1) for dx in range(-1, width + 1)]


def bucket_vector(reference, offsets) -> tuple:
    h = sc.position_hash(*reference)
    return tuple(((v := (h + k) & 0xFFFFFFFF) ^ (v >> 16)) & 15 for k in offsets)


#: Direction.values(), the order the evaluator adds a wire's neighbors in.
DIRECTIONS = ("self", "down", "up", "north", "south", "west", "east")


class HashTests(unittest.TestCase):
    def test_the_hand_checked_samples(self):
        self.assertEqual(sc.position_hash(0, 100, 0), 3100)
        self.assertEqual(" ".join(sc.wire_set_order(0, 100, 0)),
                         "up north west self down south east")
        self.assertEqual(" ".join(sc.wire_set_order(1000, 70, -300)),
                         "down south east self up north west")

    def test_the_jvms_own_samples(self):
        """``bench.json``'s ``hash_samples``: the reference of every copy of
        ``bench.lamp_line`` facing south in launch 1, repeat 1, with the
        hash and the wire set's order the game itself computed there --
        ``BlockPos.hashCode``, and a real ``Sets.newHashSet`` filled as the
        evaluator fills it. The model agrees at all 272: the 256 interior
        classes once each, and the 16 seamed residues the case's verdict
        lists. The interior samples meet exactly six orders -- the wire's
        own cell, its up, north and west neighbors, and its down, south and
        east ones, as three groups ranked every way -- and the seamed ones
        meet orders no interior site makes."""
        data = shipped("bench.json")
        case = next(case for case in data["cases"]
                    if (case["rule"], case["facing"], case["mirrored"])
                    == ("bench.lamp_line", "south", False))
        size = tuple(case["size"])
        self.assertEqual(size, (6, 2, 3))
        samples = data["hash_samples"]
        self.assertEqual(len(samples), 272)
        wrong = [sample for sample in samples
                 if sc.position_hash(*sample[:3]) != sample[3]
                 or " ".join(sc.wire_set_order(*sample[:3])) != sample[4]]
        self.assertEqual(wrong, [])
        classes, residues, inner, outer = [], [], set(), set()
        for x, y, z, _, order in samples:
            site = sc.hash_class((x, y, z), size)
            if site.interior:
                classes.append(site.index)
                inner.add(order)
            else:
                residues.append(site.residue)
                outer.add(order)
        self.assertEqual(sorted(classes), list(range(256)))
        self.assertEqual(sorted(residues), case["seams"])
        groups = ("self", "up north west", "down south east")
        self.assertEqual(inner, {" ".join(ranked) for ranked in itertools.permutations(groups)})
        self.assertTrue(outer - inner)

    def test_the_hash_wraps_as_a_java_int(self):
        literal = {(0, 0, 0): 0, (1, 0, 0): 1, (0, 1, 0): 31, (0, 0, 1): 961,
                   (-1, 0, 0): -1, (2147483647, 0, 0): 2147483647,
                   (2147483647, 1, 0): -2147483618, (0, 0, -2147483648): -2147483648,
                   (30000000, 319, 30000000): java_hash(30000000, 319, 30000000)}
        for cell, h in literal.items():
            with self.subTest(cell=cell):
                self.assertEqual(sc.position_hash(*cell), h)
        rng = random.Random(7)
        for _ in range(2000):
            cell = (rng.randint(-2**31, 2**31 - 1), rng.randint(-2**31, 2**31 - 1),
                    rng.randint(-2**31, 2**31 - 1))
            self.assertEqual(sc.position_hash(*cell), java_hash(*cell), cell)
            self.assertLessEqual(-2**31, sc.position_hash(*cell))
            self.assertLess(sc.position_hash(*cell), 2**31)
        for bad in ((0.5, 0, 0), (True, 0, 0), ("0", 0, 0)):
            with self.assertRaises(NBTError):
                sc.position_hash(*bad)

    def test_the_hash_is_linear_in_the_offset(self):
        rng = random.Random(11)
        for _ in range(500):
            base = (rng.randint(-3 * 10**7, 3 * 10**7), rng.randint(-64, 319),
                    rng.randint(-3 * 10**7, 3 * 10**7))
            step = (rng.randint(-70, 70), rng.randint(-20, 20), rng.randint(-70, 70))
            moved = tuple(a + b for a, b in zip(base, step))
            k = step[0] + 31 * step[1] + 961 * step[2]
            self.assertEqual(sc.position_hash(*moved) & 0xFFFFFFFF,
                             (sc.position_hash(*base) + k) & 0xFFFFFFFF)

    def test_a_bucket_is_its_low_bits_xor_bits_sixteen_to_nineteen(self):
        rng = random.Random(3)
        for _ in range(500):
            cell = (rng.randint(-3 * 10**7, 3 * 10**7), rng.randint(-64, 319),
                    rng.randint(-3 * 10**7, 3 * 10**7))
            h = sc.position_hash(*cell) & 0xFFFFFFFF
            self.assertEqual(sc.bucket(*cell), (h & 15) ^ ((h >> 16) & 15))

    def test_neighbors_in_one_bucket_keep_the_order_they_were_added_in(self):
        rng = random.Random(5)
        offsets = dict(zip(DIRECTIONS, ((0, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1),
                                        (0, 0, 1), (-1, 0, 0), (1, 0, 0))))
        for _ in range(500):
            x, y, z = (rng.randint(-10**6, 10**6), rng.randint(-64, 319),
                       rng.randint(-10**6, 10**6))
            order = sc.wire_set_order(x, y, z)
            self.assertEqual(sorted(order), sorted(DIRECTIONS))
            buckets = [sc.bucket(x + dx, y + dy, z + dz)
                       for dx, dy, dz in (offsets[name] for name in order)]
            self.assertEqual(buckets, sorted(buckets))
            for a, b in zip(order, order[1:]):
                if sc.bucket(*(c + d for c, d in zip((x, y, z), offsets[a]))) == \
                        sc.bucket(*(c + d for c, d in zip((x, y, z), offsets[b]))):
                    self.assertLess(DIRECTIONS.index(a), DIRECTIONS.index(b))

    def test_the_lamp_lines_dust_meets_twenty_two_joint_orders(self):
        """Over the 256 classes, the four dust cells of ``bench.lamp_line``
        meet 22 distinct orders between them: the count read on the game's
        own classpath, held here to the model."""
        dust = [(1, 1, 1), (2, 1, 1), (3, 1, 1), (3, 1, 2)]
        joint, classes = set(), set()
        for low in range(16):
            for high in range(16):
                reference = (4096 + 65536 * high + low, 0, 0)
                classes.add(sc.site_class(reference, (6, 2, 3)))
                joint.add(tuple(sc.wire_set_order(reference[0] + dx, dy, dz)
                                for dx, dy, dz in dust))
        self.assertEqual(classes, set(range(256)))
        self.assertEqual(len(joint), 22)

    def test_the_bands_edges(self):
        one = (1, 1, 1)
        reach = 1 + 31 + 961
        self.assertFalse(sc.hash_class((992, 0, 0), one).interior)
        self.assertTrue(sc.hash_class((993, 0, 0), one).interior)
        self.assertTrue(sc.hash_class((65535 - reach, 0, 0), one).interior)
        self.assertFalse(sc.hash_class((65536 - reach, 0, 0), one).interior)
        size = (11, 2, 12)
        reach = 11 + 62 + 11532
        self.assertTrue(sc.hash_class((65535 - reach, 0, 0), size).interior)
        self.assertFalse(sc.hash_class((65536 - reach, 0, 0), size).interior)
        self.assertEqual(sc.FOOTPRINT_LOW, -1 - 31 - 961)

    def test_a_class_its_index_and_its_words(self):
        site = sc.hash_class((1033, 0, 0), (1, 1, 1))
        self.assertEqual((site.low, site.high, site.interior), (9, 0, True))
        self.assertEqual((site.index, str(site)), (9, "class 9"))
        high = sc.hash_class((3 * 65536 + 1000, 0, 0), (1, 1, 1))
        self.assertEqual((high.low, high.high, high.index), (1000 & 15, 3, (1000 & 15) + 48))
        self.assertEqual(sc.site_class((3 * 65536 + 1000, 0, 0), (1, 1, 1)), high.index)
        seamed = sc.hash_class((0x8f3a1 - 0x80000, 0, 0), (1, 1, 1))
        self.assertEqual(seamed.residue, 0x0f3a1)
        seamed = sc.hash_class((5 * 65536 + 20, 0, 0), (1, 1, 1))
        self.assertFalse(seamed.interior)
        self.assertIsNone(seamed.index)
        self.assertIsNone(sc.site_class((5 * 65536 + 20, 0, 0), (1, 1, 1)))
        self.assertEqual(str(seamed), "seamed, residue 0x50014")
        # Twenty bits: bit 19 of the hash is the residue's own.
        top = sc.hash_class((0x80064, 0, 0), (6, 2, 3))
        self.assertEqual((top.residue, top.interior), (0x80064, False))
        self.assertEqual(str(top), "seamed, residue 0x80064")
        for reference, size in (((0, 0), (1, 1, 1)), ((0, 0, 0.5), (1, 1, 1)),
                                ((0, 0, 0), (0, 1, 1)), ((0, 0, 0), (1, 1))):
            with self.assertRaises(NBTError):
                sc.hash_class(reference, size)

    def test_one_interior_class_meets_one_set_of_buckets(self):
        rng = random.Random(13)
        size = (6, 2, 3)
        offsets = footprint_offsets(size)
        by_class: dict = {}
        while sum(len(v) // 2 for v in by_class.values()) < 1000:
            reference = (rng.randint(-3 * 10**7, 3 * 10**7), rng.randint(-64, 319),
                         rng.randint(-3 * 10**7, 3 * 10**7))
            site = sc.hash_class(reference, size)
            if site.interior:
                by_class.setdefault(site.index, []).append(reference)
        pairs = 0
        for index, references in sorted(by_class.items()):
            for a, b in zip(references[::2], references[1::2]):
                self.assertEqual(bucket_vector(a, offsets), bucket_vector(b, offsets),
                                 (index, a, b))
                pairs += 1
        self.assertGreaterEqual(pairs, 1000)
        self.assertGreater(len(by_class), 200)

    def test_one_residue_meets_one_set_of_buckets_seamed_or_not(self):
        rng = random.Random(17)
        size = (1, 1, 12)
        offsets = footprint_offsets(size)
        seamed = 0
        for _ in range(1000):
            a = (rng.randint(-3 * 10**7, 3 * 10**7), rng.randint(-64, 319),
                 rng.randint(-3 * 10**7, 3 * 10**7))
            m = rng.randint(-200, 200)
            b = (a[0] + 125 * m, a[1], a[2] + 1091 * m)
            self.assertEqual(sc.hash_class(a, size).residue,
                             sc.hash_class(b, size).residue)
            self.assertEqual(bucket_vector(a, offsets), bucket_vector(b, offsets))
            seamed += not sc.hash_class(a, size).interior
            # Half of 2**20 is no whole turn: the residue keeps bit 19.
            c = (a[0] + (1 << 19), a[1], a[2])
            self.assertNotEqual(sc.hash_class(a, size).residue,
                                sc.hash_class(c, size).residue)
        self.assertGreater(seamed, 100)

    def test_a_residue_is_twenty_bits_because_bit_nineteen_moves_an_order(self):
        """Two seamed sites that agree below bit 19 and differ in it meet
        other orders: ``bench.lamp_line``'s dust at its (3, 1, 1) and
        (3, 1, 2) iterates otherwise at (100, 0, 0) than 2**19 east, so a
        residue cut to 19 bits would grant one site the other's verdict."""
        size = (6, 2, 3)
        a, b = (100, 0, 0), (100 + (1 << 19), 0, 0)
        first, second = sc.hash_class(a, size), sc.hash_class(b, size)
        self.assertFalse(first.interior or second.interior)
        self.assertEqual(first.residue ^ second.residue, 1 << 19)
        for dust in ((3, 1, 1), (3, 1, 2)):
            self.assertNotEqual(
                sc.wire_set_order(*(c + d for c, d in zip(a, dust))),
                sc.wire_set_order(*(c + d for c, d in zip(b, dust))), dust)
        verdict = proven.Verdict("south", False, "pass", frozenset(), frozenset(
            {first.residue}), True, ("s",), ("0" * 64,), None, "r", "bench", "0" * 64,
            True, 2, 5, "26.3", 5023)
        self.assertTrue(sc.covers(verdict, a, size))
        self.assertFalse(sc.covers(verdict, b, size))

    def test_the_bucket_vector_shortcut_is_the_bucket_of_each_cell(self):
        rng = random.Random(19)
        size = (3, 2, 3)
        for _ in range(20):
            reference = (rng.randint(-10**6, 10**6), rng.randint(-64, 319),
                         rng.randint(-10**6, 10**6))
            direct = tuple(sc.bucket(reference[0] + dx, reference[1] + dy,
                                     reference[2] + dz)
                           for dy in range(-1, 3) for dz in range(-1, 4)
                           for dx in range(-1, 4))
            self.assertEqual(direct, bucket_vector(reference, footprint_offsets(size)))

    def test_the_seamed_fractions_of_the_table(self):
        table = {(3, 2, 3): 6.0, (6, 2, 3): 6.0, (3, 2, 6): 10.4, (11, 2, 12): 19.2,
                 (12, 2, 11): 17.8, (3, 3, 23): 35.4, (8, 4, 8): 13.4,
                 (16, 8, 16): 25.4, (24, 6, 24): 37.0, (32, 8, 32): 48.9,
                 (48, 12, 48): 72.5, (64, 16, 64): 96.2, (3, 3, 68): 100.0}
        for size, percent in table.items():
            with self.subTest(size=size):
                self.assertEqual(round(100 * sc.seamed_fraction(size), 1), percent)
        reach = 64542
        self.assertEqual(sc.seamed_fraction((reach - 961 - 31, 1, 1)), 65535 / 65536)
        self.assertEqual(sc.seamed_fraction((reach - 961 - 31 + 1, 1, 1)), 1.0)

    def test_the_fraction_counts_the_sites(self):
        size = (40, 3, 30)
        offsets = footprint_offsets(size)
        low, high = min(offsets), max(offsets)
        seamed = sum(not (0 <= word + low and word + high <= 0xFFFF)
                     for word in range(65536))
        self.assertEqual(seamed / 65536, sc.seamed_fraction(size))

    def test_the_nearest_interior_shifts_lead_to_interior_sites(self):
        rng = random.Random(23)
        for size in ((6, 2, 3), (11, 2, 12), (3, 3, 23), (40, 10, 40)):
            found = 0
            while found < 25:
                reference = (rng.randint(-10**6, 10**6), rng.randint(-64, 319),
                             rng.randint(-10**6, 10**6))
                if sc.hash_class(reference, size).interior:
                    continue
                found += 1
                shifts = sc.nearest_interior(reference, size)
                self.assertEqual(len(shifts), 6)
                self.assertEqual(sorted(sum(1 for c in s if c) for s in shifts), [1] * 6)
                distances = [max(map(abs, s)) for s in shifts]
                self.assertEqual(distances, sorted(distances))
                for shift in shifts:
                    moved = tuple(a + b for a, b in zip(reference, shift))
                    self.assertTrue(sc.hash_class(moved, size).interior, (reference, shift))
                    axis = next(i for i, c in enumerate(shift) if c)
                    sign = 1 if shift[axis] > 0 else -1
                    # Along x the seam is one run of the low word, so the
                    # shift is nearest when the one before it is seamed;
                    # along y and z every shorter step is looked at.
                    nearer = [abs(shift[axis]) - 1] if axis == 0 else \
                        range(1, abs(shift[axis]))
                    for distance in nearer:
                        if distance < 1:
                            continue
                        step = [0, 0, 0]
                        step[axis] = sign * distance
                        closer = tuple(a + b for a, b in zip(reference, step))
                        self.assertFalse(sc.hash_class(closer, size).interior)
        self.assertEqual(sc.nearest_interior((0, 64, 0), (6, 2, 3)), ((0, 0, 0),))
        self.assertEqual(sc.nearest_interior((0, 0, 0), (3, 3, 68)), ())
        self.assertEqual(sc.nearest_interior((500, 0, 0), (11, 2, 12))[0], (0, 0, 1))


#: Each of the wire evaluator's seven cells by its name: the wire and
#: ``Direction.values()``' offsets.
OFFSETS = {"self": (0, 0, 0), "down": (0, -1, 0), "up": (0, 1, 0),
           "north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
           "east": (1, 0, 0)}


def java_bucket(cell) -> int:
    """A 16-bucket ``HashMap``'s bucket of ``cell``, from :func:`java_hash`:
    ``(h ^ h >>> 16) & 15``."""
    h = java_hash(*cell) & 0xFFFFFFFF
    return (h ^ (h >> 16)) & 15


class MapOrderTests(unittest.TestCase):
    """:func:`map_order`, the order a 16-bucket ``HashMap`` filled with
    cells is walked in: buckets ascending, each chain in the order added.
    The wire evaluator's set is such a map, so its order at a wire's seven
    cells is ``wire_set_order``'s; and the two cases that would grow the
    table past 16 buckets, where no hash class fixes the order, are
    refused."""

    def test_a_wires_seven_cells_come_in_the_wire_sets_order(self):
        """At 64 sites drawn by ``cell_hash``, 8 of them seamed, so a
        carry across bits 16 to 19 is crossed as well."""
        interior, seamed = [], []
        index = 0
        while len(interior) < 56 or len(seamed) < 8:
            roll = [cell_hash(index, axis, 0, 0x5EED) for axis in range(3)]
            site = (roll[0] % 60_000_000 - 30_000_000, roll[1] % 384 - 64,
                    roll[2] % 60_000_000 - 30_000_000)
            kept = seamed if not sc.hash_class(site, (1, 1, 1)).interior else interior
            if len(kept) < (8 if kept is seamed else 56):
                kept.append(site)
            index += 1
        for site in interior + seamed:
            with self.subTest(site=site):
                cells = [tuple(a + b for a, b in zip(site, OFFSETS[name]))
                         for name in DIRECTIONS]
                expected = [tuple(a + b for a, b in zip(site, OFFSETS[name]))
                            for name in sc.wire_set_order(*site)]
                self.assertEqual(list(sc.map_order(cells)), expected)

    def test_buckets_ascend_and_each_chain_keeps_the_order_given(self):
        # x + 16 keeps bits 0 to 19 of the hash's bucket: one bucket.
        given = [(32, 5, 7), (1, 5, 7), (0, 5, 7), (16, 5, 7), (17, 5, 7), (0, 6, 7)]
        found = sc.map_order(given)
        self.assertEqual(sorted(found), sorted(given))
        buckets = [java_bucket(cell) for cell in found]
        self.assertEqual(buckets, sorted(buckets))
        for number in set(buckets):
            with self.subTest(bucket=number):
                self.assertEqual([c for c in found if java_bucket(c) == number],
                                 [c for c in given if java_bucket(c) == number])
        self.assertEqual(sc.map_order([(16, 5, 7), (0, 5, 7)]), ((16, 5, 7), (0, 5, 7)))
        self.assertEqual(sc.map_order([(0, 5, 7), (16, 5, 7)]), ((0, 5, 7), (16, 5, 7)))
        self.assertEqual(sc.map_order([]), ())
        self.assertEqual(sc.map_order([[1, 2, 3]]), ((1, 2, 3),))

    def test_thirteen_cells_and_nine_in_a_bucket_are_refused_by_their_words(self):
        twelve = [(x, 0, 0) for x in range(12)]
        self.assertEqual(len(sc.map_order(twelve)), 12)
        refusal(self, lambda: sc.map_order(twelve + [(12, 0, 0)]),
                "a piston's map holds at most 12 cells (MAX_PUSH_DEPTH), not 13: past "
                "12 a HashMap grows beyond the 16 buckets a hash class speaks for")
        one_bucket = [(16 * k, 0, 0) for k in range(9)]
        self.assertEqual({java_bucket(cell) for cell in one_bucket}, {0})
        self.assertEqual(sc.map_order(one_bucket[:8]), tuple(one_bucket[:8]))
        refusal(self, lambda: sc.map_order(one_bucket),
                "9 of these cells fall in bucket 0: a HashMap grows at nine, and its "
                "order is then no function of a hash class")
        refusal(self, lambda: sc.map_order(one_bucket + [(1, 0, 0)]),
                "9 of these cells fall in bucket 0")

    def test_a_cell_twice_or_no_cell_is_refused(self):
        refusal(self, lambda: sc.map_order([(0, 0, 0), (1, 0, 0), (0, 0, 0)]),
                "map_order: the cell (0, 0, 0) is given twice")
        for cells in ([(0, 0)], [(0, 0, True)], ["abc"], [(0.5, 0, 0)]):
            with self.subTest(cells=cells):
                refusal(self, lambda: sc.map_order(cells), "map_order: a cell")
        # A set's order is nobody's, and a value that is no collection is
        # refused in the same words, never a bare TypeError.
        for cells in ("abc", b"abc", {(0, 0, 0): 1}, {(0, 0, 0), (1, 0, 0)},
                      frozenset({(0, 0, 0)}), None, 7):
            with self.subTest(cells=cells):
                refusal(self, lambda: sc.map_order(cells),
                        "map_order takes a sequence of cells")
        # A generator is an order somebody gave.
        self.assertEqual(sc.map_order(cell for cell in [(0, 0, 0)]), ((0, 0, 0),))

    #: ``bench.clear_order``'s cells its sticky piston's pull vacates, in
    #: its layout's own cells: the slime and the granite on it and the one
    #: south of it, as the resolver lists them and so as the map is filled
    #: -- the slime first, then its branches as ``Direction.values()``
    #: walks them, up before south (``addBranchingBlocks``, javap 26.3).
    #: The observer watching the upper granite fires the piston facing
    #: down, the one watching the southern granite the piston facing north.
    CLEAR_VACATED = ((3, 2, 2), (3, 3, 2), (3, 2, 3))

    def test_bench_clear_orders_winner_at_every_copy_is_the_map_order_of_its_cells(self):
        """The game's own answer, ``bench.json``: at the reference of every
        copy of ``bench.clear_order`` -- each interior class its two groups
        name, and each seamed residue at the cell its ``seam_refs`` names
        -- the granite whose cell :func:`map_order` puts first among the
        three the pull vacates names the piston that won the cell between
        the two in that copy's trace: the first thing sampled there that
        is no air, a moving piston facing ``down`` or ``north``. The race
        split two ways, 128 classes each, every copy as the order says."""
        data = shipped("bench.json")
        record, = [r for r in data["cases"] if r["rule"] == "bench.clear_order"]
        self.assertEqual((record["verdict"], len(record["groups"])), ("varies", 2))
        size = tuple(record["size"])
        named = dict(zip(record["seams"], map(tuple, record["seam_refs"])))
        winners, classes, residues = [], [], []
        for group in record["groups"]:
            sample = data["traces"][group["trace"]]["samples"]["x"]
            shown = [BlockState.parse(sample["palette"][slots[0]])
                     for _, _, slots in sample["runs"]]
            first = next(state for state in shown if state.name != "minecraft:air")
            self.assertEqual(first.name, "minecraft:moving_piston")
            winner = first.properties["facing"]
            winners.append(winner)
            ran = list(range(256)) if group["classes"] == "all" else group["classes"]
            sites = []
            for index in ran:
                reference = (4096 + 65536 * (index >> 4) + (index & 15), 0, 0)
                site = sc.hash_class(reference, size)
                self.assertEqual((site.interior, site.index), (True, index))
                sites.append(reference)
            for residue in group["seams"]:
                site = sc.hash_class(named[residue], size)
                self.assertEqual((site.interior, site.residue), (False, residue))
                sites.append(named[residue])
            for reference in sites:
                with self.subTest(winner=winner, reference=reference):
                    cells = [tuple(r + c for r, c in zip(reference, cell))
                             for cell in self.CLEAR_VACATED]
                    granite = next(cell for cell in sc.map_order(cells)
                                   if cell != cells[0])
                    self.assertEqual("down" if granite == cells[1] else "north", winner)
            classes += ran
            residues += group["seams"]
            if group["classes"] != "all":
                self.assertEqual(len(ran), 128, winner)
        self.assertEqual(sorted(winners), ["down", "north"])
        self.assertEqual(sorted(classes), list(range(256)))
        self.assertEqual(sorted(residues), record["seams"])


# --------------------------------------------------------------------------
# Verdicts
# --------------------------------------------------------------------------

PIN = "1" * 64
TWIN = "2" * 64
QUIET = "3" * 64
SPLIT = "4" * 64


def digest_of(word: str) -> str:
    import hashlib
    return hashlib.sha256(word.encode()).hexdigest()


def fixture_case(**fields) -> dict:
    case = {"rule": "bench.lamp_line", "facing": "south", "mirrored": False,
            "scenario_name": "toggle", "pin": PIN, "placed": digest_of("placed"),
            "scenario": digest_of("toggle"), "compiled": digest_of("compiled"),
            "size": [6, 2, 3], "expect": "pass", "verdict": "pass",
            "deterministic": True, "positional": True, "classes": "all",
            "seams": [17, 40000], "runs": {"launches": 2, "repeats": 5, "copies": 2720},
            "held": 2720, "trace": digest_of("trace"), "wake_changes": 0,
            "measures": {"dark": 6, "lit": 2},
            "played": {"minecraft:lever": ["powered"]}, "build_changes": {},
            "groups": None, "failures": None, "spread": None}
    case.update(fields)
    return case


def failure(**fields) -> dict:
    record = {"scenario": "toggle", "expect": "lit at (5, 1, 2) asked {lit: true}",
              "launch": 1, "repeat": 1, "copy": "c000",
              "observed": "minecraft:redstone_lamp[lit=false]", "tick": 28}
    record.update(fields)
    return record


def synthetic_fixture() -> dict:
    """A family fixture of every kind of case: a pass in two frames, a twin
    that failed, a layout that reaches no position-ordered collection, a
    case that varied, and one rule with two scenarios."""
    placed_west = digest_of("placed west")
    return {
        "format": 1, "family": "bench", "game": "26.3", "data_version": 5023,
        "features": ["trade_rebalance", "vanilla"],
        "disabled": ["minecart_improvements", "redstone_experiments"],
        "bench": digest_of("Bench.java"), "protocol": 2,
        "cases": [
            fixture_case(),
            fixture_case(facing="west", placed=placed_west, classes=list(range(200)),
                         seams=[17]),
            fixture_case(rule="bench.lamp_line_twin", pin=TWIN, expect="fail",
                         verdict="fail", held=0, trace=None, measures={"lit": None},
                         played=None, groups=[{"trace": digest_of("a"), "copies": 2720,
                                               "classes": "all", "seams": [17, 40000],
                                               "executions": [[1, 1]]}],
                         failures=[failure(), failure(copy="c001")]),
            fixture_case(rule="bench.observer_rest", pin=QUIET, positional=False,
                         classes=[11, 48, 85], seams=[], scenario_name="rest",
                         runs={"launches": 2, "repeats": 5, "copies": 10}, held=10,
                         measures={}),
            fixture_case(rule="bench.locational", pin=SPLIT, expect="varies",
                         verdict="varies", trace=None, played=None,
                         deterministic=False, scenario_name="push",
                         groups=[{"trace": digest_of("east"), "copies": 1360,
                                  "classes": list(range(0, 128)), "seams": [1, 2],
                                  "executions": [[1, 1]]},
                                 {"trace": digest_of("west"), "copies": 1360,
                                  "classes": [128, 129, 131], "seams": [],
                                  "executions": [[1, 1]]}]),
            fixture_case(facing="west", placed=placed_west, scenario_name="again",
                         scenario=digest_of("again"), classes=list(range(100, 256)),
                         seams=[17, 99], deterministic=False,
                         runs={"launches": 1, "repeats": 3, "copies": 1360},
                         held=1360),
        ],
        "traces": {digest_of("trace"): {"events": []}},
    }


class VerdictTests(unittest.TestCase):
    def write(self, data) -> str:
        handle, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(handle, "wb") as out:
            out.write((json.dumps(data, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        self.addCleanup(os.remove, path)
        return path

    def test_verdicts_are_read_from_the_table_when_asked(self):
        table = sc.read_verdicts(self.write(synthetic_fixture()))
        self.assertEqual(sc.verdicts(PIN), ())
        self.assertIsNone(sc.verdict_for(PIN, "south", False))
        with mock.patch.object(proven, "VERDICTS", table):
            self.assertEqual([v.facing for v in sc.verdicts(PIN)], ["south", "west"])
            self.assertEqual(sc.verdict_for(PIN, "west", False).outcome, "pass")
            self.assertIsNone(sc.verdict_for(PIN, "west", True))
            self.assertIsNone(sc.verdict_for("5" * 64, "south", False))
            self.assertEqual(sc.verdict_for(TWIN, "south", False).outcome, "fail")
        self.assertEqual(sc.verdict_for(PIN, "south", False, verdicts=table),
                         table[PIN][0])
        for facing, mirrored in (("up", False), ("south", 0), ("South", False)):
            with self.assertRaises(NBTError):
                sc.verdict_for(PIN, facing, mirrored, verdicts=table)

    def test_the_shipped_table_is_read_as_it_stands(self):
        """``proven.py`` answers for the family fixtures it was composed
        from, verdict for verdict, and every family vendored is there to
        hold it to -- the bench's self-tests, the part rigs, the piston
        rigs, LampSwitch, HopperRun, RetractableBridge, PistonDoor(2, 2),
        ItemSorter, ObserverTap, SwitchedLights, NightLights, RepeaterClock,
        HopperClock, DaylightClock, HatchEntrance, HiddenDoor,
        PistonDoor3, CombinationLock, SmelterArray, CaneFarm, GourdFarm,
        FlyingMachine, SevenSegment, JebDoor, VaultDoor, PaintingDoor,
        BookKey, TFlipFlop, MemoryArray, Ram, Calculator, PistonElevator,
        PistonDoor4, PistonBolt, NoteSequencer, FireworkShow, BambooFarm,
        DropperElevator, PistonHarvester, CartStation, TradingHall,
        UnloadStation, StorageHall, Bomber, ItemStream, BubbleLift,
        BubbleElevator, WaterHarvestField, ChickenCooker, CrammingPen,
        ShearStation, HoneyStation, TreeFarm, SpawnerGrinder, MobTower,
        IronFarm, PortalGoldFarm and Alu -- so a fixture lost, or the whole
        directory, fails here rather than reading as nothing to hold:
        silence is never approval. A phase that vendors a family adds it to
        the list. The capture fixture under ``captured/`` is none of them,
        and no capture layout is a verdict here."""
        self.assertEqual(sc.verdicts("0" * 64), tuple(proven.VERDICTS.get("0" * 64, ())))
        for pin, found in proven.VERDICTS.items():
            for verdict in found:
                self.assertIs(sc.verdict_for(pin, verdict.facing, verdict.mirrored),
                              verdict)
        families = shipped_names()
        self.assertEqual(families, sorted(FAMILY_FILES))
        self.assertNotIn("captures.json", families)
        self.assertTrue(proven.VERDICTS)
        self.assertTrue(proven.PLAYED)
        folder = os.path.join(ROOT, "fixtures", "machines")
        for name in families:
            for pin, found in sc.read_verdicts(os.path.join(folder, name)).items():
                for verdict in found:
                    with self.subTest(family=name, rule=verdict.rule,
                                      frame=(verdict.facing, verdict.mirrored)):
                        self.assertEqual(sc.verdict_for(pin, verdict.facing,
                                                        verdict.mirrored), verdict)

    def test_the_committed_fixtures_are_read_as_the_files_hold_them(self):
        """The memos the shipped halves read through stand in for the
        files: every committed family fixture parsed as ``json.load``
        parses it, and handed out afresh, so what one test changes the
        next never sees; and what the loaders made of it once is what they
        make of that parse."""
        names = shipped_names()
        self.assertIn("bench.json", names)
        for name in names:
            with open(os.path.join(MACHINES, name), encoding="utf-8") as handle:
                self.assertEqual(shipped(name), json.load(handle), name)
            self.assertEqual(loaded(name), (sc.fixture_verdicts(shipped(name)),
                                            sc.fixture_cases(shipped(name))), name)
        handed = shipped("bench.json")
        before = copy.deepcopy(handed)
        handed["cases"].clear()
        handed["hash_samples"][0][3] += 1
        self.assertEqual(shipped("bench.json"), before)

    def test_both_loaders_read_every_committed_fixture_as_it_was_written(self):
        """``read_cases`` gives each case of each committed fixture field
        for field as the fixture wrote it, and ``read_verdicts`` over them
        all is exactly the shipped ``proven.py``'s table, every pin's
        frames in ``FRAMES`` order: nothing in it that no fixture holds,
        whichever families have been vendored."""
        merged: dict = {}
        for name in shipped_names():
            data = shipped(name)
            table, records = loaded(name)
            with self.subTest(fixture=name):
                self.assertEqual(f"{data['family']}.json", name)
                self.assertEqual(records, tuple(sc.CaseRecord(
                    rule=case["rule"], facing=case["facing"], mirrored=case["mirrored"],
                    scenario_name=case["scenario_name"], pin=case["pin"],
                    placed=case["placed"], scenario=case["scenario"],
                    verdict=case["verdict"], deterministic=case["deterministic"],
                    held=case["held"], copies=case["runs"]["copies"],
                    wake_changes=case["wake_changes"], measures=case["measures"],
                    game=data["game"], rendered=case.get("rendered"),
                    seam_refs=None if case.get("seam_refs") is None
                    else tuple(map(tuple, case["seam_refs"])),
                    travels=None if case.get("travels") is None
                    else tuple((pose, tuple(((x, y, z), word) for x, y, z, word in seen))
                               for pose, seen in case["travels"]),
                    klass=case.get("class"), placed_class=case.get("placed_class"),
                    tiling=case.get("tiling"), placed_tiling=case.get("placed_tiling"),
                    tiles=case.get("tiles"),
                    items=None if case.get("items") is None
                    else tuple(tuple(filling) for filling in case["items"]),
                    plan=case.get("plan"), containment=case.get("containment"))
                    for case in data["cases"]))
                for pin, found in table.items():
                    self.assertEqual({verdict.family for verdict in found}, {data["family"]})
                    merged.setdefault(pin, []).extend(found)
        order = {frame: index for index, frame in enumerate(FRAMES)}
        merged = {pin: tuple(sorted(found, key=lambda v: order[(v.facing, v.mirrored)]))
                  for pin, found in merged.items()}
        # Pin by pin, frame by frame and field by field, never one
        # assertEqual over the whole table: its diff, 61 pins of frozensets
        # of 256 classes, takes seconds to build and nobody reads it. The
        # first pin, frame and field that differ are named instead.
        self.assertEqual(sorted(merged), sorted(proven.VERDICTS))
        for pin in sorted(merged):
            read, table = merged[pin], proven.VERDICTS[pin]
            self.assertEqual([(v.facing, v.mirrored) for v in read],
                             [(v.facing, v.mirrored) for v in table], pin)
            for one, other in zip(read, table):
                for field in proven.Verdict._fields:
                    found, held = getattr(one, field), getattr(other, field)
                    if found == held:
                        continue
                    if isinstance(found, frozenset) and isinstance(held, frozenset):
                        said = (f"the fixtures hold {sorted(found - held)[:8]} more, "
                                f"proven.py {sorted(held - found)[:8]} more")
                    else:
                        said = f"the fixtures say {found!r}, proven.py {held!r}"
                    self.fail(f"layout {pin[:12]}... facing {one.facing}"
                              f"{', mirrored' if one.mirrored else ''}: {field} "
                              f"differs: {said}")

    #: The bench's self-tests phase 1 vendored, each held below as the game
    #: judged it.
    PHASE_ONE_BENCH = ("bench.lamp_line", "bench.lamp_line_twin", "bench.locational",
                       "bench.observer_fires", "bench.observer_rest")

    #: The bench's self-tests phase 2 added -- the race of two hoppers for
    #: one slot, and an idle hopper written at the template's
    #: ``TransferCooldown`` of -1 and one written at 0 -- which the run that
    #: vendors every family again writes beside the five; what the game
    #: judged of each is held, case by case to the verdict its case
    #: expects, by ``tests/test_probe_machines.py``'s ``PinTests``.
    PHASE_TWO_BENCH = ("bench.hopper_cooldown", "bench.hopper_cooldown_rest",
                       "bench.ticker_race")

    #: The bench's self-tests phase 3 added -- the cells a sticky piston's
    #: pull vacates cleared in its map's order, which a site's position
    #: sets, and the hopper race whose side hoppers stand apart along x and
    #: z both -- which ``tests/test_motion_runs.py`` holds as the game
    #: judged them.
    PHASE_THREE_BENCH = ("bench.clear_order", "bench.ticker_race_2")

    #: The bench's self-tests the core set's third group added -- a sugar
    #: cane grown by the driver's growth step (``random_tick``) until it
    #: stands three high, and its twin, the cane on stone, which grows
    #: nothing -- which the run that vendored every family again on
    #: 2026-12-01 wrote beside the ten.
    GROUP_THREE_BENCH = ("bench.random_tick", "bench.random_tick_twin")

    @staticmethod
    def h1_bench() -> tuple:
        """The 71 self-tests harness H1 added (``tools/bench_cases.py``,
        held row by row to its design's table by ``tests/test_bench_cases.py``),
        which its cascade wrote beside the twelve on 2026-12-14: each row's
        rule, and its twin where it has one."""
        if __package__:
            from tests.test_bench_cases import TABLE
        else:
            from test_bench_cases import TABLE
        return tuple(f"bench.{rule}{suffix}" for rule, twin, _ in TABLE
                     for suffix in (("", "_twin") if twin else ("",)))

    def test_the_bench_fixture_holds_each_self_test_as_the_game_judged_it(self):
        """``bench.json``, the bench's own self-tests, through both loaders:
        ``bench.lamp_line`` passed in all eight frames, every copy
        of 2 launches x 5 repeats x 272 holding, one trace a frame, its
        wake changing nothing, the lamp lit 2 ticks and dark 6 after each
        use; its twin failed in every copy; the observer pair passed, the
        one at rest at a copy an execution, the one firing by its wake's
        own change; and the race varied, every copy holding. The cane
        grown by the growth step stood three high 31 ticks after it began
        in all ten copies, its traces free to differ, since the level's
        random picks which tick grows it, and the growth noted as play
        (``proven.PLAYED``, sugar cane's ``age``); its twin grew nothing in
        any copy. It holds the five phase 1 vendored, the three phase 2
        added (:data:`PHASE_TWO_BENCH`), the two phase 3 added
        (:data:`PHASE_THREE_BENCH`) and the two the third group added
        (:data:`GROUP_THREE_BENCH`) and harness H1's 71 (:meth:`h1_bench`),
        and no rule but those: every family was vendored again by H1's
        cascade, so none is missing."""
        table, read = loaded("bench.json")
        records: dict = {}
        for record in read:
            records.setdefault(record.rule, []).append(record)
        self.assertEqual(len(self.h1_bench()), 71)
        self.assertEqual(sorted(records), sorted(self.PHASE_ONE_BENCH + self.PHASE_TWO_BENCH
                                                 + self.PHASE_THREE_BENCH
                                                 + self.GROUP_THREE_BENCH
                                                 + self.h1_bench()))
        grown, = records["bench.random_tick"]
        self.assertEqual((grown.verdict, grown.deterministic, grown.held, grown.copies,
                          grown.wake_changes, grown.measures, grown.game),
                         ("pass", False, 10, 10, 0, {"grown": 31}, "26.4.1"))
        ungrown, = records["bench.random_tick_twin"]
        self.assertEqual((ungrown.verdict, ungrown.held, ungrown.copies,
                          ungrown.measures), ("fail", 0, 10, {"grown": None}))
        self.assertIn("age", proven.PLAYED["minecraft:sugar_cane"])
        lamp = records["bench.lamp_line"]
        self.assertEqual([(r.facing, r.mirrored) for r in lamp], list(FRAMES))
        for record in lamp:
            with self.subTest(frame=(record.facing, record.mirrored)):
                self.assertEqual((record.verdict, record.deterministic, record.held,
                                  record.copies, record.wake_changes, record.measures,
                                  record.scenario, record.game),
                                 ("pass", True, 2720, 2720, 0, {"dark": 6, "lit": 2},
                                  toggle().digest(), "26.4.1"))
        twin, = records["bench.lamp_line_twin"]
        self.assertEqual((twin.verdict, twin.held, twin.copies), ("fail", 0, 2720))
        rest, = records["bench.observer_rest"]
        self.assertEqual((rest.verdict, rest.held, rest.copies, rest.wake_changes,
                          rest.measures), ("pass", 10, 10, 0, {}))
        fires, = records["bench.observer_fires"]
        self.assertEqual((fires.verdict, fires.held, fires.copies, fires.wake_changes,
                          fires.measures), ("pass", 2720, 2720, 1, {"fired": 2}))
        race, = records["bench.locational"]
        self.assertEqual((race.verdict, race.deterministic, race.held, race.copies),
                         ("varies", False, 2720, 2720))

        lamp_pin = sc.schematic_digest(lamp_line())
        twin_pin = sc.schematic_digest(lamp_line(REPEATER.replace("facing=west",
                                                                  "facing=east")))
        self.assertEqual(({r.pin for r in lamp}, twin.pin), ({lamp_pin}, twin_pin))
        self.assertEqual([(v.facing, v.mirrored) for v in table[lamp_pin]], list(FRAMES))
        for verdict in table[lamp_pin]:
            self.assertEqual((verdict.outcome, verdict.classes, len(verdict.seams),
                              verdict.positional, verdict.deterministic, verdict.scenarios,
                              verdict.scenario_digests, verdict.failed, verdict.launches,
                              verdict.repeats),
                             ("pass", proven.ALL_CLASSES, 16, True, True, ("toggle",),
                              (toggle().digest(),), None, 2, 5))
        failed, = table[twin_pin]
        self.assertEqual((failed.outcome, failed.failed), (
            "fail", "toggle: lit at (5, 1, 2) asked {lit: true}, found "
                    "minecraft:redstone_lamp[lit=false] at tick 28"))
        by_rule = {v.rule: v for found in table.values() for v in found}
        quiet = by_rule["bench.observer_rest"]
        self.assertEqual((quiet.outcome, quiet.positional, quiet.classes, quiet.seams),
                         ("pass", False, proven.ALL_CLASSES, frozenset()))
        self.assertEqual(by_rule["bench.observer_fires"].outcome, "pass")
        split = by_rule["bench.locational"]
        self.assertEqual((split.outcome, split.deterministic), ("fail", False))
        self.assertTrue(split.failed.startswith(
            "race: every copy held, and the traces split into 2 groups by site: classes "),
            split.failed)

    def test_what_the_shipped_verdicts_cover(self):
        """What the writer asks of a vendored verdict, asked of the shipped
        table: ``bench.lamp_line``'s south verdict covers an interior site
        of every class and the seamed sites of the residues it ran at, and
        no other seamed site; the resting observer's, which meets no
        position-ordered collection, covers every site."""
        size = (6, 2, 3)
        lamp = sc.verdict_for(sc.schematic_digest(lamp_line()), "south", False)
        for index in range(256):
            reference = (4096 + 65536 * (index >> 4) + (index & 15), 0, 0)
            self.assertEqual(sc.site_class(reference, size), index)
            self.assertTrue(sc.covers(lamp, reference, size), index)
        for residue in sorted(lamp.seams):
            self.assertTrue(sc.covers(lamp, (residue, 0, 0), size), residue)
        unsampled = (100, 0, 0)
        self.assertFalse(sc.hash_class(unsampled, size).interior)
        self.assertNotIn(100, lamp.seams)
        self.assertFalse(sc.covers(lamp, unsampled, size))
        quiet = next(v for found in proven.VERDICTS.values() for v in found
                     if v.rule == "bench.observer_rest")
        for reference in (unsampled, (4096, 0, 0), (-12345, 64, 678)):
            self.assertTrue(sc.covers(quiet, reference, (3, 2, 3)), reference)

    def test_a_fixture_aggregates_as_proven_aggregates_it(self):
        table = sc.read_verdicts(self.write(synthetic_fixture()))
        self.assertEqual(sorted(table), [PIN, TWIN, QUIET, SPLIT])
        south, west = table[PIN]
        self.assertEqual(south, proven.Verdict(
            facing="south", mirrored=False, outcome="pass", classes=proven.ALL_CLASSES,
            seams=frozenset({17, 40000}), positional=True, scenarios=("toggle",),
            scenario_digests=(digest_of("toggle"),), failed=None,
            rule="bench.lamp_line", family="bench", placed=digest_of("placed"),
            deterministic=True, launches=2, repeats=5, game="26.3", data_version=5023))
        self.assertEqual(west.scenarios, ("again", "toggle"))
        self.assertEqual(west.scenario_digests, (digest_of("again"), digest_of("toggle")))
        self.assertEqual(west.classes, frozenset(range(100, 200)))
        self.assertEqual(west.seams, frozenset({17}))
        # The fewest launches and repeats any of its scenarios ran.
        self.assertEqual((west.deterministic, west.launches, west.repeats), (False, 1, 3))
        quiet, = table[QUIET]
        self.assertEqual((quiet.positional, quiet.classes, quiet.seams),
                         (False, proven.ALL_CLASSES, frozenset()))
        twin, = table[TWIN]
        self.assertEqual((twin.outcome, twin.rule), ("fail", "bench.lamp_line_twin"))
        self.assertEqual(twin.failed, "toggle: lit at (5, 1, 2) asked {lit: true}, found "
                                      "minecraft:redstone_lamp[lit=false] at tick 28")
        split, = table[SPLIT]
        self.assertEqual(split.outcome, "fail")
        self.assertEqual(split.failed, "push: every copy held, and the traces split "
                                       "into 2 groups by site: classes 0-127 and "
                                       "residues 0x00001, 0x00002; classes 128-129, "
                                       "131 and residues none")

    def test_verdicts_come_in_frames_order_whatever_the_fixtures_order(self):
        data = synthetic_fixture()
        data["cases"] = data["cases"][1:] + data["cases"][:1]
        path = self.write(data)
        self.assertEqual([(v.facing, v.mirrored) for v in sc.read_verdicts(path)[PIN]],
                         [("south", False), ("west", False)])
        self.assertEqual([(r.rule, r.facing, r.scenario_name) for r in sc.read_cases(path)],
                         [(c["rule"], c["facing"], c["scenario_name"])
                          for c in data["cases"]])

    def test_a_frame_with_one_case_failing_fails(self):
        data = synthetic_fixture()
        data["cases"][5].update(verdict="fail", held=0,
                                failures=[failure(scenario="again", expect="the wake "
                                                  "changed 2 cells, first (1, 1, 1) "
                                                  "from a to b", observed=None,
                                                  tick=None)])
        west = sc.read_verdicts(self.write(data))[PIN][1]
        self.assertEqual(west.outcome, "fail")
        self.assertEqual(west.failed, "again: the wake changed 2 cells, first (1, 1, 1) "
                                      "from a to b")

    def test_the_failed_forms(self):
        self.assertIsNone(sc.failed_text(fixture_case()))
        use = fixture_case(verdict="fail", failures=[failure(
            expect="the use at (0, 1, 1)", observed="minecraft:stone", tick=None)])
        self.assertEqual(sc.failed_text(use),
                         "toggle: the use at (0, 1, 1), found minecraft:stone")
        self.assertEqual(sc.failed_text(fixture_case(verdict="fail", failures=[failure()])),
                         "toggle: lit at (5, 1, 2) asked {lit: true}, found "
                         "minecraft:redstone_lamp[lit=false] at tick 28")
        varied = fixture_case(verdict="varies", groups=[
            {"classes": "all", "seams": []}, {"classes": [], "seams": [0x8f3a1]}])
        self.assertEqual(sc.failed_text(varied),
                         "toggle: every copy held, and the traces split into 2 groups "
                         "by site: classes all and residues none; classes none and "
                         "residues 0x8f3a1")

    def test_every_case_is_read_as_it_was_written(self):
        records = sc.read_cases(self.write(synthetic_fixture()))
        self.assertEqual(len(records), 6)
        self.assertEqual(records[0], sc.CaseRecord(
            rule="bench.lamp_line", facing="south", mirrored=False,
            scenario_name="toggle", pin=PIN, placed=digest_of("placed"),
            scenario=digest_of("toggle"), verdict="pass", deterministic=True,
            held=2720, copies=2720, wake_changes=0, measures={"dark": 6, "lit": 2},
            game="26.3"))
        self.assertEqual((records[2].verdict, records[2].held, records[2].measures),
                         ("fail", 0, {"lit": None}))
        self.assertEqual((records[3].copies, records[3].measures), (10, {}))
        self.assertEqual([r.rule for r in records],
                         [c["rule"] for c in synthetic_fixture()["cases"]])

    def test_a_fixture_out_of_format_is_refused_by_both_loaders(self):
        mutations = [
            (lambda d: d.update(format=2), "format"),
            (lambda d: d.update(format=True), "format"),
            (lambda d: d.update(family="Bench"), "family"),
            (lambda d: d.update(bench="abc"), "bench"),
            (lambda d: d.update(features="vanilla"), "features"),
            (lambda d: d.update(cases={}), "cases"),
            (lambda d: d.update(traces={"abc": {}}), "traces"),
            (lambda d: d["cases"][0].update(pin="A" * 64), "pin"),
            (lambda d: d["cases"][0].update(placed="1" * 63), "placed"),
            (lambda d: d["cases"][0].update(scenario=None), "scenario"),
            (lambda d: d["cases"][0].update(trace="xyz"), "trace"),
            (lambda d: d["cases"][0].update(verdict="passed"), "verdict"),
            (lambda d: d["cases"][0].update(expect="ok"), "expect"),
            (lambda d: d["cases"][0].update(facing="up"), "facing"),
            (lambda d: d["cases"][0].update(mirrored="false"), "mirrored"),
            (lambda d: d["cases"][1].update(classes=[0, 256]), "class"),
            (lambda d: d["cases"][1].update(classes=[-1]), "class"),
            (lambda d: d["cases"][1].update(classes=[2, 1]), "sorted"),
            (lambda d: d["cases"][0].update(seams=[1 << 20]), "residue"),
            (lambda d: d["cases"][0].update(seams=[-1]), "residue"),
            (lambda d: d["cases"][0].update(seams=[40000, 17]), "seams is sorted"),
            (lambda d: d["cases"][0].update(seams=[17, 17]), "seams is sorted"),
            (lambda d: d["cases"][0].update(size=[6, 0, 3]), "size"),
            (lambda d: d["cases"][0].update(runs={"launches": 2}), "runs"),
            (lambda d: d["cases"][2].update(failures=[]), "failures"),
            (lambda d: d["cases"][2].update(failures=[{"scenario": "toggle"}]),
             "failures"),
            (lambda d: d["cases"][4].update(groups=[{"classes": "all", "seams": []}]),
             "two groups"),
            (lambda d: d["cases"][1].update(rule="bench.other"), "pin one layout"),
            (lambda d: d["cases"][5].update(scenario_name="toggle"), "two cases"),
            (lambda d: d["cases"][5].update(placed=digest_of("other")), "disagree"),
            # The counts, which both loaders hold, and what they say of the
            # verdict: a record its own counts contradict is no verdict.
            (lambda d: d["cases"][0].update(held=2721), "held is 2721, outside"),
            (lambda d: d["cases"][0].update(held=-1), "held is -1, outside"),
            (lambda d: d["cases"][3].update(runs={"launches": 2, "repeats": 5,
                                                  "copies": 0}, held=0), "copies"),
            (lambda d: d["cases"][0].update(held=0),
             "the case passed, and held in 0 of its 2720 copies"),
            (lambda d: d["cases"][3].update(held=9),
             "the case passed, and held in 9 of its 10 copies"),
            (lambda d: d["cases"][0].update(failures=[failure()]),
             "the case passed, and names 1 failures"),
            (lambda d: d["cases"][4].update(held=2719),
             "the case varied, and held in 2719 of its 2720 copies"),
            (lambda d: d["cases"][4].update(failures=[failure(), failure()]),
             "the case varied, and names 2 failures"),
            (lambda d: d["cases"][2].update(held=2720),
             "the case failed, and held in all 2720 of its copies"),
            (lambda d: d["cases"][2].update(held=1),
             "the case was expected to fail, and held in 1 of its 2720 copies"),
            (lambda d: d["cases"][0].update(expect="fail"),
             "the case was expected to fail, and held in 2720"),
            (lambda d: d["cases"][1].update(classes=[], seams=[]),
             "names no class and no seam"),
        ]
        for field in sc._HEADER_FIELDS:
            mutations.append((lambda d, f=field: d.pop(f), repr(field)))
        for field in sc._CASE_FIELDS:
            mutations.append((lambda d, f=field: d["cases"][3].pop(f), repr(field)))
        for mutate, words in mutations:
            data = synthetic_fixture()
            mutate(data)
            path = self.write(data)
            for loader in (sc.read_verdicts, sc.read_cases):
                with self.subTest(words=words, loader=loader.__name__):
                    with self.assertRaises(NBTError) as caught:
                        loader(path)
                    self.assertIn(words, str(caught.exception))
                    self.assertIn(path, str(caught.exception))

    def test_what_only_read_cases_refuses(self):
        mutations = [
            (lambda d: d["cases"][0].update(wake_changes=-1), "wake_changes"),
            (lambda d: d["cases"][0].update(measures={"lit": -2}), "'lit'"),
            (lambda d: d["cases"][0].update(measures={"lit": 2.5}), "'lit'"),
            (lambda d: d["cases"][0].update(measures={"lit": True}), "'lit'"),
        ]
        for mutate, words in mutations:
            data = synthetic_fixture()
            mutate(data)
            path = self.write(data)
            with self.subTest(words=words):
                with self.assertRaises(NBTError) as caught:
                    sc.read_cases(path)
                self.assertIn(words, str(caught.exception))
                sc.read_verdicts(path)

    def test_a_file_that_is_no_json_is_refused_naming_it(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(handle, "wb") as out:
            out.write(b"{not json")
        self.addCleanup(os.remove, path)
        for loader in (sc.read_verdicts, sc.read_cases):
            with self.assertRaises(NBTError) as caught:
                loader(path)
            self.assertIn(path, str(caught.exception))
        self.assertEqual(sc.fixture_verdicts(synthetic_fixture()),
                         sc.read_verdicts(self.write(synthetic_fixture())))
        self.assertEqual(sc.fixture_cases(synthetic_fixture()),
                         sc.read_cases(self.write(synthetic_fixture())))

    def test_the_pin_message_names_the_rule_the_frame_and_the_command(self):
        case = sc.compile_cases("bench.lamp_line", "bench", lamp_line(), [toggle()])[0]
        with mock.patch.object(proven, "VERDICTS", {}):
            message = sc.pin_message(case)
        for words in ("bench.lamp_line", "facing south", case.pin[:12],
                      f"python tools/probe_machines.py --version {proven.GAME_VERSION} "
                      f"--rule bench.lamp_line", "no verdict pins this layout"):
            self.assertIn(words, message)
        table = {case.pin: (proven.Verdict(
            "west", True, "pass", proven.ALL_CLASSES, frozenset(), True, ("toggle",),
            (case.local.digest(),), None, "bench.lamp_line", "bench", "0" * 64, True,
            2, 5, "26.3", 5023),)}
        with mock.patch.object(proven, "VERDICTS", table):
            message = sc.pin_message(case)
            self.assertIn("facing west, mirrored", message)
            self.assertIn("none at this frame", message)
            mirrored_west = sc.compile_cases("bench.lamp_line", "bench", lamp_line(),
                                             [toggle()], frames=[("west", True)])[0]
            self.assertIn("is pass", sc.pin_message(mirrored_west))
        record = SimpleNamespace(rule="part_lamp", facing="east", mirrored=True, pin=PIN)
        self.assertIn("part_lamp facing east, mirrored", sc.pin_message(record))

    def test_what_a_verdict_covers(self):
        def verdict(positional, classes, seams=()):
            return proven.Verdict("south", False, "pass", frozenset(classes),
                                  frozenset(seams), positional, ("s",), ("0" * 64,),
                                  None, "r", "bench", "0" * 64, True, 2, 5, "26.3", 5023)

        size = (6, 2, 3)
        interior = (993 + 37, 0, 0)
        seamed = (100, 0, 0)
        index = sc.site_class(interior, size)
        residue = sc.hash_class(seamed, size).residue
        self.assertTrue(sc.covers(verdict(False, range(10)), seamed, size))
        self.assertTrue(sc.covers(verdict(False, ()), interior, size))
        self.assertTrue(sc.covers(verdict(True, proven.ALL_CLASSES), interior, size))
        self.assertTrue(sc.covers(verdict(True, {index}), interior, size))
        self.assertFalse(sc.covers(verdict(True, set(range(256)) - {index}), interior, size))
        self.assertFalse(sc.covers(verdict(True, proven.ALL_CLASSES), seamed, size))
        self.assertTrue(sc.covers(verdict(True, (), {residue}), seamed, size))
        self.assertTrue(sc.covers(verdict(True, (), {sc.hash_class(interior, size).residue}),
                                  interior, size))
        with self.assertRaises(NBTError):
            sc.covers(verdict(True, ()), (0, 0), size)

    def test_the_properties_that_are_never_play(self):
        self.assertEqual(sc.NEVER_PLAY, frozenset({
            "facing", "axis", "rotation", "half", "hinge", "face", "attachment", "type",
            "mode", "delay", "inverted", "note", "instrument", "orientation", "part",
            "shape", "north", "south", "east", "west", "up", "down", "waterlogged"}))
        for played in ("powered", "lit", "power", "locked", "extended", "triggered",
                       "open", "enabled"):
            self.assertNotIn(played, sc.NEVER_PLAY)

    def traveled(self) -> dict:
        """The synthetic fixture with its first case holding travels and a
        class digest each way, its trace holding the two poses' snapshots."""
        data = synthetic_fixture()
        data["traces"][digest_of("trace")]["snapshots"] = {"out": {}, "back": {},
                                                           "after": {}}
        data["cases"][0].update(
            travels=[["out", [[0, 0, 0, "extend"], [2, 0, 0, "extend"]]],
                     ["back", [[0, 0, 0, "retract"]]], ["after", []]],
            **{"class": digest_of("class"), "placed_class": digest_of("placed class")})
        return data

    def test_a_record_reads_its_travels_and_class_digests_or_none(self):
        data = self.traveled()
        path = self.write(data)
        records = sc.read_cases(path)
        self.assertEqual(records[0].travels, (
            ("out", (((0, 0, 0), "extend"), ((2, 0, 0), "extend"))),
            ("back", (((0, 0, 0), "retract"),)), ("after", ())))
        self.assertEqual((records[0].klass, records[0].placed_class),
                         (digest_of("class"), digest_of("placed class")))
        for record in records[1:]:
            with self.subTest(rule=record.rule, frame=record.facing):
                self.assertEqual((record.travels, record.klass, record.placed_class),
                                 (None, None, None))
        # The verdicts and the other records read as they did without them.
        self.assertEqual(sc.read_verdicts(path), sc.fixture_verdicts(synthetic_fixture()))
        self.assertEqual(records[1:], sc.read_cases(self.write(synthetic_fixture()))[1:])
        # A record holding them as null reads as one without.
        data = synthetic_fixture()
        data["cases"][0].update(travels=None, **{"class": None, "placed_class": None})
        self.assertEqual(sc.read_cases(self.write(data))[0],
                         sc.read_cases(self.write(synthetic_fixture()))[0])

    def test_a_malformed_travels_or_class_is_refused_by_both_loaders(self):
        shape = 'travels is a list of [pose, [[x, y, z, "extend" or "retract"], ...]], not'
        mutations = [
            (dict(travels={"out": []}), shape),
            (dict(travels="out"), shape),
            (dict(travels=[["out"]]), shape),
            (dict(travels=[["out", [], []]]), shape),
            (dict(travels=[["Out", []]]), shape),
            (dict(travels=[[1, []]]), shape),
            (dict(travels=[["out", {}]]), shape),
            (dict(travels=[["out", [[0, 0, "extend"]]]]), shape),
            (dict(travels=[["out", [[0, 0, 0, "push"]]]]), shape),
            (dict(travels=[["out", [[0, 0, True, "extend"]]]]), shape),
            (dict(travels=[["out", [[0, 0, 0.0, "extend"]]]]), shape),
            (dict(travels=[["out", [(0, 0, 0, "extend")]]]), None),
            (dict(travels=[["gone", []]]),
             "travels names the pose 'gone', and no snapshot of that name is in the "
             "case's trace"),
            ({"class": "abc"}, "class is a digest, 64 hex digits, or absent, not 'abc'"),
            ({"class": 7}, "class is a digest"),
            ({"placed_class": "A" * 64}, "placed_class is a digest, 64 hex digits"),
            ({"class": None}, "class and placed_class are written together"),
            ({"placed_class": None}, "class and placed_class are written together"),
            (dict(travels=[["out", []], ["back", []], ["out", []]]),
             "travels names a pose twice, in ['out', 'back', 'out']"),
        ]
        for change, words in mutations:
            data = self.traveled()
            data["cases"][0].update(change)
            path = self.write(data)
            for loader in (sc.read_verdicts, sc.read_cases):
                with self.subTest(change=change, loader=loader.__name__):
                    if words is None:
                        # A tuple is written to JSON as a list: read as one.
                        loader(path)
                        continue
                    refusal(self, lambda: loader(path), path, "case 0 ", words)

    def test_travels_are_read_off_a_trace_the_fixture_holds(self):
        data = self.traveled()
        data["cases"][0].update(trace=None, deterministic=False)
        path = self.write(data)
        for loader in (sc.read_verdicts, sc.read_cases):
            with self.subTest(loader=loader.__name__):
                refusal(self, lambda: loader(path), "case 0 ",
                        "it holds travels and vendors no trace the fixture holds")
        data = self.traveled()
        data["cases"][0]["trace"] = digest_of("elsewhere")
        refusal(self, lambda: sc.read_cases(self.write(data)), "it holds travels and "
                "vendors no trace the fixture holds")
        # A case that varied holds its traces in its groups: travels are
        # read off the first in digest order, east's here, and only it is
        # held to them, since copies that split may reach other poses.
        self.assertLess(digest_of("east"), digest_of("west"))
        data = synthetic_fixture()
        snapshots = {"out": {}}
        data["traces"][digest_of("east")] = {"events": [], "snapshots": snapshots}
        data["traces"][digest_of("west")] = {"events": [], "snapshots": snapshots}
        data["cases"][4]["travels"] = [["out", [[0, 0, 0, "extend"]]]]
        self.assertEqual(sc.read_cases(self.write(data))[4].travels,
                         (("out", (((0, 0, 0), "extend"),)),))
        data["traces"][digest_of("west")] = {"events": [], "snapshots": {}}
        self.assertEqual(sc.read_cases(self.write(data))[4].travels,
                         (("out", (((0, 0, 0), "extend"),)),))
        data["traces"][digest_of("west")] = {"events": [], "snapshots": snapshots}
        data["traces"][digest_of("east")] = {"events": [], "snapshots": {}}
        refusal(self, lambda: sc.read_cases(self.write(data)),
                "case 4 ('bench.locational'): travels names the pose 'out'")


def written(test, data) -> str:
    """``data`` written as a fixture file the loaders read, removed when
    ``test`` ends: its path."""
    handle, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(handle, "wb") as out:
        out.write((json.dumps(data, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    test.addCleanup(os.remove, path)
    return path


def local_fixture() -> dict:
    """A bench file as ``tools/bench_machine.py --record`` composes one: a
    family fixture of family ``local`` whose header names the shipped
    table's game, DataVersion, flags and ``Bench.java`` digest, read now,
    and the source it was recorded from; one rule at two frames, each case
    vendoring a trace in which what it observed follows a use."""
    worked = [[0, "wake", {"immediate": [], "pending": 0, "settle": []}],
              [20, "record", {"at": [10, 1, 11], "label": "_expect_2"}],
              [20, "use", {"at": [0, 1, 0], "done": True}],
              [20, "wait_until", {"at": [10, 1, 11], "label": "lit_after",
                                  "satisfied": 22, "since": 20}]]
    west = [[0, "wake", {}], [20, "put", {"at": [0, 1, 0], "done": True}],
            [22, "loose", {"label": "_lying_2"}]]
    return {
        "format": 1, "family": sc.LOCAL_FAMILY, "game": proven.GAME_VERSION,
        "data_version": proven.DATA_VERSION, "features": sorted(proven.FEATURES),
        "disabled": sorted(proven.DISABLED), "bench": proven.BENCH, "protocol": 2,
        "source": {"read": "world", "name": "FlatWorld",
                   "box": [[0, 60, 0], [10, 62, 11]],
                   "frame": {"origin": [0, 59, 0], "facing": "south",
                             "mirrored": False},
                   "chunks": {"0,0": proven.DATA_VERSION},
                   "level_dat": proven.DATA_VERSION, "site": [0, 59, 0],
                   "command": "bench_machine.py FlatWorld --box 0 60 0 10 62 11 "
                              "--record lamp.json"},
        "cases": [fixture_case(rule="lamp", scenario_name="on_off",
                               trace=digest_of("worked")),
                  fixture_case(rule="lamp", facing="west", mirrored=True,
                               placed=digest_of("placed west"),
                               scenario_name="on_off", trace=digest_of("west"))],
        "traces": {digest_of("worked"): {"events": worked, "samples": {},
                                         "snapshots": {}},
                   digest_of("west"): {"events": west, "samples": {},
                                       "snapshots": {}}},
    }


class LocalVerdictTests(unittest.TestCase):
    """``read_local_verdicts``: a bench file a session recorded for its own
    layout, read as every family fixture is read and then held to the
    shipped table it is read beside -- its family, game, DataVersion, flags
    and driver -- and refused, naming the file, where a case expects other
    than a pass, did not pass, or shows no stimulus followed by an
    observation: a bench file holds passes alone, and a pass of rest alone
    says nothing a machine does. Each refusal is held beside the file one
    field away, which is read."""

    def write(self, data) -> str:
        return written(self, data)

    def refused(self, data, *words) -> str:
        path = self.write(data)
        message = refusal(self, lambda: sc.read_local_verdicts(path), *words)
        self.assertTrue(message.startswith(f"{path}: "), message)
        return message

    def test_a_bench_file_reads_as_a_family_fixture(self):
        data = local_fixture()
        path = self.write(data)
        table = sc.read_local_verdicts(path)
        self.assertEqual(table, sc.read_verdicts(path))
        self.assertEqual(table, sc.fixture_verdicts(local_fixture()))
        self.assertEqual(sc.LOCAL_FAMILY, "local")
        verdicts = table[PIN]
        self.assertEqual([(v.facing, v.mirrored, v.family, v.rule, v.outcome)
                          for v in verdicts],
                         [("south", False, "local", "lamp", "pass"),
                          ("west", True, "local", "lamp", "pass")])
        # What the loaders refuse, it refuses: it reads through them.
        data["cases"][0]["held"] = 1
        self.refused(data, "the case passed, and held in 1 of its 2720 copies")

    def test_another_family_game_or_driver_is_refused(self):
        other = digest_of("another Bench.java")
        command = local_fixture()["source"]["command"]
        game, version = proven.GAME_VERSION, proven.DATA_VERSION
        refusals = [
            (dict(family="parts"), "a bench file's family is 'local', not 'parts'"),
            (dict(game="26.2", data_version=4903),
             f"its verdicts are of 26.2 (4903), and this library reads verdicts of "
             f"{game} ({version})"),
            (dict(data_version=version + 1),
             f"its verdicts are of {game} ({version + 1}), and this library reads "
             f"verdicts of {game} ({version})"),
            (dict(features=["vanilla"]),
             f"its verdicts are of a test server with vanilla on and "
             f"{', '.join(sorted(proven.DISABLED))} off, and the shipped table's with "
             f"{', '.join(sorted(proven.FEATURES))} on"),
            (dict(disabled=[]), "off, and the shipped table's with"),
            (dict(bench=other),
             f"its verdicts are of Bench.java {other[:12]}..., and the shipped "
             f"table's of {proven.BENCH[:12]}...: run the bench again: {command}"),
            (dict(source={"read": "world"}), "names no command"),
            (dict(source=None), "names no command"),
        ]
        for change, words in refusals:
            with self.subTest(change=sorted(change)):
                data = local_fixture()
                data.update(change)
                self.refused(data, words)
        # One field away: the flags in another order, and a file the patched
        # table's driver is read.
        data = local_fixture()
        data["features"].reverse()
        self.assertTrue(sc.read_local_verdicts(self.write(data)))
        data["bench"] = other
        with mock.patch.object(proven, "BENCH", other):
            self.assertTrue(sc.read_local_verdicts(self.write(data)))

    def test_a_case_that_expects_a_failure_is_refused(self):
        """Refused for what it expects, before its verdict is read. One field
        away, expecting a pass, the same case is refused for its verdict
        alone; passing, it is read."""
        data = local_fixture()
        data["cases"][1].update(expect="fail", verdict="fail", held=0,
                                failures=[failure(scenario="on_off")])
        message = self.refused(data, "case lamp (west, mirrored): a bench file's "
                                     "case expects 'pass', not 'fail'")
        self.assertNotIn("its verdict is", message)
        data["cases"][1].update(expect="pass")
        self.refused(data, "case lamp (west, mirrored): its verdict is 'fail'")
        data["cases"][1].update(verdict="pass", held=2720, failures=None)
        self.assertEqual([v.outcome for v in sc.read_local_verdicts(
            self.write(data))[PIN]], ["pass", "pass"])

    def test_a_case_that_did_not_pass_is_refused_naming_what_it_found(self):
        """A bench file holds passes alone, the verdicts a session writes
        its own layouts by. A case that did not hold in every copy is
        refused naming its first failure -- the ``failed`` line a family
        fixture gives its verdict -- and how many of its copies held; one
        whose traces split by site, naming how many groups they split into.
        The loaders read the same file, that frame a failure, as they read
        one in any family: the refusal is the bench file's own. The file
        with every case passing is read."""
        tail = ("and a bench file holds passes alone, the verdicts a session "
                "writes its own layouts by")
        first = ("on_off: lit at (5, 1, 2) asked {lit: true}, found "
                 "minecraft:redstone_lamp[lit=false] at tick 28")
        split = [{"trace": digest_of("worked"), "copies": 1360,
                  "classes": list(range(128)), "seams": [17], "executions": [[1, 1]]},
                 {"trace": digest_of("west"), "copies": 1360,
                  "classes": list(range(128, 256)), "seams": [40000],
                  "executions": [[1, 2]]}]
        unpassed = [
            (1, dict(verdict="fail", held=0, failures=[failure(scenario="on_off")]),
             f"case lamp (west, mirrored): its verdict is 'fail' ({first}; held in 0 "
             f"of its 2720 copies), {tail}"),
            (1, dict(verdict="fail", held=2719, failures=[failure(scenario="on_off")]),
             f"case lamp (west, mirrored): its verdict is 'fail' ({first}; held in "
             f"2719 of its 2720 copies), {tail}"),
            (0, dict(verdict="varies", trace=None, deterministic=False, groups=split),
             f"case lamp (south): its verdict is 'varies' (on_off: every one of its "
             f"2720 copies held, and their traces split by site into 2 groups), "
             f"{tail}"),
        ]
        for index, change, words in unpassed:
            with self.subTest(verdict=change["verdict"], held=change.get("held")):
                data = local_fixture()
                data["cases"][index].update(change)
                path = self.write(data)
                message = refusal(self, lambda: sc.read_local_verdicts(path))
                self.assertEqual(message, f"{path}: {words}")
                frame = sc.read_verdicts(path)[PIN][index]
                self.assertEqual((frame.outcome, frame.family), ("fail", "local"))
        self.assertEqual([v.outcome for v in sc.read_local_verdicts(
            self.write(local_fixture()))[PIN]], ["pass", "pass"])

    def test_a_rest_only_case_is_refused_naming_it(self):
        """The bench's default scenario, ``idle``, holds a machine at rest
        and asks nothing of it: its trace is a wake, and its pass would
        stand for any layout that keeps still. Refused, naming the case and
        its scenario, as is any trace whose observations all come before
        its stimuli; a stimulus followed by any observation is read."""
        rest = "its scenario on_off puts the machine to no work"
        idle = [[0, "wake", {}]]
        traces = [
            (idle, rest),
            ([[0, "wake", {}], [20, "record", {}], [20, "use", {}]], rest),
            ([[0, "wake", {}], [20, "use", {}], [21, "time", {}]], rest),
            ([[0, "pulse", {}], [4, "pulse_end", {}]], rest),
            ([], rest),
            ([[0, "wake"], "use"], "an event is [tick, op, ...]"),
            ({"0": "use"}, "a trace's events are a list"),
        ]
        for events, words in traces:
            with self.subTest(events=events):
                data = local_fixture()
                data["traces"][digest_of("worked")]["events"] = events
                self.refused(data, "case lamp (south): ", words)
        accepted = [[[0, "use", {}], [1, "record", {}]],
                    [[0, "press", {}], [9, "watch", {}]],
                    [[0, "drop", {}], [40, "loose", {}]],
                    [[0, "time", {}], [1, "wait_until", {}]],
                    [[0, "pulse", {}], [4, "pulse_end", {}], [5, "record", {}]],
                    [[0, "put", {}], [8, "wait_until", {}]]]
        for events in accepted:
            with self.subTest(events=events):
                data = local_fixture()
                data["traces"][digest_of("worked")]["events"] = events
                self.assertTrue(sc.read_local_verdicts(self.write(data)))

    def test_every_trace_a_case_names_is_held_to_it(self):
        data = local_fixture()
        data["cases"][0].update(trace=None, deterministic=False)
        self.refused(data, "case lamp (south): its scenario on_off vendors no trace")
        data = local_fixture()
        data["cases"][0]["trace"] = digest_of("elsewhere")
        self.refused(data, f"it names the trace {digest_of('elsewhere')[:12]}..., "
                           f"which the file does not hold")
        # A case that did not pass is refused for its verdict before any trace
        # it names is read; the traces a passing case names in its groups are
        # each held, as its own trace is.
        data = local_fixture()
        data["traces"][digest_of("idle")] = {"events": [[0, "wake", {}]]}
        data["cases"][1].update(verdict="fail", held=0, trace=None,
                                failures=[failure(scenario="on_off")],
                                groups=[{"trace": digest_of("west"), "copies": 1360,
                                         "classes": "all", "seams": [17, 40000],
                                         "executions": [[1, 1]]},
                                        {"trace": digest_of("idle"), "copies": 1360,
                                         "classes": "all", "seams": [17, 40000],
                                         "executions": [[1, 2]]}])
        self.refused(data, "case lamp (west, mirrored): its verdict is 'fail'")
        data["cases"][1].update(verdict="pass", held=2720, failures=None,
                                deterministic=False)
        self.refused(data, "case lamp (west, mirrored): its scenario on_off puts the "
                           "machine to no work")
        data["cases"][1]["groups"].pop()
        self.assertEqual(sc.read_local_verdicts(self.write(data))[PIN][1].outcome, "pass")


    def test_a_still_after_a_stimulus_puts_the_machine_to_work(self):
        """A ``still`` event is an observation: a piston thrown by a lever
        and then held until it stops shows the machine at work, while a
        ``still`` with no stimulus before it is rest."""
        for events in ([[0, "wake", {}], [20, "use", {}], [23, "still", {}]],
                       [[0, "press", {}], [3, "still", {}], [3, "snapshot", {}]]):
            with self.subTest(events=events):
                data = local_fixture()
                data["traces"][digest_of("worked")]["events"] = events
                self.assertTrue(sc.read_local_verdicts(self.write(data)))
        for events in ([[0, "wake", {}], [20, "still", {}]],
                       [[0, "still", {}], [1, "use", {}]]):
            with self.subTest(events=events):
                data = local_fixture()
                data["traces"][digest_of("worked")]["events"] = events
                self.refused(data, "case lamp (south): ",
                             "its scenario on_off puts the machine to no work")

class RecordedSiteTests(unittest.TestCase):
    """What a case record keeps beside its verdict for a layout holding
    contents, and for a positional one: ``rendered``, the digest of what
    the game was handed of its block entities and entities, and
    ``seam_refs``, the reference cell each seamed residue's copy stood at.
    Both loaders read them where a record holds them and refuse a malformed
    one; a record holding neither, as every record of phase 1 does, reads
    as it always did."""

    def write(self, data) -> str:
        return written(self, data)

    def test_a_record_reads_both_where_it_holds_them(self):
        data = synthetic_fixture()
        # (r - 31 * 64, 64, 0) hashes to the residue r.
        refs = [[residue - 31 * 64, 64, 0] for residue in data["cases"][0]["seams"]]
        for residue, ref in zip(data["cases"][0]["seams"], refs):
            self.assertEqual(sc.hash_class(ref, (1, 1, 1)).residue, residue)
        data["cases"][0].update(rendered=digest_of("rendered"), seam_refs=refs)
        data["cases"][1].update(rendered=None, seam_refs=None)
        path = self.write(data)
        records = sc.read_cases(path)
        self.assertEqual((records[0].rendered, records[0].seam_refs),
                         (digest_of("rendered"), tuple(map(tuple, refs))))
        for record in records[1:]:
            self.assertEqual((record.rendered, record.seam_refs), (None, None))
        self.assertEqual(sc.read_verdicts(path), sc.fixture_verdicts(synthetic_fixture()))
        self.assertEqual(records[2:], sc.read_cases(self.write(synthetic_fixture()))[2:])

    def test_a_malformed_one_is_refused_by_both_loaders(self):
        mutations = [
            (dict(rendered="abc"), "rendered is a digest, 64 hex digits, or absent"),
            (dict(rendered=7), "rendered is a digest"),
            (dict(seam_refs=[[1, 2], [3, 4]]), "seam_refs is a list of cells"),
            (dict(seam_refs=[[1, 2, True], [3, 4, 5]]), "seam_refs is a list of cells"),
            (dict(seam_refs={"0": [1, 2, 3]}), "seam_refs is a list of cells"),
            (dict(seam_refs=[[1, 2, 3]]), "seam_refs names 1 cells and seams 2 residues"),
            (dict(seam_refs=[]), "seam_refs names 0 cells and seams 2 residues"),
        ]
        for change, words in mutations:
            data = synthetic_fixture()
            data["cases"][0].update(change)
            path = self.write(data)
            for loader in (sc.read_verdicts, sc.read_cases):
                with self.subTest(change=change, loader=loader.__name__):
                    refusal(self, lambda: loader(path), path, "case 0 ", words)


if __name__ == "__main__":
    unittest.main()
