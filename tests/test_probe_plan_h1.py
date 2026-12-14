"""H1's planning half of ``tools/probe_machines.py`` (DESIGN 2.2 to 2.4 and
2.6): rule 2 held without the game over the families the A/B run takes,
what a trace keeps of the driver's entities, the batch pass, a scenario's
reach and players, the refusals before any launch, the serial allowance
and the cases judged on their assertions alone.

None of it starts the game. Rule 2 -- an input that names no plan field
runs the pristine driver -- is held here by what Python hands the driver:
every committed case of the eight families compiles to the steps it
compiled to at ``da829d4`` (its record's ``compiled`` digest, and each
step's keys within a table frozen from ``da829d4``), its input holds the
nine keys every input held, and the plan, inputs, instances and
environment files a launch of them is given are, byte for byte, those
``da829d4`` gave (digests frozen from a ``git archive`` of it, 2026-12-13).
"""

from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.craft.build.machines.scenario import (
    AwaitClock, Biome, Expect, Holds, Lying, Place, Plan, Present, Raid, Read, Scenario,
    SetTime, Spawn, Stand, Structure, UseItem, Wait, Wake)
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem import Schematic
from heaton_voxel.snbt import parse_snbt

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")
gh = pm.game_harness

DV = 5136

#: The A/B families (DESIGN 2.6): the five chosen for entities, growth and
#: carts, then ``clocks``, ``parts`` and ``sensors``, which close the six
#: forms the first five leave unmet.
FAMILIES = ("bench", "parts", "shows", "canes", "paintings", "bolts", "clocks", "sensors")
FIRST_FIVE = ("bench", "shows", "canes", "paintings", "bolts")
#: What the first five leave unmet of what every committed case compiles
#: to (the review's census, run again for DESIGN 2.6 on 2026-12-13).
UNMET_BY_FIVE = {"time", "watch", "wait_until:loose", "put", "drop", "press"}

#: Every form (:func:`signatures`) a committed case of the 33 committed
#: families compiles to: read off every case a committed record names, at
#: DataVersion 5136 (2026-12-13), whose compiled digests are those of
#: ``da829d4`` (``test_every_record_is_built_and_compiles_to_its_committed_digest``
#: holds the eight families' to it). Frozen as :data:`FROZEN_KEYS` is, so
#: the cover is held without building all 33 families in every run; its ops
#: are that table's.
EVERY_FORM = frozenset({
    "drop", "layout:entities", "loose", "positional", "press", "pulse", "put",
    "random_tick:plain", "random_tick:until", "record", "sample", "snapshot", "still",
    "time", "use", "wait", "wait_until:holds", "wait_until:loose", "wait_until:state",
    "wake", "watch"})

#: The nine keys of every committed case's input, in order, and the seven
#: of its test instance.
NINE = ["protocol", "id", "mode", "structure", "size", "margin", "await_seconds",
        "runs", "steps"]
SEVEN = ["type", "environment", "function", "structure", "max_ticks", "setup_ticks",
         "required"]

#: Every op ``protocol_steps`` wrote for a committed case at ``da829d4``, and
#: the keys each step of it held: read off that tree's ``protocol_steps``
#: over every case of the 33 committed families at DataVersion 5136
#: (2026-12-13), each op's keys the union over its steps.
FROZEN_KEYS = {
    "drop": {"at", "count", "item", "op"},
    "loose": {"from", "label", "op", "to"},
    "press": {"at", "op"},
    "pulse": {"at", "op", "ticks"},
    "put": {"at", "count", "item", "op", "slot"},
    "random_tick": {"from", "op", "ticks", "to", "until"},
    "record": {"at", "label", "op"},
    "sample": {"cells", "every", "name", "op", "ticks"},
    "snapshot": {"name", "op"},
    "still": {"label", "op", "timeout"},
    "time": {"op", "time"},
    "use": {"at", "op"},
    "wait": {"op", "ticks"},
    "wait_until": {"at", "block", "from", "holds", "label", "loose", "op", "props",
                   "timeout", "to"},
    "wake": {"op", "settle"},
    "watch": {"first", "label", "op", "then", "timeout"},
}
#: The keys of the objects inside those steps, by ``(op, key)``, the same
#: way (``props`` is a block's own properties, and free). A watch's sides
#: are ``_condition``'s, which at ``da829d4`` wrote ``block`` beside them.
FROZEN_NESTED = {
    ("random_tick", "until"): {"at", "block"},
    ("wait_until", "holds"): {"count", "item"},
    ("wait_until", "loose"): {"count", "item"},
    ("watch", "first"): {"at", "block", "props"},
    ("watch", "then"): {"at", "block", "props"},
}

#: A launch of the eight families' committed cases, ``plan_launch(cases, 1,
#: repeats=1, reach="none", classes=DIAGONAL)``, at ``da829d4``: its tests,
#: batches and forced chunks, the sha256 of each test's ``[id,
#: environment, scenario(), instance()]`` as compact sorted JSON in turn,
#: and the sha256 of ``pack_environments(tests)`` as sorted JSON (a
#: ``git archive`` of ``da829d4``, 2026-12-13).
FROZEN_LAUNCH = (443, 33, 10340,
                 "0bbdb3fe99627bdd1b9d576cb59b67c5966c8f7ef45f2ec2d9efe015e8830735",
                 "e640da9aa61d1a17f9481089c272284686c348cace1f5f113cec77b0de334516")

#: The bench's self-tests a committed record named at ``da829d4``: twelve
#: rules, 33 records. H1's cascade vendored its own 71 beside them in
#: ``bench.json``, which are no committed case and plan what they ask, so
#: rule 2 is held over these alone (``tests/test_probe_machines.py``'s
#: ``BENCH_BEFORE_H1``, the same twelve, holds the table's counts).
COMMITTED_BENCH = frozenset({
    "bench.clear_order", "bench.hopper_cooldown", "bench.hopper_cooldown_rest",
    "bench.lamp_line", "bench.lamp_line_twin", "bench.locational",
    "bench.observer_fires", "bench.observer_rest", "bench.random_tick",
    "bench.random_tick_twin", "bench.ticker_race", "bench.ticker_race_2"})

