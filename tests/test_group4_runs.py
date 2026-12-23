"""What the game did with the core set's fourth group, the flying machine and
the display, as the probe vendored it: two rules, each with its twin, in all
eight frames, and the six tilings the flying machine's run recorded.

``tools/probe_machines.py`` ran each family in the game's own test server,
``flyers`` on 2026-12-01 and ``displays`` finishing on 2026-12-02, and
vendored what each copy did under ``fixtures/machines/``:
``flyers.json``, FlyingMachine level, up and down, in slime and in honey, at
distances 1, 2 and 3, and the level slime machine's twin at 3 (``--family
flyers``); and ``displays.json``, SevenSegment on stone and its twin
(``--family displays``). Every record read here through a trace is judged
again from that trace, against the case the code compiles now, by
``tests/test_probe_machines.py``'s ``vendored_judgment``, once a process and
shared with ``PinTests``. Nothing here starts the game; the fixtures and
``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, at every hash class and
  sixteen seamed residues, run in 26.4 at DataVersion 5136 with the shipped
  bench; every rule passing in every frame, every copy holding, its wake
  changing nothing; every twin failing, no copy holding.
* ``FlyerTests``: every flying machine record held in all 2,720 copies with
  one trace, each ``Still`` of its ``trip`` at ``4 + 10 d`` ticks and 4 more
  for the leg the top lever's push back starts, as :func:`legs` writes it
  out and ``FlyingMachine.arithmetic`` works it out; what it played; the
  twin failing at ``out_1`` in every copy, its lead half one block out and
  its trailing half never pulled.
* ``DisplayTests``: every read of the digit -- code 0 at rest and the
  sixteen flips of its Gray path -- each lamp lit or dark as :data:`DIGITS`
  writes the seven-segment digits out, in every copy, with one trace, each
  read :data:`displays.SETTLE` ticks after its lever; the twin failing at
  the read at rest, code 0, before any lever is used, segment ``g`` lit.
* ``PlayTests``: the shipped play table as the third group left it: the
  two families played a lever's ``powered`` and a lamp's ``lit``, which it
  held already.
* ``TilingTests``: ``proven.TILINGS`` holding eleven tilings -- the third
  group's five (``tests/test_group3_runs.py``) and the flying machine's six,
  one a heading and sticky block, each at distances 1, 2 and 3, each count
  the sample the catalog runs, each frame the turned tiling the code makes,
  and no twin among them; every flyer record carrying its circuit's tiling
  keys, and the twins' and the display's none.
* ``TiledTests``: a distance-8 sample of each heading ``tiled`` under the
  shipped tables at an interior site in all eight frames, ``static`` at a
  seamed one with its refusal naming the shifts onto an interior site, and
  written ``tiled`` from a worksite's builder.
"""

from __future__ import annotations

import functools
import json
import os
import unittest

from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import displays
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.displays import SevenSegment
from heaton_voxel.craft.build.machines.flying import FlyingMachine
from heaton_voxel.craft.build.machines.proof import refuse_proof
from heaton_voxel.craft.build.machines.scenario import FRAMES, Expect, Still, Use
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.craft.worksite import Worksite

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group3_runs.py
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

#: The fourth group's two rules, by the family each is vendored in.
GROUP4 = {"FlyingMachine": "flyers", "SevenSegment": "displays"}

#: The two families, and how many records each holds: every case of every
#: sample, its twin's beside it, in eight frames, one record a scenario --
#: the flying machine's eighteen samples and its one twin; the digit and
#: its twin.
FAMILIES = {"flyers": 152, "displays": 16}

#: Every layout of both holds a piston or dust, so every copy stood at
#: every hash class and sixteen seamed residues, two launches of five
#: repeats.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The flying machine's samples: each heading and sticky block at each
#: distance the catalog asks the game of.
HEADINGS = ("level", "up", "down")
STICKIES = ("slime", "honey")
DISTANCES = (1, 2, 3)

