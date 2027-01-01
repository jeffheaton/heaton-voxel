"""What the game did with the later track's twelfth group, streams and
bubble lifts, as the probe vendored it: the water the game made of each
rule's sources (``--family captures``), ItemStream (``--family streams``)
and BubbleLift (``--family bubbles``), each in all eight frames, and the
seeded run of two streams and two lifts written into one world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did: the steward's G-2 wrote
``fixtures/machines/captured/captures.json`` and from it the generated
``heaton_voxel/craft/build/machines/captured.py``; G-4 wrote
``fixtures/machines/streams.json``, the stream at 1, 2 and 3 units and its
twin at 1, and ``bubbles.json``, the lift at rises 3, 4 and 5 and its twin
at 3; and G-6 wrote ``fixtures/machines/seeded/streams.json``. Every record
of the two families is judged again from its own trace, against the case
the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``; every
capture record is judged again here from its own trace against the
capture case the probe compiles now, and gate 10 is run again over them.
Nothing here starts the game; the fixtures, ``captured.py`` and
``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the frozen driver; neither positional, 10 copies at ten
  interior classes; every rule passing in every frame, every copy holding,
  its wake changing nothing, one trace though it drops -- each family is
  one of ``ONE_TRACE_DROPS`` -- every twin failing, no copy holding; no
  entity planned; nothing played; the shipped table holding the group's 64
  verdicts over 8 layouts, 1,900 over 479 in all.
* ``StreamTests`` and ``LiftTests``: each rule's ticks as the game gave
  them, which its ``arithmetic()`` is, written out here; each twin failing
  at ``first`` in every copy, its water as it was.
* ``CaptureTests``: the capture fixture, every record of it a pass of one
  trace whose wake changed exactly the cells its water makes; gate 10 over
  the records judged again, giving the eight units the shipped
  ``captured.py`` holds, which composes byte for byte to the file and is
  the table S5's and S6's tests were built on; each capture's settled cells
  the rule's own laid cells in every frame; no capture layout a verdict,
  and the fixture no family's.
* ``SettledTests``: over the 26.4 stone scene, every rule and twin laid
  with the shipped water contained and settled, each lift's sources
  unsettled where the game makes a column, and each stream's sources --
  which ``survey.settled`` reads at rest, since it asks only the water a
  plan lays -- running into a cell its capture made, which ``contained``
  names.
* ``TilingTests``: the stream's and the lift's tilings, 25 over the
  families named up to the group, the captures' none of them.
* ``TiledTests``: a stream of 4 and a lift of rise 6, which no run made,
  ``tiled`` under the shipped tables in all eight frames.
* ``PlayTests``: the play table still at twenty-two entries before the beehive
  the later track's group 15 taught it.
* ``EarlierTests``: the forty families vendored before the group standing
  as they were in the shipped table.
* ``SeededStreamsTests``: ``fixtures/machines/seeded/streams.json``, the
  seeded run of G-6, judged again over the world ``bm.streams_world`` makes
  now, through ``tests/test_bench_machine.py``'s ``without_minted_uuids``
  wherever the record is compared whole.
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
import types
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import captured, catalog, proven, stock
from heaton_voxel.craft.build.machines import proof as machine_proof
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.bubbles import BubbleLift
from heaton_voxel.craft.build.machines.cooker import ChickenCooker
from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm
from heaton_voxel.craft.build.machines.grinder import SpawnerGrinder
from heaton_voxel.craft.build.machines.ironfarm import IronFarm
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.build.machines.streams import ItemStream
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.survey import contained, settled
from heaton_voxel.nbt import NBTError
from heaton_voxel.snbt import parse_snbt
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group11_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_bench_machine as bench_tests
    from tests import test_bubble_lift as lift_tests
    from tests import test_chicken_cooker as cooker_tests
    from tests import test_group3_runs as group3
    from tests import test_iron_farm as iron_tests
    from tests import test_item_stream as stream_tests
    from tests import test_portal_gold_farm as gold_tests
    from tests import test_probe_machines as probe_tests
    from tests import test_spawner_grinder as grinder_tests
    from tests.machine_scene import FLOOR, MachineSceneCase
else:
    import test_bench_machine as bench_tests
    import test_bubble_lift as lift_tests
    import test_chicken_cooker as cooker_tests
    import test_group3_runs as group3
    import test_iron_farm as iron_tests
    import test_item_stream as stream_tests
    import test_portal_gold_farm as gold_tests
    import test_probe_machines as probe_tests
    import test_spawner_grinder as grinder_tests
    from machine_scene import FLOOR, MachineSceneCase

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment
shipped_proof = group3.shipped_proof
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

#: The twelfth group's two rules, by the family each is vendored in.
GROUP12 = {"ItemStream": "streams", "BubbleLift": "bubbles"}

#: The two families, and how many records each holds, one a case's scenario
#: a frame: the stream's ``ride`` at 1, 2 and 3 units and its twin's at 1;
#: the lift's ``rise`` at rises 3, 4 and 5 and its twin's at 3; each four
#: cases in eight frames.
FAMILIES = {"streams": 32, "bubbles": 32}

#: The scenario each family's cases are asked.
SCENARIOS = {"streams": "ride", "bubbles": "rise"}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: layout a frame: four for the stream, four for the lift.
LAYOUTS, VERDICTS = 4 + 4, 8 * (4 + 4)

#: The shipped table's size before the group -- group 11's -- and after it.
BEFORE, AFTER = (1836, 471), (1900, 479)

#: How many tilings the shipped table holds after the group: the
#: twenty-three before it, the stream's and the lift's.
TILINGS = 25

#: Neither family holds dust or a piston, so every case of either ran one
#: copy an execution at an interior class the probe drew, two launches of
#: five repeats.
COPIES = pm.LAUNCHES * pm.REPEATS

#: The interior classes the probe stood every copy of the two families and
#: of the captures at, one an execution, the ten it draws for every family
#: that is not positional, as ``tests/test_group11_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: The twins: the stream's at one unit, the lift's at rise 3.
TWINS = {"item_stream_1_twin", "bubble_lift_3_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The stream's counts the game ran, and the lift's rises.
STREAM_UNITS = (1, 2, 3)
RISES = (3, 4, 5)

#: The tick each rule's first iron ingot reached its chest after the drop,
#: as G-4 vendored it in every copy of every frame, by count or rise.
#: Written out here, never read from the code: DESIGN.md section 1 has them
#: measured by the design's development rounds, and the game gave each
#: again.
FIRST = {"streams": {1: 35, 2: 52, 3: 69}, "bubbles": {3: 22, 4: 24, 5: 25}}

#: The 64th ingot reached the chest this many ticks after the first, one
#: hopper beat of 8 for each after it, and nothing was left lying from that
#: tick on: ``all`` and ``none_left`` both ``first + 504``.
ALL_AFTER = 8 * 63

#: Where the twins' ``none_left`` was read, its step ending as the rule's
#: at the twin's size: 64 ingots lying loose there, which the twin fails.
TWIN_NONE_LEFT = {"streams": 35 + ALL_AFTER, "bubbles": 22 + ALL_AFTER}

#: The capture fixture, and the generated table composed from it.
CAPTURE_FIXTURE = os.path.join(MACHINES, "captured", "captures.json")
CAPTURED_PY = os.path.join(_ROOT, *pm.CAPTURED_PATH.split("/"))

#: The capture family's cases, each asked ``capture`` in eight frames, and
#: how many cells each one's first wake changed: every cell of water the
#: stream's sources do not lay, ``8 n``, the twin's eight; every shaft
#: source of a lift turned to a column and its head's flow, ``rise + 1``,
#: the twin's four; since the fourteenth group, the chicken cooker's
#: trough, its one flow; since the sixteenth, the spawner grinder's sump,
#: its sweep's 63 flows and its trench's 7; and, since the seventeenth, the
#: iron farm's sluice, its four lanes' 28, and the portal gold farm's race,
#: seven a lane.
CAPTURE_CHANGES = {"item_stream_1_sources": 8, "item_stream_2_sources": 16,
                   "item_stream_3_sources": 24, "item_stream_1_twin_sources": 8,
                   "bubble_lift_3_capture": 4, "bubble_lift_4_capture": 5,
                   "bubble_lift_5_capture": 6, "bubble_lift_3_twin_capture": 4,
                   "chicken_cooker_capture": 1, "spawner_grinder_capture": 70,
                   "iron_farm_capture": 28, "portal_gold_farm_race_1": 7,
                   "portal_gold_farm_race_2": 14, "portal_gold_farm_race_3": 21}

#: The rules the family ``captures`` runs, each asked its ``captures()``.
CAPTURE_RULE_CLASSES = (ItemStream, BubbleLift, ChickenCooker, SpawnerGrinder,
                        IronFarm, PortalGoldFarm)


def _water(level: int) -> str:
    return f"minecraft:water[level={level}]"


UP = "minecraft:bubble_column[drag=false]"
DOWN = "minecraft:bubble_column[drag=true]"

#: The captured table the game settled, written out here from DESIGN.md
#: section 1's table and G-2's report: the stream's unit, its fall at level
#: 8 over the hopper and its row's flows at 1 to 7 back from the source,
#: tiled by its step at 1, 2 and 3; the twin's, its source over the well
#: and its flows running back up; the lift's, its three shaft cells rising
#: columns and the head's flow at level 1, tiled at rises 3, 4 and 5; and
#: the twin's, its columns dragging on magma; and the fourteenth group's
#: cooker's trough, its one flow at level 1 beside the source, the rule's
#: and its twin's alike; and the sixteenth group's grinder's sump, nine
#: files of the sweep each running south from its source at levels 1 to 7
#: and the trench east from its one, the rule's and its twin's alike, no
#: cell of it falling; and the seventeenth group's, the iron farm's sluice,
#: four lanes each running south from its source at levels 1 to 7 at one
#: count, and the portal gold farm's race, one such lane, tiled at 1, 2 and
#: 3, each its rule's and its twin's alike. Keyed by the sources digest each
#: rule names.
UNITS = {
    ItemStream.unit(): ("ItemStream", (7, 1, 0), (1, 2, 3), {
        (0, 1, 0): _water(8),
        **{(7 - level, 2, 0): _water(level) for level in range(1, 8)}}),
    ItemStream.twin_unit(): ("ItemStream", None, (), {
        (0, 1, 0): _water(8),
        **{(level, 2, 0): _water(level) for level in range(1, 8)}}),
    BubbleLift.unit(): ("BubbleLift", (0, 1, 0), (1, 2, 3), {
        **{(0, up, 0): UP for up in (1, 2, 3)}, (0, 4, 0): _water(1)}),
    BubbleLift.unit(twin=True): ("BubbleLift", None, (), {
        **{(0, up, 0): DOWN for up in (1, 2, 3)}, (0, 4, 0): _water(1)}),
    ChickenCooker.unit(): ("ChickenCooker", None, (), {(2, 2, 1): _water(1)}),
    SpawnerGrinder.unit(): ("SpawnerGrinder", None, (), {
        **{(across, 23, out): _water(out) for across in range(9) for out in range(1, 8)},
        **{(across, 22, 8): _water(across) for across in range(1, 8)}}),
    IronFarm.unit(): ("IronFarm", None, (), {
        (across, 11, out): _water(out) for across in range(4) for out in range(1, 8)}),
    PortalGoldFarm.unit(): ("PortalGoldFarm", (1, 0, 0), (1, 2, 3), {
        (0, 25, 1 + level): _water(level) for level in range(1, 8)}),
}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the twelfth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP12:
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
        raise KeyError(f"{family} is no family of the twelfth group")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def records_of(case_id: str) -> list:
    """The raw records of ``case_id``, in the fixture's order."""
    family = GROUP12[owner()[case_id]]
    return [record for record in raw(family) if record["rule"] == case_id]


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


