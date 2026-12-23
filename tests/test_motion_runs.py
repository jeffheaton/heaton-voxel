"""What the game did with pistons, as the probe vendored it: the 50 piston
rigs, RetractableBridge and its twin, PistonDoor(2, 2) and its twin, the
two bench cases phase 3 added, and the motion model replayed over every
pose the game brought still.

``tools/probe_machines.py --all`` ran every family in the game's own test
server and vendored what each copy did under ``fixtures/machines/``:
``motion.json``, the piston rigs of ``rigs.motion_cases()``, each at all
256 hash classes and 16 seamed residues in each of ten executions;
``pistons.json``, RetractableBridge -- a sticky piston lifting one block
into the gap of a walkway, and pulling it back -- and its twin, whose
piston is not sticky, in all eight frames; ``doors.json``, PistonDoor --
a doorway two wide and two high shut by four sticky pistons at the pull
of a lever, and opened by its push back -- and its twin, whose lower west
piston is not sticky, in all eight frames, which ``python
tools/probe_machines.py --version 26.3 --family doors`` vendored on
2026-11-29 and ``--version 26.4 --all`` vendored again in 26.4; and in
``bench.json`` the race
of two pistons for the cell between them, decided by the order a sticky
piston's pull clears the cells it leaves (``bench.clear_order``), and a
hopper race whose side hoppers stand apart along x and z both
(``bench.ticker_race_2``). Every record read here is judged again from
the trace it keeps, against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, the judgment
``PinTests`` holds each record to, made once a process; so a number held
here is what the game's trace says, never a record taken on the strength
of its digest. Nothing here starts the game.

* ``MotionRigTests``: the 50 records, each the rig ``rigs.motion_cases()``
  builds now; each rig passing and each twin failing in every copy, at
  every class and sixteen residues, one trace; the wake each asked; the
  measures the jar's arithmetic gives -- a stroke settles three ticks after
  its lever, and a pose is read one tick on -- and the travels every trace
  shows at every pose, each ``rigs.MOTION_TRAVELS``'s; and each twin's
  first failure in every copy the step, cell and finding
  ``rigs.MOTION_TWIN_FAILS`` names, read as gate 3 reads it.
* ``HeldReplayTests``: each travel the game refused (``rigs.MOTION_HELD``)
  is a ``Blocked`` of the motion model, with the table's reason and cell,
  over the layout the game was handed, and its partner's a ``PushSet``;
  and the game's poses show the first going nowhere and the second out.
* ``BridgeRunTests``: the bridge passing in all eight frames and its twin
  failing in all eight, every copy, measured 3 ticks out and 3 back; the
  deck a moving piston a tick after the lever in every copy; the twin's
  first failure in every copy the deck left out after its retraction; its
  travels; and the shipped table's verdict at each frame.
* ``DoorRunTests``: the door passing in all eight frames and its twin
  failing in all eight, every copy, measured 3 ticks shut and 3 open; the
  upper west doorway cell a moving piston a tick after the lever in every
  copy; the twin's first failure in every copy its lower west leaf left in
  the doorway once it opened; the four declared strokes as the travels
  every record shows, all four pistons out by ``shut`` and back by
  ``back``, 128 in all; and the shipped table's verdict at each frame.
* ``ModelReplayTests``: every pose of every trace of the three families
  replayed through ``motion.resolve`` and ``motion.apply`` -- 79 travels of
  the rigs, 32 of the bridge and 128 of the door -- with the model leaving
  every cell they move as the game left it; and gate 8 itself silent over
  every record, its account each run's own line.
* ``ClearRaceTests``: ``bench.clear_order`` varied, two traces, every copy
  won by the piston the map order of the cells its pull vacated names.
* ``TickerRace2Tests``: ``bench.ticker_race_2`` passing in all eight
  frames, every copy's middle hopper taking the item of the side hopper
  first in ``(y, x, z)`` order, four frames of them ones where ``(y, z,
  x)`` names the other.
* ``MotionPlayTests``: the shipped play table's entries for the pistons,
  ``extended`` alone and each shown by a named record's trace, and none for
  an arm or a moving piston.

:func:`travels_of` reads a record's travels for a test of a rule's declared
strokes.
"""

from __future__ import annotations

import functools
import json
import os
import unittest
from unittest import mock

from heaton_voxel.craft import motion
from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.build.machines import catalog, proven, rigs
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.layout import state_text
from heaton_voxel.craft.build.machines.pistons import PistonDoor, RetractableBridge
from heaton_voxel.craft.build.machines.scenario import FRAMES, Expect, Pulse, Still

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_item_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_probe_machines as probe_tests
else:
    import test_probe_machines as probe_tests

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

#: The two family fixtures phase 3 vendored, the door's beside them, and
#: the bench's.
MOTION = os.path.join(MACHINES, "motion.json")
PISTONS = os.path.join(MACHINES, "pistons.json")
DOORS = os.path.join(MACHINES, "doors.json")
BENCH = os.path.join(MACHINES, "bench.json")

#: Every positional case's copies: 256 interior classes and 16 seamed
#: residues an execution, two launches of five repeats.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: A piston's cell in every motion rig, the rigs' ``HERE``.
HERE = (0, 0, 0)

#: The ticks a stroke takes from the stimulus to the box going still, both
#: ways: the lever's use queues the piston's block event, run a tick on,
#: which sets a moving piston in each destination; the moving piston adds
#: half a stroke a tick and sets its block down on the tick after it
#: reaches the end (``PistonMovingBlockEntity``, ``TICKS_TO_EXTEND`` 2;
#: javap 26.3). So a lever at t gives the settled blocks at t + 3.
STROKE = 3

