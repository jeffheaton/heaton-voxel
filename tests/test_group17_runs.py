"""What the game did with the later track's seventeenth group, the iron farm
and the portal, as the probe vendored it: the water of the farm's sluice and
of the portal's race (``--family captures``), IronFarm (``--family
ironworks``) and PortalGoldFarm (``--family portals``), each in all eight
frames, and the seeded run of an iron farm and two portals written into one
world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did: the steward's G-0 added both units to
``fixtures/machines/captured/captures.json`` and ``captured.py``; G-1 wrote
``fixtures/machines/ironworks.json``, the farm on stone, asked ``golems``
and ``nights``, and its twin, asked ``golems``; G-2 wrote
``fixtures/machines/portals.json``, the portal on stone at 2 wide, asked
``falls``, ``walks`` and ``spawns``, at 3 and 4, asked ``spawns``, at 21,
asked ``walks`` and ``spawns``, and its twin at 2, asked ``falls``; and G-3
wrote ``fixtures/machines/seeded/foundry.json``. Every record of the two
families is judged again from its own traces, where it keeps any, against
the case the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``. Nothing
here starts the game; the fixtures, ``captured.py`` and ``proven.py`` are
read, never written and never patched.

* ``CaptureTests``: the two captured units, the sluice's 28 flows and the
  race's seven a lane, made in 35 ticks, a level every five, and laid by
  each rule and its twin. The sluice is held to the table
  ``tests/test_iron_farm.py`` patches in for every farm it builds and the
  race to ``tests/test_portal_gold_farm.py``'s: those tests never read the
  shipped flows, so without this they would pass whatever the game had made
  of the sources. ``tests/test_group12_runs.py`` holds the capture itself,
  gate 10 among it.
* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4.1 at DataVersion
  5141 with the frozen driver, ten copies at ten interior classes, since
  neither holds dust or a piston; every rule passing in every frame, every
  copy holding, its wake changing nothing; every twin failing, no copy
  holding; what each case planned and what its sweep found; the shipped
  table holding the group's 56 verdicts over 7 layouts, 2,132 over 508 in
  all.
* ``IronFarmTests``, ``PortalGoldFarmTests``: what the game gave of each
  rule's measures, and its twin failing where it was built to, at ``made``
  and at ``dead``.
* ``TilingTests``: the portal's tiling, the twenty-seventh, at counts 1, 2,
  3 and 20, and every width between ``tiled``.
* ``ProofTests``: either rule ``run`` at every site and ``static`` in a
  casing the game did not run.
* ``SliceTests``: the bed and the portal met in the game by the two.
* ``PlayTests``: the play table at twenty-four entries, a red bed's
  ``occupied`` the one new; a second session over a farm whose beds are
  slept in writing nothing under it; the casing classes and the staged pins
  as they were.
* ``EarlierTests``: the fifty-one families vendored before the group
  standing as they were in the shipped table.
* ``SeededFoundryTests``: the seeded run, held to the steps its command
  handed the driver, to the world ``bm.foundry_world`` makes now, and to
  each villager having slept in a bed of its own. What its command asked is
  judged again, and its counts read, by ``tests/test_group17_seeded.py``'s
  ``VendoredFoundryTests``.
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
from unittest import mock

from heaton_voxel.craft import Builder
from heaton_voxel.craft.build.machines import captured, catalog, proven, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm
from heaton_voxel.craft.build.machines.ironfarm import IronFarm
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.proof import proof_of, unit_fillings
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group16_runs.py
# imports them, so this module and ``PinTests`` read one memo. The rules'
# own test modules are imported as modules, never by a name of theirs, so
# their tests are not run again here.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_iron_farm as iron_tests
    from tests import test_portal_gold_farm as gold_tests
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR, MachineSceneCase
    from tests.test_motion_rigs import SLICE_MET
else:
    import test_group3_runs as group3
    import test_iron_farm as iron_tests
    import test_portal_gold_farm as gold_tests
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR, MachineSceneCase
    from test_motion_rigs import SLICE_MET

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

#: The seventeenth group's two rules, by the family each is vendored in.
GROUP17 = {"IronFarm": "ironworks", "PortalGoldFarm": "portals"}

#: The two families, and how many records each holds, one a case's scenario
#: a frame: the farm's two and its twin's one, and the portal's three at 2
#: wide, one at 3 and at 4, two at 21 and its twin's one, in eight frames.
FAMILIES = {"ironworks": 24, "portals": 64}

#: The scenarios each case is asked, in the order its rule hands them, and
#: so the cases.
SCENARIOS = {"iron_farm": ("golems", "nights"),
             "iron_farm_twin": ("golems",),
             "portal_gold_farm_2": ("falls", "walks", "spawns"),
             "portal_gold_farm_3": ("spawns",),
             "portal_gold_farm_4": ("spawns",),
             "portal_gold_farm_21": ("walks", "spawns"),
             "portal_gold_farm_2_twin": ("falls",)}

#: The widths of the portal the game ran, and the count of lanes its tiling
#: says each is.
WIDTHS = {2: 1, 3: 2, 4: 3, 21: 20}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame, every scenario of a case in one: the farm and its twin,
#: and the portal at four widths and its twin.
LAYOUTS, VERDICTS = 2 + 5, 8 * (2 + 5)

#: The shipped table's size before the group -- group 16's -- and after it.
BEFORE, AFTER = (2076, 501), (2132, 508)

#: How many tilings the shipped table holds after the group: the twenty-six
#: before it and the portal's.
TILINGS = 27

#: Copies a case: one an execution, two launches of five repeats. Neither
#: rule holds dust or a piston, so none stands at every class.
COPIES = pm.LAUNCHES * pm.REPEATS

#: The interior classes the probe stood every copy at, one an execution, the
#: ten it draws for every family that is not positional, as
#: ``tests/test_group14_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: each rule's one, and the step each first failed at, in every
#: copy of every frame: no golem came, the slot between the villagers and
#: the zombie shut; and no piglin died, the sheet two blocks lower.
TWIN_FAILS = {"iron_farm_twin": "made", "portal_gold_farm_2_twin": "dead"}

#: The measures every copy of every frame of each case gave alike, by case
#: and scenario, as G-1 and G-2 vendored them, written out here and never
#: read from the code. ``slept``, ``kept``, ``kept_zombie`` and ``few`` are
#: counts asked at once, so each 0; ``iron`` is 0 too, the chest holding its
#: 3 ingots by the time ``day3`` found a golem, so it says an earned golem's
#: iron reached the chest and not that this golem's did; ``gold`` and
#: ``flesh`` are the waits before their reads. The 24 piglins of ``falls``
#: are dead at 178, 200 before its chest is read; the twin's never, at 600.
#: When a golem comes is chance, and each frame's ``walks`` is
#: :data:`WALKED`'s.
_KEPT = {"kept": 0, "kept_zombie": 0}
_SPAWNS = {"few": 0, "gold": 1200}
MEASURES = {
    ("iron_farm", "golems"): _KEPT,
    ("iron_farm", "nights"): {**_KEPT, "slept": 0, "iron": 0},
    ("iron_farm_twin", "golems"): {**_KEPT, "made": None, "first": None,
                                   "second": None},
    ("portal_gold_farm_2", "falls"): {"dead": 178, "gold": 378, "flesh": 378},
    **{(f"portal_gold_farm_{width}", "spawns"): _SPAWNS for width in WIDTHS},
    ("portal_gold_farm_2_twin", "falls"): {"dead": None, "gold": 800,
                                           "flesh": 800},
}

#: When the last of the six piglins of ``walks`` died, by width and frame in
#: ``FRAMES`` order: in each frame one tick in all ten copies, across both
#: launches, so a frame's ten are one walk ten times over and the evidence
#: is eight walks a width.
WALKED = {2: (384, 395, 232, 384, 384, 384, 255, 395),
          21: (452, 412, 452, 452, 452, 452, 452, 349)}

#: The steps of IronFarm whose tick is chance, by scenario, each with the
#: window it is asked within: held inside it in every copy and to no tick.
WINDOWS = {"golems": {"made": 2000, "first": 4000, "second": 8000},
           "nights": {"day3": 60000}}

RED_BED = "minecraft:red_bed"
VILLAGER, ZOMBIE, GOLEM = stock.VILLAGER, stock.ZOMBIE, stock.IRON_GOLEM
PIGLIN, HEN, SLIME = stock.ZOMBIFIED_PIGLIN, stock.HEN, stock.SLIME
ORB, ITEM = stock.EXPERIENCE_ORB, stock.ITEM_ENTITY

#: What each scenario planned, as its records say it: every one entities;
#: ``nights`` the running clock that has its executions take turns; and
#: ``spawns`` a player and natural spawning.
_POD = {"entities": True, "leaves": sorted((GOLEM, ITEM, VILLAGER, ZOMBIE))}
_DROPS = {"entities": True, "leaves": sorted((ORB, ITEM))}
PLANS = {"golems": _POD,
         "nights": {**_POD, "clock": True, "environment": "turning"},
         "falls": _DROPS, "walks": _DROPS,
         "spawns": {"entities": True, "environment": "noon_spawn", "players": 1,
                    "leaves": sorted((stock.BAT, HEN, ORB, ITEM, SLIME, PIGLIN))}}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the seventeenth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    return {entry.rule: tuple((sample, *case) for sample in catalog.samples(entry)
                              for case in sample.cases())
            for entry in catalog.RULES if entry.rule in GROUP17}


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
        raise KeyError(f"{family} is no family of the seventeenth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records() -> list:
    """``(family, record)`` for every record of the group."""
    return [(family, record) for family in FAMILIES for record in raw(family)]


def records_of(case_id: str, scenario: str = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named, in
    ``FRAMES`` order."""
    found = [record for _, record in records() if record["rule"] == case_id
             and scenario in (None, record["scenario_name"])]
    return sorted(found, key=lambda record: FRAMES.index(frame_of(record)))


