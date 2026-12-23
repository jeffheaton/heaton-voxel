"""What the game did with the core set's second group, doors and lock, as
the probe vendored it: four rules, each with its twin, in all eight frames.

``tools/probe_machines.py`` ran each family in the game's own test server
on 2026-11-30 and vendored what each copy did under ``fixtures/machines/``:
``entrances.json``, HatchEntrance of iron at widths 1 and 2 and of oak at
width 1, and HiddenDoor, and their twins (``--family entrances``);
``doors3.json``, PistonDoor3 and its twin (``--family doors3``); and
``locks.json``, CombinationLock at its seventeen (dial, key) pairs and its
twin (``--family locks``). Every record read here through a trace is judged
again from that trace, against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, once a process
and shared with ``PinTests``. Nothing here starts the game; the fixtures
and ``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench; every rule passing in every frame, every
  copy holding, its wake changing nothing; every twin failing, no copy
  holding.
* ``HatchTests``: every hatch case. Each trapdoor opened and powered in
  the tick of the pull and shut in the tick of the push back, in every
  trace; ten copies where it holds no dust, 2,720 where it does; each twin
  failing at its first trapdoor, found shut, in every copy.
* ``TrapdoorSliceTests``: the trapdoor, which no rig holds, met where
  ``SLICE_MET`` says -- by HatchEntrance's records alone, of every family
  vendored -- and the shipped table's trapdoor play exactly what those
  records played, iron and oak.
* ``HiddenDoorTests``: ``closed`` 3 and ``opened`` 3 in every frame, its
  record's travels the two strokes it declares, out at ``shut`` and back at
  ``back``, as gate 8 replayed them; the twin failing in every copy at the
  leaf its plain piston leaves behind the opening.
* ``Door3ScenarioTests``, ``Door3RuleRecordTests`` and
  ``Door3TwinRecordTests``: PistonDoor3's scenario from the code alone,
  and what ``doors3.json`` keeps -- ``closed`` 13 and ``opened`` 14 in
  every frame, one trace and no pose, and the twin failing where it was
  built to (below).
* ``LockTests``: the seventeen pairs, three that open and fourteen
  adjacent ones both ways that refuse, each passing in every frame, its
  lamp and torch lit exactly where the dial and the key agree and every
  comparator's stored output, at rest and 30 ticks on, the rule's own
  arithmetic; the twin failing ``opens`` in every copy, its lamp dark.
* ``SweepTests``: ``fixtures/redstone.json`` holding the seventeen sweeps
  vendored before the note block's, the two trapdoor sweeps among them,
  and the code's nineteen, held with ``NEW_SWEEPS`` naming the two note
  sweeps and with it empty.

**The 3x3 twin's failure.** The twin is the door's 113 parts with the front
piston, ``F``, plain. Shut, it is the door: ``B`` pushes ``F``, the honey
and the center leaf, and ``F`` extends, a plain piston pushing as a sticky
one does. Opened, ``F`` retracts and pulls nothing, so the honey and the
center leaf stay in the doorway. Its failure is therefore after ``closed``
and at the opened ``Expect`` steps, never at a block's name: the shut
``Expect`` at the cell ``F`` stands on once shut, ``(-2, 1, 0)``, asks
``extended`` alone, which the twin's plain piston answers as the door's
sticky one does. An ``Expect`` naming ``minecraft:sticky_piston`` there
would fail the twin at ``closed`` on the one block the two differ in, a
difference the static checks see, and show nothing the game was asked; and
since a scenario's digest is of its steps, it would move the digest every
verdict is pinned to. So the scenario is pinned here, digest and all. The
pin of the twin's failure rests on that wording, which is still the owner's
to settle; worded to name a block, the twin would fail at ``closed``
instead, the scenario's digest and ``TWIN_FAILED`` below would both move,
and the fixture would have to be vendored again.
"""

from __future__ import annotations

import functools
import json
import os
import unittest
from unittest import mock

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.door3 import PistonDoor3
from heaton_voxel.craft.build.machines.hatches import HatchEntrance
from heaton_voxel.craft.build.machines.hidden import HiddenDoor
from heaton_voxel.craft.build.machines.locks import CombinationLock
from heaton_voxel.craft.build.machines.scenario import FRAMES, Expect, Still, Use
from heaton_voxel.craft.geometry import Frame
from fixtures import redstone_cases

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_motion_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_probe_machines as probe_tests
    from tests.test_motion_rigs import SLICE_MET
else:
    import test_probe_machines as probe_tests
    from test_motion_rigs import SLICE_MET

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

#: The second group's four rules, by the family each is vendored in.
GROUP2 = {"HatchEntrance": "entrances", "HiddenDoor": "entrances",
          "PistonDoor3": "doors3", "CombinationLock": "locks"}

#: The three families, and how many records each holds: every case of
#: every sample, its twin's beside it, in eight frames, one record a
#: scenario -- six hatch cases and the hidden door's two; the 3x3 door's
#: two; the lock's seventeen pairs and its twin.
FAMILIES = {"entrances": 64, "doors3": 16, "locks": 144}

