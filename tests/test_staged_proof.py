"""Staged proof: a stage declared by a rule's ``stages()``, planned one copy
an execution, vendored with ``"stage": true``, held by gate 11, composed
into ``proven.STAGED`` and read by ``proof_of`` as ``run, staged``.

A stage is a scenario its rule declares, never one derived from its steps
(DESIGN, group 14, G4). ``StandInTests`` hold ``scenario.unmet_stand_ins``,
what a stage's stimuli are matched by: a ``Put`` by its cell and item, a
``Place`` by its cell and state, the others by cell, count and slot left
out. ``CompileTests`` hold ``compile_circuit_cases(..., stages=)`` and
``catalog_cases`` to marking exactly the declared scenarios of the cases
that must pass, and refusing a stage that names no scenario. ``FaultTests``
hold ``stage_faults``, the probe's refusals before any launch, each by
name, over cases of the lamp switch compiled here. ``PlanTests`` hold the
planner: a stage stands one copy an execution at ten interior classes over
two launches, through ``plan_staged`` and never ``plan_sweep``, beside the
signal case's 272. ``RecordTests`` compose a stage and its signal case into
a family fixture and ``proven.py`` and read both back: the record's
``stage`` key, ``fixture_verdicts`` taking its classes and seams from the
signal case alone, and ``STAGED``. ``Gate11Tests`` hold gate 11 over hand
judgments, ``ProofTests`` ``proof_of``'s ``staged=`` and its words, and
``BenchFileTests`` ``read_local_verdicts`` refusing a stage.

No test starts the game: every judgment is built from outcomes written
here, and every case compiled from a rule's own circuit.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import probe_machines as pm  # noqa: E402

from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import LampSwitch, _on_off  # noqa: E402
from heaton_voxel.craft.build.machines.itemways import HopperRun  # noqa: E402
from heaton_voxel.craft.build.machines.proof import Proof, proof_of  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, Place, Press, Pulse, Put, Scenario, Snapshot, Spawn, Stand, Use,
    Wait, Wake)
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.test_scenario import (  # noqa: E402
    PIN, digest_of, fixture_case, local_fixture, refusal, written)

SOUTH = (("south", False),)
HEN = '{id:"minecraft:chicken",PersistenceRequired:1b}'
LEVER = LampSwitch.LEVER
GAME = proven.GAME_VERSION


def hens(*, use=LEVER, spawn=True, stand=False, name="hens") -> Scenario:
    """A stage of the lamp switch: the opening, a use and a hen."""
    steps = [Stand((1, 1, 1))] if stand else []
    steps += [Snapshot("rest"), Wake(), Use(use)]
    if spawn:
        steps.append(Spawn("hen", (1, 1, 1), HEN))
    steps.append(Wait(5))
    return Scenario(name, tuple(steps))


def lamp_cases(scenarios, stages=None, *, frames=SOUTH, expect="pass") -> tuple:
    """The lamp switch's cases of ``scenarios`` at ``frames``."""
    circuit = LampSwitch(casing="minecraft:stone").circuit()
    return pm.compile_circuit_cases("staged_lamp", "amenities", circuit, scenarios,
                                    expect=expect, frames=frames, stages=stages)


def outcome(trace="a", held=True) -> pm.Outcome:
    return pm.Outcome(trace=digest_of(trace), held=held, failures=(), measures={},
                      wake_changes=0, played=frozenset(), build_changes=frozenset())


def judged(case, plans, traces=("a",), held=True) -> pm.Judgment:
    """A judgment of ``case`` over every copy ``plans`` stood of it, each
    holding (or not) and leaving the traces ``traces`` in turn."""
    observed = []
    for launch, (_, plan) in enumerate(plans, 1):
        planned = plan["cases"][case.id]
        for repeat, copies in enumerate(planned.runs, 1):
            for index, copy in enumerate(copies):
                observed.append(pm.Observed(
                    launch, repeat, copy.label, tuple(copy.reference),
                    outcome(traces[index % len(traces)], held)))
    found = {digest_of(t): {"events": [], "samples": {}, "snapshots": {}}
             for t in traces}
    return pm.verdict_of(case, observed, found)