#: RetractableBridge as the catalog's sample builds it, on stone with a
#: smooth stone deck: the rule whose cases ``pistons.json`` records.
BRIDGE = next(instance for entry in catalog.RULES if entry.rule == "RetractableBridge"
              for instance in catalog.samples(entry))

#: PistonDoor(2, 2) as the catalog's sample builds it, on stone with smooth
#: stone leaves: the rule whose cases ``doors.json`` records.
DOOR = next(instance for entry in catalog.RULES if entry.rule == "PistonDoor"
            for instance in catalog.samples(entry))


@functools.lru_cache(maxsize=None)
def records(path: str) -> tuple:
    """Every case of a family fixture as ``scenario.read_cases`` reads it,
    the file read once a module."""
    return sc.read_cases(path)


@functools.lru_cache(maxsize=None)
def raw(path: str) -> dict:
    """A family fixture as JSON, parsed once a module: read, never
    changed."""
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def family_of(path: str) -> str:
    return os.path.basename(path)[:-len(".json")]


def judged(path: str, record):
    """``record``'s judgment from its own traces, made once a process
    (``vendored_judgment``), refused by name where it keeps none."""
    return vendored_judgment(family_of(path), record.rule, record.facing, record.mirrored,
                             record.scenario_name).traced()


def case_of(record):
    """The case the code compiles now for ``record``."""
    return compiled_cases()[(record.rule, record.facing, record.mirrored,
                             record.scenario_name)]


def travels_of(rule: str, facing: str = "south", mirrored: bool = False) -> tuple:
    """The travels ``motion.json``, ``pistons.json`` or ``doors.json``
    records for the case of ``rule`` at ``(facing, mirrored)``: ``((pose,
    (((x, y, z), word), ...)), ...)`` in the scenario's local cells, each
    pose the game brought still with the travels it showed since the pose
    before (``CaseRecord.travels``). An ``AssertionError`` names a case the
    three fixtures do not record once, and one recorded with no travels: a
    test of a rule's declared strokes is never handed nothing to hold them
    to."""
    found = [record for path in (MOTION, PISTONS, DOORS) for record in records(path)
             if (record.rule, record.facing, record.mirrored) == (rule, facing, mirrored)]
    if len(found) != 1:
        raise AssertionError(f"motion.json, pistons.json and doors.json hold {len(found)} "
                             f"records of "
                             f"{rule} facing {facing}{', mirrored' if mirrored else ''}, "
                             f"and a case is recorded once")
    record, = found
    if record.travels is None:
        raise AssertionError(f"the record of {rule} facing {facing} holds no travels")
    return record.travels


def normal(travels) -> tuple:
    """Travels as tuples, each pose's in ``(y, z, x)`` order of its cells."""
    return tuple((pose, tuple(sorted(((tuple(cell), word) for cell, word in seen),
                                     key=lambda entry: (entry[0][1], entry[0][2],
                                                        entry[0][0]))))
                 for pose, seen in travels)


def first_failures(judgment) -> list:
    """The first failure of every trace the judgment holds that did not
    hold, read as gate 3 reads a twin's: ``(step, cell, what it found)``,
    a wake's words, which it keeps in what it asked, where it found
    nothing (``probe_machines._twin_said``)."""
    return [(outcome.failures[0].step, outcome.failures[0].cell,
             pm._twin_said(outcome.failures[0]))
            for outcome in judgment.outcomes if not outcome.held]


def measures_by_the_jar(rig) -> dict:
    """What each named measure of a motion rig comes to by the jar's
    arithmetic: a named ``Still`` after a lever is :data:`STROKE` where the
    pose it brings still shows a travel (``rigs.MOTION_TRAVELS``) and 0
    where nothing moved, and None where no lever came before it, since a
    first reading that is already the box at rest after the wake measures
    nothing; a named assertion with no window is read a tick on, at the
    snapshot after that ``Still``."""
    poses = dict(rigs.MOTION_TRAVELS[rig.id])
    found: dict = {}
    still = None
    stimulus = False
    for index, step in enumerate(rig.steps):
        verb = step[0]
        if verb == "use":
            stimulus, still = True, None
        elif verb == "still":
            pose = next(later[1] for later in rig.steps[index + 1:]
                        if later[0] == "snapshot")
            still = (STROKE if poses[pose] else 0) if stimulus else None
            if len(step) == 3:
                found[step[2]] = still
        elif verb in ("block", "expect") and len(step) == 5 and step[3] == 0:
            found[step[4]] = None if still is None else still + 1
    return found


