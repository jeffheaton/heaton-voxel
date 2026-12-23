"""What the game did with the later track's fifth group, the rest of the
doors, as the probe vendored it: four rules, each with its twin, in all
eight frames.

``tools/probe_machines.py`` ran each family in the game's own test server
and vendored what each copy did under ``fixtures/machines/``: ``jebs.json``,
JebDoor and its twin (``--family jebs``); ``vaults.json``, VaultDoor and its
twin (``--family vaults``); ``paintings.json``, PaintingDoor and its twin
(``--family paintings``); and ``bookkeys.json``, BookKey's seventeen lamp
pairs, the lamp's twin and the door at rest (``--family bookkeys``). Every
record read here through a trace is judged again from that trace, against
the case the code compiles now, by ``tests/test_probe_machines.py``'s
``vendored_judgment``, once a process and shared with ``PinTests``. Nothing
here starts the game; the fixtures and ``proven.py`` are read, never
written.

* ``RecordTests``: each family as the catalog's samples compile it, every
  case in eight frames, pinned to its circuit, run in 26.4 at DataVersion
  5136 with the shipped bench; every rule passing in every frame, every
  copy holding, its wake changing nothing; every twin failing, no copy
  holding; the shipped table holding the group's 200 verdicts over 25
  layouts.
* ``JebTests``: ``shut`` 6, ``opened`` 4 and ``home`` 6 in every copy --
  ``opened`` the low west doorway cell turned to air in the retraction's
  block event, ``home`` the leaf set down in the floor two ticks later --
  each layer of leaves at its own tick both ways, as :data:`JEB_WINDOWS`
  writes the arithmetic out; the twin failing at ``opened`` in every copy,
  its plain low west piston leaving its leaf in the doorway.
* ``VaultTests``: the four stages at 4, 10, 10 and 18 ticks, the order held
  by the at-once checks between them, every doorway cell and home at its
  own tick (:data:`VAULT_WINDOWS`); the twin, a repeater of the inner
  line's long way turned round, failing at ``inner_held``, the at-once
  check after ``outer_open``, in every copy.
* ``PaintingTests``: the door's four paintings counted at ``hung`` with
  none lying, ten copies of ten in every frame; the twin finding two lying
  where its repeater was taken away.
* ``BookKeyTests``: the seventeen lamp pairs, each lamp and torch lit only
  where the page is the key, every comparator's stored output and each
  lectern's page and book as the rule writes them, at rest and 30 ticks
  on; the lamp's twin failing ``opens`` in every copy; and the door at rest
  in all 2,720 copies a frame, its opening air.
* ``PlayTests``: the one new play, the waxed copper bulb's ``lit`` and
  ``powered``, which JebDoor's records taught the table.
* ``SweepTests``: ``fixtures/redstone.json`` holding the seventeen sweeps
  vendored before the note block's, the lectern's and the bulb's three
  last of them, and the code's nineteen, held with ``NEW_SWEEPS`` naming
  the two note sweeps and with it empty.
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
from heaton_voxel.craft.build.machines.bookkey import BookKey
from heaton_voxel.craft.build.machines.flush import JebDoor
from heaton_voxel.craft.build.machines.gallery import PaintingDoor
from heaton_voxel.craft.build.machines.scenario import FRAMES, Expect
from heaton_voxel.craft.build.machines.staged import VaultDoor
from heaton_voxel.craft.contents import Book
from fixtures import redstone_cases

# One judgment of each record a process: the probe's tests are imported
# under the name the runner gave this module, as tests/test_group4_runs.py
# imports them, so this module and ``PinTests`` read one memo.
if __package__:
    from tests import test_group3_runs as group3
    from tests import test_probe_machines as probe_tests
else:
    import test_group3_runs as group3
    import test_probe_machines as probe_tests

MACHINES = probe_tests.MACHINES
compiled_cases = probe_tests.compiled_cases
pm = probe_tests.pm
vendored_judgment = probe_tests.vendored_judgment

#: The fifth group's four rules, by the family each is vendored in.
GROUP5 = {"JebDoor": "jebs", "VaultDoor": "vaults", "PaintingDoor": "paintings",
          "BookKey": "bookkeys"}

#: The four families, and how many records each holds: every case of every
#: sample, its twin's beside it, in eight frames, one record a scenario --
#: the Jeb door and its twin; the vault door and its twin; the painting door
#: and its twin; the book key's seventeen lamp pairs, the lamp's twin and
#: the door.
FAMILIES = {"jebs": 16, "vaults": 16, "paintings": 16, "bookkeys": 152}

#: The layouts the group adds to the shipped table, and the verdicts: two
#: each for the three doors, nineteen for the book key, one verdict a frame.
LAYOUTS, VERDICTS = 2 + 2 + 2 + 19, 8 * (2 + 2 + 2 + 19)

#: The shipped table's size before the group: the core set's, 1,037
#: verdicts over 309 layouts (``tests/test_probe_machines.py``).
BEFORE = (1037, 309)

#: A case whose layout holds dust or a piston stands every copy at every
#: hash class and sixteen seamed residues, two launches of five repeats;
#: any other, one copy an execution.
POSITIONAL_COPIES = pm.LAUNCHES * pm.REPEATS * (256 + pm.SEAMS)
ONE_A_RUN = pm.LAUNCHES * pm.REPEATS

#: The cases that hold dust or a piston: both piston doors and their twins,
#: and the book key's door. The painting door holds neither, and the book
#: key's lamps hold comparators, a torch and a lamp and no dust.
POSITIONAL = {"jeb_door", "jeb_door_twin", "vault_door", "vault_door_twin",
              "book_key_door"}

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The Jeb door's measures, written out here from DESIGN.md 4.1 and the
#: run, never read from the code: ``shut`` the low west leaf set down in
#: the doorway 6 ticks after the near press; ``opened`` the low west doorway
#: cell air 4 ticks after the far press, in the low pistons' block event;
#: ``home`` that leaf set down in the floor 2 ticks later.
JEB_MEASURES = {"shut": 6, "opened": 4, "home": 6}

#: Every windowed ``Expect`` of the Jeb door's ``toggle``, as ``(press,
#: local cell, block, ticks after that press)``: the high leaves first, at
#: 4, then the low ones at 6; opening, the upper doorway air at 2, the
#: lower at 4, and the low west leaf home at 6 -- each layer two ticks after
#: the other both ways, the high pistons under the comparator's own dust
#: and the low ones behind repeaters of delay 1.
JEB_WINDOWS = (
    (1, (0, 1, 0), "minecraft:smooth_stone", 4), (1, (1, 1, 0), "minecraft:smooth_stone", 4),
    (1, (0, 0, 0), "minecraft:smooth_stone", 6), (1, (1, 0, 0), "minecraft:smooth_stone", 6),
    (2, (0, 1, 0), "minecraft:air", 2), (2, (1, 1, 0), "minecraft:air", 2),
    (2, (0, 0, 0), "minecraft:air", 4), (2, (1, 0, 0), "minecraft:air", 4),
    (2, (0, -1, 0), "minecraft:smooth_stone", 6))

#: The Jeb door's twin's first failure: the far press's ``opened`` at the
#: low west doorway cell, where its plain piston left the leaf.
JEB_TWIN = "jeb_door_twin"

#: The vault door's measures, written out here from DESIGN.md 4.2 and the
#: run: the inner layer shut at 4 after the pull, the outer doorway still
#: air then, the outer layer shut at 10 and the box still at 16, once the
#: long way's tick has reached the inner line it holds up; after the push
#: back the outer doorway air at 8, its leaves home at 10 with the inner
#: layer still standing, the inner doorway air at 16 and its leaves home
#: at 18.
VAULT_MEASURES = {"inner_shut": 4, "outer_waits": 4, "outer_shut": 10, "closed": 16,
                  "outer_clear": 8, "outer_open": 10, "inner_held": 10,
                  "inner_clear": 16, "inner_open": 18}

#: The vault door's twin's measures: as the door's up to ``inner_held``,
#: where the inner doorway is already air, so ``inner_clear`` and
#: ``inner_open`` are met at their first reading and measure nothing; and
#: ``closed`` unknown, since with the long way's repeater turned round no
#: tick is pending once the outer layer lands, and its first reading found
#: the box already still.
VAULT_TWIN_MEASURES = {**VAULT_MEASURES, "closed": None, "inner_clear": None,
                       "inner_open": None}

#: The doorway cells of each of the vault door's layers, and the homes of
#: each layer's leaves, local, written out here.
VAULT_OUTER = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
VAULT_INNER = ((0, 0, 2), (0, 1, 2), (1, 0, 2), (1, 1, 2))
VAULT_OUTER_HOMES = ((-1, 0, 0), (-1, 1, 0), (2, 0, 0), (2, 1, 0))
VAULT_INNER_HOMES = ((-1, 0, 2), (-1, 1, 2), (2, 0, 2), (2, 1, 2))


def _vault_windows() -> tuple:
    leaf, air = "minecraft:smooth_stone", "minecraft:air"
    return tuple(sorted(
        [(1, cell, leaf, 4) for cell in VAULT_INNER]
        + [(1, cell, leaf, 10) for cell in VAULT_OUTER]
        + [(2, cell, air, 8) for cell in VAULT_OUTER]
        + [(2, cell, leaf, 10) for cell in VAULT_OUTER_HOMES]
        + [(2, cell, air, 16) for cell in VAULT_INNER]
        + [(2, cell, leaf, 18) for cell in VAULT_INNER_HOMES]))


#: Every windowed ``Expect`` of the vault door's ``stages``, as ``(use,
#: local cell, block, ticks after that use)``, sorted.
VAULT_WINDOWS = _vault_windows()

#: The painting door's sample and its twin, by case id.
PAINTING = "painting_door_tube_kebab_aztec"
PAINTING_TWIN = PAINTING + "_twin"

#: The tick ``hung`` was counted at, from the scenario's start, in every
#: copy: past the 210 ticks of its wait, two of each painting's survival
#: checks.
HUNG = 230

#: The book key's lamp pairs at 15 pages, ``(page, key)``, written out here
#: from DESIGN.md 4.4: equal at 0, 7 and 14; adjacent both ways at 0/1,
#: 6/7, 7/8 and 13/14; and 3/4, 10/11 and 0/14 both ways.
PAIRS = {(0, 0), (7, 7), (14, 14), (0, 1), (1, 0), (6, 7), (7, 6), (7, 8), (8, 7),
         (13, 14), (14, 13), (3, 4), (4, 3), (10, 11), (11, 10), (0, 14), (14, 0)}

#: The book both lecterns of every book key case hold.
BOOK = Book(15, title="Key")

#: The one block whose play the group's runs taught the shipped table, and
#: what of it they played: the Jeb door's toggle.
BULB = "minecraft:waxed_copper_bulb"


@functools.lru_cache(maxsize=None)
def cases_by_rule() -> dict:
    """``{catalog rule: ((sample, case id, circuit, scenarios, expect),
    ...)}`` for the fifth group's four rules, each sample's cases in the
    catalog's order, built once a process."""
    found: dict = {}
    for entry in catalog.RULES:
        if entry.rule not in GROUP5:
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


