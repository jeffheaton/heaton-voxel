"""What the game did with the later track's thirteenth group, a water
elevator and a field the water harvests, as the probe vendored it:
BubbleElevator (``--family elevators``) and WaterHarvestField (``--family
fields``), each in all eight frames, and the seeded run of the field and
two elevators written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did: the steward's G-1 wrote
``fixtures/machines/elevators.json``, the elevator at rises 3, 4 and 5 and
its twin at 3; G-2 wrote ``fixtures/machines/fields.json``, the field in
wheat -- asked ``harvest`` and ``unconverted`` -- carrots and potatoes and
the wheat field's twin; and G-3 wrote ``fixtures/machines/seeded/floods.json``.
Every record of the two families is judged again from its own trace,
against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, once a process
and shared with ``PinTests``. Nothing here starts the game; the fixtures
and ``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4.1 at
  DataVersion 5141 with the frozen driver; the elevator not positional, 10
  copies at ten interior classes, the field positional, 2,720 copies at
  every class and sixteen seamed residues; every rule passing in every
  frame, every copy holding, its wake changing nothing; every twin
  failing, no copy holding; the shipped table holding the group's 64
  verdicts over 8 layouts, 1,964 over 487 in all.
* ``ElevatorTests``: the elevator's ticks as the game gave them, which its
  ``arithmetic()`` is, written out here; its riders swept, one a ride a
  copy; its twin failing at ``risen`` in every copy.
* ``FieldTests``: the field's ticks, the same in every copy of every
  frame; its drops chance, so no passing record keeps a trace; its twin
  failing at ``flooded`` in every copy, its buckets lying on the crops.
* ``TilingTests``: the elevator's tiling at rises 3, 4 and 5, 26 over the
  families named up to the group, and the field none.
* ``TiledTests``: an elevator of rise 6 to 32, which no run made, ``tiled``
  under the shipped tables, and the field ``run`` at an interior site in
  every frame, ``static`` at a seamed one and in a plant or casing the
  game did not run.
* ``PlayTests``: the play table still at twenty-two entries before the beehive
  the later track's group 15 taught it, and the casing classes as phase 3 left
  them.
* ``EarlierTests``: the forty-two families vendored before the group
  standing as they were in the shipped table.
* ``SeededFloodsTests``: ``fixtures/machines/seeded/floods.json``, the
  seeded run of G-3, judged again over the world ``bm.floods_world``
  makes now, through :func:`masked` wherever the record is compared whole.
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
from heaton_voxel.craft.build.machines.fields import WaterHarvestField
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.proof import proof_of, unit_fillings
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.build.machines.shafts import BubbleElevator
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group12_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_bench_machine as bench_tests
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR
    from tests.test_motion_rigs import SLICE_MET
else:
    import test_bench_machine as bench_tests
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR
    from test_motion_rigs import SLICE_MET

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment
MINTED = bench_tests.MINTED
without_minted_uuids = bench_tests.without_minted_uuids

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

#: The thirteenth group's two rules, by the family each is vendored in.
GROUP13 = {"BubbleElevator": "elevators", "WaterHarvestField": "fields"}

#: The two families, and how many records each holds, one a case's scenario
#: a frame: the elevator's ``ride`` at rises 3, 4 and 5 and its twin's at 3,
#: four cases in eight frames; the field's ``harvest`` in wheat, carrots and
#: potatoes, the wheat field's ``unconverted`` and its twin's ``harvest``,
#: five in eight frames.
FAMILIES = {"elevators": 32, "fields": 40}

#: The scenarios each family's cases are asked.
SCENARIOS = {"elevators": {"ride"}, "fields": {"harvest", "unconverted"}}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame, the wheat field's two scenarios in one: four for the
#: elevator, four for the field.
LAYOUTS, VERDICTS = 4 + 4, 8 * (4 + 4)

#: The shipped table's size before the group -- group 12's -- and after it.
BEFORE, AFTER = (1900, 479), (1964, 487)

#: How many tilings the shipped table holds after the group: the
#: twenty-five before it and the elevator's. The field is of fixed size.
TILINGS = 26

#: The elevator holds neither dust nor a piston, so every case of it ran one
#: copy an execution at an interior class the probe drew, two launches of
#: five repeats; the field holds dust, so it ran at all 256 classes and 16
#: seamed residues an execution.
COPIES = pm.LAUNCHES * pm.REPEATS
POSITIONAL_COPIES = COPIES * (256 + pm.SEAMS)

#: The interior classes the probe stood every copy of the elevator at, one
#: an execution, the ten it draws for every family that is not positional,
#: as ``tests/test_group12_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: the elevator's at rise 3, the field's in wheat.
TWINS = {"bubble_elevator_3_twin", "water_harvest_field_wheat_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The elevator's rises the game ran, and the field's plants.
RISES = (3, 4, 5)
PLANTS = ("wheat", "carrots", "potatoes")

#: The ticks from each rider's spawn to its count at the head of the up
#: shaft (``risen``) and at the foot of the down shaft (``sunk``), as G-1
#: vendored them in every copy of every frame, by rise: DESIGN.md section
#: 6's 9 and 12, 11 and 15, 13 and 19, written out here, never read from
#: the code. ``stays_up`` and ``stays_down`` were met at once, 0.
RIDES = {3: (9, 12), 4: (11, 15), 5: (13, 19)}

#: The field's measures every copy of every frame gave, as G-2 vendored
#: them: row 0's source 4 ticks after the pull, the far row's flow 39, the
#: sources taken 4 after the second pull and the bed still 44 after it;
#: each read of the chest -- its counts ``crop`` and, in wheat, ``seeds``,
#: in potatoes ``poisonous`` -- and ``none_left`` taken once, the scenario's
#: wait of 3,200 ticks after the lever's fourth use. ``carried`` is no
#: measure: when the last drop left the bed is chance.
FIELD_MEASURES = {"flooded": 4, "reached": 39, "taken": 4, "dry": 44,
                  "crop": 3200, "none_left": 3200}
FIELD_READS = {"wheat": {"seeds": 3200}, "carrots": {},
               "potatoes": {"poisonous": 3200}}

#: How long after the pull the last item left the bed, the fields' one
#: chance measure, over every copy of every passing record: 59 ticks at the
#: soonest and 78 at the latest, which every record's latest was.
CARRIED = (59, 78)

#: How many groups of copies a failing record whose trace is chance keeps:
#: ``CHANCE_GROUPS``, one an execution, each 272 copies.
TWIN_GROUPS = pm.CHANCE_GROUPS

#: What each passing record played, the field's lever and nothing else.
PLAYED = {"elevators": {}, "fields": {"minecraft:lever": ["powered"]}}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the thirteenth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP13:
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
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` of one of the group's own two
    families as the file holds it, parsed once a process from the bytes
    ``probe_tests.committed`` holds: a test reads it and changes nothing."""
    if family not in FAMILIES:
        raise KeyError(f"{family} is no family of the thirteenth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str, scenario: str = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named,
    in the fixture's order."""
    family = GROUP13[owner()[case_id]]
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


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


def shipped_proof(placed, facing: str, mirrored: bool):
    """``proof_of`` over the shipped tables -- verdicts, classes and
    tilings, none patched -- for ``placed`` at its site in a 26.4.1 world,
    as ``tests/test_group3_runs.py``'s ``shipped_proof`` asks it, but for a
    circuit of no tiles too, which the field is."""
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


def site_class(placed):
    """The placed circuit's site's hash class, None at a seamed site."""
    low, high = placed.box(volume=False)
    return sc.site_class(placed.corner(),
                         tuple(top - bottom + 1 for bottom, top in zip(low, high)))


def field_measures(plant: str) -> dict:
    """The measures a passing field record keeps in ``plant``."""
    return {**FIELD_MEASURES, **FIELD_READS[plant]}


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4.1; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rule's catalog samples
        make -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from:
        the elevator not positional, ten copies at the ten interior classes
        of :data:`CLASSES` and no seamed residue; the field positional,
        2,720 copies at every class and sixteen seamed residues."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP13[rule]].add((case_id, facing, mirrored,
                                                   scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP13))
        self.assertEqual(set(owner()), (
            {f"bubble_elevator_{rise}" for rise in RISES}
            | {f"water_harvest_field_{plant}" for plant in PLANTS} | TWINS))
        self.assertEqual(len(owner()), LAYOUTS)
        self.assertEqual(len(set(pins.values())), LAYOUTS)
        for family, count in FAMILIES.items():
            positional = family == "fields"
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(len(set(found)), count)
                self.assertEqual(set(found), wanted[family])
                self.assertEqual({r["scenario_name"] for r in raw(family)},
                                 SCENARIOS[family])
                for record in raw(family):
                    case = compiled_of(record)
                    self.assertEqual(
                        (record["pin"], record["placed"], record["positional"],
                         case.positional, case.family),
                        (pins[record["rule"]], case.placed, positional, positional,
                         family), record["rule"])
                    self.assertEqual(record["runs"],
                                     {"copies": POSITIONAL_COPIES if positional
                                      else COPIES, "launches": pm.LAUNCHES,
                                      "repeats": pm.REPEATS}, record["rule"])
                    if positional:
                        self.assertEqual((record["classes"], len(record["seams"])),
                                         ("all", pm.SEAMS), record["rule"])
                    else:
                        self.assertEqual((record["classes"], record["seams"]),
                                         (CLASSES, []), record["rule"])
        self.assertEqual({(record["rule"], record["scenario_name"]) for record
                          in raw("fields") if record["scenario_name"] != "harvest"},
                         {("water_harvest_field_wheat", "unconverted")})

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
                self.assertTrue(proven.BENCH.startswith("65a6f7373fb8"))
                records = sc.read_cases(os.path.join(MACHINES, f"{family}.json"))
                self.assertEqual(len(records), FAMILIES[family])
                self.assertEqual({record.game for record in records}, {GAME})
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), (GAME, DATA_VERSION))

    def test_every_rule_passes_in_every_frame_and_every_twin_fails(self):
        """Every case a rule is expected to pass passed, in each of its
        scenarios, in each of the eight frames, every copy holding, its
        wake changing nothing -- the elevator with one trace, though its
        spawns make its trace chance, the field with none, its drops chance
        -- and every twin's failed, no copy holding, its wake changing
        nothing. Its verdicts, read off the fixture and the shipped table
        alike, are one a frame in ``FRAMES`` order, carrying every scenario
        of the case -- the wheat field's ``harvest`` and ``unconverted`` in
        one -- each run in 26.4.1 at DataVersion 5141, two launches of five
        repeats."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP13[rule]
            positional = family == "fields"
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
                            (expect, held, 0, not positional, {}))
                        case = compiled_of(record)
                        self.assertTrue(pm.trace_by_chance(case))
                        self.assertFalse(pm.deterministic_required(case))
                        if positional:
                            self.assertIsNone(record["trace"])
                            if expect == "pass":
                                self.assertIsNone(record["groups"])
                                self.assertEqual(judged(family, record).outcomes, ())
                                continue
                            self.assertEqual(len(record["groups"]), TWIN_GROUPS)
                            for group in record["groups"]:
                                self.assertEqual(
                                    (group["copies"], group["classes"],
                                     len(group["seams"]), len(group["executions"])),
                                    (256 + pm.SEAMS, "all", pm.SEAMS, 1))
                        else:
                            self.assertIsNotNone(record["trace"])
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.wake_changes),
                            (expect, copies, held, 0))
                        if not positional:
                            self.assertTrue(judgment.deterministic)
                            self.assertEqual(judgment.digests, (record["trace"],))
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

    def test_each_record_planned_what_its_case_plans_and_played_what_it_plays(self):
        """Each elevator record planned its entities and nothing else, and
        its sweep found its two riders alive in its claim at the end in
        every copy, nothing fresh and nothing alive after it, no
        containment finding -- gate 9's ``32 cases contained, 0 tripped as
        built``; each field record planned the clock alone, the wheat
        field's ``unconverted`` its environment besides, and carries no
        containment, since it plans no entities. Each passing record names
        what :data:`PLAYED` writes out and changed nothing of the build, in
        its trace judged again where it keeps one; a twin's names neither,
        as ``null``."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], scenario=record["scenario_name"],
                                  frame=frame_of(record)):
                    case = compiled_of(record)
                    if family == "elevators":
                        self.assertEqual(record["plan"], {"entities": True})
                        self.assertEqual(record["containment"], {
                            "swept": {"alive": 0, "fresh": {},
                                      "keyed": {stock.RIDER: 2 * COPIES}},
                            "trips": []})
                        self.assertTrue(case.scenario.entities)
                        self.assertEqual(case.scenario.plan.trips, ())
                        self.assertFalse(pm._alone(case))
                    else:
                        plan = {"clock": True}
                        if record["scenario_name"] == "unconverted":
                            plan["environment"] = "no_conversion"
                        self.assertEqual(record["plan"], plan)
                        self.assertNotIn("containment", record)
                        self.assertFalse(case.scenario.entities)
                        self.assertTrue(pm._alone(case))
                    if record["verdict"] == "fail":
                        self.assertEqual((record["played"], record["build_changes"]),
                                         (None, None))
                        continue
                    self.assertEqual((record["played"], record["build_changes"]),
                                     (PLAYED[family], {}))
                    if family == "elevators":
                        found = judged(family, record)
                        self.assertEqual((found.played, found.build_changes), ({}, {}))
        self.assertEqual(
            sum(1 for record in raw("elevators")
                if compiled_of(record).scenario.entities), FAMILIES["elevators"])

    def test_the_shipped_table_holds_the_groups_64_verdicts_over_8_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its eight layouts -- each a case of the two families' and pinned by
        one family alone -- and the 1,900 over 479 before them, counted over
        the families named before the group: 1,964 verdicts over 487 layouts
        over the families named up to it, and twenty-six tilings; the casing
        classes as phase 3 left them."""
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
        self.assertEqual(by_family, {"elevators": (32, 4), "fields": (32, 4)})
        before = probe_tests.FAMILIES_BEFORE_GROUP13
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP12, BEFORE)
        self.assertEqual(probe_tests.GROUP13_FAMILIES, by_family)
        self.assertEqual(probe_tests.GROUP13_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.AFTER_GROUP13,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP13, AFTER)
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
        self.assertEqual(len([found for found in proven.CLASSES.values()
                              if {verdict.family for member in found.members
                                  for verdict in proven.VERDICTS[member]} <= named]), 2)


class ElevatorTests(unittest.TestCase):
    """BubbleElevator and its twin as ``elevators.json`` keeps what the
    game did with them."""

    def test_the_samples_are_rises_3_4_and_5_and_2_and_33_are_refused(self):
        """The samples are the elevator at :attr:`BubbleElevator.UNITS`,
        rises 3, 4 and 5, the twin made by the sample at 3, in the catalog's
        order; a rise of 2 or 33 is refused, naming its limits. It has no
        casing."""
        samples = [sample for sample, _, _, _, _ in cases_by_rule()["BubbleElevator"]]
        self.assertEqual(samples, [BubbleElevator(3)] + [BubbleElevator(rise)
                                                         for rise in RISES])
        self.assertEqual((BubbleElevator.UNITS, BubbleElevator.LEAST, BubbleElevator.MOST,
                          BubbleElevator.TWIN_RISE), (RISES, 3, 32, 3))
        self.assertIsNone(BubbleElevator(3).casing)
        for rise in (2, 33):
            with self.subTest(rise=rise), self.assertRaises(NBTError):
                BubbleElevator(rise)

    def test_every_elevator_carries_its_riders_at_the_ticks_the_game_gave(self):
        """Every passing record keeps the measures :data:`RIDES` writes out
        -- each rider counted at the head of the up shaft 9, 11 and 13 ticks
        after its spawn at rises 3, 4 and 5, at the foot of the down shaft
        12, 15 and 19, and both still there 200 ticks later, met at once --
        in every frame, which is the rule's ``arithmetic()`` and its
        ``measures()``, each within its ``bound()``; its trace judged again
        gives the same."""
        arithmetic = BubbleElevator.arithmetic()
        self.assertEqual(dict(arithmetic), RIDES)
        for rise in RISES:
            risen, sunk = RIDES[rise]
            wanted = {"risen": risen, "sunk": sunk, "stays_up": 0, "stays_down": 0}
            self.assertEqual(BubbleElevator(rise).measures(),
                             {"ride": {"risen": risen, "sunk": sunk}})
            self.assertLess(max(risen, sunk), BubbleElevator(rise).bound())
            for record in records_of(f"bubble_elevator_{rise}"):
                with self.subTest(rise=rise, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(judged("elevators", record).measures, wanted)
        self.assertEqual(BubbleElevator(8).measures(), {})

    def test_the_twin_lifts_nothing_and_fails_at_risen_in_every_copy(self):
        """The twin, its up shaft on magma, fails in every copy of every
        frame at ``risen`` -- no rider at the head of the up shaft -- and so
        at ``stays_up``, and at nothing else: the down shaft sank its rider
        at rise 3's 12 ticks, as the rule's does, its wake changed nothing
        and its water stood as it did at rest."""
        for record in records_of("bubble_elevator_3_twin"):
            with self.subTest(frame=frame_of(record)):
                (outcome,) = judged("elevators", record).outcomes
                self.assertFalse(outcome.held)
                self.assertEqual([f.step for f in outcome.failures], ["risen", "stays_up"])
                first = outcome.failures[0]
                self.assertEqual((first.cell, first.found), ((0, 3, 0), "0 found"))
                self.assertIn(stock.RIDER, first.asked)
                self.assertEqual(record["measures"],
                                 {"risen": None, "sunk": RIDES[3][1], "stays_up": 0,
                                  "stays_down": 0})
                (group,) = record["groups"]
                self.assertEqual((group["trace"], group["copies"], group["classes"],
                                  group["seams"]),
                                 (record["trace"], COPIES, CLASSES, []))


class FieldTests(unittest.TestCase):
    """WaterHarvestField and its twin as ``fields.json`` keeps what the
    game did with them."""

    def test_the_samples_are_wheat_carrots_and_potatoes_on_stone(self):
        """The samples are the field in :attr:`WaterHarvestField.SAMPLES`,
        wheat, carrots and potatoes, on stone, the twin made by the wheat
        field, in the catalog's order; beetroots is no sample and runs
        nothing; nether wart is refused."""
        samples = [sample for sample, _, _, _, _ in cases_by_rule()["WaterHarvestField"]]
        self.assertEqual(samples, [WaterHarvestField(f"minecraft:{plant}")
                                   for plant in ("wheat", "wheat", "carrots",
                                                 "potatoes")])
        self.assertEqual(WaterHarvestField.SAMPLES,
                         tuple(f"minecraft:{plant}" for plant in PLANTS))
        self.assertEqual({sample.casing.name for sample in samples}, {"minecraft:stone"})
        self.assertEqual(WaterHarvestField("minecraft:beetroots").cases(), ())
        with self.assertRaises(NBTError):
            WaterHarvestField("minecraft:nether_wart")

    def test_every_field_floods_and_drains_at_the_ticks_the_game_gave(self):
        """Every passing record of each plant, ``harvest`` and the wheat
        field's ``unconverted`` alike, keeps the measures
        :func:`field_measures` writes out, with no spread among its copies
        but ``carried``, which every record holds between :data:`CARRIED`'s
        59 and 78 ticks, its latest 78: the same with the game's source
        conversion on or off. The flood's four are the rule's
        ``measures()``."""
        for plant in PLANTS:
            wanted = field_measures(plant)
            self.assertEqual(WaterHarvestField(f"minecraft:{plant}").measures(),
                             {scenario.name: {name: wanted[name] for name in
                                              ("flooded", "reached", "taken", "dry")}
                              for scenario in WaterHarvestField(
                                  f"minecraft:{plant}").scenarios()})
            for record in records_of(f"water_harvest_field_{plant}"):
                with self.subTest(plant=plant, scenario=record["scenario_name"],
                                  frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    spread = dict(record["spread"])
                    low, high = spread.pop("carried")
                    self.assertEqual(spread, {name: [ticks, ticks]
                                              for name, ticks in wanted.items()})
                    self.assertLessEqual(CARRIED[0], low)
                    self.assertEqual(high, CARRIED[1])
        lows = [record["spread"]["carried"][0] for plant in PLANTS
                for record in records_of(f"water_harvest_field_{plant}")]
        self.assertEqual(min(lows), CARRIED[0])

    def test_a_passing_field_record_keeps_no_trace_however_its_copies_split(self):
        """Every rule record of ``fields.json`` passed in all 2,720 copies
        with no trace kept -- ``deterministic`` false, ``trace`` and
        ``groups`` null -- so the fixture holds nothing of where each copy's
        drops fell; each case judged on its assertions, its chest's counts
        ranges and its scenario setting the clock."""
        for plant in PLANTS:
            for record in records_of(f"water_harvest_field_{plant}"):
                with self.subTest(plant=plant, scenario=record["scenario_name"],
                                  frame=frame_of(record)):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["deterministic"],
                         record["trace"], record["groups"]),
                        ("pass", POSITIONAL_COPIES, False, None, None))
                    self.assertNotIn("travels", record)
                    self.assertNotIn("groups_met", record)
                    steps = compiled_of(record).scenario.steps
                    self.assertTrue(any(isinstance(step, sc.SetTime) for step in steps))
                    self.assertTrue(any(isinstance(step, sc.Holds)
                                        and step.at_most is not None for step in steps))

    def test_the_twin_lays_no_water_and_fails_at_flooded_in_every_copy(self):
        """The twin, every dispenser holding an empty bucket, fails in every
        copy of every frame first at ``flooded`` -- row 0's first crop still
        ripe wheat -- then at ``reached``, at ``carried``, its eight buckets
        lying on the crops, at ``taken``, at every dispenser holding no
        water bucket, at every crop cell standing, and at its chest's
        ``crop`` and ``seeds`` and the ``none_left`` after them, in each of
        its ten groups of 272 copies alike."""
        for record in records_of("water_harvest_field_wheat_twin"):
            with self.subTest(frame=frame_of(record)):
                judgment = judged("fields", record)
                self.assertEqual(len(judgment.outcomes), TWIN_GROUPS)
                steps = {tuple(f.step for f in outcome.failures)
                         for outcome in judgment.outcomes}
                self.assertEqual(len(steps), 1)
                (names,) = steps
                self.assertEqual(names[:4], ("flooded", "reached", "carried", "taken"))
                self.assertEqual(names[-3:], ("crop", "seeds", "none_left"))
                self.assertEqual(sum(name.startswith("holds #") for name in names), 8)
                self.assertEqual(sum(name.startswith("expect #") for name in names), 64)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    first, _, carried = outcome.failures[:3]
                    self.assertEqual((first.cell, first.found),
                                     ((0, 1, 0), "minecraft:wheat[age=7]"))
                    self.assertEqual(carried.found, "8 of any item lying loose")
                self.assertEqual(
                    {name: record["measures"][name]
                     for name in ("flooded", "reached", "carried", "taken", "dry")},
                    dict.fromkeys(("flooded", "reached", "carried", "taken", "dry")))


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' one tiling of the group, the elevator's, and the
    tiling keys of every record of the two families."""

    def test_the_elevators_tiling_is_rises_3_4_and_5_and_6_to_32_share_it(self):
        """Keyed by the elevator's tiling digest, counts 1, 2 and 3 its rises
        3, 4 and 5 -- one level of its shafts a count -- which an elevator
        of any rise shares, only ``elevators`` pinning it; each frame's
        placed digest the turned tiling the code makes; no unit holding an
        item."""
        made = [(rise - 2, BubbleElevator(rise).circuit()) for rise in RISES]
        digest = made[0][1].tiling_digest()
        self.assertEqual({circuit.tiling_digest() for _, circuit in made}, {digest})
        self.assertEqual([circuit.tiles.count for _, circuit in made], [1, 2, 3])
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple((n, circuit.layout_digest())
                                              for n, circuit in made))
        self.assertEqual(families_of(tiling), {"elevators"})
        one = made[0][1]
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, one.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
             .placed_tiling_digest()) for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, ())
        for rise in (6, 8, 32):
            with self.subTest(rise=rise):
                self.assertEqual(BubbleElevator(rise).circuit().tiling_digest(), digest)

    def test_the_table_holds_twenty_six_tilings_one_of_them_the_groups(self):
        """Twenty-six tilings of the families named up to this group: the
        twenty-five before it, each still held by its own group's test, and
        the elevator's, which its twin is no count of. The field is of fixed
        size and declares none. Counted over those families by name, never
        as the whole table."""
        ours = {BubbleElevator(3).circuit().tiling_digest()}
        before = probe_tests.FAMILIES_BEFORE_GROUP13
        named = before | set(probe_tests.GROUP13_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (25, TILINGS))
        self.assertEqual(upto - earlier, ours)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(owner()):
            with self.subTest(case=case_id):
                self.assertEqual(circuits()[case_id].layout_digest() in counted,
                                 case_id.startswith("bubble_elevator_")
                                 and case_id not in TWINS)
        self.assertIsNone(BubbleElevator(3).twin().tiles)
        for plant in PLANTS:
            self.assertIsNone(WaterHarvestField(f"minecraft:{plant}").circuit().tiles)
        self.assertIsNone(WaterHarvestField().twin().tiles)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of the elevator's rule carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and no filling --
        and its twin's none; no field record carries any of them."""
        carried = 0
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    circuit = circuits()[record["rule"]]
                    found = tuple(record.get(key) for key in
                                  ("tiling", "placed_tiling", "tiles", "items"))
                    if record["rule"] in TWINS or family == "fields":
                        self.assertEqual(found, (None,) * 4)
                        continue
                    carried += 1
                    turned = circuit.turned(Frame((0, 0, 0), record["facing"],
                                                  mirrored=record["mirrored"]))
                    self.assertEqual(found, (circuit.tiling_digest(),
                                             turned.placed_tiling_digest(),
                                             circuit.tiles.count, []))
                    self.assertEqual(unit_fillings(circuit), ())
        self.assertEqual(carried, 8 * len(RISES))


