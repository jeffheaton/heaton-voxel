"""What the game did with the later track's eleventh group, unload, store,
and the bomber, as the probe vendored it: UnloadStation (``--family
unloads``), StorageHall (``--family stores``) and Bomber (``--family
bombers``), in all eight frames, and the seeded run of two stations and two
halls written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/`` (the
steward's G-3): ``unloads.json``, the station at 1, 2, 3 and 12 units and
its twin at 1; ``stores.json``, the hall of 1, 2 and 3 of the sorter's
sample kinds and its twin at 1; and ``bombers.json``, the bomber at
distances 2, 3 and 4 and its twin at 3, every bomber case its shelled
layout. Every record is judged again from its own trace, against the case
the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``.
Nothing here starts the game; the fixtures and ``proven.py`` are read,
never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench -- the station not positional, 10 copies at
  ten interior classes; the hall and the bomber positional, 2,720 copies
  at every class and sixteen seamed residues -- every rule passing in every
  frame, every copy holding, its wake changing nothing, one trace; every
  twin failing, no copy holding; the entities each copy kept and the sweep
  found; what each played; the shipped table holding the group's 104
  verdicts over 13 layouts, 1,836 over 471 in all.
* ``UnloadTests``: the station's ticks as the game gave them, which its
  ``arithmetic()`` is; the twin's emptied cart left at the far stop.
* ``StoreTests``: the hall's overflow chest filled and the cart home at the
  ticks the game gave, under the rule's bound; the twin's lock never
  lifting.
* ``BomberTests``: the charge primed at the far dock and the engine home at
  ``4 + 10 d``; the twin carrying its charge out and home unprimed.
* ``SweepTests``: the signal fixture holding the TNT's sweep, last.
* ``TilingTests``: the station's tiling at counts 1, 2, 3 and 12, the
  hall's **one** tiling at 1, 2 and 3 with its three fillings, the bomber's
  at 1, 2 and 3 (distances 2, 3 and 4); twenty-three tilings over the
  families named up to the group; the tiling keys every record carries.
* ``TiledTests``: a station of 6, a hall of 5 kinds and a bomber at
  distance 7, which no run made, ``tiled`` under the shipped tables in all
  eight frames at an interior site, the bomber through its shelled subject.
* ``PlayTests``: the play table still at twenty-two entries before the beehive
  the later track's group 15 taught it.
* ``EarlierTests``: the thirty-seven families vendored before the group
  standing as they were in the shipped table.
* ``SeededCargoTests``: ``fixtures/machines/seeded/cargo.json``, the seeded
  run of G-4, judged again over the world ``bm.cargo_world`` makes now.
"""

from __future__ import annotations

import functools
import importlib
import json
import math
import os
import shlex
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from fixtures import redstone_cases
from heaton_voxel.craft.build.machines import catalog, proven, stock
from heaton_voxel.craft.build.machines import proof as machine_proof
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.bomber import Bomber
from heaton_voxel.craft.build.machines.itemways import ItemSorter
from heaton_voxel.craft.build.machines.scenario import (FRAMES, Discard, Expect, Holds,
                                                        Present, Snapshot, Still, Use)
from heaton_voxel.craft.build.machines.storage import StorageHall
from heaton_voxel.craft.build.machines.unload import UnloadStation
from heaton_voxel.craft.contents import Occupant
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group10_runs.py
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
shipped_proof = group3.shipped_proof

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

#: The eleventh group's three rules, by the family each is vendored in.
GROUP11 = {"UnloadStation": "unloads", "StorageHall": "stores", "Bomber": "bombers"}

#: The three families, and how many records each holds, one a case's
#: scenario a frame: the station's ``unload`` at 1, 2, 3 and 12 units and
#: its twin's at 1, five in eight frames; the hall's ``store`` at 1, 2 and 3
#: kinds and its twin's at 1, four in eight frames; the bomber's ``sortie``
#: at distances 2, 3 and 4 and its twin's at 3, four in eight frames.
FAMILIES = {"unloads": 40, "stores": 32, "bombers": 32}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame: five for the station, four for the hall, four for the
#: bomber, each scenario a case of its own.
LAYOUTS, VERDICTS = 5 + 4 + 4, 8 * (5 + 4 + 4)

#: The shipped table's size before the group -- group 10's -- and after it.
BEFORE, AFTER = (1732, 458), (1836, 471)

#: How many tilings the shipped table holds after the group: the twenty
#: before it, the station's, the hall's and the bomber's.
TILINGS = 23

#: The station holds no dust and no piston, so every case of it ran one
#: copy an execution at an interior class the probe drew, two launches of
#: five repeats.
COPIES = pm.LAUNCHES * pm.REPEATS

#: The hall holds the sorter's dust and the bomber its engine's pistons, so
#: every copy of either stood at every hash class and sixteen seamed
#: residues, an execution of 272, two launches of five repeats.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: Whether each family's layouts are positional.
POSITIONAL = {"unloads": False, "stores": True, "bombers": True}

