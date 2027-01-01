"""What the game did with the later track's ninth group, up and across a
row, as the probe vendored it: DropperElevator (``--family droppers``) and
PistonHarvester (``--family harvesters``), in all eight frames, and the
seeded run of the two written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/``:
``droppers.json``, the lift at 1, 2 and 3 units -- its ``lift`` at each and
its ``restart`` at 2 -- and its twin at 1 (the steward's G-1); and
``harvesters.json``, the row at 1, 2, 3 and 14 plants and its twin at 1
(G-2). Every record read here through a trace is judged again from that
trace, against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, once a process and
shared with ``PinTests``. Nothing here starts the game; the fixtures and
``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench, at every hash class and sixteen seamed
  residues, 2,720 copies; every rule passing in every frame, every copy
  holding, its wake changing nothing; every twin failing, no copy holding;
  what each played; the shipped table holding the group's 72 verdicts over
  9 layouts, 1,636 over 446 in all.
* ``LiftTests``: the lift's ``first``, ``all`` and ``stopped`` at the
  arithmetic's ticks, ``8 H + 8``, ``8 H + 188`` and ``8 H + 6`` -- 32, 212
  and 30; 56, 236 and 54; 80, 260 and 78 -- in every copy, one trace a
  frame (DESIGN.md 4.1); its ``restart`` at 68, 55 and 54; the twin's
  stack left in dropper 1.
* ``HarvestTraceTests``: the harvester's traces are chance, and a record
  of it keeps none.
* ``HarvestTests``: every stroke out and back in 3 ticks, three rounds, in
  every copy; the counts read after the waits, ``2 n`` exactly and ``4 n``
  to ``6 n``; the twin cutting nothing.
* ``TilingTests``: the lift's tiling at counts 1, 2 and 3 and the row's at
  1, 2, 3 and 14; eighteen tilings over the families named up to the
  group; the tiling keys every record carries.
* ``TiledTests``: the lift of 4 and 5 units and the row of 4, 6 and 13
  plants, which no run made, ``tiled`` under the shipped tables at an
  interior site in all eight frames, and the row of 6 written ``tiled``.
* ``PlayTests``: the play table still at twenty-one entries, the group
  teaching it nothing.
* ``EarlierTests``: the thirty-three families vendored before the group
  standing as they were in the shipped table.
* ``SeededHarvestsTests``: ``fixtures/machines/seeded/harvests.json``, the
  seeded run of G-3, judged again over the world ``bm.harvests_world``
  makes now: the lifts' reads to the number, the rows' by range.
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
from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import catalog, proven, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.droppers import DropperElevator
from heaton_voxel.craft.build.machines.harvester import PistonHarvester
from heaton_voxel.craft.build.machines.scenario import FRAMES, Grow, Holds, Snapshot
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group8_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR, MachineSceneCase
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR, MachineSceneCase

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

#: The ninth group's two rules, by the family each is vendored in.
GROUP9 = {"DropperElevator": "droppers", "PistonHarvester": "harvesters"}

#: The two families, and how many records each holds, one a case's
#: scenario a frame: the lift's ``lift`` at 1, 2 and 3 units, its
#: ``restart`` at 2 and its twin's ``lift`` at 1, five in eight frames;
#: the row's ``harvest`` at 1, 2, 3 and 14 plants and its twin's at 1,
#: five in eight frames.
FAMILIES = {"droppers": 40, "harvesters": 40}

#: The layouts the group adds to the shipped table, and the verdicts, one
#: a layout a frame, whatever scenarios it carries: four for the lift (the
#: lift of 2 carrying ``lift`` and ``restart`` in one), five for the row.
LAYOUTS, VERDICTS = 4 + 5, 8 * (4 + 5)

#: The shipped table's size before the group -- group 8's 1,493 verdicts
#: over 366 layouts and harness H1's 71 over 71 -- and after it.
BEFORE, AFTER = (1564, 437), (1636, 446)

#: How many tilings the shipped table holds after the group: the sixteen
#: before it, the lift's and the row's.
TILINGS = 18

#: Both hold dust, so every copy stood at every hash class and sixteen
#: seamed residues, an execution of 272, two launches of five repeats.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: The twins, each its rule's one, both at one unit.
TWINS = {"dropper_elevator_1_twin", "piston_harvester_1_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

STONE = "minecraft:stone"
AIR = "minecraft:air"
LEVER = "minecraft:lever"
DROPPER = "minecraft:dropper"
PISTON = "minecraft:piston"
WIRE = "minecraft:redstone_wire"
#: What a row cuts, and what its chest and the pieces in the air hold.
WART = "minecraft:nether_wart"
INGOT = "minecraft:iron_ingot"

#: The lift's counts the game ran, and the row's.
LIFT_UNITS = (1, 2, 3)
HARVEST_UNITS = (1, 2, 3, 14)

#: The lift's measures at each count, written out from DESIGN.md 4.1 and
#: never read from the code: ``first``, ``all`` and ``stopped``, ``8 H +
#: 8``, ``8 H + 188`` and ``8 H + 6`` with ``H = 3 count``.
LIFT_TICKS = {1: (32, 212, 30), 2: (56, 236, 54), 3: (80, 260, 78)}

#: The restart's measures at 2 units, as G-1 vendored them in every copy:
#: the chest holding all 8 ingots 68 ticks after the second pull, the box
#: still 55 ticks after the first push back -- 67 ticks after the pull,
#: with items in the column -- and 54 after the second, and nothing loose
#: once restored.
RESTART = {"all": 68, "halted": 55, "none_loose": 55, "stopped": 54}

#: What the lift lifts in its samples, and how many: 16 iron ingots, and 8
#: in the restart.
LIFTED, RESTARTED = 16, 8

#: The row's stroke -- the box still 3 ticks after each throw of the lever
#: -- and its three rounds, two young and one ripe.
STROKE = 3
ROUNDS = 3

#: What each passing record says it played, by ``(case id, scenario)``,
#: written out here: the lift its lever and its droppers, its restart --
#: which reads no dropper between its throws -- its lever alone; the row
#: its lever, its pistons and its dust. A twin's names nothing.
_ROW_PLAY = {LEVER: ["powered"], PISTON: ["extended"], WIRE: ["power"]}
PLAYED = {**{(f"dropper_elevator_{n}", "lift"): {DROPPER: ["triggered"],
                                                 LEVER: ["powered"]}
             for n in LIFT_UNITS},
          ("dropper_elevator_2", "restart"): {LEVER: ["powered"]},
          **{(f"piston_harvester_{n}", "harvest"): _ROW_PLAY for n in HARVEST_UNITS}}


def young_wait(count: int) -> int:
    """The ticks the row of ``count`` plants waits before its young count,
    ``60 + 32 count`` (DESIGN.md 4.2)."""
    return 60 + 32 * count


def ripe_wait(count: int) -> int:
    """The ticks the row of ``count`` plants waits before its ripe count,
    ``60 + 40 count``."""
    return 60 + 40 * count


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the ninth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP9:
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
        raise KeyError(f"{family} is no family of the ninth group: read it "
                       f"through cases_of, which keeps no parsed copy")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def cases_of(family: str) -> list:
    """Any committed family's records: the group's own two from the copy
    :func:`document` keeps, every other family parsed afresh and dropped
    once read."""
    if family in FAMILIES:
        return raw(family)
    return probe_tests.shipped(f"{family}.json")["cases"]


def records_of(case_id: str, scenario: str | None = None) -> list:
    """The raw records of ``case_id``, of one scenario where it is named,
    in the fixture's order."""
    family = GROUP9[owner()[case_id]]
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