class TiledTests(unittest.TestCase):
    """An elevator of rise 6 to 32, which no run made, and the field at an
    interior site and a seamed one, under the shipped tables.
    ``SeededFloodsTests`` holds an elevator of rise 8 written ``tiled`` by
    ``Builder.machine`` in the world the seeded run read."""

    #: The floor block under each one's local ``(0, 0, 0)``: an interior
    #: site of the field in every frame, and a whole region off.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))

    #: A site where the field is seamed in every frame.
    SEAMED = (8, FLOOR, -1)

    def test_an_elevator_of_rise_6_8_and_32_is_tiled_in_every_frame_at_any_site(self):
        """The elevator of rise 6, 8 and 32, placed in each of the eight
        frames at either site: no verdict pins its layout, and the shipped
        tables prove it ``tiled``; the elevator of rise 5 ``run``. Neither
        is positional, so a seamed site is no matter."""
        for rule, level in ((BubbleElevator(6), "tiled"), (BubbleElevator(8), "tiled"),
                            (BubbleElevator(32), "tiled"), (BubbleElevator(5), "run")):
            self.assertEqual(bool(sc.verdicts(rule.circuit().layout_digest())),
                             level == "run")
            for at in self.SITES + (self.SEAMED,):
                for facing, mirrored in FRAMES:
                    with self.subTest(rule=repr(rule), at=at, frame=(facing, mirrored)):
                        placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                        found = shipped_proof(placed, facing, mirrored)
                        self.assertEqual((found.level, found.game, found.reason),
                                         (level, GAME, ""), str(found))

    def test_the_field_is_run_at_an_interior_site_and_static_at_a_seamed_one(self):
        """Each sample field, placed in each of the eight frames at either
        interior site, is ``run``; at :attr:`SEAMED`, a residue none of its
        verdicts ran at in any frame, it is ``static`` for its site."""
        for plant in PLANTS:
            rule = WaterHarvestField(f"minecraft:{plant}")
            for facing, mirrored in FRAMES:
                with self.subTest(plant=plant, frame=(facing, mirrored)):
                    for at in self.SITES:
                        placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                        self.assertIsNotNone(site_class(placed))
                        found = shipped_proof(placed, facing, mirrored)
                        self.assertEqual((found.level, found.game, found.reason),
                                         ("run", GAME, ""), str(found))
                    placed = rule.turned(Frame(self.SEAMED, facing, mirrored=mirrored))
                    self.assertIsNone(site_class(placed))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertEqual((found.level, found.reason), ("static", "site"))

    def test_a_field_in_beetroots_or_on_andesite_is_no_verdicts(self):
        """A field in beetroots, which the game never ran, and one on
        andesite, whose casing it never ran, are pinned by no verdict and
        proved by nothing: the writer writes either at ``proof="static"``
        alone. No casing class of the field is open."""
        for other in (WaterHarvestField("minecraft:beetroots"),
                      WaterHarvestField(casing="minecraft:andesite")):
            circuit = other.circuit()
            self.assertEqual(sc.verdicts(circuit.layout_digest()), ())
            self.assertNotIn(circuit.class_digest(), proven.CLASSES)
            for facing, mirrored in FRAMES:
                with self.subTest(rule=repr(other), frame=(facing, mirrored)):
                    placed = other.turned(Frame(self.SITES[0], facing, mirrored=mirrored))
                    self.assertNotIn(shipped_proof(placed, facing, mirrored).level,
                                     ("run", "tiled", "equivalent"))
        classes = {record["class"] for record in raw("fields")}
        self.assertEqual(len(classes), LAYOUTS - 4)
        self.assertEqual(classes & set(proven.CLASSES), set())


