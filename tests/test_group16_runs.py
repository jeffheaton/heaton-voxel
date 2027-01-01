"""What the game did with the later track's sixteenth group, the spawner and
the tower, as the probe vendored it: the water of the grinder's sump
(``--family captures``), SpawnerGrinder (``--family grinders``) and MobTower
(``--family towers``), each in all eight frames, the tower's three stages
among them, and the seeded run of the two written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did: the steward's G-0 added the sump to
``fixtures/machines/captured/captures.json`` and ``captured.py``; G-1 wrote
``fixtures/machines/grinders.json``, the grinder on stone, asked ``falls``,
``grinds_zombie``, ``grinds_skeleton`` and ``kept``, and its twin, asked
``falls``; G-2 wrote ``fixtures/machines/towers.json``, the tower on stone,
asked ``flushes`` at every class and its stages ``sweeps``, ``noon`` and
``midnight``, and its twin, asked ``flushes``; and G-3 wrote
``fixtures/machines/seeded/dungeon.json``. Every record of the two families
is judged again from its own trace, where it keeps one, against the case
the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``. Nothing
here starts the game; the fixtures, ``captured.py`` and ``proven.py`` are
read, never written.

* ``SumpTests``: the captured unit, its 70 flows made in 35 ticks, a level
  every five, and laid by the rule and, two courses higher, by its twin.
  ``tests/test_group12_runs.py`` holds the capture itself, gate 10 among it.
* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4.1 at DataVersion
  5141 with the frozen driver; the grinder not positional, ten copies at ten
  interior classes; the tower's ``flushes`` at 2,720 copies, every class and
  sixteen seamed residues, and each of its stages ten copies; every rule
  passing in every frame, every copy holding, its wake changing nothing;
  every twin failing, no copy holding; what each case planned and what its
  sweep found; the shipped table holding the group's 32 verdicts over 4
  layouts, 2,076 over 501 in all.
* ``GrinderTests``, ``TowerTests``: each rule's ticks as the game gave them,
  written out here, and its twin failing where it was built to.
* ``StagedTests``: the tower's pin in ``proven.STAGED``, the third, composed
  again from its fixture, and gate 11 over its records.
* ``ProofTests``: the grinder ``run`` at every site, the tower ``run,
  staged`` at an interior one and ``static`` at a seamed one its verdicts
  did not run at, and either ``static`` in a casing the game did not run.
* ``PlayTests``: the play table at the twenty-three entries group 15 left,
  the casing classes and the tilings as they were.
* ``EarlierTests``: the forty-nine families vendored before the group
  standing as they were in the shipped table.
* ``SeededDungeonTests``: the seeded run, judged again over the world
  ``bm.dungeon_world`` makes now, by what its command asked and never by its
  bytes: the UUIDs the game mints, where each zombie stands and how much
  flesh they leave are each run's own.
"""

from __future__ import annotations

import functools
import importlib
import json
import os
import shlex
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import captured, catalog, proven, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.ecology import LEAVINGS, MONSTERS
from heaton_voxel.craft.build.machines.grinder import SpawnerGrinder
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.mobtower import MobTower
from heaton_voxel.craft.build.machines.proof import proof_of
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group15_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name: str, directory: str = os.path.join(_ROOT, "tools")):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; the directory is on the path only for the import.
    sys.path.insert(0, directory)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(directory)


bm = _load("bench_machine")

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The sixteenth group's two rules, by the family each is vendored in.
GROUP16 = {"SpawnerGrinder": "grinders", "MobTower": "towers"}

#: The two families, and how many records each holds, one a case's scenario
#: a frame: four of the rule's and one of its twin's, in eight frames.
FAMILIES = {"grinders": 40, "towers": 40}

#: The family each case is vendored in.
FAMILY_OF = {"spawner_grinder": "grinders", "spawner_grinder_twin": "grinders",
             "mob_tower": "towers", "mob_tower_twin": "towers"}

#: The scenarios each case is asked, in the order its rule hands them.
SCENARIOS = {"spawner_grinder": ("falls", "grinds_zombie", "grinds_skeleton", "kept"),
             "spawner_grinder_twin": ("falls",),
             "mob_tower": ("flushes", "sweeps", "noon", "midnight"),
             "mob_tower_twin": ("flushes",)}

#: The tower's scenarios declared stages, sorted, as ``proven.STAGED`` names
#: them. The grinder holds no dust, so it declares none.
STAGES = ("midnight", "noon", "sweeps")

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame, every scenario of a case in one: a rule and its twin a
#: family.
LAYOUTS, VERDICTS = 2 + 2, 8 * (2 + 2)

#: The shipped table's size before the group -- group 15's -- and after it.
BEFORE, AFTER = (2044, 497), (2076, 501)

#: How many tilings the shipped table holds after the group: the
#: twenty-six before it. Neither rule is tiled.
TILINGS = 26

#: Copies a case: one an execution, two launches of five repeats; and those
#: of the tower's ``flushes``, whose layout holds dust, at all 256 classes
#: and 16 seamed residues an execution.
COPIES = pm.LAUNCHES * pm.REPEATS
POSITIONAL_COPIES = COPIES * (256 + pm.SEAMS)

#: The interior classes the probe stood every copy of the grinder and every
#: stage at, one an execution, the ten it draws for every family that is not
#: positional, as ``tests/test_group14_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: each rule's one, and the step each first failed at, in every
#: copy of every frame: none of the grinder's mobs landed alive, its drop
#: two blocks deeper, and the tower's water never taken back, its falling
#: comparator turned round.
TWIN_FAILS = {"spawner_grinder_twin": "landed", "mob_tower_twin": "back"}

#: The measures every copy of every frame of each case gave, by case and
#: scenario, as G-1 and G-2 vendored them, written out here and never read
#: from the code: DESIGN.md's section 4 has each tick from the design's
#: development runs, and the game gave each again. The grinder's tenth mob
#: is in the window 260 ticks after the last was spawned; ``alive``,
#: ``orbs``, ``in`` and ``out`` are counts asked at once, so each 0, and
#: ``loot`` the wait before its read. The tower's flood stands at 24, its
#: far cells at 59, its water is back at 536 and the far cells dry at 571,
#: the next flood at 1,052, and all of it back 26 after the lever is; and
#: ``sweeps``' last mob is dead at 177. ``gathered`` is None: the chest held
#: its item by the step's first reading, 12,000 ticks after the lever.
MEASURES = {
    ("spawner_grinder", "falls"): {"landed": 260, "alive": 0, "orbs": 0},
    ("spawner_grinder", "grinds_zombie"): {"orbs": 0, "loot": 400},
    ("spawner_grinder", "grinds_skeleton"): {"orbs": 0, "loot": 400},
    ("spawner_grinder", "kept"): {"in": 0, "out": 0},
    ("spawner_grinder_twin", "falls"): {"landed": None, "alive": 0, "orbs": 0},
    ("mob_tower", "flushes"): {"flood": 24, "far": 59, "back": 536, "dry": 571,
                               "again": 1052, "stopped": 26},
    ("mob_tower", "sweeps"): {"dead": 177, "flesh": 700},
    ("mob_tower", "noon"): {"gathered": None},
    ("mob_tower", "midnight"): {"gathered": None},
    ("mob_tower_twin", "flushes"): {"flood": 24, "far": 59, "back": None, "dry": None,
                                    "again": None, "stopped": None},
}