#: A case whose layout holds dust or a piston stands every copy at every
#: hash class and sixteen seamed residues, two launches of five repeats;
#: any other, one copy an execution.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The trapdoors the hatch's samples hang, whose play the shipped table
#: learned from their traces: each trapdoor's ``open`` and ``powered``,
#: which ``TrapDoorBlock.neighborChanged`` sets together (javap 26.3).
TRAPDOORS = ("minecraft:iron_trapdoor", "minecraft:oak_trapdoor")
TRAPDOOR_PLAY = frozenset({"open", "powered"})


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the second group's four rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP2:
            continue
        found[entry.rule] = tuple(
            (sample, case_id, circuit, scenarios, expect)
            for sample in catalog.samples(entry)
            for case_id, circuit, scenarios, expect in sample.cases())
    return found


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the four."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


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
    family = GROUP2[owner()[case_id]]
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


def first_trace(family: str, record: dict) -> dict:
    """The first trace ``record`` keeps, in the record's order."""
    digest = (record["trace"] if record["trace"] is not None
              else record["groups"][0]["trace"])
    return document(family)["traces"][digest]


def outputs_of(case, snapshot) -> dict:
    """``{local cell: OutputSignal}`` of every comparator a snapshot keeps
    a block entity of, each cell taken back to the scenario's own cells."""
    found = {}
    for key, text in snapshot["block_entities"].items():
        cell = tuple(int(c) for c in key.split(","))
        tag = pm.parse_snbt(text)
        if "OutputSignal" in tag:
            found[pm.local_cell(case, cell)] = int(tag["OutputSignal"])
    return found


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every
    case recorded in eight frames, pinned to its circuit, in 26.4; the
    rules passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id, its one scenario, in all eight frames -- each
        record pinned to the unturned circuit it was compiled from and
        standing as many copies as its layout asks: 2,720 where it holds
        dust or a piston (the hatch of width 2 and both doors), ten where it
        holds neither (the hatches of width 1 and every lock)."""
        compiled = compiled_cases()
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for facing, mirrored in FRAMES:
                    wanted[GROUP2[rule]].add((case_id, facing, mirrored, scenarios[0].name))
        self.assertEqual(set(owner().values()), set(GROUP2))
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
        self.assertEqual(positional, {
            "hatch_entrance_iron_2", "hatch_entrance_iron_2_twin", "hidden_door",
            "hidden_door_twin", "piston_door_3x3", "piston_door_3x3_twin"})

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
        frames, every copy holding, its wake changing nothing and its trace
        one; every twin's failed, no copy holding. Its verdicts, read off
        the fixture and the shipped table alike, are one a frame in
        ``FRAMES`` order, each run in 26.4 at DataVersion 5136, two launches
        of five repeats -- so a rule's sample written at an interior site of
        a 26.4 world is ``run``."""
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP2[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8)
                    for record in found:
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"]),
                            (expect, record["runs"]["copies"] if expect == "pass" else 0,
                             0, True))
                        if expect == "pass":
                            self.assertEqual(len(judged(family, record).digests), 1)
                    pin = circuit.layout_digest()
                    for verdicts in (table[pin], proven.VERDICTS[pin]):
                        self.assertEqual([(v.facing, v.mirrored) for v in verdicts],
                                         list(FRAMES))
                        for verdict in verdicts:
                            self.assertEqual(
                                (verdict.rule, verdict.family, verdict.outcome,
                                 verdict.scenarios, verdict.game, verdict.data_version,
                                 verdict.launches, verdict.repeats),
                                (case_id, family, expect, (scenarios[0].name,), GAME,
                                 DATA_VERSION, pm.LAUNCHES, pm.REPEATS))


def hatches() -> list:
    """``(hatch, case id, expect)`` for every hatch case: each sample, its
    twin beside it."""
    return [(sample, case_id, expect)
            for sample, case_id, _, _, expect in cases_by_rule()["HatchEntrance"]]