def frame_of(record: dict) -> tuple:
    return (record["facing"], record["mirrored"])


def key_of(record: dict) -> tuple:
    return (record["rule"], record["facing"], record["mirrored"],
            record["scenario_name"])


def size_of(table) -> tuple:
    """``(verdicts, layouts)`` of ``{pin: verdicts}``."""
    return sum(len(found) for found in table.values()), len(table)


def vendored_by(families) -> dict:
    """The shipped table's pins whose every verdict is of ``families``."""
    return {pin: found for pin, found in proven.VERDICTS.items()
            if {verdict.family for verdict in found} <= set(families)}


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


def measures_of(record: dict) -> dict:
    """The measures ``record``'s copies gave alike, as written out here."""
    if record["scenario_name"] == "walks":
        width = int(record["rule"].rsplit("_", 1)[1])
        return {"dead": WALKED[width][FRAMES.index(frame_of(record))]}
    return MEASURES[(record["rule"], record["scenario_name"])]


def shipped_proof(placed, facing: str, mirrored: bool):
    """``proof_of`` over the shipped tables, none patched, for ``placed`` at
    its site in a 26.4.1 world, as ``tests/test_group13_runs.py``'s
    ``shipped_proof`` asks it."""
    low, high = placed.box(volume=False)
    tiles = None if placed.tiles is None else (placed.tiles.count,
                                               unit_fillings(placed))
    return proof_of(placed.layout_digest(), facing=facing, mirrored=mirrored,
                    placed=placed.placed_digest(), reference=low,
                    size=tuple(top - bottom + 1 for bottom, top in zip(low, high)),
                    world_version=DATA_VERSION, class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(), tiles=tiles)


def stream_cells(circuit) -> dict:
    """``{cell: state text}`` of every stream cell ``circuit`` lays."""
    return {tuple(part.at): state_text(circuit.blocks[tuple(part.at)])
            for part in circuit.parts if part.kind == "stream"}