def two_launches(cases) -> list:
    return [pm.plan_launch(cases, launch, repeats=5, reach="none")
            for launch in (1, 2)]


HEADER = {"game": GAME, "data_version": proven.DATA_VERSION,
          "features": sorted(proven.FEATURES), "disabled": sorted(proven.DISABLED),
          "bench": proven.BENCH, "protocol": 2}


class StandInTests(unittest.TestCase):
    """``unmet_stand_ins``: each declared stand-in and each stimulus of the
    stage's own, held to the signal scenarios' steps by its key."""

    def test_a_put_is_met_by_its_cell_and_item_whatever_its_count_and_slot(self):
        signal = Scenario("fires", (Put((1, 1, 1), "minecraft:egg", 16),))
        stage = Scenario("lays", (Put((1, 1, 1), "minecraft:egg", 16, slot=8),))
        self.assertEqual(sc.unmet_stand_ins(
            stage, (Put((1, 1, 1), "minecraft:egg", 1),), (signal,)), ())
        self.assertEqual(sc.unmet_stand_ins(
            stage, (Put((1, 1, 1), "minecraft:iron_ingot", 1),), (signal,)),
            ("a Put of minecraft:iron_ingot at (1, 1, 1)",))
        self.assertEqual(sc.unmet_stand_ins(
            stage, (Put((2, 1, 1), "minecraft:egg"),), (signal,)),
            ("a Put of minecraft:egg at (2, 1, 1)",))

    def test_a_place_is_met_by_its_cell_and_state(self):
        signal = Scenario("fires", (Place((0, 1, 0), "minecraft:dirt"),
                                    Place((0, 1, 0), "minecraft:grass_block[snowy=false]")))
        self.assertEqual(sc.unmet_stand_ins(
            Scenario("grazes", (Wait(1),)), (Place((0, 1, 0), "minecraft:dirt"),
                                     Place((0, 1, 0), "minecraft:grass_block[snowy=false]")),
            (signal,)), ())
        self.assertEqual(sc.unmet_stand_ins(
            Scenario("shears", (Place((0, 1, 0), "minecraft:stone"),)), (), (signal,)),
            ("a Place of minecraft:stone at (0, 1, 0)",))

    def test_a_place_is_met_by_its_state_whatever_defaults_it_spells_out(self):
        signal = Scenario("fires", (Place((0, 1, 0), "minecraft:grass_block"),
                                    Place((1, 1, 0), "minecraft:oak_stairs[half=top,facing=east]")))
        stage = Scenario("grazes", (Place((0, 1, 0), "minecraft:grass_block[snowy=false]"),
                                    Place((1, 1, 0), "minecraft:oak_stairs[facing=east,half=top]")))
        self.assertEqual(sc.unmet_stand_ins(stage, (), (signal,)), ())
        self.assertEqual(sc.unmet_stand_ins(
            Scenario("grazes", (Place((0, 1, 0), "minecraft:grass_block[snowy=true]"),)),
            (), (signal,)),
            ("a Place of minecraft:grass_block[snowy=true] at (0, 1, 0)",))

    def test_a_port_name_matches_only_the_same_name(self):
        signal = Scenario("s", (Use("lever"),))
        self.assertEqual(sc.unmet_stand_ins(Scenario("t", (Use("lever"),)), (), (signal,)), ())
        self.assertEqual(sc.unmet_stand_ins(Scenario("t", (Use((1, 0, 0)),)), (), (signal,)),
                         ("a Use at (1, 0, 0)",))

    def test_a_use_a_press_and_a_pulse_are_met_by_their_cell(self):
        signal = Scenario("s", (Use((1, 0, 0)), Press((2, 0, 0)), Pulse((3, 0, 0), 4)))
        for step in (Use((1, 0, 0)), Press((2, 0, 0)), Pulse((3, 0, 0), 9)):
            self.assertEqual(sc.unmet_stand_ins(Scenario("t", (step,)), (), (signal,)), ())
        self.assertEqual(sc.unmet_stand_ins(Scenario("t", (Press((1, 0, 0)),)), (),
                                            (signal,)),
                         ("a Press at (1, 0, 0)",))

    def test_a_stand_in_that_is_no_stimulus_of_the_five_is_refused(self):
        refusal(self, lambda: sc.unmet_stand_ins(Scenario("t", (Wait(1),)), (Wait(3),), ()),
                "a stand-in is a Put, Place, Use, Press, Pulse")
        self.assertEqual(sc.STAGE_ONLY, (sc.Spawn, sc.Stand, sc.Raid, sc.Structure))


