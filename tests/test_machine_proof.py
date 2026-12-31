"""The proof's reasons, its class path and its refusal: ``proof.py`` as
phase 3 grows it.

``ReasonTests`` hold every step of the exact lookup to the
:attr:`Proof.reason` it gives and to the ``why`` it has always given (the
step-by-step tests of the lookup itself are ``tests/test_machine.py``'s
``ProofLookupTests``, which stay as they are). ``EquivalentTests`` hold the
class path, c1 to c7, over hand-built verdict and class tables -- never the
shipped ``proven.py``, whose tables the game's runs vendor and which a new
run moves -- each answer's words exact. ``RefusalTests`` hold
``refuse_proof``'s words for every reason, and hold it to the writer's own
``MachineMixin._proof_refused`` for the reasons both know, until the writer
calls it. ``WriterClassTests`` hold the writer to handing the lookup the
layout's class digests, unturned and as placed: a cobblestone LampSwitch
written through ``Builder.machine`` at the default ``proof=``, over verdict
and class tables built here and patched in.

``UnitFillingTests`` hold ``unit_fillings``, what each unit of a tiled
circuit holds of its tiles' item class: the units alone, so a head or a tail
holding another item of the class moves the tiling digest and no filling.
``TiledTests`` hold the tiled path, t1 to t8, over hand-built verdict and
tiling tables, each answer's words exact; that it is asked only after the
exact answer and the class path, where the exact answer is ``static`` for
``unknown``, ``frame`` or ``site``; that no answer of a layout given no
tiling moves; and that a ``proven.py`` holding no ``TILINGS`` -- the shipped
one, today -- tiles nothing and refuses nothing. ``TiledRefusalTests`` hold
``refuse_proof``'s words for a tiling and for its item class.

``ShippedEquivalentTests`` alone read the shipped ``proven.py`` and the
vendored fixtures, nothing patched: what the game's run of phase 3 made of
the cross cases. LampSwitch and HopperRun are ``run`` on stone and on
andesite, the two members of their casing class the game ran,
``equivalent`` on cobblestone and on a Mix of the three, and ``static`` on
glass, another class, at interior sites of hash classes 0, 137 and 255 in
each of the eight frames; every class the table opens has two members
that passed in all eight; each cross case did what its rule's run did,
measure for measure, under the same scenario; and the writer lays a
cobblestone switch at the default ``proof=``, ``equivalent, 26.4.1``.

Every sentence pinned here is this library's own words, not anything the
game answered: the oracle is the lookup's documented order and the tables
each test builds, and for ``ShippedEquivalentTests`` the verdicts, classes
and measures the game's run vendored.
"""

from __future__ import annotations

import os
import re
import sys
import unittest
from typing import NamedTuple
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))

from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch)
from heaton_voxel.craft.build.machines.itemways import HopperRun  # noqa: E402
from heaton_voxel.craft.build.machines.mixin import MachineMixin  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit, Tiles)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    REASONS, Proof, proof_of, refuse_proof, unit_fillings)
from heaton_voxel.craft.contents import Stack  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES, hash_class, nearest_interior, read_cases, verdict_for)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402

#: The layout looked up, and the turned layout about to stand.
DIGEST = "a3f9c0e1d2b4" + "0" * 52
PLACED = "b" * 64

#: Two members of one casing class the game ran -- stone and andesite, say
#: -- and a third, and the class's digests, unturned and as placed at every
#: frame.
STONE = "5" * 64
ANDESITE = "6" * 64
GRANITE = "7" * 64
KLASS = "c" * 64
TURNED = "d" * 64

#: The cells' box of a layout the size of LampSwitch's.
SIZE = (11, 2, 12)

#: A seamed site: its hash's low 16 bits are 100, under the 993 an interior
#: site's footprint needs below it.
SEAMED = (100 - 31 * 64, 64, 0)

GAME = proven.GAME_VERSION
DV = proven.DATA_VERSION
WHAT = "machine 'lamp switch'"


def site_of(index: int) -> tuple:
    """A world cell whose site, for a layout of :data:`SIZE`, is interior
    and of hash class ``index``."""
    low, high = index % 16, index // 16
    word = 2000 + (low - 2000) % 16
    return (high * 65536 + word - 31 * 64, 64, 0)


def verdict(facing="south", mirrored=False, **fields):
    """A pass of the scenario on_off over every class at one turn and hand,
    unless told."""
    made = dict(facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=True, scenarios=("on_off",),
                scenario_digests=("e" * 64,), failed=None,
                rule="lamp_switch", family="amenities", placed=PLACED,
                deterministic=True, launches=2, repeats=5,
                game=GAME, data_version=DV)
    made.update(fields)
    return proven.Verdict(**made)


class CasingClass(NamedTuple):
    """``proven.CLASSES``'s entry, as the class path reads it."""

    members: tuple
    placed: tuple


def casing_class(*members, turned=TURNED) -> CasingClass:
    """A class of ``members`` that stands as ``turned`` at every frame."""
    return CasingClass(tuple(sorted(members)),
                       tuple((f, m, turned) for f, m in FRAMES))


def members_table(stone=None, andesite=None) -> dict:
    """Stone and andesite, each passing at every frame unless given its own
    verdicts."""
    every = tuple(verdict(f, m) for f, m in FRAMES)
    crossed = tuple(verdict(f, m, rule="lamp_switch_cross", placed="9" * 64)
                    for f, m in FRAMES)
    return {STONE: every if stone is None else stone,
            ANDESITE: crossed if andesite is None else andesite}


class ReasonTests(unittest.TestCase):
    """Each step of the exact lookup sets the reason ``proof.py``'s
    docstring gives that step (``proof.REASONS``), and gives the ``why`` it
    gave before the reason was added."""

    def look(self, table, *, reference=None, world_version=DV,
             **arguments) -> Proof:
        return proof_of(DIGEST, facing=arguments.pop("facing", "south"),
                        mirrored=arguments.pop("mirrored", False),
                        placed=arguments.pop("placed", PLACED),
                        reference=(site_of(137) if reference is None
                                   else reference),
                        size=SIZE, world_version=world_version,
                        verdicts=table, **arguments)

    def test_the_reasons_are_the_contracts(self):
        self.assertEqual(REASONS, ("", "unknown", "frame", "turned",
                                   "failed", "site", "class", "newer_world",
                                   "older_world", "unversioned_world",
                                   "chunk", "tiling"))

    def test_a_proof_of_ten_fields_still_constructs_and_has_no_reason(self):
        proof = Proof("run", GAME, "south", False, DIGEST, 0, 0, (), None,
                      "why")
        self.assertEqual(proof.reason, "")
        # Group 11 added a twelfth, last, field: whether the layout is a
        # shelled one, False unless told (tests/test_group11_proof.py);
        # group 14 a thirteenth before it, the stage names of a staged
        # proof, () unless told (tests/test_staged_proof.py).
        self.assertEqual(len(proof), 13)
        self.assertIs(proof.shell, False)
        self.assertEqual(proof.staged, ())
        self.assertEqual(str(proof), f"run, {GAME}: why")

    def test_1_unknown(self):
        proof = self.look({})
        self.assertEqual((proof.level, proof.reason), ("static", "unknown"))
        self.assertEqual(proof.why, "nothing here has run this layout in the "
                                    "game (layout a3f9c0e1d2b4...)")

    def test_2_frame(self):
        proof = self.look({DIGEST: (verdict("east"),
                                    verdict("north", True))})
        self.assertEqual((proof.level, proof.reason), ("static", "frame"))
        self.assertEqual(proof.why, "the game ran this layout facing east and "
                                    "facing north mirrored, and never facing "
                                    "south")

    def test_3_turned(self):
        for outcome, failed in (("pass", None), ("fail", "on_off: dark")):
            with self.subTest(outcome=outcome):
                proof = self.look({DIGEST: (verdict(
                    placed="f" * 64, outcome=outcome, failed=failed),)})
                self.assertEqual((proof.level, proof.reason),
                                 ("static", "turned"))
                self.assertEqual(proof.why, (
                    f"the game ran this layout facing south as "
                    f"ffffffffffff..., and here it would stand as "
                    f"bbbbbbbbbbbb...: craft's turn of a state has moved "
                    f"since, so that verdict says nothing of this layout; to "
                    f"run it again: python tools/probe_machines.py --version "
                    f"{GAME} --rule lamp_switch"))
                self.assertIsNone(proof.failed)

    def test_4_failed(self):
        proof = self.look({DIGEST: (verdict(outcome="fail",
                                            failed="on_off: dark"),)})
        self.assertEqual((proof.level, proof.reason), ("static", "failed"))
        self.assertEqual(proof.failed, "on_off: dark")
        self.assertEqual(proof.why, "the game ran this layout facing south, "
                                    "and it failed on_off: dark")

    def test_5_site(self):
        proof = self.look({DIGEST: (verdict(classes=frozenset({3, 4})),)})
        self.assertEqual((proof.level, proof.reason), ("static", "site"))
        self.assertEqual(proof.why, (
            "the game ran this layout facing south at 2 hash classes, not at "
            "this site's (137): a layout holding dust or a piston meets the "
            "game's updates in an order a site's position fixes"))
        seamed = self.look({DIGEST: (verdict(),)}, reference=SEAMED)
        self.assertEqual(seamed.reason, "site")
        shifts = ", ".join(str(s) for s in nearest_interior(SEAMED, SIZE)[:-1])
        last = nearest_interior(SEAMED, SIZE)[-1]
        self.assertEqual(seamed.why, (
            f"this site is {hash_class(SEAMED, SIZE)}: its footprint crosses "
            f"a hash seam, where the game did not run this layout facing "
            f"south; moved by {shifts} or {last} it stands on an interior "
            f"site"))

    def test_6_newer_older_and_unversioned_worlds(self):
        table = {DIGEST: (verdict(),)}
        for world, reason, saved in (
                (DV + 100, "newer_world",
                 f"was last saved by DataVersion {DV + 100}"),
                (4903, "older_world", "was last saved by DataVersion 4903"),
                (None, "unversioned_world", "names no DataVersion")):
            with self.subTest(world=world):
                proof = self.look(table, world_version=world)
                self.assertEqual((proof.level, proof.reason),
                                 ("static", reason))
                self.assertEqual(proof.why, (
                    f"the world {saved}, and the game that ran this layout "
                    f"is {GAME} ({DV})"))

    def test_7_chunk(self):
        proof = self.look({DIGEST: (verdict(),)},
                          chunk_versions={(0, 0): DV, (1, 0): 4903,
                                          (-1, 2): 4903})
        self.assertEqual((proof.level, proof.reason), ("static", "chunk"))
        self.assertEqual(proof.why, (
            f"chunk (-1, 2) is at DataVersion 4903, one of 2 chunks it stands "
            f"in not at {DV}, and the game ran this layout in {DV} chunks; "
            f"nothing here has shown the {GAME} fixer turns that chunk into "
            f"the case that ran"))

    def test_8_run(self):
        proof = self.look({DIGEST: (verdict(),)})
        self.assertEqual((proof.level, proof.reason), ("run", ""))
        self.assertEqual(proof.why, (
            "the game ran this exact layout facing south, at all 256 hash "
            "classes (this site's is 137), and its scenario on_off came out "
            "as the rule says"))

    def test_every_reason_given_is_one_of_the_reasons(self):
        tables = ({}, {DIGEST: (verdict("east"),)},
                  {DIGEST: (verdict(placed="f" * 64),)},
                  {DIGEST: (verdict(outcome="fail", failed="x"),)},
                  {DIGEST: (verdict(classes=frozenset({3})),)},
                  {DIGEST: (verdict(),)})
        for table in tables:
            with self.subTest(table=table):
                self.assertIn(self.look(table).reason, REASONS)


