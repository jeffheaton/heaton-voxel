"""What the game did with the later track's fourteenth group, chickens,
cows and sheep, as the probe vendored it: ChickenCooker (``--family
cookers``), CrammingPen (``--family pens``) and ShearStation (``--family
shears``), each in all eight frames, the cooker's and the station's
stages among them, and the seeded run of the three written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did: the steward's G-3 wrote
``fixtures/machines/pens.json``, the pen and its twin; G-4 wrote
``fixtures/machines/shears.json``, the station on stone, asked ``fires``
at every class and its two stages ``shears`` and ``grazes``, and its twin;
G-5 wrote ``fixtures/machines/cookers.json``, the cooker on stone, asked
``fires`` and ``loaded`` at every class and its four stages ``lays``,
``cooks``, ``brood`` and ``boxed``, and its twin; and G-6 wrote
``fixtures/machines/seeded/herds.json``. Every record of the three
families is judged again from its own trace, against the case the code
compiles now, by ``tests/test_probe_machines.py``'s ``vendored_judgment``,
once a process and shared with ``PinTests``. Nothing here starts the game;
the fixtures and ``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4.1 at
  DataVersion 5141 with the frozen driver; the pen not positional, ten
  copies at ten interior classes; the cooker and the station positional,
  each signal scenario at 2,720 copies, every class and sixteen seamed
  residues, and each stage ten copies at the ten interior classes, marked
  ``"stage": true``; every rule passing in every frame, every copy
  holding, its wake changing nothing; every twin failing, no copy holding;
  the shipped table holding the group's 48 verdicts over 6 layouts, 2,012
  over 493 in all.
* ``StagedTests``: the shipped ``STAGED`` table's two pins of the group,
  eight frames each, composed again from the fixtures; gate 11 over the records,
  ``gate 11: 16 staged frames, 48 stages``, the cooker's 8 and 32 and the
  station's 8 and 16, and its refusals; the proof ``run, staged`` at an
  interior site in every frame, ``static`` at a seamed one its verdicts
  did not run at, and the pen a plain ``run`` at any site.
* ``CookerTests``, ``PenTests``, ``ShearTests``: each rule's ticks and
  counts as the game gave them, written out here, and its twin failing at
  its first stimulus in every copy.
* ``PlayTests``: the play table at twenty-two entries before the beehive the
  later track's group 15 taught it, the casing classes as phase 3 left them
  and the tilings at twenty-six, none the group's.
* ``EarlierTests``: the forty-four families vendored before the group
  standing as they were in the shipped table.
* ``SeededHerdsTests``: ``fixtures/machines/seeded/herds.json``, the seeded
  run of G-6, judged again over the world ``bm.herds_world`` makes now,
  through :func:`masked` wherever the record is compared whole.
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
from heaton_voxel.craft.build.machines import catalog, proven, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.cooker import ChickenCooker
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.pens import CrammingPen
from heaton_voxel.craft.build.machines.proof import proof_of
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.build.machines.shears import ShearStation
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group13_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_bench_machine as bench_tests
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR
else:
    import test_bench_machine as bench_tests
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR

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

#: The fourteenth group's three rules, by the family each is vendored in.
GROUP14 = {"ChickenCooker": "cookers", "CrammingPen": "pens",
           "ShearStation": "shears"}

#: The three families, and how many records each holds, one a case's
#: scenario a frame: the cooker's six scenarios and its twin's ``fires``,
#: seven in eight frames; the pen's ``crammed`` and its twin's, two; the
#: station's three and its twin's ``fires``, four.
FAMILIES = {"cookers": 56, "pens": 16, "shears": 32}

#: The scenarios each family's cases are asked.
SCENARIOS = {"cookers": {"fires", "loaded", "lays", "cooks", "brood", "boxed"},
             "pens": {"crammed"}, "shears": {"fires", "shears", "grazes"}}

#: The scenarios each staged rule declares a stage (its ``stages()``),
#: sorted, as ``proven.STAGED`` names them; and its signal scenarios, run
#: at every class and residue.
STAGES = {"chicken_cooker": ("boxed", "brood", "cooks", "lays"),
          "shear_station": ("grazes", "shears")}
SIGNALS = {"chicken_cooker": ("fires", "loaded"), "shear_station": ("fires",)}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame, every scenario of a case in one: a rule and its twin a
#: family.
LAYOUTS, VERDICTS = 2 + 2 + 2, 8 * (2 + 2 + 2)

#: The shipped table's size before the group -- group 13's -- and after it.
BEFORE, AFTER = (1964, 487), (2012, 493)

#: How many tilings the shipped table holds after the group: the
#: twenty-six before it. None of the three is tiled.
TILINGS = 26

#: Copies an execution, two launches of five repeats; a positional case's
#: signal scenario ran at all 256 classes and 16 seamed residues an
#: execution.
COPIES = pm.LAUNCHES * pm.REPEATS
POSITIONAL_COPIES = COPIES * (256 + pm.SEAMS)

#: The interior classes the probe stood every copy of the pen and every
#: stage at, one an execution, the ten it draws for every family that is
#: not positional, as ``tests/test_group13_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: each rule's one.
TWINS = {"chicken_cooker_twin", "cramming_pen_twin", "shear_station_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The measures every copy of every frame of each passing case gave, by
#: case and scenario, as G-3, G-4 and G-5 vendored them, written out here
#: and never read from the code: the cooker's ``fires`` and ``loaded`` the
#: ticks of its clock, and its ``lays`` its first egg's (``fired`` 13,
#: which the design had put at 15, as the development run G-D3 had given
#: it); ``cooks``' chick on the slab 9 ticks after its spawn and gone 392
#: after that (401 from the spawn, where the design had put ``gone`` at
#: 401 itself), its cooked chicken and feathers at 501;
#: ``brood``'s chest read once, 26,600 ticks on; ``boxed`` measuring
#: nothing; the station's ``fires`` armed 2 ticks after each stimulus and
#: disarmed 22 after, and its stage ``shears`` shorn 6 ticks after the
#: bite and its wool counted at 206; its ``grazes`` the bite's ``shorn`` at
#: once. The pen's ``crammed`` keeps only these three in every frame; its
#: cull and its drops are chance (:data:`PEN_SPREAD`).
MEASURES = {
    ("chicken_cooker", "fires"): {"first_fire": 5, "fed": 179, "thrown": 189,
                                  "hen_empty": 249, "dispenser_empty": 249,
                                  "disarmed": 249, "comparator_off": 249},
    ("chicken_cooker", "loaded"): {"first_fire": 4, "thrown": 188, "dispenser_empty": 248,
                                   "disarmed": 248, "comparator_off": 248},
    ("chicken_cooker", "lays"): {"fired": 13, "fed": 113, "thrown": 113, "disarmed": 113,
                                 "laid_again": 0},
    ("chicken_cooker", "cooks"): {"on_slab": 9, "gone": 392, "cooked": 501,
                                  "feathers": 501},
    ("chicken_cooker", "brood"): {"cooked": 26600, "gone": 0, "hatched": 0,
                                  "thrown": None},
    ("chicken_cooker", "boxed"): {},
    ("cramming_pen", "crammed"): {"herd_lives": 0, "none_yet": 200, "stays": 0},
    ("shear_station", "fires"): {"armed": 2, "armed_again": 2, "disarmed": 22,
                                 "disarmed_again": 22, "shears_kept": 22},
    ("shear_station", "shears"): {"shorn": 6, "stays": 0, "wool": 206},
    ("shear_station", "grazes"): {"shorn": 0},
}

#: The pen's chance measures, the soonest and latest over every copy of
#: every frame: its cull at 11 to 13 ticks after the last cow's spawn (the
#: design had put it at 11 or 12), and
#: its beef and leather, read once, 211 to 213.
PEN_SPREAD = {"culled": (11, 13), "beef": (211, 213), "leather": (211, 213)}

#: How many groups of copies a failing record whose trace is chance keeps,
#: the pen's twin's: ``CHANCE_GROUPS`` at most.
TWIN_GROUPS = pm.CHANCE_GROUPS

#: Where each twin first failed, every copy of every frame: the cooker's
#: dispenser never armed by its turned repeater, the pen's chest holding no
#: beef with its hopper turned away, and the station's dispenser never
#: armed with its observer turned away.
TWIN_FAILS = {"chicken_cooker_twin": "first_fire", "cramming_pen_twin": "beef",
              "shear_station_twin": "armed"}

#: The entity the cooker's and the station's bin is, and an item entity,
#: as the game names each.
CART, ITEM = "minecraft:hopper_minecart", "minecraft:item"

#: What each passing record played: the dispenser's ``triggered`` in the
#: cooker's ``fires``, ``loaded`` and ``lays`` and the station's ``fires``,
#: and nothing in any other.
PLAYS = {("chicken_cooker", name) for name in ("fires", "loaded", "lays")} | {
    ("shear_station", "fires")}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the fourteenth group's three rules, each sample's cases in
    the catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP14:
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
def document(family: str) -> dict:
    """``fixtures/machines/<family>.json`` of one of the group's own three
    families as the file holds it, parsed once a process from the bytes
    ``probe_tests.committed`` holds: a test reads it and changes nothing."""
    if family not in FAMILIES:
        raise KeyError(f"{family} is no family of the fourteenth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str, scenario: str = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named,
    in the fixture's order."""
    family = GROUP14[owner()[case_id]]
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


