"""What the game did with the later track's tenth group, a cart that comes
home and villagers that stay, as the probe vendored it: CartStation
(``--family stations``) and TradingHall (``--family halls``), in all eight
frames, and the seeded run of the two written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/``:
``stations.json``, the station at 1, 2, 3 and 12 units -- its ``trips`` at
each and its ``ridden`` at 1 and 2 -- and its twin at 1 (the steward's
G-1); and ``halls.json``, the librarian rows of 1, 2, 3 and 8, the mixed
three -- its ``stays`` and its ``night`` -- the twelve and the mixed three's
twin (G-2). Every record is judged again from its own trace, against the
case the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``. Nothing
here starts the game; the fixtures and ``proven.py`` are read, never
written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench, none positional -- no dust and no piston --
  so one copy an execution, two launches of five repeats, 10 copies at ten
  interior classes; every rule passing in every frame, every copy holding,
  its wake changing nothing, one trace; every twin failing, no copy
  holding; the entities each copy kept and the sweep found; what each
  played; the shipped table holding the group's 96 verdicts over 12
  layouts, 1,732 over 458 in all.
* ``StationTests``: the station's trips at the ticks the game gave
  (DESIGN.md 4.1), each under its rule's bound ``40 + 6 L``; the twin's
  cart never resting at away.
* ``HallTests``: every stall read holding its villager of its profession at
  the tick of each read, in every copy; the mixed three through a night;
  the twin's middle villager never taking its profession.
* ``TilingTests``: the station's tiling at counts 1, 2, 3 and 12 and the
  librarian row's at 1, 2, 3 and 8; twenty tilings over the families named
  up to the group; the tiling keys every record carries.
* ``TiledTests``: a station of 6 and a librarian row of 5, which no run
  made, ``tiled`` under the shipped tables in all eight frames, at an
  interior site and a seamed one alike; and each written ``tiled``.
* ``PlayTests``: the play table at twenty-two entries before the beehive the
  later track's group 15 taught it, the powered rail's ``powered`` the
  group's new one.
* ``EarlierTests``: the thirty-five families vendored before the group
  standing as they were in the shipped table.
* ``SeededStallsTests``: ``fixtures/machines/seeded/stalls.json``, the
  seeded run of G-3, judged again over the world ``bm.stalls_world`` makes
  now: every cart and every villager read by the cell it stands in, never
  an offset.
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
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.halls import TradingHall
from heaton_voxel.craft.build.machines.scenario import FRAMES, Present, SetTime, Wait
from heaton_voxel.craft.build.machines.stations import CartStation
from heaton_voxel.craft.contents import Occupant, profession_id
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group9_runs.py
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

#: The tenth group's two rules, by the family each is vendored in.
GROUP10 = {"CartStation": "stations", "TradingHall": "halls"}

#: The two families, and how many records each holds, one a case's
#: scenario a frame: the station's ``trips`` at 1, 2, 3 and 12 units, its
#: ``ridden`` at 1 and 2 and its twin's ``trips`` at 1, seven in eight
#: frames; the hall's ``stays`` at its six samples and its twin and the
#: mixed three's ``night``, eight in eight frames.
FAMILIES = {"stations": 56, "halls": 64}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame, whatever scenarios it carries: five for the station (the
#: station of 1 and of 2 each carrying ``trips`` and ``ridden`` in one),
#: seven for the hall (the mixed three carrying ``stays`` and ``night``).
LAYOUTS, VERDICTS = 5 + 7, 8 * (5 + 7)

#: The shipped table's size before the group -- group 9's -- and after it.
BEFORE, AFTER = (1636, 446), (1732, 458)

#: How many tilings the shipped table holds after the group: the eighteen
#: before it, the station's and the librarian row's.
TILINGS = 20

#: Neither holds dust or a piston, so every case ran one copy an execution
#: at an interior class the probe drew, two launches of five repeats.
COPIES = pm.LAUNCHES * pm.REPEATS

#: The interior classes the probe stood the group's copies at, one an
#: execution, as G-1 and G-2 report them. Pinned whole, where the earlier
#: groups pin only how many: the probe's planner draws the same ten for
#: every family that is not positional -- ``notes``, ``flipflops``,
#: ``paintings`` and ``locks`` carry them too -- so a planner that drew
#: others would move every such record, and this group's with them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: the station's at one unit, the hall's of the mixed three.
TWINS = {"cart_station_1_twin", "trading_hall_mixed_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: What the station carries and the hall keeps, as ``contents`` names them.
CART = Occupant.minecart().kind
VILLAGER = Occupant.villager("plains").kind
POWERED_RAIL = "minecraft:powered_rail"

#: The station's counts the game ran, those ``ridden`` ran at, and the
#: librarian row's.
STATION_UNITS = (1, 2, 3, 12)
RIDDEN_UNITS = (1, 2)
ROWS = (1, 2, 3, 8)

#: The station's trips, as G-1 vendored them in every copy of every frame:
#: ``(away_0, home_0, away_1, home_1)``, the ticks from each press to the
#: tick its box was still with the cart at rest. Written out here, never
#: read from the code: DESIGN.md 4.1 expected 28 each at 1, 41 at 2, 56,
#: 57, 57 and 57 at 3, and 192, 189, 200 and 189 at 12, and the game gave
#: each.
STATION_TICKS = {1: (28, 28, 28, 28), 2: (41, 41, 41, 41), 3: (56, 57, 57, 57),
                 12: (192, 189, 200, 189)}

#: The ridden trips at 1 and 2 units, ``away_0`` and ``home_0``: a rider
#: aboard, 26 and 40, as DESIGN.md 4.1 expected.
RIDDEN_TICKS = {1: 26, 2: 40}

#: The twin's trips at 1 unit: still 51 ticks after the home press -- the
#: cart pushed back from the powered away stop and come to rest at home --
#: and 20 after the away press, which sends nothing, its cart at home.
TWIN_TICKS = {"away": 51, "home": 20}

#: The hall's reads: ``stays`` reads every stall after 400 ticks and 600
#: more; ``night`` at each of these marks from the clock set to 12000.
STAYS = ("claims", "stays")
NIGHT_MARKS = (400, 7000, 13000, 20000, 26000)

#: The hall's two keeps a stall: the workstation's block entity, where it
#: has one, and the villager.
MIXED = TradingHall.MIXED


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the tenth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP10:
            continue
        found[entry.rule] = tuple(
            (sample, case_id, circuit, scenarios, expect)
            for sample in catalog.samples(entry)
            for case_id, circuit, scenarios, expect in sample.cases())
    return found


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the two."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def circuits() -> dict:
    """``{case id: unplaced circuit}`` for every case of the two."""
    return {case_id: circuit for made in cases_by_rule().values()
            for _, case_id, circuit, _, _ in made}


@functools.lru_cache(maxsize=None)
def samples() -> dict:
    """``{case id: the sample that makes it}``."""
    return {case_id: sample for made in cases_by_rule().values()
            for sample, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` of one of the group's own two
    families as the file holds it, parsed once a process from the bytes
    ``probe_tests.committed`` holds: a test reads it and changes nothing."""
    if family not in FAMILIES:
        raise KeyError(f"{family} is no family of the tenth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str, scenario: str | None = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named,
    in the fixture's order."""
    family = GROUP10[owner()[case_id]]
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
    family = GROUP10[owner()[record["rule"]]]
    (outcome,) = judged(family, record).outcomes
    return [(f.step, f.cell, f.asked, f.found, f.kind) for f in outcome.failures]


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


def station_measures(n: int, scenario: str, twin: bool = False) -> dict:
    """The measures a station record keeps, written out: every named step
    at 0 ticks -- each read at the still tick -- but each trip's ``Still``,
    at the ticks of :data:`STATION_TICKS`, :data:`RIDDEN_TICKS` or
    :data:`TWIN_TICKS`; the twin with no ``*_unpowered`` read."""
    rounds = 1 if scenario == "ridden" else 2
    found = {"waiting": 0}
    for r in range(rounds):
        for label in ("away", "home"):
            if twin:
                ticks = TWIN_TICKS[label]
            elif scenario == "ridden":
                ticks = RIDDEN_TICKS[n]
            else:
                ticks = STATION_TICKS[n][2 * r + (label == "home")]
            found.update({f"sent_{label}_{r}": 0, f"{label}_{r}": ticks,
                          f"at_{label}_{r}": 0, f"only_{label}_{r}": 0})
            if not twin:
                found[f"{label}_unpowered_{r}"] = 0
    return found


def hall_measures(count: int, scenario: str) -> dict:
    """The measures a hall record keeps, written out: every read of a
    stall at 0 ticks, read at once after its wait, and ``none_out``."""
    labels = STAYS if scenario == "stays" else tuple(f"t{mark}" for mark in NIGHT_MARKS)
    found = {f"{label}_{i}": 0 for label in labels for i in range(count)}
    found["none_out"] = 0
    return found


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from,
        none positional, ten copies at the ten interior classes of
        :data:`CLASSES` and no seamed residue."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP10[rule]].add((case_id, facing, mirrored,
                                                   scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP10))
        self.assertEqual(set(owner()), (
            {f"cart_station_{n}" for n in STATION_UNITS}
            | {f"trading_hall_librarian_{n}" for n in ROWS}
            | {"trading_hall_mixed", "trading_hall_twelve"} | TWINS))
        self.assertEqual(len(owner()), LAYOUTS)
        self.assertEqual(len(set(pins.values())), LAYOUTS)
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                for record in raw(family):
                    case = compiled_of(record)
                    self.assertEqual(
                        (record["pin"], record["placed"], record["positional"],
                         case.positional, case.family),
                        (pins[record["rule"]], case.placed, False, False, family),
                        record["rule"])
                    self.assertEqual(
                        (record["runs"], record["classes"], record["seams"]),
                        ({"copies": COPIES, "launches": pm.LAUNCHES,
                          "repeats": pm.REPEATS}, CLASSES, []), record["rule"])
        self.assertEqual({(record["rule"], record["scenario_name"]) for record
                          in raw("stations") if record["scenario_name"] != "trips"},
                         {(f"cart_station_{n}", "ridden") for n in RIDDEN_UNITS})
        self.assertEqual({(record["rule"], record["scenario_name"]) for record
                          in raw("halls") if record["scenario_name"] != "stays"},
                         {("trading_hall_mixed", "night")})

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
        """Every case a rule is expected to pass passed, in each of its
        scenarios, in each of the eight frames, every copy holding, its wake
        changing nothing, one trace; and every twin's failed, no copy
        holding, its wake changing nothing, one trace. A ``ridden`` stands a
        player and a ``night`` turns the clock, so their traces are free on
        a rerun, and each left one all the same. Its verdicts, read off the
        fixture and the shipped table alike, are one a frame in ``FRAMES``
        order, carrying every scenario of the case, each run in 26.4 at
        DataVersion 5136, two launches of five repeats, not positional, at
        every class: so a rule's sample written in a 26.4 world is ``run``
        at any site."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP10[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8 * len(scenarios))
                    for record in found:
                        held = COPIES if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"], record["build_changes"]
                             if expect == "pass" else {}),
                            (expect, held, 0, True, {}))
                        case = compiled_of(record)
                        self.assertEqual(pm.trace_by_chance(case),
                                         record["scenario_name"] in ("ridden", "night"))
                        self.assertFalse(pm.deterministic_required(case))
                        self.assertIsNotNone(record["trace"])
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, COPIES, held, True, 0))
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
                                 DATA_VERSION, pm.LAUNCHES, pm.REPEATS, False,
                                 proven.ALL_CLASSES, 0))
        self.assertEqual(set(twins), TWINS)

    def test_every_copy_kept_its_entities_and_the_sweep_found_them_all(self):
        """Every record planned its entities and nothing else -- a
        ``ridden`` a player besides, a ``night`` the clock and the turning
        environment -- and its sweep found, alive in its claim at the end,
        the entities its layout holds, one a copy each: the station's cart,
        each of a hall's villagers; nothing fresh, nothing alive after it,
        no containment finding."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], scenario=record["scenario_name"],
                                  frame=frame_of(record)):
                    name = record["scenario_name"]
                    plan = {"entities": True}
                    if name == "ridden":
                        plan["players"] = 1
                    if name == "night":
                        plan.update({"clock": True, "environment": "turning"})
                    self.assertEqual(record["plan"], plan)
                    if family == "stations":
                        keyed = {CART: COPIES}
                    else:
                        count = samples()[record["rule"]].count
                        keyed = {VILLAGER: COPIES * count}
                    self.assertEqual(record["containment"], {
                        "swept": {"alive": 0, "fresh": {}, "keyed": keyed}, "trips": []})

    def test_each_passing_record_played_what_its_rule_plays(self):
        """Each passing station record names a powered rail's ``powered``
        played -- its stops, pressed -- and nothing else; each passing hall
        record names nothing; a twin's names nothing, as ``null``. Judged
        again from its trace, each says the same."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    if record["verdict"] == "fail":
                        self.assertIsNone(record["played"])
                        continue
                    want = ({POWERED_RAIL: ["powered"]} if family == "stations" else {})
                    self.assertEqual(record["played"], want)
                    judgment = judged(family, record)
                    self.assertEqual((judgment.played, judgment.build_changes), (want, {}))

    def test_the_shipped_table_holds_the_groups_96_verdicts_over_12_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its twelve layouts -- each a case of the two families' and pinned by
        one family alone -- and the 1,636 over 446 before them, counted over
        the families named before the group: 1,732 verdicts over 458 layouts
        in all, counted as ``sum(len(v) for v in
        proven.VERDICTS.values())``, and twenty tilings."""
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
        self.assertEqual(by_family, {"stations": (40, 5), "halls": (56, 7)})
        before = probe_tests.FAMILIES_BEFORE_GROUP10
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP9, BEFORE)
        self.assertEqual(probe_tests.GROUP10_FAMILIES, by_family)
        self.assertEqual(probe_tests.GROUP10_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.AFTER_GROUP10,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP10, AFTER)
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

    def test_the_committed_signal_fixture_holds_the_rails_three_sweeps(self):
        """``fixtures/redstone.json``, which the steward's G-R wrote, holds
        the twenty-two sweeps the code names, the rails' three last, in the
        code's order, each with cases -- 100 of ``rail_update``'s 4,096, 72
        of ``rail_settle``'s 256 circuits and all 92 of ``rail_turn``'s --
        and ``NEW_SWEEPS`` names those three until it is emptied, or none:
        the fixture is what it is expected to hold either way.
        Since the later track's group 11 the code names twenty-three, the
        TNT's ``tnt_update`` last, which ``NEW_SWEEPS`` names until the run
        that vendors it and nothing after: this pin sets it aside, holding
        the rails' three last of the code before it, and holds its two
        states, ``NEW_SWEEPS`` patched to name it or to be empty."""
        rails = ("rail_update", "rail_settle", "rail_turn")
        tnt = ("tnt_update",)
        self.assertEqual((len(redstone_cases.SWEEPS), redstone_cases.SWEEPS[-1:]),
                         (23, tnt))
        self.assertIn(redstone_cases.NEW_SWEEPS, (tnt, ()))
        sweeps = redstone_cases.SWEEPS[:-1]
        self.assertEqual((len(sweeps), sweeps[-3:]), (22, rails))
        with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
        held = tuple(data["sweeps"])
        before = tuple(name for name in held if name not in tnt)
        self.assertEqual(before, sweeps)
        self.assertIn(held, (before, before + tnt))
        counted = {name: 0 for name in held}
        for case in data["cases"]:
            counted[case["sweep"]] += 1
        self.assertEqual([name for name, count in counted.items() if not count], [])
        self.assertEqual(tuple(counted[name] for name in rails), (100, 72, 92))
        self.assertEqual(tuple(data["sweeps"][name]["count"] for name in rails),
                         (4096, 256, 92))
        self.assertEqual(redstone_cases.expected_sweeps(held), held)
        for new, fixture in ((tnt, before), ((), before + tnt)):
            with self.subTest(tnt=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                self.assertEqual(redstone_cases.expected_sweeps(fixture), fixture)


class StationTests(unittest.TestCase):
    """CartStation and its twin as ``stations.json`` keeps what the game did
    with them."""

    def test_the_samples_are_1_2_3_and_12_units_on_stone_and_13_is_refused(self):
        """The samples are the station at :attr:`CartStation.UNITS`, 1, 2, 3
        and 12 -- the longest line, run and not argued -- on stone, ridden at
        1 and 2, and the twin at 1; a station of 13 units is refused, naming
        its limit."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "CartStation"}
        self.assertEqual(sorted(found), sorted([f"cart_station_{n}" for n in STATION_UNITS]
                                               + ["cart_station_1_twin"]))
        self.assertEqual((CartStation.UNITS, CartStation.RIDDEN, CartStation.MOST),
                         (STATION_UNITS, RIDDEN_UNITS, 12))
        for case_id, sample in found.items():
            self.assertEqual(sample.casing.name, "minecraft:stone", case_id)
        with self.assertRaises(NBTError) as raised:
            CartStation(13)
        self.assertIn("12 units at most", str(raised.exception))

    def test_every_trip_is_still_at_the_ticks_the_game_gave_under_its_bound(self):
        """Every ``trips`` record at 1, 2, 3 and 12 units, and every
        ``ridden`` at 1 and 2, in all eight frames, held in all 10 copies
        with one trace: each trip's ``Still`` at the ticks of
        :data:`STATION_TICKS` and :data:`RIDDEN_TICKS`, the same in every
        frame, each under the rule's bound ``40 + 6 L``, which its ``Still``
        waits at most; every read of the stops and the cart at the still
        tick, 0; its spread none, the trace being one. Judged again from
        its trace, its measures are the record's."""
        for n in STATION_UNITS:
            rule = samples()[f"cart_station_{n}"]
            self.assertEqual(rule.bound, 40 + 6 * (5 * n + 2))
            self.assertLess(max(STATION_TICKS[n]), rule.bound)
            for scenario in ("trips", "ridden") if n in RIDDEN_UNITS else ("trips",):
                wanted = station_measures(n, scenario)
                for record in records_of(f"cart_station_{n}", scenario):
                    with self.subTest(units=n, scenario=scenario, frame=frame_of(record)):
                        self.assertEqual(record["measures"], wanted)
                        self.assertIsNone(record["spread"])
                        self.assertEqual((record["held"], record["deterministic"]),
                                         (COPIES, True))
                        self.assertEqual(judged("stations", record).measures, wanted)
        self.assertLess(max(RIDDEN_TICKS.values()), samples()["cart_station_2"].bound)

    def test_the_twelve_unit_trips_are_189_192_and_200_as_its_cart_rests_short(self):
        """At 12 units the game gave ``away_0`` 192, ``home_0`` 189,
        ``away_1`` 200 and ``home_1`` 189: the cart rests anywhere in its
        stop's cell, at home a little short of its end block, so a trip
        from there is not the trip from the cell's end (fact 16). The
        records hold the ticks, and no formula is claimed."""
        self.assertEqual(STATION_TICKS[12], (192, 189, 200, 189))
        for record in records_of("cart_station_12", "trips"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(tuple(record["measures"][name] for name in
                                       ("away_0", "home_0", "away_1", "home_1")),
                                 STATION_TICKS[12])

    def test_the_twin_never_rests_at_away_and_its_cart_is_found_home(self):
        """The twin, its away stop held powered, failed in each of the eight
        frames with no copy holding and one trace: in every frame the same
        four failures -- no cart resting at the away stop at ``at_away_0``
        and ``at_away_1``, and the cart found in the box from the home end
        at ``only_away_0`` and ``only_away_1``, pushed back from the
        powered stop -- its trips still 51 ticks after the home press and
        20 after the away press."""
        twin = samples()["cart_station_1_twin"]
        away = twin.away
        for record in records_of("cart_station_1_twin"):
            with self.subTest(frame=frame_of(record)):
                case = compiled_of(record)
                keys = {step.name: step.where for step in case.scenario.steps
                        if isinstance(step, Present) and step.name}
                found = failures(record)
                self.assertEqual([(step, cell, seen, kind) for step, cell, _, seen, kind
                                  in found], [
                    ("at_away_0", away, "0 found", "assertion"),
                    ("only_away_0", (0, 0, 0), f"1 found: 1 {CART}", "assertion"),
                    ("at_away_1", away, "0 found", "assertion"),
                    ("only_away_1", (0, 0, 0), f"1 found: 1 {CART}", "assertion")])
                for step, _, asked, _, _ in found:
                    if step.startswith("at_"):
                        self.assertTrue(asked.startswith(f"1 {CART} where "), asked)
                        self.assertIn(keys[step]["key"], asked)
                    else:
                        self.assertTrue(asked.startswith(f"0 {CART} in the box"), asked)
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["measures"]),
                                 ("fail", 0, True, station_measures(1, "trips", twin=True)))


