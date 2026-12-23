"""What the game did with the core set's first group, lighting and clocks,
as the probe vendored it: six rules, each with its twin, in all eight
frames.

``tools/probe_machines.py`` ran each family in the game's own test server
on 2026-11-30 and vendored what each copy did under ``fixtures/machines/``:
``sensors.json``, ObserverTap watching north, up and down, and its twins
(``--family sensors``); ``lights.json``, NightLights of one lamp and of
five and SwitchedLights of four, and their twins (``--family lights``); and
``clocks.json``, RepeaterClock at delays (1, 1) and (4, 4), HopperClock of
one item and of five, and DaylightClock as it stands by day and at night,
and their twins (``--family clocks``). Every record read here through a
trace is judged again from that trace, against the case the code compiles
now, by ``tests/test_probe_machines.py``'s ``vendored_judgment``, once a
process and shared with ``PinTests``; a record that keeps no trace -- a
pass whose copies differ by chance, as DaylightClock's ``dusk`` and
``dawn`` do, since where the clock's change falls against the detector's
20-tick beat is chance -- is read as its record says, and said so. Nothing
here starts the game.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit; every rule passing in every
  frame, every copy holding, its verdict run in 26.4; every twin failing,
  no copy holding.
* ``LeverClockTests``: each lever clock's sampled wave, read off its
  trace -- the lamp's rises one period apart from the first the rule's
  arithmetic gives, lit and dark the rule's lengths, still lit when the
  lever is pushed back part way through a lit phase and dark for good
  after it -- and one set
  of measures, every sampled cell's every change, across all eight frames;
  HopperClock's eight frames ticking its two hoppers in both orders; and
  each twin's lamp never lit.
* ``DaylightClockTests``: ``repeater_after_beat`` 2 and ``lit_after_beat`` 4
  in every copy, ``pulse`` and ``over`` within their bounds as spreads, the
  ``dusk`` record leaving the clock as ``night()`` lays it and ``dawn`` as
  ``circuit()`` lays it, the two passed over by a reader of every
  record's traces at no cost to the plays ``tests/test_item_runs.py``
  pins, and the twin failing at ``pulse``.
* ``NightLightsTests``: the detector read at 11 at midnight and 6 at the
  game's ``night``, every lamp lit there, and dark at noon.
* ``SliceMetTests``: the two parts no rig holds, met where
  ``tests/test_motion_rigs.py``'s ``SLICE_MET`` says: the observer by
  ObserverTap's records alone, the daylight detector by NightLights' and
  DaylightClock's.
* ``SweepTests``: the committed ``fixtures/redstone.json`` holding the
  seventeen sweeps vendored before the note block's, group 1's two sensor
  sweeps, group 2's two trapdoor sweeps and group 5's lectern and bulb
  sweeps among them, and the code's nineteen, the two note sweeps last,
  held with ``NEW_SWEEPS`` naming those two and with it empty.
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
from heaton_voxel.craft.build.machines.itemways import HopperClock
from heaton_voxel.craft.build.machines.scenario import (
    FRAMES,
    Expect,
    Sample,
    Snapshot,
)
from heaton_voxel.craft.build.machines.timing import DaylightClock, RepeaterClock
from heaton_voxel.craft.build.machines.amenities import NightLights
from fixtures import redstone_cases

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as ``tests/test_item_runs.py``
# does, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_probe_machines as probe_tests
    from tests.test_item_runs import TAUGHT
    from tests.test_motion_rigs import SLICE_MET
else:
    import test_probe_machines as probe_tests
    from test_item_runs import TAUGHT
    from test_motion_rigs import SLICE_MET

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

#: The first group's six rules, by the family each is vendored in.
GROUP1 = {"ObserverTap": "sensors", "NightLights": "lights",
          "SwitchedLights": "lights", "RepeaterClock": "clocks",
          "HopperClock": "clocks", "DaylightClock": "clocks"}

#: The three families, and how many records each holds: every case of
#: every sample, its twin's beside it, in eight frames, one record a
#: scenario.
FAMILIES = {"sensors": 48, "lights": 96, "clocks": 104}

#: A case whose layout holds dust stands every copy at every hash class
#: and sixteen seamed residues, two launches of five repeats; any other,
#: one copy an execution.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS

#: The two parts no rig holds, by ``SLICE_MET``'s kind: the block each is,
#: and the property the game changes when it does its work -- an observer
#: powered for its pulse (``ObserverBlock.tick``) and a daylight
#: detector's power set from the sky
#: (``DaylightDetectorBlock.updateSignalStrength``; javap 26.3).
SLICE_PARTS = {"observer": ("minecraft:observer", "powered"),
               "detector": ("minecraft:daylight_detector", "power")}


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the first group's six rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP1:
            continue
        found[entry.rule] = tuple(
            (sample, case_id, circuit, scenarios, expect)
            for sample in catalog.samples(entry)
            for case_id, circuit, scenarios, expect in sample.cases())
    return found


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the six."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def raw(family: str) -> tuple:
    """``fixtures/machines/<family>.json``'s records as the file holds them,
    parsed once a process: a test reads them and changes none."""
    with open(os.path.join(MACHINES, f"{family}.json"), encoding="utf-8") as handle:
        return tuple(json.load(handle)["cases"])


def records_of(case_id: str, scenario: str | None = None) -> list:
    """The raw records of ``case_id`` (of ``scenario`` where named), in the
    fixture's order."""
    family = GROUP1[owner()[case_id]]
    return [record for record in raw(family) if record["rule"] == case_id
            and (scenario is None or record["scenario_name"] == scenario)]


