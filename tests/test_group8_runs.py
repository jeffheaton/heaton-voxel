"""What the game did with the later track's eighth group, music, fireworks
and bamboo, as the probe vendored it: three rules, in all eight frames, the
seeded run of the three written into one world, and the two signal-model
sweeps of the note block.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/``:
``notes.json``, NoteSequencer's sample tune and its twin (``--family
notes``); ``shows.json``, FireworkShow's sample show and its twin
(``--family shows``); and ``bamboos.json``, BambooFarm at 1, 2, 3 and 7
units and its twin at 1 (``--family bamboos``). Every record read here
through a trace is judged again from that trace, against the case the code
compiles now, by ``tests/test_probe_machines.py``'s ``vendored_judgment``,
once a process and shared with ``PinTests``. Nothing here starts the game;
the fixtures and ``proven.py`` are read, never written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench -- the sequencer and the show one copy an
  execution, holding no dust and no piston, the farm at every hash class
  and sixteen seamed residues; every rule passing in every frame, every
  copy holding, its wake changing nothing; every twin failing, no copy
  holding; what each played; the shipped table holding the group's 72
  verdicts over 9 layouts, 1,493 over 366 in all.
* ``NoteTests``: every beat of the sample tune powered at ``T_k = 2 x
  (after_0 + ... + after_k)`` game ticks after the pull and unpowered
  ``T_k`` after the push back, in every copy (DESIGN.md 4.1); the twin
  silent from beat 4 on.
* ``ShowTests``: every volley of the sample show armed at ``T_k``, a rocket
  fewer at ``T_k + 4`` and disarmed ``T_k`` after the push back, on both
  pulls, in every copy (DESIGN.md 4.2); the twin firing nothing from
  volley 3 on.
* ``BambooTests``: the farm still 3 ticks after each throw of the lever, its
  harvest in the chest inside its window, in every copy (DESIGN.md 4.3); no
  trace kept, a ``Grow`` making it chance; the twin cutting nothing.
* ``NoteSliceTests``: the note block, which no rig holds, met in the game
  where ``tests/test_motion_rigs.py``'s ``SLICE_MET`` says: by
  NoteSequencer's records alone.
* ``TilingTests``: the farm's tiling at counts 1, 2, 3 and 7; sixteen
  tilings over the families named up to the group; the tiling keys every
  record carries.
* ``TiledTests``: the farm of 4, 5 and 6 units, which no run made,
  ``tiled`` under the shipped tables at an interior site in all eight
  frames, and of 5 written ``tiled``.
* ``PlayTests``: the play table at twenty entries, the note block's
  ``powered`` and the dispenser's ``triggered`` new, nothing of bamboo.
* ``SweepTests``: ``fixtures/redstone.json`` holding all nineteen sweeps,
  the note block's two last, and ``NEW_SWEEPS`` empty.
* ``EarlierTests``: the thirty families vendored before the group standing
  as they were in the shipped table.
* ``SeededTests``: ``fixtures/machines/seeded/shows.json``, the seeded run
  the steward's G-4 vendored, judged again over the world
  ``bm.shows_world`` makes now.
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
from unittest import mock

from fixtures import redstone_cases
from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import catalog, proven, stock
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.bamboo import BambooFarm
from heaton_voxel.craft.build.machines.fireworks import FireworkShow
from heaton_voxel.craft.build.machines.music import NoteSequencer
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from heaton_voxel.world import OVERWORLD, MinecraftSave

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group7_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
    from tests.machine_scene import FLOOR, MachineSceneCase
    from tests.test_motion_rigs import SLICE_MET
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests
    from machine_scene import FLOOR, MachineSceneCase
    from test_motion_rigs import SLICE_MET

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

#: The eighth group's three rules, by the family each is vendored in.
GROUP8 = {"NoteSequencer": "notes", "FireworkShow": "shows", "BambooFarm": "bamboos"}

#: The three families, and how many records each holds: every case of every
#: sample, its twin's beside it, in eight frames, one record a scenario --
#: the sequencer's sample tune and its twin; the show's sample show and its
#: twin; the farm at 1, 2, 3 and 7 units and its twin at 1.
FAMILIES = {"notes": 16, "shows": 16, "bamboos": 40}

#: The layouts the group adds to the shipped table, and the verdicts, one a
#: frame: two for the sequencer, two for the show, five for the farm.
LAYOUTS, VERDICTS = 2 + 2 + 5, 8 * (2 + 2 + 5)

#: The shipped table's size before the group: group 7's 1,421 verdicts over
#: 357 layouts (``tests/test_probe_machines.py``), and after it.
BEFORE, AFTER = (1421, 357), (1493, 366)

#: How many tilings the shipped table holds after the group: the fifteen
#: before it and the farm's.
TILINGS = 16

#: The sequencer and the show hold neither dust nor a piston, so each copy
#: stood once an execution, two launches of five repeats, covering every
#: site; the farm holds both, so every copy stood at every hash class and
#: sixteen seamed residues.
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)

#: The twins, each its rule's one.
TWINS = {"note_sequencer_twin", "firework_show_twin", "bamboo_farm_1_twin"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

STONE = "minecraft:stone"
AIR = "minecraft:air"
LEVER = "minecraft:lever"
NOTE_BLOCK = "minecraft:note_block"
DISPENSER = "minecraft:dispenser"
#: What harness H1's self-test ``bench.grow_until_state`` grows, whose
#: ``age`` it taught the play table.
WART = "minecraft:nether_wart"
PISTON = "minecraft:piston"
WIRE = "minecraft:redstone_wire"
BAMBOO_BLOCK = "minecraft:bamboo"

#: What each passing case's record says it played, written out here: the
#: sequencer its lever and its note blocks, the show its lever and its
#: dispensers, and the farm its lever, its pistons and its dust. A twin's
#: names nothing.
_FARM_PLAY = {LEVER: ["powered"], PISTON: ["extended"], WIRE: ["power"]}
PLAYED = {"note_sequencer": {LEVER: ["powered"], NOTE_BLOCK: ["powered"]},
          "firework_show": {DISPENSER: ["triggered"], LEVER: ["powered"]},
          **{f"bamboo_farm_{n}": _FARM_PLAY for n in (1, 2, 3, 7)}}

#: The sample tune's beats, each ``after`` redstone ticks behind the one
#: before, and the sample show's volleys the same, written out here from
#: DESIGN.md 4.1 and 4.2, never read from the code.
TUNE_AFTERS = (1, 2, 4, 3, 6, 1, 8, 5)
SHOW_AFTERS = (2, 3, 5, 4, 7)

#: The ticks each beat and volley changes after the lever, written out from
#: DESIGN.md: 2, 6, 14, 20, 32, 34, 50 and 60 for the tune; 4, 10, 20, 28
#: and 42 for the show, each volley's shot 4 later.
TUNE_TICKS = (2, 6, 14, 20, 32, 34, 50, 60)
SHOW_TICKS = (4, 10, 20, 28, 42)
SHOT = 4

#: The beat whose repeater the sequencer's twin turns round, and the
#: volley whose repeater the show's twin turns round.
TWIN_BEAT, TWIN_VOLLEY = 4, 3

#: The farm's counts the game ran, its stroke -- the box still 3 ticks after
#: each throw of the lever -- and its harvest's window, ``60 + 32 count``
#: ticks after the push back.
UNITS = (1, 2, 3, 7)
STROKE = 3
ROUNDS = 3


def arithmetic(afters) -> tuple:
    """``T_k = 2 x (after_0 + ... + after_k)`` for each beat or volley
    ``k``: DESIGN.md 4.1's tick arithmetic, worked out here."""
    found, total = [], 0
    for after in afters:
        total += after
        found.append(2 * total)
    return tuple(found)