class CaptureTests(unittest.TestCase):
    """The iron farm's sluice and the portal gold farm's race, the seventh
    and eighth captured units, as the game settled their sources."""

    #: Each capture's case, its unit and how many lanes of sources it laid.
    CAPTURES = (("iron_farm_capture", IronFarm.unit(), 4),
                ("portal_gold_farm_race_1", PortalGoldFarm.unit(), 1),
                ("portal_gold_farm_race_2", None, 2),
                ("portal_gold_farm_race_3", None, 3))

    def test_the_game_made_seven_flows_a_lane_in_35_ticks(self):
        """Each capture's eight records, in the fixture of 26.4.1, passed in
        ten copies of ten in one trace: its first wake made seven cells of
        air water a lane, one of each level 1 to 7, level ``n`` at tick ``5
        n``, nothing left pending, and its second wake nothing. The race's
        three are one tiling, of 1, 2 and 3 lanes, its unit the layout of
        one; the sluice is none."""
        data = probe_tests.shipped("captured", "captures.json")
        self.assertEqual((data["game"], data["data_version"], data["bench"], captured.GAME),
                         (GAME, DATA_VERSION, proven.BENCH, GAME))
        tilings = {}
        for case_id, unit, lanes in self.CAPTURES:
            found = [record for record in data["cases"] if record["rule"] == case_id]
            self.assertEqual([frame_of(record) for record in found], list(FRAMES))
            for record in found:
                with self.subTest(case=case_id, frame=frame_of(record)):
                    self.assertEqual((record["verdict"], record["held"],
                                      record["deterministic"], record["wake_changes"]),
                                     ("pass", COPIES, True, 7 * lanes))
                    if unit is not None:
                        self.assertEqual(record["pin"], unit)
                    first, second = [detail for _, op, detail
                                     in data["traces"][record["trace"]]["events"]
                                     if op == "wake"]
                    self.assertEqual([(wake["immediate"], wake["pending"])
                                      for wake in (first, second)], [([], 0)] * 2)
                    self.assertEqual(second["settle"], [])
                    self.assertEqual(
                        sorted((change["tick"], change["was"], change["now"])
                               for change in first["settle"]),
                        sorted((5 * level, "minecraft:air",
                                f"minecraft:water[level={level}]")
                               for level in range(1, 8) for _ in range(lanes)))
            tilings[case_id] = {(record.get("tiling"), record.get("tiles"))
                                for record in found}
        race = PortalGoldFarm.race(1).tiling_digest()
        self.assertIsNotNone(race)
        self.assertEqual(tilings, {"iron_farm_capture": {(None, None)},
                                   **{f"portal_gold_farm_race_{lanes}": {(race, lanes)}
                                      for lanes in (1, 2, 3)}})

    def test_the_game_made_the_flows_the_iron_farms_tests_expect(self):
        """The shipped table holds the sluice under the digest the rule
        names: one count and no step, and 28 flows, at (x, 11, z) for x 0 to
        3 and z 1 to 7, each of level z -- written out here -- which is the
        unit ``tests/test_iron_farm.py``'s ``table()`` hands its parts, and
        what the farm and its twin lay."""
        self.assertEqual(captured.GAME, GAME)
        unit = IronFarm.unit()
        if unit not in captured.UNITS:
            self.fail(f"the game has not settled the sluice {unit[:12]}: run "
                      "tools/probe_machines.py --family captures (G-0)")
        rule, step, counts, cells = captured.UNITS[unit]
        self.assertEqual((rule, step, counts, len(cells)),
                         ("IronFarm", None, (), 28))
        self.assertEqual(cells, {(x, 11, z): f"minecraft:water[level={z}]"
                                 for x in range(4) for z in range(1, 8)})
        self.assertEqual(iron_tests.table(), {unit: captured.UNITS[unit]})
        for case_id in ("iron_farm", "iron_farm_twin"):
            self.assertEqual(stream_cells(circuits()[case_id]), cells, case_id)

    def test_the_game_made_the_flows_the_portals_tests_expect(self):
        """The shipped table holds the race under the digest the rule names:
        one lane of seven flows, at (0, 25, 1 + n) of level n, repeated a
        block across at 1, 2 and 3 lanes, which is the unit
        ``tests/test_portal_gold_farm.py``'s ``table()`` hands its parts; and
        every portal lays it once a lane, its twin two blocks lower."""
        rule, step, counts, cells = captured.UNITS[PortalGoldFarm.unit()]
        self.assertEqual((rule, step, counts), ("PortalGoldFarm", (1, 0, 0), (1, 2, 3)))
        self.assertEqual(cells, {(0, 25, 1 + level): f"minecraft:water[level={level}]"
                                 for level in range(1, 8)})
        self.assertEqual(gold_tests.table(),
                         {PortalGoldFarm.unit(): captured.UNITS[PortalGoldFarm.unit()]})
        for case_id, width, down in (
                *((f"portal_gold_farm_{width}", width, 0) for width in WIDTHS),
                ("portal_gold_farm_2_twin", 2, 2)):
            with self.subTest(case=case_id):
                self.assertEqual(stream_cells(circuits()[case_id]),
                                 {(lane, y - down, z): text for lane in range(width)
                                  for (_, y, z), text in cells.items()})


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4.1; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rule's catalog samples
        make -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from
        and to its turn as placed; none positional and none a stage, ten
        copies at the ten interior classes of :data:`CLASSES` and no
        residue."""
        self.assertEqual(set(cases_by_rule()), set(GROUP17))
        self.assertEqual({case_id: tuple(scenario.name for scenario in scenarios)
                          for made in cases_by_rule().values()
                          for _, case_id, _, scenarios, _ in made}, SCENARIOS)
        self.assertEqual(len({circuit.layout_digest() for circuit in circuits().values()}),
                         LAYOUTS)
        for rule, family in GROUP17.items():
            wanted = {(case_id, facing, mirrored, scenario.name)
                      for _, case_id, _, scenarios, _ in cases_by_rule()[rule]
                      for scenario in scenarios for facing, mirrored in FRAMES}
            with self.subTest(family=family):
                found = [key_of(record) for record in raw(family)]
                self.assertEqual((len(found), len(set(found))), (FAMILIES[family],) * 2)
                self.assertEqual(set(found), wanted)
        for family, record in records():
            with self.subTest(case=key_of(record)):
                case = compiled_cases()[key_of(record)]
                self.assertEqual(
                    (record["pin"], record["placed"], record["positional"],
                     case.positional, case.family),
                    (circuits()[record["rule"]].layout_digest(), case.placed, False,
                     False, family))
                self.assertEqual((record.get("stage", False), pm.is_stage(case)),
                                 (False, False))
                self.assertEqual(record["runs"],
                                 {"copies": COPIES, "launches": pm.LAUNCHES,
                                  "repeats": pm.REPEATS})
                self.assertEqual((record["classes"], record["seams"]), (CLASSES, []))
        self.assertEqual(COPIES, 10)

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
        scenarios, in each of the eight frames, every copy holding, its wake
        changing nothing, and changed nothing of its build; its pass is
        chance, so it keeps no trace and is judged of nothing. Every twin's
        failed, no copy holding, and is judged again from the traces it
        keeps as it says. Its verdicts, read off the fixture and the shipped
        table alike, are one a frame in ``FRAMES`` order, carrying every
        scenario of the case, each run in 26.4.1 at DataVersion 5141, two
        launches of five repeats, at every class and no residue."""
        twins = set()
        for rule, family in GROUP17.items():
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in cases_by_rule()[rule]:
                if expect == "fail":
                    twins.add(case_id)
                passes = expect == "pass"
                found = records_of(case_id)
                self.assertEqual(len(found), 8 * len(scenarios))
                for record in found:
                    with self.subTest(case=key_of(record)):
                        self.assertEqual(
                            (record["verdict"], record["expect"], record["held"],
                             record["wake_changes"], record["build_changes"],
                             bool(record["groups"])),
                            (expect, expect, COPIES if passes else 0, 0,
                             {} if passes else None, not passes))
                        self.assertFalse(pm.deterministic_required(
                            compiled_cases()[key_of(record)]))
                        judgment = vendored_judgment(family, *key_of(record)).traced()
                        if passes:
                            self.assertEqual((record["trace"], record["deterministic"],
                                              judgment.outcomes), (None, False, ()))
                            continue
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.wake_changes), ("fail", COPIES, 0, 0))
                pin = circuit.layout_digest()
                for verdicts in (table[pin], proven.VERDICTS[pin]):
                    self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES))
                    for verdict in verdicts:
                        self.assertEqual(
                            (verdict.rule, verdict.family, verdict.outcome,
                             verdict.scenarios, verdict.game, verdict.data_version,
                             verdict.launches, verdict.repeats, verdict.positional,
                             verdict.classes, tuple(verdict.seams)),
                            (case_id, family, expect, tuple(sorted(SCENARIOS[case_id])),
                             GAME, DATA_VERSION, pm.LAUNCHES, pm.REPEATS, False,
                             proven.ALL_CLASSES, ()))
        self.assertEqual(twins, set(TWIN_FAILS))

    def test_each_record_planned_what_its_case_plans_and_swept_its_mobs(self):
        """Each record names the plan of :data:`PLANS`, its case's own, and
        found no trip and nothing alive after its sweep: gate 9's ``0 tripped
        as built``. What the sweep found: the three villagers and the zombie
        of every pod, all keyed and all still there, and beside them golems
        alone, ten or more over the ten copies after ``nights`` -- that each
        copy had its own is ``day3``'s to hold -- and none after the twin's;
        no piglin after ``falls``, all 24 of each copy of the twin's; after
        ``walks`` keyed piglins alone, ten to sixty over the ten copies, the
        last to die and still in their death animation, since ``dead``
        counts what ``isAlive`` and the sweep whatever is not ``isRemoved``,
        and beside them only loose items; and after ``spawns`` only what its case
        may leave, a piglin that outlived its fall never without the chicken
        it rode."""
        keyed = {VILLAGER: 3 * COPIES, ZOMBIE: COPIES}
        for _, record in records():
            name, twin = record["scenario_name"], record["rule"] in TWIN_FAILS
            with self.subTest(case=key_of(record)):
                self.assertEqual(record["plan"], PLANS[name])
                self.assertTrue(compiled_cases()[key_of(record)].scenario.entities)
                swept = record["containment"]["swept"]
                self.assertEqual((record["containment"]["trips"], swept["alive"]), ([], 0))
                fresh = swept["fresh"]
                if name in ("golems", "nights"):
                    self.assertEqual(swept["keyed"], keyed)
                    self.assertLessEqual(set(fresh), {GOLEM})
                    if name == "nights":
                        self.assertGreaterEqual(fresh[GOLEM], COPIES)
                    if twin:
                        self.assertEqual(fresh, {})
                elif name == "falls":
                    self.assertEqual((swept["keyed"], fresh),
                                     ({PIGLIN: 24 * COPIES} if twin else {}, {}))
                elif name == "walks":
                    self.assertEqual(set(swept["keyed"]), {PIGLIN})
                    self.assertLessEqual(COPIES, swept["keyed"][PIGLIN])
                    self.assertLessEqual(swept["keyed"][PIGLIN], 6 * COPIES)
                    self.assertLessEqual(set(fresh), {ITEM})
                else:
                    self.assertEqual(swept["keyed"], {})
                    self.assertLessEqual(set(fresh), {PIGLIN, HEN, SLIME})
                    self.assertEqual(fresh.get(PIGLIN, 0), fresh.get(HEN, 0))
                    self.assertLessEqual(fresh.get(PIGLIN, 0), 2 * COPIES)

    def test_the_shipped_table_holds_the_groups_56_verdicts_over_7_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its seven layouts, each pinned by one family alone, and the 2,076
        over 501 before them, counted over the families named before the
        group: 2,132 verdicts over 508 layouts over the families named up to
        it."""
        pins = {circuit.layout_digest() for circuit in circuits().values()}
        by_family = {family: size_of(vendored_by({family})) for family in FAMILIES}
        self.assertEqual(by_family, {"ironworks": (16, 2), "portals": (40, 5)})
        self.assertEqual(set(vendored_by(FAMILIES)), pins)
        self.assertEqual(size_of(vendored_by(FAMILIES)), (VERDICTS, LAYOUTS))
        before = probe_tests.FAMILIES_BEFORE_GROUP17
        self.assertEqual(set(FAMILIES) & before, set())
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        self.assertEqual(size_of(vendored_by(before | set(FAMILIES))), AFTER)
        # The probe's pins count the same group the same way.
        self.assertEqual((probe_tests.AFTER_GROUP16, probe_tests.GROUP17_FAMILIES,
                          probe_tests.AFTER_GROUP17), (BEFORE, by_family, AFTER))
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))
        self.assertEqual(size_of(proven.VERDICTS),
                         (probe_tests.SHIPPED_VERDICTS, probe_tests.SHIPPED_LAYOUTS))


class _Measured:
    """What both rules' records are asked of their measures."""

    CASES: tuple = ()

    def test_every_record_measures_what_the_game_gave(self):
        """Each record's measures are :func:`measures_of`'s, and its spread
        one value of each of them -- but for the steps of :data:`WINDOWS`,
        whose tick is chance: in no frame did every copy give one, and every
        copy met each inside its window."""
        for case_id in self.CASES:
            twin = case_id in TWIN_FAILS
            for record in records_of(case_id):
                with self.subTest(case=key_of(record)):
                    wanted = measures_of(record)
                    self.assertEqual(record["measures"], wanted)
                    if record["spread"] is None:
                        self.assertEqual((record["deterministic"], twin), (True, True))
                        continue
                    windows = {} if twin else WINDOWS.get(record["scenario_name"], {})
                    spread = dict(record["spread"])
                    for step, window in windows.items():
                        low, high = spread.pop(step)
                        self.assertLessEqual(0, low, step)
                        self.assertLess(low, high, step)
                        self.assertLess(high, window, step)
                    self.assertEqual(spread, {step: [ticks, ticks]
                                              for step, ticks in wanted.items()})