_LAMP = "minecraft:redstone_lamp[lit=false]"
_DUST = "minecraft:redstone_wire[east=side,north=side,power=0,south=side,west=side]"


def _record_key(rule, facing, mirrored, name) -> tuple:
    return (rule, facing, bool(mirrored), name)


def signatures(case) -> set:
    """The census's forms of one case (DESIGN 2.6): each op its steps
    compile to, ``wait_until`` by what it waits on (``holds``, ``loose`` or
    a state), ``random_tick`` with and without ``until``, a layout holding
    entities, and a positional case."""
    found = set()
    for step in pm.protocol_steps(case.scenario, size=case.layout.size):
        op = step["op"]
        if op == "wait_until":
            found.add("wait_until:" + ("holds" if "holds" in step
                                       else "loose" if "loose" in step else "state"))
        elif op == "random_tick":
            found.add("random_tick:" + ("until" if "until" in step else "plain"))
        else:
            found.add(op)
    if case.layout.entities:
        found.add("layout:entities")
    if case.positional:
        found.add("positional")
    return found


def _committed(families):
    """The built cases of ``families`` that a committed record names, in the
    order each family builds them, and the records' compiled digests by
    ``(rule, facing, mirrored, scenario_name)``. A family may build more
    (the bench's new self-tests, once hooked in); what is held is what was
    committed. The bench's fixture holds H1's own self-tests too since its
    cascade, and only :data:`COMMITTED_BENCH`'s records are committed."""
    records = {}
    cases = []
    for family in families:
        data = pm.read_fixture(family)
        named = {_record_key(r["rule"], r["facing"], r["mirrored"], r["scenario_name"]):
                 r["compiled"] for r in data["cases"]
                 if family != "bench" or r["rule"] in COMMITTED_BENCH}
        records[family] = named
        for case in pm.family_cases(family, DV):
            if _record_key(case.rule, case.facing, case.mirrored, case.local.name) in named:
                cases.append(case)
    return cases, records


class RuleTwoTests(unittest.TestCase):
    """Rule 2 without the game, over the A/B families (DESIGN 2.6)."""

    @classmethod
    def setUpClass(cls):
        cls.cases, cls.records = _committed(FAMILIES)
        cls.tests, cls.plan = pm.plan_launch(cls.cases, 1, repeats=1, reach="none",
                                             classes=pm.DIAGONAL)
        cls.census = {family: set() for family in FAMILIES}
        for case in cls.cases:
            cls.census[case.family] |= signatures(case)

    def test_every_record_is_built_and_compiles_to_its_committed_digest(self):
        built = {}
        for case in self.cases:
            built[_record_key(case.rule, case.facing, case.mirrored,
                              case.local.name)] = case
        for family, named in self.records.items():
            for key, compiled in named.items():
                with self.subTest(family=family, case=key):
                    self.assertIn(key, built)
                    self.assertEqual(built[key].scenario.digest(), compiled)
        self.assertEqual(len(self.cases), sum(len(n) for n in self.records.values()))

    def test_every_input_holds_todays_nine_keys_and_its_instance_seven(self):
        for test in self.tests:
            with self.subTest(case=test.id):
                self.assertEqual(list(test.scenario()), NINE)
                self.assertEqual(list(test.instance()), SEVEN)
                self.assertEqual(test.plan, {})
                self.assertIsNone(test.dimension)
                self.assertRegex(test.environment, r"^heaton_voxel:bench_\d+$")
        for case in self.cases:
            self.assertEqual(pm.driver_plan(case.scenario), {}, case.id)
            self.assertFalse(case.scenario.plan, case.id)

    def test_every_step_is_within_the_table_frozen_from_da829d4(self):
        for test in self.tests:
            for step in test.steps:
                op = step["op"]
                with self.subTest(case=test.id, op=op):
                    self.assertIn(op, FROZEN_KEYS)
                    self.assertLessEqual(set(step), FROZEN_KEYS[op])
                    for key, value in step.items():
                        if isinstance(value, dict) and (op, key) in FROZEN_NESTED:
                            self.assertLessEqual(set(value), FROZEN_NESTED[(op, key)])

    def test_a_launch_of_them_is_what_da829d4_planned_byte_for_byte(self):
        digest = hashlib.sha256()
        for test in self.tests:
            digest.update(json.dumps([test.id, test.environment, test.scenario(),
                                      test.instance()],
                                     sort_keys=True, separators=(",", ":")).encode())
        environments = hashlib.sha256(json.dumps(
            gh.pack_environments(self.tests), sort_keys=True).encode()).hexdigest()
        self.assertEqual((len(self.tests), len(self.plan["batches"]), self.plan["chunks"],
                          digest.hexdigest(), environments), FROZEN_LAUNCH)
        self.assertEqual(self.plan["environments"], {})
        self.assertEqual(self.plan["stood"], 0)
        self.assertEqual(self.plan["serial_ticks"], 0)

    def test_no_refusal_before_a_launch_meets_a_committed_case(self):
        for case in self.cases:
            self.assertEqual(pm.runnable_faults(case, DV), [], case.id)

    def test_the_families_meet_every_form_a_committed_case_compiles_to(self):
        every = set(EVERY_FORM)
        # The frozen forms' ops are the frozen key table's, and the
        # families' own forms are among them.
        self.assertEqual({form.split(":", 1)[0] for form in every}
                         - {"layout", "positional"}, set(FROZEN_KEYS))
        met = set().union(*(self.census[family] for family in FAMILIES))
        self.assertLessEqual(met, every)
        self.assertEqual(every - met, set())
        # The rule that chose them: the first five leave six forms unmet,
        # which parts, clocks and sensors close.
        five = set().union(*(self.census[family] for family in FIRST_FIVE))
        self.assertEqual(every - five, UNMET_BY_FIVE)
        # A family dropped from the set fails the cover.
        for family in ("parts", "clocks"):
            rest = set().union(*(self.census[f] for f in FAMILIES if f != family))
            self.assertTrue(every - rest, family)


def _snapshot(entities=None, **extra) -> dict:
    snapshot = {"tick": 7, "palette": ["minecraft:air"], "cells": [0],
                "block_entities": {}}
    if entities is not None:
        snapshot["entities"] = entities
    snapshot.update(extra)
    return snapshot