def window(count: int) -> int:
    """The ticks after the push back the farm of ``count`` units' chest
    count waits for its harvest."""
    return 60 + 32 * count


def loose(count: int) -> int:
    """The tick, after the push back, by which every piece of the farm of
    ``count`` units was in its chest in the runs, ``11 + 28 count``
    (DESIGN.md 4.3): each round's ``loose_<r>`` is read then, and the last
    copy's chest count met then."""
    return 11 + 28 * count


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the eighth group's three rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP8:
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
    """``fixtures/machines/<family>.json`` of one of the group's own three
    families as the file holds it, parsed once a process from the bytes
    ``probe_tests.committed`` holds: a test reads it and changes nothing."""
    if family not in FAMILIES:
        raise KeyError(f"{family} is no family of the eighth group: read it "
                       f"through cases_of, which keeps no parsed copy")
    return probe_tests.shipped(f"{family}.json")


def raw(family: str) -> list:
    return document(family)["cases"]


def cases_of(family: str) -> list:
    """Any committed family's records: the group's own three from the copy
    :func:`document` keeps, every other family parsed afresh from the bytes
    ``probe_tests.committed`` holds and dropped once read, so a run of the
    whole suite keeps no second parsed copy of the earlier fixtures."""
    if family in FAMILIES:
        return raw(family)
    return probe_tests.shipped(f"{family}.json")["cases"]


def records_of(case_id: str) -> list:
    """The raw records of ``case_id``, in the fixture's order."""
    family = GROUP8[owner()[case_id]]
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
    family = GROUP8[owner()[case_id]]
    found = []
    for record in records_of(case_id):
        (outcome,) = judged(family, record).outcomes
        found.append([(f.step, f.cell, f.asked, f.found.split("[")[0], f.kind)
                      if f.kind == "assertion" else (f.step, f.kind)
                      for f in outcome.failures])
    return found


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


class RecordTests(unittest.TestCase):
    """The three families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id, its one scenario, in all eight frames -- each
        record pinned to the unturned circuit it was compiled from; the
        sequencer's and the show's not positional, ten copies standing at
        ten classes and no seamed residue, and the farm's positional, at
        every class and sixteen seamed residues, 2,720 copies."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for facing, mirrored in FRAMES:
                    wanted[GROUP8[rule]].add((case_id, facing, mirrored, scenarios[0].name))
        self.assertEqual(set(owner().values()), set(GROUP8))
        self.assertEqual(set(owner()), set(PLAYED) | TWINS)
        self.assertEqual(len(owner()), LAYOUTS)
        self.assertEqual(len(set(pins.values())), LAYOUTS)
        for family, count in FAMILIES.items():
            with self.subTest(family=family):
                found = [(r["rule"], r["facing"], r["mirrored"], r["scenario_name"])
                         for r in raw(family)]
                self.assertEqual(len(found), count)
                self.assertEqual(set(found), wanted[family])
                positional = family == "bamboos"
                for record in raw(family):
                    case = compiled_of(record)
                    self.assertEqual(
                        (record["pin"], record["placed"], record["positional"],
                         case.positional, case.family),
                        (pins[record["rule"]], case.placed, positional, positional,
                         family), record["rule"])
                    if positional:
                        self.assertEqual(
                            (record["runs"]["copies"], record["classes"],
                             len(record["seams"])),
                            (POSITIONAL_COPIES, "all", pm.SEAMS), record["rule"])
                    else:
                        self.assertEqual(
                            (record["runs"]["copies"], len(record["classes"]),
                             record["seams"]),
                            (ONE_A_RUN, ONE_A_RUN, []), record["rule"])
        self.assertEqual({record["scenario_name"] for family in FAMILIES
                          for record in raw(family)}, {"play", "show", "harvest"})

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
        frames, every copy holding, its wake changing nothing -- the
        sequencer and the show with one trace, the farm with none, its
        ``Grow`` making its trace chance -- and every twin's failed, no copy
        holding, its wake changing nothing, one trace. Its verdicts, read
        off the fixture and the shipped table alike, are one a frame in
        ``FRAMES`` order, each run in 26.4 at DataVersion 5136, two
        launches of five repeats, at every class -- so a rule's sample
        written in a 26.4 world, the farm's at an interior site, is
        ``run``."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP8[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            copies = POSITIONAL_COPIES if family == "bamboos" else ONE_A_RUN
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                chance = family == "bamboos" and expect == "pass"
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8)
                    for record in found:
                        held = copies if expect == "pass" else 0
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"]),
                            (expect, held, 0, not chance))
                        case = compiled_of(record)
                        self.assertEqual(pm.trace_by_chance(case), family == "bamboos")
                        if chance:
                            self.assertEqual((record["trace"], record["groups"]),
                                             (None, None))
                            self.assertEqual(judged(family, record).outcomes, ())
                            continue
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, copies, held, True, 0))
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
                                 pm.LAUNCHES, pm.REPEATS, family == "bamboos",
                                 proven.ALL_CLASSES,
                                 pm.SEAMS if family == "bamboos" else 0))
        self.assertEqual(set(twins), TWINS)

    def test_each_passing_record_played_what_its_rule_plays(self):
        """Each passing record names what its copies showed played, as
        :data:`PLAYED` writes it out, and changed nothing of the build -- in
        its trace judged again, where it keeps one; a twin's names
        neither."""
        for family in FAMILIES:
            for record in raw(family):
                with self.subTest(case=record["rule"], frame=frame_of(record)):
                    if record["rule"] in TWINS:
                        self.assertEqual((record["played"], record["build_changes"]),
                                         (None, None))
                        continue
                    self.assertEqual((record["played"], record["build_changes"]),
                                     (PLAYED[record["rule"]], {}))
                    if family == "bamboos":
                        continue
                    judgment = judged(family, record)
                    self.assertEqual((judgment.played, judgment.build_changes),
                                     (PLAYED[record["rule"]], {}))

    def test_the_shipped_table_holds_the_groups_72_verdicts_over_9_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its nine layouts -- each a case of the three families' and pinned by
        one family alone -- and the 1,421 over 357 before them, counted over
        the families named before the group: 1,493 verdicts over 366
        layouts in all, and sixteen tilings."""
        pins = {circuit.layout_digest() for made in cases_by_rule().values()
                for _, _, circuit, _, _ in made}
        self.assertEqual(len(pins), LAYOUTS)
        self.assertEqual(sum(len(proven.VERDICTS[pin]) for pin in pins), VERDICTS)
        self.assertEqual({verdict.family for pin in pins for verdict in proven.VERDICTS[pin]},
                         set(FAMILIES))
        for pin in pins:
            self.assertEqual(len({verdict.family for verdict in proven.VERDICTS[pin]}), 1)
        before = probe_tests.FAMILIES_BEFORE_GROUP8
        self.assertEqual(set(FAMILIES) & before, set())
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before
                   and probe_tests.before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.AFTER_GROUP7, BEFORE)
        self.assertEqual(probe_tests.GROUP8_FAMILIES,
                         {family: (8 * len({record["pin"] for record in raw(family)}),
                                   len({record["pin"] for record in raw(family)}))
                          for family in FAMILIES})
        self.assertEqual(probe_tests.GROUP8_FAMILIES,
                         {"notes": (16, 2), "shows": (16, 2), "bamboos": (40, 5)})
        self.assertEqual(probe_tests.AFTER_GROUP8,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))
        self.assertEqual(probe_tests.AFTER_GROUP8, AFTER)
        self.assertLessEqual(set(FAMILIES), set(probe_tests.FAMILIES))
        # The table harness H1's cascade left, which moved it by its 71
        # self-tests, one verdict a layout: counted over the families named
        # before group 9, which came after it, so a family a later group
        # vendors moves nothing here; its tilings counted the same way.
        self.assertEqual(probe_tests.AFTER_H1, (AFTER[0] + probe_tests.H1_BENCH[0],
                                                AFTER[1] + probe_tests.H1_BENCH[1]))
        upto = {pin: found for pin, found in proven.VERDICTS.items()
                if probe_tests.before_group9(found)}
        self.assertEqual((sum(len(found) for found in upto.values()), len(upto)),
                         probe_tests.AFTER_H1)
        self.assertEqual(len([tiling for tiling in proven.TILINGS.values()
                              if families_of(tiling) <= probe_tests.FAMILIES_BEFORE_GROUP9]),
                         TILINGS)
        self.assertEqual((sum(len(found) for found in proven.VERDICTS.values()),
                          len(proven.VERDICTS)),
                         (probe_tests.SHIPPED_VERDICTS, probe_tests.SHIPPED_LAYOUTS))
        self.assertEqual(len(proven.CLASSES), 2)


