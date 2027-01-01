"""What the game did with the later track's fifteenth group, honey and
timber, as the probe vendored it: HoneyStation (``--family apiaries``) and
TreeFarm (``--family timbers``), each in all eight frames, and the seeded
run of the two written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did: the steward's G-1 wrote
``fixtures/machines/apiaries.json``, the station on stone, asked ``fills``,
and its twin; G-2 wrote ``fixtures/machines/timbers.json``, the farm on
stone, asked ``fells``, ``full`` and ``grows``, and its twin, asked
``fells``; and G-3 wrote ``fixtures/machines/seeded/grove.json``. Every
record of the two families is judged again from its own trace, against the
case the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``. Nothing
here starts the game; the fixtures and ``proven.py`` are read, never
written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4.1 at DataVersion
  5141 with the frozen driver at 2,720 copies, every class and sixteen
  seamed residues; every rule passing in every frame, every copy holding,
  its wake changing nothing; every twin failing, no copy holding; no case
  planning an entity or standing as a stage; the shipped table holding the
  group's 32 verdicts over 4 layouts, 2,044 over 497 in all.
* ``HoneyTests``, ``TreeTests``: each rule's ticks as the game gave them,
  written out here, and its twin failing at its first stimulus in every
  copy.
* ``ProofTests``: each sample ``run`` at an interior site in every frame,
  ``static`` at a seamed one its verdicts did not run at, and in a casing
  the game did not run.
* ``SliceTests``: the hive and the sapling met in the game by the two.
* ``PlayTests``: the play table at twenty-three entries, a beehive's
  ``honey_level`` the one new; the casing classes as phase 3 left them, the
  tilings at twenty-six and the staged pins at two before the mob tower's,
  which the later track's group 16 added, none the group's.
* ``EarlierTests``: the forty-seven families vendored before the group
  standing as they were in the shipped table.
* ``SeededGroveTests``: the seeded run, judged again over the world
  ``bm.grove_world`` makes now, by what its command asked and never by its
  bytes: how tall each birch grew, which leaves it left and the tick it grew
  at are the level's random.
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

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import catalog, proven, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.apiary import HoneyStation
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.proof import proof_of
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.build.machines.timber import TreeFarm
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group14_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR
    from tests.test_motion_rigs import SLICE_MET
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR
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

#: The fifteenth group's two rules, by the family each is vendored in.
GROUP15 = {"HoneyStation": "apiaries", "TreeFarm": "timbers"}

#: The two families, and how many records each holds, one a case's scenario
#: a frame: the station's ``fills`` and its twin's, two in eight frames; the
#: farm's three and its twin's ``fells``, four.
FAMILIES = {"apiaries": 16, "timbers": 32}

#: The family each case is vendored in.
FAMILY_OF = {"honey_station": "apiaries", "honey_station_twin": "apiaries",
             "tree_farm": "timbers", "tree_farm_twin": "timbers"}

#: The scenarios each case is asked, in the order its rule hands them.
SCENARIOS = {"honey_station": ("fills",), "honey_station_twin": ("fills",),
             "tree_farm": ("fells", "full", "grows"), "tree_farm_twin": ("fells",)}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame, every scenario of a case in one: a rule and its twin a
#: family.
LAYOUTS, VERDICTS = 2 + 2, 8 * (2 + 2)

#: The shipped table's size before the group -- group 14's -- and after it.
BEFORE, AFTER = (2012, 493), (2044, 497)

#: How many tilings the shipped table holds after the group: the
#: twenty-six before it. Neither rule is tiled.
TILINGS = 26

#: Copies a case: all 256 classes and 16 seamed residues an execution, two
#: launches of five repeats, since both layouts hold dust.
COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: The twins: each rule's one, and the step each first failed at, in every
#: copy of every frame: the station's dispenser never armed, its line one
#: dust too long, and the farm's bank never out, its receiver turned round.
TWIN_FAILS = {"honey_station_twin": "armed_1", "tree_farm_twin": "out_0"}

#: What a felling measures at each of a scenario's three rounds, counted
#: from the base log: the pistons out, the trunk in the rack, the sapling's
#: cell empty and the rams home.
_FELLED = {f"{name}_{r}": ticks for r in range(3)
           for name, ticks in (("out", 6), ("stored", 8), ("cut", 12), ("home", 14))}

#: The measures every copy of every frame of each case gave, by case and
#: scenario, as G-1 and G-2 vendored them, written out here and never read
#: from the code. The station's: the scenario's fixed wait of 12 at each
#: level below 5 (``quiet_<n>``), then at each of two cuts the dispenser
#: armed at 2, the hive empty at 6, the line dark at 8 and the third
#: honeycomb in the chest at 30; ``idle_<r>`` measures nothing, since the
#: dispenser and the line go in one tick and the step before it waited for
#: it. The farm's: each felling :data:`_FELLED`'s; in ``full`` the
#: fourth tree still standing 40 on, its line dark, nothing moved 20 after
#: the rack is cleared, the restarted trunk stored at 8 and the bank home 40
#: after that; and in ``grows`` nothing but its fixed waits, 440 after each
#: growth's end, since when a birch grows is the level's random.
MEASURES = {
    ("honey_station", "fills"): {
        "quiet_1": 12, "quiet_2": 12, "quiet_3": 12, "quiet_4": 12,
        "armed_1": 2, "cut_1": 6, "dark_1": 8, "idle_1": None, "comb_1": 30,
        "armed_2": 2, "cut_2": 6, "dark_2": 8, "idle_2": None, "comb_2": 30,
        "shears_kept": 70},
    ("honey_station_twin", "fills"): {
        "quiet_1": 12, "quiet_2": 12, "quiet_3": 12, "quiet_4": 12,
        "armed_1": None, "cut_1": None, "dark_1": None, "idle_1": None, "comb_1": None,
        "armed_2": None, "cut_2": None, "dark_2": None, "idle_2": None, "comb_2": None,
        "shears_kept": 160},
    ("tree_farm", "fells"): _FELLED,
    ("tree_farm", "full"): {**_FELLED, "stands": 40, "dark": 40, "waits": 20,
                            "freed": 8, "restarted": 48},
    ("tree_farm", "grows"): {"felled_0": 440, "felled_1": 440, "felled_2": 440,
                             "racked": 5},
    ("tree_farm_twin", "fells"): dict.fromkeys(_FELLED),
}

#: What each passing record's traces show played, by case and scenario: a
#: beehive's ``honey_level``, which is new to the table, and the
#: dispenser's ``triggered``; the bank's ``extended``, plain and sticky;
#: and in ``grows``, whose reads find the farm at rest, nothing. A twin's
#: records, fails, play nothing.
HIVE = "minecraft:beehive"
PLAYS = {
    ("honey_station", "fills"): {HIVE: ["honey_level"], "minecraft:dispenser": ["triggered"]},
    ("tree_farm", "fells"): {"minecraft:piston": ["extended"],
                             "minecraft:sticky_piston": ["extended"]},
    ("tree_farm", "full"): {"minecraft:piston": ["extended"],
                            "minecraft:sticky_piston": ["extended"]},
    ("tree_farm", "grows"): {},
}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the fifteenth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    return {entry.rule: tuple((sample, *case) for sample in catalog.samples(entry)
                              for case in sample.cases())
            for entry in catalog.RULES if entry.rule in GROUP15}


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
        raise KeyError(f"{family} is no family of the fifteenth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records() -> list:
    """``(family, record)`` for every record of the group."""
    return [(family, record) for family in FAMILIES for record in raw(family)]


def records_of(case_id: str) -> list:
    return [record for _, record in records() if record["rule"] == case_id]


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


def placed_at(rule, at, facing: str, mirrored: bool):
    return rule.turned(Frame(at, facing, mirrored=mirrored))


def _box(placed) -> tuple:
    low, high = placed.box(volume=False)
    return tuple(low), tuple(top - bottom + 1 for bottom, top in zip(low, high))


def shipped_proof(placed, facing: str, mirrored: bool):
    """``proof_of`` over the shipped tables, none patched, for ``placed`` at
    its site in a 26.4.1 world, as ``tests/test_group14_runs.py``'s
    ``shipped_proof`` asks it, for a circuit of no tiles."""
    reference, size = _box(placed)
    return proof_of(placed.layout_digest(), facing=facing, mirrored=mirrored,
                    placed=placed.placed_digest(), reference=reference, size=size,
                    world_version=DATA_VERSION, class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(), tiles=None)


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4.1; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rule's catalog sample
        makes -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from
        and to its turn as placed, positional, 2,720 copies at every class
        and sixteen seamed residues, the three scenarios of a farm's frame
        at one set of sixteen, so its verdict names all of them."""
        self.assertEqual(set(cases_by_rule()), set(GROUP15))
        self.assertEqual({case_id: tuple(scenario.name for scenario in scenarios)
                          for made in cases_by_rule().values()
                          for _, case_id, _, scenarios, _ in made}, SCENARIOS)
        self.assertEqual(len({circuit.layout_digest() for circuit in circuits().values()}),
                         LAYOUTS)
        for rule, family in GROUP15.items():
            wanted = {(case_id, facing, mirrored, scenario.name)
                      for _, case_id, _, scenarios, _ in cases_by_rule()[rule]
                      for scenario in scenarios for facing, mirrored in FRAMES}
            with self.subTest(family=family):
                found = [key_of(record) for record in raw(family)]
                self.assertEqual(len(found), FAMILIES[family])
                self.assertEqual(len(set(found)), FAMILIES[family])
                self.assertEqual(set(found), wanted)
        residues: dict = {}
        for family, record in records():
            with self.subTest(case=key_of(record)):
                case = compiled_cases()[key_of(record)]
                self.assertEqual(
                    (record["pin"], record["placed"], record["positional"], case.family),
                    (circuits()[record["rule"]].layout_digest(), case.placed, True, family))
                self.assertTrue(case.positional)
                self.assertEqual(record["runs"], {"copies": COPIES, "launches": pm.LAUNCHES,
                                                  "repeats": pm.REPEATS})
                self.assertEqual((record["classes"], len(set(record["seams"]))),
                                 ("all", pm.SEAMS))
                residues.setdefault(key_of(record)[:3], set()).add(tuple(record["seams"]))
        self.assertEqual({len(found) for found in residues.values()}, {1})
        self.assertEqual(COPIES, 2720)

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
        twin's failed, no copy holding. Each record left one trace over its
        2,720 copies, keeps it, and is judged again from it as it says. Its
        verdicts, read off the fixture and the shipped table alike, are one
        a frame in ``FRAMES`` order, carrying every scenario of the case,
        each run in 26.4.1 at DataVersion 5141, two launches of five
        repeats at every class and sixteen seamed residues."""
        twins = set()
        for rule, family in GROUP15.items():
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in cases_by_rule()[rule]:
                if expect == "fail":
                    twins.add(case_id)
                held = COPIES if expect == "pass" else 0
                found = records_of(case_id)
                self.assertEqual(len(found), 8 * len(scenarios))
                for record in found:
                    with self.subTest(case=key_of(record)):
                        self.assertEqual(
                            (record["verdict"], record["expect"], record["held"],
                             record["wake_changes"], record["deterministic"],
                             record["build_changes"]),
                            (expect, expect, held, 0, True,
                             {} if expect == "pass" else None))
                        judgment = vendored_judgment(family, *key_of(record))
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.wake_changes, len(judgment.outcomes)),
                            (expect, COPIES, held, 0, 1))
                pin = circuit.layout_digest()
                for verdicts in (table[pin], proven.VERDICTS[pin]):
                    self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES))
                    for verdict in verdicts:
                        self.assertEqual(
                            (verdict.rule, verdict.family, verdict.outcome,
                             verdict.scenarios, verdict.game, verdict.data_version,
                             verdict.launches, verdict.repeats, verdict.positional,
                             verdict.classes, len(verdict.seams)),
                            (case_id, family, expect, tuple(sorted(SCENARIOS[case_id])),
                             GAME, DATA_VERSION, pm.LAUNCHES, pm.REPEATS, True,
                             proven.ALL_CLASSES, pm.SEAMS))
        self.assertEqual(twins, set(TWIN_FAILS))

    def test_no_case_planned_an_entity_or_stood_as_a_stage(self):
        """No case of the group holds a mob and nothing spawns: no record
        names a plan, a containment or a stage, no scenario plans entities,
        and neither rule declares a stage, so ``proven.STAGED`` names none
        of its pins."""
        for _, record in records():
            with self.subTest(case=key_of(record)):
                self.assertEqual({"plan", "containment", "stage"} & set(record), set())
                case = compiled_cases()[key_of(record)]
                self.assertFalse(case.scenario.entities)
                self.assertFalse(pm.is_stage(case))
                self.assertNotIn(record["pin"], proven.STAGED)

    def test_the_shipped_table_holds_the_groups_32_verdicts_over_4_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its four layouts, each pinned by one family alone, and the 2,012
        over 493 before them, counted over the families named before the
        group: 2,044 verdicts over 497 layouts over the families named up to
        it."""
        pins = {circuit.layout_digest() for circuit in circuits().values()}
        by_family = {family: size_of(vendored_by({family})) for family in FAMILIES}
        self.assertEqual(by_family, {"apiaries": (16, 2), "timbers": (16, 2)})
        self.assertEqual(set(vendored_by(FAMILIES)), pins)
        self.assertEqual(size_of(vendored_by(FAMILIES)), (VERDICTS, LAYOUTS))
        before = probe_tests.FAMILIES_BEFORE_GROUP15
        self.assertEqual(set(FAMILIES) & before, set())
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        self.assertEqual(size_of(vendored_by(before | set(FAMILIES))), AFTER)
        # The probe's pins count the same group the same way.
        self.assertEqual((probe_tests.AFTER_GROUP14, probe_tests.GROUP15_FAMILIES,
                          probe_tests.AFTER_GROUP15), (BEFORE, by_family, AFTER))
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))
        self.assertEqual(size_of(proven.VERDICTS),
                         (probe_tests.SHIPPED_VERDICTS, probe_tests.SHIPPED_LAYOUTS))