def _entity(key, kind, cell, x, uuid, **more) -> dict:
    entity = {"key": key, "type": kind, "cell": list(cell), "resting": True,
              "vehicle": None,
              "detail": {"pos": [str(x), "1.0", "1.5"], "motion": ["0.0", "0.0", "0.0"],
                         "on_ground": True, "uuid": uuid}}
    entity.update(more)
    return entity


class NormalizeTests(unittest.TestCase):
    """What a trace keeps of the driver's entities (DESIGN 2.4)."""

    def test_two_unkeyed_entities_in_either_order_are_one_trace(self):
        one = _entity(None, "minecraft:item", (1, 1, 1), 1.25, "a")
        two = _entity(None, "minecraft:item", (1, 1, 1), 1.75, "b",
                      nbt={"Item.count": "2b"})
        first = pm.normalize({"snapshots": {"s": _snapshot([one, two])}})
        second = pm.normalize({"snapshots": {"s": _snapshot([two, one])}})
        self.assertEqual(first, second)
        self.assertEqual(pm.trace_digest(first), pm.trace_digest(second))
        kept = first["snapshots"]["s"]["entities"]
        self.assertEqual(len(kept), 2)
        self.assertTrue(all("detail" not in entity for entity in kept))

    def test_entities_sort_by_key_then_type_then_cell(self):
        given = [_entity("spawned:b", "minecraft:pig", (0, 1, 0), 0.5, "1"),
                 _entity(None, "minecraft:pig", (2, 1, 0), 2.5, "2"),
                 _entity("placed:1,1,1:minecraft:minecart", "minecraft:minecart",
                         (1, 1, 1), 1.5, "3"),
                 _entity(None, "minecraft:cow", (3, 1, 0), 3.5, "4"),
                 _entity(None, "minecraft:cow", (1, 1, 0), 1.5, "5")]
        kept = pm.normalize({"snapshots": {"s": _snapshot(given)}})["snapshots"]["s"]
        self.assertEqual([(e["key"], e["type"], e["cell"]) for e in kept["entities"]],
                         [(None, "minecraft:cow", [1, 1, 0]),
                          (None, "minecraft:cow", [3, 1, 0]),
                          (None, "minecraft:pig", [2, 1, 0]),
                          ("placed:1,1,1:minecraft:minecart", "minecraft:minecart",
                           [1, 1, 1]),
                          ("spawned:b", "minecraft:pig", [0, 1, 0])])

    def test_a_snapshot_without_the_key_has_none_and_one_with_it_keeps_it(self):
        bare = pm.normalize({"snapshots": {"s": _snapshot()}})["snapshots"]["s"]
        self.assertNotIn("entities", bare)
        empty = pm.normalize({"snapshots": {"s": _snapshot([])}})["snapshots"]["s"]
        self.assertEqual(empty["entities"], [])

    def test_every_detail_object_is_left_out(self):
        event = {"tick": 4, "op": "count", "label": "n", "count": 1,
                 "detail": {"clock": 12004, "game_time": 99}}
        plain = {"tick": 4, "op": "count", "label": "n", "count": 1}
        self.assertEqual(pm.normalize({"events": [event]}),
                         pm.normalize({"events": [plain]}))
        nested = {"tick": 5, "op": "wait_until", "label": "w",
                  "entities": [{"type": "minecraft:pig", "detail": {"uuid": "x"}}]}
        kept = pm.normalize({"events": [nested]})["events"][0][2]
        self.assertEqual(kept["entities"], [{"type": "minecraft:pig"}])
        sample = {"entity": "spawned:p", "every": 2,
                  "rows": [[0, 1, 1, 1, "1.5", "1.0", "1.5", "0.0"]],
                  "detail": {"uuid": "y"}}
        kept = pm.normalize({"samples": {"f": sample}})["samples"]["f"]
        self.assertEqual(kept, {"entity": "spawned:p", "every": 2,
                                "rows": [[0, 1, 1, 1, "1.5", "1.0", "1.5", "0.0"]]})


def _layout(cells, size=(3, 3, 3)) -> Schematic:
    return pm._layout(size, cells, DV)


def _case(rule, steps, plan=None, layout=None):
    layout = layout if layout is not None else _layout({(1, 1, 1): _LAMP})
    scenario = Scenario(rule.split(".", 1)[1], list(steps), plan=plan)
    return pm.compile_layout_cases(rule, "bench", layout, [scenario],
                                   frames=pm._SOUTH)[0]


def _plain(rule, plan=None, layout=None):
    return _case(rule, [Wake(), Wait(5)], plan=plan, layout=layout)


def _standing(rule):
    return _case(rule, [Stand((1, 2, 1)), Wake(), Wait(5)])


