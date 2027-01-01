"""What the game did with the later track's eighteenth group, the arithmetic
unit, as the probe vendored it: ``Alu`` (``--family alus``) at 1, 2, 3 and 8
bits and its twin at 1, each in all eight frames.

``tools/probe_machines.py`` ran the family in the game's own test server and
vendored what each copy did: the steward's G-V1 wrote
``fixtures/machines/alus.json``, the unit on stone at 1, 2 and 3 bits, asked
``table``, at 8, asked ``vectors``, and the twin, bit 0's result block of
glass, asked ``table``. Every record keeps the one trace its copies left and
is judged again from it, against the case the code compiles now, by
``tests/machine_records.py``'s ``vendored_judgment``, once a process and
shared with ``tests/test_probe_machines.py``'s ``PinTests``. Nothing here
starts the game; the fixture and ``proven.py`` are read, never written and
never patched.

* ``RecordTests``: the family as the catalog's samples compile it, every case
  in eight frames, pinned to its circuit, run in 26.4.1 at DataVersion 5141
  with the frozen driver, ten copies at ten interior classes, since it holds
  no dust and no piston; the unit passing in every frame, every copy holding
  and its wake changing nothing though two of its levers are stored on; the
  twin failing, no copy holding; the shipped table holding the group's 40
  verdicts over 5 layouts, 2,172 over 513 in all.
* ``MeasureTests``: ``ripple`` and ``zero`` as ``Alu.arithmetic`` works them
  out, tick for tick, at 1, 2, 3 and 8 bits, in every frame.
* ``ReadTests``: what every lamp of every passing trace showed, held to sums
  worked out here and never by the rule: every setting each walk was to
  reach, read one settle after its last lever.
* ``TwinTests``: where the twin fails, first and in all.
* ``WidthTests``, ``TilingTests``: the one tiling, the twenty-eighth, at
  counts 1, 2, 3 and 8, every other width up to ``Alu.MOST`` between them.
* ``ProofTests``: each width the game ran ``run`` and each other ``tiled`` at
  any site, in every frame, and another casing ``static``.
* ``PlayTests``: the play table, the casing classes and the staged pins as
  they were.
* ``EarlierTests``: the fifty-three families vendored before the group
  standing as they were, in the shipped table and record by record.
* ``WriteTests``: ``Builder.machine`` at its default proof writing 5 bits at
  ``tiled`` and ``Alu.MOST`` at ``run``: the widest unit there is is one the
  game ran, so no width past the samples is ``tiled``.
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import unittest

from heaton_voxel.craft import Builder
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.alu import Alu
from heaton_voxel.craft.build.machines.proof import proof_of, unit_fillings
from heaton_voxel.craft.build.machines.scenario import Expect, FRAMES
from heaton_voxel.craft.geometry import Frame

# The probe's tests are imported under the name the runner gave this module,
# as tests/test_group17_runs.py imports them, and as a module, so none of
# their tests is run again here.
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

#: The eighteenth group's one family, and the catalog rule it is of.
RULE, FAMILY = "Alu", "alus"

#: The game and DataVersion every record of the group ran at.
GAME, DATA_VERSION = "26.4.1", 5141

#: The widths the family runs, each a count of its one tiling, and those
#: between them, which no record pins: a unit on stone is ``run`` at the
#: first and ``tiled`` at the second.
RUN, TILED = (1, 2, 3, 8), (4, 5, 6, 7)

#: The scenario each case is asked, and so the cases.
TWIN = "alu_1_twin"
SCENARIOS = {"alu_1": "table", "alu_2": "table", "alu_3": "table",
             "alu_8": "vectors", TWIN: "table"}

#: The layouts the group adds to the shipped table, the verdicts, one a
#: layout a frame, and the table's size before it -- group 17's -- and after.
LAYOUTS, VERDICTS = 5, 40
BEFORE, AFTER = (2132, 508), (2172, 513)

#: How many tilings the shipped table holds after the group: the twenty-seven
#: before it and the unit's.
TILINGS = 28

#: Copies a case: one an execution, two launches of five repeats. The unit
#: holds no dust and no piston, so none stands at every class.
COPIES = pm.LAUNCHES * pm.REPEATS

#: The interior classes the probe stood every copy at, one an execution, the
#: ten it draws for every family that is not positional, as
#: ``tests/test_group14_runs.py`` pins them.
CLASSES = [11, 14, 48, 51, 85, 88, 122, 159, 196, 233]

#: Game ticks from ``b0`` thrown, every ``a`` lever on, to the carry lamp and
#: to the zero lamp, by width, as G-V1 vendored them in every copy of every
#: frame; and the settle each read waits, by width. Written out here and
#: never read from the code.
MEASURES = {1: {"ripple": 42, "zero": 56}, 2: {"ripple": 50, "zero": 64},
            3: {"ripple": 58, "zero": 72}, 8: {"ripple": 98, "zero": 112}}
SETTLES = {1: 76, 2: 84, 3: 92, 8: 132}

#: The step of its scenario, counted from 0, that the twin first fails at --
#: the read after the ``a`` lever is on, which asks ``r0`` lit -- the failure
#: as a record words it, and the tick it was read at.
TWIN_STEP, TWIN_TICK = 7, 96
TWIN_FAILURE = f"expect #{TWIN_STEP} at (8, 4, 15) asked {{lit: true}}"

LEVER, LAMP = "minecraft:lever", "minecraft:redstone_lamp"

#: The first twelve hex digits of :func:`records_digest` of each family
#: vendored before the group, read off the fixtures committed at 6815b3e, the
#: commit it was built on. The forty-two of them that had run at 26.4 read the
#: same from that game's records, so a game update need not move one; a family
#: given a case, or whose records a run means to change, takes its new one from
#: the failure that names it.
EARLIER_RECORDS = {
    "adders": "651598bf4f7d", "amenities": "ec6baa1fc905", "apiaries": "7eeda9dc0ca7",
    "bamboos": "6855a08d2ce0", "bench": "3dd8aa276e60", "bolts": "5402523fab2a",
    "bombers": "76790192c3ae", "bookkeys": "8bbfee259add", "bubbles": "d1999ef3bed8",
    "canes": "cde81656c6d9", "clocks": "859fc35614e4", "cookers": "2aac9db7c642",
    "displays": "a502c6b89d60", "doors": "8e692cbc312b", "doors3": "7a94407cf3a8",
    "doors4": "3ea96ef70168", "droppers": "89689ad2d90d", "elevators": "c1dd5184689a",
    "entrances": "1e08d653a50a", "fields": "118e14fbc359", "flipflops": "5377be33f6c9",
    "flyers": "d5826f213b94", "gourds": "42ee584ef8c6", "grinders": "44605078ba64",
    "halls": "a71466cb88d0", "harvesters": "b5132467762d", "ironworks": "17201cbc0052",
    "itemways": "8d4661910050", "jebs": "4e725033f007", "lifts": "e9433f0c3536",
    "lights": "68e485a68e4b", "locks": "ffc2f591567c", "memories": "ad60456d9a6a",
    "motion": "dedf79a6d23a", "notes": "8f881f5c3a93", "paintings": "332476e1722e",
    "parts": "75fe6fb7f81a", "pens": "3b19b76b0623", "pistons": "3a28d1355bd4",
    "portals": "972a5be59676", "rams": "b983f6c9205c", "sensors": "338b6a91c6f9",
    "shears": "4562508cdba9", "shows": "79625e646689", "smelters": "7a447ebd080c",
    "sorters": "df7a90c1c05f", "stations": "dbd527bcf0ae", "stores": "9fd45bc33106",
    "streams": "d777abd2f8bc", "timbers": "fc61c980a2a7", "towers": "375d264b5195",
    "unloads": "6e54521e4e14", "vaults": "b0000b5a69f3",
}


@functools.lru_cache(maxsize=None)
def made() -> tuple:
    """``(sample, case id, circuit, scenarios, expect)`` of every case of the
    rule, in the catalog's order, built once a process."""
    entry, = [found for found in catalog.RULES if found.rule == RULE]
    return tuple((sample, *case) for sample in catalog.samples(entry)
                 for case in sample.cases())