class EquivalentTests(unittest.TestCase):
    """The class path over hand-built tables: one test a row of c1 to c7,
    each ``why`` exact; an exact pin wins over its class; the site
    fallback; and the class digests' refusals."""

    def look(self, table, classes, *, digest=DIGEST, facing="south",
             mirrored=False, reference=None, world_version=DV,
             placed_class=TURNED, **arguments) -> Proof:
        return proof_of(digest, facing=facing, mirrored=mirrored,
                        placed=PLACED,
                        reference=(site_of(137) if reference is None
                                   else reference),
                        size=SIZE, world_version=world_version,
                        verdicts=table, class_digest=KLASS,
                        placed_class=placed_class, classes=classes,
                        **arguments)

    def classes(self, *members, turned=TURNED):
        return {KLASS: casing_class(*(members or (STONE, ANDESITE)),
                                    turned=turned)}

    def test_c7_two_passing_members_make_another_casing_equivalent(self):
        for facing, mirrored in FRAMES:
            for index in (0, 137, 255):
                with self.subTest(facing=facing, mirrored=mirrored,
                                  index=index):
                    proof = self.look(members_table(), self.classes(),
                                      facing=facing, mirrored=mirrored,
                                      reference=site_of(index))
                    turn = (f"facing {facing} mirrored" if mirrored
                            else f"facing {facing}")
                    self.assertEqual(proof, Proof(
                        "equivalent", GAME, facing, mirrored, DIGEST, index,
                        256, ("on_off",), None,
                        f"the game ran 2 layouts equal to this one in every "
                        f"generated record but their casing (lamp_switch and "
                        f"lamp_switch_cross) {turn}, at all 256 hash classes "
                        f"(this site's is {index}), and its scenario on_off "
                        f"came out as each rule says; this casing itself was "
                        f"not run", ""))
                    self.assertTrue(proof.at_least("equivalent"))
                    self.assertTrue(proof.at_least("model"))
                    self.assertFalse(proof.at_least("run"))

    def test_c7_names_a_rule_once_whatever_its_passes(self):
        same = members_table(andesite=tuple(verdict(f, m, placed="9" * 64)
                                            for f, m in FRAMES))
        proof = self.look(same, self.classes())
        self.assertEqual(proof.level, "equivalent", proof)
        self.assertEqual(proof.why, (
            "the game ran 2 layouts equal to this one in every generated "
            "record but their casing (lamp_switch) facing south, at all 256 "
            "hash classes (this site's is 137), and its scenario on_off came "
            "out as each rule says; this casing itself was not run"))

    def test_c7_counts_the_union_of_the_passes_classes(self):
        table = members_table(
            stone=(verdict(classes=frozenset({1, 137})),),
            andesite=(verdict(classes=frozenset({2, 137}),
                              rule="lamp_switch_cross",
                              scenarios=("carry", "on_off")),))
        proof = self.look(table, self.classes())
        self.assertEqual(proof.level, "equivalent", proof)
        self.assertEqual(proof.classes, 3)
        self.assertEqual(proof.scenarios, ("on_off",))
        # Each pass ran this site's class, and neither all 256: the words
        # say so of each, never the union's count as if one run had.
        self.assertIn("lamp_switch_cross) facing south, each of them at this "
                      "site's hash class (137), and its scenario on_off",
                      proof.why)
        self.assertNotIn("3 hash classes", proof.why)
        # Where one pass alone stood at this site's class, it is named.
        alone = self.look(members_table(
            stone=(verdict(classes=frozenset({1, 137})),),
            andesite=(verdict(classes=frozenset({2}),
                              rule="lamp_switch_cross"),)), self.classes())
        self.assertEqual(alone.level, "equivalent", alone)
        self.assertEqual(alone.why, (
            "the game ran 2 layouts equal to this one in every generated "
            "record but their casing (lamp_switch and lamp_switch_cross) "
            "facing south, and its scenario on_off came out as each rule "
            "says; of these, only lamp_switch ran at this site's hash class "
            "(137), 1 of the 2 passes; this casing itself was not run"))
        unordered = self.look(members_table(
            stone=(verdict(positional=False),),
            andesite=(verdict(positional=False, rule="lamp_switch_cross"),)),
            self.classes(), reference=SEAMED)
        self.assertEqual(unordered.level, "equivalent")
        self.assertIn("at every site alike, since it holds no dust and no "
                      "piston", unordered.why)
        # The clause is positional only where every pass is.
        mixed = self.look(members_table(
            stone=(verdict(positional=False),),
            andesite=(verdict(rule="lamp_switch_cross"),)), self.classes())
        self.assertEqual(mixed.level, "equivalent")
        self.assertIn("at every site alike, since it holds no dust and no "
                      "piston", mixed.why)

    def test_c1_a_member_that_failed_closes_the_class(self):
        failing = members_table(andesite=(verdict(
            outcome="fail", failed="on_off: dark",
            rule="lamp_switch_cross"),))
        proof = self.look(failing, self.classes())
        self.assertEqual(proof, Proof(
            "static", GAME, "south", False, DIGEST, 137, 0, (), None,
            "a layout of this one's casing class failed in the game facing "
            "south (lamp_switch_cross: on_off: dark), so the class is "
            "closed: the generated facts do not tell its casings apart, and "
            "the game did", "class"))
        self.assertIsNone(proof.failed)
        silent = self.look(members_table(stone=(verdict(outcome="fail"),)),
                           self.classes())
        self.assertIn("(lamp_switch: the verdict says 'fail' and names no "
                      "observation)", silent.why)

    def test_c2_a_class_opens_only_once_a_second_has_passed(self):
        one = self.look(members_table(andesite=(verdict("east"),)),
                        self.classes())
        self.assertEqual((one.level, one.reason), ("static", "class"))
        self.assertEqual(one.why, "the game ran 1 layout of this one's casing "
                                  "class facing south, and a class opens "
                                  "only once a second has passed there")
        none = self.look({}, self.classes())
        self.assertEqual(none.why, "the game ran 0 layouts of this one's "
                                   "casing class facing south, and a class "
                                   "opens only once a second has passed "
                                   "there")
        # c2 answers before c3: one pass is a shut class, whatever its turn.
        early = self.look(members_table(andesite=(verdict("east"),)),
                          self.classes(), placed_class="8" * 64)
        self.assertEqual((early.reason, early.why), ("class", one.why))

    def test_c3_a_class_that_would_stand_otherwise_says_nothing(self):
        proof = self.look(members_table(), self.classes(),
                          placed_class="8" * 64)
        self.assertEqual((proof.level, proof.reason), ("static", "turned"))
        self.assertEqual(proof.why, (
            f"the game ran this casing class facing south as dddddddddddd..., "
            f"and here it would stand as 888888888888...: craft's turn of a "
            f"state has moved since, so those verdicts say nothing of this "
            f"layout; to run it again: python tools/probe_machines.py "
            f"--version {GAME} --rule lamp_switch"))
        # A class the table does not hold at this frame opens nothing here.
        unplaced = {KLASS: CasingClass((ANDESITE, STONE), ())}
        exact = self.look(members_table(), unplaced)
        self.assertEqual(exact.reason, "unknown")

    def test_c4_a_site_no_pass_covers(self):
        table = members_table(
            stone=(verdict(classes=frozenset({3, 4})),),
            andesite=(verdict(classes=frozenset({5}),
                              rule="lamp_switch_cross"),))
        proof = self.look(table, self.classes())
        self.assertEqual((proof.level, proof.reason), ("static", "site"))
        self.assertEqual(proof.why, (
            "the game ran this casing class facing south at 3 hash classes, "
            "not at this site's (137): a layout holding dust or a piston "
            "meets the game's updates in an order a site's position fixes"))
        # c4 answers before c5: a site no pass covers, in a newer world.
        newer = self.look(table, self.classes(), world_version=DV + 1)
        self.assertEqual((newer.reason, newer.why), ("site", proof.why))
        seamed = self.look(members_table(), self.classes(), reference=SEAMED)
        self.assertEqual(seamed.reason, "site")
        self.assertIn("where the game did not run this casing class facing "
                      "south; moved by", seamed.why)

    def test_c5_and_c6_the_world_and_its_chunks(self):
        for world, reason in ((DV + 1, "newer_world"), (4903, "older_world"),
                              (None, "unversioned_world")):
            with self.subTest(world=world):
                proof = self.look(members_table(), self.classes(),
                                  world_version=world)
                self.assertEqual((proof.level, proof.reason),
                                 ("static", reason))
                self.assertTrue(proof.why.startswith("the world "), proof.why)
                self.assertTrue(proof.why.endswith(
                    f", and the game that ran this layout is {GAME} ({DV})"))
        chunk = self.look(members_table(), self.classes(),
                          chunk_versions={(1, 0): 4903, (0, 0): DV})
        self.assertEqual((chunk.level, chunk.reason), ("static", "chunk"))
        self.assertEqual(chunk.why, (
            f"chunk (1, 0) is at DataVersion 4903, and the game ran this "
            f"layout in {DV} chunks; nothing here has shown the {GAME} fixer "
            f"turns that chunk into the case that ran"))

    def test_an_exact_pin_wins_over_its_class(self):
        proof = self.look(members_table(), self.classes(), digest=STONE)
        self.assertEqual((proof.level, proof.reason), ("run", ""))
        self.assertIn("the game ran this exact layout", proof.why)
        # A pin the game failed is the game's failure, whatever its class.
        failed = members_table(stone=(verdict(outcome="fail",
                                              failed="on_off: dark"),))
        failed[GRANITE] = tuple(verdict(f, m, rule="lamp_switch_granite")
                                for f, m in FRAMES)
        found = self.look(failed, self.classes(STONE, ANDESITE, GRANITE),
                          digest=STONE)
        self.assertEqual((found.reason, found.failed),
                         ("failed", "on_off: dark"))
        # A pin run as another turned layout -- craft's turn of a state moved
        # since -- is step 3's answer, never its open class's: the class
        # path is asked only for unknown, frame and site.
        stale = members_table(stone=tuple(
            verdict(f, m, placed="f" * 64) for f, m in FRAMES))
        stale[GRANITE] = tuple(verdict(f, m, rule="lamp_switch_granite")
                               for f, m in FRAMES)
        moved = self.look(stale, self.classes(STONE, ANDESITE, GRANITE),
                          digest=STONE)
        self.assertEqual((moved.level, moved.reason), ("static", "turned"))
        self.assertEqual(moved.why, (
            f"the game ran this layout facing south as ffffffffffff..., and "
            f"here it would stand as bbbbbbbbbbbb...: craft's turn of a state "
            f"has moved since, so that verdict says nothing of this layout; "
            f"to run it again: python tools/probe_machines.py --version "
            f"{GAME} --rule lamp_switch"))

    def test_the_site_fallback(self):
        """A pin not covering a seamed site its class mate covers is
        equivalent there, and its words name the one member that stood at
        the residue and say the pin itself ran at this turn and hand, not
        there; at a seamed site neither covers it is the exact answer,
        static for the site; and where every pass stood at the residue, the
        words say so of each."""
        site = hash_class(SEAMED, SIZE)
        table = members_table(andesite=tuple(
            verdict(f, m, rule="lamp_switch_cross",
                    seams=frozenset({site.residue})) for f, m in FRAMES))
        proof = self.look(table, self.classes(), digest=STONE,
                          reference=SEAMED)
        self.assertEqual((proof.level, proof.reason), ("equivalent", ""))
        self.assertEqual(proof.why, (
            f"the game ran 2 layouts equal to this one in every generated "
            f"record but their casing (lamp_switch and lamp_switch_cross) "
            f"facing south, and its scenario on_off came out as each rule "
            f"says; of these, only lamp_switch_cross ran at this seamed "
            f"site's residue (0x{site.residue:05x}), 1 of the 2 passes; this "
            f"casing itself was run facing south, but not at this seamed "
            f"site's residue (0x{site.residue:05x})"))
        self.assertNotIn("was not run", proof.why)
        self.assertIsNone(proof.site_class)
        both = members_table(
            stone=tuple(verdict(f, m, seams=frozenset({site.residue}))
                        for f, m in FRAMES),
            andesite=tuple(verdict(f, m, rule="lamp_switch_cross",
                                   seams=frozenset({site.residue}))
                           for f, m in FRAMES))
        each = self.look(both, self.classes(), reference=SEAMED)
        self.assertEqual((each.level, each.reason), ("equivalent", ""))
        self.assertIn(f"facing south, each of them at this seamed site's "
                      f"residue (0x{site.residue:05x}), and its scenario",
                      each.why)
        neither = self.look(members_table(), self.classes(), digest=STONE,
                            reference=SEAMED)
        self.assertEqual((neither.level, neither.reason), ("static", "site"))
        self.assertIn("where the game did not run this layout facing south",
                      neither.why)

    def test_a_frame_the_pin_never_ran_at_falls_back_to_its_class(self):
        """The exact answer is ``frame``: an open class answers, a class
        that is not open leaves the exact answer standing."""
        table = {STONE: (verdict("east"),),
                 ANDESITE: (verdict(rule="lamp_switch_cross"),),
                 GRANITE: (verdict(rule="lamp_switch_granite"),)}
        opened = self.look(table, self.classes(STONE, ANDESITE, GRANITE),
                           digest=STONE)
        self.assertEqual(opened.level, "equivalent", opened)
        self.assertEqual(opened.why, (
            "the game ran 2 layouts equal to this one in every generated "
            "record but their casing (lamp_switch_cross and "
            "lamp_switch_granite) facing south, at all 256 hash classes (this "
            "site's is 137), and its scenario on_off came out as each rule "
            "says; this casing itself was not run facing south"))
        shut = self.look(table, self.classes(STONE, ANDESITE), digest=STONE)
        self.assertEqual((shut.reason, shut.why),
                         ("frame", "the game ran this layout facing east, "
                                   "and never facing south"))

    def test_an_unknown_layout_takes_the_class_paths_static_answer(self):
        proof = self.look(members_table(andesite=()), self.classes())
        self.assertEqual(proof.reason, "class")
        unheld = self.look(members_table(), {"0" * 64: casing_class(
            STONE, ANDESITE)})
        self.assertEqual((unheld.reason, unheld.why), (
            "unknown", "nothing here has run this layout in the game (layout "
                       "a3f9c0e1d2b4...)"))

    def test_no_class_digest_asks_no_class(self):
        proof = proof_of(DIGEST, facing="south", mirrored=False,
                         placed=PLACED, reference=site_of(137), size=SIZE,
                         world_version=DV, verdicts=members_table(),
                         classes=self.classes())
        self.assertEqual(proof.reason, "unknown")

    def test_one_class_digest_alone_is_refused(self):
        for given, which in ((dict(class_digest=KLASS), "class_digest="),
                             (dict(placed_class=TURNED), "placed_class=")):
            with self.subTest(which=which):
                with self.assertRaises(NBTError) as caught:
                    proof_of(DIGEST, facing="south", mirrored=False,
                             placed=PLACED, reference=site_of(137), size=SIZE,
                             world_version=DV, verdicts={}, **given)
                self.assertEqual(str(caught.exception), (
                    f"class_digest= and placed_class= are the layout's class "
                    f"digests, unturned and as placed, given together: "
                    f"{which} came alone"))
        for wrong in ("", 7, b"cc"):
            with self.subTest(wrong=wrong):
                with self.assertRaises(NBTError):
                    self.look({}, self.classes(), placed_class=wrong)
        with self.assertRaises(NBTError):
            self.look({}, [casing_class(STONE, ANDESITE)])

    def test_the_shipped_class_table_is_read_when_called(self):
        """``classes=None`` reads ``proven.CLASSES`` at the call, and a
        table with no such attribute -- one generated before phase 3 --
        opens no class."""
        def look():
            return proof_of(DIGEST, facing="south", mirrored=False,
                            placed=PLACED, reference=site_of(137), size=SIZE,
                            world_version=DV, verdicts=members_table(),
                            class_digest=KLASS, placed_class=TURNED)

        with mock.patch.object(proven, "CLASSES", self.classes(),
                               create=True):
            self.assertEqual(look().level, "equivalent")
        missing = object()
        saved = proven.__dict__.get("CLASSES", missing)
        try:
            if saved is not missing:
                del proven.CLASSES
            self.assertFalse(hasattr(proven, "CLASSES"))
            proof = look()
        finally:
            if saved is not missing:
                proven.CLASSES = saved
        self.assertEqual((proof.level, proof.reason), ("static", "unknown"))