class _Measured:
    """What both rules' records are asked of their measures."""

    CASE = TWIN = ""

    def test_every_record_measures_what_the_game_gave(self):
        """Each record's measures are :data:`MEASURES`' in every frame, no
        copy apart (``spread`` none), and its one trace judged again gives
        the same; and every tick the rule says it measures exactly
        (``measures()``) is the game's."""
        said = next(sample for made in cases_by_rule().values()
                    for sample, case_id, *_ in made if case_id == self.CASE).measures()
        self.assertTrue(said)
        for name, ticks in said.items():
            wanted = MEASURES[(self.CASE, name)]
            self.assertEqual({key: wanted[key] for key in ticks}, ticks, name)
        for case_id in (self.CASE, self.TWIN):
            for record in records_of(case_id):
                with self.subTest(case=key_of(record)):
                    wanted = MEASURES[(case_id, record["scenario_name"])]
                    self.assertEqual((record["measures"], record["spread"]), (wanted, None))
                    outcome, = vendored_judgment(FAMILY_OF[case_id],
                                                 *key_of(record)).outcomes
                    self.assertEqual(dict(outcome.measures), wanted)

    def test_the_twin_fails_at_its_first_stimulus_in_every_copy(self):
        """The twin failed at :data:`TWIN_FAILS`' step in every copy of
        every frame, one trace a frame."""
        found = records_of(self.TWIN)
        self.assertEqual({frame_of(record) for record in found}, set(FRAMES))
        for record in found:
            with self.subTest(frame=frame_of(record)):
                group, = record["groups"]
                self.assertEqual((record["held"], group["copies"], group["classes"]),
                                 (0, COPIES, "all"))
                self.assertTrue(record["failures"][0]["expect"].startswith(
                    f"{TWIN_FAILS[self.TWIN]} at "), record["failures"][0])