def judged(family: str, record: dict):
    """``record``'s judgment from its own trace, made once a process. A
    record that keeps none, a pass whose copies differ by chance, is
    judged of nothing: ``traced`` lets it by and every property that would
    read a trace refuses it by name, so it is read here from its record."""
    return vendored_judgment(family, record["rule"], record["facing"],
                             record["mirrored"], record["scenario_name"]).traced()


def trace_of(family: str, record: dict) -> tuple:
    """``(case, trace)``: the case the code compiles now for ``record``,
    and the first trace its judgment keeps, in the record's order."""
    judgment = judged(family, record)
    return judgment.case, judgment.traces[judgment.digests[0]]


def snapshot_of(case, trace, name: str) -> dict:
    """``{local cell: BlockState}`` of the snapshot ``name`` a trace keeps,
    each cell of the structure taken back to the scenario's own cells."""
    snapshot = trace["snapshots"][name]
    size = pm._structure_size(case)
    palette = snapshot["palette"]
    return {pm.local_cell(case, pm._box_cell(index, size)): BlockState.parse(palette[slot])
            for index, slot in enumerate(snapshot["cells"])}


def wave(case, trace) -> tuple:
    """``(changes, uses)`` of a lever clock's trace: ``changes`` is
    ``{local cell: ((tick, properties), ...)}``, each sampled cell's
    properties less its ``facing`` -- which a frame turns -- at the first
    row of the ``wave`` sample and at every row they change, each tick
    counted from the enabling pull; ``uses`` the ticks of the scenario's
    two pulls, counted the same way."""
    sample = trace["samples"]["wave"]
    uses = [event[0] for event in trace["events"] if event[1] == "use"]
    start = uses[0]
    cells = [pm.local_cell(case, tuple(cell)) for cell in sample["cells"]]
    states = [BlockState.parse(text) for text in sample["palette"]]
    changes: dict = {cell: [] for cell in cells}
    for first, rows, slots in sample["runs"]:
        for row in range(rows):
            tick = first + row * sample["every"] - start
            for cell, slot in zip(cells, slots):
                found = tuple(sorted((key, value) for key, value
                                     in states[slot].properties.items()
                                     if key != "facing"))
                if not changes[cell] or changes[cell][-1][1] != found:
                    changes[cell].append((tick, found))
    return ({cell: tuple(seen) for cell, seen in changes.items()},
            tuple(use - start for use in uses))


def edges(seen) -> tuple:
    """``(rises, falls)``: the ticks a lamp's ``lit`` turns true and false
    in one cell's changes (:func:`wave`)."""
    rises, falls = [], []
    for tick, found in seen[1:]:
        (rises if dict(found)["lit"] == "true" else falls).append(tick)
    return tuple(rises), tuple(falls)