class BatchTests(unittest.TestCase):
    """The batch pass (DESIGN 2.2, 1.3): a batch's cases all stand a player
    or none does, at most :data:`PLAYERS_PER_BATCH`; the cases that set no
    clock and stand no player first, then those that stand one, then those
    that set the clock; and three kinds alone in a batch."""

    @staticmethod
    def _batch_of(plan) -> dict:
        return {case_id: environment for environment, ids in plan["batches"].items()
                for case_id in ids}

    def test_a_player_case_and_a_playerless_case_never_share_a_batch(self):
        cases = [_plain("bench.h1_a"), _standing("bench.h1_b"), _plain("bench.h1_c"),
                 _standing("bench.h1_d"), _plain("bench.h1_e")]
        tests, plan = pm.plan_launch(cases, 1, repeats=1, reach="none")
        batch = self._batch_of(plan)
        players = {case.id: bool(case.scenario.players) for case in cases}
        for environment, ids in plan["batches"].items():
            self.assertEqual(len({players[i] for i in ids}), 1, environment)
        # The playerless cases first, together, then the two that stand one.
        self.assertEqual(batch[cases[0].id], batch[cases[2].id])
        self.assertEqual(batch[cases[0].id], batch[cases[4].id])
        self.assertEqual(batch[cases[1].id], batch[cases[3].id])
        self.assertNotEqual(batch[cases[0].id], batch[cases[1].id])
        self.assertEqual(plan["stood"], 2)

    def test_a_batch_stands_at_most_sixteen_players(self):
        cases = [_standing(f"bench.h1_p{n}") for n in range(5)]
        tests, plan = pm.plan_launch(cases, 1, repeats=5, reach="none")
        self.assertEqual(plan["stood"], 25)
        for environment, ids in plan["batches"].items():
            stood = sum(5 for _ in ids)
            self.assertLessEqual(stood, pm.PLAYERS_PER_BATCH, environment)
        self.assertEqual(sorted(len(ids) for ids in plan["batches"].values()), [2, 3])

    def test_the_order_is_neither_then_a_player_then_the_clock(self):
        clock = _case("bench.h1_clock", [SetTime(6000), Wake(), Wait(5)])
        stand = _standing("bench.h1_stand")
        plain = _plain("bench.h1_plain")
        tests, plan = pm.plan_launch([clock, stand, plain], 1, repeats=5, reach="none")
        batch = self._batch_of(plan)
        number = {case.id: int(batch[case.id].rsplit("_", 1)[1])
                  for case in (clock, stand, plain)}
        self.assertLess(number[plain.id], number[stand.id])
        self.assertLess(number[stand.id], number[clock.id])

    def test_explosive_turning_and_biome_past_the_box_stand_alone(self):
        shell = _shelled_layout(tnt=True)
        explosive = _plain("bench.h1_boom", plan=Plan(explosive=True), layout=shell)
        turning = _case("bench.h1_turning", [SetTime(12000), Wake(), Wait(5)],
                        plan=Plan(environment="turning"))
        biome = _case("bench.h1_biome",
                      [Biome("minecraft:plains", (-4, 0, -4), (6, 2, 6)), Wake(), Wait(5)],
                      plan=Plan(reach=8))
        inside = _case("bench.h1_inside",
                       [Biome("minecraft:plains", (0, 0, 0), (2, 2, 2)), Wake(), Wait(5)])
        plain = [_plain(f"bench.h1_q{n}") for n in range(3)]
        self.assertTrue(pm.biome_past_box(biome))
        self.assertFalse(pm.biome_past_box(inside))
        cases = [plain[0], explosive, plain[1], turning, biome, inside, plain[2]]
        tests, plan = pm.plan_launch(cases, 1, repeats=1, reach="none")
        batch = self._batch_of(plan)
        for alone in (explosive, turning, biome):
            self.assertEqual(plan["batches"][batch[alone.id]], [alone.id], alone.id)
        self.assertRegex(batch[turning.id], r"^heaton_voxel:turning_\d+$")
        self.assertEqual(plan["environments"][batch[turning.id]], "turning")
        # The biome filled inside the box shares a batch.
        self.assertGreater(len(plan["batches"][batch[inside.id]]), 1)

    def test_one_batch_is_one_environment_and_one_dimension(self):
        first = _plain("bench.h1_k0")
        ticking = _plain("bench.h1_kt", plan=Plan(environment="ticking"))
        conversion = _plain("bench.h1_kc", plan=Plan(environment="no_conversion"))
        nether = _plain("bench.h1_kn", plan=Plan(dimension="minecraft:the_nether"))
        last = _plain("bench.h1_k1")
        cases = [first, ticking, conversion, nether, last]
        tests, plan = pm.plan_launch(cases, 1, repeats=1, reach="none")
        batch = self._batch_of(plan)
        by_id = {test.id: test for test in tests}
        # The bench's own in the overworld first, together, named as ever;
        # then each other kind alone, by environment and dimension.
        self.assertEqual(batch[first.id], batch[last.id])
        self.assertEqual(batch[first.id], "heaton_voxel:bench_0")
        self.assertEqual(len(plan["batches"]), 4)
        # Each batch its own number: a case of another kind starts a new
        # batch, whose count, chunks and ticks start again.
        numbers = sorted(int(environment.rsplit("_", 1)[1])
                         for environment in plan["batches"])
        self.assertEqual(numbers, [0, 1, 2, 3])
        for case in (ticking, conversion, nether):
            self.assertEqual(plan["batches"][batch[case.id]], [case.id], case.id)
        self.assertRegex(batch[ticking.id], r"^heaton_voxel:ticking_\d+$")
        self.assertRegex(batch[conversion.id], r"^heaton_voxel:no_conversion_\d+$")
        self.assertRegex(batch[nether.id], r"^heaton_voxel:bench_the_nether_\d+$")
        self.assertEqual(by_id[nether.id].dimension, "minecraft:the_nether")
        for case in (first, ticking, conversion, last):
            self.assertIsNone(by_id[case.id].dimension, case.id)
        self.assertEqual(plan["environments"], {
            batch[ticking.id]: "ticking", batch[conversion.id]: "no_conversion",
            batch[nether.id]: "bench"})
        for test in tests:
            self.assertEqual(test.environment, batch[test.id])

    def test_a_list_with_no_player_is_batched_as_it_always_was(self):
        # The same cases, the player case left out: every other case's
        # batch is as before the rule, and nobody stands.
        cases = [_plain(f"bench.h1_r{n}") for n in range(4)] + [
            _case("bench.h1_rclock", [SetTime(6000), Wake(), Wait(5)])]
        tests, plan = pm.plan_launch(cases, 1, repeats=5, reach="none")
        self.assertEqual(sorted(plan["batches"].values()),
                         sorted([[c.id for c in cases[:4]], [cases[4].id]]))
        self.assertEqual(plan["stood"], 0)


def _shelled_layout(*, tnt: bool, gap=None, size=(5, 5, 5)) -> Schematic:
    width, height, length = size
    layout = Schematic.new(width, height, length, DV)
    from heaton_voxel.blocks import BlockState
    for x in range(width):
        for y in range(height):
            for z in range(length):
                if x in (0, width - 1) or y in (0, height - 1) or z in (0, length - 1):
                    if (x, y, z) != gap:
                        layout.set_block(x, y, z, BlockState("minecraft:obsidian"))
    layout.set_block(2, 1, 2, BlockState.parse(_LAMP))
    if tnt:
        layout.set_block(2, 2, 2, BlockState.parse("minecraft:tnt[unstable=false]"))
    return layout


