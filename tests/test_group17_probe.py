"""The seventeenth group's part of tools/probe_machines.py: its captured
water, planned and taken through gate 10, and the clock guard.

``CAPTURE_RULES`` names IronFarm, whose ``sluice`` -- the four lanes of its
floor, one count and no tiling -- the family ``captures`` runs once, and
PortalGoldFarm, whose ``race`` -- the sheet alone, one lane a unit -- it runs
at 1, 2 and 3 lanes. Until the table that run writes holds a rule's unit,
the rule builds no circuit.

``ClockGuardTests`` hold what ``stage_faults`` refuses before any launch
since the sixteenth group's first ``towers`` run, 2,781 s, was refused after
it: a signal scenario that holds an ``AwaitClock``, where its layout and
frame has a stage, since the wait's event writes the clock and the game time
into the trace gate 11 holds to one.

Nothing here starts Java: the test plays the game, as
``tests/test_probe_captures.py`` does, whose hand-written copies it uses.
"""

from __future__ import annotations

import re
import unittest
from collections import Counter
from types import SimpleNamespace
from unittest import mock

from heaton_voxel.craft.build.machines import captured
from heaton_voxel.craft.build.machines.amenities import LampSwitch, _on_off
from heaton_voxel.craft.build.machines.goldfarm import PortalGoldFarm
from heaton_voxel.craft.build.machines.ironfarm import IronFarm
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES, AwaitClock, Plan, Scenario, SetTime, Snapshot, Spawn, Use, Wait,
    Wake)
from tests.test_probe_captures import DV, VERSION, judged, pm, quiet

LANES = (1, 2, 3)


def flows(lanes: int) -> dict:
    """What the game is expected to make of the race's sources: seven flows
    a lane, level 1 beside each source and one more a cell on."""
    return {(x, 25, z): f"minecraft:water[level={z - 1}]"
            for x in range(lanes) for z in range(2, 9)}


def lanes_of(case) -> int:
    return int(case.rule.rsplit("_", 1)[1])


def cases_of(module: str) -> tuple:
    """The family's cases of ``module``'s rule, compiled from
    ``CAPTURE_RULES`` as it stands, with nothing captured to read."""
    rules = tuple(rule for rule in pm.CAPTURE_RULES if rule[0] == module)
    with mock.patch.object(pm, "CAPTURE_RULES", rules), \
            mock.patch.object(captured, "UNITS", {}), quiet():
        return pm.capture_cases(DV)


class SluiceCaptureTests(unittest.TestCase):
    """IronFarm's sluice: 28 flows, seven a lane, level 1 beside each source
    and one more a cell on."""

    @classmethod
    def setUpClass(cls):
        cls.cases = cases_of("ironfarm")
        cls.flows = {(x, 11, z): f"minecraft:water[level={z}]"
                     for x in range(4) for z in range(1, 8)}

    def test_the_rule_is_one_of_the_capture_rules_once(self):
        self.assertEqual(pm.CAPTURE_RULES.count(("ironfarm", "IronFarm")), 1)

    def test_it_is_one_case_in_eight_frames_with_nothing_captured(self):
        self.assertEqual(
            sorted((case.rule, case.facing, case.mirrored) for case in self.cases),
            sorted(("iron_farm_capture", facing, mirrored)
                   for facing, mirrored in FRAMES))
        self.assertEqual({case.family for case in self.cases}, {pm.CAPTURES})
        self.assertEqual({case.expect for case in self.cases}, {"pass"})
        self.assertEqual({case.pin for case in self.cases}, {IronFarm.unit()})

    def test_its_water_is_one_unit_with_no_step(self):
        judgments = [judged(case, self.flows) for case in self.cases]
        self.assertEqual(len(judgments), 8)
        for judgment in judgments:
            self.assertEqual(judgment.verdict, "pass", judgment.failures)
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(faults, [])
        self.assertEqual(units, {IronFarm.unit(): pm.CaptureUnit(
            "IronFarm", None, (), self.flows)})

    def test_water_over_the_lip_is_refused(self):
        # One lane's flow run a cell on, over the drop: a change more than
        # its wake is told.
        water = {**self.flows, (0, 11, 8): "minecraft:water[level=8]"}
        judgments = [judged(case, water) for case in self.cases]
        self.assertEqual({judgment.verdict for judgment in judgments}, {"fail"})
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(len(faults), 8)
        self.assertEqual(units, {})


class RaceCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = cases_of("goldfarm")

    def test_the_rule_is_one_of_the_capture_rules_once(self):
        self.assertEqual(pm.CAPTURE_RULES.count(("goldfarm", "PortalGoldFarm")), 1)

    def test_it_is_three_cases_in_eight_frames_with_nothing_captured(self):
        self.assertEqual(
            sorted((case.rule, case.facing, case.mirrored) for case in self.cases),
            sorted((f"portal_gold_farm_race_{lanes}", facing, mirrored)
                   for lanes in LANES for facing, mirrored in FRAMES))
        self.assertEqual({case.family for case in self.cases}, {pm.CAPTURES})
        self.assertEqual({case.expect for case in self.cases}, {"pass"})

    def test_its_water_is_one_unit_of_one_lane(self):
        judgments = [judged(case, flows(lanes_of(case))) for case in self.cases]
        self.assertEqual(len(judgments), 24)
        for judgment in judgments:
            self.assertEqual(judgment.verdict, "pass", judgment.failures)
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(faults, [])
        self.assertEqual(units, {PortalGoldFarm.unit(): pm.CaptureUnit(
            "PortalGoldFarm", (1, 0, 0), LANES, flows(1))})

    def test_water_over_the_slot_is_refused(self):
        # Every lane's flow run a cell on, into the slot's mouth, which the
        # race keeps clear: one change more a lane than its wake is told.
        judgments = []
        for case in self.cases:
            lanes = lanes_of(case)
            water = {**flows(lanes), **{(x, 25, 9): "minecraft:water[level=8]"
                                        for x in range(lanes)}}
            judgments.append(judged(case, water))
        self.assertEqual({judgment.verdict for judgment in judgments}, {"fail"})
        faults, units = pm.capture_faults(judgments)
        self.assertEqual(len(faults), 24)
        self.assertEqual(units, {})


#: Every capture the six rules of ``CAPTURE_RULES`` ask, those of the four
#: before this group's two and then theirs.
CAPTURES_BEFORE = (
    "item_stream_1_sources", "item_stream_2_sources", "item_stream_3_sources",
    "item_stream_1_twin_sources", "bubble_lift_3_capture",
    "bubble_lift_4_capture", "bubble_lift_5_capture",
    "bubble_lift_3_twin_capture", "chicken_cooker_capture",
    "spawner_grinder_capture")
CAPTURES_NEW = ("iron_farm_capture",) + tuple(
    f"portal_gold_farm_race_{lanes}" for lanes in LANES)


class PlanTests(unittest.TestCase):
    def test_a_dry_run_of_the_captures_plans_both_units_beside_the_six(self):
        """Every case of the family in each of two launches, the two rules'
        beside the others', none of them run."""
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run", side_effect=AssertionError), \
                quiet() as out:
            code = pm.main(["--version", "26.4.1", "--family", "captures",
                            "--dry-run"])
        printed = out.getvalue()
        self.assertEqual(code, 0, printed)
        self.assertIn("a dry run: nothing run, nothing written", printed)
        launches = printed.split("launch 2:")
        self.assertEqual(len(launches), 2)
        wanted = {name: 8 for name in CAPTURES_BEFORE + CAPTURES_NEW}
        for launch in launches:
            self.assertEqual(
                Counter(re.findall(r"^    (\w+) \(.*\) capture: ", launch, re.M)),
                wanted)


HEN = '{id:"minecraft:chicken",PersistenceRequired:1b}'
SOUTH = (("south", False),)


def flips(*, clock: bool, name="flips", plan=None) -> Scenario:
    """A signal scenario of the lamp switch, its clock set, and awaited at
    once where ``clock``, as ``flushes`` first was."""
    waits = (AwaitClock(6000, 0),) if clock else ()
    return Scenario(name, (SetTime(6000),) + waits + (
        Snapshot("rest"), Wake(), Use(LampSwitch.LEVER), Wait(5)),
        plan=plan)


def hens(*, clock: bool) -> Scenario:
    """A stage of it: a hen, and the same use."""
    waits = (SetTime(6000), AwaitClock(6000, 0)) if clock else ()
    return Scenario("hens", waits + (
        Snapshot("rest"), Wake(), Use(LampSwitch.LEVER),
        Spawn("hen", (1, 1, 1), HEN), Wait(5)))


def lamps(*scenarios, stages=None, frames=SOUTH, expect="pass",
          rule="clocked_lamp", casing="minecraft:stone") -> tuple:
    return pm.compile_circuit_cases(
        rule, "amenities", LampSwitch(casing=casing).circuit(), scenarios,
        expect=expect, frames=frames, data_version=DV, stages=stages)