class CompileTests(unittest.TestCase):
    """``compile_circuit_cases(..., stages=)`` and ``catalog_cases``."""

    def test_a_declared_stage_is_marked_and_its_signal_case_is_not(self):
        signal, stage = lamp_cases((_on_off(), hens()), {"hens": (Use(LEVER),)})
        self.assertFalse(pm.is_stage(signal))
        self.assertTrue(pm.is_stage(stage))
        self.assertEqual(pm._STAGES[stage.id], (Use(LEVER),))
        self.assertEqual(stage.id, lamp_cases((_on_off(), hens()))[1].id)
        self.assertFalse(pm.is_stage(lamp_cases((_on_off(), hens()))[1]))

    def test_a_stage_that_is_no_scenario_and_a_stand_in_that_is_no_step_are_refused(self):
        refusal(self, lambda: lamp_cases((_on_off(),), {"hens": ()}),
                "declares the stage 'hens', which is no scenario of it")
        refusal(self, lambda: lamp_cases((_on_off(), hens()), {"hens": (Wait(2),)}),
                "the stage 'hens' stands for")
        refusal(self, lambda: lamp_cases((_on_off(), hens()), ["hens"]),
                "its stages are")

    def catalog(self, instance):
        entry = SimpleNamespace(rule="StagedLamp", family="amenities")
        fake = SimpleNamespace(RULES=(entry,), samples=lambda found: (instance,))
        with mock.patch.object(pm, "_module",
                               lambda name: fake if name == "catalog" else None):
            return pm.catalog_cases(data_version=proven.DATA_VERSION)

    def test_catalog_cases_reads_stages_off_each_sample_and_marks_no_twin(self):
        circuit = LampSwitch(casing="minecraft:stone").circuit()
        twin = LampSwitch(casing="minecraft:stone").twin()
        instance = SimpleNamespace(
            cases=lambda: (("lamp", circuit, (_on_off(), hens()), "pass"),
                           ("lamp_twin", twin, (_on_off(), hens()), "fail")),
            stages=lambda: {"hens": (Use(LEVER),)})
        cases = self.catalog(instance)
        self.assertEqual(len(cases), 32)
        marked = sorted({(c.rule, c.local.name) for c in cases if pm.is_stage(c)})
        self.assertEqual(marked, [("lamp", "hens")])
        self.assertEqual(sum(pm.is_stage(c) for c in cases), 8)

    def test_a_rule_with_no_stages_marks_nothing_and_a_missing_stage_is_refused(self):
        circuit = LampSwitch(casing="minecraft:stone").circuit()
        plain = SimpleNamespace(cases=lambda: (("lamp", circuit, (_on_off(),), "pass"),))
        self.assertFalse(any(pm.is_stage(c) for c in self.catalog(plain)))
        missing = SimpleNamespace(
            cases=lambda: (("lamp", circuit, (_on_off(),), "pass"),),
            stages=lambda: {"hens": ()})
        refusal(self, lambda: self.catalog(missing),
                "StagedLamp: its stages() declares hens, which is no scenario")