def _with_entity(layout, snbt) -> Schematic:
    layout.entities.append(parse_snbt(snbt))
    return layout


def _stand_in(rule, layout, steps=None):
    """A case's fields over ``layout``, which no case can compile yet: a
    mob in a layout is the entity phase's (``scenario``'s ``_entity_fault``),
    and these refusals are made before it."""
    scenario = Scenario(rule.split(".", 1)[1], list(steps or [Wake(), Wait(5)]))
    return SimpleNamespace(rule=rule, facing="south", mirrored=False, family="bench",
                           layout=layout, scenario=scenario)


class ReachTests(unittest.TestCase):
    """A scenario's reach and players in the sweep and the launch (DESIGN
    2.4): positional with either refused, regions spaced by their claims,
    reach chunks counted, claims that meet refused, and the driver's plan
    fields handed on."""

    def test_a_positional_case_with_a_reach_or_a_player_is_refused(self):
        dust = _layout({(1, 1, 1): _DUST, (1, 1, 2): _LAMP})
        reaching = _plain("bench.h1_dust_reach", plan=Plan(reach=4), layout=dust)
        self.assertTrue(reaching.positional)
        with self.assertRaisesRegex(NBTError, "positional case's scenario reaches 4"):
            pm.plan_sweep(reaching, (0, 6, 0))
        standing = _case("bench.h1_dust_stand", [Stand((1, 2, 0)), Wake(), Wait(5)],
                         layout=_layout({(1, 1, 1): _DUST, (1, 1, 2): _LAMP}))
        with self.assertRaisesRegex(NBTError, "positional case's scenario stands a player"):
            pm.plan_launch([standing], 1, repeats=1, reach="none")
        # Neither, it plans as ever.
        pm.plan_sweep(_plain("bench.h1_dust", layout=dust), (0, 6, 0))

    def test_reach_chunks_are_counted_with_the_copys_own(self):
        case = _plain("bench.h1_far", plan=Plan(reach=40))
        tests, plan = pm.plan_launch([case], 1, repeats=3, reach="none")
        size = pm._structure_size(case)
        for run, count in zip(tests[0].runs, plan["cases"][case.id].chunks):
            (copy,) = run["copies"]
            x0, _, z0 = copy["at"]
            expected = {(cx, cz) for cx in range((x0 - 40) >> 4, ((x0 + size[0] - 1 + 40) >> 4) + 1)
                        for cz in range((z0 - 40) >> 4, ((z0 + size[2] - 1 + 40) >> 4) + 1)}
            self.assertEqual(count, len(expected))
            self.assertGreater(count, 4)
        self.assertEqual(tests[0].plan, {"reach": 40})
        self.assertEqual(tests[0].scenario()["reach"], 40)

    def test_case_gap_is_measured_between_claims(self):
        # The next region starts CASE_GAP past this one's claim: its boxes
        # grown by its reach, and the next case's own reach before it.
        for reaches in ((0, 0), (24, 0), (0, 24), (16, 40)):
            with self.subTest(reaches=reaches):
                cases = [_plain("bench.h1_g0", plan=Plan(reach=reaches[0])),
                         _plain("bench.h1_g1", plan=Plan(reach=reaches[1]))]
                _, plan = pm.plan_launch(cases, 1, repeats=1, reach="none")
                size = pm._structure_size(cases[0])
                first = pm.plan_sweep(cases[0], (0, pm.FLOOR + pm.MARGIN
                                                 + cases[0].reference[1], 0))
                right = max(copy.at[0] for copy in first.copies) + size[0] - 1 + reaches[0]
                x0 = (right + 1 + pm.CASE_GAP + reaches[1] + pm.MARGIN
                      + cases[1].reference[0])
                second = pm.plan_sweep(cases[1], (x0, pm.FLOOR + pm.MARGIN
                                                  + cases[1].reference[1], 0))
                (standing,) = plan["cases"][cases[1].id].runs[0]
                self.assertIn(standing.at, {copy.at for copy in second.copies})
                lowest = min(copy.at[0] for copy in second.copies) - reaches[1]
                self.assertEqual(lowest - right - 1, pm.CASE_GAP)

    def test_two_copies_whose_claims_meet_are_refused_by_name(self):
        # A reach is at most 192 and every region, residue row and repeat is
        # spaced by its claims, so the planner meets none of its own; the
        # check stands guard over two copies set down within reach.
        case = _plain("bench.h1_meet", plan=Plan(reach=4))
        size = (5, 5, 5)
        one = SimpleNamespace(label="a", at=(0, 4, 0))
        two = SimpleNamespace(label="b", at=(12, 4, 0))
        pm._meeting_claims(case, [one, two], size, 3)
        with self.assertRaisesRegex(NBTError, "copies a at .* and b at .* meet"):
            pm._meeting_claims(case, [one, two], size, 4)

    def test_the_stride_clears_the_deepest_region_and_the_widest_reach(self):
        # A region 2,064 deep: alone its step is the first stride, and with
        # a reach of 192 it doubles, as it does beside a case that reaches.
        deep = _layout({(1, 1, z): _LAMP for z in range(84)}, size=(3, 3, 84))
        alone = _plain("bench.h1_deep", layout=deep)
        self.assertFalse(alone.positional)
        _, plan = pm.plan_launch([alone], 1, repeats=2, reach="none")
        self.assertEqual(plan["stride"], pm.STRIDE)
        reaching = _plain("bench.h1_deep_reach", plan=Plan(reach=192),
                          layout=_layout({(1, 1, z): _LAMP for z in range(84)},
                                         size=(3, 3, 84)))
        _, plan = pm.plan_launch([reaching], 1, repeats=2, reach="none")
        self.assertEqual(plan["stride"], tuple(2 * axis for axis in pm.STRIDE))

    def test_a_deep_layout_beside_a_far_reach_meets_no_claim(self):
        # The checker's case: a deep positional layout beside a case that
        # reaches 192. With the stride of the deepest region alone, the far
        # case's claim in its second repeat took in the deep case's copies
        # of its first; the stride now clears both.
        far = _plain("bench.h1_far192", plan=Plan(reach=192))
        dust = _layout({(1, 1, z): _DUST for z in range(84)}, size=(3, 3, 84))
        deep = _plain("bench.h1_deep_dust", layout=dust)
        self.assertTrue(deep.positional)
        for launch in (1, 2):
            with self.subTest(launch=launch):
                _, plan = pm.plan_launch([far, deep], launch, repeats=5, reach="none")
                self.assertEqual(plan["stride"], tuple(2 * axis for axis in pm.STRIDE))
                claims = []
                for case, reach in ((far, 192), (deep, 0)):
                    size = pm._structure_size(case)
                    claims.append([pm._claim(copy, size, reach)
                                   for run in plan["cases"][case.id].runs for copy in run])
                self.assertFalse(any(pm._claims_meet(a, b) for a in claims[0]
                                     for b in claims[1]))

    def test_two_cases_whose_claims_meet_are_refused_by_name(self):
        far = _plain("bench.h1_cx_far", plan=Plan(reach=8))
        near = _plain("bench.h1_cx_near")
        size = (5, 5, 5)
        one = SimpleNamespace(label="c000", at=(0, 4, 0))
        # The far case's claim runs to x 4 + 8 = 12.
        two = SimpleNamespace(label="s01", at=(12, 4, 0))
        three = SimpleNamespace(label="s02", at=(13, 4, 0))
        pm._crossing_claims([(far, size, 8, [one]), (near, size, 0, [three])])
        with self.assertRaisesRegex(NBTError, "copy c000 at .* meets the claim of "
                                              ".*h1_cx_near.*copy s01 at"):
            pm._crossing_claims([(far, size, 8, [one]), (near, size, 0, [three, two])])
        # Two cases that reach nowhere are never compared.
        pm._crossing_claims([(far, size, 0, [one]), (near, size, 0, [one])])
        # And plan_launch asks it: with the second region pulled west until
        # its copy stands where the first's does (a gap the planner never
        # leaves), it refuses.
        _, plan = pm.plan_launch([far, near], 1, repeats=1, reach="none")
        (far_at,), (near_at,) = (plan["cases"][case.id].runs[0] for case in (far, near))
        with mock.patch.object(pm, "CASE_GAP", pm.CASE_GAP - (near_at.at[0] - far_at.at[0])):
            with self.assertRaisesRegex(NBTError, "h1_cx_far.*meets the claim of "
                                                  ".*h1_cx_near"):
                pm.plan_launch([far, near], 1, repeats=1, reach="none")

    def test_the_driver_plan_fields_are_handed_on_and_none_without_a_plan(self):
        spawn = _case("bench.h1_spawn",
                      [Wake(), Spawn("pig", (1, 2, 1), '{id:"pig"}'), Wait(5)])
        turning = _case("bench.h1_turn", [SetTime(12000), Wake(), Wait(5)],
                        plan=Plan(environment="turning"))
        plain = _plain("bench.h1_none")
        tests, _ = pm.plan_launch([spawn, turning, plain], 1, repeats=1, reach="none")
        by_id = {test.id: test for test in tests}
        self.assertEqual(by_id[spawn.id].plan, {"entities": True})
        self.assertEqual(by_id[turning.id].plan, {"clock": True})
        self.assertEqual(by_id[plain.id].plan, {})
        self.assertEqual(list(by_id[plain.id].scenario()), NINE)
        self.assertEqual(list(by_id[spawn.id].scenario()), NINE + ["entities"])