def failures(case_id: str) -> list:
    """The failures of ``case_id``'s one outcome in each frame, ``[(step,
    cell, asked, found, kind), ...]``, one list a frame, in ``FRAMES``
    order."""
    family = GROUP9[owner()[case_id]]
    found = []
    for record in records_of(case_id):
        (outcome,) = judged(family, record).outcomes
        found.append([(f.step, f.cell, f.asked, f.found, f.kind)
                      for f in outcome.failures])
    return found


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id and each of its scenarios, in all eight frames
        -- each record pinned to the unturned circuit it was compiled from,
        positional, at every class and sixteen seamed residues, 2,720
        copies."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP9[rule]].add((case_id, facing, mirrored,
                                                  scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP9))
        self.assertEqual(set(owner()), {case_id for case_id, _ in PLAYED} | TWINS)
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
                        (pins[record["rule"]], case.placed, True, True, family),
                        record["rule"])
                    self.assertEqual(
                        (record["runs"]["copies"], record["classes"], len(record["seams"])),
                        (POSITIONAL_COPIES, "all", pm.SEAMS), record["rule"])
        self.assertEqual({(record["rule"], record["scenario_name"]) for record
                          in raw("droppers") if record["scenario_name"] != "lift"},
                         {("dropper_elevator_2", "restart")})
        self.assertEqual({record["scenario_name"] for record in raw("harvesters")},
                         {"harvest"})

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
        changing nothing -- the lift with one trace, the row with none, its
        ``Grow`` making its trace chance -- and every twin's failed, no copy
        holding, its wake changing nothing, one trace. Its verdicts, read
        off the fixture and the shipped table alike, are one a frame in
        ``FRAMES`` order, carrying every scenario of the case -- the lift of
        2 its ``lift`` and ``restart`` in one -- each run in 26.4 at
        DataVersion 5136, two launches of five repeats, at every class and
        sixteen residues: so a rule's sample written in a 26.4 world at an
        interior site is ``run``."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP9[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                chance = family == "harvesters" and expect == "pass"
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8 * len(scenarios))
                    for record in found:
                        held = POSITIONAL_COPIES if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"], record["build_changes"] or {}),
                            (expect, held, 0, not chance, {}))
                        case = compiled_of(record)
                        self.assertEqual(pm.trace_by_chance(case), family == "harvesters")
                        self.assertEqual(pm.deterministic_required(case),
                                         family == "droppers")
                        if chance:
                            self.assertEqual((record["trace"], record["groups"]),
                                             (None, None))
                            self.assertEqual(judged(family, record).outcomes, ())
                            continue
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, POSITIONAL_COPIES, held, True, 0))
                        self.assertEqual(len(judgment.digests), 1)
                        self.assertEqual(judgment.digests[0], judgment.groups[0].trace)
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
                                 tuple(s.name for s in scenarios), GAME, DATA_VERSION,
                                 pm.LAUNCHES, pm.REPEATS, True, proven.ALL_CLASSES,
                                 pm.SEAMS))
        self.assertEqual(set(twins), TWINS)

    def test_each_passing_record_played_what_its_rule_plays(self):
        """Each passing record names what its copies showed played, as
        :data:`PLAYED` writes it out, and changed nothing of the build -- in
        its trace judged again, where it keeps one; a twin's names
        neither."""
        for family in FAMILIES:
            for record in raw(family):
                key = (record["rule"], record["scenario_name"])
                with self.subTest(case=key, frame=frame_of(record)):
                    if record["rule"] in TWINS:
                        self.assertEqual((record["played"], record["build_changes"]),
                                         (None, None))
                        continue
                    self.assertEqual((record["played"], record["build_changes"]),
                                     (PLAYED[key], {}))
                    if family == "harvesters":
                        continue
                    judgment = judged(family, record)
                    self.assertEqual((judgment.played, judgment.build_changes),
                                     (PLAYED[key], {}))

    def test_the_shipped_table_holds_the_groups_72_verdicts_over_9_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its nine layouts -- each a case of the two families' and pinned by
        one family alone -- and the 1,564 over 437 before them, counted over
        the families named before the group: 1,636 verdicts over 446
        layouts in all, counted as ``sum(len(v) for v in
        proven.VERDICTS.values())``, and eighteen tilings."""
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
        self.assertEqual(by_family, {"droppers": (32, 4), "harvesters": (40, 5)})
        before = probe_tests.FAMILIES_BEFORE_GROUP9
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_H1, BEFORE)
        self.assertEqual(probe_tests.GROUP9_FAMILIES, by_family)
        self.assertEqual(probe_tests.GROUP9_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.AFTER_GROUP9,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP9, AFTER)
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
        self.assertEqual(len(proven.CLASSES), 2)


class LiftTests(unittest.TestCase):
    """DropperElevator and its twin as ``droppers.json`` keeps what the game
    did with them."""

    def test_the_samples_are_1_2_3_units_on_stone_and_21_is_refused(self):
        """The samples are the lift at :attr:`DropperElevator.UNITS`, 1, 2
        and 3, on stone, its ``restart`` at 2 alone, and the twin at 1; a
        lift of 21 units is refused, naming its limit a choice."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "DropperElevator"}
        self.assertEqual(sorted(found), sorted([f"dropper_elevator_{n}" for n in LIFT_UNITS]
                                               + ["dropper_elevator_1_twin"]))
        self.assertEqual((DropperElevator.UNITS, DropperElevator.MOST), (LIFT_UNITS, 20))
        for case_id, sample in found.items():
            self.assertEqual(sample.casing.name, STONE)
            scenarios = [name for _, cid, _, made, _ in cases_by_rule()["DropperElevator"]
                         if cid == case_id for name in (s.name for s in made)]
            self.assertEqual(scenarios, ["lift", "restart"] if case_id == "dropper_elevator_2"
                             else ["lift"], case_id)
        with self.assertRaises(NBTError) as raised:
            DropperElevator(21)
        self.assertIn("20 units at most", str(raised.exception))

    def test_every_lift_delivers_at_the_arithmetics_tick_in_every_copy(self):
        """Every ``lift`` record of the rule, at 1, 2 and 3 units in all
        eight frames, held in all 2,720 copies with one trace: the chest
        holding its first ingot at ``first``, its sixteenth at ``all`` and
        the box still ``stopped`` after the push back, at :data:`LIFT_TICKS`
        -- ``8 H + 8``, ``8 H + 188`` and ``8 H + 6``, which the rule's
        ``arithmetic()`` works out too -- every dropper empty and nothing
        loose read at ``all``; its spread none, the trace being one. Judged
        again from its trace, its measures are the record's."""
        for n in LIFT_UNITS:
            h = 3 * n
            first, everything, stopped = LIFT_TICKS[n]
            self.assertEqual((first, everything, stopped), (8 * h + 8, 8 * h + 188, 8 * h + 6))
            self.assertEqual(everything - first, 12 * (LIFTED - 1))
            rule = samples()[f"dropper_elevator_{n}"]
            self.assertEqual(rule.arithmetic(),
                             {"first": first, "all": everything, "stopped": stopped})
            self.assertEqual(rule.measures(), {"lift": rule.arithmetic()})
            wanted = {"first": first, "all": everything, "stopped": stopped,
                      "none_loose": everything,
                      **{f"empty_{level}": everything for level in range(h)}}
            for record in records_of(f"dropper_elevator_{n}", "lift"):
                with self.subTest(units=n, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual((record["held"], record["deterministic"]),
                                     (POSITIONAL_COPIES, True))
                    self.assertEqual(judged("droppers", record).measures, wanted)

    def test_the_restart_halts_with_items_in_the_column_and_delivers_them_all(self):
        """The lift of 2's ``restart``, in all eight frames, held in all
        2,720 copies with one trace: pushed back 67 ticks after the pull
        with items in the column, still at ``halted`` 55 ticks later, as at
        rest in its states; pulled again, every one of its 8 ingots in the
        chest at ``all``, 68 ticks on; pushed back, still at ``stopped``,
        54; nothing loose -- :data:`RESTART`, the same in every frame."""
        found = records_of("dropper_elevator_2", "restart")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(record["measures"], RESTART)
                self.assertIsNone(record["spread"])
                self.assertEqual((record["verdict"], record["held"], record["deterministic"]),
                                 ("pass", POSITIONAL_COPIES, True))
                self.assertEqual(judged("droppers", record).measures, RESTART)
        (restart,) = [s for s in samples()["dropper_elevator_2"].scenarios()
                      if s.name == "restart"]
        holds = [step for step in restart.steps if isinstance(step, Holds)
                 and step.name == "all"]
        self.assertEqual([(step.item, step.count) for step in holds],
                         [(DropperElevator.ITEM, RESTARTED)])
        self.assertEqual(DropperElevator.ITEM, stock.SORTED_FIRST)
        self.assertEqual(stock.SORTED_FIRST, INGOT)

    def test_the_twin_leaves_its_stack_in_dropper_1_and_fails_at_first(self):
        """The twin, unit 0's first chain repeater turned round, failed in
        each of the eight frames with no copy holding and one trace: in
        every frame the same three failures -- the chest empty at ``first``
        and at ``all``, and dropper 1 holding the whole stack of 16 where
        ``empty_1`` asked none -- and nothing else: dropper 0 passed every
        ingot up, dropper 2 holds none, nothing spilled. The box was still
        10 ticks after the push back."""
        found = failures("dropper_elevator_1_twin")
        self.assertEqual(len(found), 8)
        chest, dropper_1 = (0, 3, 0), (0, 1, 0)
        rule = samples()["dropper_elevator_1_twin"]
        self.assertEqual((rule.chest, rule.droppers[1]), (chest, dropper_1))
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, [
                    ("first", chest, f"holds 1 {INGOT}", f"holds 0 {INGOT}", "assertion"),
                    ("all", chest, f"holds {LIFTED} {INGOT}", f"holds 0 {INGOT}",
                     "assertion"),
                    ("empty_1", dropper_1, "holds 0 of any item",
                     f"holds {LIFTED} of any item", "assertion")])
        first, everything, _ = LIFT_TICKS[1]
        wanted = {"first": None, "all": None, "stopped": 10, "none_loose": everything,
                  **{f"empty_{level}": everything for level in range(3)}}
        for record in records_of("dropper_elevator_1_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"],
                                  record["deterministic"], record["measures"]),
                                 ("fail", 0, True, wanted))