def lever_clocks() -> list:
    """``(rule, sample, case id, expect)`` of every lever clock case: the
    two RepeaterClocks, the two HopperClocks and their twins."""
    return [(rule, sample, case_id, expect)
            for rule in ("RepeaterClock", "HopperClock")
            for sample, case_id, _, _, expect in cases_by_rule()[rule]]


def arithmetic(sample) -> tuple:
    """``(first lit, period, lit, dark, stop after)`` by a lever clock's own
    arithmetic: RepeaterClock's methods and HopperClock's properties."""
    if isinstance(sample, RepeaterClock):
        return (sample.first_lit(), sample.period(), sample.lit(), sample.dark(),
                sample.stop_after())
    return (HopperClock.FIRST_LIT, sample.period, sample.lit, sample.dark,
            sample.stop_after)


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every
    case recorded in eight frames, pinned to its circuit; the rules passing
    and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id, every scenario of it, in all eight frames --
        each record pinned to the unturned circuit it was compiled from,
        run in 26.4, and standing as many copies as its layout asks: 2,720
        where it holds dust, ten where it holds none."""
        compiled = compiled_cases()
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                for scenario in scenarios:
                    for facing, mirrored in FRAMES:
                        wanted[GROUP1[rule]].add((case_id, facing, mirrored, scenario.name))
        self.assertEqual(set(owner().values()), set(GROUP1))
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                for record in raw(family):
                    key = (record["rule"], record["facing"], record["mirrored"],
                           record["scenario_name"])
                    case = compiled[key]
                    copies = POSITIONAL_COPIES if case.positional else ONE_A_RUN
                    self.assertEqual(
                        (record["pin"], record["placed"], record["runs"]["copies"],
                         case.family),
                        (pins[record["rule"]], case.placed, copies, family), key)

    def test_every_rule_passes_in_every_frame_and_every_twin_fails(self):
        """Every case a rule is expected to pass passed in each of the eight
        frames, in every scenario, every copy holding; every twin's failed,
        no copy holding. Its verdicts, read off the fixture and the shipped
        table alike, are one a frame in ``FRAMES`` order, each run in 26.4
        at DataVersion 5141, two launches of five repeats -- so a rule's
        sample written at an interior site of a 26.4 world is ``run``."""
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP1[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8 * len(scenarios))
                    for record in found:
                        self.assertEqual(record["verdict"], expect, record["scenario_name"])
                        self.assertEqual(record["held"], record["runs"]["copies"]
                                         if expect == "pass" else 0)
                    pin = circuit.layout_digest()
                    for verdicts in (table[pin], proven.VERDICTS[pin]):
                        self.assertEqual([(v.facing, v.mirrored) for v in verdicts],
                                         list(FRAMES))
                        for verdict in verdicts:
                            self.assertEqual(
                                (verdict.rule, verdict.family, verdict.outcome,
                                 sorted(verdict.scenarios), verdict.game,
                                 verdict.data_version, verdict.launches,
                                 verdict.repeats),
                                (case_id, family, expect,
                                 sorted(s.name for s in scenarios), "26.4.1", 5141,
                                 pm.LAUNCHES, pm.REPEATS))


class LeverClockTests(unittest.TestCase):
    """RepeaterClock and HopperClock, as each frame's trace sampled them
    every tick from the enabling pull: the wave their arithmetic gives, one
    and the same in all eight frames."""

    def test_each_waves_lamp_keeps_the_rules_period_and_lit_and_dark_lengths(self):
        """Each lever clock's lamp, in each of the eight frames, read off
        the ``wave`` sample its trace keeps: its first rise at the rule's
        first lit tick and each rise after one period on, three before the
        lever is pushed back; each of the first two pulses lit the rule's
        lit length and dark its dark length; the lever pushed back the
        rule's ``stop_after`` past the third rise, part way through its lit
        span (half way for RepeaterClock); that pulse ending after the push and no later than its full
        length; and no rise after it, the lamp dark at the sample's end.
        RepeaterClock (1, 1): lit at 6, 18 and 30, 10 lit and 2 dark; (4,
        4): at 12, 48 and 84, 22 and 14; HopperClock of one item: at 6, 26
        and 46, 10 and 10; of five: at 6, 90 and 174, 42 and 42."""
        for rule, sample, case_id, expect in lever_clocks():
            if expect != "pass":
                continue
            first, period, lit, dark, stop = arithmetic(sample)
            lamp = type(sample).LAMP
            for record in records_of(case_id, "run"):
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    changes, uses = wave(*trace_of(GROUP1[rule], record))
                    rises, falls = edges(changes[lamp])
                    self.assertEqual(rises, (first, first + period, first + 2 * period))
                    self.assertEqual(uses, (0, rises[2] + stop))
                    self.assertEqual(falls[:2], (first + lit, first + period + lit))
                    self.assertEqual([rises[1] - falls[0], rises[2] - falls[1]],
                                     [dark, dark])
                    self.assertEqual(lit + dark, period)
                    self.assertEqual(len(falls), 3)
                    self.assertTrue(uses[1] < falls[2] <= rises[2] + lit, falls)
                    self.assertEqual(dict(changes[lamp][-1][1])["lit"], "false")

    def test_one_set_of_measures_across_all_eight_frames(self):
        """Every cell each lever clock samples -- its lamp, its torch or
        comparators, its repeaters and its hoppers -- changes at the same
        ticks to the same states, its ``facing`` aside, in all eight frames:
        one wave a case, the pulls at the same ticks, for the rules and for
        the twins alike."""
        for rule, sample, case_id, _ in lever_clocks():
            with self.subTest(case=case_id):
                seen = set()
                for record in records_of(case_id, "run"):
                    changes, uses = wave(*trace_of(GROUP1[rule], record))
                    seen.add((tuple(sorted(changes.items())), uses))
                self.assertEqual(len(records_of(case_id, "run")), 8)
                self.assertEqual(len(seen), 1)

    def test_hopper_clocks_eight_frames_tick_its_hoppers_in_both_orders(self):
        """HopperClock's two hoppers stand level, so a placed structure
        ticks them in ``(y, x, z)`` order of the turned layout
        (``StructureTemplate.buildInfoList``, javap 26.3): A before B in
        some of the eight frames and B before A in the others. Each sample
        ran in both orders, and its wave is one across all eight frames
        (:meth:`test_one_set_of_measures_across_all_eight_frames`): the
        tick order moves nothing it does, as the rule's docstring argues
        from the bytecode."""
        compiled = compiled_cases()
        for sample, case_id, _, _, _ in cases_by_rule()["HopperClock"]:
            with self.subTest(case=case_id):
                orders = set()
                for facing, mirrored in FRAMES:
                    case = compiled[(case_id, facing, mirrored, "run")]
                    (index,) = [i for i, step in enumerate(case.local.steps)
                                if isinstance(step, Sample)]
                    turned = dict(zip(case.local.steps[index].cells(),
                                      case.scenario.steps[index].cells()))
                    a, b = turned[HopperClock.A], turned[HopperClock.B]
                    self.assertEqual(a[1], b[1])
                    orders.add("A first" if (a[1], a[0], a[2]) < (b[1], b[0], b[2])
                               else "B first")
                self.assertEqual(orders, {"A first", "B first"})

    def test_each_twins_lamp_never_lights(self):
        """Each lever clock's twin -- RepeaterClock's first repeater turned
        round, HopperClock's repeater at ``(-2, 0, -1)`` turned round --
        failed in every frame with its lamp dark at every sampled tick:
        nothing goes round, and nothing locks the second hopper."""
        for rule, sample, case_id, expect in lever_clocks():
            if expect != "fail":
                continue
            lamp = type(sample).LAMP
            for record in records_of(case_id, "run"):
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    changes, _ = wave(*trace_of(GROUP1[rule], record))
                    self.assertEqual(changes[lamp], ((0, (("lit", "false"),)),))


class DaylightClockTests(unittest.TestCase):
    """DaylightClock by day (``circuit()``) and at night (``night()``), and
    its twin, as ``clocks.json`` keeps them."""

    CLOCK = DaylightClock(casing="minecraft:stone")

    def test_its_two_delays_are_2_and_4_in_every_copy(self):
        """``dusk``'s ``repeater_after_beat``, from the detector's change to
        the repeater's, is 2 game ticks, and ``dawn``'s ``lit_after_beat``,
        from the detector's change to the lamp lit, is 4, in every one of
        each frame's ten copies -- its least and its most both that -- as
        the rule's ``REPEATER_AFTER_BEAT`` and ``LIT_AFTER_BEAT`` say (the
        repeater's delay of 2, and the observer's 2 on it)."""
        clock = DaylightClock
        self.assertEqual((clock.REPEATER_AFTER_BEAT, clock.LIT_AFTER_BEAT), (2, 4))
        for case_id, scenario, name, ticks in (
                ("daylight_clock", "dusk", "repeater_after_beat",
                 clock.REPEATER_AFTER_BEAT),
                ("daylight_clock_night", "dawn", "lit_after_beat", clock.LIT_AFTER_BEAT)):
            found = records_of(case_id, scenario)
            self.assertEqual(len(found), 8)
            for record in found:
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    self.assertEqual((record["verdict"], record["held"],
                                      record["runs"]["copies"]), ("pass", 10, 10))
                    self.assertEqual(record["measures"][name], ticks)
                    self.assertEqual(record["spread"][name], [ticks, ticks])

    def test_pulse_and_over_fall_within_their_bounds_as_spreads(self):
        """``dusk``'s ``pulse``, the lamp lit, and ``over``, the lamp dark
        again, are counted from the clock's change, which the detector's
        20-tick beat follows by chance, so each is a spread and no measure
        in any frame: ``pulse`` within ``LIT_AFTER_BEAT`` to ``BEAT +
        LIT_AFTER_BEAT``, 4 to 24, and ``over`` within ``DARK_AFTER_BEAT`` to
        ``BEAT + DARK_AFTER_BEAT``, 10 to 30, in every frame."""
        clock = DaylightClock
        bounds = {"pulse": (clock.LIT_AFTER_BEAT, clock.BEAT + clock.LIT_AFTER_BEAT),
                  "over": (clock.DARK_AFTER_BEAT, clock.BEAT + clock.DARK_AFTER_BEAT)}
        for record in records_of("daylight_clock", "dusk"):
            with self.subTest(frame=(record["facing"], record["mirrored"])):
                self.assertFalse(record["deterministic"])
                for name, (low, high) in bounds.items():
                    self.assertNotIn(name, record["measures"])
                    least, most = record["spread"][name]
                    self.assertTrue(low <= least <= most <= high, (name, least, most))

    def assertLeftAs(self, case_id, scenario, snapshot, laid, then):
        """Each record of ``case_id``'s ``scenario`` -- which keeps no
        trace, a pass whose copies differ by chance -- says its
        ``snapshot`` stands as ``then`` lays it, ``laid`` being the circuit
        it was written as: every copy held, its wake changed nothing, its
        ``Unchanged`` after the wake found the snapshot again, and what the
        game changed of ``laid`` by then is the played properties alone
        (``build_changes`` none), each of which the scenario's ``Expect``
        steps before the snapshot pin; so the snapshot is ``laid`` with
        those values set, which must be ``then``'s every cell. One thing
        this does not cover: the probe's ``_play`` passes over a cell whose
        block became another block, so such a cell would show in neither
        ``played`` nor ``build_changes``. No piston stands in the clock and
        nothing in it changes a block into another, and the record holds
        nothing better, since the probe keeps no snapshot of a pass whose
        copies differ by chance."""
        steps = next(s for s in self.CLOCK.scenarios() + self.CLOCK.night_scenarios()
                     if s.name == scenario).steps
        names = [step.name if isinstance(step, Snapshot) else None for step in steps]
        pinned: dict = {}
        for step in steps[:names.index(snapshot)]:
            if isinstance(step, Expect) and step.props:
                pinned.setdefault(step.at, {}).update(dict(step.props))
        found = records_of(case_id, scenario)
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                self.assertEqual((record["verdict"], record["held"], record["trace"],
                                  record["wake_changes"], record["build_changes"]),
                                 ("pass", 10, None, 0, {}))
                played = {(block, prop) for block, props in record["played"].items()
                          for prop in props}
                stood = {}
                for cell, state in laid.blocks.items():
                    props = dict(state.properties)
                    for block, prop in played:
                        if state.name == block:
                            self.assertIn(prop, pinned.get(cell, {}),
                                          f"{block}'s {prop} is played and no Expect "
                                          f"pins it at {cell}")
                            props[prop] = pinned[cell][prop]
                    stood[cell] = BlockState(state.name, props)
                self.assertEqual(stood, dict(then.blocks))
                self.assertTrue(played)

    def test_dusk_leaves_it_as_night_lays_it_and_dawn_as_circuit_lays_it(self):
        """``dusk``'s ``night`` snapshot is ``night()``'s cells, and
        ``dawn``'s ``day`` is ``circuit()``'s: the two layouts are one
        machine at two times. The two scenarios keep no trace, so what is
        held is what their records say of every copy
        (:meth:`assertLeftAs`): the detector's power and the repeater's
        ``powered`` the only play, each pinned by the scenario -- 11 and
        on at dusk, 0 and off at dawn -- and nothing of the build moved.
        ``night()`` and ``circuit()`` differ in those two cells alone."""
        day, night = self.CLOCK.circuit(), self.CLOCK.night()
        differ = {cell for cell in set(day.blocks) | set(night.blocks)
                  if day.blocks.get(cell) != night.blocks.get(cell)}
        self.assertEqual(differ, {DaylightClock.DETECTOR, DaylightClock.REPEATER})
        self.assertEqual(dict(day.block_entities), dict(night.block_entities))
        self.assertLeftAs("daylight_clock", "dusk", "night", day, night)
        self.assertLeftAs("daylight_clock_night", "dawn", "day", night, day)

    def test_its_untraced_records_are_passed_over_by_the_play_they_teach_none_of(self):
        """``dusk`` and ``dawn`` keep no trace, so a reader walking every
        record's outcomes -- ``tests/test_item_runs.py``'s ``taught``,
        which finds each play its ``TAUGHT`` pins -- passes over them
        (``VendoredJudgment.traced``), and loses nothing by it: what every
        copy played is in each record, the detector's power and the
        repeater's ``powered``, none of the plays ``TAUGHT`` pins."""
        for case_id, scenario in (("daylight_clock", "dusk"),
                                  ("daylight_clock_night", "dawn")):
            found = records_of(case_id, scenario)
            self.assertEqual(len(found), 8)
            for record in found:
                with self.subTest(case=case_id, frame=(record["facing"], record["mirrored"])):
                    judgment = vendored_judgment("clocks", case_id, record["facing"],
                                                 record["mirrored"], scenario)
                    self.assertIs(judgment.traced(), judgment)
                    self.assertEqual((judgment.outcomes, judgment.recorded), ((), "pass"))
                    played = {(block, prop) for block, props in record["played"].items()
                              for prop in props}
                    self.assertEqual(played, {("minecraft:daylight_detector", "power"),
                                              ("minecraft:repeater", "powered")})
                    self.assertFalse(played & set(TAUGHT))

    def test_the_twin_fails_at_pulse_in_every_frame(self):
        """The twin, its observer watching north, a quarter turn off, fails
        ``dusk`` in every frame and every copy, first at ``pulse``: the
        repeater turns at the detector's change, 2 ticks on, and no lamp
        lights."""
        found = records_of("daylight_clock_twin", "dusk")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=(record["facing"], record["mirrored"])):
                self.assertEqual((record["verdict"], record["held"]), ("fail", 0))
                self.assertEqual(record["measures"]["repeater_after_beat"], 2)
                self.assertEqual((record["measures"]["pulse"], record["spread"]["pulse"]),
                                 (None, [None, None]))
                first = record["failures"][0]
                self.assertEqual(first["scenario"], "dusk")
                self.assertTrue(first["expect"].startswith("pulse at "), first["expect"])