class HatchTests(unittest.TestCase):
    """Every hatch case as ``entrances.json`` keeps what the game did with
    it: iron at width 1 and 2 and oak at width 1, each with its twin."""

    def test_the_samples_are_iron_at_one_and_two_and_oak_at_one(self):
        self.assertEqual(
            sorted((h.trapdoor.name, h.width, expect) for h, _, expect in hatches()),
            sorted((name, width, expect)
                   for name, width in (("minecraft:iron_trapdoor", 1),
                                       ("minecraft:oak_trapdoor", 1),
                                       ("minecraft:iron_trapdoor", 2))
                   for expect in ("pass", "fail")))

    def test_each_trapdoor_opens_in_the_tick_of_the_pull_and_shuts_in_the_tick_of_the_push_back(self):
        """In every trace every hatch keeps, in all eight frames, each
        trapdoor is found ``open=true, powered=true`` in the tick the lever
        is pulled and ``open=false, powered=false`` in the tick it is pushed
        back -- a trapdoor answers its neighbor update at once, with no
        scheduled tick -- four ticks apart, and nothing is measured; each
        pass played the trapdoor's ``open`` and ``powered`` and the lever's
        ``powered`` (and at width 2 the dust's ``power``), and changed
        nothing of the build."""
        for hatch, case_id, expect in hatches():
            if expect != "pass":
                continue
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    case = compiled_of(record)
                    self.assertEqual((record["measures"], record["build_changes"]), ({}, {}))
                    played = {hatch.trapdoor.name: sorted(TRAPDOOR_PLAY),
                              "minecraft:lever": ["powered"]}
                    if hatch.width == 2:
                        played["minecraft:redstone_wire"] = ["power"]
                    self.assertEqual(record["played"], played)
                    for outcome in judged("entrances", record).outcomes:
                        self.assertTrue(outcome.held)
                    events = first_trace("entrances", record)["events"]
                    uses = [tick for tick, op, _ in events if op == "use"]
                    self.assertEqual(len(uses), 2)
                    self.assertEqual(uses[1] - uses[0], 4)
                    seen = {}
                    for tick, op, payload in events:
                        if op != "record":
                            continue
                        state = BlockState.parse(payload["state"])
                        cell = pm.local_cell(case, tuple(payload["at"]))
                        seen.setdefault(tick, {})[cell] = (
                            state.name, state.properties["open"],
                            state.properties["powered"])
                    self.assertEqual(seen, {
                        uses[0]: {cell: (hatch.trapdoor.name, "true", "true")
                                  for cell in hatch.trapdoors},
                        uses[1]: {cell: (hatch.trapdoor.name, "false", "false")
                                  for cell in hatch.trapdoors}})

    def test_each_twin_fails_at_its_first_trapdoor_found_shut(self):
        """Every copy of every hatch twin, its power carried on glass, first
        fails at the first ``Expect`` after the pull -- ``#4``, at the
        westmost trapdoor -- finding it shut and unpowered: the trapdoor
        never opened; and nothing failed before the pull."""
        for hatch, case_id, expect in hatches():
            if expect != "fail":
                continue
            steps = hatch.scenarios()[0].steps
            pull = next(i for i, step in enumerate(steps) if isinstance(step, Use))
            self.assertIsInstance(steps[pull + 1], Expect)
            self.assertEqual(steps[pull + 1].at, hatch.trapdoors[0])
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    judgment = judged("entrances", record)
                    self.assertTrue(judgment.outcomes)
                    for outcome in judgment.outcomes:
                        self.assertFalse(outcome.held)
                        failure = outcome.failures[0]
                        self.assertEqual((failure.step, failure.cell),
                                         (f"expect #{pull + 1}", hatch.trapdoors[0]))
                        found = BlockState.parse(record["failures"][0]["observed"])
                        self.assertEqual(
                            (found.name, found.properties["open"],
                             found.properties["powered"]),
                            (hatch.trapdoor.name, "false", "false"))


class TrapdoorSliceTests(unittest.TestCase):
    """The trapdoor, which no rig holds, met in the game where
    ``SLICE_MET`` says: by HatchEntrance alone."""

    def test_the_trapdoor_is_met_by_the_hatchs_records_alone(self):
        """Of every passing record of every family vendored, those that
        played a trapdoor's ``open`` -- a trapdoor doing its work after the
        wake -- are exactly HatchEntrance's, in all eight frames of each of
        its three samples, and every layout of the hatch holds the trapdoor
        it plays. So ``SLICE_MET``'s ``"trapdoor"`` is shown by
        ``entrances.json``, as S3 left it promised."""
        self.assertEqual(SLICE_MET["trapdoor"], ("HatchEntrance",))
        showing = {}
        for family in probe_tests.FAMILIES:
            for record in raw(family):
                if record["verdict"] != "pass":
                    continue
                for block, props in (record["played"] or {}).items():
                    if block.endswith("_trapdoor") and "open" in props:
                        showing.setdefault(family, set()).add(record["rule"])
        hatch_rules = {case_id for _, case_id, expect in hatches() if expect == "pass"}
        self.assertEqual(showing, {"entrances": hatch_rules})
        self.assertEqual({owner()[case_id] for case_id in hatch_rules},
                         set(SLICE_MET["trapdoor"]))
        for hatch, case_id, expect in hatches():
            with self.subTest(case=case_id):
                circuit = (hatch.circuit() if expect == "pass" else hatch.twin())
                self.assertEqual(
                    {cell for cell, state in circuit.blocks.items()
                     if state.name == hatch.trapdoor.name}, set(hatch.trapdoors))
                if expect == "pass":
                    self.assertEqual(
                        {(r["facing"], r["mirrored"]) for r in records_of(case_id)
                         if r["verdict"] == "pass"}, set(FRAMES))

    def test_the_shipped_trapdoor_play_is_what_the_hatchs_traces_played(self):
        """The shipped ``proven.PLAYED`` holds a trapdoor's play for the
        two trapdoors the hatch ran, iron and oak, and for no other: each
        exactly ``open`` and ``powered``, the union of what the hatch's
        passing records played."""
        union: dict = {}
        for record in raw("entrances"):
            if record["verdict"] == "pass":
                for block, props in (record["played"] or {}).items():
                    if block.endswith("_trapdoor"):
                        union.setdefault(block, set()).update(props)
        self.assertEqual({block: frozenset(props) for block, props in union.items()},
                         {block: TRAPDOOR_PLAY for block in TRAPDOORS})
        self.assertEqual({block: played for block, played in proven.PLAYED.items()
                          if block.endswith("_trapdoor")},
                         {block: TRAPDOOR_PLAY for block in TRAPDOORS})


#: HiddenDoor as the design's sample builds it (DESIGN.md 4.2): face and
#: leaf bookshelf, casing stone.
HIDDEN = HiddenDoor(face="minecraft:bookshelf", leaf="minecraft:bookshelf",
                    casing="minecraft:stone")