#: Where G-2 vendored the harvester's records.
HARVESTERS = os.path.join(MACHINES, "harvesters.json")

#: The rule's poses, in order: each round's ``out_<r>`` straight after the
#: ``Still`` of its cut and ``home_<r>`` after its return, the two young
#: rounds and the ripe one.
POSES = tuple(f"{word}_{r}" for r in range(ROUNDS) for word in ("out", "home"))


@functools.lru_cache(maxsize=None)
def harvest_cases(n: int) -> tuple:
    """Every case of the harvester of ``n`` plants -- the rule's and, at one
    plant, the twin's -- compiled in eight frames as the probe compiles it,
    ``((case id, expect, compiled), ...)``."""
    found = []
    for case_id, circuit, scenarios, expect in PistonHarvester(n).cases():
        for compiled in pm.compile_circuit_cases(case_id, "harvesters", circuit, scenarios,
                                                 expect=expect, frames=FRAMES,
                                                 data_version=proven.DATA_VERSION):
            found.append((case_id, expect, compiled))
    return tuple(found)


@functools.lru_cache(maxsize=None)
def harvester_records() -> tuple:
    """The records of ``harvesters.json``, in the fixture's order."""
    with open(HARVESTERS, encoding="utf-8") as handle:
        return tuple(json.load(handle)["cases"])