class FaultTests(unittest.TestCase):
    """``stage_faults``: what the probe refuses before any launch."""

    def test_a_declared_stage_met_by_its_signal_scenario_is_no_fault(self):
        self.assertEqual(pm.stage_faults(
            lamp_cases((_on_off(), hens()), {"hens": (Use(LEVER),)}, frames=FRAMES)), [])

    def test_an_undeclared_spawn_on_a_positional_layout_is_refused(self):
        faults = pm.stage_faults(lamp_cases((_on_off(), hens())))
        self.assertEqual(len(faults), 1)
        self.assertIn("staged_lamp (south) hens: a scenario of a layout holding dust or "
                      "a piston holds a Spawn", faults[0])
        self.assertIn("declares it no stage", faults[0])
        faults = pm.stage_faults(lamp_cases((_on_off(), hens(stand=True))))
        self.assertIn("holds a Spawn and Stand", faults[0])

    def test_a_missing_stand_in_is_refused_by_name(self):
        faults = pm.stage_faults(lamp_cases((_on_off(), hens()),
                                            {"hens": (Use((3, 0, 4)),)}))
        self.assertEqual(faults, [
            "staged_lamp (south) hens: the stage stands for a Use at (3, 0, 4), which "
            "no signal scenario of its layout at this frame holds, so nothing run at "
            "every class stands in for it"])
        own = pm.stage_faults(lamp_cases((_on_off(), hens(use=(3, 0, 4))),
                                         {"hens": ()}))
        self.assertEqual(len(own), 1)
        self.assertIn("a Use at (3, 0, 4)", own[0])

    def test_a_layout_whose_passing_cases_are_all_stages_is_refused(self):
        faults = pm.stage_faults(lamp_cases((hens(),), {"hens": ()}))
        self.assertIn("staged_lamp (south): every scenario of its layout at this frame "
                      "that must pass is a stage (hens)", faults[-1])

    def test_a_stage_that_plans_no_entities_is_refused(self):
        quiet = hens(spawn=False, name="quiet")
        self.assertFalse(quiet.entities)
        faults = pm.stage_faults(lamp_cases((_on_off(), quiet), {"quiet": ()}))
        self.assertEqual(len(faults), 1)
        self.assertIn("staged_lamp (south) quiet: its rule declares it a stage, and it "
                      "plans no entities", faults[0])

    def test_a_stage_of_a_layout_that_is_not_positional_is_refused(self):
        rule = HopperRun(casing="minecraft:stone")
        (name, circuit, scenarios, expect), = rule.cases()[:1]
        stage = Scenario("hens", (Snapshot("rest"), Wake(),
                                  Spawn("hen", (1, 1, 1), HEN), Wait(5)))
        cases = pm.compile_circuit_cases(name, "itemways", circuit,
                                         tuple(scenarios) + (stage,), expect=expect,
                                         frames=SOUTH, stages={"hens": ()})
        self.assertFalse(cases[0].positional)
        faults = pm.stage_faults(cases)
        self.assertEqual(len(faults), 1)
        self.assertIn("its rule declares it a stage, and its layout holds no dust or "
                      "piston", faults[0])

    def test_no_committed_kind_of_case_is_a_stage(self):
        cases = pm.self_tests(proven.DATA_VERSION)
        self.assertFalse(any(pm.is_stage(case) for case in cases))
        self.assertEqual(pm.stage_faults(cases), [])