class ForcedChunkTests(unittest.TestCase):
    """A reaching copy's forced chunks are its alone
    (:func:`probe_machines._shared_forced`): the driver's end sweep reads
    what stands in them outside the claim as the copy's strays, since a
    reach forces whole chunks, which reach past the claim (P-spike's raid,
    whose wave was put in that margin and which gate 9 called
    contained)."""

    def test_the_forced_chunks_reach_past_the_claim(self):
        # The P-spike copy: at (2943, 4, -1), the raid's structure 11 by 7
        # by 12, reaching 96. Its claim and the chunks forced for it.
        copy = SimpleNamespace(label="c", at=(2943, 4, -1))
        size, reach = (11, 7, 12), 96
        x0, _, z0, x1, _, z1 = pm._claim(copy, size, reach)
        self.assertEqual((x0, z0, x1, z1), (2847, -97, 3049, 106))
        chunks = pm._box_chunks(copy, size, reach)
        cx = [c for c, _ in chunks]
        cz = [c for _, c in chunks]
        self.assertEqual((min(cx) * 16, min(cz) * 16, max(cx) * 16 + 15, max(cz) * 16 + 15),
                         (2832, -112, 3055, 111))

    def test_two_reaching_copies_sharing_a_forced_chunk_are_refused(self):
        case = _plain("bench.h1_forced", plan=Plan(reach=2))
        size = (5, 5, 5)
        one = SimpleNamespace(label="a", at=(0, 4, 0))
        # Claims x -2..6 and 8..16 do not meet; chunk x 0 is forced by both.
        two = SimpleNamespace(label="b", at=(10, 4, 0))
        pm._meeting_claims(case, [one, two], size, 2)
        with self.assertRaisesRegex(NBTError, "copy b at .* and .*copy a at .* both "
                                              "force chunk \\(0, -1\\)"):
            pm._shared_forced([(case, size, 2, [one, two])])
        far = SimpleNamespace(label="b", at=(20, 4, 0))
        pm._shared_forced([(case, size, 2, [one, far])])

    def test_a_copy_that_reaches_nowhere_in_a_reaching_copys_chunks_is_refused(self):
        far = _plain("bench.h1_forced_far", plan=Plan(reach=4))
        near = _plain("bench.h1_forced_near")
        size = (5, 5, 5)
        one = SimpleNamespace(label="a", at=(0, 4, 0))
        two = SimpleNamespace(label="b", at=(14, 4, 0))
        three = SimpleNamespace(label="c", at=(13, 4, 0))
        pm._crossing_claims([(far, size, 4, [one]), (near, size, 0, [two, three])])
        with self.assertRaisesRegex(NBTError, "h1_forced_far.*both force chunk"):
            pm._shared_forced([(far, size, 4, [one]), (near, size, 0, [two, three])])
        # Copies that reach nowhere share chunks as they always have, and a
        # launch with no reach asks nothing.
        pm._shared_forced([(near, size, 0, [two, three])])
        pm._shared_forced([(far, size, 0, [one]), (near, size, 0, [two, three])])

    def test_the_planner_gives_each_reaching_copy_its_chunks_alone(self):
        # Two reaching cases and one that reaches nowhere, over five repeats
        # and two launches: plan_launch asks _shared_forced, and passes.
        cases = [_plain("bench.h1_own_a", plan=Plan(reach=110)),
                 _plain("bench.h1_own_b", plan=Plan(reach=3)),
                 _plain("bench.h1_own_c")]
        for launch in (1, 2):
            with self.subTest(launch=launch):
                pm.plan_launch(cases, launch, repeats=5, reach="none")