@functools.lru_cache(maxsize=None)
def circuits() -> dict:
    """``{case id: unplaced circuit}`` for every case."""
    return {case_id: circuit for _, case_id, circuit, _, _ in made()}


def document() -> dict:
    """``fixtures/machines/alus.json``, the process's one parse of it: read
    and never changed."""
    return probe_tests.family_fixture(FAMILY)


def records() -> list:
    return document()["cases"]


def frame_of(record: dict) -> tuple:
    return (record["facing"], record["mirrored"])


def key_of(record: dict) -> tuple:
    return (record["rule"], *frame_of(record), record["scenario_name"])


def records_of(case_id: str) -> list:
    """The raw records of ``case_id``, in ``FRAMES`` order."""
    return sorted((record for record in records() if record["rule"] == case_id),
                  key=lambda record: FRAMES.index(frame_of(record)))


def size_of(table) -> tuple:
    """``(verdicts, layouts)`` of ``{pin: verdicts}``."""
    return sum(len(found) for found in table.values()), len(table)


def vendored_by(families) -> dict:
    """The shipped table's pins whose every verdict is of ``families``."""
    return {pin: found for pin, found in proven.VERDICTS.items()
            if {verdict.family for verdict in found} <= set(families)}


def families_of(tiling) -> set:
    """The families whose verdicts pin a tiling's counts."""
    return {verdict.family for _, pin in tiling.counts
            for verdict in proven.VERDICTS[pin]}