class NightLightsTests(unittest.TestCase):
    """NightLights of one lamp and of five, as ``lights.json`` keeps them."""

    def test_its_detector_reads_11_at_midnight_and_6_at_night(self):
        """At the clock's 18000 the inverted detector stands at 11, and at
        13000, the game's own ``night`` marker, at 6, in each frame's
        ``night`` snapshot -- the sky light level 4 and 9 under open sky,
        inverted -- with every lamp lit; at noon every lamp is dark and the
        detector at 0. Read off the trace each record keeps, judged again,
        in every frame of both samples."""
        times = {"midnight": NightLights.MIDNIGHT, "night": NightLights.NIGHT}
        self.assertEqual({name: power for name, (_, power) in times.items()},
                         {"midnight": 11, "night": 6})
        for sample, case_id, _, _, expect in cases_by_rule()["NightLights"]:
            if expect != "pass":
                continue
            for scenario, (_, power) in sorted(times.items()):
                for record in records_of(case_id, scenario):
                    with self.subTest(case=case_id, scenario=scenario,
                                      frame=(record["facing"], record["mirrored"])):
                        cells = snapshot_of(*trace_of("lights", record), "night")
                        detector = cells[NightLights.DETECTOR]
                        self.assertEqual(
                            (detector.name, detector.properties.get("inverted"),
                             detector.properties.get("power")),
                            ("minecraft:daylight_detector", "true", str(power)))
                        self.assertEqual({cells[cell].properties.get("lit")
                                          for cell in sample.lamp_cells}, {"true"})
            for record in records_of(case_id, "noon"):
                with self.subTest(case=case_id, scenario="noon",
                                  frame=(record["facing"], record["mirrored"])):
                    cells = snapshot_of(*trace_of("lights", record), "rest")
                    self.assertEqual(cells[NightLights.DETECTOR].properties.get("power"),
                                     "0")
                    self.assertEqual({cells[cell].properties.get("lit")
                                      for cell in sample.lamp_cells}, {"false"})