class HoneyTests(_Measured, unittest.TestCase):
    """HoneyStation and its twin as ``apiaries.json`` keeps what the game
    did with them."""

    CASE, TWIN = "honey_station", "honey_station_twin"

    def test_the_twin_leaves_a_full_hive_full(self):
        """The twin's line, one dust too long, is dark at level 5: every
        frame found the dispenser not triggered, then the hive still at
        level 5 and no honeycomb in the chest."""
        for record in records_of(self.TWIN):
            with self.subTest(frame=frame_of(record)):
                armed, cut, comb = record["failures"][:3]
                self.assertIn("triggered=false", armed["observed"])
                self.assertTrue(cut["expect"].startswith("cut_1 at "), cut)
                self.assertIn("honey_level=5", cut["observed"])
                self.assertTrue(comb["expect"].startswith("comb_1 at "), comb)
                self.assertEqual(comb["observed"], f"holds 0 {stock.HONEYCOMB}")


class TreeTests(_Measured, unittest.TestCase):
    """TreeFarm and its twin as ``timbers.json`` keeps what the game did
    with them."""

    CASE, TWIN = "tree_farm", "tree_farm_twin"

    def test_a_grown_tree_is_judged_on_its_asks_and_a_set_one_on_its_trace(self):
        """``fells`` and ``full`` set their trunks by hand, so their every
        copy must leave one trace; ``grows`` gives the sapling random ticks,
        three times a copy, so its trace may move on a rerun
        (``trace_by_chance``), and the one it left names no tree: three
        growths, each asked of the sapling's cell for 400 ticks until the
        log stands there. 2,720 copies a frame passed, three trees a copy:
        65,280 grown and felled."""
        trees = 0
        for record in records_of(self.CASE):
            name = record["scenario_name"]
            with self.subTest(scenario=name, frame=frame_of(record)):
                case = compiled_cases()[key_of(record)]
                self.assertEqual((pm.trace_by_chance(case), pm.deterministic_required(case)),
                                 (name == "grows", name != "grows"))
                grown = [detail for _, op, detail
                         in document("timbers")["traces"][record["trace"]]["events"]
                         if op == "random_tick"]
                self.assertEqual(len(grown), 3 if name == "grows" else 0)
                for detail in grown:
                    self.assertEqual((detail["from"], detail["ticks"], detail["until"]),
                                     (detail["to"], 400,
                                      {"at": detail["to"], "block": "minecraft:birch_log"}))
                trees += len(grown) * record["held"]
        self.assertEqual(trees, 65280)

    def test_the_twin_never_puts_an_arm_out(self):
        """The twin's receiver faces the sapling, so no trunk is heard: the
        first two failures of every frame are the base piston and the lowest
        ram's, each still in."""
        for record in records_of(self.TWIN):
            with self.subTest(frame=frame_of(record)):
                for failure, piston in zip(record["failures"], ("piston", "sticky_piston")):
                    self.assertTrue(failure["observed"].startswith(
                        f"minecraft:{piston}[extended=false"), failure)