class MotionRigTests(unittest.TestCase):
    """The 50 piston rigs as ``motion.json`` keeps what the game did."""

    @classmethod
    def setUpClass(cls):
        cls.rigs = {rig.id: rig for rig in rigs.motion_cases()}
        cls.found = {record.rule: record for record in records(MOTION)}

    def test_the_fixture_holds_each_rig_once_facing_south_as_it_is_built_now(self):
        """Fifty records, one a rig of ``rigs.motion_cases()`` and none
        else, each facing south unmirrored, scenario ``rig``, run in 26.4,
        its pin and placed digest the rig's circuit's as it is built now,
        and the shipped table's verdict for it the record's."""
        self.assertEqual(len(records(MOTION)), 50)
        self.assertEqual(sorted(self.found), sorted(self.rigs))
        for rule, record in sorted(self.found.items()):
            with self.subTest(rule=rule):
                rig = self.rigs[rule]
                pin = rig.circuit.layout_digest()
                self.assertEqual((record.facing, record.mirrored, record.scenario_name,
                                  record.game, record.pin, record.placed),
                                 ("south", False, "rig", "26.4.1", pin, pin))
                self.assertEqual((record.klass, record.placed_class), (None, None))
                verdict = sc.verdict_for(pin, "south", False)
                self.assertIsNotNone(verdict, rule)
                self.assertEqual((verdict.rule, verdict.family, verdict.outcome,
                                  verdict.positional, verdict.classes, len(verdict.seams),
                                  verdict.game, verdict.data_version),
                                 (rule, "motion", rig.outcome, True, proven.ALL_CLASSES,
                                  pm.SEAMS, "26.4.1", 5141))

    def test_each_rig_held_in_every_copy_and_each_twin_in_none(self):
        """Each rig a pass with every copy holding and each twin a fail
        with none holding -- the record and its trace, judged again, alike
        -- each at all 256 classes and sixteen residues in ten executions,
        and every copy of each leaving one trace: a stroke draws no random
        number that moves a block, and no rig's outcome turns on a site."""
        cases = raw(MOTION)["cases"]
        for record in records(MOTION):
            with self.subTest(rule=record.rule):
                rig = self.rigs[record.rule]
                judgment = judged(MOTION, record)
                held = POSITIONAL_COPIES if rig.outcome == "pass" else 0
                self.assertEqual((record.verdict, record.deterministic, record.copies,
                                  record.held),
                                 (rig.outcome, True, POSITIONAL_COPIES, held))
                self.assertEqual((judgment.verdict, judgment.deterministic,
                                  judgment.copies, judgment.held),
                                 (rig.outcome, True, POSITIONAL_COPIES, held))
                stored, = [case for case in cases if case["rule"] == record.rule]
                self.assertEqual((stored["positional"], stored["classes"],
                                  len(stored["seams"])), (True, "all", pm.SEAMS))

    def test_each_wake_changed_what_its_rig_asks(self):
        """Every rig's wake changed exactly the cells its steps ask -- none
        but for the quasi rig, whose second wake asks the three cells its
        piston's extension moves -- and every twin's none, but for the
        jammed piston's, which its wake set going: the three cells its
        extension moved, which it was built to show."""
        for record in records(MOTION):
            with self.subTest(rule=record.rule):
                rig = self.rigs[record.rule]
                asked = max(step[1] for step in rig.steps if step[0] == "wake")
                wanted = asked if rig.outcome == "pass" else (
                    3 if record.rule == "part_piston_jammed_twin" else 0)
                self.assertEqual((record.wake_changes, judged(MOTION, record).wake_changes),
                                 (wanted, wanted))
        self.assertEqual(max(step[1] for step in self.rigs["part_piston_quasi"].steps
                             if step[0] == "wake"), 3)

    def test_the_measures_are_what_the_jars_arithmetic_gives(self):
        """Every record's measures, and its trace's judged again, are what
        :func:`measures_by_the_jar` works out from the rig's steps and the
        travels its poses show: 3 ticks for a stroke out or back, 4 for
        what a pose reads a tick on, 0 where the piston did not move, and
        None where nothing came before the box went still."""
        for record in records(MOTION):
            with self.subTest(rule=record.rule):
                wanted = measures_by_the_jar(self.rigs[record.rule])
                self.assertEqual(record.measures, wanted)
                self.assertEqual(judged(MOTION, record).measures, wanted)
        self.assertEqual(self.found["part_piston_pushing_east"].measures,
                         {"extended": 3, "pushed": 4, "retracted": 3})

    def test_every_trace_shows_the_travels_the_rig_says_at_every_pose(self):
        """Each record's travels are ``rigs.MOTION_TRAVELS``'s for its rig,
        and so are those of every trace it vendors, its groups' all read
        again here (``probe_machines._trace_travels``), not only the first
        the record keeps: 79 travels over the 50, and 7 poses showing
        none."""
        travels = poses_with_none = 0
        for record in records(MOTION):
            with self.subTest(rule=record.rule):
                wanted = normal(rigs.MOTION_TRAVELS[record.rule])
                self.assertEqual(normal(record.travels), wanted)
                judgment = judged(MOTION, record)
                for digest, trace in sorted(judgment.traces.items()):
                    self.assertEqual(normal(pm._trace_travels(case_of(record), trace)),
                                     wanted, digest[:12])
                travels += sum(len(seen) for _, seen in wanted)
                poses_with_none += sum(1 for _, seen in wanted if not seen)
        self.assertEqual((travels, poses_with_none), (79, 7))

    def test_each_twin_first_fails_where_it_was_built_to_in_every_copy(self):
        """Every trace of every twin that did not hold -- every copy -- first
        fails at the step, on the cell and finding what
        ``rigs.MOTION_TWIN_FAILS`` names, read as gate 3 reads it (a wake's
        words are what it asked); each step before the deciding one held.
        A twin that failed for another reason would show nothing of what it
        was built to show."""
        twins = [record for record in records(MOTION) if record.rule.endswith("_twin")]
        self.assertEqual(len(twins), 25)
        for record in twins:
            with self.subTest(rule=record.rule):
                judgment = judged(MOTION, record)
                step, cell, found = rigs.MOTION_TWIN_FAILS[record.rule]
                wanted = (step, None if cell is None else tuple(cell), found)
                failures = first_failures(judgment)
                self.assertEqual(len(failures), len(judgment.outcomes))
                self.assertEqual(set(failures), {wanted})
        jammed = judged(MOTION, self.found["part_piston_jammed_twin"])
        self.assertEqual(first_failures(jammed)[0][:2], ("the wake", None))