class HallTests(unittest.TestCase):
    """TradingHall and its twin as ``halls.json`` keeps what the game did
    with them."""

    def test_the_samples_are_the_rows_the_mixed_three_and_the_twelve(self):
        """The samples are librarian rows of :attr:`TradingHall.ROWS`, 1, 2,
        3 and 8, the mixed three -- a librarian, a farmer and a fletcher --
        and the twelve, on stone with plains villagers; the twin is the
        mixed three's alone. A hall of 25 stalls is refused, and the
        cleric."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "TradingHall"}
        self.assertEqual(sorted(found), sorted(
            [f"trading_hall_librarian_{n}" for n in ROWS]
            + ["trading_hall_mixed", "trading_hall_twelve", "trading_hall_mixed_twin"]))
        self.assertEqual((TradingHall.ROWS, TradingHall.MOST, len(TradingHall.TWELVE)),
                         (ROWS, 24, 12))
        self.assertEqual(MIXED, ("librarian", "farmer", "fletcher"))
        for case_id, sample in found.items():
            self.assertEqual((sample.casing.name, sample.type),
                             ("minecraft:stone", "minecraft:plains"), case_id)
        with self.assertRaises(NBTError):
            TradingHall(("librarian",) * 25)
        with self.assertRaises(NBTError) as raised:
            TradingHall(("cleric",))
        self.assertIn("cleric", str(raised.exception))

    def test_every_villager_holds_its_profession_at_each_read_in_every_copy(self):
        """Every ``stays`` record of a rule, in all eight frames, held in all
        10 copies with one trace: each stall read after 400 ticks
        (``claims_<i>``) and 600 more (``stays_<i>``) holding exactly one
        villager, the one placed there, of its stall's profession, read at
        once after its wait, 0; no villager in the aisle at ``none_out``.
        Each read waits a fixed time and asks once, never by a window, so a
        record keeps one trace however a villager's claim falls."""
        for case_id, sample in samples().items():
            if case_id in TWINS or owner()[case_id] != "TradingHall":
                continue
            (stays, *_) = sample.scenarios()
            self.assertEqual([step.ticks for step in stays.steps if isinstance(step, Wait)],
                             [400, 600])
            reads = [step for step in stays.steps if isinstance(step, Present)
                     and step.name.startswith(STAYS)]
            self.assertEqual(len(reads), 2 * sample.count)
            for step in reads:
                i = int(step.name.rsplit("_", 1)[1])
                self.assertEqual((step.what, step.count, step.where["nbt"]),
                                 (VILLAGER, 1, {"VillagerData.profession":
                                                profession_id(sample.professions[i])}))
            wanted = hall_measures(sample.count, "stays")
            for record in records_of(case_id, "stays"):
                with self.subTest(case=case_id, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(judged("halls", record).measures, wanted)

    def test_the_mixed_three_keeps_its_professions_through_a_night(self):
        """The mixed three's ``night``, in all eight frames, held in all 10
        copies with one trace: the clock set to 12000 as its first step, its
        three villagers read holding their professions at 400, 7,000,
        13,000, 20,000 and 26,000 ticks -- through a night and a day -- and
        none in the aisle."""
        sample = samples()["trading_hall_mixed"]
        (_, night) = sample.scenarios()
        self.assertEqual(night.name, "night")
        # The clock set once, first, and each mark's reads after a wait
        # that brings the elapsed ticks to it, each asking one villager of
        # its stall's profession.
        self.assertIsInstance(night.steps[0], SetTime)
        self.assertEqual(night.steps[0].time, 12000)
        self.assertEqual([step for step in night.steps[1:] if isinstance(step, SetTime)], [])
        waits = [step.ticks for step in night.steps if isinstance(step, Wait)]
        self.assertEqual([sum(waits[:k + 1]) for k in range(len(waits))],
                         list(NIGHT_MARKS))
        reads = {step.name: step for step in night.steps
                 if isinstance(step, Present) and step.name.startswith("t")}
        self.assertEqual(set(reads), {f"t{mark}_{i}" for mark in NIGHT_MARKS
                                      for i in range(len(MIXED))})
        for name, step in reads.items():
            i = int(name.rsplit("_", 1)[1])
            self.assertEqual((step.what, step.count, step.where["nbt"]),
                             (VILLAGER, 1, {"VillagerData.profession":
                                            profession_id(MIXED[i])}), name)
            self.assertEqual(sample.professions[i], MIXED[i])
        wanted = hall_measures(3, "night")
        found = records_of("trading_hall_mixed", "night")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(record["measures"], wanted)
                self.assertEqual((record["verdict"], record["held"]), ("pass", COPIES))
                self.assertEqual(judged("halls", record).measures, wanted)

    def test_the_twins_middle_villager_never_takes_its_profession(self):
        """The twin, its middle workstation moved into the aisle, failed in
        each of the eight frames with no copy holding and one trace: in
        every frame exactly two failures, the middle stall's -- a farmer's
        -- read at ``claims_1`` and at ``stays_1`` finding no villager of
        its profession, the stalls either side of it holding theirs."""
        twin = samples()["trading_hall_mixed_twin"]
        self.assertEqual(twin.middle, 1)
        cell = twin.stalls[twin.middle]
        farmer = profession_id(MIXED[twin.middle])
        for record in records_of("trading_hall_mixed_twin"):
            with self.subTest(frame=frame_of(record)):
                case = compiled_of(record)
                keys = {step.name: step.where["key"] for step in case.scenario.steps
                        if isinstance(step, Present) and step.where}
                found = failures(record)
                self.assertEqual([(step, at, seen, kind) for step, at, _, seen, kind
                                  in found],
                                 [("claims_1", cell, "0 found", "assertion"),
                                  ("stays_1", cell, "0 found", "assertion")])
                for step, _, asked, _, _ in found:
                    self.assertTrue(asked.startswith(f"1 {VILLAGER} where "), asked)
                    self.assertIn(keys[step], asked)
                    self.assertIn(farmer, asked)
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["measures"]),
                                 ("fail", 0, True, hall_measures(3, "stays")))


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' two tilings of the group, the station's and the
    librarian row's, and the tiling keys of every record of the two
    families."""

    def assertTiling(self, made, units, others, family):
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
        self.assertEqual(tiling.fillings, ())
        for n, circuit in others:
            with self.subTest(family=family, units=n):
                self.assertEqual(circuit.tiling_digest(), digest)
        return digest

    def test_the_stations_tiling_is_counts_1_2_3_and_12_and_4_to_11_share_it(self):
        """Keyed by the station's tiling digest, which every count from 1 to
        12 shares: each count's pin the layout of the sample the catalog
        runs at it, only ``stations`` pinning it; each frame's placed digest
        the turned tiling the code makes; no unit holding an item."""
        self.assertTiling(
            [(n, CartStation(n).circuit()) for n in STATION_UNITS], STATION_UNITS,
            [(n, CartStation(n).circuit()) for n in (4, 6, 11)], "stations")

    def test_the_librarian_rows_tiling_is_counts_1_2_3_and_8_and_others_share_it(self):
        """Keyed by the librarian row's tiling digest, which a row of any
        length shares: its four counts the game ran, only ``halls`` pinning
        it. A mixed hall declares no tiles."""
        def row(n):
            return TradingHall(("librarian",) * n).circuit()
        self.assertTiling([(n, row(n)) for n in ROWS], ROWS,
                          [(n, row(n)) for n in (4, 5, 24)], "halls")
        self.assertIsNone(TradingHall(MIXED).circuit().tiles)
        self.assertIsNone(TradingHall(TradingHall.TWELVE).circuit().tiles)

    def test_the_table_holds_twenty_tilings_two_of_them_the_groups(self):
        """Twenty tilings of the families named up to this group: the
        eighteen before it, each still held by its own group's test, and the
        station's and the librarian row's, which no twin is a count of.
        Counted over those families by name, never as the whole table, so a
        tiling a later group vendors moves nothing here."""
        ours = {CartStation(1).circuit().tiling_digest(),
                TradingHall(("librarian",)).circuit().tiling_digest()}
        self.assertEqual(len(ours), 2)
        before = probe_tests.FAMILIES_BEFORE_GROUP10
        named = before | set(probe_tests.GROUP10_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (18, TILINGS))
        self.assertEqual(upto - earlier, ours)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(TWINS):
            with self.subTest(case=case_id):
                self.assertIsNone(circuits()[case_id].tiles)
                self.assertNotIn(circuits()[case_id].layout_digest(), counted)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a tiled case carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and no filling a
        unit -- and the others' none: the twins, the mixed three and the
        twelve."""
        carried = 0
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    circuit = circuits()[record["rule"]]
                    found = tuple(record.get(key) for key in
                                  ("tiling", "placed_tiling", "tiles", "items"))
                    if circuit.tiles is None:
                        self.assertEqual(found, (None,) * 4)
                        continue
                    carried += 1
                    turned = circuit.turned(Frame((0, 0, 0), record["facing"],
                                                  mirrored=record["mirrored"]))
                    self.assertEqual(found, (circuit.tiling_digest(),
                                             turned.placed_tiling_digest(),
                                             circuit.tiles.count, []))
        # The station's four counts, its two ridden besides, and the row's
        # four, in eight frames.
        self.assertEqual(carried, 8 * (len(STATION_UNITS) + len(RIDDEN_UNITS) + len(ROWS)))