def records_digest(family: str) -> str:
    """The sha256 of what ``family``'s committed records say the game did, in
    an order of their own: each record's case, its layout as pinned and as
    placed, and its verdict, and its measures and its trace's digest but where
    the probe says they are chance from run to run
    (``probe_machines.trace_by_chance``). Its seamed residues are left out,
    which every ``--all`` plans anew."""
    said = []
    for record in probe_tests.family_fixture(family)["cases"]:
        chance = pm.trace_by_chance(compiled_cases()[key_of(record)])
        said.append([*key_of(record), record["pin"], record["placed"], record["verdict"],
                     None if chance else [record["measures"], record["trace"]]])
    text = json.dumps(sorted(said, key=lambda line: line[:4]), sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def shipped_proof(placed, facing: str, mirrored: bool):
    """``proof_of`` over the shipped tables, none patched, for ``placed`` at
    its site in a 26.4.1 world, as ``Builder.machine`` asks it."""
    low, high = placed.box(volume=False)
    tiles = None if placed.tiles is None else (placed.tiles.count,
                                               unit_fillings(placed))
    return proof_of(placed.layout_digest(), facing=facing, mirrored=mirrored,
                    placed=placed.placed_digest(), reference=low,
                    size=tuple(top - bottom + 1 for bottom, top in zip(low, high)),
                    world_version=DATA_VERSION, class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    tiling=placed.tiling_digest(),
                    placed_tiling=placed.placed_tiling_digest(), tiles=tiles)


class RecordTests(unittest.TestCase):
    """The family as the catalog's samples compile it: every case recorded in
    eight frames, pinned to its circuit, in 26.4.1; the unit passing and its
    twin failing in every copy."""

    def test_the_family_records_its_cases_in_eight_frames(self):
        """The fixture holds exactly the cases the catalog's samples make --
        each case and its one scenario, in all eight frames -- each record
        pinned to the unturned circuit it was compiled from and to its turn
        as placed; none positional and none a stage, ten copies at the ten
        interior classes of :data:`CLASSES` and no residue."""
        self.assertEqual({case_id: tuple(s.name for s in scenarios)
                          for _, case_id, _, scenarios, _ in made()},
                         {case_id: (name,) for case_id, name in SCENARIOS.items()})
        self.assertEqual(len({circuit.layout_digest() for circuit in circuits().values()}),
                         LAYOUTS)
        found = [key_of(record) for record in records()]
        self.assertEqual(len(found), VERDICTS)
        self.assertEqual(sorted(found), sorted(
            (case_id, facing, mirrored, name) for case_id, name in SCENARIOS.items()
            for facing, mirrored in FRAMES))
        for record in records():
            with self.subTest(case=key_of(record)):
                case = compiled_cases()[key_of(record)]
                self.assertEqual(
                    (record["pin"], record["placed"], record["positional"],
                     case.positional, case.family),
                    (circuits()[record["rule"]].layout_digest(), case.placed, False,
                     False, FAMILY))
                self.assertEqual((record.get("stage", False), pm.is_stage(case)),
                                 (False, False))
                self.assertEqual(record["runs"],
                                 {"copies": COPIES, "launches": pm.LAUNCHES,
                                  "repeats": pm.REPEATS})
                self.assertEqual((record["classes"], record["seams"]), (CLASSES, []))
        self.assertEqual(COPIES, 10)

    def test_every_record_ran_in_26_4_1_with_the_frozen_driver(self):
        """The fixture names 26.4.1 at DataVersion 5141, the shipped table's
        game, its bench the frozen driver's digest and protocol 2; and every
        record, read through ``scenario.read_cases``, names 26.4.1."""
        data = document()
        self.assertEqual((data["family"], data["game"], data["data_version"],
                          data["bench"], data["protocol"]),
                         (FAMILY, GAME, DATA_VERSION, proven.BENCH, 2))
        found = sc.read_cases(os.path.join(MACHINES, f"{FAMILY}.json"))
        self.assertEqual((len(found), {record.game for record in found}),
                         (VERDICTS, {GAME}))
        self.assertTrue(proven.BENCH.startswith("65a6f7373fb8"))
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION), (GAME, DATA_VERSION))

    def test_the_unit_passes_in_every_frame_and_its_twin_fails(self):
        """The unit passed at each width in each of the eight frames, every
        copy holding; its twin's failed, no copy holding. Either way every
        copy left one trace, whose digest is the record's, and the wake
        changed nothing, the ``carry`` and ``xor`` levers stored on among
        what it left alone. Each judged again from that trace says the same.
        Its verdicts, read off the fixture and the shipped table alike, are
        one a frame in ``FRAMES`` order, each run in 26.4.1 at DataVersion
        5141, two launches of five repeats, at every class and no residue."""
        table = sc.read_verdicts(os.path.join(MACHINES, f"{FAMILY}.json"))
        self.assertEqual([case_id for _, case_id, _, _, expect in made()
                          if expect == "fail"], [TWIN])
        for _, case_id, circuit, _, expect in made():
            held = COPIES if expect == "pass" else 0
            found = records_of(case_id)
            self.assertEqual([frame_of(record) for record in found], list(FRAMES))
            for record in found:
                with self.subTest(case=key_of(record)):
                    self.assertEqual(
                        (record["verdict"], record["expect"], record["held"],
                         record["deterministic"], record["wake_changes"]),
                        (expect, expect, held, True, 0))
                    judgment = vendored_judgment(FAMILY, *key_of(record)).traced()
                    self.assertEqual(
                        (judgment.verdict, judgment.copies, judgment.held,
                         judgment.deterministic, judgment.wake_changes, judgment.digests),
                        (expect, COPIES, held, True, 0, (record["trace"],)))
            pin = circuit.layout_digest()
            for verdicts in (table[pin], proven.VERDICTS[pin]):
                self.assertEqual([(v.facing, v.mirrored) for v in verdicts], list(FRAMES))
                for verdict in verdicts:
                    self.assertEqual(
                        (verdict.rule, verdict.family, verdict.outcome,
                         verdict.scenarios, verdict.game, verdict.data_version,
                         verdict.launches, verdict.repeats, verdict.positional,
                         verdict.classes, tuple(verdict.seams)),
                        (case_id, FAMILY, expect, (SCENARIOS[case_id],), GAME,
                         DATA_VERSION, pm.LAUNCHES, pm.REPEATS, False,
                         proven.ALL_CLASSES, ()))

    def test_the_shipped_table_holds_the_groups_40_verdicts_over_5_layouts(self):
        """The shipped table holds the group's verdicts, eight a layout over
        its five layouts, each pinned by this family alone, and the 2,132 over
        508 before them, counted over the families named before the group:
        2,172 over 513 over the families named up to it."""
        pins = {circuit.layout_digest() for circuit in circuits().values()}
        self.assertEqual(set(vendored_by({FAMILY})), pins)
        self.assertEqual(size_of(vendored_by({FAMILY})), (VERDICTS, LAYOUTS))
        before = probe_tests.FAMILIES_BEFORE_GROUP18
        self.assertNotIn(FAMILY, before)
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        self.assertEqual(size_of(vendored_by(before | {FAMILY})), AFTER)
        # The probe's pins count the same group the same way.
        self.assertEqual((probe_tests.AFTER_GROUP17, probe_tests.GROUP18_FAMILIES,
                          probe_tests.AFTER_GROUP18),
                         (BEFORE, {FAMILY: (VERDICTS, LAYOUTS)}, AFTER))
        self.assertIn(FAMILY, probe_tests.FAMILIES)
        self.assertEqual(size_of(proven.VERDICTS),
                         (probe_tests.SHIPPED_VERDICTS, probe_tests.SHIPPED_LAYOUTS))


