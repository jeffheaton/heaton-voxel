"""What the game did with the core set's third group, the smelter and the
farms, as the probe vendored it: three rules, each with its twin, in all
eight frames, and the tilings those runs and the sorter's recorded.

``tools/probe_machines.py`` ran each family in the game's own test server
on 2026-12-01 and vendored what each copy did under ``fixtures/machines/``:
``smelters.json``, SmelterArray of one, two and three units and its twin
(``--family smelters``); ``canes.json``, CaneFarm of one, two and three
columns, ``harvest`` at every count and ``staggered`` from two, and its
twin (``--family canes``); and ``gourds.json``, GourdFarm of pumpkins and
of melons at one, two and three units and the pumpkin farm's twin
(``--family gourds``). ``--family sorters`` ran ItemSorter again to record
its tiling, moving no verdict. Every record read here through a trace is
judged again from that trace, against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, once a process
and shared with ``PinTests``. Nothing here starts the game; the fixtures
and ``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case and scenario in eight frames, pinned to its circuit, run in 26.4 at
  DataVersion 5136 with the shipped bench; every rule passing in every
  frame, every copy holding, its wake changing nothing; every twin
  failing, no copy holding.
* ``SmelterTests``: ``first`` 210 exactly in every frame and count, and
  ``all`` 610 at one unit and ``610 + h (n - 1)`` beyond, the hop ``h`` 7
  or 8 by frame, as :data:`HOP` writes it out and
  ``SmelterArray.measures`` works it out; one trace a frame; nothing
  played; the twin failing ``first`` in every copy, its chest empty.
* ``CaneTests``: ``grown`` 31 in ``harvest`` and 24 in ``staggered`` in
  every copy, the harvest counts spreads inside their windows, no rule
  record keeping a trace; what the farm played, the cane's ``age``; the
  twin, which cuts nothing, failing ``first_harvest`` in every copy with
  one trace.
* ``GourdTests``: every pumpkin and melon farm passing in every copy,
  measuring nothing exactly, each named step a spread, no rule record
  keeping or needing a trace; the twin failing at ``cut0_0`` in every
  copy, its stem left attached.
* ``PlayTests``: the shipped play table's one new entry, sugar cane's
  ``age``, taught by the bench's grown cane and the cane farm.
* ``TilingTests``: ``proven.TILINGS`` holding five tilings among its own
  -- the sorter's, the smelter's, the cane farm's, the pumpkin farm's and
  the melon farm's -- each at counts 1, 2 and 3, each count the sample the catalog runs,
  each frame the turned tiling the code makes, and no twin among them;
  every record of the four families carrying the tiling keys of its
  circuit, and every twin's none.
* ``TiledWriteTests``: a four-unit sample of each rule, and a sorter of
  four kinds, ``tiled`` under the shipped tables in all eight frames at an
  interior site, and written so.
"""

from __future__ import annotations

import functools
import json
import os
import unittest

from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.canes import CaneFarm
from heaton_voxel.craft.build.machines.gourds import GourdFarm
from heaton_voxel.craft.build.machines.itemways import ItemSorter
from heaton_voxel.craft.build.machines.proof import proof_of, unit_fillings
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.build.machines.smelters import SmelterArray
from heaton_voxel.craft.geometry import Frame

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group2_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR, MachineSceneCase
else:
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR, MachineSceneCase

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

STONE = "minecraft:stone"

#: The third group's three rules, by the family each is vendored in.
GROUP3 = {"SmelterArray": "smelters", "CaneFarm": "canes", "GourdFarm": "gourds"}

#: The three families, and how many records each holds: every case of
#: every sample, its twin's beside it, in eight frames, one record a
#: scenario -- the smelter's three counts and its twin; the cane farm's
#: three ``harvest`` and two ``staggered`` and its twin's ``harvest``; the
#: gourd farm's six, pumpkin and melon, and the pumpkin twin.
FAMILIES = {"smelters": 32, "canes": 48, "gourds": 56}