def sample(rule: str):
    """The catalog's one sample of ``rule``."""
    (found,) = {made[0] for made in cases_by_rule()[rule]}
    return found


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
    family = GROUP5[owner()[case_id]]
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


def first_trace(family: str, record: dict) -> dict:
    """The first trace ``record`` keeps, in the record's order."""
    digest = (record["trace"] if record["trace"] is not None
              else record["groups"][0]["trace"])
    return document(family)["traces"][digest]


def windows(family: str, record: dict) -> list:
    """``[(stimulus, local cell, block, ticks), ...]``, sorted: every
    windowed ``Expect`` the record's first trace met, each with the
    stimulus it counts from, the first press or use 1, the cell and the
    block its unturned step asks, and the ticks from that stimulus to the
    tick it was met. Read from the trace's own events, each by the label
    the step carries."""
    steps = compiled_of(record).local.steps
    labels = {pm._label(step, index): step for index, step in enumerate(steps)
              if isinstance(step, Expect) and step.within}
    stimulus, found = 0, []
    for _, kind, data in first_trace(family, record)["events"]:
        if kind in ("press", "use"):
            stimulus += 1
        elif kind == "wait_until":
            step = labels[data["label"]]
            assert data["satisfied"] is not None, data
            found.append((stimulus, step.at, step.block,
                          data["satisfied"] - data["since"]))
    return sorted(found)