class MeasureTests(unittest.TestCase):
    """The longest ripple there is, as the game timed it."""

    def test_every_ripple_is_the_arithmetics_tick_for_tick(self):
        """With every ``a`` lever on, ``b0`` lit the carry lamp and the zero
        lamp at :data:`MEASURES`' ticks in every frame at 1, 2, 3 and 8 bits,
        which is ``Alu.arithmetic`` at each, 8 ticks a bit; one trace a
        frame, so no spread."""
        self.assertEqual(tuple(MEASURES), RUN)
        for bits, wanted in MEASURES.items():
            self.assertEqual(Alu.arithmetic(bits), wanted)
            self.assertEqual(wanted, {"ripple": 34 + 8 * bits, "zero": 48 + 8 * bits})
            found = records_of(f"alu_{bits}")
            self.assertEqual(len(found), len(FRAMES))
            for record in found:
                with self.subTest(bits=bits, frame=frame_of(record)):
                    self.assertEqual((record["measures"], record["spread"]), (wanted, None))
                    self.assertEqual(
                        vendored_judgment(FAMILY, *key_of(record)).measures, wanted)

    def test_the_twin_carries_as_the_unit_does_and_its_zero_lamp_never_goes_dark(self):
        """Glass in bit 0's result block is past the carry, so the twin's
        ripple is the unit's; and its zero lamp, lit before ``b0`` was
        thrown, had no moment of lighting to measure."""
        for record in records_of(TWIN):
            with self.subTest(frame=frame_of(record)):
                self.assertEqual(record["measures"], {**MEASURES[1], "zero": None})


#: The levers on under each of the five functions, as a player sets them, and
#: what each makes of two numbers, kept to ``mask``, with the carry lamp.
FUNCTIONS = {
    frozenset({"carry", "xor"}): lambda a, b, mask: (a + b & mask, a + b > mask),
    frozenset({"sub", "carry", "xor"}): lambda a, b, mask: (a - b & mask, a >= b),
    frozenset({"xor"}): lambda a, b, mask: (a ^ b, False),
    frozenset({"and", "xor"}): lambda a, b, mask: (a | b, False),
    frozenset({"and"}): lambda a, b, mask: (a & b, False)}
ADD, SUBTRACT, XOR, OR, AND = FUNCTIONS

#: The pairs of numbers the 3-bit table asks of XOR, OR and AND.
PAIRS = {(0, 0), (7, 7), (5, 2), (2, 5), (7, 0), (0, 7), (3, 6), (6, 3)}

#: What the ``vectors`` ask at 8 bits, in the order they are set.
VECTORS = (
    [(ADD, a, b) for a, b in ((255, 1), (255, 255), (170, 85), (85, 85), (128, 128),
                              (1, 127), (15, 1), (24, 8), (0, 0))]
    + [(SUBTRACT, a, b) for a, b in ((0, 1), (0, 0), (1, 1), (128, 1), (85, 170),
                                     (170, 85), (255, 255), (200, 200))]
    + [(XOR, a, b) for a, b in ((170, 85), (255, 255), (240, 60), (85, 85))]
    + [(AND, a, b) for a, b in ((170, 85), (255, 255), (240, 60), (85, 170))]
    + [(OR, a, b) for a, b in ((170, 85), (255, 255), (240, 60), (0, 0))])