class NoteTests(unittest.TestCase):
    """NoteSequencer and its twin as ``notes.json`` keeps what the game did
    with them."""

    def test_the_sample_is_the_designs_tune_on_stone(self):
        """The one sample is :attr:`NoteSequencer.SAMPLE` on stone: eight
        beats at the afters DESIGN.md 4.1 writes, eleven note blocks, a
        chord of two at beat 3 and of three at beat 7; its ticks the
        arithmetic's."""
        (sample,) = {samples()[c] for c in owner() if owner()[c] == "NoteSequencer"}
        self.assertEqual(sample, NoteSequencer(NoteSequencer.SAMPLE, casing=STONE))
        self.assertEqual(tuple(beat.after for beat in sample.tune), TUNE_AFTERS)
        self.assertEqual(arithmetic(TUNE_AFTERS), TUNE_TICKS)
        self.assertEqual(sample.ticks, TUNE_TICKS)
        self.assertEqual([len(cells) for cells in sample.notes],
                         [1, 1, 1, 2, 1, 1, 1, 3])
        self.assertEqual(sample.twin_beat, TWIN_BEAT)
        notes = [part for part in circuits()["note_sequencer"].parts if part.kind == "note"]
        self.assertEqual(len(notes), 11)
        self.assertEqual({part.at for part in notes},
                         {cell for cells in sample.notes for cell in cells})

    def test_every_beat_plays_at_its_tick_and_falls_silent_at_it(self):
        """Every rule record, in all eight frames, measures ``beat_<k>`` and
        ``off_<k>`` at ``T_k`` for each beat, exactly, one trace a frame and
        no spread -- the record, its trace judged again and the rule's own
        ``measures()`` alike."""
        wanted = {**{f"beat_{k}": tick for k, tick in enumerate(TUNE_TICKS)},
                  **{f"off_{k}": tick for k, tick in enumerate(TUNE_TICKS)}}
        self.assertEqual(samples()["note_sequencer"].measures(), {"play": wanted})
        for record in records_of("note_sequencer"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["measures"], record["spread"]), (wanted, None))
                self.assertEqual(judged("notes", record).measures, wanted)

    def test_the_twin_is_silent_from_beat_4_on(self):
        """The twin, its repeater before beat 4 turned round, plays the first
        four beats at the rule's ticks and none after: in every frame the same
        seven failures, the line's note of each of beats 4 to 7 left
        unpowered at its ``beat_<k>``, beat 7's two side notes with it, and
        the turned repeater left powered at ``restored``; its measures past
        beat 3 none."""
        found = failures("note_sequencer_twin")
        self.assertEqual(len(found), 8)
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, found[0])
        notes = samples()["note_sequencer_twin"].notes
        on = "{powered: true}"
        self.assertEqual(found[0][:6], [
            *[(f"beat_{k}", notes[k][0], on, NOTE_BLOCK, "assertion")
              for k in range(TWIN_BEAT, 8)],
            *[(step, cell, on, NOTE_BLOCK, "assertion")
              for step, cell in zip(("expect #21", "expect #22"), notes[7][1:])]])
        self.assertEqual(found[0][6], ("restored", "unchanged"))
        self.assertEqual(len(found[0]), 7)
        wanted = {**{f"beat_{k}": tick if k < TWIN_BEAT else None
                     for k, tick in enumerate(TUNE_TICKS)},
                  **{f"off_{k}": tick if k < TWIN_BEAT else None
                     for k, tick in enumerate(TUNE_TICKS)}}
        for record in records_of("note_sequencer_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(record["measures"], wanted)


class ShowTests(unittest.TestCase):
    """FireworkShow and its twin as ``shows.json`` keeps what the game did
    with them."""

    def test_the_sample_is_the_designs_show_on_stone(self):
        """The one sample is :attr:`FireworkShow.SAMPLE` on stone: five
        volleys at the afters DESIGN.md 4.2 writes, of 1, 1, 3, 2 and 3
        dispensers, each holding 16 rockets; no gap after the first under
        3, so every volley's arming is measured."""
        (sample,) = {samples()[c] for c in owner() if owner()[c] == "FireworkShow"}
        self.assertEqual(sample, FireworkShow(FireworkShow.SAMPLE, casing=STONE))
        self.assertEqual(tuple(volley.after for volley in sample.volleys), SHOW_AFTERS)
        self.assertEqual(arithmetic(SHOW_AFTERS), SHOW_TICKS)
        self.assertEqual(sample.ticks, SHOW_TICKS)
        self.assertEqual(sample.unmeasured, ())
        self.assertEqual([len(cells) for cells in sample.dispensers], [1, 1, 3, 2, 3])
        self.assertEqual({(load.item, load.count) for volley in sample.volleys
                          for load in volley.loads}, {(stock.ROCKET, 16)})

    def test_every_volley_arms_fires_and_disarms_at_its_tick_on_both_pulls(self):
        """Every rule record, in all eight frames, measures on each pull
        ``arm_<k>`` at ``T_k``, ``shot_<k>`` at ``T_k + 4`` and ``off_<k>``
        at ``T_k`` (the second pull's with a ``2``), exactly, one trace a
        frame and no spread -- the record, its trace judged again and the
        rule's own ``measures()`` alike."""
        wanted = {}
        for mark in ("", "2"):
            for k, tick in enumerate(SHOW_TICKS):
                wanted[f"arm{mark}_{k}"] = tick
                wanted[f"shot{mark}_{k}"] = tick + SHOT
                wanted[f"off{mark}_{k}"] = tick
        self.assertEqual(samples()["firework_show"].measures(), {"show": wanted})
        for record in records_of("firework_show"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["measures"], record["spread"]), (wanted, None))
                self.assertEqual(judged("shows", record).measures, wanted)

    def test_the_twin_fires_nothing_from_volley_3_on(self):
        """The twin, its repeater before volley 3 turned round, fires the
        first three volleys at the rule's ticks and none after, on either
        pull: in every frame the same nineteen failures, the first volley
        3's dispenser in the line not armed at ``arm_3``, every dispenser of
        volleys 3 and 4 still holding its 16 rockets; its measures from
        volley 3 on none."""
        found = failures("firework_show_twin")
        self.assertEqual(len(found), 8)
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, found[0])
        dispensers = samples()["firework_show_twin"].dispensers
        each = found[0]
        self.assertEqual(len(each), 19)
        self.assertEqual(each[0], ("arm_3", dispensers[TWIN_VOLLEY][0],
                                   "{triggered: true}", DISPENSER, "assertion"))
        self.assertEqual([f[0] for f in each if not f[0].startswith(("holds", "expect"))],
                         ["arm_3", "shot_3", "arm_4", "shot_4", "arm2_3", "shot2_3",
                          "arm2_4", "shot2_4"])
        late = {cell for cells in dispensers[TWIN_VOLLEY:] for cell in cells}
        self.assertEqual({f[1] for f in each}, late)
        self.assertEqual({f[3] for f in each if f[0].startswith(("shot", "holds"))},
                         {f"holds 16 {stock.ROCKET}"})
        wanted = {}
        for mark in ("", "2"):
            for k, tick in enumerate(SHOW_TICKS):
                early = k < TWIN_VOLLEY
                wanted[f"arm{mark}_{k}"] = tick if early else None
                wanted[f"shot{mark}_{k}"] = tick + SHOT if early else None
                wanted[f"off{mark}_{k}"] = tick if early else None
        for record in records_of("firework_show_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(record["measures"], wanted)


class BambooTests(unittest.TestCase):
    """BambooFarm and its twin as ``bamboos.json`` keeps what the game did
    with them."""

    def test_the_samples_are_1_2_3_and_7_units_on_stone(self):
        """The samples are the farm at :attr:`BambooFarm.UNITS`, 1, 2, 3
        and 7 -- the weak end of one lever's line, 7, run and not argued --
        on stone, and the twin at 1; a farm of 8 is refused, naming the
        arithmetic of its line."""
        found = {case_id: samples()[case_id] for case_id in owner()
                 if owner()[case_id] == "BambooFarm"}
        self.assertEqual(sorted(found), sorted([f"bamboo_farm_{n}" for n in UNITS]
                                               + ["bamboo_farm_1_twin"]))
        self.assertEqual((BambooFarm.UNITS, BambooFarm.MOST), (UNITS, 7))
        for case_id, sample in found.items():
            self.assertEqual(sample.casing.name, STONE)
        with self.assertRaises(NBTError) as raised:
            BambooFarm(8)
        self.assertIn("16 - 2 count", str(raised.exception))

    def test_every_harvest_cuts_at_3_and_reaches_the_chest_inside_its_window(self):
        """Every rule record, in all eight frames, held in all 2,720 copies
        with no trace kept: ``cut_<r>`` and ``back_<r>`` 3 in every copy of
        each of the three rounds, its spread that one number, as the rule's
        ``measures()`` works it out; each harvest's chest count a spread
        inside its window of ``60 + 32 count`` ticks, ending at ``11 + 28
        count``, the tick ``loose_<r>`` is read in every copy."""
        for n in UNITS:
            rule = samples()[f"bamboo_farm_{n}"]
            stroke = {f"{word}_{r}": STROKE for r in range(ROUNDS)
                      for word in ("cut", "back")}
            self.assertEqual(rule.measures(), {"harvest": stroke})
            wanted = {**stroke, **{f"loose_{r}": loose(n) for r in range(ROUNDS)}}
            for record in records_of(f"bamboo_farm_{n}"):
                with self.subTest(n=n, frame=frame_of(record)):
                    self.assertEqual(record["measures"], wanted)
                    spread = record["spread"]
                    self.assertEqual(set(spread), set(wanted)
                                     | {f"chest_{r}" for r in range(ROUNDS)})
                    for name, ticks in wanted.items():
                        self.assertEqual(spread[name], [ticks, ticks], name)
                    for r in range(ROUNDS):
                        least, most = spread[f"chest_{r}"]
                        self.assertLess(least, most)
                        self.assertEqual(most, loose(n))
                        self.assertLessEqual(most, window(n))

    def test_each_record_reads_six_poses_and_holds_no_travel(self):
        """Each rule case's scenario reads six poses, ``out_<r>`` and
        ``home_<r>``, each straight after the ``Still`` of its throw, so
        that gate 8 sees every declared stroke go out and come back; its
        record keeps no trace, so it holds no ``travels``, which are read
        off a vendored trace. The twin's scenario reads none."""
        for n in UNITS:
            for record in records_of(f"bamboo_farm_{n}"):
                with self.subTest(n=n, frame=frame_of(record)):
                    case = compiled_of(record)
                    steps = case.local.steps
                    self.assertEqual([name for _, _, name in case.scenario.poses()],
                                     [f"{word}_{r}" for r in range(ROUNDS)
                                      for word in ("out", "home")])
                    for r in range(ROUNDS):
                        for still, pose in ((f"cut_{r}", f"out_{r}"),
                                            (f"back_{r}", f"home_{r}")):
                            at = next(i for i, step in enumerate(steps)
                                      if getattr(step, "name", None) == still)
                            self.assertEqual(steps[at + 1].name, pose)
                    self.assertNotIn("travels", record)
        for record in records_of("bamboo_farm_1_twin"):
            self.assertEqual(compiled_of(record).scenario.poses(), ())
            self.assertNotIn("travels", record)

    def test_the_twin_cuts_nothing_and_fails_at_the_first_extended(self):
        """The twin, its line one dust short of the lever, failed in each of
        the eight frames with no copy holding and one trace: in every frame
        the same thirteen failures, the first its piston read retracted at
        the first ``extended`` after ``cut_0``, then each round its cut cell
        still bamboo and its chest empty, and ``restored``; its strokes
        measured 0, the box still at once, its chest never counted."""
        found = failures("bamboo_farm_1_twin")
        self.assertEqual(len(found), 8)
        for frame, each in zip(FRAMES, found):
            with self.subTest(frame=frame):
                self.assertEqual(each, found[0])
        each = found[0]
        rule = samples()["bamboo_farm_1_twin"]
        (piston,), (cut,), chest = rule.pistons, rule.cuts, rule.chest
        self.assertEqual(len(each), 13)
        for r in range(ROUNDS):
            self.assertEqual([f[1:] for f in each[4 * r:4 * r + 4]], [
                (piston, "{extended: true}", PISTON, "assertion"),
                (cut, AIR, BAMBOO_BLOCK, "assertion"),
                (chest, f"holds {r + 1} {stock.BAMBOO}", f"holds 0 {stock.BAMBOO}",
                 "assertion"),
                (chest, f"holds {r + 1} of any item", "holds 0 of any item", "assertion")])
            self.assertEqual(each[4 * r + 2][0], f"chest_{r}")
        self.assertEqual(each[0][0].split("#")[0], "expect ")
        self.assertEqual(each[12], ("restored", "unchanged"))
        (harvest,) = rule.twin_scenarios()
        first = int(each[0][0].split("#")[1])
        cut_0 = next(i for i, step in enumerate(harvest.steps)
                     if getattr(step, "name", None) == "cut_0")
        self.assertEqual(first, cut_0 + 1)
        wanted = {**{f"{word}_{r}": 0 for r in range(ROUNDS) for word in ("cut", "back")},
                  **{f"chest_{r}": None for r in range(ROUNDS)},
                  **{f"loose_{r}": window(1) for r in range(ROUNDS)}}
        for record in records_of("bamboo_farm_1_twin"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual((record["verdict"], record["held"],
                                  record["deterministic"], record["measures"]),
                                 ("fail", 0, True, wanted))


class NoteSliceTests(unittest.TestCase):
    """The note block, which no rig holds, met in the game where
    ``SLICE_MET`` says: by NoteSequencer alone."""

    def test_the_note_block_is_met_by_the_sequencers_records_alone(self):
        """Of every passing record of every family vendored, those that
        played a note block's ``powered`` -- a note block doing its work
        after the wake -- are exactly NoteSequencer's, in all eight frames,
        and its layout holds a note block, written by ``Part.note``, at
        every cell its tune names. So ``SLICE_MET``'s ``"note"`` is shown by
        ``notes.json``, as S4 left it promised."""
        self.assertEqual(SLICE_MET["note"], ("NoteSequencer",))
        showing: dict = {}
        for family in probe_tests.FAMILIES:
            for record in cases_of(family):
                if record["verdict"] != "pass":
                    continue
                if "powered" in (record["played"] or {}).get(NOTE_BLOCK, ()):
                    showing.setdefault(family, set()).add(record["rule"])
        self.assertEqual(showing, {"notes": {"note_sequencer"}})
        self.assertEqual({owner()[case_id] for case_id in showing["notes"]},
                         set(SLICE_MET["note"]))
        self.assertEqual({frame_of(r) for r in records_of("note_sequencer")
                          if r["verdict"] == "pass"}, set(FRAMES))
        sample = samples()["note_sequencer"]
        for case_id in ("note_sequencer", "note_sequencer_twin"):
            with self.subTest(case=case_id):
                circuit = circuits()[case_id]
                self.assertEqual(
                    {cell for cell, state in circuit.blocks.items()
                     if state.name == NOTE_BLOCK},
                    {cell for cells in sample.notes for cell in cells})
                self.assertEqual(
                    {part.at for part in circuit.parts if part.kind == "note"},
                    {cell for cells in sample.notes for cell in cells})


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' tiling of the group, the farm's, and the tiling
    keys of every record of the three families."""

    def test_the_farms_tiling_is_counts_1_2_3_and_7_and_4_to_6_share_it(self):
        """Keyed by the farm's tiling digest, which every count from 1 to 7
        shares: each count's pin the layout of the sample the catalog runs
        at it, only ``bamboos`` pinning it; each frame's placed digest the
        turned tiling the code makes; no unit holding an item."""
        made = [(n, BambooFarm(n, casing=STONE).circuit()) for n in UNITS]
        digest = made[0][1].tiling_digest()
        self.assertEqual({circuit.tiling_digest() for _, circuit in made}, {digest})
        self.assertEqual([circuit.tiles.count for _, circuit in made], list(UNITS))
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple((n, circuit.layout_digest())
                                              for n, circuit in made))
        self.assertEqual(families_of(tiling), {"bamboos"})
        one = made[0][1]
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, one.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
             .placed_tiling_digest()) for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, ())
        for n in (4, 5, 6):
            with self.subTest(units=n):
                self.assertEqual(BambooFarm(n, casing=STONE).circuit().tiling_digest(),
                                 digest)

    def test_the_table_holds_sixteen_tilings_one_of_them_the_groups(self):
        """Sixteen tilings of the families named up to this group: the
        fifteen before it, each still held by its own group's test, and the
        farm's, which no twin, sequencer or show is a count of. Counted over
        those families by name, never as the whole table, so a tiling a
        later group vendors moves nothing here."""
        ours = {BambooFarm(1, casing=STONE).circuit().tiling_digest()}
        named = probe_tests.FAMILIES_BEFORE_GROUP8 | set(probe_tests.GROUP8_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        before = {digest for digest, tiling in proven.TILINGS.items()
                  if families_of(tiling) <= probe_tests.FAMILIES_BEFORE_GROUP8}
        self.assertEqual((len(before), len(upto)), (15, TILINGS))
        self.assertEqual(upto - before, ours)
        counted = {pin for tiling in proven.TILINGS.values() for _, pin in tiling.counts}
        for case_id in sorted(TWINS | {"note_sequencer", "firework_show"}):
            with self.subTest(case=case_id):
                self.assertIsNone(circuits()[case_id].tiles)
                self.assertNotIn(circuits()[case_id].layout_digest(), counted)

    def test_every_tiled_record_carries_its_circuits_tiling_keys(self):
        """Every record of a tiled case carries ``tiling``,
        ``placed_tiling``, ``tiles`` and ``items`` -- its tiling digest, the
        turned circuit's at the record's frame, its count and no filling a
        unit -- and the twins', the sequencer's and the show's none."""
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
        # The farm's four counts in eight frames.
        self.assertEqual(carried, 8 * len(UNITS))


class TiledTests(MachineSceneCase):
    """The farm of 4, 5 and 6 units, which no run made, under the shipped
    tables: ``tiled`` at an interior site in every frame; and of 5 written
    ``tiled``."""

    #: The ground block under column 0's east hopper, on the scene's top
    #: course of stone, at an interior site in every frame for every count.
    AT = (20, FLOOR, 20)

    def test_the_farm_of_4_5_and_6_is_tiled_at_an_interior_site(self):
        """Each placed in each of the eight frames at :attr:`AT`: interior,
        no verdict pins its layout, and the shipped tables prove it
        ``tiled``, its tiling's four counts having passed at that frame,
        each farm of 4 to 6 having more signal at its far piston than the
        farm of 7, which the game ran; the farm of 7 at the same site
        ``run``."""
        for n in (4, 5, 6, 7):
            made = BambooFarm(n, casing=STONE)
            self.assertEqual(bool(sc.verdicts(made.circuit().layout_digest())), n == 7)
            for facing, mirrored in FRAMES:
                with self.subTest(units=n, frame=(facing, mirrored)):
                    placed = made.turned(Frame(self.AT, facing, mirrored=mirrored))
                    found = shipped_proof(placed, facing, mirrored)
                    self.assertIsNotNone(found.site_class)
                    self.assertEqual((found.level, found.game, found.reason),
                                     ("run" if n == 7 else "tiled", GAME, ""), str(found))

    def test_the_farm_of_5_is_written_tiled(self):
        """The farm of 5 units, written by ``Builder.machine`` under the
        shipped tables in a 26.4 world, facing west mirrored, its lever's
        walk left out: proof ``tiled``, every cell as planned, its rest
        verified, and ``finish()`` finding it at rest and faultless."""
        made = BambooFarm(5, casing=STONE)
        _, save = self.scene()
        b = Builder(save)
        placed = made.turned(Frame(self.AT, "west", mirrored=True))
        result = b.machine(placed, walk=False)
        self.assertEqual(result.proof.level, "tiled", str(result.proof))
        planned = placed.world_cells()
        self.assertEqual(result.written + result.already, len(planned))
        for cell, state in planned.items():
            self.assertEqual(save.get_block(*cell).canonical(), state, cell)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest), ([], []))