class HiddenDoorTests(unittest.TestCase):
    """HiddenDoor and its twin as ``entrances.json`` keeps what the game did
    with them in all eight frames."""

    def test_the_door_shuts_in_3_and_opens_in_3_in_every_copy(self):
        """Each of the door's eight records held in all 2,720 copies, shut 3
        ticks after the pull and open 3 after the push back, its wake
        changing nothing; it played the lever's ``powered`` and the sticky
        pistons' ``extended`` and changed nothing of the build. The twin
        measured the same: it shuts as the door does."""
        for case_id, verdict, held in (("hidden_door", "pass", POSITIONAL_COPIES),
                                       ("hidden_door_twin", "fail", 0)):
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["runs"]["copies"],
                         record["measures"]),
                        (verdict, held, POSITIONAL_COPIES, {"closed": 3, "opened": 3}))
                    if verdict == "pass":
                        self.assertEqual(
                            (record["played"], record["build_changes"]),
                            ({"minecraft:lever": ["powered"],
                              "minecraft:sticky_piston": ["extended"]}, {}))

    def test_its_travels_are_the_two_strokes_it_declares(self):
        """The door declares two strokes, ``low`` and ``high``, each its
        piston's one leaf out and back; every record of it and of its twin,
        in all eight frames, keeps the travels gate 8 replayed: both
        pistons out at ``shut`` and both back at ``back``, in its local
        cells -- 64 travels over the sixteen records."""
        strokes = {stroke.name: stroke for stroke in HIDDEN.circuit().strokes}
        self.assertEqual(sorted(strokes), ["high", "low"])
        for name, stroke in strokes.items():
            self.assertEqual((stroke.piston, stroke.moves, stroke.returns),
                             (HiddenDoor.PISTONS[name], (HiddenDoor.HOMES[name],), True))
        pistons = sorted(HiddenDoor.PISTONS.values(), key=lambda c: (c[1], c[2], c[0]))
        wanted = [["shut", [[*cell, "extend"] for cell in pistons]],
                  ["back", [[*cell, "retract"] for cell in pistons]]]
        counted = 0
        for case_id in ("hidden_door", "hidden_door_twin"):
            for record in records_of(case_id):
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    self.assertEqual(record["travels"], wanted)
                    counted += sum(len(seen) for _, seen in record["travels"])
        self.assertEqual(counted, 64)

    def test_the_twin_leaves_its_leaf_behind_the_opening_in_every_copy(self):
        """Every copy of the twin, its lower piston plain, first fails at
        the first ``Expect`` after ``opened`` -- ``#15``, the lower sweep
        cell asked empty -- finding the leaf its plain piston pushed there
        and could not pull back; and nothing failed before the second
        pull."""
        steps = HIDDEN.scenarios()[0].steps
        opened = next(i for i, step in enumerate(steps)
                      if isinstance(step, Still) and step.name == "opened")
        self.assertEqual((steps[opened + 1].at, steps[opened + 1].block),
                         (HiddenDoor.SWEEP[0], "minecraft:air"))
        second = [i for i, step in enumerate(steps) if isinstance(step, Use)][1]
        early = {"the wake", "the use"} | {
            getattr(step, "name", None) or f"{pm._op_word(step)} #{i}"
            for i, step in enumerate(steps[:second + 1])}
        for record in records_of("hidden_door_twin"):
            with self.subTest(frame=(record["facing"], record["mirrored"])):
                judgment = judged("entrances", record)
                self.assertTrue(judgment.outcomes)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    failure = outcome.failures[0]
                    self.assertEqual(
                        (failure.step, failure.cell, pm._twin_said(failure)),
                        (f"expect #{opened + 1}", HiddenDoor.SWEEP[0],
                         "minecraft:bookshelf"))
                    self.assertEqual([f.step for f in outcome.failures if f.step in early],
                                     [])


#: The family fixture the 3x3 door's runs vendor.
DOORS3 = os.path.join(MACHINES, "doors3.json")

#: PistonDoor3 as the design's sample builds it (DESIGN.md 4.3): casing
#: stone, leaves smooth stone.
DOOR3 = PistonDoor3(casing="minecraft:stone", leaf="minecraft:smooth_stone")
LEAF = "minecraft:smooth_stone"
HONEY = PistonDoor3.HONEY
AIR = "minecraft:air"

#: The rule's and the twin's case ids (``PistonDoor3.cases``).
RULE, TWIN = "piston_door_3x3", "piston_door_3x3_twin"

#: The digest of the one scenario, ``toggle``, as it is settled: the shut
#: ``Expect`` at ``(-2, 1, 0)`` asking ``extended`` alone. Every verdict
#: of the door and its twin is pinned to it.
SCENARIO_DIGEST = ("e31eb95398048dd48fac76d86e0a2666"
                   "1f119973fb242aad566e58f793d46e74")

#: The twin's first failure in every copy: the scenario's step, its local
#: cell, and what stood there.
TWIN_FIRST = ("expect #26", (0, 1, 0), HONEY)

#: The ``failed`` line the shipped table gives each of the twin's verdicts
#: (``scenario.failed_text``). It holds while the shut ``Expect`` at
#: ``(-2, 1, 0)`` names no block: the twin passes ``closed`` and fails
#: after ``opened``, on the honey or the center leaf left in the doorway,
#: and a wording that named a block there would move this text with the
#: digest above.
TWIN_FAILED = ("toggle: expect #26 at (0, 1, 0) asked minecraft:air, "
               "found minecraft:honey_block at tick 49")

#: The arithmetic, which the door and its twin alike measure.
MEASURES = {"closed": 13, "opened": 14}


def steps() -> tuple:
    return DOOR3.scenarios()[0].steps


def index_of(kind, name: str | None = None, nth: int = 0) -> int:
    """The index of the ``nth`` step of ``kind`` (named ``name``, if
    given)."""
    found = [i for i, step in enumerate(steps()) if isinstance(step, kind)
             and (name is None or getattr(step, "name", None) == name)]
    return found[nth]