#: A case whose layout holds dust or a piston stands every copy at every
#: hash class and sixteen seamed residues, two launches of five repeats;
#: any other, one copy an execution.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The smelter's first ingot in its chest, ticks after the puts, at every
#: count and in every frame: the furnace's 200-tick cook, the hops into
#: and out of it, and the collecting hopper's push (DESIGN.md 4.1).
FIRST = 210

#: Every ingot in at one unit: three cooks of 200 after the first.
ALL_ONE = 610

#: The hop each further unit adds to ``all``, by frame: 7 where the turned
#: collecting line's next hopper comes first in the ``(y, x, z)`` order a
#: placed structure ticks its block entities in, and 8 where it comes last
#: -- as the runs measured it, written out here, never read from the code
#: or the fixture: 617 or 618 at two units, 624 or 626 at three.
HOP = {("south", False): 8, ("west", False): 8, ("north", False): 7,
       ("east", False): 7, ("south", True): 7, ("west", True): 7,
       ("north", True): 8, ("east", True): 8}

#: The cane farm's column 0 three high, ticks after the ``Grow``: 31 in
#: ``harvest`` and 24 in ``staggered``, whose column 0 runs seven random
#: ticks ahead (DESIGN.md 4.2).
CANE_GROWN = {"harvest": 31, "staggered": 24}

#: Each cane scenario's harvest counts, read from the growth as the cut
#: canes reach the chest: a spread, never one tick.
CANE_HARVESTS = {"harvest": ("first_harvest", "second_harvest"),
                 "staggered": ("harvest",)}

#: The fourth kind the sorter of four kinds sorts: a 64-stack item no
#: sample holds.
FOURTH_KIND = "minecraft:copper_ingot"

#: The shipped play table's entries before the third group's runs, the
#: block ids the sixteen name; the runs added one, sugar cane's ``age``.
PLAYED_BEFORE = frozenset({
    "minecraft:comparator", "minecraft:daylight_detector", "minecraft:dropper",
    "minecraft:hopper", "minecraft:iron_trapdoor", "minecraft:lever",
    "minecraft:oak_trapdoor", "minecraft:observer", "minecraft:piston",
    "minecraft:redstone_lamp", "minecraft:redstone_torch",
    "minecraft:redstone_wall_torch", "minecraft:redstone_wire", "minecraft:repeater",
    "minecraft:sticky_piston", "minecraft:stone_button"})
CANE = "minecraft:sugar_cane"

#: The shipped play table's entries that groups after the third added, each
#: held by its own group's ``PlayTests``: the later track's fifth group's
#: waxed copper bulb (``tests/test_group5_runs.py``), and its eighth
#: group's note block and dispenser, whose ``powered`` and ``triggered`` the
#: sequencer's and the show's runs played (``tests/test_group8_runs.py``),
#: and nether wart, whose ``age`` harness H1's self-test
#: ``bench.grow_until_state`` played (``tests/test_group8_runs.py`` holds
#: it, beside the table's size), and the later track's tenth group's powered
#: rail, whose ``powered`` the cart station's runs played
#: (``tests/test_group10_runs.py``), and its fifteenth group's beehive,
#: whose ``honey_level`` the honey station's runs played
#: (``tests/test_group15_runs.py``), and its seventeenth group's red bed,
#: whose ``occupied`` the iron farm's nights played
#: (``tests/test_group17_runs.py``). A group whose runs teach the table a
#: block adds it here, so this group's test still says what the third
#: group's runs left and nothing else.
PLAYED_LATER = frozenset({"minecraft:waxed_copper_bulb", "minecraft:note_block",
                          "minecraft:dispenser", "minecraft:nether_wart",
                          "minecraft:powered_rail", "minecraft:beehive",
                          "minecraft:red_bed"})