class PlayTests(unittest.TestCase):
    """What the eighth group's runs taught the shipped play table: the note
    block's ``powered`` and the dispenser's ``triggered``, and nothing of
    bamboo."""

    def test_the_play_table_holds_the_note_block_and_dispenser_new(self):
        """``proven.PLAYED`` holds the eighteen entries group 5 left and two
        more: the note block's ``powered``, which every sequencer record
        played, and the dispenser's ``triggered``, which every show record
        played -- both in ``group3.PLAYED_LATER`` -- and the union of what the
        three families' passing records played is in the table; the farm played
        only what the table held before, a lever's, a piston's and a dust's.
        Harness H1's cascade added a twenty-first, nether wart's ``age``, which
        its self-test ``bench.grow_until_state`` played and no machine record
        did. The later track's group 10 added a twenty-second after them, the
        powered rail's ``powered``, which its cart station's runs played, its
        group 15 a twenty-third, the beehive's ``honey_level``, its honey
        station's, and its group 17 a twenty-fourth, the red bed's
        ``occupied``, its iron farm's; this pin sets the three aside."""
        later = {"minecraft:powered_rail", "minecraft:beehive", "minecraft:red_bed"}
        self.assertLessEqual(later, group3.PLAYED_LATER)
        self.assertEqual(len(set(proven.PLAYED) - later), 21)
        self.assertEqual(proven.PLAYED[WART], frozenset({"age"}))
        self.assertIn(WART, group3.PLAYED_LATER)
        bench = probe_tests.shipped_case(probe_tests.shipped("bench.json"),
                                         "bench.grow_until_state")
        self.assertEqual(bench["played"], {WART: ["age"]})
        self.assertEqual([record["rule"] for record in probe_tests.shipped("bench.json")["cases"]
                          if record["verdict"] == "pass" and WART in (record["played"] or {})],
                         ["bench.grow_until_state"])
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        self.assertLessEqual({NOTE_BLOCK, DISPENSER}, group3.PLAYED_LATER)
        self.assertFalse({NOTE_BLOCK, DISPENSER} & group3.PLAYED_BEFORE)
        self.assertEqual((proven.PLAYED[NOTE_BLOCK], proven.PLAYED[DISPENSER]),
                         (frozenset({"powered"}), frozenset({"triggered"})))
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault(block, set()).update(names)
        self.assertEqual(played, {LEVER: {"powered"}, NOTE_BLOCK: {"powered"},
                                  DISPENSER: {"triggered"}, PISTON: {"extended"},
                                  WIRE: {"power"}})
        for block, names in played.items():
            self.assertLessEqual(names, proven.PLAYED[block], block)
        for block in _FARM_PLAY:
            self.assertIn(block, group3.PLAYED_BEFORE)
        # No record of a family before the group played either -- but for
        # harness H1's self-tests, which came after it: a format-4 case's
        # dispenser fires a rocket the end sweep must never see.
        for family in probe_tests.FAMILIES_BEFORE_GROUP8:
            for record in cases_of(family):
                if family == "bench" and record["rule"] not in probe_tests.BENCH_BEFORE_H1:
                    continue
                with self.subTest(family=family, rule=record["rule"]):
                    self.assertFalse({NOTE_BLOCK, DISPENSER} & set(record["played"] or {}))