#: The two sentences a refusal below ``proof=`` says for a layout not run
#: as it would stand, by whether a bench file holds its verdict.
PROBE_HOW = ("Run it with tools/probe_machines.py, or pass proof='static' to "
             "build it on the static checks alone; a layout the probe does "
             "not know -- a session's own, or a rule in another casing -- is "
             "run with tools/bench_machine.py --record, its verdict file "
             "handed to Builder(verdicts=)")
BENCH_HOW = ("Run it with tools/bench_machine.py --record, its verdict file "
             "handed to Builder(verdicts=), or pass proof='static' to build "
             "it on the static checks alone")


def static(reason: str, why: str = "why", failed=None) -> Proof:
    return Proof("static", GAME, "south", False, DIGEST, 137, 0, (), failed,
                 why, reason)


class RefusalTests(unittest.TestCase):
    """``refuse_proof``'s words for each reason, exact -- this library's
    own words -- and the writer's ``_proof_refused`` held to them for the
    reasons both know."""

    def refused(self, found, level="model", table=None) -> Refused:
        with self.assertRaises(Refused) as caught:
            refuse_proof(found, level, WHAT, table)
        self.assertEqual(caught.exception.faults,
                         [found.failed] if found.failed is not None
                         else [str(found)])
        return caught.exception

    def below(self, found, how) -> str:
        return (f"{WHAT} has not been run in the game as it would stand here "
                f"-- {found}. {how}. Nothing was written")

    def test_a_proof_at_or_above_the_level_is_not_refused(self):
        run = Proof("run", GAME, "south", False, DIGEST, 137, 256,
                    ("on_off",), None, "why")
        equivalent = run._replace(level="equivalent")
        for found, level in ((run, "run"), (run, "model"),
                             (equivalent, "model"),
                             (equivalent, "equivalent"),
                             (static("unknown"), "static")):
            with self.subTest(level=found.level, asked=level):
                self.assertIsNone(refuse_proof(found, level, WHAT))
        self.assertEqual(str(self.refused(equivalent, "run")),
                         self.below(equivalent, PROBE_HOW))

    def test_a_layout_not_run_as_it_would_stand_names_the_tool(self):
        for reason in ("", "unknown", "frame", "turned", "site"):
            with self.subTest(reason=reason):
                found = static(reason)
                self.assertEqual(str(self.refused(found, table={})),
                                 self.below(found, PROBE_HOW))
                bench = {DIGEST: (verdict(family="local", rule="mine"),)}
                self.assertEqual(str(self.refused(found, table=bench)),
                                 self.below(found, BENCH_HOW))

    def test_a_failure_is_refused_whatever_the_level(self):
        found = static("failed", failed="on_off: dark")
        for level in ("run", "static"):
            with self.subTest(level=level):
                self.assertEqual(str(self.refused(found, level, table={})), (
                    f"{WHAT} failed in the game: on_off: dark. The layout "
                    f"does not do what its rule says, and proof= does not "
                    f"reach a layout the game has failed; "
                    f"tools/probe_machines.py runs it again. Nothing was "
                    f"written"))
        bench = {DIGEST: (verdict(family="local", rule="mine"),)}
        self.assertIn("; tools/bench_machine.py runs it again.",
                      str(self.refused(found, table=bench)))

    def test_a_closed_class(self):
        """One sentence serves both ways a class is closed, c1 (a member
        failed) and c2 (fewer than two passes), since both carry the reason
        ``class``; so it promises no opening a failed member forbids."""
        how = ("A casing class is open at a turn and hand only while the game "
               "has passed at least two layouts of it there and failed none "
               "(tools/probe_machines.py runs the catalog's); run this one "
               "with tools/bench_machine.py --record, its verdict file handed "
               "to Builder(verdicts=), or pass proof='static' to build it on "
               "the static checks alone")
        found = static("class")
        self.assertEqual(str(self.refused(found)), self.below(found, how))
        # c1 with a pass beside the failure: the class stays closed however
        # many pass, so the words may not say a second pass opens it.
        failing = proof_of(
            DIGEST, facing="south", mirrored=False, placed=PLACED,
            reference=site_of(137), size=SIZE, world_version=DV,
            verdicts=members_table(andesite=(verdict(
                outcome="fail", failed="on_off: dark",
                rule="lamp_switch_cross"),)),
            class_digest=KLASS, placed_class=TURNED,
            classes={KLASS: casing_class(STONE, ANDESITE)})
        self.assertEqual((failing.level, failing.reason), ("static", "class"))
        self.assertIn("so the class is closed", failing.why)
        message = str(self.refused(failing))
        self.assertEqual(message, self.below(failing, how))
        self.assertNotIn("opens once", message)

    def test_a_world_a_newer_game_saved(self):
        found = static("newer_world")
        message = str(self.refused(found))
        self.assertEqual(message, self.below(found, (
            f"This library's verdicts are of Minecraft {GAME} (DataVersion "
            f"{DV}), and a newer game saved the world: until a release "
            f"carries that game's verdicts, pass proof='static' to build it "
            f"on the static checks alone, which are {GAME}'s too; or, in a "
            f"checkout with that game installed, redo the game runs for it "
            f"(CLAUDE.md, \"Verifying\": the steps after a game update, "
            f"ending in tools/probe_machines.py --all), after which "
            f"tools/bench_machine.py --record records a layout of your "
            f"own")))
        self.assertIn("proof='static'", message)
        self.assertIn("CLAUDE.md", message)

    def test_a_world_an_older_game_saved_or_none_named(self):
        for reason in ("older_world", "unversioned_world"):
            with self.subTest(reason=reason):
                found = static(reason)
                self.assertEqual(str(self.refused(found)), self.below(found, (
                    f"This library's verdicts are of Minecraft {GAME} "
                    f"(DataVersion {DV}) alone, and no tool here runs a "
                    f"layout in another game: pass proof='static' to build "
                    f"it on the static checks alone")))

    def test_a_chunk_another_game_saved(self):
        found = static("chunk")
        self.assertEqual(str(self.refused(found)), self.below(found, (
            f"The game ran it in DataVersion {DV} chunks alone, and no tool "
            f"here runs a layout in a chunk of another: stand it in chunks at "
            f"DataVersion {DV}, or pass proof='static' to build it on the "
            f"static checks alone")))

    def test_no_refusal_suggests_opening_the_world_in_a_game(self):
        """Opening a world in a newer game converts its chunks one way."""
        for reason in REASONS:
            with self.subTest(reason=reason):
                failed = "on_off: dark" if reason == "failed" else None
                message = str(self.refused(static(reason, failed=failed)))
                self.assertNotRegex(message.lower(),
                                    r"\b(open|opening|load|loading|visit|"
                                    r"play)\w*\s+(the|your|it|this)\s+"
                                    r"(world|save|chunks?)")
                self.assertNotIn("newer game to", message)

    def test_the_writer_refuses_in_the_same_words(self):
        """Until the writer calls ``refuse_proof``, its own
        ``_proof_refused`` says the same for every reason both know: the
        layout not run as it would stand, with or without a bench file
        holding its verdict, and the game's failure."""
        bench = {DIGEST: (verdict(family="local", rule="mine"),)}
        cases = [static(reason) for reason in ("", "unknown", "frame",
                                               "turned", "site")]
        cases.append(static("failed", failed="on_off: dark"))
        for found in cases:
            for table in (None, {}, bench):
                with self.subTest(reason=found.reason, table=table):
                    with self.assertRaises(Refused) as ours:
                        refuse_proof(found, "model", WHAT, table)
                    with self.assertRaises(Refused) as writers:
                        MachineMixin._proof_refused(found, "model", WHAT,
                                                    table)
                    self.assertEqual(str(ours.exception),
                                     str(writers.exception))
                    self.assertEqual(ours.exception.faults,
                                     writers.exception.faults)
        self.assertIsNone(MachineMixin._proof_refused(
            static("unknown"), "static", WHAT))

    def test_every_reason_has_words(self):
        """No reason falls through to words meant for another: the version
        and chunk reasons never name running the layout with the probe."""
        for reason in ("newer_world", "older_world", "unversioned_world",
                       "chunk", "class", "tiling"):
            with self.subTest(reason=reason):
                message = str(self.refused(static(reason)))
                self.assertNotIn("Run it with tools/probe_machines.py",
                                 message)
                self.assertTrue(re.search(r"proof='static'", message))