def measures(family: str, size: int) -> dict:
    """The measures a passing record keeps at ``size``, a stream's count
    or a lift's rise: :data:`FIRST`'s, and the 64th in and nothing lying
    :data:`ALL_AFTER` after it."""
    first = FIRST[family][size]
    return {"first": first, "all": first + ALL_AFTER, "none_left": first + ALL_AFTER}


# -- the capture family -----------------------------------------------------


@functools.lru_cache(maxsize=None)
def capture_document() -> dict:
    """``fixtures/machines/captured/captures.json`` as the file holds it,
    parsed afresh once a process."""
    with open(CAPTURE_FIXTURE, encoding="utf-8") as handle:
        return json.load(handle)


@functools.lru_cache(maxsize=None)
def capture_cases() -> dict:
    """``{(rule, facing, mirrored, scenario name): case}`` for every case
    of the family ``captures`` the probe compiles now at 26.4's DataVersion
    (``probe_machines.capture_cases``), which also keeps each case's rule
    and tiles for gate 10."""
    return {(case.rule, case.facing, case.mirrored, case.local.name): case
            for case in pm.capture_cases(DATA_VERSION)}


@functools.lru_cache(maxsize=None)
def capture_judgments() -> tuple:
    """Every record of the capture fixture judged again from its own trace,
    in the fixture's order: ``(record, case, outcome, judgment)``, the
    judgment the shape gate 10 reads (its ``case``, ``traces`` and
    ``verdict``) -- the verdict the record's, which the outcome must bear
    out. A record no case answers, or whose trace the fixture does not
    hold, is an ``AssertionError`` naming it."""
    data = capture_document()
    found = []
    for record in data["cases"]:
        key = (record["rule"], record["facing"], record["mirrored"],
               record["scenario_name"])
        case = capture_cases().get(key)
        if case is None:
            raise AssertionError(f"captures.json records {key}, and no capture case "
                                 f"the probe compiles now is it")
        digest = record["trace"]
        if digest not in data["traces"]:
            raise AssertionError(f"captures.json records {key} with the trace "
                                 f"{str(digest)[:12]}, which it does not hold")
        trace = data["traces"][digest]
        outcome = pm._outcome(case, trace, digest, None)
        judgment = types.SimpleNamespace(case=case, traces={digest: trace},
                                         verdict=record["verdict"])
        found.append((record, case, outcome, judgment))
    return tuple(found)