def shut_span() -> range:
    """The steps the shut door answers: after ``closed``, before the
    second lever."""
    return range(index_of(Still, "closed") + 1, index_of(Use, nth=1))


def holds(state, step: Expect) -> bool:
    if step.block is not None and state.name != step.block:
        return False
    return all(state.properties.get(key) == value
               for key, value in dict(step.props or {}).items())


class Door3ScenarioTests(unittest.TestCase):
    """The scenario the 3x3 door's verdicts are pinned to, from the code
    alone: where its twin must pass, and where it must first fail."""

    def test_the_one_scenario_is_the_settled_toggle(self):
        scenarios = DOOR3.scenarios()
        self.assertEqual([s.name for s in scenarios], ["toggle"])
        self.assertEqual(scenarios[0].digest(), SCENARIO_DIGEST)

    def test_the_carrier_is_asked_extended_and_never_its_block(self):
        """The shut ``Expect`` at ``(-2, 1, 0)`` asks ``extended=true``
        alone, and no shut ``Expect`` names a block at a cell where the
        door and its twin are built otherwise -- the front piston's home,
        and the cell it stands on shut -- so the twin cannot fail at
        ``closed`` on a block's name."""
        self.assertEqual(PistonDoor3.CARRIER, (-2, 1, 0))
        made, twin = DOOR3.circuit(), DOOR3.twin()
        differ = {cell for cell in made.blocks
                  if made.blocks[cell] != twin.blocks.get(cell)}
        front = PistonDoor3.PISTONS["front"]
        self.assertEqual(differ, {front})
        self.assertEqual((made.blocks[front].name, twin.blocks[front].name),
                         ("minecraft:sticky_piston", "minecraft:piston"))
        carrier = [steps()[i] for i in shut_span() if steps()[i].at == PistonDoor3.CARRIER]
        self.assertEqual(len(carrier), 1)
        self.assertIsNone(carrier[0].block)
        self.assertEqual(dict(carrier[0].props), {"extended": "true"})
        for i in shut_span():
            step = steps()[i]
            with self.subTest(step=i):
                self.assertIsInstance(step, Expect)
                if step.block is not None:
                    self.assertIn(step.at, PistonDoor3.DOORWAY)

    def test_every_shut_expect_holds_of_the_twin_as_of_the_door(self):
        """Laid by the rule's own shut pose (``PistonDoor3.shut``), in
        every frame, every shut ``Expect`` holds of the twin as it does of
        the door: whatever fails the twin, it is not ``closed``."""
        for facing, mirrored in FRAMES:
            frame = Frame((0, 0, 0), facing, mirrored=mirrored)
            for name, made in ((RULE, DOOR3.circuit()), (TWIN, DOOR3.twin())):
                placed = made.turned(frame)
                cells = placed.world_cells()
                shut = DOOR3.shut(placed)
                for i in shut_span():
                    step = steps()[i]
                    cell = placed.world_cell(step.at)
                    state = shut.get(cell, cells.get(cell))
                    with self.subTest(frame=(facing, mirrored), case=name, step=i):
                        self.assertIsNotNone(state)
                        self.assertTrue(holds(state, step), f"{state} for {step!r}")

    def test_the_twin_is_built_to_fail_first_at_expect_26(self):
        """After ``opened`` the scenario asks the doorway empty, low west
        cell first; the twin leaves the honey in the west middle cell,
        ``(0, 1, 0)``, and the center leaf beside it, and nothing in the
        low west cell, so its first failure is the second ``Expect`` after
        ``opened``, ``#26``, finding the honey, and the one before it holds
        of both."""
        opened = index_of(Still, "opened")
        first, second = steps()[opened + 1], steps()[opened + 2]
        self.assertEqual((opened + 1, first.at, first.block), (25, (0, 0, 0), AIR))
        self.assertEqual((opened + 2, second.at, second.block),
                         (26, PistonDoor3.CARRIED, AIR))
        self.assertEqual(f"expect #{opened + 2}", TWIN_FIRST[0])
        self.assertEqual(PistonDoor3.CARRIED, TWIN_FIRST[1])
        self.assertGreater(opened + 2, max(shut_span()) + 1)

    def test_what_the_twin_leaves_in_the_doorway_is_asked_only_after_opened(self):
        """The two cells the twin leaves filled -- the honey's at
        ``(0, 1, 0)`` and the center leaf's at ``(1, 1, 0)`` -- are asked
        empty only by ``Expect`` steps after ``opened``, and nothing at the
        honey's home is asked a block before then: the twin passes
        ``closed`` and its failure falls among the opened step's
        ``Expect`` steps."""
        opened = index_of(Still, "opened")
        left = {PistonDoor3.CARRIED, PistonDoor3.SHUT["center"]}
        self.assertEqual(left, {(0, 1, 0), (1, 1, 0)})
        asked_empty = [i for i, step in enumerate(steps())
                       if isinstance(step, Expect) and step.at in left
                       and step.block == AIR]
        self.assertEqual(len(asked_empty), 2)
        self.assertTrue(all(i > opened for i in asked_empty), asked_empty)
        named_early = [i for i, step in enumerate(steps()[:opened])
                       if isinstance(step, Expect) and step.at == PistonDoor3.CARRIER
                       and step.block is not None]
        self.assertEqual(named_early, [])


@functools.lru_cache(maxsize=None)
def door3_records() -> tuple:
    return sc.read_cases(DOORS3)