def shipped_proof(placed, facing: str, mirrored: bool, **more):
    """``proof_of`` over the shipped tables -- verdicts, classes, tilings
    and stages, none patched -- for ``placed`` at its site in a 26.4.1
    world, as ``tests/test_group13_runs.py``'s ``shipped_proof`` asks it,
    for a circuit of no tiles."""
    low, high = placed.box(volume=False)
    return proof_of(placed.layout_digest(), facing=facing, mirrored=mirrored,
                    placed=placed.placed_digest(), reference=low,
                    size=tuple(top - bottom + 1 for bottom, top in zip(low, high)),
                    world_version=DATA_VERSION, class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(), tiles=None, **more)


def site_of(placed):
    """The placed circuit's site, ``scenario.hash_class``'s answer."""
    low, high = placed.box(volume=False)
    return sc.hash_class(tuple(low), tuple(top - bottom + 1
                                           for bottom, top in zip(low, high)))


def staged_judgments(families=None) -> list:
    """Each record of the staged families as gate 11 reads a judgment of
    it: its compiled case, its verdict, whether its copies left one trace,
    and its groups -- read off the record, since a stage whose traces are
    chance keeps none to judge again."""
    return [SimpleNamespace(case=compiled_of(record), verdict=record["verdict"],
                            deterministic=record["deterministic"],
                            groups=tuple(record["groups"] or ()))
            for family in (families or ("cookers", "shears")) for record in raw(family)]


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4.1; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rule's catalog sample
        makes -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from:
        the pen not positional, ten copies at the ten interior classes of
        :data:`CLASSES`; the cooker and the station positional, each signal
        scenario at 2,720 copies at every class and sixteen seamed
        residues, and each stage, marked ``"stage": true`` as the compiled
        case is a stage, ten copies at the ten interior classes and no
        seamed residue, naming none."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP14[rule]].add((case_id, facing, mirrored,
                                                   scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP14))
        self.assertEqual(set(owner()), set(STAGES) | {"cramming_pen"} | TWINS)
        self.assertEqual(len(owner()), LAYOUTS)
        self.assertEqual(len(set(pins.values())), LAYOUTS)
        stages = 0
        for family, count in FAMILIES.items():
            positional = family != "pens"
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
                    stage = record.get("stage", False)
                    self.assertEqual(
                        (record["pin"], record["placed"], record["positional"],
                         case.positional, case.family, stage, pm.is_stage(case)),
                        (pins[record["rule"]], case.placed, positional, positional,
                         family, stage, stage), record["rule"])
                    self.assertEqual(
                        stage, record["scenario_name"] in STAGES.get(record["rule"], ()),
                        record["rule"])
                    stages += stage
                    whole = positional and not stage
                    self.assertEqual(record["runs"],
                                     {"copies": POSITIONAL_COPIES if whole else COPIES,
                                      "launches": pm.LAUNCHES, "repeats": pm.REPEATS},
                                     record["rule"])
                    if whole:
                        self.assertEqual((record["classes"], len(record["seams"])),
                                         ("all", pm.SEAMS), record["rule"])
                    else:
                        self.assertEqual((record["classes"], record["seams"]),
                                         (CLASSES, []), record["rule"])
                    if stage:
                        self.assertEqual(record["seam_refs"], [], record["rule"])
        self.assertEqual(stages, 8 * sum(len(names) for names in STAGES.values()))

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
        wake changing nothing, and changed nothing of its build; every
        twin's failed, no copy holding, its wake changing nothing. A record
        that keeps a trace is judged again from it and says what its record
        says. Its verdicts, read off the fixture and the shipped table
        alike, are one a frame in ``FRAMES`` order, carrying every scenario
        of the case -- a stage among them -- each run in 26.4.1 at
        DataVersion 5141, two launches of five repeats, the cooker's and the
        station's at every class and sixteen seamed residues, taken from
        their signal scenarios, the pen's at every class and no residue."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP14[rule]
            positional = family != "pens"
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8 * len(scenarios))
                    for record in found:
                        whole = positional and not record.get("stage", False)
                        copies = POSITIONAL_COPIES if whole else COPIES
                        held = copies if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"]),
                            (expect, held, 0), record["scenario_name"])
                        if expect == "pass":
                            self.assertEqual(record["build_changes"], {})
                        if record["trace"] is None and not record["groups"]:
                            self.assertEqual(judged(family, record).outcomes, ())
                            continue
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.wake_changes),
                            (expect, copies, held, 0), record["scenario_name"])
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

    def test_each_record_planned_what_its_case_plans_and_swept_its_mobs(self):
        """Each signal scenario of the cooker and the station planned
        nothing and carries no containment; every other record planned its
        entities -- the cooker's ``boxed`` a player besides, its other
        stages the chickens, eggs and items they make, the pen and the
        station the items their drops make -- and its sweep found, at the
        end of every copy, the mobs it spawned and the cart it keeps, keyed,
        and nothing alive after it, with no containment finding: gate 9's
        ``0 tripped as built``. What was keyed is the layout's carts and the
        scenario's own spawns; what arrived fresh, the hatchlings of
        ``lays``, its eggs' chance."""
        keyed = {("cookers", "boxed"): {CART: COPIES},
                 ("cookers", "brood"): {CART: COPIES},
                 ("cookers", "cooks"): {CART: COPIES},
                 ("cookers", "lays"): {CART: COPIES, stock.HEN: COPIES},
                 ("pens", "crammed"): {stock.COW: 24 * COPIES},
                 ("shears", "shears"): {CART: COPIES,
                                        stock.SHEEP: COPIES},
                 ("shears", "grazes"): {CART: COPIES,
                                        stock.SHEEP: COPIES}}
        plans = {("cookers", "boxed"): {"entities": True, "players": 1},
                 ("pens", "crammed"): {"entities": True, "leaves": [ITEM]},
                 ("shears", "shears"): {"entities": True, "leaves": [ITEM]},
                 ("shears", "grazes"): {"entities": True, "leaves": [ITEM]}}
        hatchlings = [stock.HEN, stock.EGG, ITEM]
        for family in FAMILIES:
            for record in raw(family):
                name = record["scenario_name"]
                with self.subTest(case=record["rule"], scenario=name,
                                  frame=frame_of(record)):
                    case = compiled_of(record)
                    if (family, name) not in keyed:
                        self.assertIn(name, SIGNALS[record["rule"].removesuffix("_twin")])
                        self.assertNotIn("plan", record)
                        self.assertNotIn("containment", record)
                        self.assertFalse(case.scenario.entities)
                        continue
                    plan = plans.get((family, name), {"entities": True,
                                                      "leaves": hatchlings})
                    self.assertEqual(record["plan"], plan)
                    containment = record["containment"]
                    self.assertEqual((containment["trips"], containment["swept"]["alive"],
                                      containment["swept"]["keyed"]),
                                     ([], 0, keyed[(family, name)]))
                    fresh = containment["swept"]["fresh"]
                    if name == "lays":
                        self.assertLessEqual(set(fresh), {stock.HEN})
                    else:
                        self.assertEqual(fresh, {})
                    self.assertTrue(case.scenario.entities)
                    self.assertEqual(case.scenario.plan.trips, ())
        self.assertEqual({record["scenario_name"] for family in FAMILIES
                          for record in raw(family)
                          if record.get("containment", {}).get("swept", {}).get("fresh")},
                         {"lays"})

    def test_the_shipped_table_holds_the_groups_48_verdicts_over_6_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its six layouts -- each a case of the three families' and pinned by
        one family alone -- and the 1,964 over 487 before them, counted over
        the families named before the group: 2,012 verdicts over 493 layouts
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
        self.assertEqual(by_family, {"cookers": (16, 2), "pens": (16, 2),
                                     "shears": (16, 2)})
        before = probe_tests.FAMILIES_BEFORE_GROUP14
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP13, BEFORE)
        self.assertEqual(probe_tests.GROUP14_FAMILIES, by_family)
        self.assertEqual(probe_tests.GROUP14_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.AFTER_GROUP14,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP14, AFTER)
        self.assertEqual(probe_tests.STAGED_FAMILIES & (before | set(FAMILIES)),
                         {"cookers", "shears"})
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))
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