class ClockGuardTests(unittest.TestCase):
    """``stage_faults`` on an ``AwaitClock``."""

    STAGES = {"hens": (Use(LampSwitch.LEVER),)}

    def test_a_staged_frames_signal_scenario_that_awaits_the_clock_is_refused(self):
        cases = lamps(flips(clock=True), hens(clock=False), stages=self.STAGES,
                      frames=FRAMES)
        faults = pm.stage_faults(cases)
        self.assertEqual(len(faults), 8, faults)
        self.assertIn("clocked_lamp (south) flips: a signal scenario of a staged "
                      "frame holds an AwaitClock, whose event writes the clock and "
                      "the game time into the trace", faults[0])
        self.assertIn("gate 11 holds this case to one trace", faults[0])
        self.assertIn("Plan(environment='turning')", faults[0])
        self.assertEqual(len({fault.split(":")[0] for fault in faults}), 8)

    def test_only_the_scenario_that_awaits_it_is_named(self):
        faults = pm.stage_faults(lamps(
            _on_off(), flips(clock=False), flips(clock=True, name="waits"),
            hens(clock=True), stages=self.STAGES))
        self.assertEqual([fault.split(":")[0] for fault in faults],
                         ["clocked_lamp (south) waits"])

    def test_what_the_refusal_says_to_do_instead_is_passed(self):
        """The clock set and none awaited, under ``turning``: no fault, and
        it stands alone in its batch, its executions in turn."""
        cases = lamps(flips(clock=False, plan=Plan(environment="turning")),
                      hens(clock=False), stages=self.STAGES)
        self.assertEqual(pm.stage_faults(cases), [])
        self.assertTrue(cases[0].scenario.clock)
        self.assertTrue(pm._alone(cases[0]))

    def test_a_stage_that_awaits_the_clock_is_passed(self):
        cases = lamps(_on_off(), hens(clock=True), stages=self.STAGES)
        self.assertTrue(pm.is_stage(cases[1]))
        self.assertEqual(pm.stage_faults(cases), [])

    def test_a_frame_with_no_stage_is_passed(self):
        """A positional layout's signal scenario may await the clock where
        nothing is staged beside it: another layout's stage, in the same
        run, is no reason to refuse it."""
        plain = lamps(flips(clock=True), rule="plain_lamp",
                      casing="minecraft:andesite")
        self.assertTrue(plain[0].positional)
        self.assertEqual(pm.stage_faults(plain), [])
        staged = lamps(_on_off(), hens(clock=False), stages=self.STAGES)
        self.assertNotEqual(plain[0].pin, staged[0].pin)
        self.assertEqual(pm.stage_faults(staged + plain), [])

    def test_a_run_is_refused_before_any_launch(self):
        cases = lamps(flips(clock=True), hens(clock=False), stages=self.STAGES)
        entries = (SimpleNamespace(rule="Lamp", module="lamp", family="lamps"),)
        with mock.patch.object(pm, "read_version", lambda version: VERSION), \
                mock.patch.object(pm.game_harness, "run",
                                  side_effect=AssertionError) as run, \
                mock.patch.object(pm, "catalog_entries", lambda: entries), \
                mock.patch.object(pm, "family_cases",
                                  lambda family, data_version=None: cases), \
                quiet() as out:
            code = pm.main(["--version", "26.4.1", "--family", "lamps", "--quick"])
        printed = out.getvalue()
        self.assertEqual(code, 1, printed)
        self.assertIn("  refused: clocked_lamp (south) flips: a signal scenario of a "
                      "staged frame holds an AwaitClock", printed)
        self.assertIn("refused before any launch: nothing run, nothing written",
                      printed)
        run.assert_not_called()

    def test_no_committed_case_is_refused(self):
        """Every family but the captures, compiled at one frame, since what
        ``stage_faults`` reads of a case no frame turns: some await the
        clock, one of them a stage, and none is refused."""
        compiled = pm.compile_circuit_cases

        def south(*args, **keywords):
            return compiled(*args, **{**keywords, "frames": SOUTH})

        everything = SimpleNamespace(all=True, family=None, rule=None,
                                     facing=None, mirrored=False)
        with mock.patch.object(pm, "compile_circuit_cases", south), quiet():
            cases, families = pm.select(everything, DV)
        self.assertLessEqual({"bench", "parts", "motion", "towers", "cookers",
                              "shears", "fields"}, set(families))
        self.assertEqual({case.family for case in cases}, set(families))
        awaiting = {(case.rule, case.local.name): pm.is_stage(case)
                    for case in cases if any(isinstance(step, AwaitClock)
                                             for step in case.scenario.steps)}
        self.assertIs(awaiting["mob_tower", "sweeps"], True)
        self.assertIs(awaiting["water_harvest_field_wheat", "harvest"], False)
        self.assertEqual(pm.stage_faults(cases), [])


if __name__ == "__main__":
    unittest.main()