#: The lamp switch the game is taken to have run, on stone, and its class's
#: second member, the cross-run's casing; and the casing written, another
#: block of their class, which the game has not run.
RAN = LampSwitch(casing="minecraft:stone")
CROSSED = LampSwitch(casing="minecraft:andesite")
COBBLED = LampSwitch(casing="minecraft:cobblestone")

#: Where the writer's tests stand the switch, and the doorstep three in
#: front of its lever: facing south, the frame whose class digest is the
#: unturned one, and facing east mirrored, whose is not.
STANDS = ((Frame((4, 63, 4)), (4, 63, 1)),
          (Frame((4, 63, 15), "east", mirrored=True), (1, 63, 15)))


def ran_tables() -> tuple[dict, dict]:
    """``(verdicts, classes)``: stone's and andesite's switches passing at
    every frame, each pinned to its own turned layout as a run of the game
    pins it, and the class they share, its turned digest at each frame the
    turned layout's own -- the tables the game's run would vendor, built
    here so no test reads the shipped ``proven.py``."""
    verdicts, placed = {}, []
    for rule, name in ((RAN, "lamp_switch"), (CROSSED, "lamp_switch_cross")):
        made, found = rule.circuit(), []
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found.append(verdict(facing, mirrored, rule=name,
                                 placed=turned.placed_digest()))
            if rule is RAN:
                placed.append((facing, mirrored,
                               turned.placed_class_digest()))
        verdicts[made.layout_digest()] = tuple(found)
    klass = RAN.circuit().class_digest()
    return verdicts, {klass: CasingClass(tuple(sorted(verdicts)),
                                         tuple(placed))}


class WriterClassTests(MachineSceneCase):
    """``Builder.machine`` hands the lookup the layout's class digests,
    unturned and as placed (``class_digest=``, ``placed_class=``), so a
    casing the game never ran is written at ``equivalent`` where two
    members of its class passed. Over verdict, play and class tables
    patched in -- built here, never the shipped ones -- a cobblestone
    switch is written at the default ``proof=``, facing south and facing
    east mirrored, whose turned class digest is not the unturned one: the
    writer handing no class digest, or the unturned one as placed, is
    refused at one frame or both."""

    def setUp(self):
        super().setUp()
        self.verdicts, self.classes = ran_tables()
        for name, table in (("VERDICTS", self.verdicts), ("PLAYED", {}),
                            ("CLASSES", self.classes)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_the_casings_are_one_class_and_the_frames_differ(self):
        """The premises: stone, andesite and cobblestone switches share a
        class digest, three layouts of one class; and the class stands
        otherwise turned east mirrored than unturned."""
        circuits = [rule.circuit() for rule in (RAN, CROSSED, COBBLED)]
        self.assertEqual(len({c.class_digest() for c in circuits}), 1)
        self.assertEqual(len({c.layout_digest() for c in circuits}), 3)
        made = COBBLED.circuit()
        self.assertNotEqual(
            made.turned(STANDS[1][0]).placed_class_digest(),
            made.class_digest())

    def test_a_casing_of_a_class_the_game_ran_twice_is_written_at_equivalent(
            self):
        for frame, door in STANDS:
            turn = (f"facing {frame.facing} mirrored" if frame.mirrored
                    else f"facing {frame.facing}")
            with self.subTest(turn=turn):
                directory, save = self.scene()
                result = Builder(save).machine(COBBLED.turned(frame),
                                               doorstep=door, dig=True)
                self.assertEqual((result.proof.level, result.proof.reason),
                                 ("equivalent", ""))
                self.assertEqual(result.written, 44)
                self.assertRegex(str(result.proof), (
                    rf"^equivalent, {re.escape(GAME)}: the game ran 2 "
                    rf"layouts equal to this one in every generated record "
                    rf"but their casing \(lamp_switch and lamp_switch_cross"
                    rf"\) {turn}, at all 256 hash classes \(this site's is "
                    rf"\d+\), and its scenario on_off came out as each rule "
                    rf"says; this casing itself was not run$"))

    def test_with_no_class_open_the_same_casing_is_refused(self):
        """The class table is what earns it: emptied, the cobblestone
        switch is ``static`` for a layout nothing ran, and refused at the
        default ``proof=`` with nothing written."""
        self.classes.clear()
        for frame, door in STANDS:
            with self.subTest(frame=frame):
                directory, save = self.scene()
                b = Builder(save)
                save.save()
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused) as caught:
                    b.machine(COBBLED.turned(frame), doorstep=door, dig=True)
                self.assertIn(
                    "machine 'lamp switch' has not been run in the game as "
                    f"it would stand here -- static, {GAME}: nothing here "
                    "has run this layout", str(caught.exception))
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)



#: Where the game's run vendored the two catalog families, cross cases and
#: all.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMILIES = {"lamp_switch": os.path.join(_ROOT, "fixtures", "machines",
                                        "amenities.json"),
            "hopper_run": os.path.join(_ROOT, "fixtures", "machines",
                                       "itemways.json")}

#: Each rule's casings by what the shipped table makes of them: the two
#: members the game ran, stone and andesite; a third block of their class,
#: and a Mix of the three, which it did not; and glass, of another class.
RAN_CASINGS = ("minecraft:stone", "minecraft:andesite")
EQUIVALENT_CASINGS = (
    "minecraft:cobblestone",
    Mix([("minecraft:stone", 1), ("minecraft:cobblestone", 1),
         ("minecraft:andesite", 1)], seed=7))
STATIC_CASINGS = ("minecraft:glass",)

#: The two catalog rules, by the name their cases begin with.
RULES = {"lamp_switch": LampSwitch, "hopper_run": HopperRun}

#: What each rule's run measured in every frame, as the game's run of
#: phase 2 found it, and found again in phase 3.
MEASURES = {"lamp_switch": {"lit_after": 2, "dark_after": 6},
            "hopper_run": {"first_in_chest": 29, "all_in_chest": 533}}


def shipped_placed(rule, facing: str, mirrored: bool, corner):
    """``rule`` (a LampSwitch or HopperRun, its casing a Mix or not)
    turned facing ``facing``, mirrored or not, by a frame whose origin puts
    the low corner of its cells at ``corner``."""
    turned = rule.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
    origin = tuple(want - have for want, have in zip(corner, turned.corner()))
    return rule.turned(Frame(origin, facing, mirrored=mirrored))


def shipped_look(placed) -> tuple:
    """``(proof, size)``: what the writer looks up for ``placed`` in a
    26.4 world before it reads a chunk, ``proof_of`` over the shipped
    verdict and class tables, called as ``Builder.machine`` calls it."""
    low, high = placed.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    found = proof_of(placed.layout_digest(), facing=placed.frame.facing,
                     mirrored=placed.frame.mirrored,
                     placed=placed.placed_digest(), reference=low,
                     size=size, world_version=DV,
                     class_digest=placed.class_digest(),
                     placed_class=placed.placed_class_digest())
    return found, size