class StagedTests(unittest.TestCase):
    """The stages the group is the first to declare: the shipped table that
    names them, gate 11 over the records, and the proof they give."""

    #: The floor block under each rule's local ``(0, 0, 0)`` the proofs are
    #: asked at: interior sites of the cooker and the station in every
    #: frame, a whole region apart, and sites some frame of each stands
    #: seamed at.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))
    SEAMED = ((8, FLOOR, -1), (8, FLOOR, -2), (8, FLOOR, -3), (8, FLOOR, -4))

    def pins(self) -> dict:
        return {case_id: circuit.layout_digest() for made in cases_by_rule().values()
                for _, case_id, circuit, _, _ in made}

    def test_staged_names_two_pins_of_eight_frames_each(self):
        """``proven.STAGED`` holds two pins of the families named up to the
        group, the cooker's and the station's layouts, each with all eight
        frames in ``FRAMES`` order, each frame naming that rule's stages
        sorted -- the cooker's ``boxed``, ``brood``, ``cooks`` and ``lays``,
        the station's ``grazes`` and ``shears`` -- and no twin's, which
        declares none; the whole table is what the probe composes again from
        the committed fixtures, those two what it composes from the group's
        own, and no family before the group adds to it. The later track's
        group 16 added a third pin after them, the mob tower's
        (``tests/test_group16_runs.py``), which this pin sets aside."""
        pins = self.pins()
        named = probe_tests.FAMILIES_BEFORE_GROUP14 | set(FAMILIES)
        own = {pin: frames for pin, frames in proven.STAGED.items()
               if {verdict.family for verdict in proven.VERDICTS[pin]} <= named}
        self.assertEqual(set(own), {pins[case] for case in STAGES})
        for case, names in STAGES.items():
            with self.subTest(case=case):
                self.assertEqual(proven.STAGED[pins[case]],
                                 tuple((facing, mirrored, names)
                                       for facing, mirrored in FRAMES))
        for twin in TWINS:
            self.assertNotIn(pins[twin], proven.STAGED)
        self.assertEqual(pm.staged_table(probe_tests.shipped_families()), proven.STAGED)
        self.assertEqual(pm.staged_table({family: document(family)
                                          for family in ("cookers", "shears")}),
                         own)
        earlier = {family: data for family, data in probe_tests.shipped_families().items()
                   if family in probe_tests.FAMILIES_BEFORE_GROUP14}
        self.assertEqual(pm.staged_table(earlier), {})

    def test_gate_11_holds_every_staged_frame_and_counts_them(self):
        """Gate 11 over the two staged families' records finds nothing: in
        each of the 16 staged frames every stage passed and every signal
        scenario passed leaving one trace; it counts 8 frames and 32 stages
        of the cooker, 8 and 16 of the station, and the pen's records hold
        none -- the run lines ``gate 11: 8 staged frames, 32 stages``,
        ``gate 11: 8 staged frames, 16 stages`` and, together, ``gate 11: 16
        staged frames, 48 stages``."""
        for families, counts in ((("cookers",), (8, 32)), (("shears",), (8, 16)),
                                 (("cookers", "shears"), (16, 48))):
            with self.subTest(families=families):
                faults, frames, stages = pm.gate11_faults(staged_judgments(families))
                self.assertEqual((faults, (frames, stages)), ([], counts))
        self.assertEqual(pm.gate11_faults(staged_judgments(("pens",))), ([], 0, 0))
        self.assertEqual(pm.gate11_line(16, 48), "gate 11: 16 staged frames, 48 stages")
        self.assertEqual(pm.gate11_line(8, 32), "gate 11: 8 staged frames, 32 stages")
        self.assertEqual(pm.gate11_line(8, 16), "gate 11: 8 staged frames, 16 stages")
        for record in raw("cookers") + raw("shears"):
            if record["verdict"] == "pass" and not record.get("stage", False):
                with self.subTest(signal=record["rule"], frame=frame_of(record)):
                    self.assertTrue(record["deterministic"])
                    self.assertIsNotNone(record["trace"])

    def test_gate_11_refuses_a_stage_that_failed_and_a_signal_that_split(self):
        """Over the same records with the cooker's ``cooks`` facing south
        made a fail, gate 11 refuses that one stage by name; with the
        station's ``fires`` facing west made two traces, it refuses that
        signal scenario by name, saying a stage stands beside one."""
        judgments = staged_judgments()
        failed = [SimpleNamespace(**vars(j)) for j in judgments]
        for judgment in failed:
            case = judgment.case
            if (case.rule, case.facing, case.mirrored, case.local.name) == (
                    "chicken_cooker", "south", False, "cooks"):
                judgment.verdict = "fail"
        faults, _, _ = pm.gate11_faults(failed)
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("cooks, a stage, came out 'fail'", faults[0])
        split = [SimpleNamespace(**vars(j)) for j in judgments]
        for judgment in split:
            case = judgment.case
            if (case.rule, case.facing, case.mirrored, case.local.name) == (
                    "shear_station", "west", False, "fires"):
                judgment.deterministic, judgment.groups = False, ({}, {})
        faults, _, _ = pm.gate11_faults(split)
        self.assertEqual(len(faults), 1, faults)
        self.assertIn("fires, a signal scenario of a staged frame, passed leaving 2 "
                      "traces", faults[0])

    def test_the_cooker_and_the_station_are_run_staged_at_an_interior_site(self):
        """Each staged rule's sample, placed in each of the eight frames at
        either interior site, is ``run`` in 26.4.1 with its stages, said
        ``run, staged, 26.4.1``; at a seamed site it is ``run`` only where
        its residue is one the frame's verdict ran at, and ``static`` for
        its site otherwise, and some frame of each is so; the pen, holding
        no dust, is a plain ``run`` at every site, with no stage."""
        for rule, case in ((ChickenCooker(), "chicken_cooker"),
                           (ShearStation(), "shear_station")):
            static = 0
            for facing, mirrored in FRAMES:
                verdict = sc.verdict_for(rule.circuit().layout_digest(), facing, mirrored)
                with self.subTest(case=case, frame=(facing, mirrored)):
                    for at in self.SITES:
                        placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                        self.assertTrue(site_of(placed).interior)
                        found = shipped_proof(placed, facing, mirrored)
                        self.assertEqual(
                            (found.level, found.game, found.reason, found.staged),
                            ("run", GAME, "", STAGES[case]), str(found))
                        self.assertTrue(str(found).startswith(f"run, staged, {GAME}: "),
                                        str(found))
                        self.assertFalse(found.shell)
                        # With no stage table the same proof is a plain run.
                        plain = shipped_proof(placed, facing, mirrored, staged={})
                        self.assertEqual((plain.level, plain.staged), ("run", ()))
                        self.assertTrue(str(plain).startswith(f"run, {GAME}: "))
                    for at in self.SEAMED:
                        placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                        site = site_of(placed)
                        if site.interior:
                            continue
                        found = shipped_proof(placed, facing, mirrored)
                        if site.residue in verdict.seams:
                            self.assertEqual((found.level, found.staged),
                                             ("run", STAGES[case]))
                        else:
                            static += 1
                            self.assertEqual((found.level, found.reason, found.staged),
                                             ("static", "site", ()))
            self.assertGreater(static, 0, case)
        for facing, mirrored in FRAMES:
            for at in self.SITES + self.SEAMED:
                placed = CrammingPen().turned(Frame(at, facing, mirrored=mirrored))
                found = shipped_proof(placed, facing, mirrored)
                self.assertEqual((found.level, found.game, found.staged),
                                 ("run", GAME, ()), str(found))
                self.assertTrue(str(found).startswith(f"run, {GAME}: "))