#: The nineteen sweeps of the signal model, the note block's two last.
NOTE_SWEEPS = ("note_update", "note_settle")
#: The three that ask of the rails, after the note block's, which the later
#: track's group 10 added: the code as it stood after this group is every
#: sweep but these.
RAIL_SWEEPS = ("rail_update", "rail_settle", "rail_turn")
#: The one that asks of the TNT, after the rails', twenty-third and last,
#: which the later track's group 11 added.
TNT_SWEEPS = ("tnt_update",)


class SweepTests(unittest.TestCase):
    """The committed signal-model fixture, holding every sweep."""

    def test_the_committed_fixture_holds_all_nineteen_sweeps(self):
        """``fixtures/redstone.json`` holds the nineteen sweeps the code
        names, in its order, each with cases -- the note block's two,
        ``note_update`` and ``note_settle``, last, vendored by ``python
        tools/probe_redstone.py --version 26.4``, 80 and 72 of their cases
        kept, 4,096 cells and 256 circuits asked -- and ``NEW_SWEEPS`` names
        none of them, so the probe's gate 4 lets none be new. The code names
        three more after them, the rails', which the later track's group 10
        added and vendored, the fixture holding them too: ``NEW_SWEEPS``
        names those three until it is emptied, or none, and this pin sets
        them aside. Since the later track's group 11 the code names one more,
        the TNT's ``tnt_update``, twenty-third and last, which ``NEW_SWEEPS``
        names until the run that vendors it and nothing after: this pin sets
        it aside too, and holds its two states, ``NEW_SWEEPS`` patched."""
        self.assertEqual(redstone_cases.SWEEPS[-len(TNT_SWEEPS):], TNT_SWEEPS)
        self.assertIn(redstone_cases.NEW_SWEEPS, (TNT_SWEEPS, ()))
        code = redstone_cases.SWEEPS[:-len(TNT_SWEEPS)]
        self.assertEqual(len(code), 22)
        self.assertEqual(code[-len(RAIL_SWEEPS):], RAIL_SWEEPS)
        sweeps = code[:-len(RAIL_SWEEPS)]
        self.assertEqual(len(sweeps), 19)
        self.assertEqual(sweeps[-2:], NOTE_SWEEPS)
        self.assertIn("note_settle", redstone_cases.SETTLE_SWEEPS)
        with open(redstone_cases.FIXTURE_REDSTONE, encoding="utf-8") as handle:
            document_ = json.load(handle)
        self.assertEqual((document_["game"], document_["data_version"]), (GAME, DATA_VERSION))
        held = tuple(document_["sweeps"])
        before = tuple(name for name in held if name not in TNT_SWEEPS)
        self.assertEqual(before, sweeps + RAIL_SWEEPS)
        self.assertIn(held, (before, before + TNT_SWEEPS))
        counted = {name: 0 for name in held}
        for case in document_["cases"]:
            counted[case["sweep"]] += 1
        self.assertEqual([name for name, count in counted.items() if not count], [])
        self.assertEqual((counted["note_update"], counted["note_settle"]), (80, 72))
        self.assertEqual((document_["sweeps"]["note_update"]["count"],
                          document_["sweeps"]["note_settle"]["count"]), (4096, 256))
        self.assertEqual(redstone_cases.expected_sweeps(held), held)
        self.assertEqual(redstone_cases.expected_sweeps(()),
                         code + tuple(name for name in TNT_SWEEPS
                                      if name not in redstone_cases.NEW_SWEEPS))
        for new, fixture in ((TNT_SWEEPS, before), ((), before + TNT_SWEEPS)):
            with self.subTest(tnt=new), \
                    mock.patch.object(redstone_cases, "NEW_SWEEPS", new):
                self.assertEqual(redstone_cases.expected_sweeps(fixture), fixture)