#: The cases whose copies left one trace a frame, which their records keep;
#: every other pass is chance -- the experience a mob leaves and when a
#: spawner or the dark brings one -- and keeps none.
TRACED = {("spawner_grinder", "kept"), ("spawner_grinder_twin", "falls"),
          ("mob_tower", "flushes"), ("mob_tower_twin", "flushes")}

#: How long a spawner needs at the least to bring twelve mobs, four a try and
#: 200 ticks or more from one try to the next (``BaseSpawner``), and the
#: window ``grinds_zombie`` and ``grinds_skeleton`` give it: when the window
#: is ``filled`` is chance, held between the two.
LEAST_FILLED, MOST_FILLED = 2 * 200, 12000

#: What each passing record played, by case and scenario: nothing in the
#: grinder, whose spawner's cell is no block of it; the lever of the tower;
#: and in ``noon`` and ``midnight``, which read it at work, its clock's and
#: its edge circuit's besides.
_LEVER = {"minecraft:lever": ["powered"]}
_AT_WORK = {**_LEVER, "minecraft:comparator": ["powered"],
            "minecraft:redstone_wall_torch": ["lit"],
            "minecraft:redstone_wire": ["power"], "minecraft:repeater": ["powered"]}
PLAYS = {
    **{("spawner_grinder", name): {} for name in SCENARIOS["spawner_grinder"]},
    ("mob_tower", "flushes"): _LEVER, ("mob_tower", "sweeps"): _LEVER,
    ("mob_tower", "noon"): _AT_WORK, ("mob_tower", "midnight"): _AT_WORK,
}

ORB, ITEM = stock.EXPERIENCE_ORB, stock.ITEM_ENTITY

#: What each scenario planned, as its records say it: the grinder a player
#: and the types its end sweep may find arrived; the tower's ``flushes`` the
#: running clock that has its executions take turns; and its stages the
#: monsters they may leave, ``noon`` and ``midnight`` a player, a reach of
#: 128 and mobs spawning.
_GRINDER = {"entities": True, "players": 1, "leaves": sorted((
    stock.ARROW, stock.HEN, ORB, ITEM, stock.SKELETON, stock.ZOMBIE,
    stock.ZOMBIE_VILLAGER))}
_YIELD = {"entities": True, "players": 1, "reach": 128, "leaves": sorted((
    "category:monster", stock.ARROW, stock.BAT, stock.HEN, ORB, ITEM))}
PLANS = {
    **{name: _GRINDER for name in SCENARIOS["spawner_grinder"]},
    "flushes": {"clock": True, "environment": "turning"},
    "sweeps": {"clock": True, "entities": True,
               "leaves": sorted(("category:monster", ORB, ITEM))},
    "noon": {**_YIELD, "environment": "noon_spawn"},
    "midnight": {**_YIELD, "environment": "night_spawn"},
}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the sixteenth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    return {entry.rule: tuple((sample, *case) for sample in catalog.samples(entry)
                              for case in sample.cases())
            for entry in catalog.RULES if entry.rule in GROUP16}


@functools.lru_cache(maxsize=None)
def circuits() -> dict:
    """``{case id: unplaced circuit}`` for every case of the two."""
    return {case_id: circuit for made in cases_by_rule().values()
            for _, case_id, circuit, _, _ in made}