class HeldReplayTests(unittest.TestCase):
    """The travels the game refused, each held to the motion model's
    ``Blocked`` over the layout the game was handed, and its partner's
    travel to a ``PushSet``: the one hold on the model's refusals that the
    game answered, since a refused travel leaves nothing to replay."""

    @staticmethod
    def resolved(rule: str):
        """``(case, piston's cell, motion.resolve's answer)`` for ``rule``'s
        record: the layout as placed -- the state gate 2 held every copy's
        placement to, the record's own pin -- asked whether its one piston
        extends."""
        record, = [r for r in records(MOTION) if r.rule == rule]
        case = case_of(record)
        assert case.pin == record.pin, rule
        start = pm._placed_pose(case, pm._structure_size(case), case.layout)
        bases = [cell for cell, text in sorted(start.cells.items())
                 if text.split("[")[0] in ("minecraft:piston", "minecraft:sticky_piston")]
        assert len(bases) == 1, (rule, bases)
        view = PlanView.of(start.cells, block_entities=start.block_entities)
        return case, record, bases[0], motion.resolve(view, bases[0], extending=True)

    def test_each_refused_travel_is_blocked_where_the_table_says(self):
        """``part_piston_pushes_12_twin`` past the limit at the thirteenth
        block; the piston before obsidian, before a chest and jammed, each
        at the start: a ``Blocked`` with the reason and the local cell
        ``rigs.MOTION_HELD`` gives, and the game's poses show its piston
        going nowhere."""
        self.assertEqual(sorted(rigs.MOTION_HELD), sorted([
            "part_piston_pushes_12_twin", "part_piston_blocked_obsidian",
            "part_piston_blocked_chest", "part_piston_jammed"]))
        for rule, (reason, cell) in sorted(rigs.MOTION_HELD.items()):
            with self.subTest(rule=rule):
                case, record, base, found = self.resolved(rule)
                self.assertEqual(pm.local_cell(case, base), HERE)
                self.assertIsInstance(found, motion.Blocked)
                self.assertEqual((found.reason, pm.local_cell(case, tuple(found.at))),
                                 (reason, tuple(cell)))
                self.assertEqual([seen for _, seen in record.travels],
                                 [()] * len(record.travels))

    def test_each_partner_resolves_and_goes_out(self):
        """The partner of each -- the rig of the thirteen's twin, the twins
        of the other three -- asked the same way, is a ``PushSet``, and the
        game's poses show its piston extending."""
        for rule in sorted(rigs.MOTION_HELD):
            partner = rule[:-len("_twin")] if rule.endswith("_twin") else rule + "_twin"
            with self.subTest(rule=partner):
                case, record, base, found = self.resolved(partner)
                self.assertIsInstance(found, motion.PushSet)
                self.assertIn((HERE, "extend"),
                              [entry for _, seen in record.travels for entry in seen])