def race_lanes(case_id: str) -> int:
    """How many lanes a capture of the portal gold farm's race lays."""
    return int(case_id.rsplit("_", 1)[1])


def capture_rule(case_id: str):
    """The circuit the game's capture of ``case_id`` is the water of: the
    stream of ``n`` units or the lift of a rise, or the twin of either, or
    the chicken cooker, the spawner grinder or the iron farm, whose twins
    lay the same water, or the portal gold farm as wide as the race -- the
    race of one lane the narrowest farm's, 2 wide, whose first lane it is
    (:func:`capture_water`)."""
    if case_id == "chicken_cooker_capture":
        return ChickenCooker().circuit()
    if case_id == "spawner_grinder_capture":
        return SpawnerGrinder().circuit()
    if case_id == "iron_farm_capture":
        return IronFarm().circuit()
    if case_id.startswith("portal_gold_farm_race_"):
        return PortalGoldFarm(max(race_lanes(case_id), PortalGoldFarm.NARROWEST)).circuit()
    if case_id == "item_stream_1_twin_sources":
        return ItemStream(1).twin()
    if case_id == "bubble_lift_3_twin_capture":
        return BubbleLift(3).twin()
    words = case_id.split("_")
    if case_id.startswith("item_stream_"):
        return ItemStream(int(words[2])).circuit()
    return BubbleLift(int(words[2])).circuit()


def capture_sources(case_id: str):
    """The sources circuit the capture of ``case_id`` laid."""
    if case_id == "chicken_cooker_capture":
        return ChickenCooker.sources()
    if case_id == "spawner_grinder_capture":
        return SpawnerGrinder.sources()
    if case_id == "iron_farm_capture":
        return IronFarm.sluice()
    if case_id.startswith("portal_gold_farm_race_"):
        return PortalGoldFarm.race(race_lanes(case_id))
    if case_id == "item_stream_1_twin_sources":
        return ItemStream(1).twin_sources()
    if case_id == "bubble_lift_3_twin_capture":
        return BubbleLift(3).twin_sources()
    words = case_id.split("_")
    if case_id.startswith("item_stream_"):
        return ItemStream(int(words[2])).sources()
    return BubbleLift(int(words[2])).sources()


def laid_water(circuit) -> dict:
    """``{local cell: state text}`` of every cell a circuit lays as captured
    water: each ``stream`` part's and each ``bubbles`` part's."""
    found = {}
    for part in circuit.parts:
        if part.kind in ("stream", "bubbles"):
            found[tuple(part.at)] = state_text(circuit.blocks[tuple(part.at)])
    return found