def answered(on: frozenset, bits: int) -> tuple:
    """``(answer, carry)`` under any setting of the levers, worked out by hand
    a bit at a time: what goes into a bit's sum is its ``a`` and its ``b`` --
    ``b`` turned over while ``sub`` is on -- and the carry from the bit
    below, a one into bit 0 while ``sub`` is. ``xor`` lets a bit's term
    through where one of the two is set, ``and`` where both are, and
    ``carry`` lets the carries in and the last one out."""
    answer, into = 0, "sub" in on
    for bit in range(bits):
        pair = (f"a{bit}" in on) + ((f"b{bit}" in on) != ("sub" in on))
        term = (pair == 1 and "xor" in on) or (pair == 2 and "and" in on)
        answer |= (term != (into and "carry" in on)) << bit
        into = pair + into >= 2
    return answer, into and "carry" in on


def read_back(record: dict) -> list:
    """What ``record``'s trace read: ``[(levers on, lamps lit, ticks since
    the last lever), ...]``, each lever and lamp by its name, one entry for
    the reads of one tick. A lever is found as the one before left it, and
    the levers thrown between two reads are thrown in one tick, or the trace
    is refused."""
    case = compiled_cases()[key_of(record)]
    unit = Alu(int(record["rule"].split("_")[1]))
    named = {cell: name for found in (unit.levers, unit.lamps)
             for name, cell in found.items()}
    names: dict = {}

    def name_of(at) -> str:
        at = tuple(at)
        if at not in names:
            names[at] = named[pm.local_cell(case, at)]
        return names[at]

    on, found, since, last = {"carry", "xor"}, [], None, None
    thrown = set()
    for tick, kind, data in document()["traces"][record["trace"]]["events"]:
        if kind == "use":
            name = name_of(data["at"])
            stood = data["found"].endswith("powered=true]")
            if (name in on) != stood or not data["found"].startswith(LEVER):
                raise AssertionError(f"{name} used at tick {tick} was {data['found']}")
            on ^= {name}
            since = tick
            thrown.add(tick)
            if len(thrown) > 1:
                raise AssertionError(f"levers of one setting used at {sorted(thrown)}")
        elif kind == "record":
            if last != tick:
                found.append((frozenset(on), {},
                              None if since is None else tick - since))
                last = tick
                thrown.clear()
            found[-1][1][name_of(data["at"])] = {
                f"{LAMP}[lit=true]": True, f"{LAMP}[lit=false]": False}[data["state"]]
    return found


class ReadTests(unittest.TestCase):
    """Every read of every passing trace, in every frame: each lamp held to
    arithmetic worked out here, and each walk to the settings it was to
    reach. Of the rule only its tables of cells are read."""

    def walked(self, bits: int) -> list:
        """The settings the unit of ``bits`` was read at after its opening
        -- at rest, with every ``a`` lever on, with ``b0`` on as well, and at
        rest again -- each ``(function levers, a, b)``, in order and in every
        frame the same. Every lamp of every read is right, and each read came
        one settle after its last lever, the opening's third one settle after
        the zero lamp lit."""
        rest, every = (ADD, 0, 0), (1 << bits) - 1
        names = [f"r{bit}" for bit in range(bits)] + ["carry", "zero"]
        settle = SETTLES[bits]
        self.assertEqual(Alu.settle(bits), settle)
        walks = []
        for record in records_of(f"alu_{bits}"):
            walk, waited = [], []
            for index, (on, lit, ticks) in enumerate(read_back(record)):
                a, b = (sum(1 << bit for bit in range(bits) if f"{name}{bit}" in on)
                        for name in "ab")
                function = on & {"sub", "and", "xor", "carry"}
                answer, carry = answered(on, bits)
                if function in FUNCTIONS:
                    self.assertEqual((answer, carry), FUNCTIONS[function](a, b, every))
                wanted = dict(zip(names, [bool(answer >> bit & 1) for bit in range(bits)]
                                  + [carry, answer == 0]))
                if lit != wanted:
                    self.fail(f"alu_{bits} {frame_of(record)}, read {index}, "
                              f"{sorted(on)}: the lamps showed {lit}, not {wanted}")
                walk.append((function, a, b))
                waited.append(ticks)
            self.assertEqual(walk[:4], [rest, (ADD, every, 0), (ADD, every, 1), rest])
            self.assertEqual(waited, [None, settle, MEASURES[bits]["zero"] + settle]
                             + [settle] * (len(walk) - 3))
            walks.append(walk[4:])
        self.assertEqual((len(walks), [walk for walk in walks if walk != walks[0]]),
                         (len(FRAMES), []))
        self.assertEqual(walks[0][-1], rest)
        return walks[0]

    def test_one_bit_is_right_at_all_sixty_four_settings(self):
        """Every pair of bits under every setting of the four function levers,
        each read once."""
        walk = self.walked(1)
        self.assertEqual((len(walk), len(set(walk))), (64, 64))

    def test_two_bits_are_right_at_every_pair_under_five_functions(self):
        """Eighty-eight steps: the sixteen pairs under each of the five, and
        the steps between them."""
        walk = self.walked(2)
        self.assertEqual(len(walk), 88)
        self.assertLessEqual({(function, a, b) for function in FUNCTIONS
                              for a in range(4) for b in range(4)}, set(walk))

    def test_three_bits_add_and_subtract_every_pair(self):
        """A hundred and sixty steps: all sixty-four pairs added and
        subtracted, and :data:`PAIRS` under XOR, OR and AND."""
        walk = self.walked(3)
        self.assertEqual(len(walk), 160)
        asked = {function: {(a, b) for found, a, b in walk if found == function}
                 for function in FUNCTIONS}
        pairs = {(a, b) for a in range(8) for b in range(8)}
        self.assertEqual(asked, {ADD: pairs, SUBTRACT: pairs, XOR: PAIRS, OR: PAIRS,
                                 AND: PAIRS})

    def test_eight_bits_are_right_at_every_directed_pair(self):
        """:data:`VECTORS` in their order, every lever of each thrown in one
        tick, and the rest: a carry run the whole width, started and killed
        part way, and an answer of 0 reached under every function."""
        self.assertEqual(self.walked(8), VECTORS + [(ADD, 0, 0)])
        zero = {function for function, a, b in VECTORS
                if FUNCTIONS[function](a, b, 255)[0] == 0}
        self.assertEqual(zero, set(FUNCTIONS))