class IronFarmTests(_Measured, unittest.TestCase):
    """IronFarm and its twin as ``ironworks.json`` keeps what the game did
    with them."""

    CASES = ("iron_farm", "iron_farm_twin")

    def test_the_first_iron_follows_a_golem_and_the_second_another(self):
        """In every frame of ``golems`` the soonest and the latest first iron
        came after the soonest and the latest golem, and the sixth ingot
        later still: a golem drops 5 at most, so ``second`` is a second
        golem's."""
        for record in records_of("iron_farm", "golems"):
            with self.subTest(frame=frame_of(record)):
                made, first, second = (record["spread"][step]
                                       for step in ("made", "first", "second"))
                for end in (0, 1):
                    self.assertLess(made[end], first[end])
                    self.assertLess(first[end], second[end])

    def test_the_twin_fails_at_made_in_every_copy(self):
        """No golem came in any copy of any frame of the twin: each fails
        first at ``made``, none found, then at both reads of its chest, which
        held nothing -- judged again from every trace its records keep, its
        villagers and its zombie all where they were kept."""
        for record in records_of("iron_farm_twin"):
            with self.subTest(frame=frame_of(record)):
                judgment = vendored_judgment("ironworks", *key_of(record))
                self.assertEqual(sum(group["copies"] for group in record["groups"]), COPIES)
                self.assertEqual(len(judgment.outcomes), len(record["groups"]))
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    self.assertEqual([(failure.step, failure.found)
                                      for failure in outcome.failures],
                                     [("made", "0 found"),
                                      ("first", f"holds 0 {stock.IRON}"),
                                      ("second", f"holds 0 {stock.IRON}")])
                self.assertTrue(record["failures"][0]["expect"].startswith("made at "),
                                record["failures"][0])