def block_entities_of(case, snapshot) -> dict:
    """``{local cell: tag}`` of every block entity a snapshot keeps, each
    cell taken back to the scenario's own cells."""
    return {pm.local_cell(case, tuple(int(c) for c in key.split(","))): pm.parse_snbt(text)
            for key, text in snapshot["block_entities"].items()}


class RecordTests(unittest.TestCase):
    """The four families as the catalog's samples compile them: every case
    recorded in eight frames, pinned to its circuit, in 26.4; the rules
    passing and their twins failing in every copy."""

    def test_each_family_records_its_rules_cases_in_eight_frames(self):
        """Each family holds exactly the cases its rules' catalog samples
        make -- each case id, its one scenario, in all eight frames -- each
        record pinned to the unturned circuit it was compiled from and
        standing as many copies as its layout asks: 2,720 at every class
        and sixteen seamed residues where it holds dust or a piston (both
        piston doors, their twins and the book key's door), ten where it
        holds neither (the painting door, the lamps and the lamp's twin)."""
        wanted = {family: set() for family in FAMILIES}
        pins = {}
        for rule, made in cases_by_rule().items():
            for _, case_id, circuit, scenarios, _ in made:
                pins[case_id] = circuit.layout_digest()
                self.assertEqual(len(scenarios), 1, case_id)
                for facing, mirrored in FRAMES:
                    wanted[GROUP5[rule]].add((case_id, facing, mirrored, scenarios[0].name))
        self.assertEqual(set(owner().values()), set(GROUP5))
        self.assertEqual(len(owner()), 2 + 2 + 2 + 19)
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
                        self.assertEqual((record["classes"], len(record["seams"])),
                                         ("all", pm.SEAMS), record["rule"])
                    else:
                        self.assertEqual((len(record["classes"]), record["seams"]),
                                         (ONE_A_RUN, []), record["rule"])
        self.assertEqual(positional, POSITIONAL)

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
        one; every twin's failed, no copy holding, with one trace -- its wake
        changing nothing but the painting door's twin's, whose one change,
        its repeater taken away, its scenario asks. Its verdicts, read off
        the fixture and the shipped table alike, are one a frame in
        ``FRAMES`` order, each run in 26.4 at DataVersion 5136, two
        launches of five repeats -- so a rule's sample written at an
        interior site of a 26.4 world is ``run``."""
        twins = []
        for rule, made in sorted(cases_by_rule().items()):
            family = GROUP5[rule]
            table = sc.read_verdicts(os.path.join(MACHINES, f"{family}.json"))
            for _, case_id, circuit, scenarios, expect in made:
                if expect == "fail":
                    twins.append(case_id)
                wake = 1 if case_id == PAINTING_TWIN else 0
                with self.subTest(case=case_id):
                    found = records_of(case_id)
                    self.assertEqual(len(found), 8)
                    for record in found:
                        copies = record["runs"]["copies"]
                        self.assertEqual(
                            (record["verdict"], record["held"], record["wake_changes"],
                             record["deterministic"]),
                            (expect, copies if expect == "pass" else 0, wake, True))
                        judgment = judged(family, record)
                        self.assertEqual(
                            (judgment.verdict, judgment.copies, judgment.held,
                             judgment.deterministic, judgment.wake_changes),
                            (expect, copies, copies if expect == "pass" else 0, True,
                             wake))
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
                                 verdict.launches, verdict.repeats),
                                (case_id, family, expect,
                                 tuple(s.name for s in scenarios), GAME, DATA_VERSION,
                                 pm.LAUNCHES, pm.REPEATS))
        self.assertEqual(sorted(twins),
                         ["book_key_twin", JEB_TWIN, PAINTING_TWIN, "vault_door_twin"])

    def test_the_shipped_table_holds_the_groups_200_verdicts_over_25_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its twenty-five layouts -- each a case of the four families' -- and
        the core set's 1,037 over 309 before them."""
        pins = {circuit.layout_digest() for made in cases_by_rule().values()
                for _, _, circuit, _, _ in made}
        self.assertEqual(len(pins), LAYOUTS)
        self.assertEqual(sum(len(proven.VERDICTS[pin]) for pin in pins), VERDICTS)
        self.assertEqual({verdict.family for pin in pins for verdict in proven.VERDICTS[pin]},
                         set(FAMILIES))
        # What stood before the group is counted over the families named
        # before it, never as everything not the group's, so a family a
        # later group vendors moves nothing here.
        before = probe_tests.FAMILIES_BEFORE_GROUP6 - set(FAMILIES)
        self.assertLessEqual(set(FAMILIES), probe_tests.FAMILIES_BEFORE_GROUP6)
        earlier = {pin: found for pin, found in proven.VERDICTS.items()
                   if {verdict.family for verdict in found} <= before
                   and probe_tests.before_h1(found)}
        self.assertEqual((sum(len(found) for found in earlier.values()), len(earlier)), BEFORE)
        self.assertEqual(set(earlier) & pins, set())
        # The probe's pins count the same group the same way.
        self.assertEqual(probe_tests.BEFORE_GROUP5, BEFORE)
        self.assertEqual(sum(n for n, _ in probe_tests.GROUP5_FAMILIES.values()), VERDICTS)
        self.assertEqual(sum(n for _, n in probe_tests.GROUP5_FAMILIES.values()), LAYOUTS)
        self.assertEqual(probe_tests.BEFORE_GROUP6,
                         (BEFORE[0] + VERDICTS, BEFORE[1] + LAYOUTS))