def _samples(rule: str) -> tuple:
    entry, = [found for found in catalog.RULES if found.rule == rule]
    return tuple(catalog.samples(entry))


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the third group's three rules, each sample's cases in the
    catalog's order, built once a process."""
    return {rule: tuple((sample, case_id, circuit, scenarios, expect)
                        for sample in _samples(rule)
                        for case_id, circuit, scenarios, expect in sample.cases())
            for rule in GROUP3}


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the three."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def sample_of() -> dict:
    """``{case id: the sample value that makes it}``."""
    return {case_id: sample for made in cases_by_rule().values()
            for sample, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` as the file holds it, parsed once
    a process: a test reads it and changes nothing."""
    with open(os.path.join(MACHINES, f"{family}.json"), encoding="utf-8") as handle:
        return json.load(handle)


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str, scenario: str | None = None) -> list:
    """The raw records of ``case_id`` (of ``scenario`` where named), in the
    fixture's order."""
    family = GROUP3[owner()[case_id]]
    return [record for record in raw(family) if record["rule"] == case_id
            and (scenario is None or record["scenario_name"] == scenario)]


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


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every
    case recorded in eight frames, pinned to its circuit, in 26.4; the
    rules passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id and each of its scenarios, in all eight
        frames -- each record pinned to the unturned circuit it was
        compiled from and standing as many copies as its layout asks:
        2,720 where it holds dust or a piston (both farms and their twins),
        ten where it holds neither (the smelter and its twin)."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP3[rule]].add((case_id, facing, mirrored, scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP3))
        positional = set()
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                for record in raw(family):
                    case = compiled_of(record)
                    copies = POSITIONAL_COPIES if case.positional else ONE_A_RUN
                    self.assertEqual(
                        (record["pin"], record["placed"], record["runs"]["copies"],
                         record["positional"], case.family),
                        (pins[record["rule"]], case.placed, copies, case.positional,
                         family), record["rule"])
                    if case.positional:
                        positional.add(record["rule"])
        self.assertEqual(positional, {rule for rule in owner()
                                      if not rule.startswith("smelter_array")})

    def test_every_record_ran_in_26_4_with_the_shipped_bench(self):
        """Each fixture names 26.4 at DataVersion 5136, the shipped table's
        game, its bench the shipped driver's digest and protocol 2; and
        every record, read through ``scenario.read_cases``, names 26.4."""
        for family in FAMILIES:
            with self.subTest(family=family):
                data = document(family)
                self.assertEqual(
                    (data["family"], data["game"], data["data_version"], data["bench"],
                     data["protocol"]),
                    (family, GAME, DATA_VERSION, proven.BENCH, 2))
                records = sc.read_cases(os.path.join(MACHINES, f"{family}.json"))
                self.assertEqual(len(records), FAMILIES[family])
                self.assertEqual({record.game for record in records}, {GAME})
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), (GAME, DATA_VERSION))

    def test_every_rule_passes_in_every_frame_and_every_twin_fails(self):
        """Every case a rule is expected to pass passed in each of the eight
        frames, every copy holding, its wake changing nothing; every twin's
        failed, no copy holding. Its verdicts, read off the fixture and the
        shipped table alike, are one a frame in ``FRAMES`` order, each
        naming every scenario of the case, run in 26.4 at DataVersion 5136,
        two launches of five repeats -- so a rule's sample written at an
        interior site of a 26.4 world is ``run``."""
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP3[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8 * len(scenarios))
                    for record in found:
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"]),
                            (expect, record["runs"]["copies"] if expect == "pass" else 0,
                             0))
                    pin = circuit.layout_digest()
                    for verdicts in (table[pin], proven.VERDICTS[pin]):
                        self.assertEqual([(v.facing, v.mirrored) for v in verdicts],
                                         list(FRAMES))
                        for verdict in verdicts:
                            self.assertEqual(
                                (verdict.rule, verdict.family, verdict.outcome,
                                 verdict.scenarios, verdict.game, verdict.data_version,
                                 verdict.launches, verdict.repeats,
                                 verdict.classes),
                                (case_id, family, expect,
                                 tuple(s.name for s in scenarios), GAME, DATA_VERSION,
                                 pm.LAUNCHES, pm.REPEATS, proven.ALL_CLASSES))


def smelters() -> dict:
    """``{count: SmelterArray}``, the catalog's three samples."""
    return {sample.count: sample for sample in _samples("SmelterArray")}


class SmelterTests(unittest.TestCase):
    """SmelterArray and its twin as ``smelters.json`` keeps what the game
    did with them."""

    def test_the_samples_are_one_two_and_three_units_of_raw_iron_on_stone(self):
        self.assertEqual(
            [(s.count, s.casing.name, s.ore) for s in smelters().values()],
            [(n, STONE, "minecraft:raw_iron") for n in (1, 2, 3)])

    def test_first_is_210_and_all_the_hop_arithmetic_in_every_frame(self):
        """Every record of every count, in all eight frames: ``first`` 210
        exactly, and ``all`` 610 at one unit and ``610 + h (n - 1)`` beyond,
        :data:`HOP`'s 7 or 8 by frame -- within ``610 + 7 (n - 1) .. 610 +
        8 (n - 1)`` and what ``SmelterArray.measures`` works out for that
        frame; one trace a frame, its measures the record's, no spread; and
        nothing played or changed of the build."""
        self.assertEqual(sorted(HOP), sorted(FRAMES))
        self.assertEqual(sorted(HOP.values()), [7] * 4 + [8] * 4)
        for n, sample in smelters().items():
            for record in records_of(f"smelter_array_{n}"):
                frame = frame_of(record)
                with self.subTest(n=n, frame=frame):
                    wanted = {"first": FIRST, "all": ALL_ONE + HOP[frame] * (n - 1)}
                    self.assertEqual(record["measures"], wanted)
                    self.assertLessEqual(ALL_ONE + 7 * (n - 1), record["measures"]["all"])
                    self.assertLessEqual(record["measures"]["all"], ALL_ONE + 8 * (n - 1))
                    self.assertEqual(sample.measures(Frame((0, 0, 0), frame[0],
                                                           mirrored=frame[1])), wanted)
                    self.assertTrue(record["deterministic"])
                    self.assertIsNone(record["spread"])
                    judgment = judged("smelters", record)
                    self.assertEqual(len(judgment.digests), 1)
                    self.assertEqual(judgment.measures, wanted)
                    self.assertEqual((record["played"], record["build_changes"]), ({}, {}))
        self.assertEqual(SmelterArray(1, casing=STONE).measures(), {"first": FIRST,
                                                                    "all": ALL_ONE})

    def test_the_twin_fails_first_in_every_copy_its_chest_empty(self):
        """The twin, unit 0's ore hopper turned away, failed in each of the
        eight frames with no copy holding and one trace: first at
        ``first``, its chest holding no item when the window closed, and
        nothing measured."""
        sample = smelters()[1]
        for record in records_of("smelter_array_1_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["measures"]),
                                 ("fail", 0, True, {"first": None, "all": None}))
                judgment = judged("smelters", record)
                self.assertEqual(len(judgment.digests), 1)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    first = outcome.failures[0]
                    self.assertEqual((first.step, first.cell, first.found),
                                     ("first", sample.chest, "holds 0 of any item"))


def canes() -> dict:
    """``{count: CaneFarm}``, the catalog's three samples."""
    return {sample.count: sample for sample in _samples("CaneFarm")}


class CaneTests(unittest.TestCase):
    """CaneFarm and its twin as ``canes.json`` keeps what the game did with
    them."""

    def test_grown_is_31_and_24_in_every_copy_and_the_harvests_spread(self):
        """Every rule record, in all eight frames, held in all 2,720
        copies with no trace kept -- its case may differ by chance, since it
        draws on the level's random -- ``grown`` 31 in ``harvest`` and 24
        in ``staggered`` in every copy, its spread that one number, as
        ``CaneFarm.measures`` works it out; and each harvest count a spread
        whose ends differ, inside its window of ``220 + 24 n`` ticks."""
        for n, sample in canes().items():
            arithmetic = sample.measures()
            self.assertEqual(arithmetic, {name: {"grown": grown}
                                          for name, grown in CANE_GROWN.items()
                                          if n >= 2 or name == "harvest"})
            for scenario in arithmetic:
                grown = CANE_GROWN[scenario]
                found = records_of(f"cane_farm_{n}", scenario)
                self.assertEqual(len(found), 8)
                for record in found:
                    with self.subTest(n=n, scenario=scenario, frame=frame_of(record)):
                        self.assertEqual(
                            (record["deterministic"], record["trace"], record["groups"]),
                            (False, None, None))
                        self.assertFalse(pm.deterministic_required(compiled_of(record)))
                        self.assertEqual(record["measures"], {"grown": grown})
                        spread = record["spread"]
                        self.assertEqual(spread["grown"], [grown, grown])
                        for name in CANE_HARVESTS[scenario]:
                            least, most = spread[name]
                            self.assertIsNotNone(least)
                            self.assertIsNotNone(most)
                            self.assertLess(least, most)
                            self.assertLessEqual(most, 220 + 24 * n)

    def test_the_twin_cuts_nothing_and_fails_first_harvest_in_every_copy(self):
        """The twin, every observer watching away from its cane, failed in
        each of the eight frames with no copy holding and one trace, its
        cane grown at 31 as the farm's is: first at ``first_harvest``, its
        chest holding no cane, the second cane never cut."""
        sample = canes()[1]
        for record in records_of("cane_farm_1_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"], record["deterministic"]),
                                 ("fail", 0, True))
                self.assertEqual(record["measures"]["grown"], 31)
                self.assertIsNone(record["measures"]["first_harvest"])
                judgment = judged("canes", record)
                self.assertEqual(len(judgment.digests), 1)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    first = outcome.failures[0]
                    self.assertEqual((first.step, first.cell, first.found),
                                     ("first_harvest", sample.chest, f"holds 0 {CANE}"))


def gourds() -> dict:
    """``{(gourd, count): GourdFarm}``, the catalog's six samples."""
    return {(sample.gourd, sample.count): sample for sample in _samples("GourdFarm")}


class GourdTests(unittest.TestCase):
    """GourdFarm of pumpkins and of melons and the pumpkin farm's twin as
    ``gourds.json`` keeps what the game did with them."""

    def test_the_samples_are_pumpkin_and_melon_at_one_two_and_three(self):
        self.assertEqual(sorted(gourds()),
                         sorted((g, n) for g in ("pumpkin", "melon") for n in (1, 2, 3)))

    def test_every_farm_passes_in_every_copy_measuring_nothing_exactly(self):
        """Every pumpkin and melon farm record, in all eight frames, held in
        all 2,720 copies, its wake changing nothing; none keeps a trace or
        needs one -- each stem fruits when the level's random lets it -- so
        no measure is one number, as ``GourdFarm.measures`` says, and every
        named step is a spread whose least was measured: each unit's
        ``fruited`` and ``cut`` in each round, and a pumpkin farm's
        ``collected``; nothing played or changed of the build."""
        for (gourd, n), sample in gourds().items():
            self.assertEqual(sample.measures(), {})
            named = {f"{step}{k}_{r}" for step in ("fruited", "cut")
                     for k in range(n) for r in range(2)} | {"none_loose"}
            if gourd == "pumpkin":
                named |= {f"collected_{r}" for r in range(2)}
            for record in records_of(f"gourd_farm_{gourd}_{n}"):
                with self.subTest(gourd=gourd, n=n, frame=frame_of(record)):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["runs"]["copies"],
                         record["wake_changes"], record["deterministic"],
                         record["trace"], record["groups"], record["measures"]),
                        ("pass", POSITIONAL_COPIES, POSITIONAL_COPIES, 0, False,
                         None, None, {}))
                    self.assertFalse(pm.deterministic_required(compiled_of(record)))
                    self.assertEqual(set(record["spread"]), named)
                    for name in named:
                        self.assertIsNotNone(record["spread"][name][0], name)
                    self.assertEqual((record["played"], record["build_changes"]), ({}, {}))

    def test_the_twin_fails_at_cut0_0_in_every_copy_its_stem_left_attached(self):
        """The twin, its observer watching up, failed in each of the eight
        frames with no copy holding: its stem fruits and nothing cuts the
        fruit, so every trace it keeps first fails at ``cut0_0``, the stem
        still the attached stem. Its record keeps the traces its listed
        failures were met in, fewer than its copies split into."""
        sample = gourds()[("pumpkin", 1)]
        stem, = sample.stems
        for record in records_of("gourd_farm_pumpkin_1_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"], record["deterministic"],
                                  record["trace"]), ("fail", 0, False, None))
                self.assertGreater(record["groups_met"], len(record["groups"]))
                judgment = vendored_judgment("gourds", record["rule"], record["facing"],
                                             record["mirrored"], record["scenario_name"])
                self.assertTrue(judgment.outcomes)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    first = outcome.failures[0]
                    self.assertEqual((first.step, first.cell), ("cut0_0", stem))
                    self.assertIn("minecraft:attached_pumpkin_stem", first.found)


class PlayTests(unittest.TestCase):
    """What the third group's runs taught the shipped play table."""

    def test_the_one_new_play_is_sugar_canes_age(self):
        """The shipped ``proven.PLAYED`` holds seventeen entries but those
        later groups added (:data:`PLAYED_LATER`): the sixteen it held
        before, and sugar cane's ``age``, exactly, which the bench's grown
        cane and every cane farm record played. No smelter or gourd record
        played anything."""
        self.assertEqual(set(proven.PLAYED) - PLAYED_LATER, PLAYED_BEFORE | {CANE})
        self.assertFalse(PLAYED_LATER & (PLAYED_BEFORE | {CANE}))
        self.assertEqual(proven.PLAYED[CANE], frozenset({"age"}))
        bench = probe_tests.shipped_case(probe_tests.shipped("bench.json"),
                                         "bench.random_tick")
        self.assertEqual(bench["played"].get(CANE), ["age"])
        for family in FAMILIES:
            for record in raw(family):
                if record["verdict"] != "pass":
                    continue
                with self.subTest(family=family, rule=record["rule"],
                                  frame=frame_of(record)):
                    wanted = {CANE: ["age"]} if family == "canes" else {}
                    self.assertEqual(record["played"], wanted)


def tiled_samples() -> dict:
    """``{name: (samples of counts 1, 2 and 3, fillings)}`` for the five
    tilings the runs recorded: the sorter's, whose units hold its kinds,
    and the smelter's and the farms', whose units hold no item of a
    class."""
    sorters = _samples("ItemSorter")
    found = {"sorter": (sorters, tuple(sorted(
        {filling for sorter in sorters for filling in unit_fillings(sorter.circuit())})))}
    found["smelter"] = (tuple(smelters().values()), ())
    found["cane"] = (tuple(canes().values()), ())
    for gourd in ("pumpkin", "melon"):
        found[gourd] = (tuple(gourds()[(gourd, n)] for n in (1, 2, 3)), ())
    return found


class TilingTests(unittest.TestCase):
    """``proven.TILINGS`` as the runs composed it, and the tiling keys of
    every record it was composed from."""

    def test_the_shipped_table_holds_five_tilings_each_at_counts_1_2_and_3(self):
        """Five tilings among the shipped table's, one each for the sorter,
        the smelter, the cane farm, the pumpkin farm and the melon farm:
        each keyed by its samples' tiling digest, which counts 1, 2 and 3
        share, the five keys distinct; each count the layout of the sample
        the catalog runs at it; each frame the turned tiling the code makes;
        the sorter's fillings its three kinds, one a unit, and the rest
        none. No twin of the four rules is among the five: a twin declares
        no tiles, and no twin's layout is a count of any of them. The table
        may hold the tilings of rules vendored after these
        (``tests/test_group4_runs.py`` holds the flying machine's six and
        the whole table's count), so this holds its own five among them and
        no more."""
        samples = tiled_samples()
        keys = set()
        for name, (made, fillings) in samples.items():
            with self.subTest(tiling=name):
                one = made[0].circuit()
                digest = one.tiling_digest()
                self.assertEqual({sample.circuit().tiling_digest() for sample in made},
                                 {digest})
                tiling = proven.TILINGS[digest]
                self.assertEqual(tiling.counts, tuple(
                    (n, sample.circuit().layout_digest())
                    for n, sample in zip((1, 2, 3), made)))
                self.assertEqual(tiling.placed, tuple(
                    (facing, mirrored, one.turned(Frame((0, 0, 0), facing,
                                                        mirrored=mirrored))
                     .placed_tiling_digest()) for facing, mirrored in FRAMES))
                self.assertEqual(tiling.fillings, fillings)
                keys.add(digest)
        self.assertEqual(len(keys), 5)
        self.assertLessEqual(keys, set(proven.TILINGS))
        self.assertEqual(samples["sorter"][1], (("minecraft:gold_ingot",),
                                                ("minecraft:iron_ingot",),
                                                ("minecraft:redstone",)))
        counted = {pin for digest in keys for _, pin in proven.TILINGS[digest].counts}
        self.assertEqual(len(counted), 15)
        twins = [circuit for made in cases_by_rule().values()
                 for _, case_id, circuit, _, expect in made if expect == "fail"]
        twins += [circuit for sorter in _samples("ItemSorter")
                  for _, circuit, _, expect in sorter.cases() if expect == "fail"]
        self.assertEqual(len(twins), 4)
        for twin in twins:
            self.assertIsNone(twin.tiles, twin.name)
            self.assertNotIn(twin.layout_digest(), counted, twin.name)

    def test_every_record_carries_its_circuits_tiling_keys(self):
        """Every record of ``smelters``, ``canes``, ``gourds`` and
        ``sorters`` carries ``tiling``, ``placed_tiling``, ``tiles`` and
        ``items`` where its circuit declares tiles -- its tiling digest,
        the turned circuit's at the record's frame, its count of units and
        each unit's fillings -- and every twin's record none of them."""
        circuits = {case_id: circuit for made in cases_by_rule().values()
                    for _, case_id, circuit, _, _ in made}
        circuits.update({case_id: circuit for sorter in _samples("ItemSorter")
                         for case_id, circuit, _, _ in sorter.cases()})
        carried = 0
        for family in (*FAMILIES, "sorters"):
            for record in raw(family):
                with self.subTest(family=family, rule=record["rule"],
                                  frame=frame_of(record)):
                    circuit = circuits[record["rule"]]
                    found = tuple(record.get(key) for key in
                                  ("tiling", "placed_tiling", "tiles", "items"))
                    if circuit.tiles is None:
                        self.assertEqual(found, (None,) * 4)
                        continue
                    turned = circuit.turned(Frame((0, 0, 0), record["facing"],
                                                  mirrored=record["mirrored"]))
                    self.assertEqual(found, (
                        circuit.tiling_digest(), turned.placed_tiling_digest(),
                        circuit.tiles.count,
                        [list(filling) for filling in unit_fillings(circuit)]))
                    carried += 1
        # The smelter's 24, the cane farm's 40, the gourd farm's 48 and the
        # sorter's 24: every record but the twins'.
        self.assertEqual(carried, 24 + 40 + 48 + 24)


#: The four-unit samples, and the sorter of four kinds, that no run made:
#: each written ``tiled`` by the shipped tables alone.
FOUR = {
    "smelter": SmelterArray(4, casing=STONE),
    "cane": CaneFarm(4, casing=STONE),
    "pumpkin": GourdFarm(4, gourd="pumpkin", casing=STONE),
    "melon": GourdFarm(4, gourd="melon", casing=STONE),
    "sorter": ItemSorter(ItemSorter.SAMPLE + (FOURTH_KIND,), casing=STONE),
}

#: The frame each is written in by ``TiledWriteTests``, so that between
#: them four turns are written, two mirrored.
WRITE_FRAMES = {"smelter": ("south", False), "cane": ("west", True),
                "pumpkin": ("north", False), "melon": ("east", True),
                "sorter": ("west", False)}


def shipped_proof(placed, facing: str, mirrored: bool):
    """``proof_of`` over the shipped tables -- verdicts, classes and
    tilings, none patched -- for ``placed`` at its site in a 26.4 world, as
    ``Builder.machine`` looks one up before it reads a chunk."""
    low, high = placed.box(volume=False)
    return proof_of(placed.layout_digest(), facing=facing, mirrored=mirrored,
                    placed=placed.placed_digest(), reference=low,
                    size=tuple(top - bottom + 1 for bottom, top in zip(low, high)),
                    world_version=DATA_VERSION, class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(),
                    tiles=(placed.tiles.count, unit_fillings(placed)))


class TiledWriteTests(MachineSceneCase):
    """Four units of each rule, and four kinds of the sorter, under the
    shipped tables: ``tiled``, the proof the tilings earn."""

    #: The floor block under each one's local ``(0, 0, 0)``, on the scene's
    #: top course of stone, at an interior site in every frame.
    AT = (20, FLOOR, 20)

    def test_each_is_tiled_in_all_eight_frames_at_an_interior_site(self):
        """Each of the five, placed at :attr:`AT` in each of the eight
        frames, stands at an interior site, no verdict pins its layout, and
        the shipped tables prove it ``tiled``: its counts 1, 2 and 3 each
        passed at that frame, and its units hold what passed."""
        for name, rule in FOUR.items():
            made = rule.circuit()
            self.assertEqual(made.tiles.count, 4)
            self.assertEqual(sc.verdicts(made.layout_digest()), ())
            for facing, mirrored in FRAMES:
                with self.subTest(rule=name, frame=(facing, mirrored)):
                    placed = rule.turned(Frame(self.AT, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertIsNotNone(found.site_class)
                    self.assertEqual((found.level, found.game, found.reason),
                                     ("tiled", GAME, ""), str(found))

    def test_each_is_written_tiled_and_left_as_written(self):
        """Each of the five written by ``Builder.machine`` under the shipped
        tables in a 26.4 world, in one frame each: proof ``tiled``, every
        cell as planned, and ``finish()`` finding nothing of it and every
        cell left as written."""
        doorsteps = {"smelter": lambda rule: (rule.count, -1, 1),
                     "pumpkin": lambda rule: (3 * rule.count, -1, 2),
                     "melon": lambda rule: (3 * rule.count, -1, 2)}
        for name, rule in FOUR.items():
            facing, mirrored = WRITE_FRAMES[name]
            with self.subTest(rule=name, frame=(facing, mirrored)):
                _, save = self.scene()
                b = Builder(save)
                placed = rule.turned(Frame(self.AT, facing, mirrored=mirrored))
                if name in doorsteps:
                    kwargs = {"doorstep": placed.world_cell(doorsteps[name](rule))}
                else:
                    kwargs = {"walk": False}
                result = b.machine(placed, **kwargs)
                self.assertEqual(result.proof.level, "tiled", str(result.proof))
                planned = placed.world_cells()
                self.assertEqual(result.written + result.already, len(planned))
                for cell, state in planned.items():
                    self.assertEqual(save.get_block(*cell).canonical(), state, cell)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual((finished.machines, finished.machines_not_at_rest,
                                  finished.machines_checked), ([], [], 1))
                self.assertEqual(placed.verify(save, at_rest=True), [])


if __name__ == "__main__":
    unittest.main()