class PortalGoldFarmTests(_Measured, unittest.TestCase):
    """PortalGoldFarm and its twin as ``portals.json`` keeps what the game
    did with them."""

    CASES = tuple(case for case in SCENARIOS if case.startswith("portal_"))

    def test_the_walks_are_inside_the_scenarios_window(self):
        """Every piglin set furthest from the egg was off the beam and dead
        well inside the 3,000 ticks asked, across 21 columns as across 2."""
        self.assertEqual({len(ticks) for ticks in WALKED.values()}, {len(FRAMES)})
        self.assertLess(max(max(ticks) for ticks in WALKED.values()), 600)

    def test_the_twin_fails_at_dead_with_every_piglin_at_one(self):
        """Two blocks lower the fall kills none: in every frame, one trace,
        the twin fails first at ``dead`` with all 24 found, each of them at a
        health of 1 in the snapshot ``left``, and its chest holds neither
        gold nor flesh."""
        for record in records_of("portal_gold_farm_2_twin"):
            with self.subTest(frame=frame_of(record)):
                group, = record["groups"]
                self.assertEqual((group["copies"], group["classes"], group["trace"]),
                                 (COPIES, CLASSES, record["trace"]))
                outcome, = vendored_judgment("portals", *key_of(record)).outcomes
                self.assertEqual([(failure.step, failure.found)
                                  for failure in outcome.failures],
                                 [("dead", f"24 found: 24 {PIGLIN}"),
                                  ("gold", f"holds 0 {stock.GOLD_NUGGET}"),
                                  ("flesh", f"holds 0 {stock.ROTTEN_FLESH}")])
                left = document("portals")["traces"][record["trace"]]["snapshots"]["left"]
                self.assertEqual([(mob["type"], float(parse_snbt(mob["nbt"]["Health"])))
                                  for mob in left["entities"]], [(PIGLIN, 1.0)] * 24)


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' one tiling of the group, the portal's, and the
    tiling keys of every record of the two families."""

    def test_the_portals_tiling_is_run_at_1_2_3_and_20_lanes(self):
        """Keyed by the portal's tiling digest, its counts the lanes less one
        of widths 2, 3, 4 and 21, each the layout of the portal that wide,
        which only ``portals`` pins; each frame's placed digest the turned
        tiling the code makes; no unit holding an item; and every width
        between of the same tiling."""
        made = {width: circuits()[f"portal_gold_farm_{width}"] for width in WIDTHS}
        digest = made[2].tiling_digest()
        self.assertEqual({width: circuit.tiles.count for width, circuit in made.items()},
                         WIDTHS)
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple((WIDTHS[width], circuit.layout_digest())
                                              for width, circuit in made.items()))
        self.assertEqual(families_of(tiling), {"portals"})
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, made[2].turned(Frame((0, 0, 0), facing, mirrored=mirrored))
             .placed_tiling_digest()) for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, ())

    def test_the_table_holds_twenty_seven_tilings_one_of_them_the_groups(self):
        """Twenty-seven tilings of the families named up to this group: the
        twenty-six before it, each still held by its own group's test, and
        the portal's, which its twin is no count of; the iron farm is of one
        size and declares none. Counted over those families by name, never as
        the whole table."""
        before = probe_tests.FAMILIES_BEFORE_GROUP17
        named = before | set(probe_tests.GROUP17_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (TILINGS - 1, TILINGS))
        self.assertEqual(upto - earlier,
                         {circuits()["portal_gold_farm_2"].tiling_digest()})
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id, circuit in circuits().items():
            with self.subTest(case=case_id):
                tiled = case_id in {f"portal_gold_farm_{width}" for width in WIDTHS}
                self.assertEqual((circuit.layout_digest() in counted,
                                  circuit.tiles is not None), (tiled, tiled))

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a portal carries ``tiling``, ``placed_tiling``,
        ``tiles`` and ``items`` -- its tiling digest, the turned circuit's at
        the record's frame, its count and no filling -- and its twin's and
        the iron farm's none."""
        carried, unit = 0, circuits()["portal_gold_farm_2"]
        placed = {frame: unit.turned(Frame((0, 0, 0), frame[0], mirrored=frame[1]))
                  .placed_tiling_digest() for frame in FRAMES}
        for _, record in records():
            with self.subTest(case=key_of(record)):
                circuit = circuits()[record["rule"]]
                found = tuple(record.get(key) for key in
                              ("tiling", "placed_tiling", "tiles", "items"))
                if circuit.tiles is None:
                    self.assertEqual(found, (None,) * 4)
                    continue
                carried += 1
                self.assertEqual(found, (circuit.tiling_digest(),
                                         placed[frame_of(record)],
                                         circuit.tiles.count, []))
        self.assertEqual(carried, 8 * (3 + 1 + 1 + 2))