class JebTests(unittest.TestCase):
    """JebDoor and its twin as ``jebs.json`` keeps what the game did with
    them."""

    def test_the_sample_is_stone_with_smooth_stone_leaves(self):
        door = sample("JebDoor")
        self.assertEqual((door.casing.name, door.leaf.name),
                         ("minecraft:stone", "minecraft:smooth_stone"))
        self.assertEqual(dict(JebDoor.arithmetic()["measures"]), JEB_MEASURES)

    def test_every_measure_and_layer_is_the_arithmetic_in_every_copy(self):
        """Every record of the door, in all eight frames: held in all 2,720
        copies with one trace and no spread, measuring :data:`JEB_MEASURES`
        in the record and in its trace judged again; every windowed step
        met at :data:`JEB_WINDOWS`' tick; each declared stroke out at
        ``shut`` and back at ``back``, as gate 8 replayed them; what it
        played the press's, the bulb's, the line's and the pistons', and
        nothing of the build."""
        played = {"minecraft:comparator": ["powered"], "minecraft:redstone_wire": ["power"],
                  "minecraft:repeater": ["powered"], "minecraft:sticky_piston": ["extended"],
                  "minecraft:stone_button": ["powered"], BULB: ["lit", "powered"]}
        pistons = [list(cell) for cell in JebDoor.PISTONS.values()]
        found = records_of("jeb_door")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["groups"], record["spread"],
                     record["measures"], record["played"], record["build_changes"]),
                    ("pass", POSITIONAL_COPIES, None, None, JEB_MEASURES, played, {}))
                judgment = judged("jebs", record)
                self.assertEqual((judgment.measures, judgment.spread, judgment.played),
                                 (JEB_MEASURES, None, played))
                self.assertEqual(windows("jebs", record), sorted(JEB_WINDOWS))
                self.assertEqual(
                    [(pose, sorted(travel[:3] for travel in travels))
                     for pose, travels in record["travels"]],
                    [("shut", sorted(pistons)), ("back", sorted(pistons))])
                self.assertEqual({travel[3] for travel in record["travels"][0][1]},
                                 {"extend"})
                self.assertEqual({travel[3] for travel in record["travels"][1][1]},
                                 {"retract"})

    def test_the_twin_fails_at_opened_in_every_copy(self):
        """The twin, its low west piston plain and the rest the door,
        failed in each of the eight frames with no copy holding and one
        trace: shut at 6 as the door is, then first at ``opened``, the low
        west doorway cell still the leaf its piston did not pull, its leaf's
        home never filled."""
        door = sample("JebDoor")
        piston = JebDoor.PISTONS["low_west"]
        self.assertEqual(door.twin().blocks[piston].name, "minecraft:piston")
        self.assertEqual(door.circuit().blocks[piston].name, "minecraft:sticky_piston")
        self.assertEqual(
            {cell for cell, state in door.twin().blocks.items()
             if door.circuit().blocks.get(cell) != state}, {piston})
        found = records_of(JEB_TWIN)
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["deterministic"],
                     len(record["groups"]), record["groups"][0]["copies"],
                     record["measures"]),
                    ("fail", 0, True, 1, POSITIONAL_COPIES,
                     {"shut": 6, "opened": None, "home": None}))
                for outcome in judged("jebs", record).outcomes:
                    self.assertFalse(outcome.held)
                    first = outcome.failures[0]
                    self.assertEqual(
                        (first.step, first.cell, first.asked, first.found, first.kind),
                        ("opened", JebDoor.SHUT["low_west"], "minecraft:air",
                         "minecraft:smooth_stone", "assertion"))