class ShippedEquivalentTests(MachineSceneCase):
    """What the game's run of phase 3 made of the cross cases, read from
    the shipped ``proven.py`` and the vendored fixtures alone, nothing
    patched: each rule's run on stone and its cross-run on andesite passed
    in every frame, so their casing class is open, and a casing of that
    class the game never ran is ``equivalent``, while a casing of another
    class is ``static``. The verdicts, classes and measures are the game's;
    the proofs' words are this library's own.

    Shown before that run: the shipped table holding no ``CLASSES`` and no
    cross verdict fails the two lookup tests and the writer's, and the
    fixtures as they stood before it, holding no cross case, fail the
    measures test, which reads the fixtures alone."""

    def test_each_casing_is_looked_up_as_the_shipped_table_answers(self):
        """At interior sites of hash classes 0, 137 and 255, in each of the
        eight frames, LampSwitch and HopperRun are ``run, 26.4.1`` on stone
        and on andesite, each its own pinned layout; ``equivalent, 26.4.1``
        on cobblestone and on a Mix of stone, cobblestone and andesite,
        naming the rule's run and its cross-run as the two layouts the
        game ran; and ``static, 26.4.1`` on glass, for a layout nothing ran.
        Every answer names the site's class."""
        picked = set()
        for name, rule in RULES.items():
            words = {"lamp_switch": "(lamp_switch and lamp_switch_cross)",
                     "hopper_run": "(hopper_run_cross and hopper_run)"}[name]
            for casing in RAN_CASINGS + EQUIVALENT_CASINGS + STATIC_CASINGS:
                made = rule(casing=casing)
                if casing in RAN_CASINGS:
                    want = ("run", "")
                elif casing in STATIC_CASINGS:
                    want = ("static", "unknown")
                else:
                    want = ("equivalent", "")
                for facing, mirrored in FRAMES:
                    for index in (0, 137, 255):
                        with self.subTest(rule=name, casing=str(casing),
                                          facing=facing, mirrored=mirrored,
                                          index=index):
                            placed = shipped_placed(made, facing, mirrored,
                                                    site_of(index))
                            if isinstance(casing, Mix):
                                picked.update(
                                    state.name for state
                                    in placed.world_cells().values())
                            found, size = shipped_look(placed)
                            site = hash_class(placed.corner(), size)
                            self.assertTrue(site.interior)
                            self.assertEqual(
                                (found.level, found.reason, found.game,
                                 found.facing, found.mirrored,
                                 found.site_class, found.failed),
                                want + (GAME, facing, mirrored, index,
                                        None), str(found))
                            if want[0] == "run":
                                self.assertEqual(found.digest,
                                                 placed.layout_digest())
                            elif want[0] == "equivalent":
                                turn = (f"facing {facing}"
                                        + (" mirrored" if mirrored else ""))
                                self.assertTrue(str(found).startswith(
                                    f"equivalent, {GAME}: the game ran 2 "
                                    "layouts equal to this one in every "
                                    "generated record but their casing "
                                    f"{words} {turn}, "), str(found))
                                self.assertTrue(str(found).endswith(
                                    "this casing itself was not run"),
                                    str(found))
        self.assertTrue({"minecraft:stone", "minecraft:cobblestone",
                         "minecraft:andesite"} <= picked,
                        "the Mix laid each of its three blocks somewhere")

    def test_at_a_seamed_residue_the_words_name_the_member_that_stood_there(
            self):
        """The game stood LampSwitch on stone and on andesite at 16 seamed
        residues each, at every frame, and at none in common. On stone at
        a residue only the cross ran at, the switch is ``equivalent`` on
        that one pass, and its words say so: they name the cross alone as
        having stood there, and say the stone switch itself ran at this
        turn and hand but not at this residue, never that it was not run."""
        stone = LampSwitch(casing="minecraft:stone")
        cross = LampSwitch(casing="minecraft:andesite")
        for facing, mirrored in FRAMES:
            turn = f"facing {facing}" + (" mirrored" if mirrored else "")
            with self.subTest(facing=facing, mirrored=mirrored):
                own = verdict_for(stone.circuit().layout_digest(), facing,
                                  mirrored)
                crossed = verdict_for(cross.circuit().layout_digest(),
                                      facing, mirrored)
                self.assertEqual((len(own.seams), len(crossed.seams)),
                                 (16, 16))
                self.assertFalse(own.seams & crossed.seams)
                residue = min(crossed.seams)
                placed = shipped_placed(stone, facing, mirrored,
                                        (residue, 0, 0))
                found, size = shipped_look(placed)
                site = hash_class(placed.corner(), size)
                self.assertEqual((site.interior, site.residue),
                                 (False, residue))
                self.assertEqual((found.level, found.reason),
                                 ("equivalent", ""), str(found))
                spot = f"this seamed site's residue (0x{residue:05x})"
                self.assertEqual(found.why, (
                    f"the game ran 2 layouts equal to this one in every "
                    f"generated record but their casing (lamp_switch and "
                    f"lamp_switch_cross) {turn}, and its scenario on_off "
                    f"came out as each rule says; of these, only "
                    f"lamp_switch_cross ran at {spot}, 1 of the 2 passes; "
                    f"this casing itself was run {turn}, but not at {spot}"))

    def test_each_open_class_has_two_members_passing_in_every_frame(self):
        """Every class the shipped table opens has two or more members,
        two of which passed in all eight frames; LampSwitch's and
        HopperRun's stone class are among them, each with the rule's run
        and its cross-run on andesite as its members and, at each frame,
        the class digest as the turned layout stands there."""
        self.assertTrue(proven.CLASSES, "the shipped table opens a class")
        for klass, entry in proven.CLASSES.items():
            with self.subTest(klass=klass):
                self.assertEqual(list(entry.members), sorted(entry.members))
                self.assertGreaterEqual(len(entry.members), 2)
                self.assertEqual([(facing, mirrored) for facing, mirrored, _
                                  in entry.placed], list(FRAMES))
                passing = [member for member in entry.members
                           if all(getattr(verdict_for(member, facing,
                                                      mirrored),
                                          "outcome", None) == "pass"
                                  for facing, mirrored in FRAMES)]
                self.assertGreaterEqual(len(passing), 2, passing)
        for name, rule in RULES.items():
            with self.subTest(rule=name):
                run = rule(casing="minecraft:stone")
                self.assertEqual(run.cross(),
                                 BlockState("minecraft:andesite"))
                made = run.circuit()
                crossed = rule(casing=run.cross()).circuit()
                entry = proven.CLASSES.get(made.class_digest())
                self.assertIsNotNone(entry, "the rule's class is open")
                self.assertEqual(entry.members, tuple(sorted(
                    (made.layout_digest(), crossed.layout_digest()))))
                self.assertEqual(entry.placed, tuple(
                    (facing, mirrored, made.turned(Frame(
                        (0, 0, 0), facing, mirrored=mirrored))
                     .placed_class_digest())
                    for facing, mirrored in FRAMES))

    def test_each_cross_case_did_what_its_rules_run_did(self):
        """In each of the eight frames, each rule's cross case passed under
        the scenario digest its run passed under, every copy held and its
        wake changing nothing, and measured what the run measured: the
        switch's lamp lit 2 ticks after the lever's pull and dark 6 after
        its push, the hopper run's first item in the chest at 29 ticks and
        the 64th at 533 -- read from the vendored fixtures, which the
        composer refuses to write where the two members of a class differ."""
        for name, fixture in FAMILIES.items():
            records = {(record.rule, record.facing, record.mirrored): record
                       for record in read_cases(fixture)}
            for facing, mirrored in FRAMES:
                with self.subTest(rule=name, facing=facing,
                                  mirrored=mirrored):
                    run = records[(name, facing, mirrored)]
                    cross = records[(f"{name}_cross", facing, mirrored)]
                    self.assertEqual(dict(run.measures), MEASURES[name])
                    self.assertEqual(dict(cross.measures), dict(run.measures))
                    self.assertEqual(cross.scenario, run.scenario)
                    self.assertEqual(cross.scenario_name, run.scenario_name)
                    self.assertEqual(cross.klass, run.klass)
                    self.assertEqual(cross.placed_class, run.placed_class)
                    self.assertNotEqual(cross.pin, run.pin)
                    for record in (run, cross):
                        self.assertEqual(
                            (record.verdict, record.deterministic,
                             record.wake_changes, record.held,
                             record.game),
                            ("pass", True, 0, record.copies, GAME))

    def test_the_writer_lays_a_cobblestone_switch_at_equivalent(self):
        """``Builder.machine`` writes a cobblestone LampSwitch at the
        default ``proof=`` over the shipped tables, facing south and facing
        east mirrored, and its result says ``equivalent, 26.4.1``: the game
        ran the switch on stone and on andesite in that turn, and this
        casing itself was not run."""
        for frame, door in STANDS:
            turn = (f"facing {frame.facing} mirrored" if frame.mirrored
                    else f"facing {frame.facing}")
            with self.subTest(turn=turn):
                _, save = self.scene()
                result = Builder(save).machine(COBBLED.turned(frame),
                                               doorstep=door, dig=True)
                self.assertEqual((result.proof.level, result.proof.reason,
                                  result.proof.game),
                                 ("equivalent", "", GAME))
                self.assertEqual(result.written, 44)
                self.assertRegex(str(result.proof), (
                    rf"^equivalent, {re.escape(GAME)}: the game ran 2 "
                    r"layouts equal to this one in every generated record "
                    r"but their casing \(lamp_switch and lamp_switch_cross\) "
                    rf"{turn}, at all 256 hash classes \(this site's is "
                    r"\d+\), and its scenario on_off came out as each rule "
                    r"says; this casing itself was not run$"))


IRON = "minecraft:iron_ingot"
GOLD = "minecraft:gold_ingot"
REDSTONE = "minecraft:redstone"
FLINT = "minecraft:flint"
#: The item class of the rows below: three 64-stack items, as the item
#: sorter's kinds are.
ROW_CLASS = (GOLD, IRON, REDSTONE)


def filled_row(kinds, *, head=None, tail=None, extra=None, frame=False,
               items=ROW_CLASS) -> Circuit:
    """A row of ``len(kinds)`` units one apart across: a hopper into east
    holding five of its kind -- and four of ``extra`` beside them where
    ``extra`` is given -- on smooth stone, with a frame holding its kind
    north of it where ``frame`` is true; a head of a chest west of the row
    holding seven of ``head`` (empty for None), and a tail of a chest east
    of the last unit holding seven of ``tail``."""
    parts = [Part.chest((-1, 0, 0), front="south",
                        items=[Stack(head, 7)] if head else [])]
    unit = [(0, -1, 0), (0, 0, 0)]
    if frame:
        unit.append((0, 0, -1))
    for k, kind in enumerate(kinds):
        stacks = [Stack(kind, 5)]
        if extra is not None:
            stacks.append(Stack(extra, 4))
        parts += [Part.block((k, -1, 0), "minecraft:smooth_stone"),
                  Part.hopper((k, 0, 0), into="east", items=stacks)]
        if frame:
            parts.append(Part.frame((k, 0, -1), on="south",
                                    item=Stack(kind)))
    end = len(kinds)
    parts.append(Part.chest((end, 0, 0), front="south",
                            items=[Stack(tail, 7)] if tail else []))
    return Circuit(parts, name=f"filled row {len(kinds)}", tiles=Tiles(
        len(kinds), (1, 0, 0), tuple(sorted(unit)), ((end, 0, 0),),
        items))