class PlanTests(unittest.TestCase):
    """A stage stands one copy an execution at ten interior classes."""

    def test_a_stage_stands_one_copy_an_execution_at_ten_interior_classes(self):
        cases = lamp_cases((_on_off(), hens()), {"hens": (Use(LEVER),)})
        signal, stage = cases
        plans = two_launches(cases)
        classes = []
        for _, plan in plans:
            self.assertEqual([len(run) for run in plan["cases"][signal.id].runs],
                             [272] * 5)
            runs = plan["cases"][stage.id].runs
            self.assertEqual([len(run) for run in runs], [1] * 5)
            for run in runs:
                site = run[0].hash_class
                self.assertTrue(site.interior)
                classes.append(site.index)
        self.assertEqual(classes, [(37 * p + 11) % 256 for p in range(10)])
        self.assertEqual(len(set(classes)), 10)

    def test_plan_sweep_is_never_asked_of_a_stage_so_a_player_plans(self):
        cases = lamp_cases((_on_off(), hens(stand=True)), {"hens": (Use(LEVER),)})
        asked = []
        sweep = pm.plan_sweep

        def watched(case, *arguments, **keywords):
            asked.append(case.local.name)
            return sweep(case, *arguments, **keywords)

        with mock.patch.object(pm, "plan_sweep", watched):
            _, plan = pm.plan_launch(cases, 1, repeats=5, reach="none")
        self.assertEqual(asked, ["on_off"])
        self.assertEqual(plan["stood"], 5)
        refusal(self, lambda: pm.plan_sweep(cases[1], (0, 10, 0)),
                "a positional case's scenario stands a player")
        refusal(self, lambda: pm.plan_staged(cases[0], (0, 10, 0)), "is none")

    def test_a_stage_listed_first_leaves_the_signal_cases_their_seams(self):
        again = Scenario("on_off_again", _on_off().steps + (Wait(1),))
        geese = Scenario("geese", hens().steps + (Wait(1),))
        cases = lamp_cases((hens(), _on_off(), geese, again),
                           {"hens": (Use(LEVER),), "geese": (Use(LEVER),)})
        first, signal, second, later = cases
        self.assertEqual([pm.is_stage(c) for c in cases], [True, False, True, False])
        _, plan = pm.plan_launch(cases, 1, repeats=5, reach="none")
        seams = []
        for case in (signal, later):
            runs = plan["cases"][case.id].runs
            self.assertEqual([len(run) for run in runs], [272] * 5)
            found = {copy.hash_class.residue for run in runs for copy in run
                     if not copy.hash_class.interior}
            self.assertEqual(len(found), 16)
            seams.append(found)
        self.assertEqual(seams[0], seams[1])
        for case in (first, second):
            self.assertEqual([len(run) for run in plan["cases"][case.id].runs], [1] * 5)

    def test_a_residue_named_for_a_stage_is_refused(self):
        cases = lamp_cases((_on_off(), hens()), {"hens": ()})
        refusal(self, lambda: pm.plan_launch(cases, 1, repeats=5, reach="none",
                                             residues={cases[1].id: (100,)}),
                "the stage hens stands at interior classes alone")