class VaultTests(unittest.TestCase):
    """VaultDoor and its twin as ``vaults.json`` keeps what the game did
    with them."""

    def test_the_sample_and_its_arithmetic(self):
        """The catalog's one sample, two layers on stone with smooth stone
        leaves, its layers and homes the cells written out here, and its
        arithmetic the stages :data:`VAULT_MEASURES` measured."""
        door = sample("VaultDoor")
        self.assertEqual((door.layers, door.casing.name, door.leaf.name),
                         (2, "minecraft:stone", "minecraft:smooth_stone"))
        self.assertEqual((VaultDoor.DOORWAYS["outer"], VaultDoor.DOORWAYS["inner"]),
                         (VAULT_OUTER, VAULT_INNER))
        self.assertEqual(sorted(VaultDoor.HOMES.values()),
                         sorted(VAULT_OUTER_HOMES + VAULT_INNER_HOMES))
        stages = VaultDoor.arithmetic()["stages"]
        self.assertEqual(dict(stages), {name: VAULT_MEASURES[name] for name in stages})
        self.assertEqual(max(tick for tick, _ in VaultDoor.arithmetic()["shutting"]),
                         VAULT_MEASURES["closed"])

    def test_every_stage_is_the_arithmetic_in_order_in_every_copy(self):
        """Every record of the door, in all eight frames: held in all 2,720
        copies with one trace, measuring :data:`VAULT_MEASURES`, so the inner
        layer shut before the outer one and the outer open before the inner
        one, the at-once checks between them holding; every windowed step
        met at :data:`VAULT_WINDOWS`' tick; its eight strokes out at
        ``shut`` and back at ``back``; what it played the lever's, the
        dust's, the repeaters' and the pistons'."""
        played = {"minecraft:lever": ["powered"], "minecraft:redstone_wire": ["power"],
                  "minecraft:repeater": ["powered"], "minecraft:sticky_piston": ["extended"]}
        pistons = sorted(list(cell) for cell in VaultDoor.PISTONS.values())
        found = records_of("vault_door")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["groups"], record["spread"],
                     record["measures"], record["played"], record["build_changes"]),
                    ("pass", POSITIONAL_COPIES, None, None, VAULT_MEASURES, played, {}))
                self.assertEqual(judged("vaults", record).measures, VAULT_MEASURES)
                self.assertEqual(windows("vaults", record), list(VAULT_WINDOWS))
                self.assertEqual(
                    [(pose, sorted(travel[:3] for travel in travels),
                      {travel[3] for travel in travels})
                     for pose, travels in record["travels"]],
                    [("shut", pistons, {"extend"}), ("back", pistons, {"retract"})])

    def test_the_twin_fails_at_inner_held_in_every_copy(self):
        """The twin, ``RB2`` turned round and the rest the door, failed in
        each of the eight frames with no copy holding and one trace,
        measuring :data:`VAULT_TWIN_MEASURES`: shut in order, then first at
        ``inner_held``, the at-once check after ``outer_open``, every inner
        doorway cell already air -- the inner layer opened with the short
        way, before the outer one."""
        door = sample("VaultDoor")
        cell = VaultDoor.REPEATERS["RB2"][0]
        self.assertEqual(
            {found for found, state in door.twin().blocks.items()
             if door.circuit().blocks.get(found) != state}, {cell})
        found = records_of("vault_door_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["deterministic"],
                     len(record["groups"]), record["groups"][0]["copies"],
                     record["measures"]),
                    ("fail", 0, True, 1, POSITIONAL_COPIES, VAULT_TWIN_MEASURES))
                for outcome in judged("vaults", record).outcomes:
                    self.assertFalse(outcome.held)
                    self.assertEqual(
                        [(failure.cell, failure.asked, failure.found)
                         for failure in outcome.failures],
                        [(cell, "minecraft:smooth_stone", "minecraft:air")
                         for cell in VAULT_INNER])
                    self.assertEqual(outcome.failures[0].step, "inner_held")