class RunnableTests(unittest.TestCase):
    """The refusals before any launch (DESIGN 2.4)."""

    def _faults(self, case, **given):
        return pm.runnable_faults(case, DV, **given)

    def test_an_unplanned_explosive_is_refused(self):
        case = _plain("bench.h1_tnt", layout=_shelled_layout(tnt=True))
        faults = self._faults(case)
        self.assertTrue(any("holds an explosive, minecraft:tnt at (2, 2, 2)" in fault
                            for fault in faults), faults)
        found = pm.explosive_faults(_stand_in("bench.h1_rider", _with_entity(
            _layout({}), '{id:"minecraft:pig",Pos:[1.5d,1.0d,1.5d],'
                         'Passengers:[{id:"creeper",PersistenceRequired:1b}]}')))
        self.assertEqual(found, ["minecraft:creeper (entity 0 of the layout)"])
        self.assertEqual(pm.explosive_faults(_plain("bench.h1_calm")), [])

    def test_an_explosive_case_is_walled_in_obsidian(self):
        walled = _plain("bench.h1_walled", plan=Plan(explosive=True),
                        layout=_shelled_layout(tnt=True))
        self.assertEqual(self._faults(walled), [])
        holed = _plain("bench.h1_holed", plan=Plan(explosive=True),
                       layout=_shelled_layout(tnt=True, gap=(4, 2, 2)))
        faults = self._faults(holed)
        self.assertTrue(any("not walled in obsidian" in fault and "(4, 2, 2)" in fault
                            for fault in faults), faults)
        self.assertEqual(pm.unshelled(_layout({})), (0, 0, 0))
        # A gap in the bottom or the top face, inside its edges, is found.
        for gap in ((2, 0, 2), (2, 4, 2)):
            with self.subTest(gap=gap):
                self.assertEqual(pm.unshelled(_shelled_layout(tnt=True, gap=gap)), gap)

    def test_an_explosive_cases_charge_stands_behind_its_obsidian(self):
        plan = Plan(explosive=True, reach=8)
        tnt = "minecraft:tnt[unstable=false]"
        charges = {
            "spawned_outside": Spawn("t", (-3, 1, 2), '{id:"minecraft:tnt",fuse:80s}'),
            "placed_above": Place((2, 7, 2), tnt),
            "placed_on_a_face": Place((2, 4, 2), tnt),
            "used_outside": UseItem((6, 2, 2), "minecraft:tnt"),
        }
        for name, step in charges.items():
            with self.subTest(charge=name):
                case = _stand_in(f"bench.h1_{name}", _shelled_layout(tnt=False))
                case.scenario = Scenario(name, [Stand((2, 2, 2)), Wake(), step, Wait(5)],
                                         plan=plan)
                faults = self._faults(case)
                self.assertTrue(any("is not behind its obsidian" in fault
                                    and str(step.at) in fault for fault in faults),
                                faults)
        inside = {
            "spawned": Spawn("t", (2, 2, 2), '{id:"minecraft:tnt",fuse:80s}'),
            "placed": Place((3, 3, 3), tnt),
            "used": UseItem((1, 1, 1), "minecraft:tnt"),
        }
        for name, step in inside.items():
            with self.subTest(inside=name):
                case = _stand_in(f"bench.h1_in_{name}", _shelled_layout(tnt=False))
                case.scenario = Scenario(name, [Stand((2, 2, 2)), Wake(), step, Wait(5)],
                                         plan=plan)
                self.assertEqual(pm.charges_outside(case), [])
        # A primed TNT stored in the layout on a face, or past it.
        for pos in ("[2.5d,4.0d,2.5d]", "[2.5d,1.0d,-0.5d]"):
            with self.subTest(pos=pos):
                held = _stand_in("bench.h1_held", _with_entity(
                    _shelled_layout(tnt=False), '{id:"minecraft:tnt",Pos:' + pos + '}'))
                self.assertEqual(len(pm.charges_outside(held)), 1)
        kept = _stand_in("bench.h1_kept_tnt", _with_entity(
            _shelled_layout(tnt=False), '{id:"minecraft:tnt",Pos:[2.5d,2.0d,2.5d]}'))
        self.assertEqual(pm.charges_outside(kept), [])

    def test_a_loose_monster_in_a_playerless_case_is_refused(self):
        zombie = '{id:"minecraft:zombie",Pos:[1.5d,1.0d,1.5d]}'
        loose = _stand_in("bench.h1_zombie", _with_entity(_layout({}), zombie))
        faults = self._faults(loose)
        self.assertTrue(any("minecraft:zombie (entity 0) without PersistenceRequired"
                            in fault for fault in faults), faults)
        kept = _stand_in("bench.h1_kept", _with_entity(
            _layout({}), '{id:"zombie",PersistenceRequired:1b,Pos:[1.5d,1.0d,1.5d]}'))
        self.assertFalse(any("without PersistenceRequired" in f for f in self._faults(kept)))
        stood = _stand_in("bench.h1_zstood", _with_entity(_layout({}), zombie),
                          [Stand((1, 2, 1)), Wake(), Wait(5)])
        self.assertFalse(any("without PersistenceRequired" in f
                             for f in self._faults(stood)))
        rider = _with_entity(_layout({}), '{id:"minecraft:pig",Pos:[1.5d,1.0d,1.5d],'
                                          'Passengers:[{id:"skeleton"}]}')
        self.assertEqual(pm.loose_monsters(rider), [(0, "minecraft:skeleton")])
        pig = _with_entity(_layout({}), '{id:"minecraft:pig",Pos:[1.5d,1.0d,1.5d]}')
        self.assertEqual(pm.loose_monsters(pig), [])

    def test_the_monsters_are_entity_types_the_game_has(self):
        with open(os.path.join(_ROOT, "fixtures", "items.json"), encoding="utf-8") as handle:
            text = handle.read()
        for kind in sorted(pm.MONSTERS):
            self.assertIn(f'"{kind}"', text, kind)
        self.assertEqual(len(pm.MONSTERS), 46)
        self.assertIn("minecraft:zombie", pm.MONSTERS)
        self.assertNotIn("minecraft:pig", pm.MONSTERS)

    def test_a_clock_case_whose_turns_pass_half_the_runners_timeout_is_refused(self):
        long = _case("bench.h1_long", [SetTime(12000), Wake(), Wait(100001)],
                     plan=Plan(environment="turning"))
        self.assertEqual(pm.serial_ticks(long.scenario), 100001 + 20)
        faults = self._faults(long)
        self.assertTrue(any("take turns" in fault and "500105" in fault for fault in faults),
                        faults)
        self.assertEqual(self._faults(long, repeats=4), [])
        # The same steps setting the clock but not reading it take no turns.
        short = _case("bench.h1_short", [SetTime(12000), Wake(), Wait(100001)])
        self.assertFalse(short.scenario.clock)
        self.assertEqual(self._faults(short), [])

    def test_serial_ticks_add_every_steps_longest_wait(self):
        scenario = Scenario("waits", [Wake(settle=7), Wait(10),
                                      Expect((1, 1, 1), block="minecraft:stone", within=30),
                                      Holds((1, 1, 1), "minecraft:stone", 1, within=40)])
        self.assertEqual(pm.serial_ticks(scenario), 7 + 10 + 30 + 40)