class RecordTests(unittest.TestCase):
    """A stage and its signal case composed and read back."""

    @classmethod
    def setUpClass(cls):
        cases = lamp_cases((_on_off(), hens()), {"hens": (Use(LEVER),)})
        plans = two_launches(cases)
        cls.cases = cases
        cls.judgments = [judged(case, plans) for case in cases]
        cls.text = pm.compose_family("amenities", HEADER, cls.judgments)
        cls.data = json.loads(cls.text)

    def test_a_stage_record_says_stage_and_a_signal_record_names_no_stage(self):
        signal, stage = (pm.case_record(j) for j in self.judgments)
        self.assertNotIn("stage", signal)
        self.assertIs(stage["stage"], True)
        self.assertEqual(stage["classes"],
                         sorted((37 * p + 11) % 256 for p in range(10)))
        self.assertEqual(stage["seams"], [])
        self.assertEqual(signal["classes"], "all")
        self.assertEqual(len(signal["seams"]), 16)
        self.assertEqual([(r.scenario_name, r.verdict)
                          for r in sc.fixture_cases(self.data)],
                         [("hens", "pass"), ("on_off", "pass")])
        self.assertEqual([(r["scenario_name"], r.get("stage"))
                          for r in self.data["cases"]],
                         [("hens", True), ("on_off", None)])

    def test_fixture_verdicts_takes_classes_and_seams_from_the_signal_case_alone(self):
        verdict, = sc.fixture_verdicts(self.data)[self.cases[0].pin]
        self.assertEqual(verdict.classes, proven.ALL_CLASSES)
        self.assertEqual(len(verdict.seams), 16)
        self.assertEqual(verdict.scenarios, ("hens", "on_off"))
        self.assertEqual(verdict.outcome, "pass")
        unmarked = json.loads(self.text)
        for case in unmarked["cases"]:
            case.pop("stage", None)
        verdict, = sc.fixture_verdicts(unmarked)[self.cases[0].pin]
        self.assertEqual(len(verdict.classes), 10)
        self.assertEqual(verdict.seams, frozenset())

    def test_a_hand_fixture_aggregates_its_signal_cases_alone(self):
        data = {"format": 1, "family": "bench", "game": GAME,
                "data_version": proven.DATA_VERSION, "features": [], "disabled": [],
                "bench": digest_of("bench"), "protocol": 2,
                "cases": [fixture_case(),
                          fixture_case(scenario_name="hens", scenario=digest_of("hens"),
                                       classes=[11, 48, 85], seams=[], stage=True,
                                       trace=None, deterministic=False,
                                       runs={"launches": 2, "repeats": 5, "copies": 10},
                                       held=10),
                          fixture_case(scenario_name="geese", scenario=digest_of("geese"),
                                       classes=[11, 48, 85], seams=[], stage=True,
                                       trace=None, deterministic=False,
                                       runs={"launches": 2, "repeats": 5, "copies": 10},
                                       held=10)],
                "traces": {}}
        verdict, = sc.fixture_verdicts(data)[PIN]
        self.assertEqual((verdict.classes, verdict.seams),
                         (proven.ALL_CLASSES, frozenset({17, 40000})))
        self.assertEqual(verdict.scenarios, ("geese", "hens", "toggle"))
        # The stage names sorted, whatever order the records come in.
        self.assertEqual(pm.staged_table({"bench": data}),
                         {PIN: (("south", False, ("geese", "hens")),)})
        alone = dict(data, cases=data["cases"][1:])
        refusal(self, lambda: sc.fixture_verdicts(alone),
                "every case of 'bench.lamp_line' at facing south is a stage")
        for bad, words in ((False, "stage is written true, or left out"),
                           ("yes", "stage is written true, or left out")):
            wrong = json.loads(json.dumps(data))
            wrong["cases"][1]["stage"] = bad
            refusal(self, lambda wrong=wrong: sc.fixture_verdicts(wrong), words)
        flat = json.loads(json.dumps(data))
        for case in flat["cases"]:
            case["positional"] = False
        refusal(self, lambda: sc.fixture_verdicts(flat),
                "the case is a stage, and its layout is not positional")

    def test_staged_table_sorts_its_stage_names_and_orders_its_frames(self):
        names = ("wolves", "sheep", "pigs", "hens", "geese", "cows", "bees")
        records = [{"pin": PIN, "facing": facing, "mirrored": mirrored,
                    "scenario_name": name, "stage": True}
                   for facing, mirrored in reversed(FRAMES[:2]) for name in names]
        records.append({"pin": PIN, "facing": "south", "mirrored": False,
                        "scenario_name": "toggle"})
        expected = tuple(sorted(names))
        self.assertEqual(pm.staged_table({"bench": {"cases": records}}),
                         {PIN: tuple((facing, mirrored, expected)
                                     for facing, mirrored in FRAMES[:2])})

    def test_staged_is_composed_into_proven_py_and_read_back(self):
        families = {"amenities": self.data}
        pin = self.cases[0].pin
        self.assertEqual(pm.staged_table(families), {pin: (("south", False, ("hens",)),)})
        text = pm.compose_proven(families, HEADER)
        self.assertIn("STAGED: dict = {", text)
        self.assertEqual(pm.readback_faults(text, families), [])
        module = pm._composed(text)
        self.assertEqual(module.STAGED, {pin: (("south", False, ("hens",)),)})
        self.assertEqual(module.Verdict._fields, proven.Verdict._fields)
        wrong = text.replace('("hens",)', '("hens", "other")')
        self.assertIn("the composed proven.py's STAGED is not the fixtures' stages",
                      pm.readback_faults(wrong, families))
        bare = text[:text.index("\n#: Every turn and hand at which")] + "\n"
        self.assertIn("the composed proven.py defines no STAGED table, and the "
                      "fixtures' records mark stages", pm.readback_faults(bare, families))

    def test_fixtures_with_no_stage_compose_no_staged_table(self):
        plain = json.loads(self.text)
        plain["cases"] = [c for c in plain["cases"] if not c.get("stage")]
        self.assertEqual(pm.staged_table({"amenities": plain}), {})
        text = pm.compose_proven({"amenities": plain}, HEADER)
        self.assertNotIn("STAGED", text)
        self.assertEqual(pm.readback_faults(text, {"amenities": plain}), [])