class CookerTests(unittest.TestCase):
    """The cooker's ticks and counts as the game gave them, and its twin."""

    def test_every_cooker_record_measures_what_the_game_gave(self):
        """Each passing cooker record's measures are :data:`MEASURES`' in
        every frame, the stages ``cooks`` and ``brood``, whose traces are
        chance, keeping each measure's spread at one value; and the rule's
        own ``arithmetic()`` is its signal scenarios' measures as the game
        gave them, the clock's first fire 5 ticks after the put and the
        loaded dispenser's 4."""
        for record in records_of("chicken_cooker"):
            name = record["scenario_name"]
            with self.subTest(scenario=name, frame=frame_of(record)):
                self.assertEqual(record["measures"], MEASURES[("chicken_cooker", name)])
                if name in ("cooks", "brood"):
                    self.assertEqual(record["spread"], {
                        measure: [ticks, ticks] for measure, ticks
                        in MEASURES[("chicken_cooker", name)].items()})
        for name, found in ChickenCooker.arithmetic().items():
            measured = MEASURES[("chicken_cooker", name)]
            self.assertEqual(dict(found), {measure: measured[measure] for measure in found})
        self.assertEqual(dict(ChickenCooker.arithmetic()["fires"]),
                         {"first_fire": 5, "fed": 179, "thrown": 189})
        self.assertEqual(dict(ChickenCooker.arithmetic()["loaded"]),
                         {"first_fire": 4, "thrown": 188})

    def test_the_chick_is_on_the_slab_9_ticks_after_its_spawn_and_cooked_at_401(self):
        """In ``cooks``, the chick with no goals set in the run is on the
        slab 9 ticks after its spawn and gone 392 after that, 401 from its
        spawn, and the chest gains its one cooked chicken and its feathers
        at 501, in every copy of every frame: the vendored world's waits
        are read off these (``bm.herds_measures``)."""
        for record in records_of("chicken_cooker", "cooks"):
            measures = record["measures"]
            self.assertEqual(measures["on_slab"] + measures["gone"], 401)
            self.assertLess(measures["on_slab"] + measures["gone"], measures["cooked"])

    def test_the_twin_never_fires_and_fails_at_first_fire_in_every_copy(self):
        """The twin -- its first repeater turned round -- failed at
        ``first_fire`` in every copy of every frame, its dispenser never
        armed, so it threw no egg: one trace a frame, deterministic."""
        for record in records_of("chicken_cooker_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"],
                                  record["deterministic"], len(record["groups"])),
                                 ("fail", 0, True, 1))
                self.assertTrue(record["failures"][0]["expect"].startswith(
                    f"{TWIN_FAILS['chicken_cooker_twin']} at "))
                self.assertIsNone(record["measures"]["first_fire"])
                self.assertIsNone(record["measures"]["thrown"])