class ProofTests(unittest.TestCase):
    """The two samples placed, under the shipped tables."""

    #: The floor block under each rule's local ``(0, 0, 0)``: interior sites
    #: of both in every frame, a whole region apart; and a site where both
    #: are seamed in every frame, at residues no verdict ran at.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))
    SEAMED = (8, FLOOR, -2)

    def test_each_is_run_at_an_interior_site_and_static_at_a_seamed_one(self):
        """Each sample, placed in each of the eight frames at either
        interior site, is ``run`` in 26.4.1, no stage and no shell; at
        :attr:`SEAMED` it is ``static`` for its site."""
        for rule in (HoneyStation(), TreeFarm()):
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(rule), frame=(facing, mirrored)):
                    for at in self.SITES:
                        placed = placed_at(rule, at, facing, mirrored)
                        self.assertTrue(sc.hash_class(*_box(placed)).interior)
                        found = shipped_proof(placed, facing, mirrored)
                        self.assertEqual((found.level, found.game, found.reason,
                                          found.staged, found.shell),
                                         ("run", GAME, "", (), False), str(found))
                    placed = placed_at(rule, self.SEAMED, facing, mirrored)
                    self.assertFalse(sc.hash_class(*_box(placed)).interior)
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertEqual((found.level, found.reason), ("static", "site"),
                                     str(found))

    def test_a_casing_the_game_did_not_run_is_no_verdicts(self):
        """Either rule on andesite, and a station of two pairs of shears, is
        pinned by no verdict and proved by nothing: one member of a casing
        class opens none."""
        for other in (HoneyStation(casing="minecraft:andesite"), HoneyStation(shears=2),
                      TreeFarm(casing="minecraft:andesite")):
            circuit = other.circuit()
            self.assertEqual(sc.verdicts(circuit.layout_digest()), ())
            self.assertNotIn(circuit.class_digest(), proven.CLASSES)
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(other), frame=(facing, mirrored)):
                    placed = placed_at(other, self.SITES[0], facing, mirrored)
                    self.assertEqual(shipped_proof(placed, facing, mirrored).level, "static")


