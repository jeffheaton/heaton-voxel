"""The clock in a scenario: what a time-reading machine's cases may ask.

Two rules, both found by running prototypes in the game's test server on
2026-11-30 (the core set's group-1 design, section 3, G5):

* the runner starts a case's executions in one batch and each then waits
  on its own chunks, so they run staggered in one level with one clock: a
  ``SetTime`` one execution reaches mid-scenario lands mid-step in the
  others, and the night lights and the daylight clock that set the clock
  twice in a scenario failed in six and four of their eight frames. So a
  scenario sets the clock once, as its step 0, before its first wake, and
  ``scenario._at_rest_rule`` refuses a ``SetTime`` anywhere else outside
  the bench;
* a daylight detector reads the sky only when ``getGameTime() % 20`` is 0,
  so where that beat falls against a case's ticks is the launch's game
  time, and ``probe_machines.deterministic_required`` judges a layout
  holding one on its assertions alone; its arithmetic is held by one
  ``Delay`` a scenario counted from the detector's own change.

The scenarios here are the prototypes' as they ran -- the clock set once,
first (``proto/sensors2.py``), and the daylight clock's two ``Delay``
measures (``review-design/daylight_delay.py``'s ``dusk`` and ``dawn``) --
copied in, with the layouts they ran on, so they compile as cases from the
repository alone. Nothing here starts the game.
"""

from __future__ import annotations

import importlib
import os
import sys
import unittest

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES, Delay, Expect, Scenario, SetTime, Snapshot, Unchanged, Use, Wait, Wake)
from heaton_voxel.craft.contents import Contents
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem import Schematic

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_ROOT, "tools")


def _load(name: str):
    # The tools import their siblings by bare name, as they do when run as
    # scripts; tools/ is on the path only for that.
    sys.path.insert(0, _TOOLS)
    try:
        return importlib.import_module(name)
    finally:
        sys.path.remove(_TOOLS)


pm = _load("probe_machines")

DV = 5023
DET = "minecraft:daylight_detector"
LAMP = "minecraft:redstone_lamp"


def _state(text: str) -> BlockState:
    name, _, rest = text.partition("[")
    props = dict(p.split("=") for p in rest.rstrip("]").split(",")) if rest else {}
    return BlockState(name, props).canonical()


def layout(cells: dict, size: tuple, origin: tuple) -> Schematic:
    """A schematic of ``size`` holding ``cells``, each local cell at
    ``origin`` past the schematic's corner, a detector with the empty block
    entity the game reads (``Contents.empty``)."""
    schematic = Schematic(*size, DV)
    for (x, y, z), text in cells.items():
        state = _state(text)
        cell = (x + origin[0], y + origin[1], z + origin[2])
        schematic.set_block(*cell, state)
        if state.name == DET:
            schematic.set_block_entity(*cell, Contents.empty(DET).nbt(DV))
    return schematic


# -- the night lights: a detector with a lamp under it and one on each side --

LAMPS = [(0, 0, 0), (1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1)]
D = (0, 1, 0)
NIGHT_ORIGIN = (1, 0, 1)


def night_lights(inverted=True, detector=True):
    power, lit = (0, "false") if inverted else (15, "true")
    cells = {cell: f"{LAMP}[lit={lit}]" for cell in LAMPS}
    cells[D] = (f"{DET}[inverted={'true' if inverted else 'false'},power={power}]"
                if detector else "minecraft:stone")
    return layout(cells, (3, 2, 3), NIGHT_ORIGIN)


def _all(lit):
    return [Expect(lamp, {"lit": lit}) for lamp in LAMPS]


NOON = Scenario("noon", tuple([Snapshot("rest"), Wake(), Wait(22)] + _all("false")
                              + [Unchanged("rest")]))


def _night(name, time, power):
    return Scenario(name, tuple([SetTime(time), Wait(21)] + _all("true")
                                + [Expect(D, {"power": str(power)}), Snapshot("night"),
                                   Wake(), Wait(22), Unchanged("night")]))