class TiledTests(unittest.TestCase):
    """A station of 6 and a librarian row of 5, which no run made, under the
    shipped tables: ``tiled`` in every frame at any site, since neither
    holds dust or a piston. ``SeededStallsTests`` holds each written
    ``tiled`` by ``Builder.machine``, in the world the seeded run read: the
    scene's sixteen chunks hold no station of 6 and the chunks round it."""

    #: The floor block under each one's local ``(0, 0, 0)``, on the scene's
    #: top course of stone, interior in the station's south frame, and a
    #: site seamed in its west mirrored one.
    AT = (20, FLOOR, 20)

    def test_a_station_of_6_and_a_row_of_5_are_tiled_in_every_frame(self):
        """Each placed in each of the eight frames at :attr:`AT` and at a
        site a whole region off: no verdict pins its layout, and the shipped
        tables prove it ``tiled``, its tiling's counts having passed at that
        frame; the station of 3 and the row of 8 at the same sites ``run``.
        A seamed site is no matter: the verdicts are not positional."""
        seamed = 0
        for made, ran in ((CartStation(6), CartStation(3)),
                          (TradingHall(("librarian",) * 5),
                           TradingHall(("librarian",) * 8))):
            for rule in (made, ran):
                self.assertEqual(bool(sc.verdicts(rule.circuit().layout_digest())),
                                 rule is ran)
                for at in (self.AT, (532, FLOOR, -500)):
                    for facing, mirrored in FRAMES:
                        with self.subTest(rule=repr(rule), at=at, frame=(facing, mirrored)):
                            placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                            found = shipped_proof(placed, facing, mirrored)
                            seamed += found.site_class is None
                            self.assertEqual((found.level, found.game, found.reason),
                                             ("run" if rule is ran else "tiled", GAME, ""),
                                             str(found))
        self.assertGreater(seamed, 0)

    def test_a_hall_of_two_fletchers_is_static_and_not_tiled(self):
        """A hall of two fletchers is no row of librarians and no sample:
        the shipped tables hold nothing of it, and it is ``static``."""
        hall = TradingHall(("fletcher", "fletcher"))
        self.assertEqual(hall.circuit().tiling_digest(),
                         TradingHall(("fletcher",)).circuit().tiling_digest())
        self.assertNotIn(hall.circuit().tiling_digest(), proven.TILINGS)
        placed = hall.turned(Frame(self.AT, "south"))
        self.assertEqual(shipped_proof(placed, "south", False).level, "static")


