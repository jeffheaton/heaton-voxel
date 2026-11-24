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
as the shipped ``proven.py`` holds it.
"""

from __future__ import annotations

import copy
import functools
import itertools
import json
import os
import pickle
import random
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.layout import layout_text
from heaton_voxel.craft.build.machines.scenario import (
    FACINGS, FRAMES, Case, Delay, Drop, Expect, Press, Pulse, Sample, Scenario,
    SetTime, Snapshot, Step, Unchanged, Use, Wait, WaitUntil, Wake)
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError, TagCompound, TagString
from heaton_voxel.schem import Schematic

DV = 5023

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


#: The family fixtures committed, by file name: the three phase 1 vendored.
#: A phase that vendors a family adds it here.
FAMILY_FILES = ("amenities.json", "bench.json", "parts.json")


def shipped_names() -> list:
    """The file name of every committed family fixture, sorted, each of
    :data:`FAMILY_FILES` among them: a family gone fails the test that
    asked, never shortens its loop, since nothing reads a fixture's absence
    as a pass (D7)."""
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

#: ``bench.lamp_line`` (1b 5.13): a stone floor under a lever, four dust,
#: a repeater and a lamp.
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
    """``bench.lamp_line``'s scenario, as 1b 4.1 writes it."""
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
)


class StepTests(unittest.TestCase):
    def test_each_step_keeps_its_fields(self):
        drop = Drop((1, 2, 3), "minecraft:stone", 7)
        self.assertEqual((drop.at, drop.item, drop.count), ((1, 2, 3), "minecraft:stone", 7))
        self.assertEqual((Pulse([1, 2, 3], 9).at, Pulse((1, 2, 3), 9).ticks), ((1, 2, 3), 9))
        self.assertEqual(SetTime(0).time, 0)
        self.assertEqual(Wait(72000).ticks, 72000)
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
            (lambda: Drop(cell, "stone"), "Drop: item"),
            (lambda: Drop(cell, "minecraft:stone", 0), "Drop: count"),
            (lambda: Drop(cell, "minecraft:stone", 65), "Drop: count"),
            (lambda: Pulse(cell, 0), "Pulse: ticks"),
            (lambda: Pulse(cell, 1201), "Pulse: ticks"),
            (lambda: SetTime(-1), "SetTime: time"),
            (lambda: SetTime(24001), "SetTime: time"),
            (lambda: Wait(0), "Wait: ticks"),
            (lambda: Wait(72001), "Wait: ticks"),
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
            (lambda: Expect(cell, {"lit": "true"}, within=72001), "Expect: within"),
            (lambda: Expect(cell, {"lit": "true"}, within=-1), "Expect: within"),
            (lambda: Expect(cell, block="redstone_lamp"), "Expect: block"),
            (lambda: Expect(cell, {"lit": "true"}, name="Lit"), "Expect: name"),
            (lambda: Unchanged("rest", block_entities=1), "Unchanged: block_entities"),
            (lambda: Unchanged("2rest"), "Unchanged: since"),
            (lambda: WaitUntil(cell, None, timeout=1, name="x"), "WaitUntil asks nothing"),
            (lambda: WaitUntil(cell, {"a": "b"}, timeout=72001, name="x"),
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

    def test_reserved_ops_are_refused_naming_their_phase(self):
        for op, phase in (("put", "phase 2"), ("spawn", "phase 4"),
                          ("player", "phase 5"), ("random_tick", "phase MC")):
            with self.subTest(op=op):
                with self.assertRaises(NBTError) as caught:
                    Step.from_json([op, {}])
                self.assertIn(repr(op), str(caught.exception))
                self.assertIn(phase, str(caught.exception))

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
        self.assertEqual(stimuli, {Use, Press, Pulse, Drop, SetTime})
        self.assertEqual(set(sc.STIMULI), stimuli)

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
        """1e's ``on_off`` as the contract writes it (1.3), and a rig of 1c's
        verbs, each made, digested and read back."""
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
            (dict(layout=entity_layout), "entity"),
            (dict(layout=chest_layout), "block entity"),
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
            (dict(layout=chest), "block entity"),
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

    def test_a_block_entity_an_entity_or_no_block_is_refused(self):
        chest = lamp_line()
        chest.set_block(0, 1, 0, BlockState("minecraft:chest"))
        chest.set_block_entity(0, 1, 0, TagCompound({"id": TagString("minecraft:chest")}))
        with self.assertRaises(NBTError) as caught:
            sc.schematic_digest(chest)
        self.assertIn("block entity", str(caught.exception))
        self.assertIn("(0, 1, 0)", str(caught.exception))
        pig = lamp_line()
        pig.entities.append(TagCompound({"id": TagString("minecraft:pig")}))
        with self.assertRaises(NBTError) as caught:
            sc.schematic_digest(pig)
        self.assertIn("entity", str(caught.exception))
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
                            (("expect", (0, 0, 0), {"lit": "true"}), "is 4 long"),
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
        lists. The interior samples meet exactly the six orders 1b 5.1
        derives -- the three buckets of a cell, ranked -- and the seamed
        ones meet orders no interior site makes."""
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
        """1b 5.1's count, read on the game's classpath for the
        reconciliation review: over the 256 classes, the four dust cells of
        ``bench.lamp_line`` meet 22 distinct orders between them."""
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
        from, verdict for verdict, and every family phase 1 vendored is
        there to hold it to -- the bench's self-tests, the part rigs and
        LampSwitch -- so a fixture lost, or the whole directory, fails here
        rather than reading as nothing to hold (D7). A phase that vendors a
        family adds it to the list."""
        self.assertEqual(sc.verdicts("0" * 64), tuple(proven.VERDICTS.get("0" * 64, ())))
        for pin, found in proven.VERDICTS.items():
            for verdict in found:
                self.assertIs(sc.verdict_for(pin, verdict.facing, verdict.mirrored),
                              verdict)
        families = shipped_names()
        self.assertEqual(families, sorted(FAMILY_FILES))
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
                    game=data["game"]) for case in data["cases"]))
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

    def test_the_bench_fixture_holds_each_self_test_as_the_game_judged_it(self):
        """``bench.json`` through both loaders (contract 5.2, 1b's first
        item): ``bench.lamp_line`` passed in all eight frames, every copy
        of 2 launches x 5 repeats x 272 holding, one trace a frame, its
        wake changing nothing, the lamp lit 2 ticks and dark 6 after each
        use; its twin failed in every copy; the observer pair passed, the
        one at rest at a copy an execution, the one firing by its wake's
        own change; and the race varied, every copy holding."""
        table, read = loaded("bench.json")
        records: dict = {}
        for record in read:
            records.setdefault(record.rule, []).append(record)
        self.assertEqual(sorted(records), ["bench.lamp_line", "bench.lamp_line_twin",
                                           "bench.locational", "bench.observer_fires",
                                           "bench.observer_rest"])
        lamp = records["bench.lamp_line"]
        self.assertEqual([(r.facing, r.mirrored) for r in lamp], list(FRAMES))
        for record in lamp:
            with self.subTest(frame=(record.facing, record.mirrored)):
                self.assertEqual((record.verdict, record.deterministic, record.held,
                                  record.copies, record.wake_changes, record.measures,
                                  record.scenario, record.game),
                                 ("pass", True, 2720, 2720, 0, {"dark": 6, "lit": 2},
                                  toggle().digest(), "26.3"))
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


if __name__ == "__main__":
    unittest.main()