class TwinTests(unittest.TestCase):

    def test_it_first_fails_at_step_7(self):
        """The twin's one scenario is the 1-bit unit's, its step 7 the first
        that asks ``r0`` lit, which is what ``Alu.twin_read`` answers; the
        one read of ``r0`` before it, at rest, asks it dark, as the twin
        leaves it. In every copy of every frame that read failed first, 96
        ticks in."""
        unit = Alu(1)
        (_, twin, (scenario,), expect) = next(
            case for case in unit.cases() if case[0] == TWIN)
        self.assertEqual((twin, expect), (unit.twin(), "fail"))
        self.assertEqual(unit.twin_read(), TWIN_STEP)
        lamp = unit.lamps["r0"]
        self.assertEqual([(index, dict(step.props))
                          for index, step in enumerate(scenario.steps[:TWIN_STEP + 1])
                          if isinstance(step, Expect) and step.at == lamp],
                         [(2, {"lit": "false"}), (TWIN_STEP, {"lit": "true"})])
        found = records_of(TWIN)
        self.assertEqual(len(found), len(FRAMES))
        for record in found:
            with self.subTest(frame=frame_of(record)):
                group, = record["groups"]
                self.assertEqual((group["copies"], group["classes"], group["trace"]),
                                 (COPIES, CLASSES, record["trace"]))
                first = record["failures"][0]
                self.assertEqual((first["expect"], first["observed"], first["tick"]),
                                 (TWIN_FAILURE, f"{LAMP}[lit=false]", TWIN_TICK))

    def test_it_fails_wherever_the_answer_is_1_and_nowhere_else(self):
        """``r0`` never lights and the zero lamp never goes dark, so both
        fail at every read whose answer is 1, twenty-nine of them, and no
        other lamp at any: the carry lamp is right throughout."""
        unit = Alu(1)
        for record in records_of(TWIN):
            with self.subTest(frame=frame_of(record)):
                outcome, = vendored_judgment(FAMILY, *key_of(record)).outcomes
                wrong = [(f.cell, f.asked, f.found, f.kind) for f in outcome.failures]
                self.assertEqual(wrong, [
                    (unit.lamps["r0"], "{lit: true}", f"{LAMP}[lit=false]", "assertion"),
                    (unit.lamps["zero"], "{lit: false}", f"{LAMP}[lit=true]",
                     "assertion")] * 29)
                ones = [on for on, _, _ in read_back(record) if answered(on, 1)[0]]
                self.assertEqual(len(ones), 29)


class WidthTests(unittest.TestCase):

    def test_the_tiled_widths_are_4_to_7_and_the_widest_is_run(self):
        """Every width there is, each once: those with a case are the
        samples, ``MOST`` the last of them, and those with none are 4 to 7."""
        cased = {bits: bool(Alu(bits).cases()) for bits in range(1, Alu.MOST + 1)}
        self.assertEqual(tuple(bits for bits, found in cased.items() if found), RUN)
        self.assertEqual(tuple(bits for bits, found in cased.items() if not found), TILED)
        self.assertEqual((Alu.SAMPLES, Alu.MOST), (RUN, RUN[-1]))

    def test_a_tiled_width_is_the_samples_tiling_at_its_own_count(self):
        """What ``tiled`` stands on: each width between is of the one tiling
        the samples are, its count its bits, and a layout none of them is."""
        found = {bits: Alu(bits).circuit() for bits in RUN + TILED}
        self.assertEqual({bits: circuit.tiles.count for bits, circuit in found.items()},
                         {bits: bits for bits in found})
        self.assertEqual(len({circuit.tiling_digest() for circuit in found.values()}), 1)
        self.assertEqual(len({circuit.layout_digest() for circuit in found.values()}),
                         len(found))