class Gate11Tests(unittest.TestCase):
    """Gate 11 over hand judgments."""

    @classmethod
    def setUpClass(cls):
        cls.cases = lamp_cases((_on_off(), hens()), {"hens": (Use(LEVER),)})
        cls.plans = two_launches(cls.cases)

    def test_a_passing_stage_beside_one_trace_holds(self):
        judgments = [judged(case, self.plans) for case in self.cases]
        self.assertEqual(pm.gate11_faults(judgments), ([], 1, 1))
        self.assertEqual(pm.gate11_line(1, 1), "gate 11: 1 staged frames, 1 stages")

    def test_a_failing_stage_is_a_fault(self):
        judgments = [judged(self.cases[0], self.plans),
                     judged(self.cases[1], self.plans, held=False)]
        faults, frames, stages = pm.gate11_faults(judgments)
        self.assertEqual((frames, stages), (1, 1))
        self.assertEqual(faults, [
            "gate 11: staged_lamp (south) hens, a stage, came out 'fail', and a "
            "staged frame is vendored only where every stage of it passed"])

    def test_a_signal_case_that_split_into_traces_is_a_fault(self):
        # A signal case the probe judges on its assertions alone may pass
        # with its copies split into traces; the lamp switch's own varies.
        split = judged(self.cases[0], self.plans, traces=("a", "b"))
        self.assertEqual(split.verdict, "varies")
        self.assertIn("came out 'varies'", pm.gate11_faults(
            [split, judged(self.cases[1], self.plans)])[0][0])
        passed = split._replace(verdict="pass")
        self.assertFalse(passed.deterministic)
        faults, _, _ = pm.gate11_faults([passed, judged(self.cases[1], self.plans)])
        self.assertEqual(len(faults), 1)
        self.assertIn("staged_lamp (south) on_off, a signal scenario of a staged frame",
                      faults[0])
        self.assertIn("passed leaving 2 traces, and a stage stands beside one", faults[0])
        failed = [judged(self.cases[0], self.plans, held=False),
                  judged(self.cases[1], self.plans)]
        self.assertIn("came out 'fail', and its stages stand on its pass",
                      pm.gate11_faults(failed)[0][0])

    def test_no_stage_holds_nothing(self):
        plain = lamp_cases((_on_off(),))
        judgments = [judged(case, two_launches(plain)) for case in plain]
        self.assertEqual(pm.gate11_faults(judgments), ([], 0, 0))


DIGEST = "a3f9c0e1d2b4" + "0" * 52
PLACED = "b" * 64
SIZE = (11, 2, 12)


def site_of(index: int) -> tuple:
    low, high = index % 16, index // 16
    word = 2000 + (low - 2000) % 16
    return (high * 65536 + word - 31 * 64, 64, 0)


def verdict(facing="south", mirrored=False, **fields):
    made = dict(facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
                scenarios=("hens", "on_off"), scenario_digests=("e" * 64, "f" * 64),
                failed=None, rule="staged_lamp", family="amenities", placed=PLACED,
                deterministic=True, launches=2, repeats=5, game=GAME,
                data_version=proven.DATA_VERSION)
    made.update(fields)
    return proven.Verdict(**made)