MIDNIGHT, NIGHT = _night("midnight", 18000, 11), _night("night", 13000, 6)

# -- the daylight clock: detector, repeater, observer, lamp -------------------

CL, CR, CO, CD = (3, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 0)
CLOCK_ORIGIN = (0, 1, 0)


def clock(night=False, watching="west"):
    cells = {(x, -1, 0): "minecraft:stone" for x in range(4)}
    cells.update({
        CD: f"{DET}[inverted=true,power={11 if night else 0}]",
        CR: (f"minecraft:repeater[facing=west,delay=1,locked=false,"
             f"powered={'true' if night else 'false'}]"),
        CO: f"minecraft:observer[facing={watching},powered=false]",
        CL: f"{LAMP}[lit=false]"})
    return layout(cells, (4, 2, 1), CLOCK_ORIGIN)


C_NOON = Scenario("noon", (Snapshot("rest"), Wake(), Wait(25),
                           Expect(CL, {"lit": "false"}), Unchanged("rest")))
C_DUSK = Scenario("dusk", (
    SetTime(18000),
    Expect(CL, {"lit": "true"}, within=24, name="pulse"),
    Expect(CL, {"lit": "false"}, within=34, name="over"),
    Wait(12), Expect(CR, {"powered": "true"}), Expect(CD, {"power": "11"}),
    Expect(CL, {"lit": "false"}), Snapshot("night"), Wake(), Unchanged("night")))
C_MIDNIGHT = Scenario("midnight", (SetTime(18000), Snapshot("rest"), Wake(), Wait(25),
                                   Expect(CL, {"lit": "false"}), Unchanged("rest")))
C_DAWN = Scenario("dawn", (
    Expect(CL, {"lit": "true"}, within=24, name="pulse"),
    Expect(CL, {"lit": "false"}, within=34, name="over"),
    Wait(12), Expect(CR, {"powered": "false"}), Expect(CD, {"power": "0"}),
    Expect(CL, {"lit": "false"}), Snapshot("day"), Wake(), Unchanged("day")))

# The review's two measures, one Delay a scenario: a second one starts only
# once the first is over, by when what it counts from has passed.
DELAY_DUSK = Scenario("dusk", (
    SetTime(18000),
    Delay((CD, {"power": "11"}), (CR, {"powered": "true"}), 2, timeout=30,
          name="repeater_after_beat"),
    Expect(CL, {"lit": "true"}, within=24, name="pulse"),
    Expect(CL, {"lit": "false"}, within=34, name="over"),
    Wait(12), Expect(CR, {"powered": "true"}), Expect(CD, {"power": "11"}),
    Expect(CL, {"lit": "false"}), Snapshot("night"), Wake(), Unchanged("night")))
DELAY_DAWN = Scenario("dawn", (
    Delay((CD, {"power": "0"}), (CL, {"lit": "true"}), 4, timeout=30,
          name="lit_after_beat"),
    Wait(20), Expect(CR, {"powered": "false"}), Expect(CD, {"power": "0"}),
    Expect(CL, {"lit": "false"}), Snapshot("day"), Wake(), Unchanged("day")))

#: Each prototype as it ran: the rule, its layout, its scenarios, what it
#: expects and the local origin its scenario cells are counted from.
PROTOTYPES = (
    ("night_lights_dev", lambda: night_lights(True), (NOON, MIDNIGHT, NIGHT), "pass",
     NIGHT_ORIGIN),
    ("night_lights_twin", lambda: night_lights(False), (NOON, MIDNIGHT), "fail",
     NIGHT_ORIGIN),
    ("daylight_clock_dev", lambda: clock(), (C_NOON, C_DUSK), "pass", CLOCK_ORIGIN),
    ("daylight_clock_night", lambda: clock(night=True), (C_MIDNIGHT, C_DAWN), "pass",
     CLOCK_ORIGIN),
    ("daylight_clock_twin", lambda: clock(watching="north"), (C_DUSK,), "fail",
     CLOCK_ORIGIN),
    ("daylight_delay", lambda: clock(), (DELAY_DUSK,), "pass", CLOCK_ORIGIN),
    ("daylight_delay_night", lambda: clock(night=True), (DELAY_DAWN,), "pass",
     CLOCK_ORIGIN),
)