#: A leg of the flight, written out here from DESIGN.md 4.1 and never read
#: from the code or the fixture: 2 ticks from the lever to the first pulse,
#: 10 a block, 2 for the last pulse against the stop, and 4 more for the leg
#: the top lever's push back starts, since the lamp it stands over goes
#: dark on a tick scheduled 4 on -- ``back_2`` resting low, ``out_2``
#: resting high.
FIRST, PER_BLOCK, LAST, LAMP_DARK = 2, 10, 2, 4
TOP_PUSHED_BACK = {"level": None, "up": "back_2", "down": "out_2"}

#: The twin's case: the level slime machine at distance 3, its lead half's
#: piston plain.
TWIN = "flying_machine_level_slime_3_twin"

#: The twin's ``out_1``, as the run measured it in every copy: still 10
#: ticks after the lever, the lead half one block out and the trailing half
#: never pulled, where the machine is still at 34.
TWIN_OUT_1 = 10

#: What a seven-segment digit lights, the digits 0 to 9 as the segments
#: ``a`` (top), ``b`` (upper right), ``c`` (lower right), ``d`` (bottom),
#: ``e`` (lower left), ``f`` (upper left) and ``g`` (middle) draw them, and
#: 10 to 15 as 2 to 7, the decoder not testing the 8 lever where the 4 or
#: the 2 is set (DESIGN.md 4.2): written out here, never read from the code.
DIGITS = {0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg", 5: "acdfg",
          6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg"}
DIGITS.update({code: DIGITS[code - 8] for code in range(10, 16)})

#: The cyclic Gray path the digit's scenario flips through, one lever a
#: step, written out here.
GRAY = (0, 1, 3, 2, 6, 7, 5, 4, 12, 13, 15, 14, 10, 11, 9, 8, 0)

#: The display's lamps by their name in a trace's record.
LAMP = "minecraft:redstone_lamp"
LEVER = "minecraft:lever"


def legs(heading: str, d: int) -> dict:
    """``{Still name: ticks}`` for a flying machine of ``heading`` at
    distance ``d``, from :data:`FIRST`, :data:`PER_BLOCK`, :data:`LAST`
    and :data:`LAMP_DARK`."""
    leg = FIRST + PER_BLOCK * d + LAST
    return {name: leg + (LAMP_DARK if name == TOP_PUSHED_BACK[heading] else 0)
            for name in ("out_1", "back_1", "out_2", "back_2")}


def _samples(rule: str) -> tuple:
    entry, = [found for found in catalog.RULES if found.rule == rule]
    return tuple(catalog.samples(entry))


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the fourth group's two rules, each sample's cases in the
    catalog's order, built once a process."""
    return {rule: tuple((sample, case_id, circuit, scenarios, expect)
                        for sample in _samples(rule)
                        for case_id, circuit, scenarios, expect in sample.cases())
            for rule in GROUP4}


@functools.lru_cache(maxsize=None)
def owner() -> dict:
    """``{case id: catalog rule}`` for every case of the two."""
    return {case_id: rule for rule, made in cases_by_rule().items()
            for _, case_id, _, _, _ in made}


@functools.lru_cache(maxsize=None)
def sample_of() -> dict:
    """``{case id: the sample value that makes it}``."""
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
    family = GROUP4[owner()[case_id]]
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


def step_index(failure) -> int:
    """The scenario step a failure of an unnamed ``Expect`` names,
    ``expect #i``."""
    word, number = failure.step.split(" #")
    assert word == "expect", failure.step
    return int(number)


class RecordTests(unittest.TestCase):
    """The two families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id and its one scenario, in all eight frames --
        each record pinned to the unturned circuit it was compiled from,
        positional, at every class and sixteen seamed residues, standing
        2,720 copies."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1)
                for facing, mirrored in FRAMES:
                    wanted[GROUP4[rule]].add((case_id, facing, mirrored, scenarios[0].name))
        self.assertEqual(set(owner().values()), set(GROUP4))
        self.assertEqual(len(owner()), 19 + 2)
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
                         record["positional"], record["classes"], len(record["seams"]),
                         case.family, case.positional),
                        (pins[record["rule"]], case.placed, POSITIONAL_COPIES, True,
                         "all", pm.SEAMS, family, True), record["rule"])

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
        frames, every copy holding, its wake changing nothing, with one
        trace; every twin's failed, no copy holding, with one trace. Its
        verdicts, read off the fixture and the shipped table alike, are one
        a frame in ``FRAMES`` order, each naming its scenario, run in 26.4
        at DataVersion 5136, two launches of five repeats, at every class
        and sixteen seamed residues -- so a rule's sample written at an
        interior site of a 26.4 world is ``run``."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP4[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8)
                    for record in found:
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"]),
                            (expect, POSITIONAL_COPIES if expect == "pass" else 0, 0,
                             True))
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, POSITIONAL_COPIES,
                             POSITIONAL_COPIES if expect == "pass" else 0, True, 0))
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
                                 verdict.launches, verdict.repeats, verdict.classes,
                                 len(verdict.seams), verdict.positional),
                                (case_id, family, expect,
                                 tuple(s.name for s in scenarios), GAME, DATA_VERSION,
                                 pm.LAUNCHES, pm.REPEATS, proven.ALL_CLASSES,
                                 pm.SEAMS, True))
        self.assertEqual(sorted(twins), [TWIN, "seven_segment_twin"])


def flyers() -> dict:
    """``{(heading, sticky, distance): FlyingMachine}``, the catalog's
    eighteen samples."""
    return {(sample.heading, sample.sticky, sample.distance): sample
            for sample in _samples("FlyingMachine")}


class FlyerTests(unittest.TestCase):
    """FlyingMachine and its twin as ``flyers.json`` keeps what the game
    did with them."""

    def test_the_samples_are_three_headings_in_slime_and_honey_at_one_to_three(self):
        self.assertEqual(sorted(flyers()), sorted(
            (heading, sticky, d) for heading in HEADINGS for sticky in STICKIES
            for d in DISTANCES))

    def test_every_still_is_the_arithmetic_in_every_copy(self):
        """Every flying machine record, in all eight frames: held in all
        2,720 copies with one trace, no spread, its four ``Still``s --
        ``out_1``, ``back_1``, ``out_2``, ``back_2`` -- at :func:`legs`'
        ticks, which are ``FlyingMachine.arithmetic``'s too, in the record
        and in its trace judged again; what it played a lever's
        ``powered`` and, upright, the lamp's ``lit`` its top observer
        watches, and nothing of the build."""
        for (heading, sticky, d), sample in flyers().items():
            wanted = legs(heading, d)
            self.assertEqual(dict(sample.arithmetic()), wanted)
            self.assertEqual(sample.measures(), {"trip": wanted})
            found = records_of(f"flying_machine_{heading}_{sticky}_{d}")
            self.assertEqual(len(found), 8)
            for record in found:
                with self.subTest(heading=heading, sticky=sticky, d=d,
                                  frame=frame_of(record)):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["deterministic"],
                         record["groups"], record["spread"], record["measures"]),
                        ("pass", POSITIONAL_COPIES, True, None, None, wanted))
                    self.assertIsNotNone(record["trace"])
                    judgment = judged("flyers", record)
                    self.assertEqual(len(judgment.digests), 1)
                    self.assertEqual(judgment.measures, wanted)
                    self.assertIsNone(judgment.spread)
                    played = {LEVER: ["powered"]}
                    if heading != "level":
                        played[LAMP] = ["lit"]
                    self.assertEqual((record["played"], record["build_changes"]),
                                     (played, {}))
                    self.assertEqual((judgment.played, judgment.build_changes),
                                     (played, {}))

    def test_the_twin_fails_at_out_1_in_every_copy(self):
        """The twin, the level slime machine at 3 with its lead half's
        piston plain, failed in each of the eight frames with no copy
        holding and one trace: still :data:`TWIN_OUT_1` ticks after the
        launch lever, where the machine is still at 34 -- the lead half one
        block out, the trailing half never pulled -- and first failing at
        the reads of ``out_1``, the first ``Expect`` after that ``Still``
        and before the recall lever is used: the engine is not at the far
        dock."""
        sample = flyers()[("level", "slime", 3)]
        self.assertEqual(sample.cases()[1][0], TWIN)
        self.assertEqual(legs("level", 3)["out_1"], 34)
        found = records_of(TWIN)
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["deterministic"],
                     len(record["groups"]), record["groups"][0]["copies"]),
                    ("fail", 0, True, 1, POSITIONAL_COPIES))
                self.assertEqual(record["measures"]["out_1"], TWIN_OUT_1)
                case = compiled_of(record)
                steps = case.local.steps
                still = next(i for i, step in enumerate(steps)
                             if isinstance(step, Still) and step.name == "out_1")
                recall = next(i for i, step in enumerate(steps)
                              if i > still and isinstance(step, Use))
                reads = [i for i in range(still + 1, recall)
                         if isinstance(steps[i], Expect)]
                self.assertTrue(reads)
                judgment = judged("flyers", record)
                self.assertEqual(len(judgment.outcomes), 1)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    self.assertEqual(outcome.measures["out_1"], TWIN_OUT_1)
                    first = outcome.failures[0]
                    self.assertEqual((first.scenario, first.kind), ("trip", "assertion"))
                    self.assertIn(step_index(first), reads)
                    self.assertEqual(first.cell, steps[step_index(first)].at)
                    self.assertEqual(record["failures"][0]["expect"].split(" at ")[0],
                                     first.step)


def digit() -> SevenSegment:
    """The catalog's one sample of the digit."""
    sample, = _samples("SevenSegment")
    return sample


@functools.lru_cache(maxsize=None)
def segment_at() -> dict:
    """``{local lamp cell: segment}``."""
    return {cell: segment for segment, cell in SevenSegment.LAMPS.items()}


def reads(record: dict, trace: dict) -> list:
    """``[(tick, {segment: lit}), ...]``: each read of the digit's seven
    lamps a trace records, in tick order, each record's lamp named by the
    ``Expect`` step its label names, ``_expect_<i>``, in the case's own
    unturned scenario."""
    steps = compiled_of(record).local.steps
    found: dict = {}
    for tick, kind, data in trace["events"]:
        if kind != "record":
            continue
        index = int(data["label"][len("_expect_"):])
        step = steps[index]
        assert isinstance(step, Expect), data["label"]
        block, _, props = data["state"].partition("[")
        assert block == LAMP, data["state"]
        lit = {"lit=true]": True, "lit=false]": False}[props]
        found.setdefault(tick, {})[segment_at()[step.at]] = lit
    return sorted(found.items())


def uses(trace: dict) -> list:
    """The ticks of a trace's ``use`` events, in order."""
    return [tick for tick, kind, _ in trace["events"] if kind == "use"]


class DisplayTests(unittest.TestCase):
    """SevenSegment and its twin as ``displays.json`` keeps what the game
    did with them."""

    def test_the_sample_is_one_digit_on_stone_showing_the_digits(self):
        """The catalog's one sample, on stone; its table the digits
        :data:`DIGITS` writes out and its Gray path :data:`GRAY`, each flip
        one lever."""
        sample = digit()
        self.assertEqual(sample.casing.name, "minecraft:stone")
        self.assertEqual(dict(sample.TABLE), DIGITS)
        self.assertEqual(sample.GRAY, GRAY)
        for before, after in zip(GRAY, GRAY[1:]):
            self.assertEqual(bin(before ^ after).count("1"), 1)
        self.assertEqual(sorted(GRAY[:-1]), list(range(16)))

    def test_every_read_is_the_table_at_rest_and_at_all_sixteen_flips(self):
        """Every record of the digit, in all eight frames, held in all
        2,720 copies with one trace, measuring nothing; and that trace,
        read here lamp by lamp, holds seventeen reads of all seven lamps --
        code 0 at rest, then each code of the Gray path, each read
        :data:`displays.SETTLE` ticks after the lever that sets it -- every
        lamp lit exactly where :data:`DIGITS` lights its segment. A read
        that caught a lamp blinking through its state would have left
        another trace in some copy."""
        settle = SevenSegment.SETTLE
        self.assertEqual(settle, displays.SETTLE)
        self.assertGreaterEqual(settle, 20)
        found = records_of("seven_segment")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["deterministic"],
                     record["groups"], record["spread"], record["measures"],
                     record["wake_changes"]),
                    ("pass", POSITIONAL_COPIES, True, None, None, {}, 0))
                self.assertEqual((record["played"], record["build_changes"]),
                                 ({LEVER: ["powered"], LAMP: ["lit"]}, {}))
                judgment = judged("displays", record)
                self.assertEqual(len(judgment.digests), 1)
                trace = judgment.traces[record["trace"]]
                read = reads(record, trace)
                levers = uses(trace)
                self.assertEqual(len(read), 17)
                self.assertEqual(len(levers), 16)
                for (tick, lamps), code in zip(read, GRAY):
                    self.assertEqual(lamps, {segment: segment in DIGITS[code]
                                             for segment in "abcdefg"}, (tick, code))
                for (tick, _), lever in zip(read[1:], levers):
                    self.assertEqual(tick, lever + settle)
                self.assertLess(read[0][0], levers[0] + 1)

    def test_the_twin_fails_at_the_read_at_rest_code_0(self):
        """The twin, segment ``g``'s output block glass, failed in each of
        the eight frames with no copy holding and one trace: first at the
        read at rest, code 0, before any lever is used -- segment ``g``'s
        lamp lit where code 0 leaves it dark -- and at every later read
        that leaves ``g`` dark."""
        g = SevenSegment.LAMPS["g"]
        found = records_of("seven_segment_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["deterministic"],
                     len(record["groups"]), record["groups"][0]["copies"]),
                    ("fail", 0, True, 1, POSITIONAL_COPIES))
                steps = compiled_of(record).local.steps
                first_use = next(i for i, step in enumerate(steps)
                                 if isinstance(step, Use))
                judgment = judged("displays", record)
                trace = judgment.traces[record["groups"][0]["trace"]]
                self.assertEqual(len(judgment.outcomes), 1)
                for outcome in judgment.outcomes:
                    self.assertFalse(outcome.held)
                    first = outcome.failures[0]
                    self.assertLess(step_index(first), first_use)
                    self.assertEqual((first.cell, first.found),
                                     (g, f"{LAMP}[lit=true]"))
                    self.assertLessEqual(first.tick, uses(trace)[0])
                    dark = [code for code in GRAY if "g" not in DIGITS[code]]
                    self.assertEqual(
                        sum(1 for failure in outcome.failures if failure.cell == g),
                        len(dark))
                    for failure in outcome.failures:
                        self.assertEqual((failure.cell, failure.found),
                                         (g, f"{LAMP}[lit=true]"))
                read = reads(record, trace)
                self.assertEqual(len(read), 17)
                self.assertTrue(all(lamps["g"] for _, lamps in read))
                for (_, lamps), code in zip(read, GRAY):
                    self.assertEqual({s: lit for s, lit in lamps.items() if s != "g"},
                                     {s: s in DIGITS[code] for s in "abcdef"})