class SliceTests(unittest.TestCase):
    """The parts ``tests/test_motion_rigs.py``'s ``SLICE_MET`` says the group
    meets in the game, held to what the families ran: the field's crop the
    first crop on farmland a rule holds, the elevator's down shaft the first
    dragging column."""

    def test_slice_met_names_the_two_where_their_passing_circuits_hold_the_part(self):
        """``SLICE_MET`` names WaterHarvestField under ``crop`` and
        BubbleElevator under ``bubbles``; and every case of each that passed
        in the game, in all eight frames, holds that part as the entry says:
        each of the field's crops on farmland, and among the elevator's
        columns one with ``drag``, standing on a magma block."""
        self.assertIn("WaterHarvestField", SLICE_MET["crop"])
        self.assertIn("BubbleElevator", SLICE_MET["bubbles"])
        for rule, kind in (("WaterHarvestField", "crop"), ("BubbleElevator", "bubbles")):
            passed = [(case_id, circuit) for _, case_id, circuit, _, expect
                      in cases_by_rule()[rule] if expect == "pass"]
            self.assertTrue(passed, rule)
            for case_id, circuit in passed:
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual({(r["facing"], r["mirrored"]) for r in found},
                                     set(FRAMES))
                    self.assertEqual({r["verdict"] for r in found}, {"pass"})
                    parts = [part for part in circuit.parts if part.kind == kind]
                    self.assertTrue(parts, case_id)
                    blocks = circuit.blocks
                    if kind == "crop":
                        for part in parts:
                            x, y, z = part.at
                            self.assertEqual(blocks[(x, y - 1, z)].name,
                                             "minecraft:farmland", part.at)
                    else:
                        dragging = [part for part in parts if part.intent["drag"]]
                        self.assertTrue(dragging, case_id)
                        for part in dragging:
                            x, y, z = part.at
                            below = blocks[(x, y - 1, z)].name
                            self.assertIn(below, ("minecraft:magma_block",
                                                  "minecraft:bubble_column"), part.at)