def compiled(rule, make, scenarios, expect, origin):
    return pm.compile_layout_cases(rule, "dev", make(), scenarios, origin=origin,
                                   expect=expect)


def outcome(trace: str, held=True):
    return pm.Outcome(trace, held, (), {}, 0, frozenset(), frozenset())


def judged(case, traces):
    """``case`` judged over one copy a trace of ``traces``, each held unless
    it is ``"broken"``, at sites the probe's own sweep plans."""
    sweep = pm.plan_sweep(case, (0, 5 + case.reference[1], 0))
    observed = [pm.Observed(1, 1 + number, copy.label, copy.reference,
                            outcome(trace, held=trace != "broken"))
                for number, (copy, trace) in enumerate(zip(sweep.copies, traces))]
    return pm.verdict_of(case, observed, {trace: {"events": []} for trace in traces})


class ClockCaseTests(unittest.TestCase):
    def test_the_prototype_scenarios_compile_as_cases_in_every_frame(self):
        for rule, make, scenarios, expect, origin in PROTOTYPES:
            with self.subTest(rule=rule):
                cases = compiled(rule, make, scenarios, expect, origin)
                self.assertEqual(len(cases), len(FRAMES) * len(scenarios))
                self.assertEqual([(c.facing, c.mirrored) for c in cases[::len(scenarios)]],
                                 list(FRAMES))
                for case in cases:
                    self.assertEqual(case.expect, expect)
                    self.assertEqual(pm.runnable_faults(case, DV), [])

    def test_each_sets_the_clock_once_and_first_or_not_at_all(self):
        for rule, _, scenarios, _, _ in PROTOTYPES:
            for scenario in scenarios:
                with self.subTest(rule=rule, scenario=scenario.name):
                    times = [index for index, step in enumerate(scenario.steps)
                             if isinstance(step, SetTime)]
                    self.assertIn(times, ([], [0]))

    def test_each_delay_scenario_holds_one_delay(self):
        for scenario, name in ((DELAY_DUSK, "repeater_after_beat"),
                               (DELAY_DAWN, "lit_after_beat")):
            with self.subTest(scenario=scenario.name):
                delays = [step for step in scenario.steps if isinstance(step, Delay)]
                self.assertEqual([step.name for step in delays], [name])

    def test_a_clock_set_first_stands_alone_in_its_batch(self):
        """``plan_run``'s rule, unchanged: a case that sets the clock is a
        batch of its own, while the cases that set none share one -- even
        planned between two that set it, as a rule's scenarios are, since
        the cases that set no clock are batched first."""
        cases = []
        for rule, make, scenarios, expect, origin in PROTOTYPES[:4]:
            cases += compiled(rule, make, scenarios, expect, origin)[:len(scenarios)]
        clocks = {case.id for case in cases
                  if any(isinstance(step, SetTime) for step in case.scenario.steps)}
        self.assertEqual(len(clocks), 5)
        # Planned as compiled, a case that sets none stands between two
        # that set the clock (the night lights' twin's noon, the daylight
        # clock's noon), which batched in planning order would stand alone.
        flags = [case.id in clocks for case in cases]
        self.assertTrue(any(flags[i - 1] and not flags[i] and flags[i + 1]
                            for i in range(1, len(flags) - 1)))
        plan = pm.plan_launch(cases, 1, repeats=5, reach="none")[1]
        for case in cases:
            batch = plan["batches"][plan["cases"][case.id].environment]
            with self.subTest(rule=case.rule, scenario=case.local.name):
                if case.id in clocks:
                    self.assertEqual(batch, [case.id])
                else:
                    self.assertGreater(len(batch), 1)
                    self.assertFalse(clocks & set(batch))
        self.assertEqual(len(plan["batches"]), len(clocks) + 1)

    def test_batching_the_clock_last_moves_no_copy(self):
        """The clock-free cases are batched first, and only the batching is
        reordered: each case's region still stands in planning order, so
        every copy stands where it would with no clock set at all."""
        def unclocked(scenario):
            return Scenario(scenario.name, tuple(
                step for step in scenario.steps if not isinstance(step, SetTime)))

        cases, bare = [], []
        for rule, make, scenarios, expect, origin in PROTOTYPES[:4]:
            cases += compiled(rule, make, scenarios, expect, origin)[:len(scenarios)]
            bare += compiled(rule, make, tuple(unclocked(s) for s in scenarios), expect,
                             origin)[:len(scenarios)]
        plan = pm.plan_launch(cases, 1, repeats=5, reach="none")[1]
        plain = pm.plan_launch(bare, 1, repeats=5, reach="none")[1]
        self.assertEqual(len(plain["batches"]), 1)
        lows = []
        for case, twin in zip(cases, bare):
            with self.subTest(rule=case.rule, scenario=case.local.name):
                self.assertEqual(plan["cases"][case.id].runs, plain["cases"][twin.id].runs)
                self.assertEqual(plan["cases"][case.id].chunks,
                                 plain["cases"][twin.id].chunks)
            lows.append(min(copy.at[0] for run in plan["cases"][case.id].runs
                            for copy in run))
        self.assertEqual(lows, sorted(lows))
        number = {case.id: int(plan["cases"][case.id].environment.rsplit("_", 1)[1])
                  for case in cases}
        clocks = [number[case.id] for case in cases
                  if any(isinstance(step, SetTime) for step in case.scenario.steps)]
        free = [number[case.id] for case in cases
                if not any(isinstance(step, SetTime) for step in case.scenario.steps)]
        self.assertLess(max(free), min(clocks))

    def test_a_clock_set_mid_scenario_is_refused_by_name(self):
        """The scenarios the first prototypes ran, which set the clock after
        their wake and failed in the game for it."""
        twice = Scenario("night_day", tuple(
            [Snapshot("rest"), Wake()] + _all("false")
            + [SetTime(18000), Expect(LAMPS[0], {"lit": "true"}, within=20,
                                      name="lit_after")]
            + _all("true") + [Wait(30), SetTime(1000), Wait(30)] + _all("false")))
        dusk_dawn = Scenario("dusk_dawn", (
            Snapshot("rest"), Wake(), Expect(CL, {"lit": "false"}), SetTime(18000),
            Wait(44), SetTime(6000), Wait(44), Unchanged("rest")))
        again = Scenario("again", (SetTime(18000), Wait(21), Snapshot("night"), Wake(),
                                   SetTime(18000), Unchanged("night")))
        for make, scenario, origin, step in (
                (lambda: night_lights(True), twice, NIGHT_ORIGIN, 7),
                (lambda: clock(), dusk_dawn, CLOCK_ORIGIN, 3),
                (lambda: clock(), again, CLOCK_ORIGIN, 4)):
            with self.subTest(scenario=scenario.name):
                with self.assertRaises(NBTError) as caught:
                    compiled("clock_twice", make, (scenario,), "pass", origin)
                words = str(caught.exception)
                self.assertIn(f"step {step}, {scenario.steps[step]!r}, sets the clock",
                              words)
                self.assertIn("staggered in one level", words)
                self.assertIn("as step 0", words)

    def test_a_detector_layout_is_judged_on_its_assertions_alone(self):
        for rule, make, scenarios, expect, origin in PROTOTYPES:
            with self.subTest(rule=rule):
                for case in compiled(rule, make, scenarios, expect, origin)[:2]:
                    self.assertFalse(pm.deterministic_required(case))
        case = compiled("daylight_clock_dev", clock, (C_DUSK,), "pass", CLOCK_ORIGIN)[0]
        self.assertEqual(judged(case, ["a", "b", "a"]).verdict, "pass")
        self.assertEqual(judged(case, ["a"]).verdict, "pass")
        self.assertEqual(judged(case, ["a", "broken"]).verdict, "fail")

    def test_a_plain_layout_is_judged_as_before(self):
        """The night lights with stone for their detector: nothing in them
        draws on chance, so two traces of copies that all held vary."""
        case = compiled("night_lights_plain", lambda: night_lights(True, detector=False),
                        (NOON,), "pass", NIGHT_ORIGIN)[0]
        self.assertTrue(pm.deterministic_required(case))
        self.assertEqual(judged(case, ["a", "b", "a"]).verdict, "varies")
        self.assertEqual(judged(case, ["a", "a"]).verdict, "pass")
        self.assertEqual(judged(case, ["a", "broken"]).verdict, "fail")

    def test_a_detector_stored_without_its_namespace_is_still_a_detector(self):
        """The game loads a bare id as minecraft's, so a layout that stores
        ``daylight_detector`` is judged as one that stores it in full."""
        def bare():
            schematic = Schematic(3, 2, 3, DV)
            for cell in LAMPS:
                at = (cell[0] + 1, cell[1], cell[2] + 1)
                schematic.set_block(*at, BlockState("redstone_lamp", {"lit": "false"}))
            at = (D[0] + 1, D[1], D[2] + 1)
            schematic.set_block(*at, BlockState("daylight_detector",
                                                {"inverted": "true", "power": "0"}))
            schematic.set_block_entity(*at, Contents.empty(DET).nbt(DV))
            return schematic
        cases = compiled("night_lights_bare", bare, (NOON,), "pass", NIGHT_ORIGIN)
        for case in cases:
            with self.subTest(frame=case.id):
                self.assertEqual(pm.runnable_faults(case, DV), [])
                self.assertFalse(pm.deterministic_required(case))
        self.assertEqual(judged(cases[0], ["a", "b", "a"]).verdict, "pass")