class PenTests(unittest.TestCase):
    """The pen's cull as the game gave it, and its twin."""

    def test_every_pen_record_culls_the_herd_to_the_count(self):
        """Each passing pen record keeps :data:`MEASURES`' three in every
        frame -- the herd standing, none culled before the cull and the
        rest staying -- and its cull and drops within :data:`PEN_SPREAD`:
        the cull 11 to 13 ticks on and the beef and leather counted from
        211 to 213, chance, so no record keeps a trace."""
        for record in records_of("cramming_pen"):
            with self.subTest(frame=frame_of(record)):
                self.assertLessEqual(MEASURES[("cramming_pen", "crammed")].items(),
                                     record["measures"].items())
                self.assertIsNone(record["trace"])
                self.assertFalse(record["deterministic"])
                for measure, (soonest, latest) in PEN_SPREAD.items():
                    low, high = record["spread"][measure]
                    self.assertLessEqual(soonest, low, measure)
                    self.assertLessEqual(high, latest, measure)
        spans = [record["spread"]["culled"] for record in records_of("cramming_pen")]
        self.assertEqual((min(low for low, _ in spans), max(high for _, high in spans)),
                         PEN_SPREAD["culled"])

    def test_the_twin_gains_no_beef_and_fails_at_beef_in_every_copy(self):
        """The twin -- its hopper turned away -- failed at ``beef`` in every
        copy of every frame, its chest holding none, its cull as the rule's;
        its trace chance, so it keeps up to ``CHANCE_GROUPS`` groups."""
        for record in records_of("cramming_pen_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"]), ("fail", 0))
                self.assertLessEqual(len(record["groups"]), TWIN_GROUPS)
                self.assertTrue(record["failures"])
                for failure in record["failures"]:
                    self.assertTrue(failure["expect"].startswith(
                        f"{TWIN_FAILS['cramming_pen_twin']} at "), failure)
                    self.assertIn("holds 0", failure["observed"])
                self.assertNotIn("beef", record["measures"])


class ShearTests(unittest.TestCase):
    """The station's shears as the game gave them, and its twin."""

    def test_every_station_record_measures_what_the_game_gave(self):
        """Each passing station record's measures are :data:`MEASURES`' in
        every frame; the stage ``shears`` keeps its spread at one value, and
        ``grazes``, whose bite and regrowth are chance, its ``shorn`` at 0;
        and the rule's own ``arithmetic()`` is ``fires``' arming as the game
        gave it."""
        for record in records_of("shear_station"):
            name = record["scenario_name"]
            with self.subTest(scenario=name, frame=frame_of(record)):
                self.assertEqual(record["measures"], MEASURES[("shear_station", name)])
        for record in records_of("shear_station", "shears"):
            self.assertEqual(record["spread"], {"shorn": [6, 6], "stays": [0, 0],
                                                "wool": [206, 206]})
        for record in records_of("shear_station", "grazes"):
            self.assertEqual(record["spread"]["shorn"], [0, 0])
        self.assertEqual(dict(ShearStation.arithmetic()["fires"]),
                         {"armed": 2, "armed_again": 2})

    def test_the_twin_is_never_armed_and_fails_at_armed_in_every_copy(self):
        """The twin -- its observer turned away -- failed at ``armed`` in
        every copy of every frame, its dispenser never triggered and its
        shears kept: one trace a frame, deterministic."""
        for record in records_of("shear_station_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"],
                                  record["deterministic"], len(record["groups"])),
                                 ("fail", 0, True, 1))
                self.assertTrue(record["failures"][0]["expect"].startswith(
                    f"{TWIN_FAILS['shear_station_twin']} at "))
                self.assertIsNone(record["measures"]["armed"])