class PaintingTests(unittest.TestCase):
    """PaintingDoor and its twin as ``paintings.json`` keeps what the game
    did with them."""

    def test_the_sample_is_kebab_under_aztec_on_tube_fans_on_stone(self):
        door = sample("PaintingDoor")
        self.assertEqual(
            (door.casing.name, door.fan.name, door.low, door.high, door.case_id()),
            ("minecraft:stone", "minecraft:dead_tube_coral_wall_fan", "minecraft:kebab",
             "minecraft:aztec", PAINTING))
        self.assertEqual(len(door.circuit().occupants), 4)

    def test_the_door_hangs_all_four_and_the_twin_drops_two(self):
        """The door, in all eight frames: ten copies of ten held with one
        trace, its wake changing nothing, no painting lying at ``hung``,
        counted at :data:`HUNG`, and nothing played. The twin, its upper
        fan a repeater on the lower: ten of ten failing with one trace,
        its wake the one change of the repeater taken away, and first at
        ``hung``, two paintings lying -- the two its upper fan bore."""
        for record in records_of(PAINTING):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["measures"],
                     record["played"], record["build_changes"], record.get("travels")),
                    ("pass", ONE_A_RUN, {"hung": HUNG}, {}, {}, None))
        for record in records_of(PAINTING_TWIN):
            with self.subTest(frame=frame_of(record), twin=True):
                self.assertEqual(
                    (record["verdict"], record["held"], record["wake_changes"],
                     len(record["groups"]), record["measures"]),
                    ("fail", 0, 1, 1, {"hung": HUNG}))
                for outcome in judged("paintings", record).outcomes:
                    self.assertEqual(
                        [(failure.step, failure.found) for failure in outcome.failures],
                        [("hung", "2 minecraft:painting lying loose")])