class SliceTests(unittest.TestCase):
    """The parts ``tests/test_motion_rigs.py``'s ``SLICE_MET`` says the
    group meets in the game, held to what the families ran."""

    def test_the_hive_and_the_sapling_stand_in_the_circuits_that_passed(self):
        """``SLICE_MET`` names HoneyStation under ``hive`` and TreeFarm
        under ``sapling``, and each one's passing case, in all eight frames,
        holds exactly one of that part."""
        for kind, rule, case_id in (("hive", "HoneyStation", "honey_station"),
                                    ("sapling", "TreeFarm", "tree_farm")):
            with self.subTest(part=kind):
                self.assertIn(rule, SLICE_MET[kind])
                found = records_of(case_id)
                self.assertEqual({frame_of(record) for record in found}, set(FRAMES))
                self.assertEqual({record["verdict"] for record in found}, {"pass"})
                self.assertEqual([part.kind for part in circuits()[case_id].parts
                                  ].count(kind), 1)


class PlayTests(unittest.TestCase):
    """What the fifteenth group's runs taught the shipped play table: a
    beehive's ``honey_level``. The casing classes, the tilings and the
    staged pins they left alone."""

    def test_the_play_table_holds_twenty_three_entries_the_beehive_new(self):
        """``proven.PLAYED`` holds the twenty-two entries group 14 left and a
        twenty-third, the beehive's ``honey_level`` and nothing else of it,
        which every passing station record played and ``group3.PLAYED_LATER``
        names; each record played :data:`PLAYS`' and the rest of that the table
        already held; and no record of a family before the group played a
        beehive. The later track's group 17 added a twenty-fourth after it, the
        red bed's ``occupied``, which this pin sets aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:red_bed"}), 23)
        self.assertEqual(proven.PLAYED[HIVE], frozenset({"honey_level"}))
        self.assertIn(HIVE, group3.PLAYED_LATER)
        self.assertNotIn(HIVE, group3.PLAYED_BEFORE)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        for _, record in records():
            with self.subTest(case=key_of(record)):
                wanted = PLAYS.get((record["rule"], record["scenario_name"]))
                self.assertEqual(record["played"], wanted)
                for block, names in (wanted or {}).items():
                    self.assertLessEqual(set(names), proven.PLAYED[block], block)
        for family in sorted(probe_tests.FAMILIES_BEFORE_GROUP15):
            for record in probe_tests.shipped(f"{family}.json")["cases"]:
                self.assertNotIn(HIVE, record["played"] or {}, (family, record["rule"]))

    def test_the_classes_tilings_and_stages_stand_as_they_were(self):
        """``proven.CLASSES`` holds the two casing classes phase 3 opened,
        ``proven.TILINGS`` the twenty-six tilings and ``proven.STAGED`` the two
        pins group 14 left, none of them the group's: each rule ran in one
        casing, at one size, with no stage. The later track's group 16 staged a
        third pin after them, the mob tower's, its group 17 added a
        twenty-seventh tiling, the portal gold farm's, and its group 18 a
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
        staged = set(proven.STAGED) - set(vendored_by(probe_tests.GROUP16_FAMILIES))
        self.assertEqual((len(staged), set(proven.STAGED) & pins), (2, set()))
        self.assertEqual({circuit.tiles for circuit in circuits().values()}, {None})