class ClockRuleTests(unittest.TestCase):
    """``scenario._at_rest_rule`` over the clock, on scenarios alone."""

    def test_a_clock_set_first_may_stand_before_the_wake(self):
        for steps in ((SetTime(18000), Wait(21), Snapshot("night"), Wake(),
                       Unchanged("night")),
                      (SetTime(13000), Snapshot("rest"), Wake(), Use((0, 1, 1))),
                      (SetTime(0),)):
            with self.subTest(steps=steps):
                sc._at_rest_rule("parts", "pass", Scenario("s", steps), "case r")

    def test_setting_the_clock_works_nothing_so_a_stimulus_still_waits_for_the_wake(self):
        with self.assertRaises(NBTError) as caught:
            sc._at_rest_rule("parts", "pass",
                             Scenario("s", (SetTime(18000), Use((0, 1, 1)), Wake())),
                             "case r")
        self.assertIn("step 1, Use((0, 1, 1)), is a stimulus before a Wake(changes=0)",
                      str(caught.exception))

    def test_a_clock_set_anywhere_else_is_refused_outside_the_bench(self):
        for steps, step in (((Wake(), SetTime(13000)), 1),
                            ((Snapshot("rest"), Wake(), Use((0, 1, 1)),
                              SetTime(6000)), 3),
                            ((SetTime(18000), Wake(), SetTime(6000)), 2),
                            ((Wait(1), SetTime(18000), Wake()), 1)):
            for expect in ("pass", "fail"):
                with self.subTest(steps=steps, expect=expect):
                    with self.assertRaises(NBTError) as caught:
                        sc._at_rest_rule("clocks", expect, Scenario("s", steps),
                                         "case r")
                    words = str(caught.exception)
                    self.assertTrue(words.startswith(
                        f"case r: step {step}, {steps[step]!r}, sets the clock"), words)
                    self.assertIn("a case's executions run staggered in one level "
                                  "with one clock", words)

    def test_the_bench_may_set_the_clock_anywhere(self):
        for steps in ((Wake(changes=None), SetTime(13000)),
                      (SetTime(18000), Wake(), SetTime(6000))):
            with self.subTest(steps=steps):
                sc._at_rest_rule("bench", "varies", Scenario("s", steps), "case r")


if __name__ == "__main__":
    unittest.main()