class ProofTests(unittest.TestCase):
    """The two rules placed, under the shipped tables."""

    #: The floor block under each rule's local ``(0, 0, 0)``: two sites a
    #: whole region apart.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))

    def proved(self, rule, at, facing, mirrored):
        return shipped_proof(rule.turned(Frame(at, facing, mirrored=mirrored)),
                             facing, mirrored)

    def test_each_width_the_game_did_not_run_is_tiled(self):
        """The portal 5 to 20 wide, each pinned by no verdict, is ``tiled`` in
        26.4.1 on the one tiling, in a frame of its own at each width so that
        all eight are asked twice; 12 wide in every frame at either site."""
        digest = circuits()["portal_gold_farm_2"].tiling_digest()
        asked = [(width, self.SITES[0], *FRAMES[width % 8]) for width in range(5, 21)]
        asked += [(12, at, *frame) for at in self.SITES for frame in FRAMES]
        for width, at, facing, mirrored in asked:
            with self.subTest(width=width, at=at, frame=(facing, mirrored)):
                rule = PortalGoldFarm(width)
                self.assertEqual(sc.verdicts(rule.circuit().layout_digest()), ())
                self.assertEqual(rule.circuit().tiling_digest(), digest)
                found = self.proved(rule, at, facing, mirrored)
                self.assertEqual((found.level, found.game, found.reason, found.staged),
                                 ("tiled", GAME, "", ()), str(found))

    def test_every_sample_is_run_in_every_frame_at_any_site(self):
        """The iron farm, and the portal 2, 3, 4 and 21 wide, hold no dust,
        so their verdicts cover every site: ``run`` in 26.4.1 in each of the
        eight frames, with no stage; the widest at one site."""
        for rule in (IronFarm(), *(PortalGoldFarm(width) for width in WIDTHS)):
            sites = self.SITES[:1] if rule == PortalGoldFarm(21) else self.SITES
            for at in sites:
                for facing, mirrored in FRAMES:
                    with self.subTest(rule=repr(rule), at=at, frame=(facing, mirrored)):
                        found = self.proved(rule, at, facing, mirrored)
                        self.assertEqual((found.level, found.game, found.reason,
                                          found.staged), ("run", GAME, "", ()), str(found))
                        self.assertTrue(str(found).startswith(f"run, {GAME}: "), str(found))

    def test_a_casing_the_game_did_not_run_is_no_verdicts(self):
        """Either rule on andesite is pinned by no verdict and proved by
        nothing, at a width of no sample as at one: one member of a casing
        class opens none, and a tiling is of its casing."""
        for other in (IronFarm("minecraft:andesite"),
                      PortalGoldFarm(2, "minecraft:andesite"),
                      PortalGoldFarm(6, "minecraft:andesite")):
            circuit = other.circuit()
            self.assertEqual(sc.verdicts(circuit.layout_digest()), ())
            self.assertNotIn(circuit.class_digest(), proven.CLASSES)
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(other), frame=(facing, mirrored)):
                    self.assertEqual(self.proved(other, self.SITES[0], facing,
                                                 mirrored).level, "static")


class SliceTests(unittest.TestCase):
    """The parts ``tests/test_motion_rigs.py``'s ``SLICE_MET`` says the
    group meets in the game, held to what the families ran."""

    def test_the_bed_and_the_portal_stand_in_the_circuits_that_passed(self):
        """``SLICE_MET`` names IronFarm under ``bed`` and PortalGoldFarm under
        ``portal``; and each one's passing cases, in all eight frames, hold
        that part: the farm's three beds, two halves each, and 21 rows of
        portal a column."""
        for kind, rule, case_id, count in (
                ("bed", "IronFarm", "iron_farm", 6),
                *(("portal", "PortalGoldFarm", f"portal_gold_farm_{width}", 21 * width)
                  for width in WIDTHS)):
            with self.subTest(part=kind, case=case_id):
                self.assertIn(rule, SLICE_MET[kind])
                found = records_of(case_id)
                self.assertEqual({frame_of(record) for record in found}, set(FRAMES))
                self.assertEqual({record["verdict"] for record in found}, {"pass"})
                self.assertEqual([part.kind for part in circuits()[case_id].parts
                                  ].count(kind), count)


