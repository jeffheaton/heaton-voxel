"""What the game did with the later track's seventh group, elevators, bolts
and the big door, as the probe vendored it: three rules, in all eight
frames, and the seeded run of two lifts and the door written into one
world.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/``:
``lifts.json``, PistonElevator at rises 1, 2 and 3 and its twin at 3
(``--family lifts``); ``doors4.json``, PistonDoor4 and its twin
(``--family doors4``); and ``bolts.json``, PistonBolt at lengths 8, 12 and
16 and its twin at 8 (``--family bolts``). Every record read here through a
trace is judged again from that trace, against the case the code compiles
now, by ``tests/test_probe_machines.py``'s ``vendored_judgment``, once a
process and shared with ``PinTests``. Nothing here starts the game; the
fixtures and ``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench, at every hash class and sixteen seamed
  residues; every rule passing in every frame, every copy holding, its wake
  changing nothing; every twin failing, no copy holding; what each played;
  the shipped table holding the group's 80 verdicts over 10 layouts.
* ``LiftTests``: every leg of every lift record at its tick, written out
  here -- the moving legs from DESIGN.md 4.1's table, the idle legs and the
  item's readings from the lifts run; its six flight poses, which gate 8
  replayed as flights and the record holds as poses with no travel; and the
  twin, its deck of glazed terracotta left at the lower floor in every
  frame.
* ``DoorTests``: the door shut 15 ticks after the pull and open 16 after the
  push back in every copy; no pose read; and the twin, its lower east front
  piston plain, leaving the bottom honey and its leaf in the doorway.
* ``BoltTests``: every pusher of every bolt out at its tick and the hopper
  holding the cart's item ``length + 1`` ticks after the pull, under the
  design's bar of 1.25 ticks a block; every pusher out at ``out`` and home
  at ``home``, which gate 8 replayed as 416 travels; and the twin, whose
  pushers all go out on time and whose hopper never takes the item.
* ``TilingTests``: ``proven.TILINGS``' two new tilings, the lift's shaft at
  rises 1, 2 and 3 and the bolt's track at lengths 8, 12 and 16; fifteen in
  all over the families named up to the group; and the tiling keys every
  record carries.
* ``TiledTests``: the lift at rise 8 and the bolt at length 20, which no run
  made, ``tiled`` under the shipped tables at an interior site in all eight
  frames and ``static`` at a seamed one; the lift written ``tiled`` from a
  worksite's builder.
* ``PlayTests``: the play table unchanged, its eighteen entries.
* ``SeededTests``: ``fixtures/machines/seeded/lifts.json``, the seeded run
  the steward's G-4 vendored, judged again over the world
  ``bm.lifts_world`` makes now.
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
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.bolts import PistonBolt
from heaton_voxel.craft.build.machines.door4 import PistonDoor4
from heaton_voxel.craft.build.machines.lifts import PistonElevator
from heaton_voxel.craft.build.machines.proof import refuse_proof
from heaton_voxel.craft.build.machines.scenario import FRAMES, Expect, Lying, Still
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.worksite import Worksite
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group6_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR, MachineSceneCase
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR, MachineSceneCase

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

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment
shipped_proof = group3.shipped_proof

#: The seventh group's three rules, by the family each is vendored in.
GROUP7 = {"PistonElevator": "lifts", "PistonDoor4": "doors4", "PistonBolt": "bolts"}

#: The three families, and how many records each holds: every case of every
#: sample, its twin's beside it, in eight frames, one record a scenario --
#: the lift at rises 1, 2 and 3 and its twin at 3; the door and its twin;
#: the bolt at lengths 8, 12 and 16 and its twin at 8.
FAMILIES = {"lifts": 32, "doors4": 16, "bolts": 32}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: frame: four for the lift, two for the door, four for the bolt. The
#: design counted six for the bolt -- its tiling's three counts and lengths
#: 8 and 16 -- but its counts 1 and 3 are lengths 8 and 16, so the four
#: hold all five.
LAYOUTS, VERDICTS = 4 + 2 + 4, 8 * (4 + 2 + 4)

#: The shipped table's size before the group: group 6's 1,341 verdicts over
#: 347 layouts (``tests/test_probe_machines.py``).
BEFORE = (1341, 347)

#: Every layout of the group holds a piston or dust, so every copy stood at
#: every hash class and sixteen seamed residues, two launches of five
#: repeats.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: The twins, each its rule's one.
TWINS = {"piston_elevator_3_twin", "piston_door_4x4_twin", "piston_bolt_8_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"
TERRACOTTA = "minecraft:white_glazed_terracotta"
HONEY = "minecraft:honey_block"
AIR = "minecraft:air"
LEVER = "minecraft:lever"
ITEM = "minecraft:iron_ingot"

#: What each passing case's record says it played, written out here: the
#: lifts nothing -- their buttons stand down at every read and every block
#: they move is read as a whole block -- the door its lever, and the bolt
#: its lever, its pistons, its dust and its repeaters. A twin's names
#: nothing.
_BOLT_PLAY = {LEVER: ["powered"], "minecraft:piston": ["extended"],
              "minecraft:redstone_wire": ["power"], "minecraft:repeater": ["powered"]}
PLAYED = {"piston_elevator_1": {}, "piston_elevator_2": {}, "piston_elevator_3": {},
          "piston_door_4x4": {LEVER: ["powered"]},
          "piston_bolt_8": _BOLT_PLAY, "piston_bolt_12": _BOLT_PLAY,
          "piston_bolt_16": _BOLT_PLAY}

#: Each lift's legs, in its ``trip``'s order, written out here, never read
#: from the code or the fixture: ``go_up``, ``go_down``, ``called_up`` and
#: ``called_down`` at each rise as DESIGN.md 4.1's table of what run 3
#: measured gives them; the rest written out from the lifts run, as the
#: door's are from the doors4 run, since the design's table gives none of
#: them: a call from the floor it stands at still 20 ticks after the button
#: lets go of its line, back along the wire, ``idle_low`` ``30 + 2 d`` and
#: ``idle_high`` ``28 + 2 d``; and the item's readings -- ``aboard`` 20
#: after its drop, at the top a tick after the leg's still (``rode_up``,
#: ``rode_called_up``) and at the bottom eleven (``rode_down``,
#: ``rode_called_down``), the scenario's ``Wait(10)`` and the reading's
#: tick.
_TABLE = {1: (24, 26, 30, 32), 2: (26, 28, 34, 36), 3: (36, 38, 46, 48)}


def legs(rise: int) -> dict:
    """``{measure: ticks}`` of the lift of ``rise``'s ``trip``."""
    up, down, called_up, called_down = _TABLE[rise]
    return {"aboard": 20, "go_up": up, "rode_up": up + 1, "go_down": down,
            "rode_down": down + 11, "idle_low": 30 + 2 * rise, "go_up_2": up,
            "idle_high": 28 + 2 * rise, "called_down": called_down,
            "rode_called_down": called_down + 11, "called_up": called_up,
            "rode_called_up": called_up + 1, "called_down_2": called_down}