class HarvestTraceTests(unittest.TestCase):
    """The harvester's traces are chance, its round-2 poses are why nearly
    every copy at 14 plants is one of its own, and a record of it keeps
    none."""

    def test_every_harvest_case_is_judged_on_its_assertions(self):
        """Every case at 1, 2, 3 and 14 plants and the twin, in all eight
        frames, is one the probe judges on its assertions, its trace free
        on a rerun: a ``Grow`` in its scenario makes both so."""
        for n in HARVEST_UNITS:
            cases = harvest_cases(n)
            self.assertEqual(len(cases), 16 if n == 1 else 8)
            for case_id, expect, case in cases:
                with self.subTest(case=case_id, frame=(case.facing, case.mirrored)):
                    self.assertTrue(any(isinstance(step, Grow)
                                        for step in case.scenario.steps))
                    self.assertFalse(pm.deterministic_required(case))
                    self.assertTrue(pm.trace_by_chance(case))

    def test_the_rule_reads_six_poses_the_last_two_after_the_ripe_cut(self):
        """The rule's scenario reads ``out_<r>`` and ``home_<r>`` for each of
        its three rounds, the third round's two after the ``Grow`` that
        ripens the plants, so their snapshots catch a ripe plant's pieces in
        transit; the twin's reads none. Were the round-2 poses dropped, the
        expectation above, about one trace a copy at 14 plants, would
        change with them."""
        for n in HARVEST_UNITS:
            for case_id, expect, case in harvest_cases(n):
                with self.subTest(case=case_id, frame=(case.facing, case.mirrored)):
                    names = tuple(name for _, _, name in case.scenario.poses())
                    if expect == "fail":
                        self.assertEqual(names, ())
                        continue
                    self.assertEqual(names, POSES)
                    steps = case.local.steps
                    grown = max(i for i, step in enumerate(steps)
                                if isinstance(step, Grow))
                    late = [i for i, step in enumerate(steps)
                            if isinstance(step, Snapshot) and step.name in ("out_2", "home_2")]
                    self.assertEqual(len(late), 2)
                    self.assertLess(grown, min(late))

    def test_a_harvest_record_keeps_no_trace_however_many_its_copies_left(self):
        """Every rule record of ``harvesters.json``, at 1, 2, 3 and 14
        plants in all eight frames, passed in all 2,720 copies with no
        trace kept -- ``deterministic`` false, ``trace`` and ``groups``
        null, no ``travels`` and no ``groups_met`` -- so the fixture holds
        nothing of the traces the probe held, one a copy or nearly at 14
        plants."""
        found = {}
        for record in harvester_records():
            if record["rule"] in {f"piston_harvester_{n}" for n in HARVEST_UNITS}:
                found.setdefault(record["rule"], []).append(record)
        self.assertEqual(sorted(found),
                         sorted(f"piston_harvester_{n}" for n in HARVEST_UNITS))
        for case_id, records in sorted(found.items()):
            self.assertEqual(len(records), 8)
            for record in records:
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["deterministic"],
                         record["trace"], record["groups"]),
                        ("pass", POSITIONAL_COPIES, False, None, None))
                    self.assertNotIn("travels", record)
                    self.assertNotIn("groups_met", record)