class PlayTests(MachineSceneCase):
    """What the seventeenth group's runs taught the shipped play table: a red
    bed's ``occupied``. The casing classes and the staged pins they left
    alone."""

    #: The floor block a farm is laid on in the stone scene.
    AT = (20, FLOOR, 20)

    def test_the_play_table_holds_twenty_four_entries_the_red_bed_new(self):
        """``proven.PLAYED`` holds the twenty-three entries group 16 left and
        a twenty-fourth, the red bed's ``occupied`` and nothing else of it,
        which every record of ``nights`` played, its snapshot taken with the
        villagers asleep, and which ``group3.PLAYED_LATER`` names; no other
        passing record of the group played anything, a twin's, a fail, plays
        nothing, and no record of a family before the group played a bed."""
        self.assertEqual(len(proven.PLAYED), 24)
        self.assertEqual(proven.PLAYED[RED_BED], frozenset({"occupied"}))
        self.assertIn(RED_BED, group3.PLAYED_LATER)
        self.assertNotIn(RED_BED, group3.PLAYED_BEFORE)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        for _, record in records():
            with self.subTest(case=key_of(record)):
                self.assertEqual(record["played"],
                                 None if record["rule"] in TWIN_FAILS
                                 else {RED_BED: ["occupied"]}
                                 if record["scenario_name"] == "nights" else {})
        for family in sorted(probe_tests.FAMILIES_BEFORE_GROUP17):
            for record in probe_tests.shipped(f"{family}.json")["cases"]:
                self.assertNotIn(RED_BED, record["played"] or {}, (family, record["rule"]))

    def test_a_second_session_over_occupied_beds_writes_nothing(self):
        """The iron farm written at ``run`` in the 26.4.1 scene, its three
        beds then found slept in, both halves of each: under the shipped play
        table a second session writes no block, leaves each ``occupied`` and
        finds no fault, and ``verify`` none but where it is asked of the farm
        at rest, which names the six halves. With the bed's entry out of the
        table the farm reads those six wrong either way."""
        _, save = self.scene()
        farm = IronFarm().turned(Frame(self.AT, "south"))
        across, up, out = IronFarm.CHEST_STAND
        doorstep = farm.world_cell((across - 1, up, out))
        first = Builder(save).machine(farm, doorstep=doorstep)
        # Eight of its casing cells are the scene's own floor already.
        self.assertEqual((first.proof.level, first.already), ("run", 8))
        beds = [farm.world_cell(half) for bed in IronFarm.BEDS for half in bed]
        self.assertEqual(len(set(beds)), 6)
        slept = {}
        for cell in beds:
            state = save.get_block(*cell)
            self.assertEqual((state.name, state.properties["occupied"]), (RED_BED, "false"))
            slept[cell] = state.with_properties(occupied="true").canonical()
            save.set_block(*cell, slept[cell])
        b = Builder(save)
        again = b.machine(farm, doorstep=doorstep)
        self.assertEqual((again.written, again.cleared, again.already),
                         (0, 0, len(farm.world_cells())))
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest), ([], []))
        self.assertEqual(farm.verify(save), [])
        self.assertEqual(len(farm.verify(save, at_rest=True)), 6)
        for cell, state in slept.items():
            self.assertEqual(save.get_block(*cell).canonical(), state, cell)
        untaught = {block: names for block, names in proven.PLAYED.items()
                    if block != RED_BED}
        with mock.patch.object(proven, "PLAYED", untaught):
            wrong = farm.verify(save)
        self.assertEqual(len(wrong), 6, wrong)
        for cell in beds:
            self.assertEqual(sum(line.startswith(f"{cell}: holds {RED_BED}[")
                                 for line in wrong), 1, cell)

    def test_the_classes_and_the_staged_pins_stand_as_they_were(self):
        """``proven.CLASSES`` holds the two casing classes phase 3 opened and
        ``proven.STAGED`` the three pins group 16 left, none the group's: each
        rule ran in one casing and declares no stage."""
        pins = {record["pin"] for _, record in records()}
        self.assertEqual(len(pins), LAYOUTS)
        members = {member for found in proven.CLASSES.values() for member in found.members}
        self.assertEqual((len(proven.CLASSES), members & pins), (2, set()))
        self.assertEqual((len(proven.STAGED), set(proven.STAGED) & pins), (3, set()))
        self.assertEqual(pm.staged_table({family: document(family) for family in FAMILIES}),
                         {})


class EarlierTests(unittest.TestCase):
    """The fifty-one families vendored before the group, as they stood."""

    def test_the_fifty_one_families_before_stand_as_they_were(self):
        """The fifty-one families named before the group are the committed
        families but the group's two and the later track's group 18's one, each
        fixture there and naming 26.4.1; their verdicts are the 2,076 over 501
        the table held after group 16, each group's families adding what its
        own pins count, no layout of theirs pinned by a family of the group;
        and each family's fixture records exactly the verdicts the table holds
        of it."""
        before = probe_tests.FAMILIES_BEFORE_GROUP17
        self.assertEqual(len(before), 51)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP18_FAMILIES))
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        for pin, found in proven.VERDICTS.items():
            names = {verdict.family for verdict in found}
            self.assertTrue(names <= before or names <= set(FAMILIES)
                            or names <= set(probe_tests.GROUP18_FAMILIES), pin)
        for n in range(1, 17):
            for family, size in getattr(probe_tests, f"GROUP{n}_FAMILIES").items():
                with self.subTest(group=n, family=family):
                    self.assertEqual(size_of(vendored_by({family})), size)
        shipped = {}
        for pin, found in proven.VERDICTS.items():
            for verdict in found:
                shipped.setdefault(verdict.family, {}).setdefault(pin, []).append(verdict)
        for family in sorted(before):
            with self.subTest(family=family):
                data = probe_tests.shipped(f"{family}.json")
                self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
                table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
                self.assertEqual({pin: list(found) for pin, found in table.items()},
                                 shipped[family])


AIR = "minecraft:air"

#: The foundry's seeded run, as the steward's G-3 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.FOUNDRY_VENDOR.split("/"))

#: The machines, as the foundry's world writes them, in the order the run
#: read them, and the proof each was written at.
SEEDED_LEVELS = {"iron": "run", "portal_3": "run", "portal_6": "tiled"}