class TilingTests(unittest.TestCase):
    """``proven.TILINGS``' one tiling of the group, and the tiling keys of
    every record of the family."""

    def test_the_units_tiling_is_run_at_1_2_3_and_8_bits(self):
        """Keyed by the unit's tiling digest, its counts the samples' widths,
        each that sample's own layout, which only ``alus`` pins; each frame's
        placed digest the turned tiling the code makes; no unit holding an
        item."""
        digest = circuits()["alu_1"].tiling_digest()
        tiling = proven.TILINGS[digest]
        self.assertEqual(tiling.counts, tuple(
            (bits, circuits()[f"alu_{bits}"].layout_digest()) for bits in RUN))
        self.assertEqual(families_of(tiling), {FAMILY})
        self.assertEqual(tiling.placed, tuple(
            (facing, mirrored, circuits()["alu_1"].turned(
                Frame((0, 0, 0), facing, mirrored=mirrored)).placed_tiling_digest())
            for facing, mirrored in FRAMES))
        self.assertEqual(tiling.fillings, ())

    def test_the_table_holds_twenty_eight_tilings_one_of_them_the_groups(self):
        """Twenty-eight tilings of the families named up to this group: the
        twenty-seven before it, each still held by its own group's test, and
        the unit's, which its twin is no count of. Counted over those families
        by name, never as the whole table."""
        before = probe_tests.FAMILIES_BEFORE_GROUP18
        named = before | set(probe_tests.GROUP18_FAMILIES)
        upto = {digest for digest, tiling in proven.TILINGS.items()
                if families_of(tiling) <= named}
        earlier = {digest for digest, tiling in proven.TILINGS.items()
                   if families_of(tiling) <= before}
        self.assertEqual((len(earlier), len(upto)), (TILINGS - 1, TILINGS))
        self.assertEqual(upto - earlier, {circuits()["alu_1"].tiling_digest()})
        self.assertIsNone(circuits()[TWIN].tiles)

    def test_every_record_of_the_unit_carries_its_tiling_keys(self):
        """Every record of the unit carries ``tiling``, ``placed_tiling``,
        ``tiles`` and ``items`` -- its tiling digest, the turned circuit's at
        the record's frame, its bits and no filling -- and its twin's
        none."""
        unit = circuits()["alu_1"]
        placed = {frame: unit.turned(Frame((0, 0, 0), frame[0], mirrored=frame[1]))
                  .placed_tiling_digest() for frame in FRAMES}
        for record in records():
            with self.subTest(case=key_of(record)):
                keys = tuple(record.get(key) for key in
                             ("tiling", "placed_tiling", "tiles", "items"))
                self.assertEqual(keys, (None,) * 4 if record["rule"] == TWIN else (
                    unit.tiling_digest(), placed[frame_of(record)],
                    int(record["rule"].split("_")[1]), []))


class ProofTests(unittest.TestCase):
    """Every width of the unit, placed, under the shipped tables."""

    #: The floor block under each one's local ``(0, 0, 0)``, a whole region
    #: apart: no case of the family is positional, so either is as good.
    SITES = ((20, FLOOR, 20), (532, FLOOR, -500))

    def proved(self, unit, at, facing, mirrored):
        return shipped_proof(unit.turned(Frame(at, facing, mirrored=mirrored)),
                             facing, mirrored)

    def assertProved(self, bits: int, level: str):
        """``level`` in 26.4.1 in every frame at the first site, and in one
        frame, another for each width, at the second."""
        asked = [(self.SITES[0], *frame) for frame in FRAMES]
        asked.append((self.SITES[1], *FRAMES[bits % len(FRAMES)]))
        for at, facing, mirrored in asked:
            with self.subTest(bits=bits, at=at, frame=(facing, mirrored)):
                found = self.proved(Alu(bits), at, facing, mirrored)
                self.assertEqual((found.level, found.game, found.reason, found.staged),
                                 (level, GAME, "", ()), str(found))
                self.assertTrue(str(found).startswith(f"{level}, {GAME}: "), str(found))

    def test_1_2_3_and_8_bits_are_run_in_every_frame(self):
        """Each sample is pinned by a verdict a frame and is ``run``, the
        widest among them."""
        for bits in RUN:
            self.assertEqual(len(sc.verdicts(Alu(bits).circuit().layout_digest())),
                             len(FRAMES))
            self.assertProved(bits, "run")

    def test_4_to_7_bits_are_tiled_in_every_frame(self):
        """No verdict pins a width between, and each is ``tiled``."""
        for bits in TILED:
            self.assertEqual(sc.verdicts(Alu(bits).circuit().layout_digest()), ())
            self.assertProved(bits, "tiled")

    def test_a_casing_the_game_did_not_run_is_no_verdicts(self):
        """On andesite the unit is pinned by no verdict and proved by nothing,
        at a width of a sample as between two: one member of a casing class
        opens none, and a tiling is of its casing."""
        for bits in (2, 5):
            unit = Alu(bits, "minecraft:andesite")
            self.assertEqual(sc.verdicts(unit.circuit().layout_digest()), ())
            self.assertNotIn(unit.circuit().class_digest(), proven.CLASSES)
            self.assertNotIn(unit.circuit().tiling_digest(), proven.TILINGS)
            for facing, mirrored in FRAMES:
                with self.subTest(bits=bits, frame=(facing, mirrored)):
                    self.assertEqual(
                        self.proved(unit, self.SITES[0], facing, mirrored).level, "static")