class PlayTests(unittest.TestCase):
    """What the fourth group's runs taught the shipped play table: nothing
    new."""

    def test_the_play_table_stands_as_the_third_group_left_it(self):
        """``proven.PLAYED`` holds the seventeen entries the third group
        left (``tests/test_group3_runs.py``'s ``PlayTests``), and beside
        them only those groups after this one added (its
        ``PLAYED_LATER``); every passing record of ``flyers`` and
        ``displays`` played a lever's ``powered``, and some a lamp's
        ``lit`` -- both entries the table already held."""
        self.assertEqual(set(proven.PLAYED) - group3.PLAYED_LATER,
                         group3.PLAYED_BEFORE | {group3.CANE})
        seen: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                if record["verdict"] != "pass":
                    continue
                for block, properties in record["played"].items():
                    seen.setdefault(block, set()).update(properties)
        self.assertEqual(seen, {LEVER: {"powered"}, LAMP: {"lit"}})
        for block, properties in seen.items():
            self.assertLessEqual(properties, set(proven.PLAYED[block]))


#: The flying machine's six tilings, by heading and sticky block.
TILED = tuple((heading, sticky) for heading in HEADINGS for sticky in STICKIES)


class TilingTests(unittest.TestCase):
    """``proven.TILINGS`` as the fourth group's runs composed it, and the
    tiling keys of every record of the two families."""

    def test_the_shipped_table_holds_the_flyers_six_tilings_among_thirteen(self):
        """Thirteen tilings: the third group's five (its own test holds them),
        the flying machine's six, one for each heading and sticky block,
        each keyed by its samples' tiling digest, which distances 1, 2 and
        3 share; each count the layout of the sample the catalog runs at
        it; each frame the turned tiling the code makes; no unit holding an
        item -- and the later track's group 6's two, the toggle row's and
        the latch row's, every count of each a layout of the ``flipflops``
        or ``memories`` family (``tests/test_group6_runs.py`` holds them).
        Counted over the families named up to group 6, never as the whole
        table, so a tiling a later group vendors -- group 7's -- moves
        nothing here. No twin is among them: the flying machine's twin and
        the digit's declare no tiles, and neither's layout is a count of
        any."""
        named = probe_tests.FAMILIES_BEFORE_GROUP6 | set(probe_tests.GROUP6_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if {verdict.family for _, pin in tiling.counts
                    for verdict in proven.VERDICTS[pin]} <= named}
        self.assertEqual(len(upto), 13)
        keys = set()
        for heading, sticky in TILED:
            with self.subTest(heading=heading, sticky=sticky):
                made = [flyers()[(heading, sticky, d)] for d in DISTANCES]
                one = made[0].circuit()
                digest = one.tiling_digest()
                self.assertEqual({sample.circuit().tiling_digest() for sample in made},
                                 {digest})
                self.assertEqual([sample.circuit().tiles.count for sample in made],
                                 list(DISTANCES))
                tiling = proven.TILINGS[digest]
                self.assertEqual(tiling.counts, tuple(
                    (d, sample.circuit().layout_digest())
                    for d, sample in zip(DISTANCES, made)))
                self.assertEqual(tiling.placed, tuple(
                    (facing, mirrored, one.turned(Frame((0, 0, 0), facing,
                                                        mirrored=mirrored))
                     .placed_tiling_digest()) for facing, mirrored in FRAMES))
                self.assertEqual(tiling.fillings, ())
                keys.add(digest)
        self.assertEqual(len(keys), 6)
        theirs = {made[0].circuit().tiling_digest()
                  for made, _ in group3.tiled_samples().values()}
        self.assertEqual(len(theirs), 5)
        self.assertFalse(keys & theirs)
        self.assertLessEqual(keys | theirs, upto)
        later = upto - keys - theirs
        self.assertEqual(len(later), 2)
        for digest in sorted(later):
            with self.subTest(tiling=digest):
                families = {verdict.family for _, pin in proven.TILINGS[digest].counts
                            for verdict in proven.VERDICTS[pin]}
                self.assertTrue(families)
                self.assertLessEqual(families, {"flipflops", "memories"})
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in (TWIN, "seven_segment", "seven_segment_twin"):
            circuit = next(circuit for made in cases_by_rule().values()
                           for _, found, circuit, _, _ in made if found == case_id)
            self.assertIsNone(circuit.tiles, case_id)
            self.assertNotIn(circuit.layout_digest(), counted, case_id)

    def test_every_flyer_record_carries_its_circuits_tiling_keys(self):
        """Every record of a flying machine carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its distance and no
        filling a unit -- and the twin's and every record of the digit
        none."""
        circuits = {case_id: circuit for made in cases_by_rule().values()
                    for _, case_id, circuit, _, _ in made}
        carried = 0
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(family=family, rule=record["rule"],
                                  frame=frame_of(record)):
                    circuit = circuits[record["rule"]]
                    found = tuple(record.get(key) for key in
                                  ("tiling", "placed_tiling", "tiles", "items"))
                    if circuit.tiles is None:
                        self.assertEqual(found, (None,) * 4)
                        continue
                    turned = circuit.turned(Frame((0, 0, 0), record["facing"],
                                                  mirrored=record["mirrored"]))
                    self.assertEqual(found, (
                        circuit.tiling_digest(), turned.placed_tiling_digest(),
                        sample_of()[record["rule"]].distance, []))
                    carried += 1
        # The eighteen samples in eight frames; not the twin's eight, nor
        # the digit's sixteen.
        self.assertEqual(carried, 18 * 8)