class PlayTests(unittest.TestCase):
    """What the tenth group's runs taught the shipped play table: the
    powered rail's ``powered``."""

    def test_the_play_table_holds_twenty_two_entries_the_powered_rail_new(self):
        """``proven.PLAYED`` holds the twenty-one entries group 9 left and a
        twenty-second, the powered rail's ``powered``, which every passing
        station record played -- its stops pressed -- and which
        ``group3.PLAYED_LATER`` names; no hall record played anything, and no
        record of a family before the group played a powered rail. The later
        track's group 15 added a twenty-third after it, the beehive's
        ``honey_level``, and its group 17 a twenty-fourth, the red bed's
        ``occupied``, which this pin sets aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:beehive",
                                                   "minecraft:red_bed"}), 22)
        self.assertEqual(proven.PLAYED[POWERED_RAIL], frozenset({"powered"}))
        self.assertIn(POWERED_RAIL, group3.PLAYED_LATER)
        self.assertNotIn(POWERED_RAIL, group3.PLAYED_BEFORE)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault((family, block), set()).update(names)
        self.assertEqual(played, {("stations", POWERED_RAIL): {"powered"}})
        for family in sorted(probe_tests.FAMILIES_BEFORE_GROUP10):
            for record in probe_tests.shipped(f"{family}.json")["cases"]:
                self.assertNotIn(POWERED_RAIL, record["played"] or {},
                                 (family, record["rule"]))


class EarlierTests(unittest.TestCase):
    """The thirty-five families vendored before the group, as they
    stood."""

    def test_the_thirty_five_families_before_stand_as_they_were(self):
        """The thirty-five families named before the group are the committed
        families but the group's two, the later track's group 11's three, its
        group 12's two, its group 13's two, its group 14's three, its group
        15's two, its group 16's two, its group 17's two and its group 18's
        one, each fixture there and naming 26.4; their verdicts are the 1,636
        over 446 the table held after group 9, each group's families adding
        what its own pins count, no layout of theirs pinned by a family of the
        group; and each of their verdicts is one its own family's fixture still
        records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP10
        self.assertEqual(len(before), 35)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP11_FAMILIES)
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
                       probe_tests.GROUP9_FAMILIES):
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