class PlayTests(unittest.TestCase):
    """What the group's runs left the shipped tables: nothing new of play, of
    casing classes or of stages."""

    def test_the_play_table_keeps_its_twenty_four_entries(self):
        """``proven.PLAYED`` holds the twenty-four entries group 17 left.
        Every passing record played a lever's ``powered`` and a lamp's
        ``lit``, both in it already, and nothing of the build; a twin's, a
        fail, plays nothing."""
        self.assertEqual(len(proven.PLAYED), 24)
        self.assertEqual(set(proven.PLAYED),
                         group3.PLAYED_BEFORE | {group3.CANE} | group3.PLAYED_LATER)
        played = {LEVER: ["powered"], LAMP: ["lit"]}
        for block, names in played.items():
            self.assertLessEqual(set(names), proven.PLAYED[block], block)
        for record in records():
            with self.subTest(case=key_of(record)):
                self.assertEqual((record["played"], record["build_changes"]),
                                 (None, None) if record["rule"] == TWIN else (played, {}))

    def test_the_classes_and_the_staged_pins_stand_as_they_were(self):
        """``proven.CLASSES`` holds the two casing classes phase 3 opened and
        ``proven.STAGED`` the three pins group 16 left, none the group's: the
        unit ran in one casing and declares no stage."""
        pins = {record["pin"] for record in records()}
        self.assertEqual(len(pins), LAYOUTS)
        members = {member for found in proven.CLASSES.values() for member in found.members}
        self.assertEqual((len(proven.CLASSES), members & pins), (2, set()))
        self.assertEqual((len(proven.STAGED), set(proven.STAGED) & pins), (3, set()))


class EarlierTests(unittest.TestCase):
    """The fifty-three families vendored before the group, as they stood."""

    def test_the_fifty_three_families_before_stand_as_they_were(self):
        """The fifty-three families named before the group are the committed
        families but the group's one, each fixture there and naming 26.4.1;
        their verdicts are the 2,132 over 508 the table held after group 17,
        each group's families adding what its own pins count, no layout of
        theirs pinned by the group's; and each family's fixture records
        exactly the verdicts the table holds of it."""
        before = probe_tests.FAMILIES_BEFORE_GROUP18
        self.assertEqual(len(before), 53)
        self.assertEqual(before, set(probe_tests.FAMILIES) - {FAMILY})
        self.assertEqual(size_of(vendored_by(before)), BEFORE)
        shipped: dict = {}
        for pin, found in proven.VERDICTS.items():
            names = {verdict.family for verdict in found}
            self.assertTrue(names <= before or names == {FAMILY}, pin)
            for verdict in found:
                shipped.setdefault(verdict.family, {}).setdefault(pin, []).append(verdict)
        for n in range(1, 18):
            for family, size in getattr(probe_tests, f"GROUP{n}_FAMILIES").items():
                with self.subTest(group=n, family=family):
                    self.assertEqual(size_of(vendored_by({family})), size)
        for family in sorted(before):
            with self.subTest(family=family):
                data = probe_tests.family_fixture(family)
                self.assertEqual((data["game"], data["data_version"]), (GAME, DATA_VERSION))
                self.assertEqual({pin: list(found) for pin, found
                                  in sc.fixture_verdicts(data).items()}, shipped[family])

    def test_no_record_of_theirs_moved(self):
        """Every record of the fifty-three says what it said before the group:
        its layout, its verdict, and each measure and trace that is not
        chance, held family by family to :data:`EARLIER_RECORDS`."""
        self.assertEqual(set(EARLIER_RECORDS), probe_tests.FAMILIES_BEFORE_GROUP18)
        for family, digest in EARLIER_RECORDS.items():
            with self.subTest(family=family):
                self.assertEqual(records_digest(family)[:12], digest)


class WriteTests(MachineSceneCase):
    """``Builder.machine`` at its default proof over the shipped tables."""

    def wider(self):
        """The stone scene with a ring of finished air chunks round it, so
        that every chunk within hearing of a lever is there to read."""
        _, save = self.scene()
        save.create_chunks((-32, 0, -32), (63, 0, 63))
        return save

    def laid(self, bits: int, level: str, facing: str, at) -> tuple:
        """``(builder, save, placed)``: the unit written at ``level``,
        every cell as planned, each lever walked to."""
        unit, save = Alu(bits), self.wider()
        placed = unit.turned(Frame(at, facing))
        b = Builder(save)
        result = b.machine(placed, dig=True, doorstep=placed.world_cell(unit.doorstep))
        self.assertEqual((result.proof.level, result.proof.game), (level, GAME),
                         str(result.proof))
        planned = placed.world_cells()
        self.assertEqual(result.written + result.already, len(planned))
        for cell, state in planned.items():
            self.assertEqual(save.get_block(*cell).canonical(), state, cell)
        self.assertEqual(unit.passage(placed, save), [])
        return b, save, placed

    def assertLaidAndFinished(self, *asked):
        """:meth:`laid`, then ``finish()`` finding nothing of the unit and
        leaving it at rest."""
        b, save, placed = self.laid(*asked)
        finished = b.finish()
        self.assertEqual((finished.machines, finished.machines_not_at_rest,
                          finished.machines_checked), ([], [], 1))
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_five_bits_are_written_tiled_and_left_as_written(self):
        """A width the game did not run."""
        self.assertLaidAndFinished(5, "tiled", "south", (0, FLOOR, 8))

    def test_the_widest_is_written_at_run_and_left_as_written(self):
        """``Alu.MOST`` bits, which the static check still follows from every
        lever to every lamp as it is written."""
        self.assertLaidAndFinished(Alu.MOST, "run", "west", (40, FLOOR, -20))


if __name__ == "__main__":
    unittest.main()