#: The lift's ``Still``s, in order, and whether each leaves the engine at
#: the upper floor.
STILLS = (("go_up", True), ("go_down", False), ("idle_low", False), ("go_up_2", True),
          ("idle_high", True), ("called_down", False), ("called_up", True),
          ("called_down_2", False))

#: The lift's six flight poses, in order: each taken straight after the
#: ``Still`` of a leg that moves.
POSES = ("up", "down", "up_2", "down_2", "up_3", "down_3")

#: The door's two measures, written out from the doors4 run (DESIGN.md
#: 4.2 left them S2's to measure): shut 15 ticks after the pull, open 16
#: after the push back.
DOOR = {"closed": 15, "opened": 16}


def bolt_ticks(length: int) -> dict:
    """``{measure: ticks}`` of the bolt of ``length``'s ``bolt``, written out
    from DESIGN.md 4.3 and the rule's docstring: east pusher ``k`` out at
    ``2 k + 1``, south pusher ``k`` at ``2 k + 2``, one pusher a game tick,
    and the hopper holding the item at ``length + 1``."""
    found = {}
    for k in range(length // 2):
        found[f"x{k}"] = 2 * k + 1
        found[f"z{k}"] = 2 * k + 2
    found["arrived"] = length + 1
    return found


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the seventh group's three rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP7:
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
    """``{case id: unplaced circuit}`` for every case of the three."""
    return {case_id: circuit for made in cases_by_rule().values()
            for _, case_id, circuit, _, _ in made}


@functools.lru_cache(maxsize=None)
def samples() -> dict:
    """``{case id: the sample that makes it}``."""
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


def records_of(case_id: str) -> list:
    """The raw records of ``case_id``, in the fixture's order."""
    family = GROUP7[owner()[case_id]]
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


def failures(case_id: str) -> list:
    """The failures of ``case_id``'s one outcome in each frame, ``[(step,
    cell, asked, found block, kind), ...]`` -- an ``Unchanged``'s ``(step,
    kind)`` alone, since it names the first cell it found moved in the
    frame's own order -- one list a frame, in ``FRAMES`` order. A state
    found is named by its block alone, since what a twin's block turns to
    is the frame's."""
    family = GROUP7[owner()[case_id]]
    found = []
    for record in records_of(case_id):
        (outcome,) = judged(family, record).outcomes
        found.append([(f.step, f.cell, f.asked, f.found.split("[")[0], f.kind)
                      if f.kind == "assertion" else (f.step, f.kind)
                      for f in outcome.failures])
    return found


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id, its one scenario, in all eight frames -- each
        record pinned to the unturned circuit it was compiled from and
        positional, at every class and sixteen seamed residues, 2,720
        copies, since every layout holds a piston or dust."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for facing, mirrored in FRAMES:
                    wanted[GROUP7[rule]].add((case_id, facing, mirrored, scenarios[0].name))
        self.assertEqual(set(owner().values()), set(GROUP7))
        self.assertEqual(set(owner()), set(PLAYED) | TWINS)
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
                        (record["pin"], record["placed"], record["runs"]["copies"],
                         record["positional"], case.positional, case.family,
                         record["classes"], len(record["seams"])),
                        (pins[record["rule"]], case.placed, POSITIONAL_COPIES, True,
                         True, family, "all", pm.SEAMS), record["rule"])
        self.assertEqual({record["scenario_name"] for family in FAMILIES
                          for record in raw(family)}, {"trip", "toggle", "bolt"})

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
        frames, every copy holding, its wake changing nothing, one trace; a
        twin's failed, no copy holding, its wake changing nothing, one trace.
        Its verdicts, read off the fixture and the shipped table alike, are
        one a frame in ``FRAMES`` order, each run in 26.4 at DataVersion
        5136, two launches of five repeats -- so a rule's sample written in a
        26.4 world at an interior site is ``run``."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP7[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8)
                    for record in found:
                        held = POSITIONAL_COPIES if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"], record["spread"]),
                            (expect, held, 0, True, None))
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
        """Each passing record names what its trace shows played, as
        :data:`PLAYED` writes it out, and changed nothing of the build; a
        twin's names neither."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    if record["rule"] in TWINS:
                        self.assertEqual((record["played"], record["build_changes"]),
                                         (None, None))
                        continue
                    self.assertEqual((record["played"], record["build_changes"]),
                                     (PLAYED[record["rule"]], {}))
                    judgment = judged(family, record)
                    self.assertEqual((judgment.played, judgment.build_changes),
                                     (PLAYED[record["rule"]], {}))

    def test_the_shipped_table_holds_the_groups_80_verdicts_over_10_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its ten layouts -- each a case of the three families' and pinned by
        one family alone -- and the 1,341 over 347 before them, counted over
        the families named before the group."""
        pins = {circuit.layout_digest() for made in cases_by_rule().values()
                for _, _, circuit, _, _ in made}
        self.assertEqual(len(pins), LAYOUTS)
        self.assertEqual(sum(len(proven.VERDICTS[pin]) for pin in pins), VERDICTS)
        self.assertEqual({verdict.family for pin in pins for verdict in proven.VERDICTS[pin]},
                         set(FAMILIES))
        for pin in pins:
            self.assertEqual(len({verdict.family for verdict in proven.VERDICTS[pin]}), 1)
        before = probe_tests.FAMILIES_BEFORE_GROUP7
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before
                   and probe_tests.before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP6, BEFORE)
        self.assertEqual(probe_tests.GROUP7_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.GROUP7_FAMILIES,
                         {"lifts": (32, 4), "doors4": (16, 2), "bolts": (32, 4)})
        self.assertEqual(probe_tests.AFTER_GROUP7,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP7, (1421, 357))
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))