class PlayTests(unittest.TestCase):
    """What the fourteenth group's runs taught the shipped play table, the
    casing classes and the tilings: nothing."""

    def test_the_play_table_holds_twenty_two_entries_none_new(self):
        """``proven.PLAYED`` holds the twenty-two entries group 13 left: the
        group's passing records played a dispenser's ``triggered`` --
        :data:`PLAYS` -- which the table held already, and nothing else. The
        later track's group 15 added a twenty-third after it, the beehive's
        ``honey_level``, and its group 17 a twenty-fourth, the red bed's
        ``occupied``, which this pin sets aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:beehive",
                                                   "minecraft:red_bed"}), 22)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played = {}
        for family in FAMILIES:
            for record in raw(family):
                if record["verdict"] == "fail":
                    self.assertIsNone(record["played"])
                    continue
                key = (record["rule"], record["scenario_name"])
                self.assertEqual(record["played"],
                                 {"minecraft:dispenser": ["triggered"]} if key in PLAYS
                                 else {}, key)
                for block, names in record["played"].items():
                    played.setdefault(block, set()).update(names)
        self.assertEqual(played, {"minecraft:dispenser": {"triggered"}})
        self.assertLessEqual({"triggered"}, set(proven.PLAYED["minecraft:dispenser"]))

    def test_the_casing_classes_and_tilings_stand_as_they_were(self):
        """``proven.CLASSES`` holds the two casing classes phase 3 opened, and
        none of the group's: the cooker and the station ran in one casing; and
        ``proven.TILINGS`` the twenty-six group 13 left, none pinned by the
        group, whose rules are of fixed size. The later track's group 17 added
        a twenty-seventh, the portal gold farm's, and its group 18 a
        twenty-eighth, the arithmetic unit's, which this pin sets aside."""
        self.assertEqual(len(proven.CLASSES), 2)
        members = {member for found in proven.CLASSES.values() for member in found.members}
        pins = {record["pin"] for family in FAMILIES for record in raw(family)}
        self.assertEqual(members & pins, set())
        later = set(probe_tests.GROUP17_FAMILIES) | set(probe_tests.GROUP18_FAMILIES)
        self.assertEqual(len([tiling for tiling in proven.TILINGS.values()
                              if not families_of(tiling) & later]), TILINGS)
        for tiling in proven.TILINGS.values():
            self.assertEqual(families_of(tiling) & set(FAMILIES), set())
        for made in cases_by_rule().values():
            for _, _, circuit, _, _ in made:
                self.assertIsNone(circuit.tiles)