class EarlierTests(unittest.TestCase):
    """The forty-seven families vendored before the group, as they stood."""

    def test_the_forty_seven_families_before_stand_as_they_were(self):
        """The forty-seven families named before the group are the committed
        families but the group's two, the later track's group 16's two, its
        group 17's two and its group 18's one, each fixture there and naming
        26.4.1; their verdicts are the 2,012 over 493 the table held after
        group 14, each group's families adding what its own pins count, no
        layout of theirs pinned by a family of the group; and each family's
        fixture records exactly the verdicts the table holds of it."""
        before = probe_tests.FAMILIES_BEFORE_GROUP15
        self.assertEqual(len(before), 47)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP16_FAMILIES)
                         - set(probe_tests.GROUP17_FAMILIES)
                         - set(probe_tests.GROUP18_FAMILIES))
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        for pin, found in proven.VERDICTS.items():
            names = {verdict.family for verdict in found}
            self.assertTrue(names <= before or names <= set(FAMILIES)
                            or names <= set(probe_tests.GROUP16_FAMILIES)
                            or names <= set(probe_tests.GROUP17_FAMILIES)
                            or names <= set(probe_tests.GROUP18_FAMILIES), pin)
        for n in range(1, 15):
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


AIR, LOG = "minecraft:air", "minecraft:birch_log"
FULL = "minecraft:beehive[facing=south,honey_level=5]"
SAPLING = "minecraft:birch_sapling[stage=0]"

#: The grove's seeded run, as the steward's G-3 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.GROVE_VENDOR.split("/"))

#: The machines, as the grove's world writes them, in the order the run
#: read them.
SEEDED_LABELS = ("station", "farm")

#: Each read of the run, in order: ``first``; the station's two cuts; the
#: farm's two birches felled; and ``last``.
SEEDED_READS = ("first", "station_cut_1", "station_cut_2", "farm_felled_1",
                "farm_felled_2", "last")

#: The honeycomb the station's chest held at each read: three a cut.
SEEDED_COMB = dict(zip(SEEDED_READS, (0, 3, 6, 6, 6, 6)))