class PlayTests(unittest.TestCase):
    """What the thirteenth group's runs taught the shipped play table and
    the casing classes: nothing."""

    def test_the_play_table_holds_twenty_two_entries_none_new(self):
        """``proven.PLAYED`` holds the twenty-two entries group 12 left: the
        elevator's passing records played nothing, and the field's a lever's
        ``powered``, which the table held already -- no water, farmland, crop
        or dispenser. The later track's group 15 added a twenty-third after it,
        the beehive's ``honey_level``, and its group 17 a twenty-fourth, the
        red bed's ``occupied``, which this pin sets aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:beehive",
                                                   "minecraft:red_bed"}), 22)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault((family, block), set()).update(names)
        self.assertEqual(played, {("fields", "minecraft:lever"): {"powered"}})
        self.assertLessEqual({"powered"}, set(proven.PLAYED["minecraft:lever"]))

    def test_the_casing_classes_stand_as_phase_3_left_them(self):
        """``proven.CLASSES`` holds the two casing classes phase 3 opened,
        and none of the group's: the field ran in one casing."""
        self.assertEqual(len(proven.CLASSES), 2)
        members = {member for found in proven.CLASSES.values() for member in found.members}
        pins = {record["pin"] for family in FAMILIES for record in raw(family)}
        self.assertEqual(members & pins, set())