class UnitFillingTests(unittest.TestCase):
    """``unit_fillings``: what each unit of a tiled circuit holds of its
    tiles' item class, copy by copy, read off its units alone. The head and
    the tail say a stack as itself in the tiling text, so another item of
    the class there is another tiling digest and never another filling."""

    def test_each_copy_is_its_own_filling(self):
        self.assertEqual(unit_fillings(filled_row([IRON])), ((IRON,),))
        self.assertEqual(unit_fillings(filled_row([IRON, GOLD, REDSTONE])),
                         ((IRON,), (GOLD,), (REDSTONE,)))
        self.assertEqual(unit_fillings(filled_row([GOLD, GOLD])),
                         ((GOLD,), (GOLD,)))

    def test_the_counts_of_one_tiling_share_its_digest_not_its_fillings(self):
        rows = [filled_row(kinds) for kinds in
                ([IRON], [IRON, GOLD], [IRON, GOLD, REDSTONE])]
        self.assertEqual(len({c.tiling_digest() for c in rows}), 1)
        self.assertEqual({filling for c in rows
                          for filling in unit_fillings(c)},
                         {(IRON,), (GOLD,), (REDSTONE,)})

    def test_the_head_and_the_tail_are_no_filling(self):
        bare = filled_row([IRON, GOLD])
        for where in ("head", "tail"):
            with self.subTest(where=where):
                iron = filled_row([IRON, GOLD], **{where: IRON})
                gold = filled_row([IRON, GOLD], **{where: GOLD})
                for c in (iron, gold):
                    self.assertEqual(unit_fillings(c), unit_fillings(bare),
                                     f"the {where} is read for no filling")
                self.assertNotEqual(iron.tiling_digest(),
                                    gold.tiling_digest(),
                                    f"another item of the class in the "
                                    f"{where} is another tiling")
                self.assertNotEqual(iron.tiling_digest(),
                                    bare.tiling_digest())

    def test_an_item_outside_the_class_is_no_part_of_a_filling(self):
        c = filled_row([IRON, GOLD], extra=FLINT)
        self.assertEqual(unit_fillings(c), ((IRON,), (GOLD,)))
        self.assertNotEqual(c.tiling_digest(),
                            filled_row([IRON, GOLD]).tiling_digest(),
                            "the flint is said as itself")

    def test_an_entity_in_a_unit_is_read(self):
        c = filled_row([IRON, REDSTONE], frame=True,
                       items=(GOLD, IRON, REDSTONE))
        self.assertEqual(len(c.occupants), 2, "a frame in each unit")
        self.assertEqual(unit_fillings(c), ((IRON,), (REDSTONE,)))

    def test_no_tiles_or_no_class_is_no_filling(self):
        tiled = filled_row([IRON, GOLD])
        plain = Circuit(tiled.parts, name="plain")
        self.assertIsNone(plain.tiles)
        self.assertEqual(unit_fillings(plain), ())
        self.assertEqual(unit_fillings(filled_row([IRON], items=())), ())

    def test_one_answer_wherever_it_stands_and_however_it_is_turned(self):
        c = filled_row([IRON, GOLD, REDSTONE])
        want = unit_fillings(c)
        self.assertEqual(unit_fillings(c.mirrored()), want)
        for facing, mirrored in FRAMES:
            frame = Frame((7, 64, -2), facing, mirrored=mirrored)
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertEqual(unit_fillings(c.turned(frame)), want)


#: A tiling the game is taken to have run, unturned and as placed at every
#: frame, and the layouts of its counts 1, 2 and 3, each its own pin.
TILING = "1" * 64
PLACED_TILING = "2" * 64
ONE, TWO, THREE = "41" * 32, "42" * 32, "43" * 32
COPPER = "minecraft:copper_ingot"
#: Four units, one more than the game ran: the layout looked up.
FOUR = (4, ((IRON,), (GOLD,), (REDSTONE,), (IRON,)))
#: A pin for a fourth count, which the tilings of a test name only where it
#: says so.
FOUR_PIN = "4" * 64
#: The scenarios each count ran, and the words for all of them.
SCENARIOS = {1: ("sort",), 2: ("sort", "overflow"), 3: ("sort", "overflow")}


class Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it."""

    counts: tuple
    placed: tuple
    fillings: tuple


def tiling_entry(*, placed=PLACED_TILING, frames=FRAMES,
                 fillings=((GOLD,), (IRON,), (REDSTONE,)),
                 counts=((1, ONE), (2, TWO), (3, THREE))) -> Tiling:
    """A tiling of counts 1, 2 and 3 that stood as ``placed`` at each of
    ``frames``, with three fillings that passed unless told."""
    return Tiling(counts, tuple((f, m, placed) for f, m in frames),
                  fillings)


def counts_table(**given) -> dict:
    """Counts 1, 2 and 3 of the tiling, each passing at every frame unless
    given its own verdicts by ``one=``, ``two=`` or ``three=``."""
    table = {}
    for word, count, pin in (("one", 1, ONE), ("two", 2, TWO),
                             ("three", 3, THREE)):
        every = tuple(verdict(f, m, rule="item_sorter", family="sorters",
                              scenarios=SCENARIOS[count],
                              scenario_digests=("e" * 64,) * len(
                                  SCENARIOS[count]))
                      for f, m in FRAMES)
        table[pin] = given.get(word, every)
    return table


class TiledTests(unittest.TestCase):
    """The tiled path over hand-built tables: one test a row of t1 to t8,
    each ``why`` exact; the exact answer and the class path first; and the
    tiling's arguments' refusals."""

    def look(self, table, tilings, *, digest=DIGEST, tiles=FOUR,
             facing="south", mirrored=False, reference=None,
             world_version=DV, placed_tiling=PLACED_TILING,
             **arguments) -> Proof:
        return proof_of(digest, facing=facing, mirrored=mirrored,
                        placed=PLACED,
                        reference=(site_of(137) if reference is None
                                   else reference),
                        size=SIZE, world_version=world_version,
                        verdicts=table, tiling=TILING,
                        placed_tiling=placed_tiling, tiles=tiles,
                        tilings=tilings, **arguments)

    def tilings(self, **given):
        return {TILING: tiling_entry(**given)}

    def test_t8_a_count_the_game_did_not_run_is_tiled(self):
        for facing, mirrored in FRAMES:
            for index in (0, 137, 255):
                with self.subTest(facing=facing, mirrored=mirrored,
                                  index=index):
                    proof = self.look(counts_table(), self.tilings(),
                                      facing=facing, mirrored=mirrored,
                                      reference=site_of(index))
                    turn = (f"facing {facing} mirrored" if mirrored
                            else f"facing {facing}")
                    self.assertEqual(proof, Proof(
                        "tiled", GAME, facing, mirrored, DIGEST, index, 256,
                        ("sort", "overflow"), None,
                        f"the game ran this tiling {turn} at 1, 2 and 3 "
                        f"units, at all 256 hash classes (this site's is "
                        f"{index}), and its scenario sort came out as the "
                        f"rule says at each, and overflow at 2 and 3 units; "
                        f"this count, 4, did not run", ""))
                    self.assertTrue(proof.at_least("tiled"))
                    self.assertTrue(proof.at_least("model"))
                    self.assertFalse(proof.at_least("equivalent"))

    def test_t8_with_no_dust_or_piston_every_site_is_alike(self):
        table = {pin: tuple(v._replace(positional=False,
                                       classes=frozenset({0}))
                            for v in entries)
                 for pin, entries in counts_table().items()}
        for reference in (site_of(137), SEAMED):
            with self.subTest(reference=reference):
                proof = self.look(table, self.tilings(), reference=reference)
                self.assertEqual((proof.level, proof.reason), ("tiled", ""))
                self.assertEqual(proof.why, (
                    "the game ran this tiling facing south at 1, 2 and 3 "
                    "units, at every site alike, since it holds no dust and "
                    "no piston, whose updates go in an order a site's "
                    "position fixes, and its scenario sort came out as the "
                    "rule says at each, and overflow at 2 and 3 units; this "
                    "count, 4, did not run"))

    def test_t8_says_each_scenario_at_the_counts_that_ran_it(self):
        """A rule may ask one count what it does not ask another, and the
        answer says no more than that: until 2026-12-31 it said every
        scenario of any count came out "at each"."""
        for asked, said in (
                ((("sort",), ("sort",), ("sort",)),
                 "its scenario sort came out as the rule says at each"),
                ((("sort", "full"),) * 3,
                 "its scenarios sort and full came out as the rule says at "
                 "each"),
                ((("falls", "spawns", "walks"), ("spawns",), ("spawns",)),
                 "its scenarios falls and walks came out as the rule says "
                 "at 1 unit, and spawns at each"),
                ((("toggle",), ("work",), ("work",)),
                 "its scenario toggle came out as the rule says at 1 unit, "
                 "and work at 2 and 3 units"),
                ((("lift",), ("lift", "restart"), ("lift",)),
                 "its scenario lift came out as the rule says at each, and "
                 "restart at 2 units"),
                ((("a",), ("b",), ("c",)),
                 "its scenario a came out as the rule says at 1 unit, and b "
                 "at 2 units, and c at 3 units")):
            with self.subTest(asked=asked):
                table = {pin: tuple(v._replace(
                    scenarios=names,
                    scenario_digests=("e" * 64,) * len(names))
                    for v in entries)
                    for (pin, entries), names in zip(
                        counts_table().items(), asked)}
                proof = self.look(table, self.tilings(),
                                  reference=site_of(137))
                self.assertEqual((proof.level, proof.reason), ("tiled", ""))
                self.assertIn(f", and {said}; this count, 4, did not run",
                              proof.why)
                self.assertEqual(proof.scenarios, tuple(dict.fromkeys(
                    name for names in asked for name in names)))

    def test_t1_a_count_that_failed_here_stands_nothing_on_it(self):
        failing = tuple(
            v._replace(outcome="fail", failed="sort: lost an item")
            if (v.facing, v.mirrored) == ("south", False) else v
            for v in counts_table()[TWO])
        table = counts_table(two=failing)
        proof = self.look(table, self.tilings())
        self.assertEqual(proof, Proof(
            "static", GAME, "south", False, DIGEST, 137, 0, (), None,
            "the game ran this tiling facing south at 2 units, and it failed "
            "sort: lost an item (item_sorter), so no other count of it "
            "stands on its runs there", "tiling"))
        self.assertEqual(self.look(table, self.tilings(),
                                   facing="east").level, "tiled",
                         "another frame stands on its own runs")
        # A count past the three failing is a failure too.
        four = "44" * 32
        table = dict(counts_table(), **{four: (verdict(
            outcome="fail", failed="sort: lost an item",
            rule="item_sorter"),)})
        proof = self.look(table, self.tilings(
            counts=((1, ONE), (2, TWO), (3, THREE), (4, four))),
            tiles=(5, FOUR[1] + ((GOLD,),)))
        self.assertEqual((proof.level, proof.reason), ("static", "tiling"))
        self.assertIn("at 4 units, and it failed", proof.why)

    def test_t2_counts_1_2_and_3_must_each_have_passed_here(self):
        east = tuple(v for v in counts_table()[THREE] if v.facing == "east")
        for given, words, classes in (
                (dict(three=east), "at 1 and 2 units", 256),
                (dict(two=east, three=east), "at 1 unit", 256),
                (dict(one=(), two=(), three=()), "at no count", 0)):
            with self.subTest(words=words):
                proof = self.look(counts_table(**given), self.tilings())
                self.assertEqual((proof.level, proof.reason),
                                 ("static", "tiling"))
                self.assertEqual(proof.why, (
                    f"the game has passed this tiling facing south {words}, "
                    f"and a tiling stands past the counts it ran only once "
                    f"counts 1, 2 and 3 have each passed there"))
                self.assertEqual(proof.classes, classes)
                self.assertIsNone(proof.failed)

    def test_t3_a_tiling_that_stands_otherwise_turned(self):
        proof = self.look(counts_table(), self.tilings(placed="9" * 64))
        self.assertEqual((proof.level, proof.reason), ("static", "turned"))
        self.assertEqual(proof.why, (
            f"the game ran this tiling facing south as 999999999999..., and "
            f"here it would stand as 222222222222...: craft's turn of a "
            f"state has moved since, so those verdicts say nothing of this "
            f"layout; to run it again: python tools/probe_machines.py "
            f"--version {GAME} --rule item_sorter"))
        # A tiling the table holds no placed digest for at this frame is no
        # answer of the tiled path: the exact one stands.
        east = self.look(counts_table(), self.tilings(
            frames=[f for f in FRAMES if f != ("south", False)]))
        self.assertEqual((east.level, east.reason), ("static", "unknown"))

    def test_t4_a_seamed_site_names_the_shifts(self):
        proof = self.look(counts_table(), self.tilings(), reference=SEAMED)
        self.assertEqual((proof.level, proof.reason), ("static", "site"))
        shifts = nearest_interior(SEAMED, SIZE)
        moves = ", ".join(str(s) for s in shifts[:-1])
        self.assertEqual(proof.why, (
            f"this site is {hash_class(SEAMED, SIZE)}: its footprint crosses "
            f"a hash seam, and a layout of this tiling the game did not run "
            f"itself stands on the tiling's runs only at an interior site, "
            f"each count holding dust or a piston having run facing south at "
            f"all 256 hash classes; moved by {moves} or {shifts[-1]} it "
            f"stands on an interior site"))
        self.assertIsNone(proof.site_class)
        # A count that ran, its own verdict covering this seamed residue,
        # with only its items differing: still t4 before t7, and the words
        # say this layout, not the count, is what the game did not run.
        residue = hash_class(SEAMED, SIZE).residue
        seamed = {pin: tuple(v._replace(seams=frozenset({residue}))
                             for v in entries)
                  for pin, entries in counts_table().items()}
        ran = self.look(seamed, self.tilings(), reference=SEAMED,
                        tiles=(3, ((REDSTONE,), (IRON,), (GOLD,))))
        self.assertEqual((ran.level, ran.reason), ("static", "site"))
        self.assertIn("a layout of this tiling the game did not run itself",
                      ran.why)
        self.assertNotIn("a count of a tiling the game did not run", ran.why)

    def test_t4_a_short_pass_at_a_seamed_site_says_it_is_short(self):
        """Seamed and short at once: the short count is the answer, and
        nothing says every count ran at all 256 classes."""
        short = tuple(v._replace(classes=frozenset({1, 2, 3}))
                      for v in counts_table()[TWO])
        proof = self.look(counts_table(two=short), self.tilings(),
                          reference=SEAMED)
        self.assertEqual((proof.level, proof.reason), ("static", "site"))
        self.assertEqual(proof.why, (
            "the game ran this tiling facing south at 2 units at 3 hash "
            "classes, and a layout of it the game did not run stands on its "
            "runs only where each of counts 1, 2 and 3 ran at all 256, since "
            "a layout holding dust or a piston meets the game's updates in "
            "an order a site's position fixes"))
        self.assertNotIn("all 256 hash classes", proof.why)

    def test_t4_a_pass_short_of_every_class(self):
        short = tuple(v._replace(classes=frozenset({1, 137}))
                      for v in counts_table()[TWO])
        proof = self.look(counts_table(two=short), self.tilings())
        self.assertEqual((proof.level, proof.reason), ("static", "site"))
        self.assertEqual(proof.why, (
            "the game ran this tiling facing south at 2 units at 2 hash "
            "classes, and a layout of it the game did not run stands on its "
            "runs only where each of counts 1, 2 and 3 ran at all 256, since "
            "a layout holding dust or a piston meets the game's updates in "
            "an order a site's position fixes"))

    def test_t5_the_world_and_its_chunks_as_steps_6_and_7(self):
        newer = self.look(counts_table(), self.tilings(),
                          world_version=DV + 100)
        self.assertEqual((newer.level, newer.reason),
                         ("static", "newer_world"))
        self.assertEqual(newer.why, (
            f"the world was last saved by DataVersion {DV + 100}, and the "
            f"game that ran this layout is {GAME} ({DV})"))
        chunk = self.look(counts_table(), self.tilings(),
                          chunk_versions={(0, 0): 4903})
        self.assertEqual((chunk.level, chunk.reason), ("static", "chunk"))

    def test_t6_an_item_no_passing_unit_held_wants_a_second_filling(self):
        tiles = (4, ((IRON,), (COPPER,), (GOLD,), (IRON,)))
        for fillings in (((IRON,),), ((), (IRON,))):
            with self.subTest(fillings=fillings):
                proof = self.look(counts_table(),
                                  self.tilings(fillings=fillings),
                                  tiles=tiles)
                self.assertEqual((proof.level, proof.reason),
                                 ("static", "class"))
                self.assertEqual(proof.why, (
                    "its units hold minecraft:copper_ingot and "
                    "minecraft:gold_ingot, of this tiling's item class, "
                    "which no unit of it that passed held, and an item class "
                    "opens only once units of two fillings of it have "
                    "passed; 1 filling of it passed"))
        # Two fillings passed: the class is open, and the layout tiled.
        proof = self.look(counts_table(),
                          self.tilings(fillings=((IRON,), (REDSTONE,))),
                          tiles=(4, ((IRON,), (COPPER,), (REDSTONE,),
                                     (IRON,))))
        self.assertEqual((proof.level, proof.reason), ("tiled", ""))
        self.assertTrue(proof.why.endswith(
            "this count, 4, did not run; no unit that passed held "
            "minecraft:copper_ingot, which its units hold, and 2 fillings of "
            "the item class passed"), proof.why)
        # Only items the passing units held: no class to open.
        same = self.look(counts_table(), self.tilings(fillings=((IRON,),)),
                         tiles=(4, ((IRON,),) * 4))
        self.assertEqual(same.level, "tiled")

    def test_t7_a_count_that_ran_with_other_items_is_equivalent(self):
        for count, tiles, unit in (
                (3, ((REDSTONE,), (IRON,), (GOLD,)), "3 units"),
                (1, ((REDSTONE,),), "1 unit")):
            with self.subTest(count=count):
                proof = self.look(counts_table(), self.tilings(),
                                  tiles=(count, tiles))
                names = SCENARIOS[count]
                said = (f"its scenario {names[0]}" if len(names) == 1 else
                        "its scenarios sort and overflow")
                self.assertEqual(proof, Proof(
                    "equivalent", GAME, "south", False, DIGEST, 137, 256,
                    names, None,
                    f"the game ran this tiling facing south at {unit}, at "
                    f"all 256 hash classes (this site's is 137), and {said} "
                    f"came out as the rule says; this layout differs from "
                    f"that one only in which items of the tiling's item "
                    f"class its units hold", ""))
        proof = self.look(counts_table(), self.tilings(),
                          tiles=(3, ((COPPER,), (IRON,), (GOLD,))))
        self.assertEqual(proof.level, "equivalent")
        self.assertTrue(proof.why.endswith(
            "which items of the tiling's item class its units hold; no unit "
            "that passed held minecraft:copper_ingot, which its units hold, "
            "and 3 fillings of the item class passed"), proof.why)

    def test_t7_a_count_beyond_3_that_ran_elsewhere_is_tiled(self):
        """A count past 3 whose own verdict passed here, but not at this
        site's class, is no ``equivalent``: the layout stands on the
        tiling's runs, and the words say where its count ran."""
        table = dict(counts_table(), **{FOUR_PIN: tuple(
            verdict(f, m, rule="item_sorter", family="sorters",
                    classes=frozenset({3}), scenarios=SCENARIOS[3],
                    scenario_digests=("e" * 64,) * len(SCENARIOS[3]))
            for f, m in FRAMES)})
        tilings = self.tilings(counts=((1, ONE), (2, TWO), (3, THREE),
                                       (4, FOUR_PIN)))
        proof = self.look(table, tilings)
        self.assertEqual((proof.level, proof.reason), ("tiled", ""))
        self.assertTrue(proof.why.endswith(
            "this count, 4, was run facing south, but not at this site's "
            "hash class (137)"), proof.why)
        # At the class it ran at, the count stands as itself.
        there = self.look(table, tilings, reference=site_of(3))
        self.assertEqual(there.level, "equivalent")
        # Run at another turn alone: not run at this one.
        east = tuple(v for v in table[FOUR_PIN] if v.facing == "east")
        elsewhere = self.look(dict(table, **{FOUR_PIN: east}), tilings)
        self.assertTrue(elsewhere.why.endswith(
            "this count, 4, was not run facing south"), elsewhere.why)

    def test_t8_this_layout_run_elsewhere_says_so(self):
        """The exact answer ``site``: this very layout ran at this turn,
        at another class, and the tiled answer says that, never that it
        did not run."""
        table = dict(counts_table(), **{DIGEST: (verdict(
            "south", False, rule="item_sorter", family="sorters",
            classes=frozenset({3}), scenarios=SCENARIOS[3],
            scenario_digests=("e" * 64,) * len(SCENARIOS[3])),)})
        proof = self.look(table, self.tilings())
        self.assertEqual((proof.level, proof.reason), ("tiled", ""))
        self.assertTrue(proof.why.endswith(
            "this layout itself was run facing south, but not at this "
            "site's hash class (137)"), proof.why)
        self.assertNotIn("did not run", proof.why)
        east = dict(counts_table(), **{DIGEST: (verdict(
            "east", False, rule="item_sorter", family="sorters"),)})
        frame = self.look(east, self.tilings())
        self.assertTrue(frame.why.endswith(
            "this layout itself was not run facing south"), frame.why)

    def test_an_exact_pin_wins_over_its_tiling(self):
        table = counts_table()
        run = self.look(table, self.tilings(), digest=THREE,
                        tiles=(3, ((GOLD,), (IRON,), (REDSTONE,))))
        self.assertEqual((run.level, run.reason), ("run", ""))
        self.assertTrue(run.why.startswith("the game ran this exact layout"))
        failing = counts_table(three=(verdict(
            outcome="fail", failed="sort: lost an item",
            rule="item_sorter"),))
        failed = self.look(failing, self.tilings(), digest=THREE,
                           tiles=(3, ((GOLD,), (IRON,), (REDSTONE,))))
        self.assertEqual((failed.reason, failed.failed),
                         ("failed", "sort: lost an item"))
        turned = self.look(counts_table(three=(verdict(
            rule="item_sorter", placed="f" * 64),)), self.tilings(),
            digest=THREE, tiles=(3, ((GOLD,), (IRON,), (REDSTONE,))))
        self.assertEqual(turned.reason, "turned")
        self.assertTrue(turned.why.startswith("the game ran this layout"))

    def test_the_exact_frame_and_site_stand_over_a_static_tiling(self):
        """Where the exact answer is ``frame`` or ``site`` and the tiled
        path is static too, the exact answer stands, as it does over a
        closed casing class."""
        east = tuple(v for v in counts_table()[THREE] if v.facing == "east")
        frame = self.look(counts_table(three=east), self.tilings(),
                          digest=THREE,
                          tiles=(3, ((GOLD,), (IRON,), (REDSTONE,))))
        self.assertEqual((frame.level, frame.reason), ("static", "frame"))
        short = tuple(v._replace(classes=frozenset({1, 2}))
                      for v in counts_table()[THREE])
        site = self.look(counts_table(three=short), self.tilings(),
                         digest=THREE,
                         tiles=(3, ((GOLD,), (IRON,), (REDSTONE,))))
        self.assertEqual((site.level, site.reason), ("static", "site"))
        self.assertTrue(site.why.startswith("the game ran this layout"))

    def test_an_open_casing_class_wins_and_a_closed_one_gives_way(self):
        table = dict(counts_table(), **members_table())
        classed = self.look(table, self.tilings(), class_digest=KLASS,
                            placed_class=TURNED,
                            classes={KLASS: casing_class(STONE, ANDESITE)})
        self.assertEqual(classed.level, "equivalent")
        self.assertTrue(classed.why.startswith("the game ran 2 layouts "
                                               "equal to this one"))
        # One member alone: the class is not open, and the tiling is.
        lone = self.look(table, self.tilings(), class_digest=KLASS,
                         placed_class=TURNED,
                         classes={KLASS: casing_class(STONE, GRANITE)})
        self.assertEqual((lone.level, lone.reason), ("tiled", ""))
        # Both static: the class path's words stand.
        both = self.look(table, self.tilings(placed="9" * 64),
                         class_digest=KLASS, placed_class=TURNED,
                         classes={KLASS: casing_class(STONE, GRANITE)})
        self.assertEqual((both.level, both.reason), ("static", "class"))

    def test_no_tiling_or_one_the_table_lacks_moves_no_answer(self):
        table = counts_table()
        plain = proof_of(DIGEST, facing="south", mirrored=False,
                         placed=PLACED, reference=site_of(137), size=SIZE,
                         world_version=DV, verdicts=table,
                         tilings=self.tilings())
        self.assertEqual((plain.level, plain.reason), ("static", "unknown"))
        self.assertEqual(self.look(table, {}), plain)
        self.assertEqual(self.look(table, {"0" * 64: tiling_entry()}),
                         plain)

    def test_a_table_with_no_tilings_tiles_nothing(self):
        """``proven.py`` as generated before the tiled rules holds no
        ``TILINGS``: read as an empty table, with nothing refused."""
        missing = object()
        saved = proven.__dict__.get("TILINGS", missing)
        try:
            if saved is not missing:
                del proven.TILINGS
            self.assertFalse(hasattr(proven, "TILINGS"))
            proof = self.look(counts_table(), None)
        finally:
            if saved is not missing:
                proven.TILINGS = saved
        self.assertEqual((proof.level, proof.reason), ("static", "unknown"))
        with mock.patch.object(proven, "TILINGS", self.tilings(),
                               create=True):
            self.assertEqual(self.look(counts_table(), None).level, "tiled")

    def test_the_shipped_tables_answer_as_before_with_a_tiling_given(self):
        """Over the shipped ``proven.py``, a lookup handed tiling digests
        answers as one handed none, for a layout the game ran, one of a
        casing class it opened, and one it never ran."""
        for casing in ("minecraft:stone", "minecraft:cobblestone",
                       "minecraft:glass"):
            for facing, mirrored in FRAMES[::3]:
                with self.subTest(casing=casing, facing=facing,
                                  mirrored=mirrored):
                    placed = shipped_placed(LampSwitch(casing=casing),
                                            facing, mirrored, site_of(137))
                    before, size = shipped_look(placed)
                    after = proof_of(
                        placed.layout_digest(), facing=facing,
                        mirrored=mirrored, placed=placed.placed_digest(),
                        reference=placed.box(volume=False)[0], size=size,
                        world_version=DV,
                        class_digest=placed.class_digest(),
                        placed_class=placed.placed_class_digest(),
                        tiling=TILING, placed_tiling=PLACED_TILING,
                        tiles=FOUR)
                    self.assertEqual(after, before)

    def test_the_tilings_arguments_are_refused_by_name(self):
        def lookup(**given):
            arguments = dict(tiling=TILING, placed_tiling=PLACED_TILING,
                             tiles=FOUR, tilings=self.tilings())
            arguments.update(given)
            return proof_of(DIGEST, facing="south", mirrored=False,
                            placed=PLACED, reference=site_of(137),
                            size=SIZE, world_version=DV,
                            verdicts=counts_table(), **arguments)

        for given, words in (
                (dict(tiles=None), "only tiling= and placed_tiling= came"),
                (dict(tiling=None, placed_tiling=None), "only tiles= came"),
                (dict(placed_tiling=None), "only tiling= and tiles= came"),
                (dict(tiling=5), "tiling= is a tiling digest"),
                (dict(placed_tiling=""), "placed_tiling= is a tiling digest"),
                (dict(tilings=[]), "tilings= is a table of tilings"),
                (dict(tiles="ab"), "tiles= is the layout's count"),
                (dict(tiles=(0, ())), "tiles= is the layout's count"),
                (dict(tiles=(True, ())), "tiles= is the layout's count"),
                (dict(tiles=(2,)), "tiles= is the layout's count"),
                (dict(tiles=(2, "ab")), "tiles= is the layout's count"),
                (dict(tiles=(2, ("ab",))), "tiles= is the layout's count"),
                (dict(tiles=(2, ((1,),))), "tiles= is the layout's count"),
                (dict(tiles=(4, ((IRON,),))),
                 "tiles= holds a filling for each of its 4 units"),
                (dict(tiles=(2, ((IRON,), (GOLD,), (IRON,)))),
                 "tiles= holds a filling for each of its 2 units"),
                (dict(tilings={TILING: ((), (), ())}),
                 "a Tiling(counts, placed, fillings) as proven.TILINGS"),
                (dict(tilings={TILING: tiling_entry()._replace(placed=None)}),
                 "a Tiling(counts, placed, fillings) as proven.TILINGS"),
                (dict(tilings={TILING: tiling_entry()._replace(
                    counts=((1, ONE), (2, 5)))}),
                 "a Tiling(counts, placed, fillings) as proven.TILINGS"),
                (dict(tilings={TILING: tiling_entry()._replace(
                    counts=((0, ONE),))}),
                 "a Tiling(counts, placed, fillings) as proven.TILINGS"),
                (dict(tilings={TILING: tiling_entry()._replace(
                    placed=(("south", "no", PLACED_TILING),))}),
                 "a Tiling(counts, placed, fillings) as proven.TILINGS"),
                (dict(tilings={TILING: tiling_entry()._replace(
                    fillings=((IRON, 3),))}),
                 "a Tiling(counts, placed, fillings) as proven.TILINGS")):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    lookup(**given)
                self.assertIn(words, str(caught.exception))
        self.assertEqual(lookup(tiles=[4, [[IRON], [GOLD], [REDSTONE],
                                           [IRON]]]).level, "tiled",
                         "lists are taken as tuples")
        self.assertEqual(lookup(tiles=(4, ())).level, "tiled",
                         "a tiling with no item class holds no fillings")
        counted = tiling_entry()._replace(
            counts={1: ONE, 2: TWO, 3: THREE},
            placed=[list(item) for item in tiling_entry().placed])
        self.assertEqual(lookup(tilings={TILING: counted}).level, "tiled",
                         "a mapping of counts and lists are taken")