#: Each read of the run, in order: ``first``; the iron farm after two nights
#: and two days; the portals after their piglins' walk; and ``last``.
SEEDED_READS = ("first", "iron_kept", "gold_fallen", "last")


class SeededFoundryTests(unittest.TestCase):
    """The foundry's seeded run the game made. The world
    ``bm.foundry_world`` makes -- a copy of the 26.4.1 fixture, padded, into
    which ``Builder.machine`` wrote an iron farm and portals 3 and 6 wide --
    seeded into the game's test server by the command ``--make-foundry``
    printed: the farm stocked and kept two nights and two days, and twelve
    piglins set in each portal at the end furthest from its egg.

    A second vendoring writes other bytes: each mob's UUID, when a golem
    comes and what each drops, and where the villagers stand. So nothing
    here compares the file with what one run gave. What the command asked is
    judged again by ``tests/test_group17_seeded.py``'s
    ``VendoredFoundryTests``; this class holds the file to the steps the
    command hands the driver, to the world the code writes now, and to what
    a night kept leaves in a villager."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group17-foundry-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        world = os.path.join(cls.directory, "world")
        cls.given = bm.foundry_world(world)
        cls.save = MinecraftSave.load(world)
        cls.boxes = bm.foundry_boxes(cls.given)
        parser = bm._parser()
        cls.args = parser.parse_args(shlex.split(
            bm.foundry_command(world, cls.given))[2:])
        cls.then = bm._then(cls.args.then, parser)

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.FOUNDRY_VENDOR} is not there: the foundry's seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-foundry DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def shot(self, word: str, label: str) -> dict:
        return self.result["snapshots"][f"{word}_{list(SEEDED_LEVELS).index(label)}"]

    def entities(self) -> dict:
        """``{(read, label): entities}`` of every read of the run."""
        reads = [event["entities"] for event in self.result["events"]
                 if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(SEEDED_READS) * len(SEEDED_LEVELS))
        return {(word, label): reads[r * len(SEEDED_LEVELS) + i]
                for r, word in enumerate(SEEDED_READS)
                for i, label in enumerate(SEEDED_LEVELS)}

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event the
        step the bench handed the driver, in order, holding what that step
        asked; every mob its own UUID, and those taken away the iron farm's
        four; and a snapshot of each box at each of the four reads."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(tuple(self.given), tuple(SEEDED_LEVELS))
        self.assertEqual(tuple(bm.read_names(self.then)), SEEDED_READS)
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        minted = [uuid for event in events if event["op"] == "spawn_abs"
                  for uuid in event["uuids"]]
        self.assertEqual((len(minted), len(set(minted))), (4 + 24,) * 2)
        self.assertEqual(sorted(uuid for event in events if event["op"] == "discard_abs"
                                for uuid in event["uuids"]), sorted(minted[:4]))
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in SEEDED_READS for index in range(len(self.boxes))))

    def test_the_world_holds_two_at_run_and_the_portal_of_6_tiled(self):
        """The world the run read was written by ``Builder.machine`` under the
        shipped tables: the iron farm and the portal of 3 at ``run`` in
        26.4.1, and the portal of 6, which no family ran, ``tiled``."""
        self.assertEqual({label: (machine["result"].proof.level,
                                  machine["result"].proof.game)
                          for label, machine in self.given.items()},
                         {label: (level, GAME) for label, level in SEEDED_LEVELS.items()})
        self.assertEqual({label: machine["rule"] for label, machine in self.given.items()},
                         {"iron": IronFarm(), "portal_3": PortalGoldFarm(3),
                          "portal_6": PortalGoldFarm(6)})

    def test_the_first_read_is_what_the_writer_stored(self):
        """Before any step, the game held every box it read as the world
        stores it: every cell's state the game's own text of the state stored
        there, and that state the one the circuit settled wherever a machine
        lays one, and air wherever it keeps its volume clear; and no entity
        in any."""
        for label in SEEDED_LEVELS:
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

    def test_no_block_of_any_moved(self):
        """At every read every cell of every box stood as at ``first``: the
        beds empty again by day, the flows, the lava, each portal cell and
        each egg."""
        for label in SEEDED_LEVELS:
            first = bm._snapshot_cells(self.shot("first", label))
            for word in SEEDED_READS[1:]:
                with self.subTest(machine=label, read=word):
                    self.assertEqual(bm._snapshot_cells(self.shot(word, label)), first)

    def test_each_villager_slept_the_second_night_in_a_bed_of_its_own(self):
        """At ``iron_kept`` the three villagers stood in the room and the
        zombie, with no AI, in its cell. Each villager, brought with no
        memory of a sleep, holds ``last_slept`` past the first night and
        within the day the farm needs, and a ``home`` of its own, the head of
        one of the three beds. The other boxes held nobody, and no box held
        anybody at the reads after."""
        entities, iron = self.entities(), self.given["iron"]
        kept = entities[("iron_kept", "iron")]
        self.assertEqual(sorted(entity["id"] for entity in kept
                                if entity["id"] != GOLEM), [VILLAGER] * 3 + [ZOMBIE])
        homes, night = [], bm.FOUNDRY_NIGHT + bm.FOUNDRY_DAY
        for entity in kept:
            tag = parse_snbt(entity["nbt"])
            if entity["id"] == ZOMBIE:
                self.assertEqual((int(tag["NoAI"]), int(tag["PersistenceRequired"])), (1, 1))
            if entity["id"] != VILLAGER:
                continue
            low, high = iron["cells"]["room"]
            self.assertTrue(all(a <= at < b + 1 for at, a, b
                                in zip(entity["pos"], low, high)), entity["pos"])
            memories = tag["Brain"]["memories"]
            slept = int(memories["minecraft:last_slept"]["value"])
            self.assertTrue(night < slept < night + bm.FOUNDRY_NIGHT, slept)
            homes.append(tuple(int(v) for v in memories["minecraft:home"]["value"]["pos"]))
        self.assertEqual(sorted(homes), sorted(iron["placed"].world_cell(head)
                                               for _, head in IronFarm.BEDS))
        for (word, label), found in entities.items():
            if (word, label) != ("iron_kept", "iron"):
                self.assertEqual(found, [], (word, label))


if __name__ == "__main__":
    unittest.main()