class LiftTests(unittest.TestCase):
    """PistonElevator and its twin as ``lifts.json`` keeps what the game did
    with them."""

    def test_the_samples_are_rises_1_to_3_in_stone_with_a_smooth_stone_deck(self):
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "PistonElevator"}
        self.assertEqual(sorted(found), ["piston_elevator_1", "piston_elevator_2",
                                         "piston_elevator_3", "piston_elevator_3_twin"])
        self.assertEqual(PistonElevator.RISES, (1, 2, 3))
        for case_id, sample in found.items():
            self.assertEqual((sample.casing.name, sample.deck.name), (STONE, SMOOTH))
        self.assertEqual(circuits()["piston_elevator_3_twin"].blocks[PistonElevator.DECK].name,
                         TERRACOTTA)

    def test_every_leg_is_the_table_in_every_copy(self):
        """Every lift record, rule and twin, in all eight frames: its
        measures :func:`legs`' -- the twin's engine flies at the rule's
        ticks -- in the record and in its trace judged again; the rule's
        ``Still``s its arithmetic's."""
        for rise in (1, 2, 3):
            wanted = legs(rise)
            rule = samples()[f"piston_elevator_{rise}"]
            arithmetic = dict(rule.arithmetic())
            self.assertEqual(arithmetic, {name: wanted[name] for name, _ in STILLS})
            for case_id in [f"piston_elevator_{rise}"] + (
                    ["piston_elevator_3_twin"] if rise == 3 else []):
                for record in records_of(case_id):
                    with self.subTest(case=case_id, frame=frame_of(record)):
                        self.assertEqual(record["measures"], wanted)
                        self.assertEqual(judged("lifts", record).measures, wanted)

    def test_each_record_holds_its_six_flight_poses_with_no_travel(self):
        """Each record holds ``travels``: the six poses its scenario reads,
        :data:`POSES`, each with none -- each a pose named for a flight its
        circuit declares, ``up`` or ``down``, which gate 8 replays as a
        flight (192 of them over the 32 cases, as the run counted), never
        as travels -- read again from its first trace. Each pose's snapshot
        is taken straight after the ``Still`` that ends its leg."""
        for case_id in sorted(c for c in owner() if owner()[c] == "PistonElevator"):
            circuit = circuits()[case_id]
            self.assertEqual([flight.name for flight in circuit.flights], ["up", "down"])
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=frame_of(record)):
                    self.assertEqual(record["travels"], [[pose, []] for pose in POSES])
                    case = compiled_of(record)
                    trace = document("lifts")["traces"][record["trace"]]
                    self.assertEqual([(pose, list(seen)) for pose, seen
                                      in pm._trace_travels(case, trace)],
                                     [(pose, []) for pose in POSES])
                    steps = case.local.steps
                    stills = [step.name for step in steps if isinstance(step, Still)]
                    self.assertEqual(stills, [name for name, _ in STILLS])
                    moving = [name for name, _ in STILLS
                              if name not in ("idle_low", "idle_high")]
                    for name, pose in zip(moving, POSES):
                        at = next(i for i, step in enumerate(steps)
                                  if isinstance(step, Still) and step.name == name)
                        self.assertEqual(steps[at + 1].name, pose)

    def test_the_twin_leaves_its_deck_at_the_lower_floor_in_every_frame(self):
        """The twin, its deck white glazed terracotta, which slime does not
        drag: its engine flies at the rule's ticks and leaves the deck at the
        lower floor. In every frame the same fourteen failures, the first
        the upper floor's deck cell read air at the first ``Expect`` after
        ``go_up``, where the rule's deck stands, as again at each of the
        four legs up; the terracotta found in the deck's rest cell, where
        air is asked after a leg up and the smooth stone deck after a leg
        down; and the item, which rides the deck, not lying at the top in
        either ride up."""
        found = failures("piston_elevator_3_twin")
        self.assertEqual(len(found), 8)
        top, rest, over = (0, 2, 1), PistonElevator.DECK, (0, 3, 1)
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, found[0])
        each = found[0]
        self.assertEqual(len(each), 14)
        self.assertEqual(each[0][1:], (top, SMOOTH, AIR, "assertion"))
        self.assertEqual({f[1] for f in each}, {top, rest, over})
        self.assertEqual([f for f in each if f[1] == top],
                         [f for f in each if f[1:] == (top, SMOOTH, AIR, "assertion")])
        self.assertEqual(len([f for f in each if f[1] == top]), 4)
        self.assertEqual({f[2:4] for f in each if f[1] == rest},
                         {(AIR, TERRACOTTA), (SMOOTH, TERRACOTTA)})
        self.assertEqual([f[0] for f in each if f[1] == over],
                         ["rode_up", "rode_called_up"])
        (trip,) = samples()["piston_elevator_3_twin"].scenarios()
        first = int(each[0][0].split("#")[1])
        go_up = next(i for i, step in enumerate(trip.steps)
                     if isinstance(step, Still) and step.name == "go_up")
        self.assertEqual(first, next(i for i in range(go_up, len(trip.steps))
                                     if isinstance(trip.steps[i], Expect)
                                     and trip.steps[i].at == top))
        self.assertEqual({type(step).__name__ for step in trip.steps
                          if getattr(step, "name", None) in ("rode_up", "rode_called_up")},
                         {Lying.__name__})