class EarlierTests(unittest.TestCase):
    """The forty-two families vendored before the group, as they stood."""

    def test_the_forty_two_families_before_stand_as_they_were(self):
        """The forty-two families named before the group are the committed
        families but the group's two, the later track's group 14's three, its
        group 15's two, its group 16's two, its group 17's two and its group
        18's one, each fixture there and naming 26.4.1; their verdicts are the
        1,900 over 479 the table held after group 12, each group's families
        adding what its own pins count, no layout of theirs pinned by a family
        of the group; and each of their verdicts is one its own family's
        fixture still records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP13
        self.assertEqual(len(before), 42)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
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
                self.assertLessEqual(names, set(FAMILIES)
                                     | set(probe_tests.GROUP14_FAMILIES)
                                     | set(probe_tests.GROUP15_FAMILIES)
                                     | set(probe_tests.GROUP16_FAMILIES)
                                     | set(probe_tests.GROUP17_FAMILIES)
                                     | set(probe_tests.GROUP18_FAMILIES), pin)
        self.assertEqual((sum(n for n, _ in counted.values()),
                          len({pin for _, pins in counted.values() for pin in pins})), BEFORE)
        for groups in (probe_tests.GROUP1_FAMILIES, probe_tests.GROUP2_FAMILIES,
                       probe_tests.GROUP3_FAMILIES, probe_tests.GROUP4_FAMILIES,
                       probe_tests.GROUP5_FAMILIES, probe_tests.GROUP6_FAMILIES,
                       probe_tests.GROUP7_FAMILIES, probe_tests.GROUP8_FAMILIES,
                       probe_tests.GROUP9_FAMILIES, probe_tests.GROUP10_FAMILIES,
                       probe_tests.GROUP11_FAMILIES, probe_tests.GROUP12_FAMILIES):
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


#: The floods' seeded run, as the steward's G-3 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.FLOODS_VENDOR.split("/"))

#: The machines, as the floods' world writes them, in the order the run
#: read them.
SEEDED_LABELS = ("wheat field", "elevator of rise 3", "elevator of rise 8")

#: Each read of the run, in order: ``first``, the field's read its wait
#: after its lever's fourth use, each elevator's two reads, each its bound
#: after a rider is spawned, and ``last``.
SEEDED_READS = ("first", "field_harvested", "lift3_risen", "lift3_sunk",
                "lift8_risen", "lift8_sunk", "last")

#: What the field's chest held at ``field_harvested`` and at ``last``: the
#: 64 wheat the bed's 64 crops drop, and the seeds G-3 counted, 172, which
#: is chance and held only by the range the run asked, 64 to 256.
SEEDED_CHEST = {stock.WHEAT: 64, stock.WHEAT_SEEDS: 172}
SEEDS_RANGE = (64, 256)

#: How many of each kind the run asked: a count at the field's chest and at
#: each of its eight dispensers and eight hoppers; a range at the chest;
#: every crop cell and every farmland cell under it; one rider at each of
#: the four reads that ride; and each elevator's box the same at first and
#: last.
SEEDED_ASKED = {"counts": 17, "ranges": 1, "expects": 128, "entities_in": 4,
                "same_blocks": 2}


def masked(result) -> dict:
    """``result`` through :func:`without_minted_uuids`, and the UUID each
    ``discard_abs`` event names written as :data:`MINTED` too: the game
    mints each rider a new UUID every run, and the discard that takes it
    away names it, so a second vendoring writes other bytes in those eight
    lists and nowhere else."""
    found = without_minted_uuids(result)
    for event in found.get("events", ()):
        if event.get("op") == "discard_abs" and "uuids" in event:
            event["uuids"] = [MINTED] * len(event["uuids"])
    return found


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


class SeededFloodsTests(unittest.TestCase):
    """The floods' seeded run the game made, judged again. The world
    ``bm.floods_world`` makes -- a copy of the 26.4.1 fixture, padded, into
    which ``Builder.machine`` wrote the water harvest field in wheat
    (``run``) and the bubble elevator of rise 3 (``run``) and of rise 8
    (``tiled``) -- seeded into the game's test server by the command
    ``--make-floods`` printed and worked in place: the field's lever used
    four times and its chest read, each elevator ridden up and down by a
    spawned rider read at its bound and taken away. The result, less its
    timings, is ``fixtures/machines/seeded/floods.json``.

    What differs from run to run is the UUID the game mints each rider,
    which :func:`masked` masks wherever the record is compared whole, and
    the seeds the wheat drops, which only the range the run asked holds.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.floods_command`` prints for it, read by the bench's own
    readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group13-floods-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        world = os.path.join(cls.directory, "world")
        cls.given = bm.floods_world(world)
        cls.save = MinecraftSave.load(world)
        cls.measures = bm.floods_measures(cls.given)
        parser = bm._parser()
        command = bm.floods_command(world, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.asked_ = {
            "counts": bm._holds_at(cls.args.holds_at, cls.names, parser),
            "ranges": bm._holds_between(cls.args.holds_between, cls.names, parser),
            "expects": bm._expects(cls.args.expect, cls.names, parser),
            "entities_in": bm._entities_in(cls.args.entity_in, cls.names, parser),
            "same_blocks": bm._sames(cls.args.same_blocks, cls.names, parser,
                                     "--same-blocks")}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.FLOODS_VENDOR} is not there: the floods' seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-floods DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def asked(self, **more) -> dict:
        return {"dimension": OVERWORLD, "then": self.then, **self.asked_, **more}

    def shot(self, word: str, index: int) -> dict:
        return self.result["snapshots"][f"{word}_{index}"]

    def field(self) -> dict:
        return self.given["wheat field"]["cells"]

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, the lever pulled four times, each rider
        spawned with no free will where its rule's scenario spawns it and
        taken away, one, by the discard after its read -- and a snapshot of
        each box at each of the seven reads, and an entity read of each;
        each rider's one minted UUID, which its discard names, the only
        thing a second vendoring could write otherwise."""
        result = masked(self.result)
        self.assertEqual((result["id"], result["dimension"]), (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(list(self.given), list(SEEDED_LABELS))
        self.assertEqual(self.boxes, [self.given[label]["box"] for label in self.given])
        self.assertEqual(self.names, SEEDED_READS)
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        self.assertEqual(sum(event["op"] == "pull_abs" for event in events), bm.FLOODS_USES)
        spawns = [event for event in self.result["events"] if event["op"] == "spawn_abs"]
        discards = [event for event in self.result["events"]
                    if event["op"] == "discard_abs"]
        lifts = SEEDED_LABELS[1:]
        self.assertEqual([tuple(event["at"]) for event in spawns],
                         [self.given[label]["cells"][end] for label in lifts
                          for end in ("up", "down")])
        self.assertEqual({(event["type"], event["free_will"], len(event["uuids"]))
                          for event in spawns}, {(stock.RIDER, False, 1)})
        self.assertEqual([(event["count"], event["by_type"], event["uuids"])
                          for event in discards],
                         [(1, {stock.RIDER: 1}, event["uuids"]) for event in spawns])
        self.assertEqual(len({uuid for event in spawns for uuid in event["uuids"]}), 4)
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_the_command_asks_what_g3_asked(self):
        """The printed command asks 17 counts, 1 range, 128 expects, 4
        entities in a box and 2 sames, each a kind the judge holds, so the
        empty finding below is no empty question; the field's waits are its
        scenario's -- 800, 10, 600 and 3,200 ticks -- and the elevators'
        their rules' bounds."""
        self.assertEqual({kind: len(found) for kind, found in self.asked_.items()},
                         SEEDED_ASKED)
        self.assertEqual(self.measures["wheat field"]["waits"], (800, 10, 600, 3200))
        self.assertEqual(self.measures["elevator of rise 3"],
                         {"bound": BubbleElevator(3).bound(), "risen": RIDES[3][0],
                          "sunk": RIDES[3][1]})
        self.assertEqual(self.measures["elevator of rise 8"],
                         {"bound": BubbleElevator(8).bound()})
        ((name, cell, item, low, high),) = self.asked_["ranges"]
        self.assertEqual((name, cell, item, (low, high)),
                         ("field_harvested", self.field()["chest"], stock.WHEAT_SEEDS,
                          SEEDS_RANGE))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held: the chest asked one wheat more than the bed dropped, a crop
        cell asked standing, and the seeds asked a range the 172 fall
        outside."""
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **self.asked()), [])
        chest = self.field()["chest"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            counts=self.asked_["counts"] + [("field_harvested", chest, stock.WHEAT, 65)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(chest), found[0])
        crop = self.field()["crops"][9]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            expects=self.asked_["expects"] + [
                ("field_harvested", crop, BlockState.parse("minecraft:wheat[age=7]"))]))
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(crop), found[0])
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            ranges=[("field_harvested", chest, stock.WHEAT_SEEDS, 173, 256)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(chest), found[0])

    def test_the_field_harvests_its_bed_and_its_dispensers_get_their_water_back(self):
        """Before the lever, the field's chest held nothing and each
        dispenser one water bucket; at ``field_harvested`` and at ``last``
        the chest held the 64 wheat and 172 seeds, each dispenser its water
        bucket again, each hopper nothing, every crop cell air and every
        farmland cell moist farmland -- the water broke every crop, carried
        every drop in and was taken back -- and no read found an item lying
        in its box."""
        cells = self.field()
        first = self.shot("first", 0)
        self.assertEqual(_held(first, cells["chest"]), {})
        for word in ("field_harvested", "last"):
            with self.subTest(read=word):
                shot = self.shot(word, 0)
                self.assertEqual(_held(shot, cells["chest"]), SEEDED_CHEST)
                found = bm._snapshot_cells(shot)
                for cell in cells["crops"]:
                    self.assertEqual(found[cell], "minecraft:air", cell)
                for cell in cells["bed"]:
                    self.assertEqual(found[cell], "minecraft:farmland[moisture=7]", cell)
        for shot in (first, self.shot("field_harvested", 0), self.shot("last", 0)):
            for cell in cells["dispensers"]:
                self.assertEqual(_held(shot, cell), {stock.WATER_BUCKET: 1}, cell)
            for cell in cells["hoppers"]:
                self.assertEqual(_held(shot, cell), {}, cell)
        low, high = SEEDS_RANGE
        self.assertLessEqual(low, SEEDED_CHEST[stock.WHEAT_SEEDS])
        self.assertLessEqual(SEEDED_CHEST[stock.WHEAT_SEEDS], high)
        reads = [event for event in self.result["events"] if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(SEEDED_READS) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads[0::3]],
                         [[]] * len(SEEDED_READS))

    def test_each_elevator_rests_one_rider_where_its_read_asks_and_none_after(self):
        """Each elevator's entity read holds one rider at each of its own two
        reads -- under the up shaft's ceiling at ``<prefix>_risen``, on the
        magma block at ``<prefix>_sunk`` -- and none at any other read, each
        rider taken away before the next; and its box is the same at
        ``first`` and ``last``: its columns at rest."""
        reads = [event for event in self.result["events"] if event["op"] == "entities_abs"]
        for index, label in enumerate(SEEDED_LABELS[1:], start=1):
            cells, prefix = self.given[label]["cells"], bm.FLOODS_PREFIXES[label]
            own = {f"{prefix}_risen": cells["head"], f"{prefix}_sunk": cells["foot"]}
            for r, word in enumerate(SEEDED_READS):
                with self.subTest(machine=label, read=word):
                    found = reads[r * len(self.boxes) + index]["entities"]
                    if word not in own:
                        self.assertEqual(found, [])
                        continue
                    (rider,) = found
                    self.assertEqual(rider["id"], stock.RIDER)
                    (lx, ly, lz), (hx, hy, hz) = own[word]
                    x, y, z = rider["pos"]
                    self.assertTrue(lx <= x < hx + 1 and ly <= y < hy + 1
                                    and lz <= z < hz + 1, (word, rider["pos"]))
            self.assertEqual(self.shot("first", index)["cells"],
                             self.shot("last", index)["cells"])

    def test_every_read_is_first_with_the_fields_crops_taken_and_nothing_else(self):
        """Every box at every read after ``first`` is ``first``'s, state for
        state as the palette names it -- every lever, dust, dispenser,
        hopper, water and column cell -- but for the field's 64 crop cells,
        air from ``field_harvested`` on: the field back at rest after its
        lever's four uses, its water taken back, and each elevator's columns
        standing through both its rides."""
        crops = set(self.field()["crops"])
        self.assertEqual(len(crops), 64)
        for index in range(len(self.boxes)):
            first = bm._snapshot_cells(self.shot("first", index))
            for word in SEEDED_READS[1:]:
                with self.subTest(box=index, read=word):
                    found = bm._snapshot_cells(self.shot(word, index))
                    self.assertEqual(set(found), set(first))
                    moved = {cell for cell in first if found[cell] != first[cell]}
                    if index == 0:
                        self.assertEqual(moved, crops)
                        for cell in crops:
                            self.assertEqual(found[cell], "minecraft:air", cell)
                    else:
                        self.assertEqual(moved, set())

    def test_the_world_holds_an_elevator_of_rise_8_written_tiled(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables: the wheat field and the elevator of rise 3 at
        ``run``, the elevator of rise 8, which no run made, at ``tiled``,
        each in 26.4.1; the field positional, at an interior class."""
        levels = {label: (machine["result"].proof.level, machine["result"].proof.game,
                          machine["positional"])
                  for label, machine in self.given.items()}
        self.assertEqual(levels, {"wheat field": ("run", GAME, True),
                                  "elevator of rise 3": ("run", GAME, False),
                                  "elevator of rise 8": ("tiled", GAME, False)})
        self.assertEqual(bm.FLOODS_LEVELS, {label: level for label, (level, _, _)
                                            in levels.items()})
        self.assertIsNotNone(self.given["wheat field"]["site"])
        self.assertEqual(self.given["wheat field"]["rule"], WaterHarvestField())
        self.assertEqual(self.given["elevator of rise 8"]["rule"], BubbleElevator(8))

    def test_the_first_read_is_what_the_writer_stored(self):
        """Before any step, the game held every box it read as the writer
        stored it: every cell's state the game's own text of the state
        stored there, and that state the one the circuit settled, air where
        it writes none."""
        compared = 0
        for index, label in enumerate(self.given):
            written = self.given[label]["placed"].world_cells()
            with self.subTest(machine=label):
                shot = self.shot("first", index)
                for cell, text in bm._snapshot_cells(shot).items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    self.assertEqual(text, state_text(want), cell)
                    compared += 1
        self.assertEqual(compared, sum(len(self.shot("first", index)["cells"])
                                       for index in range(len(self.boxes))))


if __name__ == "__main__":
    unittest.main()