class HarvestTests(unittest.TestCase):
    """PistonHarvester and its twin as ``harvesters.json`` keeps what the
    game did with them."""

    def test_the_samples_are_1_2_3_and_14_plants_on_stone_and_15_is_refused(self):
        """The samples are the row at :attr:`PistonHarvester.UNITS`, 1, 2, 3
        and 14 -- the weak end of one lever's line, 14, run and not argued
        -- on stone, in nether wart, and the twin at 1; a row of 15 is
        refused, naming the arithmetic of its line, and wheat by name."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "PistonHarvester"}
        self.assertEqual(sorted(found), sorted([f"piston_harvester_{n}" for n in HARVEST_UNITS]
                                               + ["piston_harvester_1_twin"]))
        self.assertEqual((PistonHarvester.UNITS, PistonHarvester.MOST), (HARVEST_UNITS, 14))
        for case_id, sample in found.items():
            self.assertEqual((sample.casing.name, sample.crop), (STONE, WART), case_id)
        with self.assertRaises(NBTError) as raised:
            PistonHarvester(15)
        self.assertIn("15 - count", str(raised.exception))
        with self.assertRaises(NBTError) as raised:
            PistonHarvester(3, crop="minecraft:wheat")
        self.assertIn("farmland", str(raised.exception))

    def test_every_stroke_is_3_ticks_and_the_counts_are_read_after_their_waits(self):
        """Every rule record, in all eight frames, held in all 2,720 copies
        with no trace kept: ``cut_<r>`` and ``back_<r>`` 3 in every copy of
        each of the three rounds, its spread that one number, as the rule's
        ``measures()`` works it out; and its two counts read at once after
        their waits, ``counted`` ``60 + 32 n`` and ``ripe`` ``60 + 40 n``
        ticks after the box was still -- 4 more than each wait, the 3 of the
        stroke and the tick of the read -- the same in every copy: 96, 128,
        160 and 512, and 104, 144, 184 and 624. What those reads ask is the
        count, never a window: ``counted`` exactly ``2 n`` wart, two young
        rounds of one piece a plant, and ``ripe`` ``4 n`` to ``6 n``, a ripe
        plant dropping 2 to 4."""
        for n in HARVEST_UNITS:
            rule = samples()[f"piston_harvester_{n}"]
            stroke = {f"{word}_{r}": STROKE for r in range(ROUNDS)
                      for word in ("cut", "back")}
            self.assertEqual(rule.measures(), {"harvest": stroke})
            counted, ripe = young_wait(n) + STROKE + 1, ripe_wait(n) + STROKE + 1
            self.assertEqual((counted, ripe), {1: (96, 104), 2: (128, 144), 3: (160, 184),
                                               14: (512, 624)}[n])
            wanted = {**stroke, "counted": counted, "ripe": ripe}
            (harvest,) = rule.scenarios()
            holds = {step.name: (step.item, step.count, step.at_least, step.at_most,
                                 step.within) for step in harvest.steps
                     if isinstance(step, Holds) and step.name}
            self.assertEqual(holds, {"counted": (WART, 2 * n, None, None, 0),
                                     "ripe": (WART, None, 4 * n, 6 * n, 0)})
            for record in records_of(f"piston_harvester_{n}"):
                with self.subTest(n=n, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertEqual(record["spread"],
                                     {name: [ticks, ticks] for name, ticks in wanted.items()})
                    self.assertEqual((record["verdict"], record["held"]),
                                     ("pass", POSITIONAL_COPIES))

    def test_the_twin_cuts_nothing_and_fails_at_the_first_cut_cell(self):
        """The twin, plant 0's piston pushing away from the row, failed in
        each of the eight frames with no copy holding and one trace: in
        every frame the same four failures -- the plant still young after
        ``back_0`` and after ``back_1``, the first ``Expect`` after each, and
        the chest empty at ``counted`` and at ``ripe`` -- its strokes 3
        ticks all the same, a piston pushing nothing."""
        found = failures("piston_harvester_1_twin")
        self.assertEqual(len(found), 8)
        rule = samples()["piston_harvester_1_twin"]
        (plant,), chest = rule.plants, rule.chest
        (harvest,) = rule.twin_scenarios()
        self.assertEqual(harvest.poses(), ())
        after = [next(i for i, step in enumerate(harvest.steps)
                      if getattr(step, "name", None) == f"back_{r}") + 1 for r in range(2)]
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, [
                    (f"expect #{after[0]}", plant, AIR, f"{WART}[age=0]", "assertion"),
                    (f"expect #{after[1]}", plant, AIR, f"{WART}[age=0]", "assertion"),
                    ("counted", chest, f"holds 2 {WART}", f"holds 0 {WART}", "assertion"),
                    ("ripe", chest, f"holds 4 to 6 {WART}", f"holds 0 {WART}",
                     "assertion")])
        wanted = {**{f"{word}_{r}": STROKE for r in range(ROUNDS) for word in ("cut", "back")},
                  "counted": young_wait(1) + STROKE + 1, "ripe": ripe_wait(1) + STROKE + 1}
        for record in records_of("piston_harvester_1_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"],
                                  record["deterministic"], record["measures"]),
                                 ("fail", 0, True, wanted))


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' two tilings of the group, the lift's and the
    row's, and the tiling keys of every record of the two families."""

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

    def test_the_lifts_tiling_is_counts_1_2_3_and_4_5_and_20_share_it(self):
        """Keyed by the lift's tiling digest, which every count from 1 to 20
        shares: each count's pin the layout of the sample the catalog runs
        at it, only ``droppers`` pinning it; each frame's placed digest the
        turned tiling the code makes; no unit holding an item."""
        self.assertTiling(
            [(n, DropperElevator(n, casing=STONE).circuit()) for n in LIFT_UNITS],
            LIFT_UNITS,
            [(n, DropperElevator(n, casing=STONE).circuit()) for n in (4, 5, 20)],
            "droppers")

    def test_the_rows_tiling_is_counts_1_2_3_and_14_and_4_to_13_share_it(self):
        """Keyed by the row's tiling digest, which every count from 1 to 14
        shares: its four counts the game ran, 14 among them, run and not
        argued, only ``harvesters`` pinning it."""
        self.assertTiling(
            [(n, PistonHarvester(n, casing=STONE).circuit()) for n in HARVEST_UNITS],
            HARVEST_UNITS,
            [(n, PistonHarvester(n, casing=STONE).circuit()) for n in (4, 6, 13)],
            "harvesters")

    def test_the_table_holds_eighteen_tilings_two_of_them_the_groups(self):
        """Eighteen tilings of the families named up to this group: the
        sixteen before it, each still held by its own group's test, and the
        lift's and the row's, which no twin is a count of. Counted over
        those families by name, never as the whole table, so a tiling a
        later group vendors moves nothing here."""
        ours = {DropperElevator(1, casing=STONE).circuit().tiling_digest(),
                PistonHarvester(1, casing=STONE).circuit().tiling_digest()}
        self.assertEqual(len(ours), 2)
        before = probe_tests.FAMILIES_BEFORE_GROUP9
        named = before | set(probe_tests.GROUP9_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (16, TILINGS))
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
        unit -- and the twins' none."""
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
        # The lift's three counts, the lift of 2 twice for its two
        # scenarios, and the row's four, in eight frames.
        self.assertEqual(carried, 8 * (len(LIFT_UNITS) + 1 + len(HARVEST_UNITS)))