class ProofTests(unittest.TestCase):
    """``proof_of(..., staged=)``: level ``run``, its stage names, its words."""

    TABLE = {DIGEST: (verdict(), verdict("west"))}
    STAGED = {DIGEST: (("south", False, ("hens", "boxed")),)}

    def look(self, facing="south", table=None, **arguments) -> Proof:
        return proof_of(DIGEST, facing=facing, mirrored=False, placed=PLACED,
                        reference=site_of(137), size=SIZE,
                        world_version=proven.DATA_VERSION,
                        verdicts=self.TABLE if table is None else table, **arguments)

    def test_the_field_stands_before_shell_and_is_empty_by_default(self):
        self.assertEqual(Proof._fields[-2:], ("staged", "shell"))
        proof = Proof("run", GAME, "south", False, DIGEST, 0, 0, (), None, "why")
        self.assertEqual(proof.staged, ())
        self.assertEqual(str(proof), f"run, {GAME}: why")

    def test_a_staged_frame_is_run_with_its_stage_names_and_says_so(self):
        proof = self.look(staged=self.STAGED)
        self.assertEqual((proof.level, proof.reason, proof.staged),
                         ("run", "", ("boxed", "hens")))
        self.assertTrue(str(proof).startswith(f"run, staged, {GAME}: the game ran "
                                              f"this exact layout facing south"))
        self.assertTrue(proof.at_least("run"))
        self.assertEqual(str(proof._replace(shell=True)),
                         f"run, staged, {GAME}: {proof.why}, in an obsidian shell")
        plain = self.look(staged={})
        self.assertEqual(proof._replace(staged=(), why=plain.why), plain)

    def test_a_staged_why_names_the_signal_scenarios_and_the_stages_apart(self):
        proof = self.look(staged=self.STAGED)
        self.assertEqual(proof.why, (
            "the game ran this exact layout facing south, at all 256 hash "
            "classes (this site's is 137), and its signal scenario on_off "
            "came out as the rule says; its stages boxed and hens ran apart, "
            "one copy an execution at ten interior classes, ten copies a "
            "frame, and came out as the rule says, each of their stimuli "
            "met by a signal scenario's"))
        self.assertNotIn("its scenarios", proof.why)
        plain = self.look(staged={})
        self.assertEqual(plain.why, (
            "the game ran this exact layout facing south, at all 256 hash "
            "classes (this site's is 137), and its scenarios hens and on_off "
            "came out as the rule says"))
        one = self.look(staged={DIGEST: (("south", False, ("hens",)),)})
        self.assertIn("its signal scenario on_off came out", one.why)
        self.assertIn("; its stage hens ran apart, one copy an execution at ten "
                      "interior classes", one.why)
        self.assertTrue(one.why.endswith("each of its stimuli met by a signal "
                                         "scenario's"))

    def test_another_frame_and_a_static_answer_are_not_staged(self):
        self.assertEqual(self.look("west", staged=self.STAGED).staged, ())
        unknown = self.look(table={}, staged=self.STAGED)
        self.assertEqual((unknown.level, unknown.staged), ("static", ()))
        failed = self.look(table={DIGEST: (verdict(outcome="fail", failed="hens: no"),)},
                           staged=self.STAGED)
        self.assertEqual((failed.level, failed.reason, failed.staged),
                         ("static", "failed", ()))

    def test_the_shipped_table_is_read_when_none_is_given(self):
        with mock.patch.object(proven, "STAGED", self.STAGED, create=True):
            self.assertEqual(self.look().staged, ("boxed", "hens"))
        self.assertEqual(getattr(proven, "STAGED", {}).get(DIGEST), None)

    def test_a_table_or_an_entry_otherwise_shaped_is_refused(self):
        refusal(self, lambda: self.look(staged=[1]), "staged= is a table of staged frames")
        refusal(self, lambda: self.look(staged={DIGEST: (("south", False, ()),)}),
                "a STAGED entry is a tuple of (facing, mirrored, (stage names, ...))")
        refusal(self, lambda: self.look(staged={DIGEST: ("south",)}),
                "a STAGED entry is a tuple")


class BenchFileTests(unittest.TestCase):
    """A bench file holds signal scenarios alone."""

    def test_a_stage_record_in_a_bench_file_is_refused(self):
        data = local_fixture()
        stage = dict(data["cases"][0], scenario_name="hens", scenario=digest_of("hens"))
        data["cases"].append(stage)
        self.assertTrue(sc.read_local_verdicts(written(self, data)))
        stage["stage"] = True
        path = written(self, data)
        message = refusal(self, lambda: sc.read_local_verdicts(path),
                          "case lamp (south): its scenario hens is marked a stage",
                          "signal scenarios alone")
        self.assertTrue(message.startswith(f"{path}: "))


if __name__ == "__main__":
    unittest.main()