class Door3RuleRecordTests(unittest.TestCase):
    """PistonDoor3 at family ``doors3``: its shipped verdicts, and what
    ``doors3.json`` keeps of the game's runs, in all eight frames."""

    def test_the_shipped_table_names_the_3x3_door_at_doors3_at_26_4(self):
        """Every case the door's catalog sample compiles, in each of the
        eight frames, finds by its pin and frame the shipped verdict of
        ``piston_door_3x3`` and family ``doors3`` -- never ``doors``, the
        2x2's -- its turned layout placed and its one scenario, a pass,
        positional at every class and sixteen seamed residues, two launches
        of five repeats, run in 26.4 at DataVersion 5136. (``PinTests``
        chooses the 2x2 door by its exact rule names, which this door's
        share as a prefix.)"""
        found = 0
        for key, case in sorted(compiled_cases().items()):
            if case.rule != RULE:
                continue
            with self.subTest(frame=(case.facing, case.mirrored)):
                verdict = sc.verdict_for(case.pin, case.facing, case.mirrored)
                self.assertIsNotNone(verdict, sc.pin_message(case))
                self.assertEqual(
                    (verdict.rule, verdict.family, verdict.placed, verdict.scenarios,
                     verdict.scenario_digests, verdict.outcome, verdict.positional,
                     verdict.classes, len(verdict.seams), verdict.launches,
                     verdict.repeats, verdict.game, verdict.data_version),
                    (RULE, "doors3", case.placed, ("toggle",), (SCENARIO_DIGEST,),
                     "pass", True, proven.ALL_CLASSES, pm.SEAMS, pm.LAUNCHES,
                     pm.REPEATS, GAME, DATA_VERSION),
                    sc.pin_message(case))
                found += 1
        self.assertEqual(found, len(FRAMES))

    def test_the_door_holds_in_every_copy_closed_13_and_opened_14(self):
        """Each of the door's eight records held in every copy, one trace a
        frame, its wake changing nothing, shut 13 ticks after the first
        lever and open 14 after the second; its scenario holds no pose, so
        the record keeps no travels for gate 8 to replay."""
        self.assertEqual(DOOR3.scenarios()[0].poses(), ())
        found = [record for record in door3_records() if record.rule == RULE]
        self.assertEqual(sorted((r.facing, r.mirrored) for r in found), sorted(FRAMES))
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                self.assertEqual((record.scenario_name, record.scenario, record.game,
                                  record.pin, record.copies),
                                 ("toggle", SCENARIO_DIGEST, GAME,
                                  DOOR3.circuit().layout_digest(), POSITIONAL_COPIES))
                self.assertEqual((record.verdict, record.held, record.deterministic,
                                  record.wake_changes),
                                 ("pass", POSITIONAL_COPIES, True, 0))
                self.assertEqual(record.measures, MEASURES)
                self.assertIsNone(record.travels)
        for record in raw("doors3"):
            with self.subTest(case=record["rule"], frame=(record["facing"],
                                                          record["mirrored"])):
                self.assertNotIn("travels", record)
                if record["rule"] == RULE:
                    self.assertEqual(len(judged("doors3", record).digests), 1)


class Door3TwinRecordTests(unittest.TestCase):
    """PistonDoor3's twin as ``doors3.json`` keeps what the game did with
    it in all eight frames."""

    def twins(self) -> list:
        found = [record for record in door3_records() if record.rule == TWIN]
        self.assertEqual(sorted((r.facing, r.mirrored) for r in found), sorted(FRAMES))
        return found

    def test_the_twin_fails_in_every_frame_after_closed_13_and_opened_14(self):
        for record in self.twins():
            with self.subTest(frame=(record.facing, record.mirrored)):
                self.assertEqual((record.scenario_name, record.scenario, record.game,
                                  record.pin),
                                 ("toggle", SCENARIO_DIGEST, GAME,
                                  DOOR3.twin().layout_digest()))
                self.assertEqual((record.verdict, record.held, record.deterministic,
                                  record.wake_changes),
                                 ("fail", 0, True, 0))
                self.assertEqual(record.measures, MEASURES)

    def test_every_copy_first_fails_at_expect_26_finding_the_honey(self):
        """Every trace of the twin, judged again, first fails at ``#26``
        on ``(0, 1, 0)`` finding the honey, and no copy fails at any step
        up to the second lever: the twin shut as the door does."""
        early = {"the wake", "the use"} | {
            getattr(step, "name", None) or f"{pm._op_word(step)} #{i}"
            for i, step in enumerate(steps()[:index_of(Use, nth=1) + 1])}
        for record in self.twins():
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = vendored_judgment("doors3", TWIN, record.facing, record.mirrored,
                                             "toggle").traced()
                self.assertTrue(judgment.outcomes)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    failure = outcome.failures[0]
                    self.assertEqual((failure.step, failure.cell, pm._twin_said(failure)),
                                     TWIN_FIRST)
                    self.assertEqual(
                        [f.step for f in outcome.failures if f.step in early], [])

    def test_the_shipped_verdicts_say_where_the_twin_failed(self):
        pin = DOOR3.twin().layout_digest()
        for facing, mirrored in FRAMES:
            with self.subTest(frame=(facing, mirrored)):
                verdict = sc.verdict_for(pin, facing, mirrored)
                self.assertIsNotNone(verdict)
                self.assertEqual((verdict.rule, verdict.family, verdict.outcome,
                                  verdict.scenarios, verdict.scenario_digests,
                                  verdict.game, verdict.failed),
                                 (TWIN, "doors3", "fail", ("toggle",),
                                  (SCENARIO_DIGEST,), GAME, TWIN_FAILED))