class DoorTests(unittest.TestCase):
    """PistonDoor4 and its twin as ``doors4.json`` keeps what the game did
    with them."""

    def test_the_sample_is_stone_with_smooth_stone_leaves(self):
        (sample,) = {samples()[c] for c in owner() if owner()[c] == "PistonDoor4"}
        self.assertEqual((sample.casing.name, sample.leaf.name), (STONE, SMOOTH))
        self.assertEqual(sorted(c for c in owner() if owner()[c] == "PistonDoor4"),
                         ["piston_door_4x4", "piston_door_4x4_twin"])

    def test_shut_at_15_and_open_at_16_in_every_copy(self):
        """Every door record, rule and twin, in all eight frames: still 15
        ticks after the pull and 16 after the push back, as
        ``PistonDoor4.arithmetic`` gives them, in the record and in its trace
        judged again; no pose read, so no ``travels``."""
        self.assertEqual({key: PistonDoor4.arithmetic()[key] for key in DOOR}, DOOR)
        for case_id in ("piston_door_4x4", "piston_door_4x4_twin"):
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=frame_of(record)):
                    self.assertEqual(record["measures"], DOOR)
                    self.assertEqual(judged("doors4", record).measures, DOOR)
                    self.assertNotIn("travels", record)
                    self.assertFalse(compiled_of(record).scenario.poses())

    def test_the_twin_leaves_the_bottom_honey_and_its_leaf_in_the_doorway(self):
        """The twin, its lower east front piston plain: it pushes its honey
        and leaf into the doorway and leaves them, so in every frame the
        same five failures -- the honey at ``(2, 0, 0)`` and its leaf at
        ``(2, 1, 0)`` still there when the open door asks air, neither home
        at ``(2, -2, 0)`` and ``(2, -1, 0)``, and the box not at rest at the
        end."""
        found = failures("piston_door_4x4_twin")
        self.assertEqual(len(found), 8)
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual([f[1:] for f in each[:4]], [
                    ((2, 0, 0), AIR, HONEY, "assertion"),
                    ((2, 1, 0), AIR, SMOOTH, "assertion"),
                    ((2, -1, 0), SMOOTH, AIR, "assertion"),
                    ((2, -2, 0), HONEY, AIR, "assertion")])
                self.assertEqual(each[4:], [("restored", "unchanged")])
        self.assertEqual((PistonDoor4.CARRIED[(2, -2, 0)], PistonDoor4.HOMES["bottom_2"],
                          PistonDoor4.SHUT["bottom_2"]),
                         ((2, 0, 0), (2, -1, 0), (2, 1, 0)))