class SliceMetTests(unittest.TestCase):
    """The observer and the daylight detector, which no rig holds, met in
    the game where ``SLICE_MET`` says."""

    def test_each_part_no_rig_holds_is_met_by_the_rules_slice_met_names(self):
        """For each of the two kinds ``SLICE_MET`` names, the rules whose
        passing records show the game doing that part's work after the
        wake -- an observer's ``powered``, a detector's ``power`` -- are
        exactly the rules it names: the observer ObserverTap's alone (a
        DaylightClock's observer pulses before any observation after its
        wake), the detector NightLights' and DaylightClock's. Each rule it
        names passes in all eight frames, and every one of its layouts
        holds the part. So the parts stand held to the game, as S3 left
        them promised."""
        self.assertLessEqual(set(SLICE_PARTS), set(SLICE_MET))
        for kind, (block, prop) in sorted(SLICE_PARTS.items()):
            with self.subTest(kind=kind):
                showing = set()
                for family in sorted(set(GROUP1.values())):
                    for record in raw(family):
                        if record["verdict"] == "pass" and \
                                prop in (record["played"] or {}).get(block, ()):
                            showing.add(owner()[record["rule"]])
                self.assertEqual(showing, set(SLICE_MET[kind]))
                for rule in SLICE_MET[kind]:
                    for _, case_id, circuit, _, expect in cases_by_rule()[rule]:
                        self.assertIn(block, {s.name for s in circuit.blocks.values()},
                                      case_id)
                        if expect == "pass":
                            self.assertEqual(
                                {(r["facing"], r["mirrored"]) for r in records_of(case_id)
                                 if r["verdict"] == "pass"}, set(FRAMES), case_id)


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
        the two that ask of the observer and the daylight detector, and the
        two that ask of the trapdoor, among them, each pair vendored by
        ``python tools/probe_redstone.py --version 26.3`` on 2026-11-30, and
        the three that ask of the lectern and the waxed copper bulb after
        them. The code names nineteen, the two that ask of the note block
        last, and ``NEW_SWEEPS``, the probe's allowance for a sweep the
        committed fixture does not hold yet, named those two until the run
        that vendored them and was empty after it: held in both states, so
        that emptying it moves nothing here.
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
        self.assertIn("sensor_update", held)
        self.assertIn("sensor_settle", held)


if __name__ == "__main__":
    unittest.main()