class EarlierTests(unittest.TestCase):
    """The forty-four families vendored before the group, as they stood."""

    def test_the_forty_four_families_before_stand_as_they_were(self):
        """The forty-four families named before the group are the committed
        families but the group's three, the later track's group 15's two, its
        group 16's two, its group 17's two and its group 18's one, each fixture
        there and naming 26.4.1; their verdicts are the 1,964 over 487 the
        table held after group 13, each group's families adding what its own
        pins count, no layout of theirs pinned by a family of the group; none
        of their records is a stage; and each of their verdicts is one its own
        family's fixture still records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP14
        self.assertEqual(len(before), 44)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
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
                       probe_tests.GROUP11_FAMILIES, probe_tests.GROUP12_FAMILIES,
                       probe_tests.GROUP13_FAMILIES):
            for family, (verdicts, layouts) in groups.items():
                with self.subTest(family=family):
                    self.assertEqual((counted[family][0], len(counted[family][1])),
                                     (verdicts, layouts))
        for family in sorted(before):
            with self.subTest(family=family):
                data = families[family]
                self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
                self.assertFalse(any(record.get("stage") for record in data["cases"]))
                table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
                for pin in counted.get(family, (0, set()))[1]:
                    self.assertEqual(
                        [(v.rule, v.facing, v.mirrored, v.outcome) for v in table[pin]],
                        [(v.rule, v.facing, v.mirrored, v.outcome)
                         for v in proven.VERDICTS[pin]], pin)


#: The herds' seeded run, as the steward's G-6 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.HERDS_VENDOR.split("/"))

#: The machines, as the herds' world writes them, in the order the run
#: read them.
SEEDED_LABELS = ("cooker", "pen", "station")

#: Each read of the run, in order: ``first``; the cooker's three -- fed,
#: its chick on the slab and its chicken cooked; the pen's cull; the
#: station's two -- its sheep shorn and its wool in the chest; and
#: ``last``.
SEEDED_READS = ("first", "cooker_fed", "cooker_on_slab", "cooker_cooked", "pen_culled",
                "station_shorn", "station_wool", "last")

#: What each chest held, by label, from the read it was filled at to the
#: last: the cooker's three ingots and, once cooked, its one chicken and
#: no feather; the pen's two beef and one leather, which G-6 counted and
#: which are chance, held only by the run's ranges, 1 to 3 and 0 to 2; and
#: the station's two wool, chance too, held to 1 to 3.
SEEDED_CHESTS = {
    "cooker": {"cooker_fed": {stock.SORTED_FIRST: 3},
               "cooker_cooked": {stock.SORTED_FIRST: 3, stock.COOKED_CHICKEN: 1}},
    "pen": {"pen_culled": {stock.BEEF: 2, stock.LEATHER: 1}},
    "station": {"station_shorn": {stock.WOOL: 2}},
}

#: How many of each kind the run asked: a count at the cooker's chest,
#: hen hopper and dispenser when fed, at its chest twice when cooked, and
#: at the station's dispenser; a range of feathers, beef, leather and wool;
#: the cooker's dispenser and comparator at rest and the station's turf
#: grass again; the sheep in its cell, shorn, twice; the chick on the slab;
#: and the herd, 24.
SEEDED_ASKED = {"counts": 6, "ranges": 4, "expects": 3, "entities_at": 2,
                "entities_in": 1, "entities_counted": 1}


def masked(result) -> dict:
    """``result`` through :func:`without_minted_uuids`, and the UUIDs each
    ``discard_abs`` event names written as :data:`MINTED` too: the game
    mints each spawned mob a new UUID every run, and a discard that takes
    them away names them, so a second vendoring writes other bytes in those
    lists, and in the entity reads that hold the mobs, which no test here
    compares whole."""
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


def _in_cell(entity, cell) -> bool:
    return all(low <= axis < low + 1 for axis, low in zip(entity["pos"], cell))


class SeededHerdsTests(unittest.TestCase):
    """The herds' seeded run the game made, judged again. The world
    ``bm.herds_world`` makes -- a copy of the 26.4.1 fixture, padded, into
    which ``Builder.machine`` wrote the chicken cooker and the shear station
    (each ``run, staged``) and the cramming pen (``run``) -- seeded into the
    game's test server by the command ``--make-herds`` printed and worked in
    place: the cooker fed ingots and a chick spawned in its flow, read on
    the slab and cooked; 25 cows spawned in the pen, 24 counted after the
    cull and taken away; a sheep spawned in the station, its turf placed
    dirt and grass again, read shorn and taken away. The result, less its
    timings, is ``fixtures/machines/seeded/herds.json``.

    What differs from run to run is the UUID the game mints each mob, which
    :func:`masked` masks wherever the record is compared whole, where the
    mobs stand, and the beef, leather and wool the drops count, which only
    the ranges the run asked hold.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.herds_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group14-herds-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        world = os.path.join(cls.directory, "world")
        cls.given = bm.herds_world(world)
        cls.save = MinecraftSave.load(world)
        cls.measures = bm.herds_measures(cls.given)
        parser = bm._parser()
        command = bm.herds_command(world, cls.given, cls.measures)
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.puts = bm._puts(cls.args.put)
        cls.asked_ = {
            "counts": bm._holds_at(cls.args.holds_at, cls.names, parser),
            "ranges": bm._holds_between(cls.args.holds_between, cls.names, parser),
            "expects": bm._expects(cls.args.expect, cls.names, parser),
            "entities_at": bm._entities_at(cls.args.entity_at, cls.names, parser),
            "entities_in": bm._entities_in(cls.args.entity_in, cls.names, parser),
            "entities_counted": bm._entities_counted(cls.args.entities_in, cls.names,
                                                     parser)}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.HERDS_VENDOR} is not there: the herds' seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-herds DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def asked(self, **more) -> dict:
        return {"dimension": OVERWORLD, "then": self.then, **self.asked_, **more}

    def shot(self, word: str, index: int) -> dict:
        return self.result["snapshots"][f"{word}_{index}"]

    def cells(self, label: str) -> dict:
        return self.given[label]["cells"]

    def reads(self) -> list:
        return [event for event in self.result["events"] if event["op"] == "entities_abs"]

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, the cooker's one put of three ingots,
        each mob spawned with no free will where its rule's scenario spawns
        it -- the chick in the flow, 25 cows on the pen's floor, the sheep
        in its cell -- the turf placed dirt and grass, and the herd and the
        sheep taken away by the discards, the sheep's naming the UUID it was
        spawned with -- and a snapshot of each box at each of the eight
        reads, and an entity read of each."""
        result = masked(self.result)
        self.assertEqual((result["id"], result["dimension"]), (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(list(self.given), list(SEEDED_LABELS))
        self.assertEqual(self.boxes, bm.herds_boxes(self.given))
        self.assertEqual(self.names, SEEDED_READS)
        steps = [step for step in bm.seeded_steps(self.boxes, puts=self.puts,
                                                  then=self.then, wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        (put,) = [event for event in events if event["op"] == "put_abs"]
        self.assertEqual((tuple(put["at"]), put["item"], put["count"], put["done"]),
                         (self.cells("cooker")["hen_hopper"], bm.HERDS_ITEM,
                          bm.HERDS_FED, True))
        spawns = [event for event in self.result["events"] if event["op"] == "spawn_abs"]
        self.assertEqual([(tuple(event["at"]), event["type"]) for event in spawns],
                         [(self.cells("cooker")["flow"], stock.HEN)]
                         + [(self.cells("pen")["floor"], stock.COW)] * bm.HERDS_COWS
                         + [(self.cells("station")["sheep"], stock.SHEEP)])
        self.assertEqual({(event["free_will"], len(event["uuids"])) for event in spawns},
                         {(False, 1)})
        self.assertEqual(len({uuid for event in spawns for uuid in event["uuids"]}),
                         bm.HERDS_COWS + 2)
        discards = [event for event in self.result["events"]
                    if event["op"] == "discard_abs"]
        self.assertEqual([(event["count"], event["by_type"]) for event in discards],
                         [(bm.HERDS_COWS - 1, {stock.COW: bm.HERDS_COWS - 1}),
                          (1, {stock.SHEEP: 1})])
        self.assertEqual(discards[1]["uuids"], spawns[-1]["uuids"])
        cows = {uuid for event in spawns[1:-1] for uuid in event["uuids"]}
        self.assertLessEqual(set(discards[0]["uuids"]), cows)
        places = [(tuple(event["at"]), event["state"]) for event in self.result["events"]
                  if event["op"] == "place_abs"]
        turf = self.cells("station")["turf"]
        self.assertEqual(places, [(turf, bm.HERDS_BITTEN),
                                  (turf, "minecraft:grass_block[snowy=false]")])
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_the_command_asks_what_g6_asked(self):
        """The printed command asks 6 counts, 4 ranges, 3 expects, 2
        entities at a cell, 1 entity in a box and 1 count of a herd, each a
        kind the judge holds, so the empty finding below is no empty
        question; its waits are what the vendored records give -- the
        chick read on the slab 200 ticks after its spawn and its chicken
        541, the cooker's ``gone`` and 40 -- and every one of them, the
        last among them, 40 or more."""
        self.assertEqual({kind: len(found) for kind, found in self.asked_.items()},
                         SEEDED_ASKED)
        self.assertEqual(self.measures, {
            "cooker": {"on_slab": 9, "gone": 392, "cooked": 501, "on_slab_read": 200,
                       "cooked_read": 541},
            "pen": {"culled": 11}, "station": {"shorn": 6}})
        waits = [value for verb, value in self.then if verb == "wait"]
        self.assertTrue(waits)
        self.assertGreaterEqual(min(waits + [self.args.wait]), bm.HERDS_SETTLE)
        self.assertEqual(self.args.wait, bm.HERDS_SETTLE)
        ((name, kind, fewest, most, low, high),) = self.asked_["entities_counted"]
        self.assertEqual((name, kind, fewest, most, (low, high)),
                         ("pen_culled", stock.COW, 24, 24, self.given["pen"]["box"]))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held: the cooker's chest asked one ingot more than it was fed, the
        herd asked 25, and the wool asked a range its 2 fall outside."""
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **self.asked()), [])
        chest = self.cells("cooker")["chest"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            counts=self.asked_["counts"] + [("cooker_fed", chest, stock.SORTED_FIRST, 4)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(chest), found[0])
        low, high = self.given["pen"]["box"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            entities_counted=[("pen_culled", stock.COW, 25, 25, low, high)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("pen_culled", found[0])
        wool = self.cells("station")["chest"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            ranges=[range_ for range_ in self.asked_["ranges"] if range_[2] != stock.WOOL]
            + [("station_wool", wool, stock.WOOL, 3, 3)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn(str(wool), found[0])

    def test_each_chest_fills_at_its_read_and_holds_it_to_the_last(self):
        """Each machine's chest held nothing at ``first`` and, from the
        read its machine fills it at to ``last``, what
        :data:`SEEDED_CHESTS` says -- the cooker's ingots and its one cooked
        chicken, the pen's beef and leather, the station's wool -- each
        within the range the run asked where it is chance; the cooker's hen
        hopper and dispenser held nothing at every read and the station's
        dispenser its one pair of shears."""
        for index, label in enumerate(SEEDED_LABELS):
            chest = self.cells(label)["chest"]
            held = {}
            for word in SEEDED_READS:
                held = SEEDED_CHESTS[label].get(word, held)
                with self.subTest(machine=label, read=word):
                    self.assertEqual(_held(self.shot(word, index), chest), held)
                    if label == "cooker":
                        for role in ("hen_hopper", "dispenser"):
                            self.assertEqual(_held(self.shot(word, index),
                                                   self.cells(label)[role]), {})
                    if label == "station":
                        self.assertEqual(_held(self.shot(word, index),
                                               self.cells(label)["dispenser"]),
                                         {stock.SHEARS: ShearStation().shears})
        for name, cell, item, low, high in self.asked_["ranges"]:
            label = name.partition("_")[0]
            count = _held(self.shot(name, SEEDED_LABELS.index(label)), cell).get(item, 0)
            self.assertTrue(low <= count <= high, (name, item, count))

    def test_each_mob_stands_where_its_read_asks_and_none_after(self):
        """The chick stands on the slab at ``cooker_on_slab`` and nowhere at
        any other read, the lava having taken it by ``cooker_cooked``; the
        herd is 24 cows in the pen at ``pen_culled`` alone; the sheep stands
        in its cell, shorn, at ``station_shorn`` and ``station_wool`` alone;
        and each of the cooker's and the station's carts stands at its bin,
        empty, at every read, and no other entity stands in any box."""
        reads = self.reads()
        self.assertEqual(len(reads), len(SEEDED_READS) * len(self.boxes))
        mobs = {("cooker", "cooker_on_slab"): (stock.HEN, 1, self.cells("cooker")["slab"]),
                ("pen", "pen_culled"): (stock.COW, 24, None),
                ("station", "station_shorn"): (stock.SHEEP, 1,
                                               self.cells("station")["sheep"]),
                ("station", "station_wool"): (stock.SHEEP, 1,
                                              self.cells("station")["sheep"])}
        for r, word in enumerate(SEEDED_READS):
            for index, label in enumerate(SEEDED_LABELS):
                with self.subTest(machine=label, read=word):
                    found = reads[r * len(self.boxes) + index]["entities"]
                    carts = [entity for entity in found
                             if entity["id"] == CART]
                    if label == "pen":
                        self.assertEqual(carts, [])
                    else:
                        (cart,) = carts
                        self.assertTrue(_in_cell(cart, self.cells(label)["bin"]), cart)
                        self.assertIn("Items:[]", cart["nbt"])
                    others = [entity for entity in found
                              if entity["id"] != CART]
                    wanted = mobs.get((label, word))
                    if wanted is None:
                        self.assertEqual(others, [])
                        continue
                    kind, count, cell = wanted
                    self.assertEqual([entity["id"] for entity in others], [kind] * count)
                    if cell is not None:
                        for entity in others:
                            self.assertTrue(_in_cell(entity, cell), entity)
                    if kind == stock.SHEEP:
                        self.assertIn("Sheared:1b", others[0]["nbt"])

    def test_every_read_is_first_but_for_the_bitten_turf(self):
        """Every box at every read after ``first`` is ``first``'s, state for
        state as the palette names it -- every hopper, dispenser,
        comparator, dust, water and lava cell -- but for the station's
        turf, dirt at ``station_shorn``, where the run placed it so, and
        grass again from ``station_wool``: each machine at rest at every
        read."""
        turf = self.cells("station")["turf"]
        for index in range(len(self.boxes)):
            first = bm._snapshot_cells(self.shot("first", index))
            for word in SEEDED_READS[1:]:
                with self.subTest(box=index, read=word):
                    found = bm._snapshot_cells(self.shot(word, index))
                    self.assertEqual(set(found), set(first))
                    moved = {cell: found[cell] for cell in first
                             if found[cell] != first[cell]}
                    if index == 2 and word == "station_shorn":
                        self.assertEqual(moved, {turf: bm.HERDS_BITTEN})
                    else:
                        self.assertEqual(moved, {})

    def test_the_world_holds_the_three_at_run_two_of_them_staged(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables: each machine at ``run`` in 26.4.1 -- the cooker
        and the station with their stages, ``run, staged``, at interior
        classes, the pen with none, holding no dust -- each its catalog
        sample, and ``finish()`` leaving not judged only the nets the run
        asks of the game."""
        levels = {label: (machine["result"].proof.level, machine["result"].proof.game,
                          machine["result"].proof.staged, machine["positional"])
                  for label, machine in self.given.items()}
        self.assertEqual(levels, {
            "cooker": ("run", GAME, STAGES["chicken_cooker"], True),
            "pen": ("run", GAME, (), False),
            "station": ("run", GAME, STAGES["shear_station"], True)})
        self.assertEqual(bm.HERDS_LEVELS, {label: level for label, (level, _, _, _)
                                           in levels.items()})
        for label in ("cooker", "station"):
            self.assertIsNotNone(self.given[label]["site"])
            self.assertTrue(str(self.given[label]["result"].proof).startswith(
                f"run, staged, {GAME}: "))
        self.assertEqual(self.given["cooker"]["rule"], ChickenCooker())
        self.assertEqual(self.given["pen"]["rule"], CrammingPen())
        self.assertEqual(self.given["station"]["rule"], ShearStation())
        self.assertEqual(self.given["pen"]["unjudged"], ())
        for label in ("cooker", "station"):
            self.assertTrue(self.given[label]["unjudged"])
            for line in self.given[label]["unjudged"]:
                self.assertIn("not judged: net ", line)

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