class EarlierTests(unittest.TestCase):
    """The thirty families vendored before the group, as they stood."""

    def test_the_thirty_families_before_stand_as_they_were(self):
        """The thirty families named before the group are the committed
        families but the group's three, the later track's group 9's two, its
        group 10's two, its group 11's three, its group 12's two, its group
        13's two, its group 14's three, its group 15's two, its group 16's
        two, its group 17's two and its group 18's one, each fixture there and
        naming 26.4; their verdicts are the 1,421 over 357 the table held after
        group 7, each group's families adding what its own pins count, no
        layout of theirs pinned by a family of the group; and each of their
        verdicts is one its own family's fixture still records."""
        before = probe_tests.FAMILIES_BEFORE_GROUP8
        self.assertEqual(len(before), 30)
        self.assertEqual(before, set(probe_tests.FAMILIES) - set(FAMILIES)
                         - set(probe_tests.GROUP9_FAMILIES)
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
        self.assertEqual(set(families), set(probe_tests.FAMILIES))
        counted: dict = {}
        for pin, found in proven.VERDICTS.items():
            if not probe_tests.before_h1(found):
                continue  # harness H1's self-tests, which came after the group
            if not probe_tests.before_group9(found):
                continue  # group 9's families, which came after the group
            if not probe_tests.before_group10(found):
                continue  # group 10's families, which came after the group
            if not probe_tests.before_group11(found):
                continue  # group 11's families, which came after the group
            if not probe_tests.before_group12(found):
                continue  # group 12's families, which came after the group
            if not probe_tests.before_group13(found):
                continue  # group 13's families, which came after the group
            if not probe_tests.before_group14(found):
                continue  # group 14's families, which came after the group
            names = {verdict.family for verdict in found}
            if names <= before:
                for verdict in found:
                    each = counted.setdefault(verdict.family, [0, set()])
                    each[0] += 1
                    each[1].add(pin)
            else:
                self.assertLessEqual(names, set(FAMILIES), pin)
        self.assertEqual((sum(n for n, _ in counted.values()),
                          len({pin for _, pins in counted.values() for pin in pins})), BEFORE)
        for groups in (probe_tests.GROUP1_FAMILIES, probe_tests.GROUP2_FAMILIES,
                       probe_tests.GROUP3_FAMILIES, probe_tests.GROUP4_FAMILIES,
                       probe_tests.GROUP5_FAMILIES, probe_tests.GROUP6_FAMILIES,
                       probe_tests.GROUP7_FAMILIES):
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


#: The shows' seeded run, as the steward's G-4 vendored it.
SEEDED_RESULT = os.path.join(_ROOT, *bm.SHOWS_VENDOR.split("/"))

#: The machine each box of the run belongs to, in the order the run read
#: them.
SEEDED_LABELS = ("note sequencer", "firework show", "bamboo farm")


class SeededTests(unittest.TestCase):
    """The shows' seeded run the game made, judged again. The world
    ``bm.shows_world`` makes -- a copy of the 26.4 fixture, padded, into
    which ``Builder.machine`` wrote, from a plain Builder, the sequencer's
    sample tune, the show's sample show and the farm of three units, each
    at ``run`` -- was seeded into the game's test server by the command
    ``--make-shows`` printed and worked in place: the tune played and
    silenced, the show pulled twice, the farm grown, cut and counted twice.
    The result, less its timings, is ``fixtures/machines/seeded/shows.json``.

    The oracle is that file alone: wherever it is not there every test here
    is red, by name, naming the command that makes it. The world is made
    again here under the shipped tables, and the run's arguments are those
    ``bm.shows_command`` prints for it, read by the bench's own readers."""

    @classmethod
    def setUpClass(cls):
        cls.text = None
        if os.path.exists(SEEDED_RESULT):
            with open(SEEDED_RESULT, encoding="utf-8") as handle:
                cls.text = handle.read()
        cls.directory = tempfile.mkdtemp(prefix="group8-shows-seeded-")
        cls.addClassCleanup(shutil.rmtree, cls.directory, ignore_errors=True)
        cls.given = bm.shows_world(cls.directory)
        cls.save = MinecraftSave.load(cls.directory)
        parser = bm._parser()
        command = bm.shows_command(cls.directory, cls.given, bm.shows_measures(cls.given))
        cls.args = parser.parse_args(shlex.split(command)[2:])
        cls.then = bm._then(cls.args.then, parser)
        cls.names = bm.read_names(cls.then)
        cls.boxes = [bm._box(box[:3], box[3:]) for box in cls.args.box]
        cls.expects = bm._expects(cls.args.expect, cls.names, parser)
        cls.same = bm._sames(cls.args.same, cls.names, parser)
        cls.holds = bm._holds(cls.args.holds)
        cls.counts = bm._holds_at(cls.args.holds_at, cls.names, parser)

    def setUp(self):
        if self.text is None:
            self.fail(f"{bm.SHOWS_VENDOR} is not there: the shows' seeded run has not "
                      f"been vendored (python tools/bench_machine.py --make-shows DIR, "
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
        forced, the player stood, the sequencer's lever pulled twice, the
        show's four times, the farm grown and its lever pulled twice in
        each of two harvests -- and a snapshot of each box at each read,
        sixteen reads; the only entities stored the farm's three pieces in
        the air at each read a piston's travel ends."""
        self.assertEqual((self.result["id"], self.result["dimension"]),
                         (bm.SEEDED_ID, OVERWORLD))
        self.assertEqual(bm.seeded_record(self.result), self.result)
        self.assertEqual(self.boxes, [self.given[label]["box"] for label in SEEDED_LABELS])
        self.assertEqual(list(self.given), list(SEEDED_LABELS))
        self.assertEqual(self.names, ("first", "notes_1", "notes_2")
                         + tuple(f"show_{k}" for k in range(1, 5))
                         + tuple(f"farm_{k}" for k in range(1, 9)) + ("last",))
        steps = [step for step in bm.seeded_steps(self.boxes, then=self.then,
                                                  wait=self.args.wait)
                 if step["op"] not in ("snapshot_abs", "wait")]
        events = self.result["events"]
        self.assertEqual([event["op"] for event in events], [step["op"] for step in steps])
        for order, (event, step) in enumerate(zip(events, steps)):
            with self.subTest(event=order, op=event["op"]):
                for key in sorted(set(event) & set(step)):
                    self.assertEqual(event[key], step[key], key)
        levers = [tuple(event["at"]) for event in events if event["op"] == "pull_abs"]
        self.assertEqual(levers, [self.given["note sequencer"]["cells"]["lever"]] * 2
                         + [self.given["firework show"]["cells"]["lever"]] * 4
                         + [self.given["bamboo farm"]["cells"]["lever"]] * 4)
        self.assertEqual(len([event for event in events
                              if event["op"] == "random_tick_abs"]), 2)
        reads = [event for event in events if event["op"] == "entities_abs"]
        self.assertEqual(len(reads), len(self.names) * len(self.boxes))
        stored = [(name, index) for (name, index), event
                  in zip([(name, index) for name in self.names
                          for index in range(len(self.boxes))], reads)
                  if event["entities"]]
        self.assertEqual(stored, [(f"farm_{k}", 2) for k in (2, 3, 6, 7)])
        for event in reads:
            for entity in event["entities"]:
                self.assertEqual(entity["id"], "minecraft:item")
                self.assertIn(f'id:"{stock.BAMBOO}"', entity["nbt"])
        self.assertEqual(sorted(self.result["snapshots"]), sorted(
            f"{word}_{index}" for word in self.names for index in range(len(self.boxes))))
        for name, shot in self.result["snapshots"].items():
            low, high = self.boxes[int(name.rsplit("_", 1)[1])]
            self.assertEqual((shot["from"], shot["to"]), (list(low), list(high)), name)

    def test_seeded_faults_finds_nothing_again_and_finds_what_is_asked_otherwise(self):
        """The judge the run was held by finds nothing in the game's result
        over the world made again. Asked otherwise, it finds what the game
        held, in this code's words: the sequencer's last note asked powered
        after the push back, and the farm's chest asked four pieces after
        its first harvest, where it held three."""
        asked = {"dimension": OVERWORLD, "then": self.then, "expects": self.expects,
                 "same": self.same, "holds": self.holds, "counts": self.counts}
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes, **asked), [])
        note = self.given["note sequencer"]["cells"]["notes"][-1]
        held = self.held("note sequencer", "notes_2", note)
        self.assertEqual(held.properties["powered"], "false")
        powered = BlockState(held.name, {**held.properties, "powered": "true"})
        self.assertEqual(bm.seeded_faults(self.result, self.save, self.boxes,
                                          **{**asked, "expects": [("notes_2", note, powered)]}),
                         [f"{note}: --expect asked {powered} in the read notes_2, and the "
                          f"game held {held} there"])
        chest = self.given["bamboo farm"]["cells"]["chest"]
        wrong = [("farm_4", chest, stock.BAMBOO, 4)]
        found = bm.seeded_faults(self.result, self.save, self.boxes,
                                 **{**asked, "counts": self.counts + wrong})
        self.assertEqual(len(found), 1)
        self.assertIn(str(chest), found[0])
        self.assertIn("farm_4", found[0])

    def test_the_first_read_is_byte_for_byte_what_the_writer_stored(self):
        """Before any pull, the game held every box it read as the writer
        stored it, byte for byte: every cell's state the game's own text of
        the state stored there, and that state the one the circuit settled,
        air where it writes none; and the sequencer's box at ``last`` as at
        ``first``."""
        compared = 0
        for index, label in enumerate(SEEDED_LABELS):
            written = self.given[label]["placed"].world_cells()
            first = bm._snapshot_cells(self.result["snapshots"][f"first_{index}"])
            with self.subTest(machine=label):
                for cell, text in first.items():
                    stored = self.save.get_block(*cell, dimension=OVERWORLD)
                    self.assertEqual(str(stored.canonical()), text, cell)
                    want = written.get(cell, BlockState.parse(AIR))
                    self.assertEqual(stored.canonical(), want.canonical(), cell)
                    compared += 1
        self.assertEqual(compared, sum(len(self.result["snapshots"][f"first_{index}"]["cells"])
                                       for index in range(len(SEEDED_LABELS))))
        self.assertEqual(bm._snapshot_cells(self.result["snapshots"]["first_0"]),
                         bm._snapshot_cells(self.result["snapshots"]["last_0"]))

    def test_the_tune_plays_and_falls_silent(self):
        """At ``notes_1``, the last beat's tick after the pull, every note
        block of the tune stands powered, its pitch and instrument as
        written; at ``notes_2``, the same tick after the push back, every
        one unpowered, the box as at ``first``."""
        written = self.given["note sequencer"]["placed"].world_cells()
        notes = self.given["note sequencer"]["cells"]["notes"]
        self.assertEqual(len(notes), 11)
        for word, powered in (("notes_1", "true"), ("notes_2", "false")):
            for cell in notes:
                held = self.held("note sequencer", word, cell)
                self.assertEqual(held.name, NOTE_BLOCK, cell)
                self.assertEqual(held.properties["powered"], powered, (word, cell))
                for key in ("note", "instrument"):
                    self.assertEqual(held.properties[key], written[cell].properties[key])

    def test_the_show_fires_one_rocket_a_dispenser_a_pull(self):
        """At each pull's read every dispenser stands triggered, and at each
        push back's untriggered; each holds 15 rockets after the first pull
        and 14 after the second, as the vendored block entities say."""
        dispensers = self.given["firework show"]["cells"]["dispensers"]
        self.assertEqual(len(dispensers), 10)
        for word, triggered in (("show_1", "true"), ("show_2", "false"),
                                ("show_3", "true"), ("show_4", "false")):
            for cell in dispensers:
                held = self.held("firework show", word, cell)
                self.assertEqual((held.name, held.properties["triggered"]),
                                 (DISPENSER, triggered), (word, cell))
        for word, count in (("first", 16), ("show_1", 15), ("show_3", 14), ("last", 14)):
            entities = self.result["snapshots"][f"{word}_1"]["block_entities"]
            for cell in dispensers:
                text = entities[",".join(str(v) for v in cell)]
                self.assertIn(f"count:{count},id:\"{stock.ROCKET}\"", text, (word, cell))

    def test_the_farm_grows_cuts_and_fills_its_chest_twice(self):
        """In each of two harvests: every cut cell bamboo once grown, every
        piston extended at ``cut_<r>``, every cut cell air at ``back_<r>``,
        and the chest holding three pieces after the first harvest and six
        after the second, nothing else, every hopper empty."""
        cells = self.given["bamboo farm"]["cells"]
        self.assertEqual((len(cells["cuts"]), len(cells["pistons"])), (3, 3))
        for r in range(2):
            grown, cut, back, counted = (f"farm_{4 * r + k}" for k in range(1, 5))
            with self.subTest(harvest=r):
                for cell in cells["cuts"]:
                    self.assertEqual(self.held("bamboo farm", grown, cell).name, BAMBOO_BLOCK)
                    self.assertEqual(self.held("bamboo farm", back, cell).name, AIR)
                for cell in cells["pistons"]:
                    self.assertEqual(self.held("bamboo farm", cut, cell)
                                     .properties["extended"], "true")
                entities = self.result["snapshots"][f"{counted}_2"]["block_entities"]
                chest = entities[",".join(str(v) for v in cells["chest"])]
                self.assertIn(f"count:{3 * (r + 1)},id:\"{stock.BAMBOO}\"", chest)
                for cell in cells["hoppers"]:
                    self.assertIn("Items:[]", entities[",".join(str(v) for v in cell)])


if __name__ == "__main__":
    unittest.main()