class BridgeRunTests(unittest.TestCase):
    """RetractableBridge and its twin, as the game ran them in all eight
    frames and as ``pistons.json`` keeps what it did."""

    PINS = {"retractable_bridge": BRIDGE.circuit().layout_digest(),
            "retractable_bridge_twin": BRIDGE.twin().layout_digest()}

    def by_rule(self, rule: str) -> list:
        return [record for record in records(PISTONS) if record.rule == rule]

    def test_the_fixture_holds_the_bridge_and_its_twin_in_eight_frames_each(self):
        """Sixteen records, the bridge and its twin in each of the eight
        frames, each the case the catalog's sample compiles now --
        scenario ``toggle``, run in 26.4, positional at every class and
        sixteen residues -- and the shipped table's verdict at each frame
        a pass for the bridge and a fail for the twin."""
        self.assertEqual(len(records(PISTONS)), 16)
        self.assertEqual(str(BRIDGE.deck), "minecraft:smooth_stone")
        for rule, pin in self.PINS.items():
            found = self.by_rule(rule)
            self.assertEqual(sorted((r.facing, r.mirrored) for r in found), sorted(FRAMES))
            outcome = "fail" if rule.endswith("_twin") else "pass"
            for record in found:
                with self.subTest(rule=rule, frame=(record.facing, record.mirrored)):
                    case = case_of(record)
                    self.assertEqual((record.pin, record.placed, record.scenario_name,
                                      record.scenario, record.game, record.copies),
                                     (pin, case.placed, "toggle", case.local.digest(),
                                      "26.4.1", POSITIONAL_COPIES))
                    self.assertIsNotNone(record.klass)
                    verdict = sc.verdict_for(pin, record.facing, record.mirrored)
                    self.assertEqual((verdict.rule, verdict.family, verdict.outcome,
                                      verdict.positional, verdict.classes,
                                      len(verdict.seams), verdict.scenarios, verdict.game),
                                     (rule, "pistons", outcome, True, proven.ALL_CLASSES,
                                      pm.SEAMS, ("toggle",), "26.4.1"))

    def test_the_bridge_passes_in_every_frame_three_ticks_out_and_three_back(self):
        """Every copy of the bridge held in each of the eight frames, one
        trace a frame, its wake changing nothing; the deck rose in 3 ticks
        and came back in 3, as the lever feeding the piston through its
        casing makes it -- the stroke's three ticks, both ways -- and the
        twin, whose piston strokes as the bridge's does, measured the same
        before failing."""
        for record in self.by_rule("retractable_bridge") + self.by_rule(
                "retractable_bridge_twin"):
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                judgment = judged(PISTONS, record)
                twin = record.rule.endswith("_twin")
                held = 0 if twin else POSITIONAL_COPIES
                self.assertEqual((record.verdict, record.deterministic, record.held,
                                  record.wake_changes),
                                 ("fail" if twin else "pass", True, held, 0))
                self.assertEqual((judgment.verdict, judgment.held, judgment.copies),
                                 (record.verdict, held, POSITIONAL_COPIES))
                self.assertEqual(record.measures, {"extended": STROKE, "retracted": STROKE})
                self.assertEqual(judgment.measures, record.measures)

    def test_the_deck_is_moving_a_tick_after_the_lever_in_every_copy(self):
        """In every trace of all sixteen -- every copy -- the deck's cell
        held a moving piston a tick after the lever: the ``Expect`` after
        ``mid`` is no failure of any copy, and the ``mid`` snapshot shows
        it, so the game was seen to move the deck and not merely to set it
        down."""
        steps = BRIDGE.scenarios()[0].steps
        index = next(i for i, step in enumerate(steps) if isinstance(step, Expect)
                     and step.block == "minecraft:moving_piston")
        self.assertEqual(steps[index].at, RetractableBridge.DECK)
        for record in records(PISTONS):
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                case = case_of(record)
                judgment = judged(PISTONS, record)
                size = pm._structure_size(case)
                for outcome in judgment.outcomes:
                    self.assertNotIn(f"expect #{index}",
                                     [failure.step for failure in outcome.failures])
                for digest, trace in judgment.traces.items():
                    cells = pm._box_states(trace["snapshots"]["mid"], size)
                    deck, = [cell for cell in cells
                             if pm.local_cell(case, cell) == RetractableBridge.DECK]
                    self.assertEqual(cells[deck].split("[")[0], "minecraft:moving_piston",
                                     digest[:12])

    def test_the_twin_first_fails_with_its_deck_left_out_in_every_copy(self):
        """Every trace of the twin, in each frame -- every copy -- first
        fails at the ``Expect`` of air at the deck's cell after
        ``retracted``, finding the deck block there: a piston that is not
        sticky pushes the deck out and leaves it. Each step before it held:
        the deck rose, and the piston went out and came back."""
        steps = BRIDGE.scenarios()[0].steps
        retracted = next(i for i, step in enumerate(steps)
                         if isinstance(step, Still) and step.name == "retracted")
        index = next(i for i, step in enumerate(steps) if i > retracted
                     and isinstance(step, Expect) and step.at == RetractableBridge.DECK)
        self.assertEqual(steps[index].block, "minecraft:air")
        wanted = (f"expect #{index}", RetractableBridge.DECK, str(BRIDGE.deck))
        found = self.by_rule("retractable_bridge_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged(PISTONS, record)
                failures = first_failures(judgment)
                self.assertEqual(len(failures), len(judgment.outcomes))
                self.assertEqual(set(failures), {wanted})

    def test_each_frame_shows_the_piston_out_and_back(self):
        """In every frame, bridge and twin alike, ``out`` shows the piston
        extending and ``back`` retracting, at the piston's own local cell,
        and nothing else travels: 32 travels in all."""
        wanted = (("out", ((RetractableBridge.PISTON, "extend"),)),
                  ("back", ((RetractableBridge.PISTON, "retract"),)))
        count = 0
        for record in records(PISTONS):
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                self.assertEqual(travels_of(record.rule, record.facing, record.mirrored),
                                 wanted)
                count += sum(len(seen) for _, seen in record.travels)
        self.assertEqual(count, 32)


class DoorRunTests(unittest.TestCase):
    """PistonDoor(2, 2) and its twin, as the game ran them in all eight
    frames and as ``doors.json`` keeps what it did."""

    PINS = {"piston_door": DOOR.circuit().layout_digest(),
            "piston_door_twin": DOOR.twin().layout_digest()}

    def by_rule(self, rule: str) -> list:
        return [record for record in records(DOORS) if record.rule == rule]

    def test_the_fixture_holds_the_door_and_its_twin_in_eight_frames_each(self):
        """Sixteen records, the door and its twin in each of the eight
        frames, each the case the catalog's sample compiles now -- scenario
        ``toggle``, run in 26.4, positional at every class and sixteen
        residues, its casing class carried -- and the shipped table's
        verdict at each frame a pass for the door and a fail for the
        twin."""
        self.assertEqual(len(records(DOORS)), 16)
        self.assertEqual((DOOR.width, DOOR.height, str(DOOR.casing), str(DOOR.leaf)),
                         (2, 2, "minecraft:stone", "minecraft:smooth_stone"))
        self.assertEqual(len(set(self.PINS.values())), 2)
        for rule, pin in self.PINS.items():
            found = self.by_rule(rule)
            self.assertEqual(sorted((r.facing, r.mirrored) for r in found), sorted(FRAMES))
            outcome = "fail" if rule.endswith("_twin") else "pass"
            for record in found:
                with self.subTest(rule=rule, frame=(record.facing, record.mirrored)):
                    case = case_of(record)
                    self.assertEqual((record.pin, record.placed, record.scenario_name,
                                      record.scenario, record.game, record.copies),
                                     (pin, case.placed, "toggle", case.local.digest(),
                                      "26.4.1", POSITIONAL_COPIES))
                    self.assertIsNotNone(record.klass)
                    verdict = sc.verdict_for(pin, record.facing, record.mirrored)
                    self.assertEqual((verdict.rule, verdict.family, verdict.outcome,
                                      verdict.positional, verdict.classes,
                                      len(verdict.seams), verdict.scenarios, verdict.game),
                                     (rule, "doors", outcome, True, proven.ALL_CLASSES,
                                      pm.SEAMS, ("toggle",), "26.4.1"))

    def test_the_door_passes_in_every_frame_three_ticks_shut_and_three_open(self):
        """Every copy of the door held in each of the eight frames, one
        trace a frame, its wake changing nothing; it shut in 3 ticks and
        opened in 3 -- the stroke's three ticks both ways, the lower pistons,
        fed by quasi-connectivity alone, not lagging the upper -- and the
        twin, whose four pistons stroke as the door's do, measured the same
        before failing."""
        for record in self.by_rule("piston_door") + self.by_rule("piston_door_twin"):
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                judgment = judged(DOORS, record)
                twin = record.rule.endswith("_twin")
                held = 0 if twin else POSITIONAL_COPIES
                self.assertEqual((record.verdict, record.deterministic, record.held,
                                  record.wake_changes),
                                 ("fail" if twin else "pass", True, held, 0))
                self.assertEqual((judgment.verdict, judgment.held, judgment.copies),
                                 (record.verdict, held, POSITIONAL_COPIES))
                self.assertEqual(record.measures, {"closed": STROKE, "opened": STROKE})
                self.assertEqual(judgment.measures, record.measures)

    def test_a_doorway_cell_is_moving_a_tick_after_the_lever_in_every_copy(self):
        """In every trace of all sixteen -- every copy -- the upper west
        doorway cell held a moving piston a tick after the lever: the
        ``Expect`` after ``mid`` is no failure of any copy, and the ``mid``
        snapshot shows it, so the game was seen to move the leaf and not
        merely to set it down."""
        steps = DOOR.scenarios()[0].steps
        index = next(i for i, step in enumerate(steps) if isinstance(step, Expect)
                     and step.block == "minecraft:moving_piston")
        self.assertEqual(steps[index].at, (0, 1, 0))
        for record in records(DOORS):
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                case = case_of(record)
                judgment = judged(DOORS, record)
                size = pm._structure_size(case)
                for outcome in judgment.outcomes:
                    self.assertNotIn(f"expect #{index}",
                                     [failure.step for failure in outcome.failures])
                # The cell the compiled scenario asks of, in the turned
                # layout's cells, which the snapshot reads in: found once a
                # case, since a cell's local reading costs a digest.
                moving = case.scenario.steps[index].at
                self.assertEqual(pm.local_cell(case, moving), (0, 1, 0))
                for digest, trace in judgment.traces.items():
                    cells = pm._box_states(trace["snapshots"]["mid"], size)
                    self.assertEqual(cells[tuple(moving)].split("[")[0],
                                     "minecraft:moving_piston", digest[:12])

    def test_the_twin_first_fails_with_its_low_west_leaf_left_in_every_copy(self):
        """Every trace of the twin, in each frame -- every copy -- first
        fails at the ``Expect`` of air at the lower west doorway cell after
        ``opened``, finding the leaf there: a piston that is not sticky
        pushes its leaf into the doorway and leaves it. Each step before it
        held: the door shut, every piston out, and went still again."""
        steps = DOOR.scenarios()[0].steps
        opened = next(i for i, step in enumerate(steps)
                      if isinstance(step, Still) and step.name == "opened")
        low_west = DOOR.circuit().strokes[[s.name for s in DOOR.circuit().strokes]
                                          .index("low_left")]
        index = next(i for i, step in enumerate(steps) if i > opened
                     and isinstance(step, Expect) and step.at == (0, 0, 0))
        self.assertEqual((steps[index].block, low_west.moves),
                         ("minecraft:air", (PistonDoor.HOMES["low_left"],)))
        wanted = (f"expect #{index}", (0, 0, 0), str(DOOR.leaf))
        found = self.by_rule("piston_door_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                judgment = judged(DOORS, record)
                failures = first_failures(judgment)
                self.assertEqual(len(failures), len(judgment.outcomes))
                self.assertEqual(set(failures), {wanted})

    def test_each_frame_shows_the_four_declared_strokes_out_and_back(self):
        """The rule declares four strokes, each piston pushing its one leaf
        from its home into the doorway and declared to return. In every
        frame, door and twin alike, ``shut`` shows the four pistons
        extending and ``back`` the four retracting, at their own local
        cells, and nothing else travels -- the twin's lower west piston
        retracts too, and only leaves its leaf: 8 travels a record, 128 in
        all."""
        strokes = DOOR.circuit().strokes
        self.assertEqual(
            sorted((stroke.name, stroke.piston, stroke.moves, stroke.returns)
                   for stroke in strokes),
            sorted((name, PistonDoor.PISTONS[name], (PistonDoor.HOMES[name],), True)
                   for name in PistonDoor.PISTONS))
        self.assertEqual(DOOR.twin().strokes, strokes)
        poses = [name for _, _, name in DOOR.scenarios()[0].poses()]
        self.assertEqual(poses, ["shut", "back"])
        wanted = normal(((poses[0], [(stroke.piston, "extend") for stroke in strokes]),
                         (poses[1], [(stroke.piston, "retract") for stroke in strokes])))
        count = 0
        for record in records(DOORS):
            with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                self.assertEqual(normal(travels_of(record.rule, record.facing,
                                                   record.mirrored)), wanted)
                count += sum(len(seen) for _, seen in record.travels)
        self.assertEqual(count, 128)


class ModelReplayTests(unittest.TestCase):
    """The suite's own hold on the motion model, from the fixtures alone:
    every pose the game brought still, replayed."""

    def replay(self, path: str) -> int:
        """Every trace of every record of ``path``, its poses replayed in
        order from the layout as placed: between each two, each piston
        whose ``extended`` flipped is asked of ``motion.resolve`` over the
        earlier pose, which must give a ``PushSet``, laid over it by
        ``motion.apply``; then every cell whose block the game changed,
        each travel's own and each the model wrote stands, as a whole
        state, as the game left it. Returns how many travels it replayed."""
        replayed = 0
        for record in records(path):
            case = case_of(record)
            size = pm._structure_size(case)
            pulses = {tuple(step.at) for step in case.scenario.steps
                      if isinstance(step, Pulse)}
            start = pm._placed_pose(case, size, case.layout)
            for digest, trace in sorted(judged(path, record).traces.items()):
                previous = start
                for pose in pm.pose_states(case, trace):
                    with self.subTest(rule=record.rule, frame=(record.facing,
                                                               record.mirrored),
                                      trace=digest[:12], pose=pose.name):
                        self.assertEqual(pose.tick, pose.satisfied + 1)
                        travels = pm.observed_travels(previous.cells, pose.cells)
                        view = PlanView.of(previous.cells,
                                           block_entities=previous.block_entities)
                        written = set()
                        for cell, word in travels:
                            found = motion.resolve(view, cell, extending=word == "extend")
                            self.assertIsInstance(found, motion.PushSet)
                            cells = motion.apply(view, found)
                            written.update(tuple(c) for c in cells)
                            view = view.with_cells(cells)
                        moved = {cell for cell in set(previous.cells) | set(pose.cells)
                                 if previous.cells.get(cell, "minecraft:air").split("[")[0]
                                 != pose.cells.get(cell, "minecraft:air").split("[")[0]}
                        if moved:
                            self.assertTrue(travels, "cells moved with no piston seen")
                        for cell in sorted(moved | written | {c for c, _ in travels}):
                            if cell in pulses:
                                continue
                            model = view.state(cell)
                            self.assertEqual(
                                None if model is None else state_text(model),
                                pm._loaded_text(pose.cells[cell]), cell)
                        replayed += len(travels)
                    previous = pose
        return replayed

    def test_the_rigs_poses_replay_79_travels(self):
        self.assertEqual(self.replay(MOTION), 79)

    def test_the_bridges_poses_replay_32_travels(self):
        self.assertEqual(self.replay(PISTONS), 32)

    def test_the_doors_poses_replay_128_travels(self):
        self.assertEqual(self.replay(DOORS), 128)

    def test_gate_8_is_silent_over_every_record_and_counts_what_the_run_counted(self):
        """``probe_machines.motion_faults``, the gate each run held before
        it vendored anything, over every record of the three families as
        vendored: no fault, and its account the line each run ended with --
        79 travels of the 50 rigs with 7 still poses showing none, 32 of the
        bridge's 16 cases and 128 of the door's 16 -- 239 of 82 in all."""
        lines = {}
        total: dict = {}
        for path in (MOTION, PISTONS, DOORS):
            account: dict = {}
            for record in records(path):
                with self.subTest(rule=record.rule, frame=(record.facing, record.mirrored)):
                    judgment = judged(path, record)
                    faults, travels = pm.motion_faults(
                        _Judged(case_of(record), dict(judgment.traces)), account)
                    self.assertEqual(faults, [])
                    self.assertEqual(travels, record.travels)
            lines[family_of(path)] = pm.account_line(account)
            for key, value in account.items():
                total[key] = total.get(key, 0) + value
        self.assertEqual(lines, {
            "motion": "gate 8: 79 travels of 50 cases replayed, 7 still poses with none",
            "pistons": "gate 8: 32 travels of 16 cases replayed, 0 still poses with none",
            "doors": "gate 8: 128 travels of 16 cases replayed, 0 still poses with none"})
        self.assertEqual(pm.account_line(total),
                         "gate 8: 239 travels of 82 cases replayed, 7 still poses with none")


class _Judged:
    """What gate 8 reads of a judgment: its case and its traces."""

    def __init__(self, case, traces):
        self.case = case
        self.traces = traces


class ClearRaceTests(unittest.TestCase):
    """``bench.clear_order``, the race of two pistons for one cell that the
    order a sticky piston's pull clears the cells it leaves decides."""

    def test_it_varied_two_ways_every_copy_as_the_map_order_says(self):
        """The record ``varies``, every copy holding, in two traces -- the
        piston facing down winning in one and the one facing north in the
        other, 128 classes each -- and every copy's winner, read off its
        trace's sample of the raced cell, the one the map order of the
        cells the pull vacated names at its reference: the upper granite's
        cell first, the piston facing down. ``predict_clear`` says the same
        at every site."""
        record, = [r for r in records(BENCH) if r.rule == "bench.clear_order"]
        stored, = [case for case in raw(BENCH)["cases"]
                   if case["rule"] == "bench.clear_order"]
        judgment = judged(BENCH, record)
        self.assertEqual((record.verdict, record.held, record.copies),
                         ("varies", POSITIONAL_COPIES, POSITIONAL_COPIES))
        self.assertEqual((judgment.verdict, len(judgment.groups), judgment.held),
                         ("varies", 2, POSITIONAL_COPIES))
        size = tuple(stored["size"])
        named = dict(zip(stored["seams"], map(tuple, stored["seam_refs"])))
        # The cells the pull vacates, as the resolver lists them and so as
        # the piston's map is filled: the slime, then the granites on it and
        # south of it, up before south (``addBranchingBlocks``, javap 26.3).
        vacated = ((3, 2, 2), pm._CLEAR_UPPER, pm._CLEAR_SOUTH)
        layout = case_of(record).layout
        self.assertEqual([layout.get_block(*cell).name for cell in vacated],
                         ["minecraft:slime_block", "minecraft:granite", "minecraft:granite"])
        winners, classes = [], []
        for group in judgment.groups:
            winner = pm.clear_winner(judgment.traces[group.trace])
            winners.append(winner)
            sites = []
            for index in sorted(group.classes):
                reference = (4096 + 65536 * (index >> 4) + (index & 15), 0, 0)
                site = sc.hash_class(reference, size)
                self.assertEqual((site.interior, site.index), (True, index))
                sites.append(reference)
            sites += [named[residue] for residue in sorted(group.seams)]
            for reference in sites:
                with self.subTest(winner=winner, reference=reference):
                    cells = [tuple(r + c for r, c in zip(reference, cell))
                             for cell in vacated]
                    granite = next(c for c in sc.map_order(cells) if c != cells[0])
                    said = "down" if granite == cells[1] else "north"
                    self.assertEqual((said, pm.predict_clear(reference)), (winner, winner))
            classes.append(len(group.classes))
        self.assertEqual(sorted(winners), ["down", "north"])
        self.assertEqual(classes, [128, 128])
        self.assertEqual(sum(group.copies for group in judgment.groups), POSITIONAL_COPIES)


class TickerRace2Tests(unittest.TestCase):
    """``bench.ticker_race_2``: two locked hoppers racing for one free slot,
    standing apart along x and z both, so its frames tell the order a
    structure makes its block entities in, ``(y, x, z)``, from ``(y, z,
    x)``."""

    def test_every_copy_took_the_item_first_in_y_x_z_order(self):
        """All eight frames pass with every copy holding, each copy a run of
        its own; in each, the middle hopper's last slot holds the item of
        the side hopper first in ``(y, x, z)`` order of the turned layout
        (``StructureTemplate.buildInfoList``, javap 26.3); and in exactly
        four frames ``(y, z, x)`` would have named the other hopper, so
        the run says x is sorted before z."""
        found = [r for r in records(BENCH) if r.rule == "bench.ticker_race_2"]
        self.assertEqual(sorted((r.facing, r.mirrored) for r in found), sorted(FRAMES))
        differ = 0
        for record in found:
            with self.subTest(frame=(record.facing, record.mirrored)):
                case = case_of(record)
                judgment = judged(BENCH, record)
                self.assertEqual((record.verdict, record.held, record.copies),
                                 ("pass", pm.LAUNCHES * pm.REPEATS,
                                  pm.LAUNCHES * pm.REPEATS))
                self.assertEqual((judgment.verdict, judgment.held), ("pass", record.held))
                middle, sides = pm._race_hoppers(case)
                yxz = sorted(sides, key=lambda cell: (cell[1], cell[0], cell[2]))
                yzx = sorted(sides, key=lambda cell: (cell[1], cell[2], cell[0]))
                self.assertNotEqual(sides[0][0], sides[1][0])
                self.assertNotEqual(sides[0][2], sides[1][2])
                layout = case.layout

                def item(cell):
                    data = layout.block_entities[cell]
                    return str(data["Items"][0]["id"])

                for trace in judgment.traces.values():
                    self.assertEqual(pm.ticker_winner(trace, case), item(yxz[0]))
                self.assertEqual(pm.predict_ticker(case), item(yxz[0]))
                differ += item(yxz[0]) != item(yzx[0])
        self.assertEqual(differ, 4)


class MotionPlayTests(unittest.TestCase):
    """The shipped play table's entries for what a piston does."""

    def test_a_piston_plays_extended_and_its_arm_and_moving_block_nothing(self):
        """A piston's and a sticky piston's entry is ``extended`` alone, each
        shown by a passing rig's trace judged again -- the piston and the
        sticky piston pushing east -- and neither an arm nor a moving
        piston has an entry: what stands in a moving piston's cell while it
        moves is no state of the machine's own to play."""
        for block, rule in (("minecraft:piston", "part_piston_pushing_east"),
                            ("minecraft:sticky_piston", "part_sticky_pushing_east")):
            with self.subTest(block=block):
                self.assertEqual(proven.PLAYED[block], frozenset({"extended"}))
                record, = [r for r in records(MOTION) if r.rule == rule]
                self.assertEqual(record.verdict, "pass")
                self.assertIn((block, "extended"),
                              [pair for outcome in judged(MOTION, record).outcomes
                               for pair in outcome.played])
        for block in ("minecraft:piston_head", "minecraft:moving_piston"):
            self.assertNotIn(block, proven.PLAYED)


class TravelsOfTests(unittest.TestCase):
    """:func:`travels_of`, which a test of a rule's declared strokes reads."""

    def test_it_reads_a_records_travels_and_refuses_a_case_with_none(self):
        self.assertEqual(normal(travels_of("part_piston_pushing_east")),
                         normal(rigs.MOTION_TRAVELS["part_piston_pushing_east"]))
        self.assertEqual(travels_of("retractable_bridge", "west", True)[0][0], "out")
        self.assertEqual(travels_of("piston_door", "east", True)[0][0], "shut")
        for rule, facing in (("lamp_switch", "south"), ("part_piston_pushing_east", "west"),
                             ("no_such_rule", "south")):
            with self.subTest(rule=rule, facing=facing):
                with self.assertRaises(AssertionError) as caught:
                    travels_of(rule, facing)
                self.assertIn(f"hold 0 records of {rule} facing {facing}",
                              str(caught.exception))

    def test_it_refuses_a_record_that_holds_no_travels(self):
        """A record read with no travels -- none in the three fixtures
        today, so one is made here from a real one -- is refused by name
        rather than handed back as nothing to hold a rule's strokes to."""
        real = {path: records(path) for path in (MOTION, PISTONS, DOORS)}
        bare = {path: tuple(record._replace(travels=None)
                            if record.rule == "part_piston_pushing_east" else record
                            for record in found)
                for path, found in real.items()}
        with mock.patch(f"{__name__}.records", side_effect=bare.__getitem__):
            with self.assertRaises(AssertionError) as caught:
                travels_of("part_piston_pushing_east")
        self.assertIn("the record of part_piston_pushing_east facing south holds no travels",
                      str(caught.exception))


if __name__ == "__main__":
    unittest.main()