#: CombinationLock as the design's sample builds it (DESIGN.md 4.4): casing
#: stone, at (0, 0).
LOCK = CombinationLock(casing="minecraft:stone")


class LockTests(unittest.TestCase):
    """CombinationLock at its seventeen pairs and its twin, as
    ``locks.json`` keeps what the game did with them in all eight frames."""

    def test_the_seventeen_pairs_are_three_that_open_and_every_adjacent_pair(self):
        """The pairs the lock is proven at are equal at 0, 3 and 7 -- asked
        ``opens`` -- and every adjacent pair of the eight turns both ways --
        asked ``refuses`` -- seventeen in all, each a case of its own, with
        the twin at (0, 0) asked ``opens``: eighteen cases, every one
        recorded in eight frames."""
        adjacent = {(d, d + 1) for d in range(7)} | {(d + 1, d) for d in range(7)}
        self.assertEqual(len(CombinationLock.PAIRS), 17)
        self.assertEqual(set(CombinationLock.PAIRS), {(0, 0), (3, 3), (7, 7)} | adjacent)
        named = {}
        for record in raw("locks"):
            named.setdefault(record["rule"], set()).add(record["scenario_name"])
        wanted = {f"combination_lock_d{d}_k{k}": {"opens" if d == k else "refuses"}
                  for d, k in CombinationLock.PAIRS}
        wanted["combination_lock_twin"] = {"opens"}
        self.assertEqual(named, wanted)

    def test_each_pair_lights_its_lamp_exactly_where_dial_and_key_agree(self):
        """Every pair's record in every frame held in all ten copies, one a
        launch's execution, its wake changing nothing, its one trace
        finding the lamp and the torch lit 30 ticks on where the dial and
        the key agree and dark where they do not; and the comparators'
        stored outputs, at rest and again 30 ticks on, each the rule's own
        arithmetic (``CombinationLock.outputs``): the readers and relays at
        ``a`` or ``b``, the subtracting two at their differences."""
        for dial, key in CombinationLock.PAIRS:
            lock = CombinationLock(dial, key, casing="minecraft:stone")
            lit = "true" if dial == key else "false"
            for record in records_of(f"combination_lock_d{dial}_k{key}"):
                with self.subTest(pair=(dial, key), frame=(record["facing"],
                                                           record["mirrored"])):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["runs"]["copies"],
                         record["wake_changes"], record["positional"], record["played"],
                         record["build_changes"]),
                        ("pass", ONE_A_RUN, ONE_A_RUN, 0, False, {}, {}))
                    case = compiled_of(record)
                    trace = first_trace("locks", record)
                    found = {}
                    for _, op, payload in trace["events"]:
                        if op == "record":
                            state = BlockState.parse(payload["state"])
                            found[pm.local_cell(case, tuple(payload["at"]))] = (
                                state.name, state.properties["lit"])
                    self.assertEqual(found, {
                        CombinationLock.LAMP: ("minecraft:redstone_lamp", lit),
                        CombinationLock.TORCH: ("minecraft:redstone_torch", lit)})
                    self.assertEqual(len(trace["snapshots"]), 2)
                    for name, snapshot in trace["snapshots"].items():
                        self.assertEqual(outputs_of(case, snapshot), dict(lock.outputs),
                                         name)

    def test_the_twin_fails_opens_in_every_copy_its_lamp_dark(self):
        """Every copy of the twin, its last relay of ``a`` turned round,
        first fails at the first ``Expect`` of ``opens`` -- ``#3``, the
        lamp asked lit -- finding it dark, in all eight frames; it woke
        still, every stored output the twin's own -- the turned relay at 0
        and the south subtracting comparator at ``b`` -- as the game works
        them out."""
        twin = LOCK.twin()
        declared = {cell: contents.output for cell, contents
                    in twin.block_entities.items()}
        self.assertEqual(declared[CombinationLock.TWIN_RELAY], 0)
        for record in records_of("combination_lock_twin"):
            with self.subTest(frame=(record["facing"], record["mirrored"])):
                self.assertEqual(
                    (record["verdict"], record["held"], record["runs"]["copies"],
                     record["wake_changes"], record["pin"]),
                    ("fail", 0, ONE_A_RUN, 0, twin.layout_digest()))
                case = compiled_of(record)
                for name, snapshot in first_trace("locks", record)["snapshots"].items():
                    self.assertEqual(outputs_of(case, snapshot), declared, name)
                for outcome in judged("locks", record).outcomes:
                    self.assertFalse(outcome.held)
                    failure = outcome.failures[0]
                    self.assertEqual((failure.step, failure.cell),
                                     ("expect #3", CombinationLock.LAMP))
                found = BlockState.parse(record["failures"][0]["observed"])
                self.assertEqual((found.name, found.properties["lit"]),
                                 ("minecraft:redstone_lamp", "false"))