#: How many of each kind the run asked: at each cut a count at the chest,
#: the hopper and the dispenser, and four states; at the first birch 27
#: states and at the second 32 -- five logs for each birch felled so far, the
#: sapling's cell and the six over it air, six rams, seven pistons, the
#: receiver and the bank's line.
SEEDED_ASKED = {"counts": 6, "expects": 67}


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


class SeededGroveTests(unittest.TestCase):
    """The grove's seeded run the game made, judged again. The world
    ``bm.grove_world`` makes -- a copy of the 26.4.1 fixture, padded, into
    which ``Builder.machine`` wrote the honey station and the tree farm, each
    at ``run`` -- seeded into the game's test server by the command
    ``--make-grove`` printed and worked in place: the hive placed at level 5
    twice, 3 and then 6 honeycomb counted, and two birches grown and read
    felled into the rack. The result, less its timings, is
    ``fixtures/machines/seeded/grove.json``.

    A second vendoring writes other bytes: a birch is 5 to 7 logs tall, its
    leaves and what they drop are the level's random, and so is the tick it
    grew at. So nothing here compares the file, or a read of the farm's
    ``grows`` cells, with what one run gave: the run is held to what its
    command asked (``bm.seeded_faults``) and to what every run gives.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.grove_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group15-grove-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        world = os.path.join(cls.directory, "world")
        cls.given = bm.grove_world(world)
        cls.save = MinecraftSave.load(world)
        parser = bm._parser()
        command = bm.grove_command(world, cls.given, bm.grove_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.asked_ = {"counts": bm._holds_at(cls.args.holds_at, cls.names, parser),
                      "expects": bm._expects(cls.args.expect, cls.names, parser)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.GROVE_VENDOR} is not there: the grove's seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-grove DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def faults(self, **more) -> list:
        return bm.seeded_faults(self.result, self.save, self.boxes,
                                **{"dimension": OVERWORLD, "then": self.then,
                                   **self.asked_, **more})

    def shot(self, word: str, label: str) -> dict:
        return self.result["snapshots"][f"{word}_{SEEDED_LABELS.index(label)}"]

    def cells(self, label: str) -> dict:
        return self.given[label]["cells"]

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order, holding what that
        step asked -- the hive placed full twice over the one the world
        stores, the sapling's cell given its random ticks twice and a
        sapling placed between -- and a snapshot of each box at each of the
        six reads. The steps are made with ``hives=`` the station's hive,
        the one cell the world stores a beehive at that the run places one
        over: with none named the place is refused."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(tuple(self.given), SEEDED_LABELS)
        self.assertEqual(self.boxes, bm.grove_boxes(self.given))
        self.assertEqual(self.names, SEEDED_READS)
        hive, sapling = self.cells("station")["hive"], self.cells("farm")["sapling"]
        self.assertEqual(bm.placed_hives(self.save, self.then, dimension=OVERWORLD),
                         ({hive}, []))
        with self.assertRaises(NBTError) as caught:
            bm.seeded_steps(self.boxes, then=self.then, wait=self.args.wait)
        self.assertIn(f"at {hive}: no minecraft:beehive stands there",
                      str(caught.exception))
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait, hives={hive})
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        self.assertEqual([(tuple(event["at"]), event["state"]) for event in events
                          if event["op"] == "place_abs"],
                         [(hive, FULL), (hive, FULL), (sapling, SAPLING)])
        self.assertEqual([(tuple(event["from"]), tuple(event["to"])) for event in events
                          if event["op"] == "random_tick_abs"], [(sapling, sapling)] * 2)
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again, and its question is no empty one. Asked
        otherwise, it finds what the game held: seven honeycomb after the
        second cut, the hive still full after the first, and a second trunk
        in the rack after one birch."""
        self.assertEqual({kind: len(found) for kind, found in self.asked_.items()},
                         SEEDED_ASKED)
        self.assertEqual(self.faults(), [])
        chest, hive = self.cells("station")["chest"], self.cells("station")["hive"]
        second = self.cells("farm")["rack"][1][0]
        for cell, more in (
                (chest, {"counts": [("station_cut_2", chest, stock.HONEYCOMB, 7)]}),
                (hive, {"expects": [("station_cut_1", hive, BlockState.parse(FULL))]}),
                (second, {"expects": [("farm_felled_1", second, BlockState.parse(LOG))]})):
            with self.subTest(cell=cell):
                found = self.faults(**more)
                self.assertEqual(len(found), 1, found)
                self.assertIn(str(cell), found[0])

    def test_no_ask_rests_on_how_tall_a_birch_grew_or_what_leaves_it_left(self):
        """The same run with every leaf gone, and every log over a birch's
        fifth, is judged as it was: what the level's random decides, no ask
        reads. One log fewer in a row every birch fills is found."""
        rack = self.cells("farm")["rack"]
        over = {cell for column in rack for cell in column[5:]}

        def cleared(cells) -> None:
            for word in SEEDED_READS[1:]:
                shot = self.shot(word, "farm")
                shot["palette"] = [*shot["palette"], AIR]
                texts = bm._snapshot_cells(shot)
                shot["cells"] = [
                    len(shot["palette"]) - 1
                    if cell in cells or text.partition("[")[0].endswith("_leaves")
                    else was for (cell, text), was in zip(texts.items(), shot["cells"])]

        cleared(over)
        self.assertEqual(self.faults(), [])
        cleared({rack[0][4]})
        found = self.faults()
        self.assertEqual(len(found), 2, found)
        self.assertTrue(all(str(rack[0][4]) in line for line in found), found)

    def test_the_comb_is_three_a_cut_and_the_shears_stay(self):
        """The chest held 3 honeycomb after the first cut and 6 after the
        second and to the last, and nothing else; the hopper nothing and the
        dispenser its shears at every read; and the station every cell as
        at ``first``: its hive empty, its line dark."""
        cells = self.cells("station")
        first = bm._snapshot_cells(self.shot("first", "station"))
        for word in SEEDED_READS:
            with self.subTest(read=word):
                shot = self.shot(word, "station")
                comb = SEEDED_COMB[word]
                self.assertEqual(_held(shot, cells["chest"]),
                                 {stock.HONEYCOMB: comb} if comb else {})
                self.assertEqual(_held(shot, cells["hopper"]), {})
                self.assertEqual(_held(shot, cells["dispenser"]),
                                 {stock.SHEARS: HoneyStation().shears})
                self.assertEqual(bm._snapshot_cells(shot), first)

    def test_the_farm_stands_as_laid_but_where_its_tree_grows(self):
        """At every read each cell of the farm's box that its rule lets no
        birch grow or be pushed into is as at ``first`` -- every piston in,
        every ram home, the lines dark -- and each that changed holds a
        birch's log or leaf, or is the sapling's, cut."""
        placed = self.given["farm"]["placed"]
        grows, sapling = placed.world_grows(), self.cells("farm")["sapling"]
        first = bm._snapshot_cells(self.shot("first", "farm"))
        for word in SEEDED_READS[1:]:
            with self.subTest(read=word):
                found = bm._snapshot_cells(self.shot(word, "farm"))
                self.assertEqual(set(found), set(first))
                moved = {cell: text.partition("[")[0] for cell, text in found.items()
                         if text != first[cell]}
                if not word.startswith("farm_") and word != "last":
                    self.assertEqual(moved, {})
                    continue
                self.assertEqual(moved.pop(sapling), AIR)
                for cell, name in moved.items():
                    self.assertIn(name, grows.get(cell, ()), cell)

    def test_the_world_holds_both_at_run(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables: each machine at ``run`` in 26.4.1 at an interior
        class, each its catalog sample."""
        self.assertEqual({label: (machine["result"].proof.level,
                                  machine["result"].proof.game)
                          for label, machine in self.given.items()},
                         dict.fromkeys(SEEDED_LABELS, ("run", GAME)))
        self.assertEqual({label: machine["rule"] for label, machine in self.given.items()},
                         {"station": HoneyStation(), "farm": TreeFarm()})
        for label, machine in self.given.items():
            self.assertIsNotNone(machine["site"], label)

    def test_the_first_read_is_what_the_writer_stored(self):
        """Before any step, the game held every box it read as the writer
        stored it: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none; and neither box held an entity then or at the last
        read."""
        for label in SEEDED_LABELS:
            written = self.given[label]["placed"].world_cells()
            with self.subTest(machine=label):
                for cell, text in bm._snapshot_cells(self.shot("first", label)).items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    self.assertEqual(
                        text, state_text(written.get(cell, BlockState.parse(AIR))), cell)
        reads = [event["entities"] for event in self.result["events"]
                 if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(SEEDED_READS) * len(self.boxes))
        self.assertEqual(reads[:2] + reads[-2:], [[]] * 4)


if __name__ == "__main__":
    unittest.main()