#: The stalls' seeded run, as the steward's G-3 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.STALLS_VENDOR.split("/"))

#: The stations' and the halls' labels, as the stalls' world writes them.
SEEDED_STATIONS = ("station of 3", "station of 6")
SEEDED_HALLS = ("hall of twelve", "row of 5")

#: Each read of the run, in order.
SEEDED_READS = ("first", "halls_1", "halls_2", "st3_away", "st3_home", "st6_away", "last")

#: Where each station's cart rests at each read, by the stop's role: the
#: station of 3 sent away and back, the station of 6 sent away and left.
CART_AT = {"station of 3": {"first": "home", "halls_1": "home", "halls_2": "home",
                           "st3_away": "away", "st3_home": "home", "st6_away": "home",
                           "last": "home"},
           "station of 6": {"first": "home", "halls_1": "home", "halls_2": "home",
                           "st3_away": "home", "st3_home": "home", "st6_away": "away",
                           "last": "away"}}


def _cell(pos) -> tuple:
    """The cell a position stands in, by floor."""
    return tuple(math.floor(float(value)) for value in pos)


class SeededStallsTests(unittest.TestCase):
    """The stalls' seeded run the game made, judged again. The world
    ``bm.stalls_world`` makes -- a copy of the 26.4 fixture, padded, into
    which ``Builder.machine`` wrote the cart station of 3 units (``run``)
    and of 6 (``tiled``), the trading hall of the twelve (``run``) and a
    librarian row of 5 (``tiled``) -- seeded into the game's test server by
    the command ``--make-stalls`` printed and worked in place: both halls
    waited 400 ticks and read, and 600 more and read; the station of 3 sent
    away and home, the station of 6 sent away and left there. The result,
    less its timings, is ``fixtures/machines/seeded/stalls.json``.

    Every entity is read by the cell its position stands in, never an
    offset: a cart rests anywhere in its stop's cell (fact 16), and the
    station of 3's cart was read 0.01 short of its away end block. What
    differs from run to run is the game's -- minted UUIDs, where a villager
    stands and looks in its cell (DESIGN.md, section 6, G-3) -- and none of
    it is asked here.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.stalls_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group10-stalls-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.stalls_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.stalls_command(cls.directory, cls.given,
                                    bm.stalls_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.entities_at = bm._entities_at(cls.args.entity_at, cls.names, parser)
        cls.movers = bm._movers(cls.args.mover)
        cls.same_blocks = bm._sames(cls.args.same_blocks, cls.names, parser,
                                    "--same-blocks")

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.STALLS_VENDOR} is not there: the stalls' seeded run "
                      f"has not been vendored (python tools/bench_machine.py "
                      f"--make-stalls DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def asked(self, **more) -> dict:
        return {"dimension": OVERWORLD, "then": self.then,
                "entities_at": self.entities_at, "movers": self.movers,
                "same_blocks": self.same_blocks, **more}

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
        off and the button put back -- and a snapshot of each box at each
        of the seven reads, and an entity read of each."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(list(self.given), list(SEEDED_STATIONS + SEEDED_HALLS))
        self.assertEqual(self.boxes, [self.given[label]["box"] for label in self.given])
        self.assertEqual(self.names, SEEDED_READS)
        buttons = {cell: self.save.get_block(*cell, dimension=OVERWORLD)
                   for verb, cell in self.then if verb == "press"}
        self.assertEqual(len(buttons), 3)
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
        self.assertEqual(pulls, [cell for cell in presses for _ in range(2)])
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held: the station of 3's cart asked resting at home where it rested
        at away, and a stall of the twelve asked holding a librarian where
        its villager took another profession."""
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **self.asked()), [])
        home = self.given["station of 3"]["cells"]["home"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            entities_at=self.entities_at + [("st3_away", home, CART, True, ())]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("st3_away", found[0])
        self.assertIn(str(home), found[0])
        stall = self.given["hall of twelve"]["cells"]["stalls"][1]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            entities_at=self.entities_at + [
                ("halls_2", stall, VILLAGER, False,
                 (("VillagerData.profession", profession_id("librarian")),))]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("halls_2", found[0])
        self.assertIn(str(stall), found[0])

    def test_each_cart_rests_in_its_stops_cell_at_every_read(self):
        """Each station's box holds exactly one entity at each read, its
        cart, standing in the cell of :data:`CART_AT` and at rest: the
        station of 3's at home, then away after its home press, then home
        after its away press; the station of 6's at home until its press,
        then away, and away at ``last``, where ``--mover`` let it be."""
        found = self.reads()
        for index, label in enumerate(self.given):
            if label not in SEEDED_STATIONS:
                continue
            cells = self.given[label]["cells"]
            for word in self.names:
                with self.subTest(station=label, read=word):
                    ((kind, cell, saved),) = found[(word, index)]
                    self.assertEqual(kind, CART)
                    self.assertEqual(cell, cells[CART_AT[label][word]])
                    motion = [float(value) for value in saved["Motion"]]
                    self.assertLess(math.hypot(motion[0], motion[2]), bm.RESTING_MOTION)

    def test_every_villager_stays_in_its_stall_and_takes_its_profession(self):
        """Each hall's box holds exactly its villagers at every read, one in
        each stall's cell: at ``first`` each unemployed, as written, and at
        every read from ``halls_1`` on -- after 400 ticks, 600 more, and to
        the end -- each holding its stall's profession: the twelve each
        their own, the row of 5 librarians."""
        found = self.reads()
        for index, label in enumerate(self.given):
            if label not in SEEDED_HALLS:
                continue
            machine = self.given[label]
            stalls = machine["cells"]["stalls"]
            words = machine["rule"].professions
            for word in self.names:
                with self.subTest(hall=label, read=word):
                    read = found[(word, index)]
                    self.assertEqual(len(read), len(stalls))
                    by_cell = {cell: saved for kind, cell, saved in read
                               if kind == VILLAGER}
                    self.assertEqual(set(by_cell), set(stalls))
                    for cell, profession in zip(stalls, words):
                        held = str(dict(by_cell[cell]["VillagerData"])["profession"])
                        self.assertEqual(held, profession_id(
                            "none" if word == "first" else profession), cell)

    def test_the_world_holds_a_station_of_6_and_a_row_of_5_written_tiled(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables: the station of 3 and the hall of twelve at
        ``run``, the station of 6 and the row of 5, which no run made, at
        ``tiled``, each in 26.4 and none positional; each station's cart
        written at its home stop, which is where the run found it first."""
        levels = {label: (machine["result"].proof.level, machine["result"].proof.game,
                          machine["positional"])
                  for label, machine in self.given.items()}
        self.assertEqual(levels, {"station of 3": ("run", GAME, False),
                                  "station of 6": ("tiled", GAME, False),
                                  "hall of twelve": ("run", GAME, False),
                                  "row of 5": ("tiled", GAME, False)})
        self.assertEqual(bm.STALLS_LEVELS, {label: level for label, (level, _, _) in levels.items()})
        self.assertEqual(repr(self.given["station of 6"]["rule"]), repr(CartStation(6)))
        self.assertEqual(self.given["row of 5"]["rule"].professions, ("librarian",) * 5)
        for label in SEEDED_STATIONS:
            machine = self.given[label]
            self.assertEqual(tuple(machine["result"].carts),
                             ((machine["cells"]["home"], "written"),), label)
        for label in SEEDED_HALLS:
            self.assertEqual(tuple(self.given[label]["result"].carts), (), label)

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
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared += 1
        self.assertEqual(compared, sum(len(self.result["snapshots"][f"first_{index}"]["cells"])
                                       for index in range(len(self.boxes))))


if __name__ == "__main__":
    unittest.main()