#: The two sweeps that ask of the note block, last before the rails', which
#: ``NEW_SWEEPS`` named until ``python tools/probe_redstone.py --version
#: 26.4`` vendored them, and which the tests hold in both states, patched.
NOTE_SWEEPS = ("note_update", "note_settle")
#: The three that ask of the rails, after the note block's, which the later
#: track's group 10 added: the code as it stood before them is every sweep
#: but these, and this group's pins are held to it.
RAIL_SWEEPS = ("rail_update", "rail_settle", "rail_turn")
#: The one that asks of the TNT, after the rails', twenty-third and last,
#: which the later track's group 11 added: the code as it stood before it
#: is every sweep but this one.
TNT_SWEEPS = ("tnt_update",)
#: The lectern's and the bulb's three, just before them.
GROUP5_SWEEPS = ("lectern_analog", "lectern_settle", "bulb_update")


class SweepTests(unittest.TestCase):
    """The committed signal-model fixture, holding every sweep."""

    def test_the_committed_fixture_holds_every_sweep_but_the_note_sweeps_it_lacks(self):
        """``fixtures/redstone.json`` holds the seventeen sweeps vendored
        before the note block's, in the code's order, each with cases --
        the two that ask of the trapdoor, ``trapdoor_update`` and
        ``trapdoor_settle``, vendored by ``python tools/probe_redstone.py
        --version 26.3`` on 2026-11-30, among them, and the lectern's and
        the bulb's three after them. The code names nineteen, the note
        block's two last, which ``NEW_SWEEPS`` named until the run that
        vendored them and not after: held in both states, so the probe's
        gate 4 lets no other sweep be new, and ``expected_sweeps`` of nothing
        is every sweep less those two, or every one.
        Since the later track's group 10, the code names twenty-two, the
        rails' three after the note block's, and the live ``NEW_SWEEPS``
        names those three until the run that vendors them and nothing after:
        the fixture holds them too, and this pin sets them aside. The note
        sweeps' two states are held under ``SWEEPS`` and ``NEW_SWEEPS``
        patched to the code before the rails: naming the note block's two,
        or empty.
        Since the later track's group 11, the code names twenty-three, the
        TNT's one, ``tnt_update``, after the rails', and the live
        ``NEW_SWEEPS`` names it until the run that vendors it and nothing
        after: this pin sets it aside too, and holds its two states,
        ``NEW_SWEEPS`` patched to name it or to be empty."""
        # The rails' three came after the note block's, the later track's
        # group 10's, named new until the run that vendored them and not
        # after; the sweeps this pin holds are the code's before them.
        # The TNT's one came after them, the later track's group 11's,
        # twenty-third and last, named new until the run that vendors it and
        # not after; the rails' three are last of the code before it.
        self.assertEqual(redstone_cases.SWEEPS[-len(TNT_SWEEPS):], TNT_SWEEPS)
        self.assertIn(redstone_cases.NEW_SWEEPS, (TNT_SWEEPS, ()))
        code = redstone_cases.SWEEPS[:-len(TNT_SWEEPS)]
        self.assertEqual(len(code), 22)
        self.assertEqual(code[-len(RAIL_SWEEPS):], RAIL_SWEEPS)
        sweeps = code[:-len(RAIL_SWEEPS)]
        self.assertEqual(len(sweeps), 19)
        self.assertEqual(sweeps[12:14], ("trapdoor_update", "trapdoor_settle"))
        self.assertEqual(sweeps[-5:-2], GROUP5_SWEEPS)
        self.assertEqual(sweeps[-2:], NOTE_SWEEPS)
        with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
            document = json.load(handle)
        every = tuple(document["sweeps"])
        counted = {name: 0 for name in every}
        for case in document["cases"]:
            counted[case["sweep"]] += 1
        self.assertEqual([name for name, count in counted.items() if not count], [])
        # The fixture as it stands against ``NEW_SWEEPS`` as it stands,
        # unpatched: every sweep it holds is one it is expected to hold.
        self.assertEqual(redstone_cases.expected_sweeps(every), every)
        # Both states of the TNT's sweep, ``NEW_SWEEPS`` patched: naming it,
        # the fixture without it is what it is expected to hold; emptied, the
        # fixture the run that vendors it writes -- with it added, last -- is
        # every sweep.
        before = tuple(name for name in every if name not in TNT_SWEEPS)
        self.assertEqual(before, code)
        self.assertEqual(before + TNT_SWEEPS, redstone_cases.SWEEPS)
        for new, fixture in ((TNT_SWEEPS, before), ((), before + TNT_SWEEPS)):
            with self.subTest(tnt=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                self.assertEqual(redstone_cases.expected_sweeps(fixture), fixture)
                self.assertEqual(redstone_cases.expected_sweeps(()),
                                 tuple(name for name in redstone_cases.SWEEPS
                                       if name not in new))
        held = tuple(name for name in before if name not in RAIL_SWEEPS)
        self.assertEqual(held[:17], sweeps[:17])
        # Both states of the note sweeps, under ``SWEEPS`` and ``NEW_SWEEPS``
        # patched to the code before the rails: naming the note block's two,
        # the fixture without them is what it is expected to hold; emptied,
        # the fixture the run that vendored them wrote -- with the two
        # added, last -- is every sweep.
        vendored = held + tuple(name for name in NOTE_SWEEPS if name not in held)
        self.assertEqual(vendored, sweeps)
        for new, fixture in ((NOTE_SWEEPS, held), ((), vendored)):
            with self.subTest(new=new), \
                    mock.patch.object(redstone_cases, "SWEEPS", sweeps), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                self.assertEqual(redstone_cases.expected_sweeps(fixture), fixture)
                self.assertEqual(redstone_cases.expected_sweeps(()),
                                 tuple(name for name in sweeps if name not in new))


if __name__ == "__main__":
    unittest.main()