@functools.lru_cache(maxsize=None)
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` of one of the group's own two
    families as the file holds it, parsed once a process from the bytes
    ``probe_tests.committed`` holds: a test reads it and changes nothing."""
    if family not in FAMILIES:
        raise KeyError(f"{family} is no family of the sixteenth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records() -> list:
    """``(family, record)`` for every record of the group."""
    return [(family, record) for family in FAMILIES for record in raw(family)]


def records_of(case_id: str, scenario: str = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named."""
    return [record for _, record in records() if record["rule"] == case_id
            and scenario in (None, record["scenario_name"])]


def frame_of(record: dict) -> tuple:
    return (record["facing"], record["mirrored"])


def key_of(record: dict) -> tuple:
    return (record["rule"], record["facing"], record["mirrored"],
            record["scenario_name"])


def is_whole(record: dict) -> bool:
    """Whether ``record`` ran at every class: the tower's signal scenario,
    its own or its twin's, and nothing else of the group."""
    return record["scenario_name"] == "flushes"


def size_of(table) -> tuple:
    """``(verdicts, layouts)`` of ``{pin: verdicts}``."""
    return sum(len(found) for found in table.values()), len(table)


def vendored_by(families) -> dict:
    """The shipped table's pins whose every verdict is of ``families``."""
    return {pin: found for pin, found in proven.VERDICTS.items()
            if {verdict.family for verdict in found} <= set(families)}


def placed_at(rule, at, facing: str, mirrored: bool):
    return rule.turned(Frame(at, facing, mirrored=mirrored))


def _box(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(low), tuple(top - bottom + 1 for bottom, top in zip(low, high))


def shipped_proof(placed, facing: str, mirrored: bool, **more):
    """``proof_of`` over the shipped tables, none patched, for ``placed`` at
    its site in a 26.4.1 world, as ``tests/test_group14_runs.py``'s
    ``shipped_proof`` asks it, for a circuit of no tiles."""
    reference, size = _box(placed)
    return proof_of(placed.layout_digest(), facing=facing, mirrored=mirrored,
                    placed=placed.placed_digest(), reference=reference, size=size,
                    world_version=DATA_VERSION, class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(), tiles=None, **more)


class SumpTests(unittest.TestCase):
    """The grinder's water, the sixth captured unit, as the game settled its
    ten sources."""

    def test_the_game_made_70_flows_in_35_ticks_and_the_rule_lays_them(self):
        """The sump's eight records, in the capture fixture of 26.4.1, each
        passed in ten copies of ten in one trace: its first wake made 70
        cells of air water, ten of each level 1 to 7, level ``n`` at tick
        ``5 n``, nothing left pending, and its second wake nothing. The
        shipped table holds them under the digest the rule names, and the
        rule lays each cell so, its twin each two courses higher."""
        data = probe_tests.shipped("captured", "captures.json")
        self.assertEqual((data["game"], data["data_version"], data["bench"], captured.GAME),
                         (GAME, DATA_VERSION, proven.BENCH, GAME))
        found = [record for record in data["cases"]
                 if record["rule"] == "spawner_grinder_capture"]
        self.assertEqual([frame_of(record) for record in found], list(FRAMES))
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["pin"], record["verdict"], record["held"],
                     record["deterministic"], record["wake_changes"]),
                    (SpawnerGrinder.unit(), "pass", COPIES, True, 70))
                first, second = [detail for _, op, detail
                                 in data["traces"][record["trace"]]["events"]
                                 if op == "wake"]
                self.assertEqual([(wake["immediate"], wake["pending"])
                                  for wake in (first, second)], [([], 0)] * 2)
                self.assertEqual(second["settle"], [])
                self.assertEqual(
                    sorted((change["tick"], change["was"], change["now"])
                           for change in first["settle"]),
                    sorted((5 * level, "minecraft:air", f"minecraft:water[level={level}]")
                           for level in range(1, 8) for _ in range(10)))
        rule, step, counts, cells = captured.UNITS[SpawnerGrinder.unit()]
        self.assertEqual((rule, step, counts, len(cells)), ("SpawnerGrinder", None, (), 70))
        for circuit, up in ((SpawnerGrinder().circuit(), 0), (SpawnerGrinder().twin(), 2)):
            laid = {tuple(part.at): state_text(circuit.blocks[tuple(part.at)])
                    for part in circuit.parts if part.kind == "stream"}
            self.assertEqual(laid, {(x, y + up, z): text
                                    for (x, y, z), text in cells.items()})


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4.1; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rule's catalog sample
        makes -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from
        and to its turn as placed. The grinder is not positional, ten copies
        at the ten interior classes of :data:`CLASSES` and no residue; the
        tower's ``flushes`` 2,720 copies at every class and sixteen seamed
        residues; and each of its stages, marked ``"stage": true`` as the
        compiled case is a stage, ten copies at the ten classes, naming no
        residue."""
        self.assertEqual(set(cases_by_rule()), set(GROUP16))
        self.assertEqual({case_id: tuple(scenario.name for scenario in scenarios)
                          for made in cases_by_rule().values()
                          for _, case_id, _, scenarios, _ in made}, SCENARIOS)
        self.assertEqual(len({circuit.layout_digest() for circuit in circuits().values()}),
                         LAYOUTS)
        for rule, family in GROUP16.items():
            wanted = {(case_id, facing, mirrored, scenario.name)
                      for _, case_id, _, scenarios, _ in cases_by_rule()[rule]
                      for scenario in scenarios for facing, mirrored in FRAMES}
            with self.subTest(family=family):
                found = [key_of(record) for record in raw(family)]
                self.assertEqual(len(found), FAMILIES[family])
                self.assertEqual(len(set(found)), FAMILIES[family])
                self.assertEqual(set(found), wanted)
        stages = 0
        for family, record in records():
            with self.subTest(case=key_of(record)):
                case = compiled_cases()[key_of(record)]
                positional = family == "towers"
                self.assertEqual(
                    (record["pin"], record["placed"], record["positional"],
                     case.positional, case.family),
                    (circuits()[record["rule"]].layout_digest(), case.placed, positional,
                     positional, family))
                stage = record.get("stage", False)
                self.assertEqual((stage, pm.is_stage(case)),
                                 (record["scenario_name"] in STAGES,) * 2)
                stages += stage
                whole = is_whole(record)
                self.assertEqual(record["runs"],
                                 {"copies": POSITIONAL_COPIES if whole else COPIES,
                                  "launches": pm.LAUNCHES, "repeats": pm.REPEATS})
                self.assertEqual((record["classes"], len(set(record["seams"]))),
                                 ("all", pm.SEAMS) if whole else (CLASSES, 0))
        self.assertEqual((stages, COPIES, POSITIONAL_COPIES), (8 * len(STAGES), 10, 2720))

    def test_every_record_ran_in_26_4_1_with_the_frozen_driver(self):
        """Each fixture names 26.4.1 at DataVersion 5141, the shipped
        table's game, its bench the frozen driver's digest and protocol 2;
        and every record, read through ``scenario.read_cases``, names
        26.4.1."""
        for family in FAMILIES:
            with self.subTest(family=family):
                data = document(family)
                self.assertEqual(
                    (data["family"], data["game"], data["data_version"], data["bench"],
                     data["protocol"]),
                    (family, GAME, DATA_VERSION, proven.BENCH, 2))
                found = sc.read_cases(os.path.join(MACHINES, f"{family}.json"))
                self.assertEqual(len(found), FAMILIES[family])
                self.assertEqual({record.game for record in found}, {GAME})
        self.assertTrue(proven.BENCH.startswith("65a6f7373fb8"))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), (GAME, DATA_VERSION))

    def test_every_rule_passes_in_every_frame_and_every_twin_fails(self):
        """Every case a rule is expected to pass passed, in each of its
        scenarios, in each of the eight frames, every copy holding, its
        wake changing nothing, and changed nothing of its build; every
        twin's failed, no copy holding. Each record of :data:`TRACED` left
        one trace, keeps it, and is judged again from it as it says; every
        other keeps none, and is judged of nothing. Its verdicts, read off
        the fixture and the shipped table alike, are one a frame in
        ``FRAMES`` order, carrying every scenario of the case, a stage among
        them, each run in 26.4.1 at DataVersion 5141, two launches of five
        repeats: the grinder's at every class and no residue, since it holds
        no dust, and the tower's at every class and sixteen residues."""
        twins = set()
        for rule, family in GROUP16.items():
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in cases_by_rule()[rule]:
                if expect == "fail":
                    twins.add(case_id)
                found = records_of(case_id)
                self.assertEqual(len(found), 8 * len(scenarios))
                for record in found:
                    with self.subTest(case=key_of(record)):
                        copies = POSITIONAL_COPIES if is_whole(record) else COPIES
                        held = copies if expect == "pass" else 0
                        traced = (case_id, record["scenario_name"]) in TRACED
                        self.assertEqual(
                            (record["verdict"], record["expect"], record["held"],
                             record["wake_changes"], record["deterministic"],
                             record["trace"] is not None, record["build_changes"]),
                            (expect, expect, held, 0, traced, traced,
                             {} if expect == "pass" else None))
                        judgment = vendored_judgment(family, *key_of(record)).traced()
                        if not traced:
                            self.assertEqual(judgment.outcomes, ())
                            continue
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.wake_changes, len(judgment.outcomes)),
                            (expect, copies, held, 0, 1))
                pin = circuit.layout_digest()
                positional = family == "towers"
                for verdicts in (table[pin], proven.VERDICTS[pin]):
                    self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES))
                    for verdict in verdicts:
                        self.assertEqual(
                            (verdict.rule, verdict.family, verdict.outcome,
                             verdict.scenarios, verdict.game, verdict.data_version,
                             verdict.launches, verdict.repeats, verdict.positional,
                             verdict.classes, len(verdict.seams)),
                            (case_id, family, expect, tuple(sorted(SCENARIOS[case_id])),
                             GAME, DATA_VERSION, pm.LAUNCHES, pm.REPEATS, positional,
                             proven.ALL_CLASSES, pm.SEAMS if positional else 0))
        self.assertEqual(twins, set(TWIN_FAILS))

    def test_each_record_planned_what_its_case_plans_and_swept_its_mobs(self):
        """Each record names the plan of :data:`PLANS`, its case's own. The
        tower's ``flushes`` planned no entity and carries no containment;
        every other record's found no trip and nothing alive after its
        sweep: gate 9's ``0 tripped as built``. What the sweep found: in
        ``kept`` the 16 babies and their 4 chickens of every copy, all keyed
        and all still there; in ``falls`` no mob, each of its ten dead, and
        an orb or more a copy; in the two ``grinds`` orbs as many and
        nothing but what that spawner brings and a mob drops; in the twin's
        ``falls``, whose mobs the fall kills, no experience; in ``sweeps``
        no mob; and in ``noon`` and ``midnight`` only monsters and what a
        worked farm leaves."""
        loose = {ORB, ITEM}
        fresh_of = {"falls": loose, "sweeps": {ITEM}, "kept": set(),
                    "grinds_zombie": loose | {stock.ZOMBIE, stock.ZOMBIE_VILLAGER,
                                              stock.HEN},
                    "grinds_skeleton": loose | {stock.SKELETON, stock.ARROW},
                    "noon": {*MONSTERS, *LEAVINGS}, "midnight": {*MONSTERS, *LEAVINGS}}
        for _, record in records():
            name = record["scenario_name"]
            with self.subTest(case=key_of(record)):
                case = compiled_cases()[key_of(record)]
                self.assertEqual(record["plan"], PLANS[name])
                self.assertEqual(bool(case.scenario.entities), name != "flushes")
                if name == "flushes":
                    self.assertNotIn("containment", record)
                    continue
                containment = record["containment"]
                swept = containment["swept"]
                self.assertEqual((containment["trips"], swept["alive"], swept["keyed"]),
                                 ([], 0, {stock.HEN: 4 * COPIES, stock.ZOMBIE: 16 * COPIES}
                                  if name == "kept" else {}))
                self.assertLessEqual(set(swept["fresh"]), fresh_of[name])
                if record["rule"] == "spawner_grinder_twin":
                    self.assertNotIn(ORB, swept["fresh"])
                elif name in ("falls", "grinds_zombie", "grinds_skeleton"):
                    self.assertGreaterEqual(swept["fresh"][ORB], COPIES)

    def test_the_shipped_table_holds_the_groups_32_verdicts_over_4_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its four layouts, each pinned by one family alone, and the 2,044
        over 497 before them, counted over the families named before the
        group: 2,076 verdicts over 501 layouts over the families named up to
        it."""
        pins = {circuit.layout_digest() for circuit in circuits().values()}
        by_family = {family: size_of(vendored_by({family})) for family in FAMILIES}
        self.assertEqual(by_family, {"grinders": (16, 2), "towers": (16, 2)})
        self.assertEqual(set(vendored_by(FAMILIES)), pins)
        self.assertEqual(size_of(vendored_by(FAMILIES)), (VERDICTS, LAYOUTS))
        before = probe_tests.FAMILIES_BEFORE_GROUP16
        self.assertEqual(set(FAMILIES) & before, set())
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        self.assertEqual(size_of(vendored_by(before | set(FAMILIES))), AFTER)
        # The probe's pins count the same group the same way.
        self.assertEqual((probe_tests.AFTER_GROUP15, probe_tests.GROUP16_FAMILIES,
                          probe_tests.AFTER_GROUP16), (BEFORE, by_family, AFTER))
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))
        self.assertEqual(size_of(proven.VERDICTS),
                         (probe_tests.SHIPPED_VERDICTS, probe_tests.SHIPPED_LAYOUTS))


class _Measured:
    """What both rules' records are asked of their measures."""

    CASE = TWIN = ""

    def test_every_record_measures_what_the_game_gave(self):
        """Each record's measures are :data:`MEASURES`' in every frame: of
        a record that keeps its trace that trace's too, judged again, no
        copy apart; of any other the one value of each measure's spread. And
        every tick the rule says it measures exactly (``measures()``, its
        ``arithmetic()``) is the game's."""
        rule, = {type(sample): sample for made in cases_by_rule().values()
                 for sample, case_id, *_ in made if case_id == self.CASE}.values()
        said = rule.measures()
        self.assertTrue(said)
        self.assertEqual({name: dict(ticks) for name, ticks in rule.arithmetic().items()},
                         said)
        for name, ticks in said.items():
            wanted = MEASURES[(self.CASE, name)]
            self.assertEqual({key: wanted[key] for key in ticks}, ticks, name)
        for case_id in (self.CASE, self.TWIN):
            for record in records_of(case_id):
                with self.subTest(case=key_of(record)):
                    asked = (case_id, record["scenario_name"])
                    wanted = MEASURES[asked]
                    self.assertEqual(record["measures"], wanted)
                    if asked in TRACED:
                        self.assertIsNone(record["spread"])
                        outcome, = vendored_judgment(FAMILY_OF[case_id],
                                                     *key_of(record)).outcomes
                        self.assertEqual(dict(outcome.measures), wanted)
                        continue
                    self.assertEqual({name: span for name, span in record["spread"].items()
                                      if name != "filled"},
                                     {name: [ticks, ticks] for name, ticks in wanted.items()})

    def test_the_twin_fails_where_it_was_built_to_in_every_copy(self):
        """The twin failed at :data:`TWIN_FAILS`' step in every copy of
        every frame, one trace a frame."""
        found = records_of(self.TWIN)
        self.assertEqual([frame_of(record) for record in found], list(FRAMES))
        for record in found:
            with self.subTest(frame=frame_of(record)):
                group, = record["groups"]
                self.assertEqual((record["held"], group["copies"], group["classes"]),
                                 (0, record["runs"]["copies"], record["classes"]))
                self.assertTrue(record["failures"][0]["expect"].startswith(
                    f"{TWIN_FAILS[self.TWIN]} at "), record["failures"][0])


class GrinderTests(_Measured, unittest.TestCase):
    """SpawnerGrinder and its twin as ``grinders.json`` keeps what the game
    did with them."""

    CASE, TWIN = "spawner_grinder", "spawner_grinder_twin"

    def test_a_spawner_fills_the_window_inside_the_scenarios(self):
        """In every copy of every frame a zombie's and a skeleton's spawner
        each put twelve mobs or more in the window (``filled``) no sooner
        than three of its tries can and inside the 12,000 ticks asked, by
        chance: no frame's copies agreed on when."""
        for name in ("grinds_zombie", "grinds_skeleton"):
            for record in records_of(self.CASE, name):
                with self.subTest(case=key_of(record)):
                    low, high = record["spread"]["filled"]
                    self.assertLess(LEAST_FILLED, low)
                    self.assertLess(low, high)
                    self.assertLess(high, MOST_FILLED)
                    self.assertNotIn("filled", record["measures"])

    def test_kept_holds_all_sixteen_and_lets_nothing_out(self):
        """``kept``'s one trace a frame: 2,000 ticks after they were let
        down the drop, the 12 babies and the 4 that rode chickens are each
        in the window, by key, and nothing at all in the chamber, on the
        ladder or on the landing."""
        for record in records_of(self.CASE, "kept"):
            with self.subTest(frame=frame_of(record)):
                events = document("grinders")["traces"][record["trace"]]["events"]
                let = next(tick for tick, op, _ in events if op == "spawn")
                counts = {detail["name"]: (tick - let, detail["count"], detail["by_type"],
                                           len(detail["keys"]))
                          for tick, op, detail in events if op == "count"}
                self.assertEqual(counts, {"in": (2000, 16, {stock.ZOMBIE: 16}, 16),
                                          "out": (2000, 0, {}, 0)})

    def test_nothing_lives_through_the_twins_drop(self):
        """Two courses higher the fall kills every mob: in every frame
        nothing was found in the window in 600 ticks, there was nothing to
        hit, and no experience came of it."""
        for record in records_of(self.TWIN):
            with self.subTest(frame=frame_of(record)):
                landed, hurt, orbs = record["failures"][:3]
                self.assertEqual(landed["observed"], "0 found")
                self.assertIn("found none in the box", hurt["expect"])
                self.assertTrue(orbs["expect"].startswith("orbs at "), orbs)
                self.assertEqual(orbs["observed"], "0 found")


class TowerTests(_Measured, unittest.TestCase):
    """MobTower and its twin as ``towers.json`` keeps what the game did with
    them."""

    CASE, TWIN = "mob_tower", "mob_tower_twin"

    def test_the_second_flood_comes_a_clock_period_after_the_first(self):
        """The clock passes 64 items there and back, 8 ticks each, and
        changes over twice, 2 ticks each: ``16 n + 4``, 1,028 ticks, which
        is what the game put between one flood and the next."""
        flushes = MEASURES[(self.CASE, "flushes")]
        self.assertEqual(flushes["again"] - flushes["flood"], 16 * 64 + 4)

    def test_every_copy_gathered_something_at_noon_and_at_midnight(self):
        """160 copies, ten a frame at either hour, each stood a player at
        the post for 12,000 ticks: every one held an item in its chest by
        then, since ``gathered`` was met at its first reading. How many is
        chance, and no record keeps it."""
        held = 0
        for name in ("noon", "midnight"):
            for record in records_of(self.CASE, name):
                with self.subTest(case=key_of(record)):
                    self.assertEqual(record["spread"], {"gathered": [None, None]})
                    self.assertTrue(pm.trace_by_chance(compiled_cases()[key_of(record)]))
                held += record["held"]
        self.assertEqual(held, 160)

    def test_the_twins_water_is_never_taken_back(self):
        """The twin's falling edge fires nothing: every frame found the
        sources still standing on both platforms when they should have been
        gone, then the far cells still at level 7."""
        for record in records_of(self.TWIN):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual([failure["observed"] for failure in record["failures"][:4]],
                                 ["minecraft:water[level=0]"] * 2
                                 + ["minecraft:water[level=7]"] * 2)


class StagedTests(unittest.TestCase):
    """The tower's three stages: the shipped table that names them and gate
    11 over its records."""

    def test_staged_names_the_towers_pin_the_third_in_eight_frames(self):
        """``proven.STAGED`` holds three pins, group 14's two and the
        tower's layout, that with all eight frames in ``FRAMES`` order, each
        naming ``midnight``, ``noon`` and ``sweeps``; neither twin nor the
        grinder is one; and the tower's entry is what the probe composes
        again from its fixture, the grinders' giving none."""
        pin = circuits()["mob_tower"].layout_digest()
        own = {pin: tuple((facing, mirrored, STAGES) for facing, mirrored in FRAMES)}
        self.assertEqual(len(proven.STAGED), 3)
        self.assertEqual({p: frames for p, frames in proven.STAGED.items()
                          if p in vendored_by(FAMILIES)}, own)
        self.assertEqual(pm.staged_table({"towers": document("towers")}), own)
        self.assertEqual(pm.staged_table({"grinders": document("grinders")}), {})
        self.assertEqual(pm.staged_table(probe_tests.shipped_families()), proven.STAGED)

    def judgments(self, family: str) -> list:
        """Each record of ``family`` as gate 11 reads a judgment of it, read
        off the record, since a stage whose traces are chance keeps none."""
        return [SimpleNamespace(case=compiled_cases()[key_of(record)],
                                verdict=record["verdict"],
                                deterministic=record["deterministic"],
                                groups=tuple(record["groups"] or ()))
                for record in raw(family)]

    def test_gate_11_holds_the_eight_staged_frames(self):
        """Gate 11 over the tower's records finds nothing: in each of its
        eight frames the three stages passed and ``flushes`` passed leaving
        one trace, ``gate 11: 8 staged frames, 24 stages`` as G-2 ended; the
        grinder's records hold none. One stage made a fail is refused by
        name."""
        judgments = self.judgments("towers")
        self.assertEqual(pm.gate11_faults(judgments), ([], 8, 24))
        self.assertEqual(pm.gate11_line(8, 24), "gate 11: 8 staged frames, 24 stages")
        self.assertEqual(pm.gate11_faults(self.judgments("grinders")), ([], 0, 0))
        failed, = [j for j in judgments if (j.case.facing, j.case.mirrored,
                                            j.case.local.name) == ("west", True, "noon")]
        failed.verdict = "fail"
        faults, _, _ = pm.gate11_faults(judgments)
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("noon, a stage, came out 'fail'", faults[0])


class ProofTests(unittest.TestCase):
    """The two samples placed, under the shipped tables."""

    #: The floor block under each rule's local ``(0, 0, 0)``: interior sites
    #: of both in every frame, a whole region apart; and a site where both
    #: are seamed in every frame.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))
    SEAMED = (8, FLOOR, -2)

    def test_the_tower_is_run_staged_and_static_at_a_seam(self):
        """The tower, placed in each of the eight frames at either interior
        site, is ``run`` in 26.4.1 with its three stages, said ``run,
        staged, 26.4.1``; at :attr:`SEAMED` it is ``static`` for its site
        wherever its residue is none the frame's verdict ran at."""
        static = 0
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                for at in self.SITES:
                    placed = placed_at(MobTower(), at, facing, mirrored)
                    self.assertTrue(sc.hash_class(*_box(placed)).interior)
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertEqual((found.level, found.game, found.reason, found.staged,
                                      found.shell), ("run", GAME, "", STAGES, False))
                    self.assertTrue(str(found).startswith(f"run, staged, {GAME}: "),
                                    str(found))
                placed = placed_at(MobTower(), self.SEAMED, facing, mirrored)
                site = sc.hash_class(*_box(placed))
                self.assertFalse(site.interior)
                found = shipped_proof(placed, facing, mirrored)
                verdict = sc.verdict_for(placed.layout_digest(), facing, mirrored)
                if site.residue in verdict.seams:
                    self.assertEqual((found.level, found.staged), ("run", STAGES))
                    continue
                static += 1
                self.assertEqual((found.level, found.reason, found.staged),
                                 ("static", "site", ()), str(found))
        self.assertGreater(static, 0)

    def test_the_grinder_is_run_at_every_site(self):
        """The grinder holds no dust, so its verdicts cover every site: a
        plain ``run`` in 26.4.1 in each of the eight frames, at a seamed
        site as at an interior one, with no stage."""
        for facing, mirrored in FRAMES:
            for at in (*self.SITES, self.SEAMED):
                with self.subTest(frame=(facing, mirrored), at=at):
                    found = shipped_proof(placed_at(SpawnerGrinder(), at, facing, mirrored),
                                          facing, mirrored)
                    self.assertEqual((found.level, found.game, found.reason, found.staged),
                                     ("run", GAME, "", ()), str(found))
                    self.assertTrue(str(found).startswith(f"run, {GAME}: "), str(found))

    def test_a_casing_the_game_did_not_run_is_no_verdicts(self):
        """Either rule on andesite is pinned by no verdict and proved by
        nothing: one member of a casing class opens none."""
        for other in (SpawnerGrinder(casing="minecraft:andesite"),
                      MobTower(casing="minecraft:andesite")):
            circuit = other.circuit()
            self.assertEqual(sc.verdicts(circuit.layout_digest()), ())
            self.assertNotIn(circuit.class_digest(), proven.CLASSES)
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(other), frame=(facing, mirrored)):
                    placed = placed_at(other, self.SITES[0], facing, mirrored)
                    self.assertEqual(shipped_proof(placed, facing, mirrored).level, "static")


class PlayTests(unittest.TestCase):
    """What the sixteenth group's runs taught the shipped play table, the
    casing classes and the tilings: nothing."""

    def test_the_play_table_holds_twenty_three_entries_none_new(self):
        """``proven.PLAYED`` holds the twenty-three entries group 15 left; each
        passing record played :data:`PLAYS`', all of it held already, and a
        twin's, a fail, plays nothing. The later track's group 17 added a
        twenty-fourth after them, the red bed's ``occupied``, which this pin
        sets aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:red_bed"}), 23)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        for _, record in records():
            with self.subTest(case=key_of(record)):
                wanted = PLAYS.get((record["rule"], record["scenario_name"]))
                self.assertEqual(record["played"], wanted)
                for block, names in (wanted or {}).items():
                    self.assertLessEqual(set(names), proven.PLAYED[block], block)

    def test_the_classes_and_tilings_stand_as_they_were(self):
        """``proven.CLASSES`` holds the two casing classes phase 3 opened and
        ``proven.TILINGS`` the twenty-six tilings, none the group's: each rule
        ran in one casing, at one size. The later track's group 17 added a
        twenty-seventh after them, the portal gold farm's, and its group 18 a
        twenty-eighth, the arithmetic unit's, which this pin sets aside."""
        pins = {record["pin"] for _, record in records()}
        self.assertEqual(len(pins), LAYOUTS)
        members = {member for found in proven.CLASSES.values() for member in found.members}
        self.assertEqual((len(proven.CLASSES), members & pins), (2, set()))
        later = set(vendored_by({*probe_tests.GROUP17_FAMILIES,
                                 *probe_tests.GROUP18_FAMILIES}))
        tilings = [{pin for _, pin in tiling.counts} for tiling in proven.TILINGS.values()]
        self.assertEqual((len([counted for counted in tilings if not counted & later]),
                          set().union(*tilings) & pins), (TILINGS, set()))
        self.assertEqual({circuit.tiles for circuit in circuits().values()}, {None})


class EarlierTests(unittest.TestCase):
    """The forty-nine families vendored before the group, as they stood."""

    def test_the_forty_nine_families_before_stand_as_they_were(self):
        """The forty-nine families named before the group are the committed
        families but the group's two, the later track's group 17's two and its
        group 18's one, each fixture there and naming 26.4.1; their verdicts
        are the 2,044 over 497 the table held after group 15, each group's
        families adding what its own pins count, no layout of theirs pinned by
        a family of the group; and each family's fixture records exactly the
        verdicts the table holds of it."""
        before = probe_tests.FAMILIES_BEFORE_GROUP16
        self.assertEqual(len(before), 49)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP17_FAMILIES)
                         - set(probe_tests.GROUP18_FAMILIES))
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        for pin, found in proven.VERDICTS.items():
            names = {verdict.family for verdict in found}
            self.assertTrue(names <= before or names <= set(FAMILIES)
                            or names <= set(probe_tests.GROUP17_FAMILIES)
                            or names <= set(probe_tests.GROUP18_FAMILIES), pin)
        for n in range(1, 16):
            for family, size in getattr(probe_tests, f"GROUP{n}_FAMILIES").items():
                with self.subTest(group=n, family=family):
                    self.assertEqual(size_of(vendored_by({family})), size)
        for family in sorted(before):
            with self.subTest(family=family):
                data = probe_tests.shipped(f"{family}.json")
                self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
                table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
                shipped = {pin: tuple(v for v in found if v.family == family)
                           for pin, found in proven.VERDICTS.items()
                           if any(v.family == family for v in found)}
                self.assertEqual({pin: tuple(found) for pin, found in table.items()},
                                 shipped)


AIR = "minecraft:air"

#: The dungeon's seeded run, as the steward's G-3 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.DUNGEON_VENDOR.split("/"))

#: The machines, as the dungeon's world writes them, in the order the run
#: read them.
SEEDED_LABELS = ("tower", "grinder")

#: Each read of the run, in order: ``first``; the tower flooded and dry; the
#: grinder's zombies at its window; and ``last``.
SEEDED_READS = ("first", "tower_flooded", "tower_dry", "grinder_landed", "last")

#: How many of each kind the run asked: a count at each of the tower's 12
#: dispensers in three reads, its clock's hopper, its 8 hoppers and the
#: grinder's chest and hopper; its flesh three times, a range; the 24 cells
#: at its lanes' heads and ends in three reads, the dispensers' states in
#: two, its lever and the grinder's spawner; the grinder's box as at first;
#: and the zombies in either machine.
SEEDED_ASKED = {"counts": 3 * 12 + 1 + 8 + 2, "ranges": 3,
                "expects": 3 * 24 + 2 * 12 + 2, "same_blocks": 1, "entities_counted": 2}


def _held(snapshot, cell) -> dict:
    """``{item: count}`` of what the block entity at ``cell`` holds in a
    seeded snapshot, as the driver saved it."""
    key = ",".join(str(value) for value in cell)
    saved = parse_snbt(snapshot["block_entities"][key])
    found: dict = {}
    for stack in saved.get("Items", ()):
        item = str(stack["id"])
        found[item] = found.get(item, 0) + int(stack["count"])
    return found


class SeededDungeonTests(unittest.TestCase):
    """The dungeon's seeded run the game made, judged again. The world
    ``bm.dungeon_world`` makes -- a copy of the 26.4.1 fixture, padded, into
    which ``Builder.machine`` wrote the mob tower in air (``run, staged``)
    and the spawner grinder (``run``) in stone round a zombie's spawner --
    seeded into the game's test server by the command ``--make-dungeon``
    printed and worked in place: the tower flooded over eight zombies, read
    dry and stopped, and six zombies dropped down the grinder, read at its
    window and taken away. The result, less its timings, is
    ``fixtures/machines/seeded/dungeon.json``.

    A second vendoring writes other bytes: the UUID the game mints each
    zombie, where in the window each stands and the flesh the eight leave
    are that run's own. So nothing here compares the file with what one run
    gave: it is held to what its command asked (``bm.seeded_faults``) and to
    what every run gives.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.dungeon_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group16-dungeon-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        world = os.path.join(cls.directory, "world")
        cls.given = bm.dungeon_world(world)
        cls.save = MinecraftSave.load(world)
        cls.measures = bm.dungeon_measures(cls.given)
        parser = bm._parser()
        command = bm.dungeon_command(world, cls.given, cls.measures)
        cls.args = args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(args.then, parser)
        cls.names = names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in args.box]
        cls.asked_ = {
            "counts": bm._holds_at(args.holds_at, names, parser),
            "ranges": bm._holds_between(args.holds_between, names, parser),
            "expects": bm._expects(args.expect, names, parser),
            "same_blocks": bm._sames(args.same_blocks, names, parser, "--same-blocks"),
            "entities_counted": bm._entities_counted(args.entities_in, names, parser)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.DUNGEON_VENDOR} is not there: the dungeon's seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-dungeon DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def faults(self, **more) -> list:
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                **{"dimension": OVERWORLD, "then": self.then,
                                   **self.asked_, **more})

    def shot(self, word: str, label: str) -> dict:
        return self.result["snapshots"][f"{word}_{SEEDED_LABELS.index(label)}"]

    def cells(self, label: str) -> dict:
        return self.given[label]["cells"]

    def entities(self) -> dict:
        """``{(read, label): entities}`` of every read of the run."""
        reads = [event["entities"] for event in self.result["events"]
                 if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(SEEDED_READS) * len(SEEDED_LABELS))
        return {(word, label): reads[r * len(SEEDED_LABELS) + i]
                for r, word in enumerate(SEEDED_READS)
                for i, label in enumerate(SEEDED_LABELS)}

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order, holding what that
        step asked -- eight zombies spawned with no free will on the tower's
        platforms, its lever used twice, six more spawned in the grinder's
        room and those six, by UUID, taken away -- and a snapshot of each
        box at each of the five reads."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(tuple(self.given), SEEDED_LABELS)
        self.assertEqual(self.boxes, bm.dungeon_boxes(self.given))
        self.assertEqual(self.names, SEEDED_READS)
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        spawns = [event for event in events if event["op"] == "spawn_abs"]
        self.assertEqual([(event["type"], event["free_will"], len(event["uuids"]))
                          for event in spawns], [(stock.ZOMBIE, False, 1)] * (8 + 6))
        minted = [event["uuids"][0] for event in spawns]
        self.assertEqual(len(set(minted)), 8 + 6)
        lever = self.cells("tower")["lever"]
        self.assertEqual([(tuple(event["at"]), event["pulled"]) for event in events
                          if event["op"] == "pull_abs"], [(lever, True)] * 2)
        discard, = [event for event in events if event["op"] == "discard_abs"]
        self.assertEqual((discard["count"], discard["by_type"], set(discard["uuids"])),
                         (6, {stock.ZOMBIE: 6}, set(minted[8:])))
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_the_command_asks_what_g3_asked(self):
        """The printed command takes 24 steps and asks :data:`SEEDED_ASKED`,
        so the empty finding below is no empty question; its reads stand
        where the vendored records put them: the tower flooded 40 past its
        ``far``, dry 40 past its ``dry``, its lever back 200 into its second
        flood, and the grinder's window 40 past ``landed``."""
        self.assertEqual({kind: len(found) for kind, found in self.asked_.items()},
                         SEEDED_ASKED)
        self.assertEqual(len(self.then), 24)
        self.assertEqual(self.measures, {
            "tower": {"flooded_read": 59 + 40, "dry_read": 571 + 40, "stop": 1052 + 200},
            "grinder": {"landed_read": 260 + 40}})
        self.assertEqual(self.args.wait, bm.DUNGEON_LAST_WAIT)

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held: a dispenser's bucket still full in the flood, a lane still wet
        when it is dry, no flesh in the chest, and seven zombies at the
        window."""
        self.assertEqual(self.faults(), [])
        tower, grinder = self.cells("tower"), self.cells("grinder")
        dispenser, head, chest = tower["dispensers"][0], tower["heads"][0], tower["chest"]
        window = grinder["window"]
        for cell, more in (
                (dispenser, {"counts": [("tower_flooded", dispenser,
                                         stock.WATER_BUCKET, 1)]}),
                (head, {"expects": [("tower_dry", head, BlockState.parse(
                    "minecraft:water[level=0]"))]}),
                (chest, {"ranges": [("last", chest, stock.ROTTEN_FLESH, 0, 0)]}),
                (window[0], {"entities_counted": [("grinder_landed", stock.ZOMBIE, 7, 24,
                                                   *window)]})):
            with self.subTest(cell=cell):
                found = self.faults(**more)
                self.assertEqual(len(found), 1, found)
                self.assertIn(str(cell), found[0])

    def test_the_tower_floods_over_its_zombies_and_dries_empty(self):
        """At ``tower_flooded`` every dispenser held its emptied bucket and
        all eight zombies stood in the tower; at every read from
        ``tower_dry`` on nothing stood in it, its buckets were full again and
        its chest held flesh and nothing else, as much at the last read as at
        that one; and at ``last`` its clock had every item home."""
        cells, entities = self.cells("tower"), self.entities()
        flesh = set()
        for word in SEEDED_READS:
            with self.subTest(read=word):
                shot = self.shot(word, "tower")
                bucket = stock.BUCKET if word == "tower_flooded" else stock.WATER_BUCKET
                for cell in cells["dispensers"]:
                    self.assertEqual(_held(shot, cell), {bucket: 1}, cell)
                self.assertEqual([entity["id"] for entity in entities[(word, "tower")]],
                                 [stock.ZOMBIE] * 8 if word == "tower_flooded" else [])
                chest = _held(shot, cells["chest"])
                if word in ("first", "tower_flooded"):
                    self.assertEqual(chest, {})
                    continue
                self.assertEqual(set(chest), {stock.ROTTEN_FLESH})
                flesh.add(chest[stock.ROTTEN_FLESH])
        self.assertEqual(len(flesh), 1, flesh)
        self.assertEqual(_held(self.shot("last", "tower"), cells["clock"]),
                         {stock.COUNTER: 64})

    def test_the_six_wait_at_the_slit_with_one_health_or_two(self):
        """At ``grinder_landed`` the six zombies stood in the window, each
        with 1 or 2 of its 20 health left, as the drop was measured to leave
        one; at no other read did anything stand in the grinder, and its
        chest and hopper held nothing at any."""
        cells, entities = self.cells("grinder"), self.entities()
        low, high = cells["window"]
        for word in SEEDED_READS:
            with self.subTest(read=word):
                found = entities[(word, "grinder")]
                for role in ("chest", "hopper"):
                    self.assertEqual(_held(self.shot(word, "grinder"), cells[role]), {})
                if word != "grinder_landed":
                    self.assertEqual(found, [])
                    continue
                self.assertEqual([entity["id"] for entity in found], [stock.ZOMBIE] * 6)
                for entity in found:
                    self.assertIn(float(parse_snbt(entity["nbt"])["Health"]), (1.0, 2.0))
                    self.assertTrue(all(a <= at < b + 1 for at, a, b
                                        in zip(entity["pos"], low, high)), entity["pos"])

    def test_each_box_is_as_at_first_but_for_the_tower_at_work(self):
        """The grinder's every cell is as at ``first`` at every read, its
        spawner's among them, block entities and all; and so are the
        tower's states once its lever is back, at ``grinder_landed`` and at
        ``last``, while at ``tower_flooded`` and ``tower_dry`` its clock is
        running."""
        for label in SEEDED_LABELS:
            first = self.shot("first", label)
            for word in SEEDED_READS[1:]:
                with self.subTest(machine=label, read=word):
                    shot = self.shot(word, label)
                    same = bm._snapshot_cells(shot) == bm._snapshot_cells(first)
                    self.assertEqual(same, label == "grinder"
                                     or not word.startswith("tower_"))
                    if label == "grinder":
                        self.assertEqual(shot["block_entities"], first["block_entities"])

    def test_the_world_holds_both_at_run_the_tower_staged(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables, each machine its catalog sample at ``run`` in
        26.4.1: the tower with its stages, at an interior class; the grinder
        with none, holding no dust."""
        self.assertEqual({label: (machine["result"].proof.level,
                                  machine["result"].proof.game,
                                  machine["result"].proof.staged, machine["positional"])
                          for label, machine in self.given.items()},
                         {"tower": ("run", GAME, STAGES, True),
                          "grinder": ("run", GAME, (), False)})
        self.assertEqual({label: machine["rule"] for label, machine in self.given.items()},
                         {"tower": MobTower(), "grinder": SpawnerGrinder()})
        self.assertIsNotNone(self.given["tower"]["site"])

    def test_the_first_read_is_what_the_writer_stored(self):
        """Before any step, the game held every box it read as the world
        stores it: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled wherever a
        machine lays one, and air wherever it keeps its volume clear; the
        spawner where the grinder needs one; and no entity in either."""
        for label in SEEDED_LABELS:
            placed = self.given[label]["placed"]
            wanted = {**dict.fromkeys(placed.world_volume(), AIR),
                      **{cell: state_text(state)
                         for cell, state in placed.world_cells().items()}}
            with self.subTest(machine=label):
                found = bm._snapshot_cells(self.shot("first", label))
                self.assertLessEqual(set(wanted), set(found))
                for cell, text in found.items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    self.assertEqual(text, wanted.get(cell, text), cell)
                self.assertEqual(self.entities()[("first", label)], [])
        spawner = self.cells("grinder")["spawner"]
        self.assertEqual(bm._snapshot_cells(self.shot("first", "grinder"))[spawner],
                         "minecraft:spawner")


if __name__ == "__main__":
    unittest.main()