class BookKeyTests(unittest.TestCase):
    """BookKey's lamps, the lamp's twin and the door as ``bookkeys.json``
    keeps what the game did with them."""

    def test_the_sample_is_the_door_of_15_pages_at_its_key_7(self):
        door = sample("BookKey")
        self.assertEqual((door.opens, door.pages, door.page, door.key, door.casing.name,
                          door.face.name),
                         ("door", 15, 7, 7, "minecraft:stone", "minecraft:bookshelf"))
        self.assertEqual(set(BookKey.PAIRS), PAIRS)
        self.assertEqual(sorted(case_id for _, case_id, _, _, _ in cases_by_rule()["BookKey"]),
                         sorted([f"book_key_p{p}_k{k}" for p, k in PAIRS]
                                + ["book_key_twin", "book_key_door"]))

    def test_each_lamp_lights_only_at_its_key_and_holds_what_it_was_written(self):
        """Every lamp pair, in all eight frames: ten copies of ten held with
        one trace and its wake changing nothing, so every comparator's
        stored output was the game's own; lamp and torch lit exactly where
        the page is the key; and in every snapshot, at rest and 30 ticks
        on, each comparator at the rule's own output and the two lecterns
        holding :data:`BOOK`, the dial open at the page and the key at the
        key."""
        for page, key in sorted(PAIRS):
            lamp = BookKey("lamp", pages=15, key=key, page=page, casing="minecraft:stone",
                           face="minecraft:bookshelf")
            lit = "true" if page == key else "false"
            found = records_of(f"book_key_p{page}_k{key}")
            self.assertEqual(len(found), 8)
            for record in found:
                with self.subTest(page=page, key=key, frame=frame_of(record)):
                    self.assertEqual(
                        (record["verdict"], record["held"], record["wake_changes"],
                         record["scenario_name"]),
                        ("pass", ONE_A_RUN, 0, "opens" if page == key else "refuses"))
                    self.assertEqual(record["pin"], lamp.circuit().layout_digest())
                    case = compiled_of(record)
                    trace = first_trace("bookkeys", record)
                    reads = {tuple(data["at"]): data["state"]
                             for _, kind, data in trace["events"] if kind == "record"}
                    self.assertEqual(
                        sorted((pm.local_cell(case, cell), BlockState.parse(state).name,
                                BlockState.parse(state).properties["lit"])
                               for cell, state in reads.items()),
                        sorted([(BookKey.TORCH, "minecraft:redstone_torch", lit),
                                (BookKey.LAMP, "minecraft:redstone_lamp", lit)]))
                    for name, snapshot in trace["snapshots"].items():
                        held = block_entities_of(case, snapshot)
                        outputs = {cell: int(tag["OutputSignal"])
                                   for cell, tag in held.items() if "OutputSignal" in tag}
                        self.assertEqual(outputs, dict(lamp.outputs), name)
                        lecterns = {cell: (Book.read(tag["Book"]), int(tag["Page"]))
                                    for cell, tag in held.items() if "Book" in tag}
                        self.assertEqual(lecterns, {BookKey.DIAL: (BOOK, page),
                                                    BookKey.KEY: (BOOK, key)}, name)

    def test_the_lamps_twin_fails_opens_in_every_copy(self):
        """The twin, the lamp at (7, 7) with the last relay of the dial's
        way turned round, failed ``opens`` in each of the eight frames,
        ten copies of ten, its lamp and torch dark 30 ticks after the wake."""
        shut = BookKey("lamp", pages=15, key=7, casing="minecraft:stone",
                       face="minecraft:bookshelf")
        found = records_of("book_key_twin")
        self.assertEqual(len(found), 8)
        for record in found:
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["wake_changes"],
                     record["scenario_name"], record["pin"]),
                    ("fail", 0, 0, "opens", shut.twin().layout_digest()))
                for outcome in judged("bookkeys", record).outcomes:
                    self.assertEqual(
                        [(failure.cell, failure.found) for failure in outcome.failures],
                        [(BookKey.LAMP, "minecraft:redstone_lamp[lit=false]"),
                         (BookKey.TORCH, "minecraft:redstone_torch[lit=false]")])

    def test_the_door_stands_open_at_rest_in_every_copy(self):
        """The door of 15 pages at its key, 7, in all eight frames: held in
        all 2,720 copies with one trace, its wake changing nothing, its
        opening air 40 ticks on, nothing moved and nothing played; and in
        every snapshot both lecterns holding :data:`BOOK` open at the key."""
        for record in records_of("book_key_door"):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(
                    (record["verdict"], record["held"], record["wake_changes"],
                     record["measures"], record["played"], record["build_changes"],
                     record.get("travels")),
                    ("pass", POSITIONAL_COPIES, 0, {}, {}, {}, None))
                case = compiled_of(record)
                trace = first_trace("bookkeys", record)
                reads = sorted((pm.local_cell(case, tuple(data["at"])), data["state"])
                               for _, kind, data in trace["events"] if kind == "record")
                self.assertEqual(reads, sorted((cell, "minecraft:air")
                                               for cell in BookKey.OPENING))
                for name, snapshot in trace["snapshots"].items():
                    held = block_entities_of(case, snapshot)
                    lecterns = {cell: (Book.read(tag["Book"]), int(tag["Page"]))
                                for cell, tag in held.items() if "Book" in tag}
                    self.assertEqual(lecterns, {BookKey.DIAL: (BOOK, 7),
                                                BookKey.KEY: (BOOK, 7)}, name)