def capture_water(case_id: str) -> dict:
    """The water the rule lays where the capture of ``case_id`` had the
    game make it: all of :func:`capture_rule`'s, but of the portal gold
    farm's the race's own lanes alone, since no farm is one lane wide."""
    water = laid_water(capture_rule(case_id))
    if case_id.startswith("portal_gold_farm_race_"):
        lanes = race_lanes(case_id)
        water = {cell: text for cell, text in water.items() if cell[0] < lanes}
    return water


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rule's catalog samples
        make -- each case id and its one scenario, in all eight frames --
        each record pinned to the unturned circuit it was compiled from:
        neither positional, ten copies at the ten interior classes of
        :data:`CLASSES` and no seamed residue."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP12[rule]].add((case_id, facing, mirrored,
                                                   scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP12))
        self.assertEqual(set(owner()), (
            {f"item_stream_{n}" for n in STREAM_UNITS}
            | {f"bubble_lift_{rise}" for rise in RISES} | TWINS))
        self.assertEqual(len(owner()), LAYOUTS)
        self.assertEqual(len(set(pins.values())), LAYOUTS)
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                self.assertEqual({r["scenario_name"] for r in raw(family)},
                                 {SCENARIOS[family]})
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

    def test_every_record_ran_in_26_4_with_the_frozen_driver(self):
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
        frames, every copy holding, its wake changing nothing, one trace --
        required of it though its scenario drops, since each family is one
        of ``ONE_TRACE_DROPS`` -- and every twin's failed, no copy holding,
        one trace. No trace is chance. Its verdicts, read off the fixture
        and the shipped table alike, are one a frame in ``FRAMES`` order,
        each run in 26.4 at DataVersion 5136, two launches of five repeats,
        not positional, at every class."""
        self.assertEqual(pm.ONE_TRACE_DROPS, frozenset(FAMILIES))
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP12[rule]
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
                             record["deterministic"], record["build_changes"] or {}),
                            (expect, held, 0, True, {}))
                        if expect == "pass":
                            self.assertIsNone(record["groups"])
                        else:
                            (group,) = record["groups"]
                            self.assertEqual(
                                (group["trace"], group["copies"], group["classes"],
                                 group["seams"]),
                                (record["trace"], COPIES, CLASSES, []))
                        case = compiled_of(record)
                        self.assertFalse(pm.trace_by_chance(case))
                        self.assertTrue(pm.deterministic_required(case))
                        self.assertIsNotNone(record["trace"])
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, COPIES, held, True, 0))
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
                                 DATA_VERSION, pm.LAUNCHES, pm.REPEATS, False,
                                 proven.ALL_CLASSES, 0))
        self.assertEqual(set(twins), TWINS)

    def test_no_record_plans_an_entity_or_played_anything(self):
        """No case of either family names a plan field -- its drop is the
        bench's ``Drop``, which needs none -- so no record carries a plan or
        a containment, as gate 9's rule-2 clause holds of every case that
        names none; and each passing record shows nothing played and the
        build unchanged, in its trace judged again as well, a twin's naming
        neither, as ``null``."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    self.assertNotIn("plan", record)
                    self.assertNotIn("containment", record)
                    if record["verdict"] == "fail":
                        self.assertEqual((record["played"], record["build_changes"]),
                                         (None, None))
                        continue
                    self.assertEqual((record["played"], record["build_changes"]), ({}, {}))
                    found = judged(family, record)
                    self.assertEqual((found.played, found.build_changes), ({}, {}))

    def test_the_shipped_table_holds_the_groups_64_verdicts_over_8_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its eight layouts -- each a case of the two families' and pinned by
        one family alone -- and the 1,836 over 471 before them, counted over
        the families named before the group: 1,900 verdicts over 479 layouts
        over the families named up to it, and twenty-five tilings; the
        casing classes as phase 3 left them."""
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
        self.assertEqual(by_family, {"streams": (32, 4), "bubbles": (32, 4)})
        before = probe_tests.FAMILIES_BEFORE_GROUP12
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP11, BEFORE)
        self.assertEqual(probe_tests.GROUP12_FAMILIES, by_family)
        self.assertEqual(probe_tests.GROUP12_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.AFTER_GROUP12,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP12, AFTER)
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


class StreamTests(unittest.TestCase):
    """ItemStream and its twin as ``streams.json`` keeps what the game did
    with them."""

    def test_the_samples_are_1_2_and_3_units_on_stone_and_17_is_refused(self):
        """The samples are the stream at :attr:`ItemStream.UNITS`, 1, 2 and
        3, on stone, the twin made by the sample at 1, in the catalog's
        order; a stream of 17 units is refused, naming its limit."""
        samples = [sample for sample, _, _, _, _ in cases_by_rule()["ItemStream"]]
        self.assertEqual(samples, [ItemStream(1)] + [ItemStream(n) for n in STREAM_UNITS])
        self.assertEqual({sample.casing.name for sample in samples}, {"minecraft:stone"})
        self.assertEqual((ItemStream.UNITS, ItemStream.MOST, ItemStream.TWIN_COUNT),
                         (STREAM_UNITS, 16, 1))
        with self.assertRaisesRegex(NBTError, "16"):
            ItemStream(17)

    def test_every_stream_rides_its_stack_in_at_the_ticks_the_game_gave(self):
        """Every passing record keeps the measures :data:`FIRST` writes
        out -- the first ingot in the chest 35, 52 and 69 ticks after the
        drop at 1, 2 and 3 units, all 64 and nothing lying 504 after it --
        in every frame, which is the rule's ``arithmetic()`` and its
        ``measures()``, and its trace judged again gives the same."""
        arithmetic = ItemStream.arithmetic()
        self.assertEqual(sorted(arithmetic), list(STREAM_UNITS))
        for n in STREAM_UNITS:
            wanted = measures("streams", n)
            self.assertEqual(dict(arithmetic[n]),
                             {"first": wanted["first"], "all": wanted["all"]})
            self.assertEqual(ItemStream(n).measures(),
                             {"ride": {"first": wanted["first"], "all": wanted["all"]}})
            self.assertLess(wanted["first"], ItemStream(n).bound())
            for record in records_of(f"item_stream_{n}"):
                with self.subTest(n=n, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(judged("streams", record).measures, wanted)

    def test_the_twin_never_fills_its_chest_and_leaves_its_water_as_it_was(self):
        """The twin, its source over the well, fails in every copy of every
        frame at ``first``, its chest holding nothing then; its ``all``
        fails as well and its stack lies loose at ``none_left``, while its
        water stands as it did at rest: the only failures are those three,
        in that order."""
        for record in records_of("item_stream_1_twin"):
            with self.subTest(frame=frame_of(record)):
                (outcome,) = judged("streams", record).outcomes
                self.assertFalse(outcome.held)
                self.assertEqual([f.step for f in outcome.failures],
                                 ["first", "all", "none_left"])
                first = outcome.failures[0]
                self.assertEqual((first.cell, first.asked, first.found),
                                 (ItemStream.CHEST, "holds 1 minecraft:iron_ingot",
                                  "holds 0 minecraft:iron_ingot"))
                self.assertEqual(record["measures"],
                                 {"first": None, "all": None,
                                  "none_left": TWIN_NONE_LEFT["streams"]})


class LiftTests(unittest.TestCase):
    """BubbleLift and its twin as ``bubbles.json`` keeps what the game did
    with them."""

    def test_the_samples_are_rises_3_4_and_5_and_2_and_49_are_refused(self):
        """The samples are the lift at :attr:`BubbleLift.UNITS`, rises 3, 4
        and 5, the twin made by the sample at 3, in the catalog's order; a
        lift of rise 2 or 49 is refused, naming its limits. It has no
        casing."""
        samples = [sample for sample, _, _, _, _ in cases_by_rule()["BubbleLift"]]
        self.assertEqual(samples, [BubbleLift(3)] + [BubbleLift(rise) for rise in RISES])
        self.assertEqual((BubbleLift.UNITS, BubbleLift.LEAST, BubbleLift.MOST,
                          BubbleLift.TWIN_RISE), (RISES, 3, 48, 3))
        self.assertIsNone(BubbleLift(3).casing)
        for rise in (2, 49):
            with self.subTest(rise=rise), self.assertRaises(NBTError):
                BubbleLift(rise)

    def test_every_lift_raises_its_stack_at_the_ticks_the_game_gave(self):
        """Every passing record keeps the measures :data:`FIRST` writes
        out -- the first ingot in the chest 22, 24 and 25 ticks after the
        drop in the foot cell at rises 3, 4 and 5, all 64 and nothing lying
        504 after it -- in every frame, which is the rule's
        ``arithmetic()`` and its ``measures()``, and its trace judged again
        gives the same."""
        arithmetic = BubbleLift.arithmetic()
        self.assertEqual(sorted(arithmetic), list(RISES))
        for rise in RISES:
            wanted = measures("bubbles", rise)
            self.assertEqual(dict(arithmetic[rise]),
                             {"first": wanted["first"], "all": wanted["all"]})
            self.assertEqual(BubbleLift(rise).measures(),
                             {"rise": {"first": wanted["first"], "all": wanted["all"]}})
            self.assertEqual(BubbleLift(rise).bound(), wanted["first"])
            for record in records_of(f"bubble_lift_{rise}"):
                with self.subTest(rise=rise, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertIsNone(record["spread"])
                    self.assertEqual(judged("bubbles", record).measures, wanted)

    def test_the_twin_drags_its_stack_down_and_leaves_its_water_as_it_was(self):
        """The twin, its columns dragging over magma, fails in every copy
        of every frame at ``first``, its chest at rise 3 holding nothing
        then; its ``all`` fails as well and its stack lies loose at
        ``none_left``, while its water stands as it did at rest."""
        chest = BubbleLift(3).chest
        for record in records_of("bubble_lift_3_twin"):
            with self.subTest(frame=frame_of(record)):
                (outcome,) = judged("bubbles", record).outcomes
                self.assertFalse(outcome.held)
                self.assertEqual([f.step for f in outcome.failures],
                                 ["first", "all", "none_left"])
                first = outcome.failures[0]
                self.assertEqual((first.cell, first.asked, first.found),
                                 (chest, "holds 1 minecraft:iron_ingot",
                                  "holds 0 minecraft:iron_ingot"))
                self.assertEqual(record["measures"],
                                 {"first": None, "all": None,
                                  "none_left": TWIN_NONE_LEFT["bubbles"]})


class CaptureTests(unittest.TestCase):
    """The capture fixture G-2 vendored, judged again; the table composed
    from it; and what the water it captured is."""

    def test_the_fixture_ran_in_26_4_with_the_frozen_driver_outside_every_family(self):
        """The capture fixture names the family ``captures``, 26.4 at
        DataVersion 5136, the frozen driver and protocol 2, as every family
        fixture does; it stands in ``captured/``, a directory of its own,
        so the family fixtures the shipped table is composed from do not
        list it, and ``captures`` is no family of theirs. ``captured.GAME``
        names the same game. The probe's capture rules are the group's two,
        the fourteenth group's cooker, the sixteenth's grinder and, last,
        the seventeenth's iron farm and portal gold farm."""
        data = capture_document()
        self.assertEqual(
            (data["family"], data["game"], data["data_version"], data["bench"],
             data["protocol"]),
            (pm.CAPTURES, GAME, DATA_VERSION, proven.BENCH, 2))
        self.assertEqual(os.path.normpath(pm.capture_fixture_path()),
                         os.path.normpath(CAPTURE_FIXTURE))
        self.assertEqual(captured.GAME, GAME)
        self.assertNotIn(pm.CAPTURES, probe_tests.FAMILIES)
        self.assertNotIn(pm.CAPTURES, probe_tests.shipped_families())
        self.assertNotIn("captures.json", os.listdir(MACHINES))
        self.assertEqual(pm.CAPTURE_RULES, (("streams", "ItemStream"),
                                            ("bubbles", "BubbleLift"),
                                            ("cooker", "ChickenCooker"),
                                            ("grinder", "SpawnerGrinder"),
                                            ("ironfarm", "IronFarm"),
                                            ("goldfarm", "PortalGoldFarm")))

    def test_every_capture_is_one_case_of_a_rule_in_eight_frames(self):
        """The fixture holds every capture each rule's ``captures()`` gives
        -- the stream's sources at 1, 2 and 3 units and its twin's, the
        lift's at rises 3, 4 and 5 and its twin's, the chicken cooker's
        trough, the spawner grinder's sump, the iron farm's sluice and the
        portal gold farm's race at 1, 2 and 3 lanes -- each asked
        ``capture`` in all eight frames, 112 records, each pinned to its
        sources circuit as the probe compiles it now, not positional, ten
        copies at :data:`CLASSES`."""
        wanted = {(case_id, circuit.layout_digest())
                  for rule in CAPTURE_RULE_CLASSES
                  for case_id, circuit, _, _ in rule.captures()}
        self.assertEqual({case_id for case_id, _ in wanted}, set(CAPTURE_CHANGES))
        found = capture_judgments()
        self.assertEqual((len(found), 8 * len(CAPTURE_CHANGES)), (112, 112))
        self.assertEqual({(record["rule"], record["facing"], record["mirrored"])
                          for record, _, _, _ in found},
                         {(case_id, facing, mirrored) for case_id in CAPTURE_CHANGES
                          for facing, mirrored in FRAMES})
        for record, case, _, _ in found:
            with self.subTest(case=record["rule"], frame=frame_of(record)):
                self.assertIn((record["rule"], record["pin"]), wanted)
                self.assertEqual(record["pin"],
                                 capture_sources(record["rule"]).layout_digest())
                self.assertEqual(
                    (record["pin"], record["placed"], record["scenario_name"],
                     record["positional"], case.positional, case.family),
                    (case.pin, case.placed, "capture", False, False, pm.CAPTURES))
                self.assertEqual(
                    (record["runs"], record["classes"], record["seams"]),
                    ({"copies": COPIES, "launches": pm.LAUNCHES,
                      "repeats": pm.REPEATS}, CLASSES, []))

    def test_every_capture_passed_in_one_trace_its_wake_making_its_water(self):
        """Every capture passed in every copy of every frame, one trace, its
        first wake changing exactly the cells :data:`CAPTURE_CHANGES` names
        -- the water the game made -- and its second none, nothing played
        and nothing measured; its trace, judged again against the case the
        probe compiles now, holds, and is the trace the record names."""
        data = capture_document()
        for record, case, outcome, _ in capture_judgments():
            with self.subTest(case=record["rule"], frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["expect"], record["held"],
                     record["deterministic"], record["wake_changes"], record["groups"],
                     record["played"], record["build_changes"], record["measures"]),
                    ("pass", "pass", COPIES, True, CAPTURE_CHANGES[record["rule"]],
                     None, {}, {}, {}))
                self.assertNotIn("plan", record)
                self.assertTrue(outcome.held, outcome.failures)
                self.assertEqual(outcome.wake_changes, CAPTURE_CHANGES[record["rule"]])
                self.assertEqual(pm.trace_digest(data["traces"][record["trace"]]),
                                 record["trace"])
                self.assertTrue(pm.deterministic_required(case))

    def test_gate_10_finds_nothing_and_its_units_compose_the_shipped_table(self):
        """Gate 10 over the records judged again finds nothing and gives
        eight units -- the stream's, the lift's and the portal gold farm's
        race, each tiled at 1, 2 and 3, each of the first two's twin alone,
        the cooker's trough alone, the grinder's sump alone and the iron
        farm's sluice alone -- and ``compose_captured`` makes of them, at
        26.4.1, the shipped ``captured.py`` byte for byte, which reads back
        as they are; so the table every rule reads is the game's own answer,
        the line a capture run ends with ``gate 10: 112 captures, 8
        units``."""
        judgments = [judgment for _, _, _, judgment in capture_judgments()]
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(faults, [])
        self.assertEqual(set(units), set(UNITS))
        self.assertEqual(pm.gate10_line(len(judgments), len(units)),
                         "gate 10: 112 captures, 8 units")
        for digest, unit in units.items():
            self.assertEqual(tuple(unit), UNITS[digest], digest[:12])
        with open(CAPTURED_PY, encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(pm.compose_captured(GAME, units), text)
        self.assertEqual(pm.captured_readback_faults(text, GAME, units), [])

    def test_gate_10_refuses_the_vendored_records_with_one_cell_moved(self):
        """The same gate over the same records, the stream of 2's capture
        facing east given another level in one cell of its settled water,
        refuses it: the run above is no empty question."""
        judgments = []
        moved = None
        for record, case, _, judgment in capture_judgments():
            if (record["rule"], frame_of(record)) == ("item_stream_2_sources",
                                                       ("east", False)):
                trace = json.loads(json.dumps(next(iter(judgment.traces.values()))))
                shot = trace["snapshots"][pm.CAPTURE_SNAPSHOT]
                palette = shot["palette"]
                at = next(index for index, entry in enumerate(shot["cells"])
                          if palette[entry] == _water(3))
                palette.append(_water(4))
                shot["cells"][at] = len(palette) - 1
                judgment = types.SimpleNamespace(case=case,
                                                 traces={record["trace"]: trace},
                                                 verdict="pass")
                moved = record["rule"]
            judgments.append(judgment)
        self.assertEqual(moved, "item_stream_2_sources")
        faults, _ = pm.capture_faults(judgments)
        self.assertTrue(faults)
        self.assertTrue(any("item_stream_2_sources" in fault for fault in faults), faults)

    def test_the_shipped_table_is_the_one_the_rules_were_built_on(self):
        """``captured.UNITS`` is :data:`UNITS`, written out here, and the
        table S5's and S6's tests made every circuit under
        (``tests/test_item_stream.py``'s ``TABLE``,
        ``tests/test_bubble_lift.py``'s ``table()``, since the fourteenth
        group ``tests/test_chicken_cooker.py``'s ``table()``, since the
        sixteenth ``tests/test_spawner_grinder.py``'s ``table()`` and since
        the seventeenth ``tests/test_iron_farm.py``'s and
        ``tests/test_portal_gold_farm.py``'s ``table()``), each unit keyed
        by the sources digest its rule names; and each rule builds from it
        with no table patched."""
        self.assertEqual(captured.UNITS, UNITS)
        built_on = dict(stream_tests.TABLE)
        built_on.update(lift_tests.table())
        built_on.update(cooker_tests.table())
        built_on.update(grinder_tests.table())
        built_on.update(iron_tests.table())
        built_on.update(gold_tests.table())
        self.assertEqual(captured.UNITS, built_on)
        self.assertEqual(
            {(ItemStream.unit(), ItemStream.twin_unit(), BubbleLift.unit(),
              BubbleLift.unit(twin=True), ChickenCooker.unit(),
              SpawnerGrinder.unit(), IronFarm.unit(), PortalGoldFarm.unit())},
            {(ItemStream(1).sources().layout_digest(),
              ItemStream(1).twin_sources().layout_digest(),
              BubbleLift(3).sources().layout_digest(),
              BubbleLift(3).twin_sources().layout_digest(),
              ChickenCooker.sources().layout_digest(),
              SpawnerGrinder.sources().layout_digest(),
              IronFarm.sluice().layout_digest(),
              PortalGoldFarm.race(1).layout_digest())})
        for made in (ItemStream(4).circuit(), BubbleLift(6).circuit(),
                     ItemStream(1).twin(), BubbleLift(3).twin(),
                     ChickenCooker().circuit(), ChickenCooker().twin(),
                     SpawnerGrinder().circuit(), SpawnerGrinder().twin(),
                     IronFarm().circuit(), IronFarm().twin(),
                     PortalGoldFarm(4).circuit(), PortalGoldFarm(2).twin()):
            self.assertTrue(laid_water(made))

    def test_each_captures_settled_cells_are_the_rules_own_laid_cells(self):
        """In every frame, the cells each capture's ``settled`` snapshot
        holds otherwise than the sources circuit laid them, read in the
        rule's own cells, are exactly the cells the rule lays as captured
        water, each the state the rule lays there -- every stream cell of
        the stream of that count or the twin, every column and the head's
        flow of the lift of that rise or the twin, the cooker's one flow,
        the grinder's 70, the iron farm's 28, the portal gold farm's in the
        race's own lanes -- and the water left nothing in the margin."""
        for record, case, _, judgment in capture_judgments():
            with self.subTest(case=record["rule"], frame=frame_of(record)):
                changed, faults = pm.capture_cells(case, next(iter(judgment.traces.values())))
                self.assertEqual(faults, [])
                self.assertEqual(changed, capture_water(record["rule"]))
                self.assertEqual(len(changed), CAPTURE_CHANGES[record["rule"]])

    def test_no_capture_layout_is_a_verdict_or_a_tiling(self):
        """No capture layout -- sources circuit, unturned or as placed -- is
        pinned by the shipped table or by any family fixture, and no capture
        tiling is one of ``proven.TILINGS``: a sources layout that passes its
        capture is by that pass not at rest."""
        pins = {record["pin"] for record, _, _, _ in capture_judgments()}
        placed = {record["placed"] for record, _, _, _ in capture_judgments()}
        self.assertEqual(len(pins), len(CAPTURE_CHANGES))
        self.assertEqual(pins & set(proven.VERDICTS), set())
        self.assertEqual(placed & set(proven.VERDICTS), set())
        for family, data in probe_tests.shipped_families().items():
            with self.subTest(family=family):
                self.assertEqual({record["pin"] for record in data["cases"]} & pins, set())
        tilings = {record.get("tiling") for record, _, _, _ in capture_judgments()} - {None}
        # The stream's, the lift's and the portal gold farm's race's.
        self.assertEqual(len(tilings), 3)
        self.assertEqual(tilings & set(proven.TILINGS), set())


#: The floor block each rule stands on in the scene, as S5's tests stand it.
AT = (16, FLOOR, 16)


class SettledTests(MachineSceneCase):
    """Each rule, its twin and the sources each was captured from, laid
    over the 26.4 stone scene as a plan with the shipped table, nothing
    written."""

    FRAMES = (("south", False), ("west", True), ("north", False), ("east", True))

    def test_every_captured_state_is_settled_and_contained(self):
        """Every rule of the captures and its twin, laid with the water the
        shipped table holds, is contained and settled in each of four
        frames; one cell of it a level off is unsettled, naming the
        cell."""
        _, save = self.scene()
        for case_id in sorted(CAPTURE_CHANGES):
            for facing, mirrored in self.FRAMES:
                with self.subTest(case=case_id, frame=(facing, mirrored)):
                    placed = capture_rule(case_id).turned(Frame(AT, facing,
                                                                mirrored=mirrored))
                    cells = placed.world_cells()
                    found = contained(save, cells)
                    self.assertEqual((found.leaks, found.standing), ([], []))
                    self.assertEqual(settled(save, cells), [])
        placed = ItemStream(2).turned(Frame(AT, "south"))
        cells = dict(placed.world_cells())
        off = placed.world_cell((3, 2, 0))
        cells[off] = BlockState.parse(_water(3))
        self.assertIn(off, [found.cell for found in settled(save, cells)])

    def test_every_lifts_sources_are_unsettled_where_the_game_makes_a_column(self):
        """Each lift's sources and its twin's, laid as a player lays them,
        are unsettled by ``survey.settled``: the source over the soul sand
        becomes a rising column, the twin's over magma a dragging one."""
        _, save = self.scene()
        for case_id in sorted(c for c in CAPTURE_CHANGES if c.startswith("bubble_lift")):
            twin = "twin" in case_id
            for facing, mirrored in self.FRAMES:
                with self.subTest(case=case_id, frame=(facing, mirrored)):
                    placed = capture_sources(case_id).turned(
                        Frame(AT, facing, mirrored=mirrored))
                    found = settled(save, placed.world_cells())
                    self.assertTrue(found)
                    self.assertIn(placed.world_cell(BubbleLift.FOOT),
                                  [unsettled.cell for unsettled in found])
                    self.assertEqual({str(unsettled.becomes) for unsettled in found},
                                     {DOWN if twin else UP})

    def test_every_streams_sources_run_into_a_cell_its_capture_made(self):
        """Each stream's sources and the twin's, laid as a player lays them,
        are not at rest: ``survey.settled`` asks only the water a plan lays,
        and the lone source under its lid is still water, so it reads them
        settled; but the source runs into a cell its capture made, which
        ``contained`` names -- the top row's first flow, where the source
        spreads, and the twin's well, where its water falls."""
        _, save = self.scene()
        for case_id in sorted(c for c in CAPTURE_CHANGES if c.startswith("item_stream")):
            for facing, mirrored in self.FRAMES:
                with self.subTest(case=case_id, frame=(facing, mirrored)):
                    frame = Frame(AT, facing, mirrored=mirrored)
                    placed = capture_sources(case_id).turned(frame)
                    cells = placed.world_cells()
                    self.assertEqual(settled(save, cells), [])
                    leaks = contained(save, cells).leaks
                    self.assertTrue(leaks)
                    made = capture_rule(case_id).turned(frame)
                    water = {made.world_cell(cell)
                             for cell in laid_water(capture_rule(case_id))}
                    self.assertLessEqual({leak.cell for leak in leaks}, water)
                    self.assertEqual(set(made.world_cells()) - set(cells), water)


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' two tilings of the group -- the stream's and the
    lift's -- and the tiling keys of every record of the two families."""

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
            with self.subTest(family=family, count=n):
                self.assertEqual(circuit.tiling_digest(), digest)
        return digest

    def test_the_streams_tiling_is_counts_1_2_and_3_and_4_to_16_share_it(self):
        """Keyed by the stream's tiling digest, which every count from 1 to
        16 shares: each count's pin the layout of the sample the catalog
        runs at it, only ``streams`` pinning it; each frame's placed digest
        the turned tiling the code makes; no unit holding an item."""
        self.assertTiling(
            [(n, ItemStream(n).circuit()) for n in STREAM_UNITS], STREAM_UNITS,
            [(n, ItemStream(n).circuit()) for n in (4, 9, 16)], "streams")

    def test_the_lifts_tiling_is_rises_3_4_and_5_and_6_to_48_share_it(self):
        """Keyed by the lift's tiling digest, counts 1, 2 and 3 its rises 3,
        4 and 5 -- one shaft cell a count -- which a lift of any rise
        shares, only ``bubbles`` pinning it."""
        self.assertTiling(
            [(rise - 2, BubbleLift(rise).circuit()) for rise in RISES], (1, 2, 3),
            [(rise - 2, BubbleLift(rise).circuit()) for rise in (6, 20, 48)], "bubbles")

    def test_the_table_holds_twenty_five_tilings_two_of_them_the_groups(self):
        """Twenty-five tilings of the families named up to this group: the
        twenty-three before it, each still held by its own group's test, and
        the stream's and the lift's, which no twin is a count of. Counted
        over those families by name, never as the whole table, so a tiling a
        later group vendors moves nothing here."""
        ours = {ItemStream(1).circuit().tiling_digest(),
                BubbleLift(3).circuit().tiling_digest()}
        self.assertEqual(len(ours), 2)
        before = probe_tests.FAMILIES_BEFORE_GROUP12
        named = before | set(probe_tests.GROUP12_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (23, TILINGS))
        self.assertEqual(upto - earlier, ours)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(TWINS):
            with self.subTest(case=case_id):
                self.assertNotIn(circuits()[case_id].layout_digest(), counted)
        self.assertIsNone(ItemStream(1).twin().tiles)
        self.assertIsNone(BubbleLift(3).twin().tiles)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a tiled case carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and no filling --
        and a twin's none."""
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
                    self.assertEqual(found, (circuit.tiling_digest(),
                                             turned.placed_tiling_digest(),
                                             circuit.tiles.count, []))
                    self.assertEqual(machine_proof.unit_fillings(circuit), ())
        self.assertEqual(carried, 8 * (len(STREAM_UNITS) + len(RISES)))


class TiledTests(unittest.TestCase):
    """A stream of 4 and a lift of rise 6, which no run made, under the
    shipped tables. ``SeededStreamsTests`` holds a stream of 5 and a lift
    of rise 8 written ``tiled`` by ``Builder.machine`` in the world the
    seeded run read."""

    #: The floor block under each one's local ``(0, 0, 0)``: an interior
    #: site, and a whole region off.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))

    def test_a_stream_of_4_and_a_lift_of_6_are_tiled_in_every_frame_at_any_site(self):
        """The stream of 4 and the lift of rise 6, placed in each of the
        eight frames at either site: no verdict pins either's layout, and
        the shipped tables prove each ``tiled``; the stream of 3 and the
        lift of rise 5 ``run``. Neither is positional, so a seamed site is
        no matter."""
        for rule, level in ((ItemStream(4), "tiled"), (ItemStream(3), "run"),
                            (BubbleLift(6), "tiled"), (BubbleLift(5), "run")):
            self.assertEqual(bool(sc.verdicts(rule.circuit().layout_digest())),
                             level == "run")
            for at in self.SITES:
                for facing, mirrored in FRAMES:
                    with self.subTest(rule=repr(rule), at=at, frame=(facing, mirrored)):
                        placed = rule.turned(Frame(at, facing, mirrored=mirrored))
                        found = shipped_proof(placed, facing, mirrored)
                        self.assertEqual((found.level, found.game, found.reason),
                                         (level, GAME, ""), str(found))

    def test_a_stream_on_another_bed_is_no_verdicts(self):
        """A stream of 3 on andesite, whose bed the game never ran, is
        pinned by no verdict, and its tiling, the stone stream's in another
        casing, is none of ``proven.TILINGS``: the writer writes it at
        ``proof="static"`` alone, as the example says."""
        other = ItemStream(3, casing="minecraft:andesite").circuit()
        self.assertEqual(sc.verdicts(other.layout_digest()), ())
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                placed = other.turned(Frame(self.SITES[0], facing, mirrored=mirrored))
                self.assertNotIn(shipped_proof(placed, facing, mirrored).level,
                                 ("run", "tiled"))


class PlayTests(unittest.TestCase):
    """What the twelfth group's runs taught the shipped play table:
    nothing."""

    def test_the_play_table_holds_twenty_two_entries_none_new(self):
        """``proven.PLAYED`` holds the twenty-two entries group 11 left: the
        group's passing records played nothing -- the water carried the stack,
        and nothing of the build changed -- and the captures played nothing
        either. The later track's group 15 added a twenty-third after it, the
        beehive's ``honey_level``, and its group 17 a twenty-fourth, the red
        bed's ``occupied``, which this pin sets aside."""
        self.assertEqual(len(set(proven.PLAYED) - {"minecraft:beehive",
                                                   "minecraft:red_bed"}), 22)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault((family, block), set()).update(names)
        for record, _, _, _ in capture_judgments():
            for block, names in (record["played"] or {}).items():
                played.setdefault((pm.CAPTURES, block), set()).update(names)
        self.assertEqual(played, {})


class EarlierTests(unittest.TestCase):
    """The forty families vendored before the group, as they stood."""

    def test_the_forty_families_before_stand_as_they_were(self):
        """The forty families named before the group are the committed families
        but the group's two, the later track's group 13's two, its group 14's
        three, its group 15's two, its group 16's two, its group 17's two and
        its group 18's one, each fixture there and naming 26.4; their verdicts
        are the 1,836 over 471 the table held after group 11, each group's
        families adding what its own pins count, no layout of theirs pinned by
        a family of the group; and each of their verdicts is one its own
        family's fixture still records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP12
        self.assertEqual(len(before), 40)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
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
                self.assertLessEqual(names, set(FAMILIES)
                                     | set(probe_tests.GROUP13_FAMILIES)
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
                       probe_tests.GROUP11_FAMILIES):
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


#: The streams' seeded run, as the steward's G-6 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.STREAMS_VENDOR.split("/"))

#: The machines, as the streams' world writes them, in the order the run
#: read them.
SEEDED_LABELS = ("stream of 3", "stream of 5", "lift of rise 3", "lift of rise 8")

#: Each read of the run, in order: ``first``, each machine's read its wait
#: after its drop, and ``last``.
SEEDED_READS = ("first", "stream3_fed", "stream5_fed", "lift3_fed", "lift8_fed", "last")

#: How many iron ingots each machine was fed, and so holds in its chest
#: from its own read on.
SEEDED_FED = 16


def _held(snapshot, cell) -> dict:
    """``{item: count}`` of what the block entity at ``cell`` holds in a
    seeded snapshot, as the driver saved it."""
    key = ",".join(str(value) for value in cell)
    saved = parse_snbt(snapshot["block_entities"][key])
    found: dict = {}
    for stack in saved["Items"]:
        item = str(stack["id"])
        found[item] = found.get(item, 0) + int(stack["count"])
    return found


class SeededStreamsTests(unittest.TestCase):
    """The streams' seeded run the game made, judged again. The world
    ``bm.streams_world`` makes -- a copy of the 26.4 fixture, padded, into
    which ``Builder.machine`` wrote an item stream of 3 units (``run``) and
    of 5 (``tiled``) and a bubble lift of rise 3 (``run``) and of rise 8
    (``tiled``), every flow the captured table's -- seeded into the game's
    test server by the command ``--make-streams`` printed and worked in
    place: each fed sixteen iron ingots by ``--then drop`` in turn and read
    its wait after. The result, less its timings, is
    ``fixtures/machines/seeded/streams.json``.

    What differs from run to run is the UUID the game mints each drop's
    item, which ``without_minted_uuids`` masks wherever the record is
    compared whole, and which nothing here asks otherwise.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.streams_command`` prints for it, read by the bench's own
    readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group12-streams-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.streams_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.streams_command(cls.directory, cls.given,
                                     bm.streams_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.counts = bm._holds_at(cls.args.holds_at, cls.names, parser)
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.STREAMS_VENDOR} is not there: the streams' seeded run has "
                      f"not been vendored (python tools/bench_machine.py "
                      f"--make-streams DIR, then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def asked(self, **more) -> dict:
        return {"dimension": OVERWORLD, "then": self.then, "counts": self.counts,
                "expects": self.expects, **more}

    def shot(self, word: str, index: int) -> dict:
        return self.result["snapshots"][f"{word}_{index}"]

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, each drop one item entity of the stack at
        its machine's drop cell, a stream's top row's first flow and a
        lift's foot cell -- and a snapshot of each box at each of the six
        reads, and an entity read of each; each drop's one minted UUID the
        only thing a second vendoring could write otherwise."""
        masked = without_minted_uuids(self.result)
        self.assertEqual((masked["id"], masked["dimension"]), (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(list(self.given), list(SEEDED_LABELS))
        self.assertEqual(self.boxes, [self.given[label]["box"] for label in self.given])
        self.assertEqual(self.names, SEEDED_READS)
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = masked["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        drops = [event for event in events if event["op"] == "spawn_abs"]
        self.assertEqual([tuple(event["at"]) for event in drops],
                         [self.given[label]["cells"]["drop"] for label in SEEDED_LABELS])
        self.assertEqual([(event["type"], event["uuids"]) for event in drops],
                         [("minecraft:item", [bench_tests.MINTED])] * len(SEEDED_LABELS))
        fed = [step for verb, step in self.then if verb == "drop"]
        self.assertEqual([cell for cell, _, _ in fed],
                         [self.given[label]["cells"]["drop"] for label in SEEDED_LABELS])
        self.assertEqual({(item, count) for _, item, count in fed},
                         {(stock.SORTED_FIRST, SEEDED_FED)})
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again: every chest sixteen iron ingots at its
        machine's read, every hopper empty, every cell of water and of
        bubble column as the world stores it. Asked otherwise, it finds what
        the game held: the stream of 5's chest asked one ingot more than it
        was fed, and a cell of the lift of rise 8's shaft asked as a flow.
        The command asks each kind, so the empty finding is not an empty
        question: 8 counts and 81 expects, one a cell of each machine's
        water."""
        self.assertEqual((len(self.counts), len(self.expects)), (8, 25 + 41 + 5 + 10))
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **self.asked()), [])
        stream = self.given["stream of 5"]["cells"]
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            counts=self.counts + [("stream5_fed", stream["chest"], stock.SORTED_FIRST,
                                   SEEDED_FED + 1)]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("stream5_fed", found[0])
        self.assertIn(str(stream["chest"]), found[0])
        lift = self.given["lift of rise 8"]["cells"]
        shaft = lift["water"][2]
        self.assertEqual(self.save.get_block(*shaft).canonical(), BlockState.parse(UP))
        found = bm.seeded_faults(self.result, self.save, self.boxes, **self.asked(
            expects=self.expects + [("lift8_fed", shaft, BlockState.parse(_water(1)))]))
        self.assertEqual(len(found), 1, found)
        self.assertIn("lift8_fed", found[0])
        self.assertIn(str(shaft), found[0])

    def test_each_chest_holds_its_sixteen_from_its_read_on_and_each_hopper_none(self):
        """Each machine's chest holds nothing before its own read and the
        sixteen iron ingots it was fed at its read and at every read after
        it; its hopper holds nothing at any read; and no read finds an item
        lying in any box -- none rode short."""
        for index, label in enumerate(SEEDED_LABELS):
            cells = self.given[label]["cells"]
            own = SEEDED_READS.index(f"{bm.STREAMS_PREFIXES[label]}_fed")
            for r, word in enumerate(SEEDED_READS):
                with self.subTest(machine=label, read=word):
                    shot = self.shot(word, index)
                    self.assertEqual(_held(shot, cells["chest"]),
                                     {stock.SORTED_FIRST: SEEDED_FED} if r >= own else {})
                    self.assertEqual(_held(shot, cells["hopper"]), {})
        reads = [event for event in self.result["events"] if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(SEEDED_READS) * len(self.boxes))
        self.assertEqual([event["entities"] for event in reads], [[]] * len(reads))

    def test_every_cell_of_water_stands_as_the_writer_wrote_it_at_every_read(self):
        """Every cell of each machine's water -- the stream's flows, falls
        and source, the lift's columns, head source and flow -- holds at
        every read the state the circuit lays there, the captured table's
        for each captured cell: the water carried the stack and moved
        nothing."""
        compared = 0
        for index, label in enumerate(SEEDED_LABELS):
            machine = self.given[label]
            written = machine["placed"].world_cells()
            self.assertTrue(machine["cells"]["water"])
            for word in SEEDED_READS:
                with self.subTest(machine=label, read=word):
                    found = bm._snapshot_cells(self.shot(word, index))
                    for cell in machine["cells"]["water"]:
                        self.assertEqual(found[cell], state_text(written[cell]), cell)
                        compared += 1
        self.assertEqual(compared, len(SEEDED_READS) * (25 + 41 + 5 + 10))

    def test_the_world_holds_a_stream_of_5_and_a_lift_of_rise_8_written_tiled(self):
        """The world the run read was written by ``Builder.machine`` under
        the shipped tables: the stream of 3 and the lift of rise 3 at
        ``run``, the stream of 5 and the lift of rise 8, which no run made,
        at ``tiled``, each in 26.4, neither positional."""
        levels = {label: (machine["result"].proof.level, machine["result"].proof.game,
                          machine["positional"])
                  for label, machine in self.given.items()}
        self.assertEqual(levels, {"stream of 3": ("run", GAME, False),
                                  "stream of 5": ("tiled", GAME, False),
                                  "lift of rise 3": ("run", GAME, False),
                                  "lift of rise 8": ("tiled", GAME, False)})
        self.assertEqual(bm.STREAMS_LEVELS, {label: level for label, (level, _, _)
                                             in levels.items()})
        self.assertEqual(self.given["stream of 5"]["rule"], ItemStream(5))
        self.assertEqual(self.given["lift of rise 8"]["rule"], BubbleLift(8))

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
                    compared += 1
        self.assertEqual(compared, sum(len(self.shot("first", index)["cells"])
                                       for index in range(len(self.boxes))))


if __name__ == "__main__":
    unittest.main()