def _listed_shifts(shifts) -> str:
    """Shifts in the words a refusal lists them in: ``(3, 0, 0), (-1, 0,
    0) or (0, 2, 0)``."""
    words = [str(shift) for shift in shifts]
    return words[0] if len(words) < 2 else f"{', '.join(words[:-1])} or {words[-1]}"


class TiledTests(MachineSceneCase):
    """A flying machine of each heading at distance 8, which no run made,
    under the shipped tables: ``tiled`` at an interior site, ``static`` at
    a seamed one."""

    #: The floor block under its local (0, 0, 0), on the scene's top course
    #: of stone, at an interior site in every frame at distance 8, and in
    #: the middle of the scene, so that what a machine's play reaches stays
    #: inside the chunks the scene holds.
    AT = (16, FLOOR, 16)

    #: The frame each heading is written in, so that between them a turn
    #: each way is written, one mirrored.
    WRITE_FRAMES = {"level": ("east", False), "up": ("west", True),
                    "down": ("north", False)}

    @staticmethod
    def seamed(made, facing: str, mirrored: bool) -> tuple:
        """``(origin, placed)``: ``made`` placed in ``(facing, mirrored)``
        at a seamed site, the frame's origin moved along x until its footprint's low corner's
        hash, low sixteen bits, is 0xFFFF, which leaves no room for the
        footprint before the carry. The hash is linear in x, so the move is
        worked out rather than searched for."""
        origin = (0, FLOOR, 16)
        placed = made.turned(Frame(origin, facing, mirrored=mirrored))
        word = sc.position_hash(*placed.corner()) & 0xFFFF
        dx = (0xFFFF - word) % 0x10000
        if dx > 0x8000:
            dx -= 0x10000
        origin = (dx, FLOOR, 16)
        return origin, made.turned(Frame(origin, facing, mirrored=mirrored))

    def test_each_heading_at_distance_8_is_tiled_at_an_interior_site(self):
        """Each heading, in slime and in honey, at distance 8, placed at
        :attr:`AT` in each of the eight frames: an interior site, no
        verdict pins its layout, and the shipped tables prove it
        ``tiled``, its distances 1, 2 and 3 each having passed at that
        frame. Distance 3 at the same site is ``run``."""
        for heading, sticky in TILED:
            made = FlyingMachine(8, heading=heading, sticky=sticky)
            self.assertEqual(made.circuit().tiles.count, 8)
            self.assertEqual(sc.verdicts(made.circuit().layout_digest()), ())
            ran = FlyingMachine(3, heading=heading, sticky=sticky)
            for facing, mirrored in FRAMES:
                with self.subTest(heading=heading, sticky=sticky,
                                  frame=(facing, mirrored)):
                    placed = made.turned(Frame(self.AT, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertIsNotNone(found.site_class)
                    self.assertEqual((found.level, found.game, found.reason),
                                     ("tiled", GAME, ""), str(found))
                    placed = ran.turned(Frame(self.AT, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertEqual((found.level, found.reason), ("run", ""), str(found))

    def test_each_heading_at_distance_8_is_static_at_a_seamed_site(self):
        """Each heading at distance 8 at a seamed site, in each of the
        eight frames: ``static``, reason ``site``, its words naming the
        shifts onto an interior site (``scenario.nearest_interior``), and
        the writer's refusal of it saying so; moved by the first shift it
        names, it is ``tiled``."""
        for heading in HEADINGS:
            made = FlyingMachine(8, heading=heading)
            for facing, mirrored in FRAMES:
                with self.subTest(heading=heading, frame=(facing, mirrored)):
                    origin, placed = self.seamed(made, facing, mirrored)
                    low, high = placed.box(volume=False)
                    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
                    self.assertEqual(low, placed.corner())
                    self.assertIsNone(sc.site_class(low, size))
                    shifts = sc.nearest_interior(low, size)
                    self.assertTrue(shifts)
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertEqual((found.level, found.reason, found.site_class),
                                     ("static", "site", None), str(found))
                    words = f"moved by {_listed_shifts(shifts)} it stands on an interior site"
                    self.assertIn(words, found.why)
                    with self.assertRaises(Refused) as caught:
                        refuse_proof(found, "run", "machine 'flying machine'")
                    self.assertIn(words, str(caught.exception))
                    moved = made.turned(Frame(tuple(a + b for a, b in zip(origin, shifts[0])),
                                              facing, mirrored=mirrored))
                    self.assertEqual(moved.corner(),
                                     tuple(a + b for a, b in zip(low, shifts[0])))
                    self.assertIsNotNone(sc.site_class(moved.corner(), size))
                    self.assertEqual(shipped_proof(moved, facing, mirrored).level, "tiled")

    def test_each_heading_at_distance_8_is_written_tiled(self):
        """Each heading in slime at distance 8, written by
        ``Builder.machine`` from a worksite's builder under the shipped
        tables, with ``allow_destruction=True``, in one frame each: proof
        ``tiled``, every cell as planned, its rest verified, and
        ``finish()`` finding nothing of it."""
        for heading, (facing, mirrored) in self.WRITE_FRAMES.items():
            with self.subTest(heading=heading, frame=(facing, mirrored)):
                made = FlyingMachine(8, heading=heading)
                directory, save = self.scene()
                site = Worksite.open(directory, (-16, -16), (47, 47),
                                     name=f"flyer-{heading}")
                b = site.builder()
                placed = made.turned(Frame(self.AT, facing, mirrored=mirrored))
                result = b.machine(placed, doorstep=placed.world_cell(made.doorstep),
                                   allow_destruction=True)
                self.assertEqual(result.proof.level, "tiled", str(result.proof))
                planned = placed.world_cells()
                self.assertEqual(result.written + result.already, len(planned))
                for cell, state in planned.items():
                    self.assertEqual(site.save.get_block(*cell).canonical(), state, cell)
                self.assertEqual(placed.verify(site.save, at_rest=True, motion=True), [])
                finished = b.finish()
                self.assertEqual((finished.machines, finished.machines_not_at_rest),
                                 ([], []))


if __name__ == "__main__":
    unittest.main()