class TiledTests(MachineSceneCase):
    """The lift of 4 and 5 units and the row of 4, 6 and 13 plants, which no
    run made, under the shipped tables: ``tiled`` at an interior site in
    every frame; and the row of 6 written ``tiled``."""

    #: The floor block under each one's local ``(0, 0, 0)``, on the scene's
    #: top course of stone, at an interior site in every frame for every
    #: count asked: the lift's bottom dropper's column, as the example's
    #: ``--at 20 20``, and the row's first plant's.
    AT = (20, FLOOR, 20)

    def test_the_lift_of_4_and_5_and_the_row_of_4_6_and_13_are_tiled(self):
        """Each placed in each of the eight frames at :attr:`AT`: interior,
        no verdict pins its layout, and the shipped tables prove it
        ``tiled``, its tiling's counts having passed at that frame; the lift
        of 3 and the row of 14 at the same site ``run``."""
        for rule, tiled, ran in ((DropperElevator, (4, 5), 3),
                                 (PistonHarvester, (4, 6, 13), 14)):
            for n in tiled + (ran,):
                made = rule(n, casing=STONE)
                self.assertEqual(bool(sc.verdicts(made.circuit().layout_digest())), n == ran)
                for facing, mirrored in FRAMES:
                    with self.subTest(rule=rule.__name__, units=n, frame=(facing, mirrored)):
                        placed = made.turned(Frame(self.AT, facing, mirrored=mirrored))
                        found = shipped_proof(placed, facing, mirrored)
                        self.assertIsNotNone(found.site_class)
                        self.assertEqual((found.level, found.game, found.reason),
                                         ("run" if n == ran else "tiled", GAME, ""),
                                         str(found))

    def test_the_row_of_6_is_written_tiled_and_stands_at_rest(self):
        """The row of 6 plants, written by ``Builder.machine`` under the
        shipped tables in a 26.4 world, facing west mirrored, its lever's
        walk left out: proof ``tiled``, every cell as planned -- each plant
        ripe -- its rest verified, and ``finish()`` finding it at rest and
        faultless."""
        made = PistonHarvester(6, casing=STONE)
        _, save = self.scene()
        b = Builder(save)
        placed = made.turned(Frame(self.AT, "west", mirrored=True))
        result = b.machine(placed, walk=False)
        self.assertEqual(result.proof.level, "tiled", str(result.proof))
        planned = placed.world_cells()
        self.assertEqual(result.written + result.already, len(planned))
        for cell, state in planned.items():
            self.assertEqual(save.get_block(*cell).canonical(), state, cell)
        self.assertEqual(sum(1 for state in planned.values()
                             if state == BlockState(WART, {"age": "3"})), 6)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest), ([], []))


class PlayTests(unittest.TestCase):
    """What the ninth group's runs taught the shipped play table: nothing."""

    def test_the_play_table_keeps_its_twenty_one_entries(self):
        """``proven.PLAYED`` holds the twenty-one entries harness H1's cascade
        left, nether wart's ``age`` among them, and every block the two
        families' passing records played is in the table with what it played: a
        dropper's ``triggered``, phase 2's, a lever's, a piston's and a dust's.
        The cut wart's ``age`` is played by no record of the group: the row's
        ripe plants are placed, grown and cut, and its records keep no trace to
        show it. The later track's group 10 added a twenty-second after it, the
        powered rail's ``powered``, its group 15 a twenty-third, the beehive's
        ``honey_level``, and its group 17 a twenty-fourth, the red bed's
        ``occupied``, all of which this pin sets aside."""
        later = {"minecraft:powered_rail", "minecraft:beehive", "minecraft:red_bed"}
        self.assertLessEqual(later, group3.PLAYED_LATER)
        self.assertEqual(len(set(proven.PLAYED) - later), 21)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        self.assertEqual(proven.PLAYED[WART], frozenset({"age"}))
        self.assertEqual(proven.PLAYED[DROPPER], frozenset({"triggered"}))
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault(block, set()).update(names)
        self.assertEqual(played, {LEVER: {"powered"}, DROPPER: {"triggered"},
                                  PISTON: {"extended"}, WIRE: {"power"}})
        for block, names in played.items():
            self.assertLessEqual(names, proven.PLAYED[block], block)
            self.assertIn(block, group3.PLAYED_BEFORE, block)


class EarlierTests(unittest.TestCase):
    """The thirty-three families vendored before the group, as they
    stood."""

    def test_the_thirty_three_families_before_stand_as_they_were(self):
        """The thirty-three families named before the group are the committed
        families but the group's two, the later track's group 10's two, its
        group 11's three, its group 12's two, its group 13's two, its group
        14's three, its group 15's two, its group 16's two, its group 17's two
        and its group 18's one, each fixture there and naming 26.4; their
        verdicts are the 1,564 over 437 the table held after harness H1's
        cascade, each group's families adding what its own pins count, no
        layout of theirs pinned by a family of the group; and each of their
        verdicts is one its own family's fixture still records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP9
        self.assertEqual(len(before), 33)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP10_FAMILIES)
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
                       probe_tests.GROUP7_FAMILIES, probe_tests.GROUP8_FAMILIES):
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


#: The harvests' seeded run, as the steward's G-3 vendors it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.HARVESTS_VENDOR.split("/"))

#: The lifts' and the rows' labels, as the harvests' world writes them.
SEEDED_LIFTS = ("lift of 2", "lift of 5")
SEEDED_ROWS = ("row of 3", "row of 6")


def _contents(text: str) -> dict:
    """``{item: count}`` of a container's stored text, summed over slots."""
    found = {}
    for stack in parse_snbt(text).get("Items", ()):
        stack = dict(stack)
        found[str(stack["id"])] = found.get(str(stack["id"]), 0) + int(stack["count"])
    return found