class BoltTests(unittest.TestCase):
    """PistonBolt and its twin as ``bolts.json`` keeps what the game did with
    them."""

    def test_the_samples_are_lengths_8_12_and_16_on_stone(self):
        found = {c: samples()[c] for c in owner() if owner()[c] == "PistonBolt"}
        self.assertEqual(sorted(found), ["piston_bolt_12", "piston_bolt_16",
                                         "piston_bolt_8", "piston_bolt_8_twin"])
        self.assertEqual(PistonBolt.LENGTHS, (8, 12, 16))
        for case_id, sample in found.items():
            self.assertEqual(sample.casing.name, STONE)
            self.assertEqual(case_id.split("_")[2], str(sample.length))

    def test_every_pusher_on_its_tick_and_the_item_at_length_plus_1(self):
        """Every bolt record in all eight frames: each pusher out at its tick
        and the hopper holding the item at ``length + 1`` (:func:`bolt_ticks`)
        in the record and in its trace judged again, the rule's arithmetic
        too -- 9 at 8 blocks and 17 at 16, under the design's bar of 1.25
        ticks a block, 10 and 20."""
        for length in (8, 12, 16):
            wanted = bolt_ticks(length)
            sample = samples()[f"piston_bolt_{length}"]
            self.assertEqual(dict(sample.arithmetic()), wanted)
            self.assertLess(wanted["arrived"], 1.25 * length)
            for record in records_of(f"piston_bolt_{length}"):
                with self.subTest(length=length, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    self.assertEqual(judged("bolts", record).measures, wanted)

    def test_every_pusher_out_at_out_and_home_at_home(self):
        """Each record holds ``travels``: the poses ``out`` and ``home``, read
        again from its first trace -- at ``out`` every south pusher and the
        first east pusher extended, ``length / 2 + 1`` travels, and at
        ``home`` as many returns -- 416 travels over the 32 cases, as the
        run's gate 8 counted them."""
        total = 0
        for case_id in sorted(c for c in owner() if owner()[c] == "PistonBolt"):
            length = samples()[case_id].length
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=frame_of(record)):
                    case = compiled_of(record)
                    trace = document("bolts")["traces"][record["trace"]]
                    shown = pm._trace_travels(case, trace)
                    self.assertEqual([pose for pose, _ in shown], ["out", "home"])
                    self.assertEqual([len(seen) for _, seen in shown],
                                     [length // 2 + 1] * 2)
                    self.assertEqual(record["travels"],
                                     [[pose, [[*cell, word] for cell, word in seen]]
                                      for pose, seen in shown])
                    total += sum(len(seen) for _, seen in shown)
        self.assertEqual(total, 416)

    def test_the_twin_never_fills_its_hopper(self):
        """The twin at 8, its second east pusher turned away: every pusher
        goes out on its tick, and the hopper under the last cell never takes
        the item, in every frame its one failure ``arrived``, measured
        never."""
        found = failures("piston_bolt_8_twin")
        self.assertEqual(len(found), 8)
        hopper = samples()["piston_bolt_8"].hopper
        self.assertEqual(hopper, (4, -1, 4))
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, [("arrived", hopper, f"holds 1 {ITEM}",
                                         f"holds 0 {ITEM}", "assertion")])
        for record in records_of("piston_bolt_8_twin"):
            self.assertEqual(record["measures"], {**bolt_ticks(8), "arrived": None})


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' two tilings of the group, and the tiling keys of
    every record of the three families."""

    def tiling(self, made, family):
        """Hold the tiling ``made`` -- ``[(count, circuit), ...]``, count 1
        first -- shares to the shipped table: keyed by its tiling digest,
        each count's pin a layout ``family`` pinned, each frame's placed
        digest the turned tiling the code makes, no unit holding an item."""
        digest = made[0][1].tiling_digest()
        self.assertEqual({circuit.tiling_digest() for _, circuit in made}, {digest})
        self.assertEqual([circuit.tiles.count for _, circuit in made],
                         [count for count, _ in made])
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple((count, circuit.layout_digest())
                                              for count, circuit in made))
        for count, pin in tiling.counts:
            self.assertEqual({verdict.family for verdict in proven.VERDICTS[pin]},
                             {family}, count)
        one = made[0][1]
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, one.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
             .placed_tiling_digest()) for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, ())
        return digest

    def test_the_shafts_tiling_is_rises_1_2_and_3_and_8_shares_it(self):
        made = [(rise, PistonElevator(rise, casing=STONE, deck=SMOOTH).circuit())
                for rise in (1, 2, 3)]
        digest = self.tiling(made, "lifts")
        self.assertEqual(PistonElevator(8, casing=STONE, deck=SMOOTH).circuit()
                         .tiling_digest(), digest)

    def test_the_tracks_tiling_is_lengths_8_12_and_16_and_20_shares_it(self):
        made = [(length // 4 - 1, PistonBolt(length, casing=STONE).circuit())
                for length in (8, 12, 16)]
        digest = self.tiling(made, "bolts")
        self.assertEqual(PistonBolt(20, casing=STONE).circuit().tiling_digest(), digest)

    def test_the_table_holds_fifteen_tilings_two_of_them_the_groups(self):
        """Fifteen tilings of the families named up to this group: the
        thirteen before it, each still held by its own group's test, and its
        two, which no twin and no door is a count of. Counted over those
        families by name, never as the whole table, so a tiling a later
        group vendors moves nothing here."""
        ours = {PistonElevator(1, casing=STONE, deck=SMOOTH).circuit().tiling_digest(),
                PistonBolt(8, casing=STONE).circuit().tiling_digest()}
        self.assertEqual(len(ours), 2)
        named = probe_tests.FAMILIES_BEFORE_GROUP7 | set(probe_tests.GROUP7_FAMILIES)

        def families(tiling) -> set:
            return {verdict.family for _, pin in tiling.counts
                    for verdict in proven.VERDICTS[pin]}

        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families(tiling) <= named}
        before = {digest for digest, tiling in proven.TILINGS.items()
                  if families(tiling) <= probe_tests.FAMILIES_BEFORE_GROUP7}
        self.assertLessEqual(ours, upto)
        self.assertEqual((len(before), len(upto)), (13, 15))
        self.assertEqual(upto - before, ours)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(TWINS | {"piston_door_4x4"}):
            with self.subTest(case=case_id):
                self.assertIsNone(circuits()[case_id].tiles)
                self.assertNotIn(circuits()[case_id].layout_digest(), counted)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a tiled case carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and no filling a
        unit -- and the twins' and the door's none."""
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
        # The lift's three rises and the bolt's three lengths in eight frames.
        self.assertEqual(carried, 8 * (3 + 3))


def _listed_shifts(shifts) -> str:
    """Shifts in the words a refusal lists them in: ``(3, 0, 0), (-1, 0,
    0) or (0, 2, 0)``."""
    words = [str(shift) for shift in shifts]
    return words[0] if len(words) < 2 else f"{', '.join(words[:-1])} or {words[-1]}"


class TiledTests(MachineSceneCase):
    """The lift at rise 8 and the bolt at length 20, which no run made,
    under the shipped tables: ``tiled`` at an interior site, ``static`` at a
    seamed one; and the lift written ``tiled``."""

    #: The floor block under each one's local (0, 0, 0), on the scene's top
    #: course of stone, at an interior site in every frame: the lift's inside
    #: one chunk, the bolt's in the middle of the scene.
    LIFT_AT, BOLT_AT = (8, FLOOR, 8), (16, FLOOR, 16)

    @staticmethod
    def lift(rise: int) -> PistonElevator:
        return PistonElevator(rise, casing=STONE, deck=SMOOTH)

    def test_the_lift_at_rise_8_and_the_bolt_at_20_are_tiled_at_an_interior_site(self):
        """Each placed in each of the eight frames at its site: interior, no
        verdict pins its layout, and the shipped tables prove it ``tiled``,
        its tiling's three counts having passed at that frame; the lift at
        rise 3 and the bolt at 16 at the same sites are ``run``."""
        for made, ran, at in ((self.lift(8), self.lift(3), self.LIFT_AT),
                              (PistonBolt(20, casing=STONE), PistonBolt(16, casing=STONE),
                               self.BOLT_AT)):
            self.assertEqual(sc.verdicts(made.circuit().layout_digest()), ())
            for facing, mirrored in FRAMES:
                with self.subTest(rule=type(made).__name__, frame=(facing, mirrored)):
                    placed = made.turned(Frame(at, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertIsNotNone(found.site_class)
                    self.assertEqual((found.level, found.game, found.reason),
                                     ("tiled", GAME, ""), str(found))
                    placed = ran.turned(Frame(at, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertEqual((found.level, found.reason), ("run", ""), str(found))

    def test_the_lift_at_rise_8_is_static_at_a_seamed_site(self):
        """The lift at rise 8 at a seamed site, facing south and east
        mirrored: ``static``, reason ``site``, its words naming the shifts
        onto an interior site, and the writer's refusal of it saying so;
        moved by the first shift it names, it is ``tiled``."""
        made = self.lift(8)
        for facing, mirrored in (("south", False), ("east", True)):
            with self.subTest(frame=(facing, mirrored)):
                origin = (0, FLOOR, 16)
                placed = made.turned(Frame(origin, facing, mirrored=mirrored))
                word = sc.position_hash(*placed.corner()) & 0xFFFF
                dx = (0xFFFF - word) % 0x10000
                if dx > 0x8000:
                    dx -= 0x10000
                origin = (dx, FLOOR, 16)
                placed = made.turned(Frame(origin, facing, mirrored=mirrored))
                low, high = placed.box(volume=False)
                size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
                self.assertIsNone(sc.site_class(low, size))
                shifts = sc.nearest_interior(low, size)
                self.assertTrue(shifts)
                found = shipped_proof(placed, facing, mirrored)
                self.assertEqual((found.level, found.reason, found.site_class),
                                 ("static", "site", None), str(found))
                words = f"moved by {_listed_shifts(shifts)} it stands on an interior site"
                self.assertIn(words, found.why)
                with self.assertRaises(Refused) as caught:
                    refuse_proof(found, "run", "machine 'piston elevator'")
                self.assertIn(words, str(caught.exception))
                moved = made.turned(Frame(tuple(a + b for a, b in zip(origin, shifts[0])),
                                          facing, mirrored=mirrored))
                self.assertEqual(shipped_proof(moved, facing, mirrored).level, "tiled")

    def test_the_lift_at_rise_8_is_written_tiled(self):
        """The lift at rise 8, written by ``Builder.machine`` from a
        worksite's builder under the shipped tables, with
        ``allow_destruction=True``, facing west mirrored: proof ``tiled``,
        every cell as planned, its rest verified, and ``finish()`` finding
        it at rest and faultless."""
        made = self.lift(8)
        directory, save = self.scene()
        site = Worksite.open(directory, (-16, -16), (47, 47), name="lift-8")
        b = site.builder()
        placed = made.turned(Frame(self.LIFT_AT, "west", mirrored=True))
        result = b.machine(placed, doorstep=placed.world_cell(made.doorstep), dig=True,
                           allow_destruction=True)
        self.assertEqual(result.proof.level, "tiled", str(result.proof))
        planned = placed.world_cells()
        self.assertEqual(result.written + result.already, len(planned))
        for cell, state in planned.items():
            self.assertEqual(site.save.get_block(*cell).canonical(), state, cell)
        self.assertEqual(placed.verify(site.save, at_rest=True, motion=True), [])
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest), ([], []))


class PlayTests(unittest.TestCase):
    """What the seventh group's runs taught the shipped play table:
    nothing."""

    def test_the_play_table_keeps_its_eighteen_entries(self):
        """``proven.PLAYED`` holds the eighteen entries group 5 left, besides
        those groups after this one added (``group3.PLAYED_LATER`` less the
        bulb, which is group 5's), and every block any passing record of the
        three families played is in the table with what it played."""
        later = group3.PLAYED_LATER - {"minecraft:waxed_copper_bulb"}
        self.assertEqual(len(set(proven.PLAYED) - later), 18)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault(block, set()).update(names)
        self.assertEqual(played, {block: set(names) for block, names in _BOLT_PLAY.items()})
        for block, names in played.items():
            self.assertLessEqual(names, proven.PLAYED[block], block)


#: The lifts' seeded run, as the steward's G-4 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.LIFTS_VENDOR.split("/"))

#: The machine each box of the run belongs to, in the order the run read
#: them.
SEEDED_LABELS = ("lift of rise 3", "lift of rise 8", "4x4 door")


class SeededTests(unittest.TestCase):
    """The lifts' seeded run the game made, judged again. The world
    ``bm.lifts_world`` makes -- a copy of the 26.4 fixture, padded, into
    which ``Builder.machine`` wrote, through a worksite's builder, the
    elevator of rise 3 at ``run``, the one of rise 8 at ``tiled`` and the
    4x4 door at ``run`` -- was seeded into the game's test server by the
    command ``--make-lifts`` printed and worked in place: each lift's eight
    legs pressed button by button and read at each floor, the door shut and
    opened by its lever. The result, less its timings, is
    ``fixtures/machines/seeded/lifts.json``.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.lifts_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group7-lifts-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.lifts_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.lifts_command(cls.directory, cls.given, bm.lifts_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.buttons = {cell: cls.given[label]["placed"].world_cells()[cell]
                       for label in SEEDED_LABELS[:2]
                       for cell in cls.given[label]["cells"]["buttons"]}

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.LIFTS_VENDOR} is not there: the lifts' seeded run has not "
                      f"been vendored (python tools/bench_machine.py --make-lifts DIR, "
                      f"then the --seeded command it prints)")
        self.result = json.loads(self.text)

    def held(self, label: str, word: str, cell) -> BlockState:
        index = SEEDED_LABELS.index(label)
        cells = bm._snapshot_cells(self.result["snapshots"][f"{word}_{index}"])
        return BlockState.parse(cells[cell])

    def test_the_vendored_result_is_the_seeded_run_the_command_names(self):
        """The result is what the bench vendors of the seeded run of the
        printed command: its id and dimension, no timing kept; each event
        the step the bench handed the driver, in order -- each box's chunks
        forced, the player stood, each press a lever stood in its button's
        place, pulled on and off and the button put back, the door's lever
        pulled twice -- and a snapshot of each box at each read, twenty
        reads, with no entity in any."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[label]["box"] for label in SEEDED_LABELS])
        self.assertEqual(list(self.given), list(SEEDED_LABELS))
        self.assertEqual(self.names, ("first",) + tuple(f"lift3_{k}" for k in range(1, 9))
                         + tuple(f"lift8_{k}" for k in range(1, 9)) + ("door_1", "door_2",
                                                                       "last"))
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait, buttons=self.buttons)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        places = [BlockState.parse(event["state"]).name
                  for event in events if event["op"] == "place_abs"]
        self.assertEqual(len(places), 2 * 16)
        self.assertEqual(set(places), {LEVER, "minecraft:stone_button"})
        self.assertEqual(len([event for event in events if event["op"] == "pull_abs"]),
                         2 * 16 + 2)
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        self.assertTrue(all(event["entities"] == [] for event in reads))
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))
        for name, shot in self.result["snapshots"].items():
            low, high = self.boxes[int(name.rsplit("_", 1)[1])]
            self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)), name)
            self.assertEqual(shot["block_entities"], {}, name)

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: the lift of rise 3's deck asked at its
        rest cell after its first leg, where the game held air."""
        asked = {"dimension": OVERWORLD, "then": self.then, "expects": self.expects,
                 "same": self.same}
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes, **asked), [])
        cell = self.given["lift of rise 3"]["cells"]["rest"][-1]
        deck = BlockState.parse(SMOOTH)
        held = self.held("lift of rise 3", "lift3_1", cell)
        self.assertEqual(held.name, AIR)
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **{**asked, "expects": [("lift3_1", cell, deck)]}),
                         [f"{cell}: --expect asked {deck} in the read lift3_1, and the game "
                          f"held {held} there"])

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any press, the game held every box it read as the writer
        stored it, byte for byte: every cell's state the game's own text of
        the state stored there, and that state the one the circuit settled,
        air where it writes none; and every box at ``last`` as at
        ``first``."""
        compared = 0
        for index, label in enumerate(SEEDED_LABELS):
            written = self.given[label]["placed"].world_cells()
            first = bm._snapshot_cells(self.result["snapshots"][f"first_{index}"])
            last = bm._snapshot_cells(self.result["snapshots"][f"last_{index}"])
            with self.subTest(machine=label):
                self.assertEqual(first, last)
                for cell, text in first.items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse(AIR))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared += 1
        self.assertEqual(compared, sum(len(self.result["snapshots"][f"first_{index}"]["cells"])
                                       for index in range(len(SEEDED_LABELS))))

    def test_each_lift_stands_whole_at_the_floor_each_leg_leaves_it(self):
        """At each of its eight reads each lift -- the one of rise 3, which
        the game ran, and the one of rise 8, which it ran only as a tiling --
        stands whole where :data:`STILLS` says the leg leaves it: the engine's
        eight blocks and the deck as the rule's pose at that floor, each by
        its block, and the other floor's cells it left air."""
        for label, prefix in (("lift of rise 3", "lift3"), ("lift of rise 8", "lift8")):
            placed = self.given[label]["placed"]
            rise = self.given[label]["rule"].rise
            poses = {True: placed.world_flight_pose("up", rise),
                     False: placed.world_cells()}
            cells = {True: self.given[label]["cells"]["top"],
                     False: self.given[label]["cells"]["rest"]}
            self.assertEqual(len(cells[True]), 9)
            for k, (leg, high) in enumerate(STILLS, 1):
                with self.subTest(lift=label, read=f"{prefix}_{k}", leg=leg):
                    for cell in cells[high]:
                        self.assertEqual(self.held(label, f"{prefix}_{k}", cell).name,
                                         poses[high][cell].name, cell)
                    self.assertEqual(self.held(label, f"{prefix}_{k}", cells[high][-1]).name,
                                     SMOOTH)
                    for cell in set(cells[not high]) - set(cells[high]):
                        self.assertEqual(self.held(label, f"{prefix}_{k}", cell).name, AIR,
                                         cell)

    def test_the_door_shuts_and_opens_by_its_lever(self):
        """At ``door_1`` every doorway cell holds a leaf of smooth stone or a
        carrier, honey or slime, as ``PistonDoor4.SHUT`` and ``CARRIED`` lay
        them, and no leaf is home -- an arm stands in some of the homes; at
        ``door_2`` every doorway cell is air, every leaf home and every
        carrier back at its own home."""
        door = self.given["4x4 door"]
        placed, rule = door["placed"], door["rule"]
        shut = {placed.world_cell(cell): SMOOTH for cell in rule.SHUT.values()}
        shut.update({placed.world_cell(rule.CARRIED[home]): block
                     for home, block in rule.CARRIERS.items()})
        self.assertEqual(set(shut), set(door["cells"]["doorway"]))
        for cell, block in shut.items():
            self.assertEqual(self.held("4x4 door", "door_1", cell).name, block, cell)
            self.assertEqual(self.held("4x4 door", "door_2", cell).name, AIR, cell)
        for cell in door["cells"]["homes"]:
            self.assertNotEqual(self.held("4x4 door", "door_1", cell).name, SMOOTH, cell)
            self.assertEqual(self.held("4x4 door", "door_2", cell).name, SMOOTH, cell)
        for home, block in rule.CARRIERS.items():
            cell = placed.world_cell(home)
            self.assertEqual(self.held("4x4 door", "door_2", cell).name, block, cell)


if __name__ == "__main__":
    unittest.main()