class LaunchBoundTests(unittest.TestCase):

    def test_a_clock_cases_serial_ticks_are_allowed_for(self):
        turning = _case("bench.h1_lb", [SetTime(12000), Wake(), Wait(5000)],
                        plan=Plan(environment="turning"))
        plain = _plain("bench.h1_lb2")
        _, plan = pm.plan_launch([turning, plain], 1, repeats=5, reach="none")
        self.assertEqual(plan["serial_ticks"], 5 * (5000 + 20))
        without = dict(plan, serial_ticks=0)
        self.assertEqual(pm.launch_bound(plan) - pm.launch_bound(without),
                         round(pm.LAUNCH_SECONDS_PER_SERIAL_TICK * 5 * 5020))
        self.assertEqual(pm.LAUNCH_SECONDS_PER_SERIAL_TICK, 0.05)
        # A plan with no such key, as every plan before, is bound as ever.
        bare = {"chunks": 100, "batches": {"a": [], "b": []}}
        self.assertEqual(pm.launch_bound(bare),
                         float(-(-(gh.TIMEOUT + 0.03 * 100 + 5.0 * 2) // 1)))


class ByChanceTests(unittest.TestCase):
    """Format 5's clause of ``deterministic_required`` and
    ``trace_by_chance`` (DESIGN 2.4)."""

    def test_spawns_players_raids_structures_ranges_and_environments(self):
        lamp = _layout({(1, 1, 1): _LAMP})
        chance = [
            _case("bench.h1_c_spawn", [Wake(), Spawn("pig", (1, 2, 1), '{id:"pig"}'),
                                       Wait(5)]),
            _standing("bench.h1_c_stand"),
            _case("bench.h1_c_raid", [Stand((1, 2, 1)), Wake(), Raid((1, 1, 1)), Wait(5)],
                  plan=Plan(reach=8)),
            _case("bench.h1_c_structure",
                  [Structure("minecraft:fortress", (0, 0, 0), (2, 2, 2)), Wake(), Wait(5)],
                  plan=Plan(dimension="minecraft:the_nether")),
            _case("bench.h1_c_range", [Wake(), Lying((0, 0, 0), (2, 2, 2), None,
                                                     at_least=1, within=5)]),
            _case("bench.h1_c_present", [Wake(), Present("minecraft:pig", (0, 0, 0),
                                                         (2, 2, 2), at_most=3)]),
            _case("bench.h1_c_read", [Wake(), Read("r", (1, 1, 1), mobs="monster",
                                                   expect={"mobs": {"at_least": 1}})]),
        ]
        for environment in ("night_spawn", "noon_spawn", "ticking"):
            chance.append(_plain(f"bench.h1_c_{environment}",
                                 plan=Plan(environment=environment), layout=lamp))
        chance.append(_case("bench.h1_c_turning", [SetTime(12000), Wake(), Wait(5)],
                            plan=Plan(environment="turning")))
        for case in chance:
            with self.subTest(case=case.rule):
                self.assertFalse(pm.deterministic_required(case))
                self.assertTrue(pm.trace_by_chance(case))
        # An AwaitClock's at_least is the clock awaited, no range.
        self.assertFalse(pm._ranged_step(AwaitClock(13000, 2000)))
        self.assertFalse(pm.by_chance_plan(Scenario("await", [SetTime(12000),
                                                              AwaitClock(13000, 2000)])))
        plain = [_plain("bench.h1_c_plain"),
                 _plain("bench.h1_c_conv", plan=Plan(environment="no_conversion")),
                 _case("bench.h1_c_count", [Wake(), Lying((0, 0, 0), (2, 2, 2), None,
                                                          0, within=5)])]
        for case in plain:
            with self.subTest(case=case.rule):
                self.assertTrue(pm.deterministic_required(case))
                self.assertFalse(pm.trace_by_chance(case))

    def test_a_case_that_only_moves_carts_is_neither(self):
        # The bolt's cases move a chest minecart: judged on their assertions
        # for the entity, as ever, and their traces held on a rerun.
        for case in pm.family_cases("bolts", DV)[:4]:
            self.assertTrue(case.layout.entities)
            self.assertFalse(pm.by_chance_plan(case.scenario))
            self.assertFalse(pm.deterministic_required(case))
            self.assertFalse(pm.trace_by_chance(case))


if __name__ == "__main__":
    unittest.main()