class SeededHarvestsTests(unittest.TestCase):
    """The harvests' seeded run the game made, judged again. The world
    ``bm.harvests_world`` makes -- a copy of the 26.4 fixture, padded, into
    which ``Builder.machine`` wrote the dropper elevator of 2 units
    (``run``) and of 5 (``tiled``) and the piston harvester of 3 plants
    (``run``) and of 6 (``tiled``) -- seeded into the game's test server by
    the command ``--make-harvests`` printed and worked in place: each lift
    fed 16 ingots, lifted, read a tick before its sixteenth and at it, and
    stopped; each row cut, returned and counted, as written, ripe. The
    result, less its timings, is ``fixtures/machines/seeded/harvests.json``.

    What is exact and what is held to a range, as the development run G-D2
    (which wrote nothing here) showed: each lift's chest holds
    15 at ``lift2_1`` and ``lift5_1`` and 16 at ``lift2_2`` and
    ``lift5_2``, every dropper untriggered and empty and the clock's box as
    at ``first`` once stopped, and no entity in a lift's box -- all held to
    the number; while what a ripe plant drops is the level's random, 2 to 4
    pieces, so each row's chest at ``row3_3`` and ``row6_3`` is held to
    ``2 n`` to ``4 n``, never to a number, and the entities its reads store
    only to being wart, in that row's box, after its lever. The three runs
    so far, G-D2, a second development run and the vendoring run G-3, wrote
    the same bytes -- 11 and 14, and no entity read in any -- each in a world
    made from the one fixture, where the wart's loot is drawn from a named
    random sequence (``minecraft:blocks/nether_wart`` in the 26.4 jar's loot
    table), which would explain it, though nobody has traced it in the
    bytecode. The rows are held to a range all the same, since a change to
    the order of the cuts or to the world would move the count; not because
    a count has been seen to vary.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.harvests_command`` prints for it, read by the bench's own
    readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group9-harvests-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.harvests_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.harvests_command(cls.directory, cls.given,
                                      bm.harvests_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.ends = [bm._box(box[:3], box[3:]) for box in cls.args.box_ends]
        cls.puts = bm._puts(cls.args.put)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.holds = bm._holds(cls.args.holds)
        cls.counts = bm._holds_at(cls.args.holds_at, cls.names, parser)
        cls.ranges = bm._holds_between(cls.args.holds_between, cls.names, parser)

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.HARVESTS_VENDOR} is not there: the harvests' seeded run "
                      f"has not been vendored (python tools/bench_machine.py "
                      f"--make-harvests DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def index(self, label: str, which: str) -> int:
        """The index of a machine's box among the run's, ``boxes`` then
        ``ends``: a lift's ``clock``, ``column`` or ``whole`` box, a row's
        ``whole``."""
        machine = self.given[label]
        if which == "whole" and label in SEEDED_LIFTS:
            return len(self.boxes) + self.ends.index(machine["box"])
        if which == "whole":
            return self.boxes.index(machine["box"])
        return self.boxes.index(machine["read"][("clock", "column").index(which)])

    def shot(self, word: str, index: int) -> dict:
        return self.result["snapshots"][f"{word}_{index}"]

    def held(self, word: str, index: int, cell) -> BlockState:
        return BlockState.parse(bm._snapshot_cells(self.shot(word, index))[cell])

    def contents(self, word: str, index: int, cell) -> dict:
        return _contents(self.shot(word, index)["block_entities"][
            ",".join(str(v) for v in cell)])

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, each lift's 16 ingots put in its bottom
        dropper, each lever used twice -- and a snapshot of each box at each
        read, each lift's whole box only at ``first`` and ``last``. Its
        entity reads store nothing in a lift's box, and what they store in a
        row's box is chance: only wart items, only after that row's lever."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(list(self.given), list(SEEDED_LIFTS + SEEDED_ROWS))
        self.assertEqual(self.boxes, [box for label in self.given
                                      for box in self.given[label]["read"]])
        self.assertEqual(self.ends, [self.given[label]["box"] for label in SEEDED_LIFTS])
        self.assertEqual(self.names, ("first",)
                         + tuple(f"{prefix}_{k}" for prefix in ("lift2", "lift5",
                                                                "row3", "row6")
                                 for k in (1, 2, 3)) + ("last",))
        self.assertEqual([(cell, item, count) for cell, item, count, _ in self.puts],
                         [(self.given[label]["cells"]["bottom"], "minecraft:iron_ingot", 16)
                          for label in SEEDED_LIFTS])
        steps = [step for step in bm.seeded_steps(self.boxes, puts=self.puts,
                                                  then=self.then, wait=self.args.wait,
                                                  ends=self.ends)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        levers = [tuple(event["at"]) for event in events if event["op"] == "pull_abs"]
        self.assertEqual(levers, [self.given[label]["cells"]["lever"]
                                  for label in self.given for _ in range(2)])
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            [f"{word}_{index}" for word in self.names for index in range(len(self.boxes))]
            + [f"{word}_{len(self.boxes) + k}" for word in ("first", "last")
               for k in range(len(self.ends))]))
        every = self.boxes + self.ends
        for name, shot in self.result["snapshots"].items():
            low, high = every[int(name.rsplit("_", 1)[1])]
            self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)), name)
        reads = [event for event in events if event["op"] == "entities_abs"]
        order = [(word, index) for word in self.names for index in range(len(every))
                 if index < len(self.boxes) or word in ("first", "last")]
        self.assertEqual(len(reads), len(order))
        rows = {self.index(label, "whole"): bm.HARVESTS_PREFIXES[label]
                for label in SEEDED_ROWS}
        for (word, index), event in zip(order, reads):
            self.assertEqual((event["from"], event["to"]),
                             tuple(list(corner) for corner in every[index]))
            if not event["entities"]:
                continue
            with self.subTest(read=word, box=index):
                self.assertIn(index, rows)
                self.assertGreaterEqual(self.names.index(word),
                                        self.names.index(f"{rows[index]}_1"))
                for entity in event["entities"]:
                    self.assertEqual(entity["id"], "minecraft:item")
                    self.assertIn(f'id:"{WART}"', entity["nbt"])

    def test_the_command_asks_the_lifts_exactly_and_the_rows_by_range(self):
        """The command holds each lift's chest to 15 at ``<lift>_1`` and to
        16 at ``<lift>_2``, of the ingot and of any, each a ``--holds-at``;
        and each row's chest at ``<row>_3`` to ``2 n`` to ``4 n``, of wart
        and of any, each a ``--holds-between`` and never a ``--holds-at``,
        since what a ripe plant drops is chance."""
        for label, prefix in ((label, bm.HARVESTS_PREFIXES[label])
                              for label in SEEDED_LIFTS):
            chest = self.given[label]["cells"]["chest"]
            with self.subTest(machine=label):
                for word, count in ((f"{prefix}_1", 15), (f"{prefix}_2", 16)):
                    for item in ("minecraft:iron_ingot", None):
                        self.assertIn((word, chest, item, count), self.counts)
        for label in SEEDED_ROWS:
            prefix, n = bm.HARVESTS_PREFIXES[label], self.given[label]["rule"].count
            chest = self.given[label]["cells"]["chest"]
            with self.subTest(machine=label):
                self.assertEqual([r for r in self.ranges if r[1] == chest],
                                 [(f"{prefix}_3", chest, WART, 2 * n, 4 * n),
                                  (f"{prefix}_3", chest, None, 2 * n, 4 * n)])
                self.assertEqual([c for c in self.counts if c[1] == chest], [])
        self.assertEqual(len(self.ranges), 2 * len(SEEDED_ROWS))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held: the lift of 2's chest asked 16 a tick early, where it held 15,
        and the row of 3's chest asked a range just past what it held."""
        asked = {"dimension": OVERWORLD, "then": self.then, "expects": self.expects,
                 "same": self.same, "holds": self.holds, "counts": self.counts,
                 "ranges": self.ranges, "ends": self.ends}
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes, **asked), [])
        chest = self.given["lift of 2"]["cells"]["chest"]
        found = bm.seeded_faults(self.result, self.save, self.boxes,
                                 **{**asked, "counts": self.counts
                                    + [("lift2_1", chest, None, 16)]})
        self.assertEqual(len(found), 1)
        self.assertIn(str(chest), found[0])
        self.assertIn("lift2_1", found[0])
        chest = self.given["row of 3"]["cells"]["chest"]
        held = sum(self.contents("row3_3", self.index("row of 3", "whole"), chest).values())
        found = bm.seeded_faults(self.result, self.save, self.boxes,
                                 **{**asked, "ranges": self.ranges
                                    + [("row3_3", chest, None, held + 1, held + 2)]})
        self.assertEqual(len(found), 1)
        self.assertIn(str(chest), found[0])
        self.assertIn("row3_3", found[0])

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any put or use, the game held every box it read as the
        writer stored it: every cell's state the game's own text of the
        state stored there, and that state the one the circuit settled, air
        where it writes none."""
        compared = 0
        every = self.boxes + self.ends
        owners = {index: label for label in self.given
                  for index, box in enumerate(every)
                  if box == self.given[label]["box"] or box in self.given[label]["read"]}
        self.assertEqual(sorted(owners), list(range(len(every))))
        for index, label in sorted(owners.items()):
            written = self.given[label]["placed"].world_cells()
            with self.subTest(machine=label, box=index):
                for cell, text in bm._snapshot_cells(self.shot("first", index)).items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse("minecraft:air"))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared += 1
        self.assertEqual(compared, sum(len(self.shot("first", index)["cells"])
                                       for index in range(len(every))))

    def test_each_lift_lifts_its_stack_to_the_tick_and_rests_stopped(self):
        """Each lift's chest holds 15 ingots at ``<lift>_1``, a tick before
        the arithmetic's ``all``, and 16 at ``<lift>_2``, and still 16 at
        ``last``, nothing else; once stopped, at ``<lift>_3`` and at
        ``last``, every dropper untriggered and empty and the clock's box
        cell for cell, block entities and all, as at ``first``. These
        reads are exact: the lift moves no piece by chance."""
        for label in SEEDED_LIFTS:
            prefix = bm.HARVESTS_PREFIXES[label]
            cells = self.given[label]["cells"]
            column, clock = self.index(label, "column"), self.index(label, "clock")
            with self.subTest(machine=label):
                self.assertEqual(self.contents("first", column, cells["chest"]), {})
                self.assertEqual(self.contents("first", column, cells["bottom"]), {})
                for word, count in ((f"{prefix}_1", 15), (f"{prefix}_2", 16),
                                    (f"{prefix}_3", 16), ("last", 16)):
                    self.assertEqual(self.contents(word, column, cells["chest"]),
                                     {"minecraft:iron_ingot": count}, word)
                for word in (f"{prefix}_3", "last"):
                    for cell in cells["droppers"]:
                        held = self.held(word, column, cell)
                        self.assertEqual((held.name, held.properties["triggered"]),
                                         ("minecraft:dropper", "false"), (word, cell))
                        self.assertEqual(self.contents(word, column, cell), {},
                                         (word, cell))
                    self.assertEqual(bm._snapshot_cells(self.shot(word, clock)),
                                     bm._snapshot_cells(self.shot("first", clock)), word)
                    self.assertEqual(self.shot(word, clock)["block_entities"],
                                     self.shot("first", clock)["block_entities"], word)

    def test_each_row_cuts_its_plants_and_its_chest_holds_two_to_four_a_plant(self):
        """Each row, cut ripe as written: every piston extended at
        ``<row>_1``, every plant cell air at ``<row>_2``, and at ``<row>_3``
        and at ``last`` every hopper empty and the chest holding wart and
        nothing else, ``2 n`` to ``4 n`` of it -- a range, since what a ripe
        plant drops is drawn at random (every run so far, G-D2 and G-3
        among them, held 11 of 3 plants and 14 of 6, byte for byte the same
        file; the range is what a change to the cuts or the world could
        move)."""
        for label in SEEDED_ROWS:
            prefix, n = bm.HARVESTS_PREFIXES[label], self.given[label]["rule"].count
            cells = self.given[label]["cells"]
            whole = self.index(label, "whole")
            with self.subTest(machine=label):
                self.assertEqual((len(cells["plants"]), len(cells["pistons"])), (n, n))
                for cell in cells["pistons"]:
                    held = self.held(f"{prefix}_1", whole, cell)
                    self.assertEqual(held.properties["extended"], "true", cell)
                for cell in cells["plants"]:
                    self.assertEqual(self.held("first", whole, cell).name, WART, cell)
                    self.assertEqual(self.held(f"{prefix}_2", whole, cell).name,
                                     "minecraft:air", cell)
                self.assertEqual(self.contents("first", whole, cells["chest"]), {})
                for word in (f"{prefix}_3", "last"):
                    held = self.contents(word, whole, cells["chest"])
                    self.assertEqual(set(held), {WART}, word)
                    self.assertGreaterEqual(held[WART], 2 * n, word)
                    self.assertLessEqual(held[WART], 4 * n, word)
                    for cell in cells["hoppers"]:
                        self.assertEqual(self.contents(word, whole, cell), {},
                                         (word, cell))


if __name__ == "__main__":
    unittest.main()