#: What ``refuse_proof`` says for a tiling short of its counts, and for an
#: item class not yet open.
TILING_HOW = ("A tiled rule stands past the counts the game ran only at a "
              "turn and hand where the game has passed its counts 1, 2 and 3 "
              "and failed none (tools/probe_machines.py runs the catalog's); "
              "run this one with tools/bench_machine.py --record, its "
              "verdict file handed to Builder(verdicts=), or pass "
              "proof='static' to build it on the static checks alone")
ITEM_HOW = ("An item class is open at a turn and hand only while the game "
            "has passed units of the tiling holding two fillings of it there "
            "(tools/probe_machines.py runs the catalog's); run this one with "
            "tools/bench_machine.py --record, its verdict file handed to "
            "Builder(verdicts=), or pass proof='static' to build it on the "
            "static checks alone")


class TiledRefusalTests(unittest.TestCase):
    """``refuse_proof``'s words for the tiled path's static answers, exact;
    and a ``tiled`` proof refused only below it."""

    refused = RefusalTests.refused
    below = RefusalTests.below

    def tiled_look(self, **given) -> Proof:
        arguments = dict(tiling=TILING, placed_tiling=PLACED_TILING,
                         tiles=FOUR, tilings={TILING: tiling_entry()})
        arguments.update(given)
        return proof_of(DIGEST, facing="south", mirrored=False,
                        placed=PLACED, reference=site_of(137), size=SIZE,
                        world_version=DV, verdicts=counts_table(),
                        **arguments)

    def test_a_tiling_short_of_its_counts(self):
        found = static("tiling")
        self.assertEqual(str(self.refused(found)), self.below(found,
                                                              TILING_HOW))
        short = proof_of(DIGEST, facing="south", mirrored=False,
                         placed=PLACED, reference=site_of(137), size=SIZE,
                         world_version=DV,
                         verdicts=counts_table(three=()), tiling=TILING,
                         placed_tiling=PLACED_TILING, tiles=FOUR,
                         tilings={TILING: tiling_entry()})
        self.assertEqual(short.reason, "tiling")
        self.assertEqual(str(self.refused(short)), self.below(short,
                                                              TILING_HOW))

    def test_an_item_class_not_yet_open(self):
        found = self.tiled_look(
            tiles=(4, ((COPPER,),) * 4),
            tilings={TILING: tiling_entry(fillings=((IRON,),))})
        self.assertEqual((found.level, found.reason), ("static", "class"))
        self.assertEqual(str(self.refused(found)), self.below(found,
                                                              ITEM_HOW))
        self.assertNotIn("casing class", str(self.refused(found)))

    def test_a_tiled_proof_is_refused_only_below_it(self):
        found = self.tiled_look()
        self.assertEqual(found.level, "tiled")
        for level in ("tiled", "model", "static"):
            with self.subTest(level=level):
                self.assertIsNone(refuse_proof(found, level, WHAT))
        for level in ("run", "equivalent"):
            with self.subTest(level=level):
                self.assertEqual(str(self.refused(found, level, table={})),
                                 self.below(found, PROBE_HOW))


if __name__ == "__main__":
    unittest.main()