#: The interior classes the probe stood the station's copies at, one an
#: execution, the ten it draws for every family that is not positional, as
#: ``tests/test_group10_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: the station's at one unit, the hall's at one kind, the
#: bomber's at distance 3.
TWINS = {"unload_station_1_twin", "storage_hall_1_twin", "bomber_3_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: What the station and the hall carry, what the bomber primes, what labels
#: a hall's bays, as ``contents`` and the game name them.
CART = Occupant.minecart("chest").kind
FRAME = "minecraft:item_frame"
TNT = "minecraft:tnt"
LEVER = "minecraft:lever"
AIR = "minecraft:air"
STONE = "minecraft:stone"

#: The station's counts the game ran, the hall's numbers of kinds, the
#: bomber's distances.
STATION_UNITS = (1, 2, 3, 12)
HALL_KINDS = (1, 2, 3)
DISTANCES = (2, 3, 4)

#: The station's ticks, as G-3 vendored them in every copy of every frame,
#: each from the press before it: ``(arrived, all_in_chest, home,
#: away_empty, home_empty)``. Written out here, never read from the code:
#: DESIGN.md 4.1 has them measured by S6's development run, and the game
#: gave each again; ``all_in_chest`` is ``arrived + 216`` at every count.
STATION_TICKS = {1: (19, 235, 268, 24, 24), 2: (31, 247, 291, 35, 35),
                 3: (44, 260, 317, 48, 48), 12: (156, 372, 541, 160, 160)}

#: The twin's at 1 unit: the load in the chest as the rule's, the box still
#: at 241 with its emptied cart left at the far stop -- the late repeater
#: turned round, the detector never fires -- and its empty trip out 20
#: ticks after the press that sends nothing, its cart away already, and
#: home 24 after the far button.
TWIN_STATION_TICKS = (19, 235, 241, 20, 24)

#: The hall's ticks at each number of kinds, as G-3 vendored them in every
#: copy of every frame: ``(overflow, home)``, the overflow chest's last
#: stray ``259 + 7 n`` ticks after the press and the cart home at 292 at
#: every count. Written out here, never read from the code.
HALL_TICKS = {1: (266, 292), 2: (273, 292), 3: (280, 292)}

#: The hall's bound at one kind, which its twin's ``Still`` ran out at and
#: its ``torch_dark`` read one tick after.
HALL_BOUND_1 = 366

#: The bomber's ticks at each distance: ``(primed, out_1, back_1)``, the
#: charge counted primed under the landing 4 ticks into its window, the
#: engine still 10 ticks after the discard, and home ``4 + 10 d`` after the
#: recall lever, FlyingMachine's leg.
BOMBER_TICKS = {2: (4, 10, 24), 3: (4, 10, 34), 4: (4, 10, 44)}

#: What each passing record played, by family; a twin's names nothing.
PLAYED = {"unloads": {}, "stores": {}, "bombers": {LEVER: ["powered"]}}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the eleventh group's three rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP11:
            continue
        found[entry.rule] = tuple(
            (sample, case_id, circuit, scenarios, expect)
            for sample in catalog.samples(entry)
            for case_id, circuit, scenarios, expect in sample.cases())
    return found


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the three."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def circuits() -> dict:
    """``{case id: unplaced circuit}`` for every case of the three, the
    bomber's its shelled one."""
    return {case_id: circuit for made in cases_by_rule().values()
            for _, case_id, circuit, _, _ in made}


@functools.lru_cache(maxsize=None)
def samples() -> dict:
    """``{case id: the sample that makes it}``."""
    return {case_id: sample for made in cases_by_rule().values()
            for sample, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` of one of the group's own three
    families as the file holds it, parsed once a process from the bytes
    ``probe_tests.committed`` holds: a test reads it and changes nothing."""
    if family not in FAMILIES:
        raise KeyError(f"{family} is no family of the eleventh group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str, scenario: str | None = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named,
    in the fixture's order."""
    family = GROUP11[owner()[case_id]]
    return [record for record in raw(family) if record["rule"] == case_id
            and scenario in (None, record["scenario_name"])]


def judged(family: str, record: dict):
    """``record``'s judgment from its own trace, made once a process."""
    return vendored_judgment(family, record["rule"], record["facing"],
                             record["mirrored"], record["scenario_name"]).traced()


def compiled_of(record: dict):
    """The case the code compiles now for ``record``."""
    return compiled_cases()[(record["rule"], record["facing"], record["mirrored"],
                             record["scenario_name"])]


def frame_of(record: dict) -> tuple:
    return (record["facing"], record["mirrored"])


def failures(record: dict) -> list:
    """The failures of ``record``'s one outcome, judged again from its
    trace, ``[(step, cell, asked, found, kind), ...]``."""
    family = GROUP11[owner()[record["rule"]]]
    (outcome,) = judged(family, record).outcomes
    return [(f.step, f.cell, f.asked, f.found, f.kind) for f in outcome.failures]


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


def station_measures(ticks: tuple) -> dict:
    """The measures a station record keeps, written out from ``(arrived,
    all_in_chest, home, away_empty, home_empty)``: every other named step at
    0 -- each read at once -- and the three reads after the ``Still`` one
    tick past it."""
    arrived, all_in_chest, home, away_empty, home_empty = ticks
    return {"waiting": 0, "arrived": arrived, "all_in_chest": all_in_chest,
            "home": home, "home_again": 0, "only_home": 0, "torch_dark": home + 1,
            "stop_dark": home + 1, "hopper_open": home + 1, "away_empty": away_empty,
            "at_away_empty": 0, "stays": 0, "home_empty": home_empty,
            "at_home_empty": 0}


def hall_measures(n: int) -> dict:
    """The measures a hall record keeps: :data:`HALL_TICKS`' two, the cart
    read home at once, U dark the tick after."""
    overflow, home = HALL_TICKS[n]
    return {"overflow": overflow, "home": home, "home_again": 0, "torch_dark": home + 1}


def bomber_measures(d: int) -> dict:
    """The measures a bomber record keeps: :data:`BOMBER_TICKS`' three,
    none in flight and only one primed read at once, the charge's cell read
    spent the tick after the engine is home."""
    primed, out, back = BOMBER_TICKS[d]
    return {"in_flight": 0, "primed": primed, "only_one": 0, "out_1": out,
            "back_1": back, "spent": back + 1}


def subject_proof(placed, facing: str, mirrored: bool):
    """``proof_of`` over the shipped tables, as ``Builder.machine`` asks
    it: of :func:`~machine_proof.proof_subject`'s subject -- the circuit
    itself, or the shelled form of one that spends a charge -- at that
    subject's site, with its ``shell``."""
    subject, shell = machine_proof.proof_subject(placed)
    low, high = subject.box(volume=False)
    return machine_proof.proof_of(
        subject.layout_digest(), facing=facing, mirrored=mirrored,
        placed=subject.placed_digest(), reference=low,
        size=tuple(top - bottom + 1 for bottom, top in zip(low, high)),
        world_version=DATA_VERSION, class_digest=subject.class_digest(),
        placed_class=subject.placed_class_digest(), tiling=subject.tiling_digest(),
        placed_tiling=subject.placed_tiling_digest(),
        tiles=(subject.tiles.count, machine_proof.unit_fillings(subject)), shell=shell)


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every
    case recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id and its one scenario, in all eight frames --
        each record pinned to the unturned circuit it was compiled from, the
        bomber's its shelled one: the station's not positional, ten copies
        at the ten interior classes of :data:`CLASSES` and no seamed
        residue; the hall's and the bomber's positional, at every class and
        sixteen seamed residues, 2,720 copies."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP11[rule]].add((case_id, facing, mirrored,
                                                   scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP11))
        self.assertEqual(set(owner()), (
            {f"unload_station_{n}" for n in STATION_UNITS}
            | {f"storage_hall_{n}" for n in HALL_KINDS}
            | {f"bomber_{d}" for d in DISTANCES} | TWINS))
        self.assertEqual(len(owner()), LAYOUTS)
        self.assertEqual(len(set(pins.values())), LAYOUTS)
        names = {"unloads": "unload", "stores": "store", "bombers": "sortie"}
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                self.assertEqual({r["scenario_name"] for r in raw(family)},
                                 {names[family]})
                positional = POSITIONAL[family]
                for record in raw(family):
                    case = compiled_of(record)
                    self.assertEqual(
                        (record["pin"], record["placed"], record["positional"],
                         case.positional, case.family),
                        (pins[record["rule"]], case.placed, positional, positional,
                         family), record["rule"])
                    if positional:
                        self.assertEqual(
                            (record["runs"]["copies"], record["classes"],
                             len(record["seams"])),
                            (POSITIONAL_COPIES, "all", pm.SEAMS), record["rule"])
                    else:
                        self.assertEqual(
                            (record["runs"], record["classes"], record["seams"]),
                            ({"copies": COPIES, "launches": pm.LAUNCHES,
                              "repeats": pm.REPEATS}, CLASSES, []), record["rule"])
        # Every bomber case is its sample's shelled bench, the twin its
        # rule's shell round the twin.
        for d in DISTANCES:
            self.assertEqual(circuits()[f"bomber_{d}"].layout_digest(),
                             Bomber(d).bench().layout_digest())
        self.assertEqual(circuits()["bomber_3_twin"].layout_digest(),
                         Bomber(3).twin_bench().layout_digest())

    def test_every_record_ran_in_26_4_with_the_shipped_bench(self):
        """Each fixture names 26.4 at DataVersion 5136, the shipped table's
        game, its bench the frozen driver's digest and protocol 2; and every
        record, read through ``scenario.read_cases``, names 26.4."""
        for family in FAMILIES:
            with self.subTest(family=family):
                data = document(family)
                self.assertEqual(
                    (data["family"], data["game"], data["data_version"], data["bench"],
                     data["protocol"]),
                    (family, GAME, DATA_VERSION, proven.BENCH, 2))
                self.assertTrue(proven.BENCH.startswith("65a6f7373fb8"))
                records = sc.read_cases(os.path.join(MACHINES, f"{family}.json"))
                self.assertEqual(len(records), FAMILIES[family])
                self.assertEqual({record.game for record in records}, {GAME})
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), (GAME, DATA_VERSION))

    def test_every_rule_passes_in_every_frame_and_every_twin_fails(self):
        """Every case a rule is expected to pass passed in each of the eight
        frames, every copy holding, its wake changing nothing, one trace;
        and every twin's failed, no copy holding, its wake changing nothing,
        one trace. No trace is chance; the bomber's, whose engine is
        pistons, is required to be one. Its verdicts, read off the fixture
        and the shipped table alike, are one a frame in ``FRAMES`` order,
        each run in 26.4 at DataVersion 5136, two launches of five repeats:
        the station's not positional, at every class; the hall's and the
        bomber's positional, at every class and sixteen residues."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP11[rule]
            positional = POSITIONAL[family]
            copies = POSITIONAL_COPIES if positional else COPIES
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8 * len(scenarios))
                    for record in found:
                        held = copies if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"], record["build_changes"] or {}),
                            (expect, held, 0, True, {}))
                        case = compiled_of(record)
                        self.assertFalse(pm.trace_by_chance(case))
                        self.assertEqual(pm.deterministic_required(case),
                                         family == "bombers")
                        self.assertIsNotNone(record["trace"])
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, copies, held, True, 0))
                        self.assertEqual(len(judgment.digests), 1)
                    pin = circuit.layout_digest()
                    for verdicts in (table[pin], proven.VERDICTS[pin]):
                        self.assertEqual([(v.facing, v.mirrored) for v in verdicts],
                                         list(FRAMES))
                        for verdict in verdicts:
                            self.assertEqual(
                                (verdict.rule, verdict.family, verdict.outcome,
                                 verdict.scenarios, verdict.game, verdict.data_version,
                                 verdict.launches, verdict.repeats, verdict.positional,
                                 verdict.classes, len(verdict.seams)),
                                (case_id, family, expect,
                                 tuple(sorted(s.name for s in scenarios)), GAME,
                                 DATA_VERSION, pm.LAUNCHES, pm.REPEATS, positional,
                                 proven.ALL_CLASSES, pm.SEAMS if positional else 0))
        self.assertEqual(set(twins), TWINS)

    def test_every_copy_kept_its_entities_and_the_sweep_found_them_all(self):
        """Every record planned its entities -- the bomber's its charge too,
        explosive -- and its sweep found, alive in its claim at the end, the
        entities its layout holds, one a copy each: the station's chest
        cart; the hall's cart and an item frame a bay; the bomber nothing,
        its one primed charge discarded inside its shell; nothing fresh,
        nothing alive after it, no containment finding, the fuse guard
        never tripped."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    plan = {"entities": True}
                    if family == "bombers":
                        plan["explosive"] = True
                        keyed = {}
                    elif family == "stores":
                        n = len(samples()[record["rule"]].kinds)
                        keyed = {CART: POSITIONAL_COPIES, FRAME: POSITIONAL_COPIES * n}
                    else:
                        keyed = {CART: COPIES}
                    self.assertEqual(record["plan"], plan)
                    self.assertEqual(record["containment"], {
                        "swept": {"alive": 0, "fresh": {}, "keyed": keyed}, "trips": []})

    def test_each_passing_record_played_what_its_rule_plays(self):
        """Each passing record names what its copies showed played, as
        :data:`PLAYED` writes it out -- the station and the hall nothing,
        the bomber its levers' ``powered`` -- and changed nothing of the
        build, in its trace judged again as well; a twin's names neither,
        as ``null``."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    if record["verdict"] == "fail":
                        self.assertEqual((record["played"], record["build_changes"]),
                                         (None, None))
                        continue
                    want = PLAYED[family]
                    self.assertEqual((record["played"], record["build_changes"]),
                                     (want, {}))
                    judgment = judged(family, record)
                    self.assertEqual((judgment.played, judgment.build_changes), (want, {}))

    def test_the_shipped_table_holds_the_groups_104_verdicts_over_13_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its thirteen layouts -- each a case of the three families' and
        pinned by one family alone -- and the 1,732 over 458 before them,
        counted over the families named before the group: 1,836 verdicts
        over 471 layouts over the families named up to it, and twenty-three
        tilings; the casing classes as phase 3 left them."""
        pins = {circuit.layout_digest() for made in cases_by_rule().values()
                for _, _, circuit, _, _ in made}
        self.assertEqual(len(pins), LAYOUTS)
        self.assertEqual(sum(len(proven.VERDICTS[pin]) for pin in pins), VERDICTS)
        self.assertEqual({verdict.family for pin in pins for verdict in proven.VERDICTS[pin]},
                         set(FAMILIES))
        for pin in pins:
            self.assertEqual(len({verdict.family for verdict in proven.VERDICTS[pin]}), 1)
        by_family = {family: (sum(len(proven.VERDICTS[pin]) for pin in pins
                                  if proven.VERDICTS[pin][0].family == family),
                              len([pin for pin in pins
                                   if proven.VERDICTS[pin][0].family == family]))
                     for family in FAMILIES}
        self.assertEqual(by_family, {"unloads": (40, 5), "stores": (32, 4),
                                     "bombers": (32, 4)})
        before = probe_tests.FAMILIES_BEFORE_GROUP11
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP10, BEFORE)
        self.assertEqual(probe_tests.GROUP11_FAMILIES, by_family)
        self.assertEqual(probe_tests.GROUP11_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.AFTER_GROUP11,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP11, AFTER)
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))
        # Counted over the families named up to the group, so a family a
        # later group vendors moves nothing here; and the whole table as it
        # stands.
        named = before | set(FAMILIES)
        upto = {pin: found for pin, found in proven.VERDICTS.items()
                if {verdict.family for verdict in found} <= named}
        self.assertEqual((sum(len(found) for found in upto.values()), len(upto)), AFTER)
        self.assertEqual(len([tiling for tiling in proven.TILINGS.values()
                              if families_of(tiling) <= named]), TILINGS)
        self.assertEqual((sum(len(found) for found in proven.VERDICTS.values()),
                          len(proven.VERDICTS)),
                         (probe_tests.SHIPPED_VERDICTS, probe_tests.SHIPPED_LAYOUTS))
        # The casing classes open among them: the two phase 3 opened, and
        # none of this group's, counted over the same families.
        self.assertEqual(len([found for found in proven.CLASSES.values()
                              if {verdict.family for member in found.members
                                  for verdict in proven.VERDICTS[member]} <= named]), 2)


class UnloadTests(unittest.TestCase):
    """UnloadStation and its twin as ``unloads.json`` keeps what the game
    did with them."""

    def test_the_samples_are_1_2_3_and_12_units_on_stone_and_13_is_refused(self):
        """The samples are the station at :attr:`UnloadStation.UNITS`, 1, 2,
        3 and 12, on stone, its cart loaded with the sample's 16, 8 and 3,
        and the twin at 1; a station of 13 units is refused, naming its
        limit."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "UnloadStation"}
        self.assertEqual(sorted(found), sorted([f"unload_station_{n}" for n in STATION_UNITS]
                                               + ["unload_station_1_twin"]))
        self.assertEqual((UnloadStation.UNITS, UnloadStation.MOST,
                          UnloadStation.TWIN_COUNT), (STATION_UNITS, 12, 1))
        self.assertEqual([(stack.item, stack.count) for stack in UnloadStation.SAMPLE],
                         [(stock.SORTED_FIRST, 16), (stock.SORTED_SECOND, 8),
                          (stock.SORTED_THIRD, 3)])
        for case_id, sample in found.items():
            self.assertEqual(sample.casing.name, STONE, case_id)
        with self.assertRaises(NBTError) as raised:
            UnloadStation(13)
        self.assertIn("12", str(raised.exception))

    def test_every_station_unloads_and_comes_home_at_the_ticks_the_game_gave(self):
        """Every ``unload`` record at 1, 2, 3 and 12 units, in all eight
        frames, held in all 10 copies with one trace: its measures those of
        :data:`STATION_TICKS`, the same in every frame, each named read at
        once and U dark, the far stop unpowered and H enabled the tick
        after the cart was home; the load in the chest 216 ticks after the
        cart arrived at every count, 8 ticks an item. The rule's
        ``arithmetic()`` is that table, and its ``bound`` past every
        ``home``. Judged again from its trace, its measures are the
        record's."""
        table = UnloadStation.arithmetic()
        self.assertEqual(set(table), set(STATION_UNITS))
        for n in STATION_UNITS:
            arrived, all_in_chest, home, away_empty, home_empty = STATION_TICKS[n]
            self.assertEqual(dict(table[n]), {
                "arrived": arrived, "all_in_chest": all_in_chest, "home": home,
                "away_empty": away_empty, "home_empty": home_empty})
            self.assertEqual(all_in_chest - arrived, 216)
            rule = samples()[f"unload_station_{n}"]
            self.assertLess(home, rule.bound())
            wanted = station_measures(STATION_TICKS[n])
            for record in records_of(f"unload_station_{n}"):
                with self.subTest(units=n, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(judged("unloads", record).measures, wanted)

    def test_the_twin_leaves_its_emptied_cart_at_the_far_stop(self):
        """The twin, its late repeater turned round, failed in each of the
        eight frames with no copy holding and one trace: in every frame the
        same two failures -- no cart resting at home at ``home_again``, its
        key the frame's, and the cart found from two cells past home to the
        far end at ``only_home`` -- its load in the chest as the rule's and
        its box still at 241 ticks, the detector never firing."""
        twin = samples()["unload_station_1_twin"]
        self.assertEqual(twin.count, 1)
        for record in records_of("unload_station_1_twin"):
            with self.subTest(frame=frame_of(record)):
                case = compiled_of(record)
                keys = {step.name: step.where["key"] for step in case.scenario.steps
                        if isinstance(step, Present) and step.where}
                found = failures(record)
                self.assertEqual([(step, cell, seen, kind) for step, cell, _, seen, kind
                                  in found], [
                    ("home_again", UnloadStation.HOME, "0 found", "assertion"),
                    ("only_home", (3, 0, 0), f"1 found: 1 {CART}", "assertion")])
                (_, _, asked, _, _), (_, _, other, _, _) = found
                self.assertTrue(asked.startswith(f"1 {CART} where "), asked)
                self.assertIn(keys["home_again"], asked)
                self.assertTrue(other.startswith(f"0 {CART} in the box"), other)
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["measures"]),
                                 ("fail", 0, True, station_measures(TWIN_STATION_TICKS)))


class StoreTests(unittest.TestCase):
    """StorageHall and its twin as ``stores.json`` keeps what the game did
    with them."""

    def test_the_samples_are_1_2_and_3_of_the_sorters_kinds_on_stone(self):
        """The samples are the hall of the first 1, 2 and 3 of
        ``ItemSorter.SAMPLE`` on stone, every one's cart loaded with the
        fixed :attr:`StorageHall.LOAD` -- 16, 8 and 3 of the sorter's kinds
        and 3 strays -- and the twin at one kind."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "StorageHall"}
        self.assertEqual(sorted(found), sorted([f"storage_hall_{n}" for n in HALL_KINDS]
                                               + ["storage_hall_1_twin"]))
        self.assertEqual((StorageHall.KINDS, StorageHall.TWIN_COUNT), (HALL_KINDS, 1))
        for case_id, sample in found.items():
            n = int(case_id.split("_")[2])
            self.assertEqual((sample.kinds, sample.casing.name),
                             (ItemSorter.SAMPLE[:n], STONE), case_id)
        self.assertEqual([(stack.item, stack.count) for stack in StorageHall.LOAD],
                         [(stock.SORTED_FIRST, 16), (stock.SORTED_SECOND, 8),
                          (stock.SORTED_THIRD, 3), (stock.STRAY, 3)])

    def test_every_hall_sorts_its_load_and_its_cart_comes_home(self):
        """Every ``store`` record at 1, 2 and 3 kinds, in all eight frames,
        held in all 2,720 copies with one trace: its measures those of
        :data:`HALL_TICKS`, the overflow chest's last stray ``259 + 7 n``
        ticks after the press, the cart home at 292 at every count and U
        dark the tick after; each under the rule's bound. Judged again from
        its trace, its measures are the record's."""
        for n in HALL_KINDS:
            overflow, home = HALL_TICKS[n]
            self.assertEqual(overflow, 259 + 7 * n)
            rule = samples()[f"storage_hall_{n}"]
            self.assertLess(max(overflow, home), rule.bound())
            wanted = hall_measures(n)
            for record in records_of(f"storage_hall_{n}"):
                with self.subTest(kinds=n, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(judged("stores", record).measures, wanted)
        self.assertEqual(samples()["storage_hall_1"].bound(), HALL_BOUND_1)

    def test_the_scenario_asks_each_bay_and_the_overflow_what_the_load_sends(self):
        """Each hall's ``store`` asks, after the press, each bay whose kind
        the load holds its count in its chest and every other load item in
        the overflow chest, the strays last and named ``overflow``, each a
        window of the rule's bound; then the cart home and empty, each
        filter 41 of its kind and each gate one, and U dark."""
        for n in HALL_KINDS:
            rule = samples()[f"storage_hall_{n}"]
            (store,) = rule.scenarios()
            asked = [(step.at, step.item, step.count, step.within) for step in store.steps
                     if isinstance(step, Holds) and step.entity is None and step.within]
            self.assertEqual(asked, [(cell, item, count, rule.bound())
                                     for cell, item, count in rule.delivered()])
            self.assertEqual(asked[-1][:3], (rule.overflow, stock.STRAY, 3))
            kept = {(step.at, step.item, step.count) for step in store.steps
                    if isinstance(step, Holds) and step.entity is None
                    and not step.within}
            self.assertEqual(kept, {(cell, kind, 41) for kind, cell in
                                    zip(rule.kinds, rule.filters)}
                             | {(cell, kind, 1) for kind, cell in zip(rule.kinds, rule.gates)})

    def test_the_twins_lock_never_lifts(self):
        """The twin, every repeater of its slice turned round, failed in
        each of the eight frames with no copy holding and one trace: in
        every frame the same three failures -- its bay's chest holding no
        iron where the load sent 16, the cart never still within the
        bound, and the filter holding 57, its 41 and the 16 the gate never
        let by -- and U dark at the tick after the bound ran out."""
        twin = samples()["storage_hall_1_twin"]
        (chest,), (filter_cell,) = twin.chests, twin.filters
        iron = stock.SORTED_FIRST
        for record in records_of("storage_hall_1_twin"):
            with self.subTest(frame=frame_of(record)):
                found = failures(record)
                self.assertEqual([(cell, asked, seen, kind) for _, cell, asked, seen, kind
                                  in found], [
                    (chest, f"holds 16 {iron}", f"holds 0 {iron}", "assertion"),
                    (None, f"the box and every {CART} in its claim still within "
                           f"{HALL_BOUND_1} ticks",
                     "0 moving pistons, 0 scheduled ticks and 0 moving entities", "still"),
                    (filter_cell, f"holds 41 {iron}", f"holds 57 {iron}", "assertion")])
                self.assertEqual(found[1][0], "home")
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["measures"]),
                                 ("fail", 0, True,
                                  {"overflow": None, "home": None, "home_again": 0,
                                   "torch_dark": HALL_BOUND_1 + 1}))


class BomberTests(unittest.TestCase):
    """Bomber and its twin as ``bombers.json`` keeps what the game did with
    them."""

    def test_the_samples_are_distances_2_3_and_4_and_1_is_refused(self):
        """The samples are the bomber at :attr:`Bomber.DISTANCES`, 2, 3 and
        4, with no casing, each run as its shelled bench, and the twin at 3;
        a bomber of distance 1 is refused."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "Bomber"}
        self.assertEqual(sorted(found), sorted([f"bomber_{d}" for d in DISTANCES]
                                               + ["bomber_3_twin"]))
        self.assertEqual((Bomber.DISTANCES, Bomber.TWIN_DISTANCE), (DISTANCES, 3))
        for case_id, sample in found.items():
            self.assertIsNone(sample.casing, case_id)
            self.assertEqual(sample.drop(), 3, case_id)
        with self.assertRaises(NBTError):
            Bomber(1)

    def test_every_sortie_primes_one_charge_at_the_far_dock_and_flies_home(self):
        """Every ``sortie`` record at distances 2, 3 and 4, in all eight
        frames, held in all 2,720 copies with one trace: no charge primed
        in flight; one primed under the landing, its fuse above 10, 4 ticks
        into its window; the engine still 10 ticks after the discard, home
        ``4 + 10 d`` after the recall lever, its ``arithmetic()``, and the
        charge's rest cell air the tick after. Judged again from its trace,
        its measures are the record's. The scenario reads the flight poses
        ``out_1`` and ``back_1``, which gate 8 replayed as flights."""
        for d in DISTANCES:
            rule = samples()[f"bomber_{d}"]
            self.assertEqual(BOMBER_TICKS[d][2], 4 + 10 * d)
            self.assertEqual(dict(rule.arithmetic()), {"back_1": BOMBER_TICKS[d][2]})
            (sortie,) = rule.scenarios()
            self.assertEqual([name for _, _, name in sortie.poses()], ["out_1", "back_1"])
            wanted = bomber_measures(d)
            for record in records_of(f"bomber_{d}"):
                with self.subTest(distance=d, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(record["travels"], [["out_1", []], ["back_1", []]])
                    self.assertEqual(judged("bombers", record).measures, wanted)

    def test_the_sortie_is_the_designs_steps_in_order(self):
        """``sortie`` is 4.3's steps in order, under an explosive plan: the
        rest snapshot, the wake and the rest unchanged; the launch lever;
        ``10 d - 10`` ticks; none primed inside, one primed under the
        landing within 60 ticks, one inside, it discarded and none left;
        a ``Still`` and its pose, the recall lever, a ``Still`` and its pose,
        and the charge's cell air -- and no closing ``Unchanged``."""
        for d in DISTANCES:
            rule = samples()[f"bomber_{d}"]
            (sortie,) = rule.scenarios()
            kinds = [type(step).__name__ for step in sortie.steps]
            self.assertEqual(kinds, [
                "Snapshot", "Wake", "Unchanged", "Use", "Wait", "Present", "Present",
                "Present", "Discard", "Present", "Still", "Snapshot", "Use", "Still",
                "Snapshot", "Expect"], d)
            steps = sortie.steps
            self.assertEqual((steps[3].at, steps[12].at), (rule.launch, rule.recall))
            self.assertEqual(steps[4].ticks, 10 * d - 10)
            primed = steps[6]
            self.assertEqual((primed.name, primed.what, primed.count, primed.within,
                              primed.high), ("primed", TNT, 1, 60, rule.landing))
            self.assertIsInstance(steps[8], Discard)
            self.assertEqual([step.name for step in steps if isinstance(step, Still)],
                             ["out_1", "back_1"])
            self.assertEqual([step.name for step in steps if isinstance(step, Snapshot)],
                             ["rest", "out_1", "back_1"])
            self.assertIsInstance(steps[-1], Expect)
            self.assertEqual(steps[-1].name, "spent")
            self.assertEqual(sum(isinstance(step, Use) for step in steps), 2)
            self.assertTrue(sortie.plan.explosive)

    def test_the_twin_carries_its_charge_out_and_home_unprimed(self):
        """The twin, its fuse's repeater turned round and its flight
        declaring no charge spent, failed in each of the eight frames with
        no copy holding and one trace: in every frame the same three
        failures -- no charge primed under the landing, none inside at
        ``only_one``, and the charge still standing in its rest cell at
        ``spent`` -- its engine home at 34 ticks as the rule's."""
        twin = samples()["bomber_3_twin"]
        (sortie,) = twin.scenarios()
        boxes = {step.name: step.low for step in sortie.steps
                 if isinstance(step, Present) and step.name}
        for record in records_of("bomber_3_twin"):
            with self.subTest(frame=frame_of(record)):
                found = failures(record)
                self.assertEqual([(step, cell, seen, kind) for step, cell, _, seen, kind
                                  in found], [
                    ("primed", boxes["primed"], "0 found, no entity of its type having fuse",
                     "assertion"),
                    ("only_one", boxes["only_one"], "0 found", "assertion"),
                    ("spent", Bomber.CHARGE, f"{TNT}[unstable=false]", "assertion")])
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["measures"]),
                                 ("fail", 0, True,
                                  {"in_flight": 0, "primed": None, "only_one": 0,
                                   "out_1": 0, "back_1": 34, "spent": 35}))


class SweepTests(unittest.TestCase):
    """The TNT's sweep in the committed signal fixture."""

    def test_the_committed_signal_fixture_holds_the_tnts_sweep_last(self):
        """``fixtures/redstone.json`` names 26.4 and holds the code's
        twenty-three sweeps in the code's order, the TNT's ``tnt_update``
        last with 64 of its 4,096 cases, as it has since the run that
        vendored it. ``NEW_SWEEPS`` may name it or nothing, but the
        committed fixture is held to all twenty-three; the two states of
        ``NEW_SWEEPS`` are held only through ``expected_sweeps``, patched."""
        tnt = ("tnt_update",)
        self.assertEqual((len(redstone_cases.SWEEPS), redstone_cases.SWEEPS[-1:]),
                         (23, tnt))
        self.assertIn(redstone_cases.NEW_SWEEPS, (tnt, ()))
        with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
        held = tuple(data["sweeps"])
        self.assertEqual(held, redstone_cases.SWEEPS)
        counted = sum(case["sweep"] == "tnt_update" for case in data["cases"])
        self.assertEqual((counted, data["sweeps"]["tnt_update"]["count"]), (64, 4096))
        self.assertEqual(redstone_cases.expected_sweeps(held), held)
        for new, fixture in ((tnt, held[:-1]), ((), held)):
            with self.subTest(tnt=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                self.assertEqual(redstone_cases.expected_sweeps(fixture), fixture)


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' three tilings of the group -- the station's, the
    hall's one, the bomber's -- and the tiling keys of every record of the
    three families."""

    def assertTiling(self, made, units, others, family, fillings=()):
        digest = made[0][1].tiling_digest()
        self.assertEqual({circuit.tiling_digest() for _, circuit in made}, {digest})
        self.assertEqual([circuit.tiles.count for _, circuit in made], list(units))
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple((n, circuit.layout_digest())
                                              for n, circuit in made))
        self.assertEqual(families_of(tiling), {family})
        one = made[0][1]
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, one.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
             .placed_tiling_digest()) for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, fillings)
        for n, circuit in others:
            with self.subTest(family=family, count=n):
                self.assertEqual(circuit.tiling_digest(), digest)
        return digest

    def test_the_stations_tiling_is_counts_1_2_3_and_12_and_4_to_11_share_it(self):
        """Keyed by the station's tiling digest, which every count from 1 to
        12 shares: each count's pin the layout of the sample the catalog
        runs at it, only ``unloads`` pinning it; each frame's placed digest
        the turned tiling the code makes; no unit holding an item."""
        self.assertTiling(
            [(n, UnloadStation(n).circuit()) for n in STATION_UNITS], STATION_UNITS,
            [(n, UnloadStation(n).circuit()) for n in (4, 6, 11)], "unloads")

    def test_the_halls_one_tiling_is_counts_1_2_and_3_and_every_hall_shares_it(self):
        """Keyed by the hall's one tiling digest, which a hall of any kinds
        shares -- 1, 2, 3 and 5 of them, and kinds no run sent -- since its
        cart and its load stand in the tiling's head, the same at every
        count: its three counts the game ran, only ``stores`` pinning it,
        and its fillings the three kinds that passed, one a unit each."""
        def hall(kinds):
            return StorageHall(kinds).circuit()
        five = (*ItemSorter.SAMPLE, stock.STRAY_ELSE, stock.COUNTER)
        self.assertTiling(
            [(n, hall(ItemSorter.SAMPLE[:n])) for n in HALL_KINDS], HALL_KINDS,
            [(5, hall(five)), (2, hall((stock.STRAY_ELSE, stock.COUNTER))),
             (1, hall((stock.COUNTER,)))], "stores",
            fillings=tuple(sorted((kind,) for kind in ItemSorter.SAMPLE)))

    def test_the_bombers_tiling_is_distances_2_3_and_4_of_its_shelled_bench(self):
        """Keyed by the tiling digest of the bomber's shelled bench, counts
        1, 2 and 3 its distances 2, 3 and 4 -- one slice of corridor a
        count -- which a bomber of any distance shares, only ``bombers``
        pinning it. The unshelled circuit is a tiling of its own, which no
        verdict pins: a bomber's proof is its shell's."""
        digest = self.assertTiling(
            [(d - 1, Bomber(d).bench()) for d in DISTANCES], (1, 2, 3),
            [(d - 1, Bomber(d).bench()) for d in (5, 7, 12)], "bombers")
        bare = Bomber(2).circuit().tiling_digest()
        self.assertNotEqual(bare, digest)
        self.assertNotIn(bare, proven.TILINGS)

    def test_the_table_holds_twenty_three_tilings_three_of_them_the_groups(self):
        """Twenty-three tilings of the families named up to this group: the
        twenty before it, each still held by its own group's test, and the
        station's, the hall's and the bomber's, which no twin is a count of.
        Counted over those families by name, never as the whole table, so a
        tiling a later group vendors moves nothing here."""
        ours = {UnloadStation(1).circuit().tiling_digest(),
                StorageHall(ItemSorter.SAMPLE[:1]).circuit().tiling_digest(),
                Bomber(2).bench().tiling_digest()}
        self.assertEqual(len(ours), 3)
        before = probe_tests.FAMILIES_BEFORE_GROUP11
        named = before | set(probe_tests.GROUP11_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (20, TILINGS))
        self.assertEqual(upto - earlier, ours)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(TWINS):
            with self.subTest(case=case_id):
                self.assertNotIn(circuits()[case_id].layout_digest(), counted)
        self.assertIsNone(UnloadStation(1).twin().tiles)
        self.assertIsNone(StorageHall(ItemSorter.SAMPLE[:1]).twin().tiles)
        self.assertIsNone(Bomber(3).twin().tiles)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a tiled case carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and each unit's
        filling: a hall's bay its kind, the station's and the bomber's none
        -- and a twin's none."""
        carried = 0
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    circuit = circuits()[record["rule"]]
                    found = tuple(record.get(key) for key in
                                  ("tiling", "placed_tiling", "tiles", "items"))
                    if record["rule"] in TWINS:
                        self.assertEqual(found, (None,) * 4)
                        continue
                    carried += 1
                    turned = circuit.turned(Frame((0, 0, 0), record["facing"],
                                                  mirrored=record["mirrored"]))
                    items = ([[kind] for kind in samples()[record["rule"]].kinds]
                             if family == "stores" else [])
                    self.assertEqual(found, (circuit.tiling_digest(),
                                             turned.placed_tiling_digest(),
                                             circuit.tiles.count, items))
                    self.assertEqual([list(filling) for filling in
                                      machine_proof.unit_fillings(circuit)], items)
        # The station's four counts, the hall's three and the bomber's
        # three, in eight frames.
        self.assertEqual(carried, 8 * (len(STATION_UNITS) + len(HALL_KINDS)
                                       + len(DISTANCES)))


class TiledTests(unittest.TestCase):
    """A station of 6, a hall of 5 kinds and a bomber at distance 7, which
    no run made, under the shipped tables. ``SeededCargoTests`` holds the
    station and the hall written ``tiled`` by ``Builder.machine`` in the
    world the seeded run read."""

    #: The floor block under each one's local ``(0, 0, 0)``, on the scene's
    #: top course of stone: interior in every frame for the hall of 5 and
    #: for the bomber's shell at distance 7.
    AT = (20, FLOOR, 20)

    #: A site where the bomber's shell of distance 7 is seamed in two
    #: frames, east and west mirrored.
    SEAMED = (8, FLOOR, 8)

    #: The hall of 5 kinds: the sample's three, then a stray and the clock's
    #: nugget, whose bays the fixed load leaves empty -- the cargo world's.
    FIVE = (*ItemSorter.SAMPLE, stock.STRAY_ELSE, stock.COUNTER)

    def test_a_station_of_6_is_tiled_in_every_frame_at_any_site(self):
        """The station of 6 placed in each of the eight frames at
        :attr:`AT` and a whole region off: no verdict pins its layout, and
        the shipped tables prove it ``tiled``; the station of 3 ``run``. A
        seamed site is no matter: its verdicts are not positional."""
        seamed = 0
        for rule, level in ((UnloadStation(6), "tiled"), (UnloadStation(3), "run")):
            self.assertEqual(bool(sc.verdicts(rule.circuit().layout_digest())),
                             level == "run")
            for at in (self.AT, (532, FLOOR, -500)):
                for facing, mirrored in FRAMES:
                    with self.subTest(rule=repr(rule), at=at, frame=(facing, mirrored)):
                        placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                        found = shipped_proof(placed, facing, mirrored)
                        seamed += found.site_class is None
                        self.assertEqual((found.level, found.game, found.reason),
                                         (level, GAME, ""), str(found))
        self.assertGreater(seamed, 0)

    def test_a_hall_of_5_kinds_is_tiled_in_every_frame_at_an_interior_site(self):
        """The hall of :attr:`FIVE`, at :attr:`AT` in each of the eight
        frames, stands at an interior site, no verdict pins its layout, and
        the shipped tables prove it ``tiled``: its tiling's counts 1, 2 and
        3 each passed at that frame, the stray's and the nugget's bays an
        item class open on the three kinds that passed; the hall of 3 at
        the same site ``run``."""
        hall = StorageHall(self.FIVE)
        self.assertEqual(hall.circuit().tiles.count, 5)
        self.assertEqual(sc.verdicts(hall.circuit().layout_digest()), ())
        for rule, level in ((hall, "tiled"), (StorageHall(ItemSorter.SAMPLE), "run")):
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(rule), frame=(facing, mirrored)):
                    placed = rule.turned(Frame(self.AT, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertIsNotNone(found.site_class)
                    self.assertEqual((found.level, found.game, found.reason),
                                     (level, GAME, ""), str(found))

    def test_a_bomber_at_7_is_tiled_through_its_shelled_subject(self):
        """The bomber at distance 7, at :attr:`AT` in each of the eight
        frames, is asked its proof as the writer asks it, through
        ``proof_subject``: its shell, placed by the same frame, at an
        interior site, no verdict pinning it, and the shipped tables prove
        it ``tiled``, the proof saying it is of the shell; the bomber at 4
        ``run`` there. The bare circuit, its own subject only if it spent
        nothing, finds nothing. At :attr:`SEAMED` the shell's box is seamed
        in two frames, east and west mirrored, and there the bomber at 7 is
        ``static``."""
        seven = Bomber(7)
        self.assertEqual(seven.bench().tiles.count, 6)
        self.assertEqual(sc.verdicts(seven.bench().layout_digest()), ())
        for rule, level in ((seven, "tiled"), (Bomber(4), "run")):
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(rule), frame=(facing, mirrored)):
                    placed = rule.turned(Frame(self.AT, facing, mirrored=mirrored))
                    subject, shell = machine_proof.proof_subject(placed)
                    self.assertTrue(shell)
                    self.assertEqual(subject.layout_digest(), rule.bench().layout_digest())
                    found = subject_proof(placed, facing, mirrored)
                    self.assertIsNotNone(found.site_class)
                    self.assertTrue(found.shell)
                    self.assertEqual((found.level, found.game, found.reason),
                                     (level, GAME, ""), str(found))
                    if rule is seven:
                        self.assertEqual(shipped_proof(placed, facing, mirrored).level,
                                         "static")
        levels = {}
        for facing, mirrored in FRAMES:
            placed = seven.turned(Frame(self.SEAMED, facing, mirrored=mirrored))
            found = subject_proof(placed, facing, mirrored)
            levels[(facing, mirrored)] = (found.level, found.site_class is None)
        self.assertEqual({key for key, (level, _) in levels.items() if level == "static"},
                         {key for key, (_, seamed) in levels.items() if seamed})
        self.assertEqual({key for key, (_, seamed) in levels.items() if seamed},
                         {("east", False), ("west", True)})


class PlayTests(unittest.TestCase):
    """What the eleventh group's runs taught the shipped play table:
    nothing."""

    def test_the_play_table_holds_twenty_two_entries_none_new(self):
        """``proven.PLAYED`` holds the twenty-two entries group 10 left: the
        group's passing records played only a lever's ``powered`` -- the
        bomber's launch and recall -- which phase 1 taught it; the station and
        the hall played nothing. The later track's group 15 added a
        twenty-third after it, the beehive's ``honey_level``, and its group 17
        a twenty-fourth, the red bed's ``occupied``, which this pin sets
        aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:beehive",
                                                   "minecraft:red_bed"}), 22)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault((family, block), set()).update(names)
        self.assertEqual(played, {("bombers", LEVER): {"powered"}})
        self.assertIn(LEVER, group3.PLAYED_BEFORE)
        self.assertLessEqual({"powered"}, proven.PLAYED[LEVER])


class EarlierTests(unittest.TestCase):
    """The thirty-seven families vendored before the group, as they
    stood."""

    def test_the_thirty_seven_families_before_stand_as_they_were(self):
        """The thirty-seven families named before the group are the committed
        families but the group's three, the later track's group 12's two, its
        group 13's two, its group 14's three, its group 15's two, its group
        16's two, its group 17's two and its group 18's one, each fixture there
        and naming 26.4; their verdicts are the 1,732 over 458 the table held
        after group 10, each group's families adding what its own pins count,
        no layout of theirs pinned by a family of the group; and each of their
        verdicts is one its own family's fixture still records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP11
        self.assertEqual(len(before), 37)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP12_FAMILIES)
                         - set(probe_tests.GROUP13_FAMILIES)
                         - set(probe_tests.GROUP14_FAMILIES)
                         - set(probe_tests.GROUP15_FAMILIES)
                         - set(probe_tests.GROUP16_FAMILIES)
                         - set(probe_tests.GROUP17_FAMILIES)
                         - set(probe_tests.GROUP18_FAMILIES))
        families = probe_tests.shipped_families()
        self.assertLessEqual(set(probe_tests.FAMILIES), set(families))
        counted: dict = {}
        for pin, found in proven.VERDICTS.items():
            names = {verdict.family for verdict in found}
            if names <= before:
                for verdict in found:
                    each = counted.setdefault(verdict.family, [0, set()])
                    each[0] += 1
                    each[1].add(pin)
            else:
                self.assertLessEqual(names, set(probe_tests.FAMILIES) - before, pin)
        self.assertEqual((sum(n for n, _ in counted.values()),
                          len({pin for _, pins in counted.values() for pin in pins})), BEFORE)
        for groups in (probe_tests.GROUP1_FAMILIES, probe_tests.GROUP2_FAMILIES,
                       probe_tests.GROUP3_FAMILIES, probe_tests.GROUP4_FAMILIES,
                       probe_tests.GROUP5_FAMILIES, probe_tests.GROUP6_FAMILIES,
                       probe_tests.GROUP7_FAMILIES, probe_tests.GROUP8_FAMILIES,
                       probe_tests.GROUP9_FAMILIES, probe_tests.GROUP10_FAMILIES):
            for family, (verdicts, layouts) in groups.items():
                with self.subTest(family=family):
                    self.assertEqual((counted[family][0], len(counted[family][1])),
                                     (verdicts, layouts))
        for family in sorted(before):
            with self.subTest(family=family):
                data = families[family]
                self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
                table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
                for pin in counted.get(family, (0, set()))[1]:
                    self.assertEqual(
                        [(v.rule, v.facing, v.mirrored, v.outcome) for v in table[pin]],
                        [(v.rule, v.facing, v.mirrored, v.outcome)
                         for v in proven.VERDICTS[pin]], pin)


#: The cargo's seeded run, as the steward's G-4 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.CARGO_VENDOR.split("/"))

#: The machines, as the cargo world writes them, in the order the run read
#: them.
SEEDED_LABELS = ("station of 3", "station of 6", "hall of 3", "hall of 5")

#: Each read of the run, in order: ``first``, each machine's read its bound
#: after its home button's press, and ``last``.
SEEDED_READS = ("first", "un3_home", "un6_home", "hall3_home", "hall5_home", "last")


def _cell(pos) -> tuple:
    """The cell a position stands in, by floor."""
    return tuple(math.floor(float(value)) for value in pos)


def _items(saved) -> dict:
    """``{item: count}`` of a stored chest cart's ``Items``."""
    found: dict = {}
    for stack in saved["Items"]:
        item = str(stack["id"])
        found[item] = found.get(item, 0) + int(stack["count"])
    return found


class SeededCargoTests(unittest.TestCase):
    """The cargo's seeded run the game made, judged again. The world
    ``bm.cargo_world`` makes -- a copy of the 26.4 fixture, padded, into
    which ``Builder.machine`` wrote an unload station of 3 units (``run``)
    and of 6 (``tiled``), and a storage hall of the sorter's three kinds
    (``run``) and of five (``tiled``), each chest cart loaded at its home
    stop -- seeded into the game's test server by the command
    ``--make-cargo`` printed and worked in place: each home button pressed
    in turn and each machine read its bound after. The result, less its
    timings, is ``fixtures/machines/seeded/cargo.json``. No bomber stands in
    it (``bm.CARGO_NO_BOMBER``).

    Every cart is read by the cell its position stands in, never an offset:
    a cart rests anywhere in its stop's cell, and the station of 3's was
    read 0.01 short of its home end block. What differs from run to run is
    the game's -- minted UUIDs, where a cart rests in its cell -- and none
    of it is asked here.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.cargo_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group11-cargo-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.cargo_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.cargo_command(cls.directory, cls.given,
                                   bm.cargo_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.counts = bm._holds_at(cls.args.holds_at, cls.names, parser)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.entities_at = bm._entities_at(cls.args.entity_at, cls.names, parser)
        cls.emptied = bm._emptied(cls.args.emptied)

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.CARGO_VENDOR} is not there: the cargo's seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-cargo DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def asked(self, **more) -> dict:
        return {"dimension": OVERWORLD, "then": self.then, "counts": self.counts,
                "expects": self.expects, "entities_at": self.entities_at,
                "emptied": self.emptied, **more}

    def reads(self) -> dict:
        """``{(read, box index): [(id, cell, saved), ...]}``: every entity
        the run read, by the cell its position stands in, its saved text
        parsed."""
        events = [event for event in self.result["events"]
                  if event["op"] == "entities_abs"]
        order = [(word, index) for word in self.names for index in range(len(self.boxes))]
        self.assertEqual(len(events), len(order))
        found = {}
        for key, event in zip(order, events):
            self.assertEqual((event["from"], event["to"]),
                             tuple(list(corner) for corner in self.boxes[key[1]]))
            found[key] = [(entity["id"], _cell(entity["pos"]), parse_snbt(entity["nbt"]))
                          for entity in event["entities"]]
        return found

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, each press a lever placed, pulled on and
        off and the button put back -- and a snapshot of each box at each of
        the six reads, and an entity read of each."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(list(self.given), list(SEEDED_LABELS))
        self.assertEqual(self.boxes, [self.given[label]["box"] for label in self.given])
        self.assertEqual(self.names, SEEDED_READS)
        buttons = {cell: self.save.get_block(*cell, dimension=OVERWORLD)
                   for verb, cell in self.then if verb == "press"}
        self.assertEqual(len(buttons), 4)
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait, buttons=buttons)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        pulls = [tuple(event["at"]) for event in events if event["op"] == "pull_abs"]
        presses = [cell for verb, cell in self.then if verb == "press"]
        self.assertEqual(presses, [self.given[label]["cells"]["home_button"]
                                   for label in SEEDED_LABELS])
        self.assertEqual(pulls, [cell for cell in presses for _ in range(2)])
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again: every chest, filter, gate and stop's
        hopper counted, every cart home and resting, every U dark, every
        far stop unpowered, every stop's hopper enabled, every cart empty at
        ``last``. Asked otherwise, it finds what the game held: the station
        of 3's chest asked one iron ingot more than its cart carried, and
        the hall of 3's cart asked resting at its far stop. The command asks
        each kind, so the empty finding is not an empty question: 36
        counts, 12 expects, 4 carts resting and 4 emptied."""
        self.assertEqual((len(self.counts), len(self.expects), len(self.entities_at),
                          len(self.emptied)), (36, 12, 4, 4))
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **self.asked()), [])
        station = self.given["station of 3"]["cells"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            counts=self.counts + [("un3_home", station["chest"], stock.SORTED_FIRST, 17)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("un3_home", found[0])
        self.assertIn(str(station["chest"]), found[0])
        hall = self.given["hall of 3"]["cells"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            entities_at=self.entities_at + [("hall3_home", hall["away"], CART, True, ())]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("hall3_home", found[0])
        self.assertIn(str(hall["away"]), found[0])

    def test_each_cart_rests_at_home_loaded_until_its_read_and_empty_after(self):
        """Each box holds its chest cart in its home stop's cell at every
        read, at rest -- sent away by its press and come home by its read --
        and a hall's box an item frame a bay besides, on the bay's label
        cell, holding the bay's kind. Each cart holds its load -- a
        station's ``UnloadStation.SAMPLE``, a hall's ``StorageHall.LOAD`` --
        at every read before its own, and nothing from its own read on."""
        found = self.reads()
        for index, label in enumerate(self.given):
            machine = self.given[label]
            rule, placed, cells = machine["rule"], machine["placed"], machine["cells"]
            hall = isinstance(rule, StorageHall)
            load = {stack.item: stack.count for stack in (rule.LOAD if hall else rule.SAMPLE)}
            labels = ({placed.world_cell(cell): kind
                       for kind, cell in zip(rule.kinds, rule.labels)} if hall else {})
            for r, word in enumerate(self.names):
                with self.subTest(machine=label, read=word):
                    read = found[(word, index)]
                    carts = [(cell, saved) for kind, cell, saved in read if kind == CART]
                    frames = {cell: saved for kind, cell, saved in read if kind == FRAME}
                    self.assertEqual(len(read), 1 + len(labels))
                    ((cell, saved),) = carts
                    self.assertEqual(cell, cells["home"])
                    motion = [float(value) for value in saved["Motion"]]
                    self.assertLess(math.hypot(motion[0], motion[2]), bm.RESTING_MOTION)
                    self.assertEqual(_items(saved), load if r <= index else {})
                    self.assertEqual(set(frames), set(labels))
                    for at, kind in labels.items():
                        self.assertEqual(str(frames[at]["Item"]["id"]), kind, at)

    def test_the_world_holds_a_station_of_6_and_a_hall_of_5_written_tiled(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables: the station of 3 and the hall of 3 at ``run``,
        the station of 6 and the hall of 5 kinds, which no run made, at
        ``tiled``, each in 26.4; the stations not positional and the halls
        at interior classes; each cart written at its home stop, which is
        where the run found it first."""
        levels = {label: (machine["result"].proof.level, machine["result"].proof.game,
                          machine["positional"])
                  for label, machine in self.given.items()}
        self.assertEqual(levels, {"station of 3": ("run", GAME, False),
                                  "station of 6": ("tiled", GAME, False),
                                  "hall of 3": ("run", GAME, True),
                                  "hall of 5": ("tiled", GAME, True)})
        self.assertEqual(bm.CARGO_LEVELS, {label: level for label, (level, _, _)
                                           in levels.items()})
        self.assertEqual(self.given["station of 6"]["rule"], UnloadStation(6))
        self.assertEqual(self.given["hall of 5"]["rule"].kinds, TiledTests.FIVE)
        for label in ("hall of 3", "hall of 5"):
            self.assertIsNotNone(self.given[label]["site"], label)
        for label, machine in self.given.items():
            self.assertEqual(tuple(machine["result"].carts),
                             ((machine["cells"]["home"], "written"),), label)

    def test_the_first_read_is_what_the_writer_stored(self):
        """Before any step, the game held every box it read as the writer
        stored it: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none."""
        from heaton_voxel.blocks import BlockState
        compared = 0
        for index, label in enumerate(self.given):
            written = self.given[label]["placed"].world_cells()
            with self.subTest(machine=label):
                shot = self.result["snapshots"][f"first_{index}"]
                for cell, text in bm._snapshot_cells(shot).items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse(AIR))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared += 1
        self.assertEqual(compared, sum(len(self.result["snapshots"][f"first_{index}"]["cells"])
                                       for index in range(len(self.boxes))))


if __name__ == "__main__":
    unittest.main()