class PlayTests(unittest.TestCase):
    """What the fifth group's runs taught the shipped play table."""

    def test_the_one_new_play_is_the_copper_bulbs_lit_and_powered(self):
        """``proven.PLAYED`` holds the seventeen entries the third group
        left and one more, the waxed copper bulb's ``lit`` and ``powered``
        -- the Jeb door's toggle, which a press flips -- besides what later
        groups added (``group3.PLAYED_LATER`` less the bulb, the one set a
        later group moves); and every block any passing record of the four
        families played is in the table with what it played."""
        self.assertEqual(set(proven.PLAYED) - (group3.PLAYED_LATER - {BULB}),
                         group3.PLAYED_BEFORE | {group3.CANE, BULB})
        self.assertEqual(proven.PLAYED[BULB], frozenset({"lit", "powered"}))
        self.assertIn(BULB, group3.PLAYED_LATER)
        played: dict = {}
        for family in FAMILIES:
            for record in raw(family):
                for block, names in (record["played"] or {}).items():
                    played.setdefault(block, set()).update(names)
        self.assertEqual(played[BULB], {"lit", "powered"})
        for block, names in played.items():
            self.assertLessEqual(names, proven.PLAYED[block], block)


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
        the lectern's two and the bulb's, ``lectern_analog``,
        ``lectern_settle`` and ``bulb_update``, last of them. The code names
        nineteen, those three just before the note block's two, which
        ``NEW_SWEEPS`` named until the run that vendored them and not after:
        held in both states, so the probe's gate 4 lets no other sweep be
        new.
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
        self.assertEqual(sweeps[-5:-2], GROUP5_SWEEPS)
        self.assertEqual(sweeps[-2:], NOTE_SWEEPS)
        self.assertEqual(sweeps[14:17], GROUP5_SWEEPS)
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
