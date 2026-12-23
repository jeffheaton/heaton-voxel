"""What the game answered for the first two machines after phase 3,
``ItemSorter`` and ``PistonDoor(2, 2)``, as the writer reads it: the
shipped ``proven.py``, composed from ``fixtures/machines/sorters.json``
and ``fixtures/machines/doors.json``, which ``python
tools/probe_machines.py --version 26.3 --family doors`` and ``--family
sorters`` vendored on 2026-11-29 and ``--version 26.4 --all`` vendored
again in 26.4, nothing patched.

The four samples are the catalog's: the sorter of one, two and three kinds
(``ItemSorter.SAMPLE[:n]``) and the door, each on stone, the door's leaves
smooth stone. The twins are the sorter's one slice with every repeater
turned round and the door with its lower west piston not sticky.

* ``ProofTests`` hold ``proof_of`` over the shipped tables, called as the
  writer calls it, for each sample placed so the low corner of its cells
  is the site asked about: ``run, 26.4.1`` in every frame at interior sites
  of hash classes 0, 137 and 255, the verdict there passing the sample's
  one scenario at every class; and ``static`` at a seamed residue the game
  did not run at, naming every shift onto an interior site, while each of
  the sixteen seamed residues it did run at is ``run``.
* ``WriteTests`` hold ``Builder.machine`` writing each sample into a stone
  scene at its default proof, in two frames, one of them mirrored, every
  frame written by one sample or another: ``run, 26.4.1`` at the site's
  class, every cell as planned and every block entity its rule's, standing
  at rest; ``finish()`` changes no cell of it, finds no fault, finds it at
  rest, and says what the static checks do not judge of its net -- the
  sorter's items net, whose gates' locks and comparators' readings change
  with time, and the door's switch net, whose pistons travel -- in the
  words the static model gives. The twins are refused as failed in every
  frame at each of the five proof levels, with the game's own failure, and
  nothing is written. A door of another size is refused by the rule as it
  is made, in the rule's words; a sorter of another kind or in another
  order with no tiling in the table, and either in another casing or the
  door with another leaf, are layouts the game never ran, refused at the
  default proof in the proof's words, nothing written. And the sorter's
  tiles: a fourth kind is no longer refused as the sorter is made, and
  under the shipped verdicts and a tiling table made here from them -- the
  table ``python tools/probe_machines.py --version 26.4 --family sorters``
  records once its records carry their tiling -- a sorter of four kinds is
  written at ``tiled`` and one of another kind or order at
  ``equivalent``, left as written through ``finish()``; with no tiling in
  the table the four kinds are refused as a layout the game never ran.
  Every test that reaches the tiled path patches ``proven.TILINGS``, so
  none moves when the shipped table gains the sorter's tiling.

What a proof and a refusal say is this library's own text, pinned as
written; the verdicts and the failures they quote are the game's.
"""

from __future__ import annotations

import functools
import unittest
from typing import NamedTuple
from unittest import mock

from heaton_voxel.craft.build import Builder
from heaton_voxel.craft.build.machines import catalog, proven
from heaton_voxel.craft.build.machines import scenario as sc
from heaton_voxel.craft.build.machines.circuit import Circuit
from heaton_voxel.craft.build.machines.itemways import ItemSorter
from heaton_voxel.craft.build.machines.pistons import PistonDoor
from heaton_voxel.craft.build.machines.proof import (PROOF_LEVELS, proof_of,
                                                     unit_fillings)
from heaton_voxel.craft.build.machines.scenario import FRAMES
from heaton_voxel.craft.errors import Refused
from heaton_voxel.craft.geometry import Frame
from heaton_voxel.nbt import NBTError
from tests.machine_scene import FLOOR, MachineSceneCase, regions

#: The DataVersion of a 26.4 world, which the scenes' level.dat names.
DATA_VERSION = 5141

STONE = "minecraft:stone"


def _samples(rule: str) -> tuple:
    entry, = [found for found in catalog.RULES if found.rule == rule]
    return tuple(catalog.samples(entry))


#: The catalog's samples: the sorter of one, two and three kinds, then the
#: door.
SORTERS = _samples("ItemSorter")
DOOR, = _samples("PistonDoor")
SAMPLES = SORTERS + (DOOR,)

#: The two frames each sample is written in by ``WriteTests``, and its
#: sixteen seamed residues looked up at by ``ProofTests``: one frame
#: unmirrored and one mirrored a quarter turn on, the four samples' eight
#: frames together the eight there are, so every frame is written and every
#: sample is written turned and mirrored, at a fraction of the time all
#: eight each would take. Every lookup but those is made in every frame.
SAMPLE_FRAMES = {sample: (FRAMES[i], FRAMES[4 + (i + 1) % 4])
                 for i, sample in enumerate(SAMPLES)}

#: Each sample's case id, family and scenario, as the probe ran it.
CASE = {**{sorter: (f"item_sorter_{len(sorter.items)}", "sorters", "sort")
           for sorter in SORTERS},
        DOOR: ("piston_door", "doors", "toggle")}

#: The twins' failures, the same in every frame since each is said in the
#: cells its scenario was written in: the sorter's chest still empty when
#: the first of its kind was due, its gate never unlocked; and after
#: ``opened`` the door's lower west doorway cell still holding its leaf,
#: which a piston that is not sticky leaves in the doorway. Each is the
#: start of the shipped failure, which goes on to the tick it was found at.
TWIN_FAILED = {
    "item_sorter_1_twin": ("sort: first_0 at (0, 1, -1) asked holds 1 "
                           "minecraft:iron_ingot, found holds 0 "
                           "minecraft:iron_ingot"),
    "piston_door_twin": ("toggle: expect #19 at (0, 0, 0) asked minecraft:air, "
                         "found minecraft:smooth_stone"),
}

#: A seamed site: its position hash is 100, under the footprint any frame
#: of any sample needs below it.
SEAM = (100 - 31 * 64, 64, 0)

#: Where the frames are laid in a scene: the floor block under local
#: ``(0, 0, 0)``, on the scene's top course of stone, room for the widest
#: sample every way, at an interior site in every frame.
AT = (20, FLOOR, 20)


def interior_site(index: int) -> tuple:
    """A world cell at which the low corner of a sample's cells, in any
    frame, stands on an interior site of hash class ``index``: its
    position hash's bits 16-19 the class's high nibble, and its low 16 bits
    2000 and the low nibble, clear of a seam either way for a box of up to
    5 by 5 by 7."""
    low, high = index % 16, index // 16
    return (65536 * high + 2000 + low - 31 * 64, 64, 0)


def cells_size(placed: Circuit) -> tuple:
    """The size of a placed circuit's cells' box, as a site is classed."""
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


class Turned(NamedTuple):
    """What a lookup reads of a circuit turned by a frame, wherever it is
    placed: its layout digest, its placed digest, its class digests and the
    size of its cells' box, each counted from its own corner; and the
    offset of that corner from the frame's origin."""

    layout: str
    placed: str
    klass: str
    placed_class: str
    size: tuple
    corner: tuple


@functools.lru_cache(maxsize=None)
def turned_once(made: Circuit, facing: str, mirrored: bool) -> Turned:
    """:class:`Turned` for ``made`` facing ``facing``, mirrored or not, made
    once a process: every digest a lookup hands ``proof_of`` is counted from
    the placed cells' own corner, so where the circuit stands moves none of
    them, and the lookups at many sites share one turn. The run test holds
    that, placing the circuit at a site and taking every digest again."""
    turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
    return Turned(turned.layout_digest(), turned.placed_digest(), turned.class_digest(),
                  turned.placed_class_digest(), cells_size(turned), turned.corner())


def turn_words(facing: str, mirrored: bool) -> str:
    """A turn and hand as a proof says them: ``facing west mirrored``."""
    return f"facing {facing}" + (" mirrored" if mirrored else "")


def rerun(rule: str) -> str:
    """The command that runs a rule's family again."""
    return (f"to run the family again: python tools/probe_machines.py "
            f"--version 26.4.1 --rule {rule}")


def write(b: Builder, placed: Circuit, **kwargs):
    """``b.machine(placed)``, a door handed the doorstep its example uses,
    two blocks out from the lever's stand, which the walk to its lever
    starts from."""
    if placed.name.startswith("piston door"):
        kwargs.setdefault("doorstep", placed.world_cell((-3, -1, 3)))
    return b.machine(placed, **kwargs)


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


class ProofTests(unittest.TestCase):
    """``proof_of`` over the shipped tables for each sample, as the writer
    looks one up before it reads a chunk of a 26.4 world. A layout no
    verdict pins at a frame fails by name, with the command that runs it
    (``scenario.pin_message``)."""

    def pinned(self, made: Circuit, facing: str, mirrored: bool, rule: str):
        """The shipped verdict for ``made`` at ``(facing, mirrored)``, or
        the test failed by name."""
        found = sc.verdict_for(made.layout_digest(), facing, mirrored)
        if found is None:
            self.fail(sc.pin_message(_Pin(rule, facing, mirrored,
                                          made.layout_digest())))
        return found

    def placed(self, made: Circuit, facing: str, mirrored: bool, corner) -> Circuit:
        """``made`` placed facing ``facing``, mirrored or not, the low
        corner of its cells at ``corner``."""
        offset = turned_once(made, facing, mirrored).corner
        origin = tuple(want - have for want, have in zip(corner, offset))
        placed = made.turned(Frame(origin, facing, mirrored=mirrored))
        self.assertEqual(placed.corner(), tuple(corner))
        return placed

    def look(self, made: Circuit, facing: str, mirrored: bool, corner):
        """What the writer looks up for ``made`` placed facing ``facing``,
        mirrored or not, the low corner of its cells at ``corner``, in a
        26.4 world before it reads a chunk: ``proof_of`` over the shipped
        tables, handed the placed circuit's digests (:func:`turned_once`)
        and the site."""
        layout, placed, klass, placed_class, size, _ = turned_once(made, facing, mirrored)
        return proof_of(layout, facing=facing, mirrored=mirrored, placed=placed,
                        reference=tuple(corner), size=size,
                        world_version=DATA_VERSION, class_digest=klass,
                        placed_class=placed_class)

    def test_each_sample_is_run_at_classes_0_137_and_255_in_every_frame(self):
        """At an interior site of hash class 0, 137 and 255, in each of the
        eight frames, each of the four samples is ``run, 26.4.1``: its verdict
        at that frame, its family's, passed its one scenario at every class,
        its placed layout the one the frame lays, and the lookup names the
        site's class."""
        for sample in SAMPLES:
            rule, family, scenario = CASE[sample]
            made = sample.circuit()
            for facing, mirrored in FRAMES:
                with self.subTest(rule=rule, facing=facing, mirrored=mirrored):
                    verdict = self.pinned(made, facing, mirrored, rule)
                    self.assertEqual(
                        (verdict.outcome, verdict.failed, verdict.classes,
                         verdict.positional, verdict.rule, verdict.family,
                         verdict.scenarios, verdict.game, verdict.data_version),
                        ("pass", None, proven.ALL_CLASSES, True, rule, family,
                         (scenario,), "26.4.1", DATA_VERSION))
                    self.assertEqual(verdict.placed, made.turned(
                        Frame((0, 0, 0), facing, mirrored=mirrored)).placed_digest(),
                        rerun(type(sample).__name__))
                    # Placed at a site, the circuit's digests and size are
                    # the ones every lookup here is handed.
                    placed = self.placed(made, facing, mirrored, interior_site(137))
                    self.assertEqual(
                        turned_once(made, facing, mirrored)[:5],
                        (placed.layout_digest(), placed.placed_digest(),
                         placed.class_digest(), placed.placed_class_digest(),
                         cells_size(placed)))
                for index in (0, 137, 255):
                    with self.subTest(rule=rule, facing=facing, mirrored=mirrored,
                                      index=index):
                        corner = interior_site(index)
                        size = turned_once(made, facing, mirrored).size
                        self.assertEqual(sc.site_class(corner, size), index)
                        found = self.look(made, facing, mirrored, corner)
                        self.assertEqual(
                            (found.level, found.game, found.facing, found.mirrored,
                             found.digest, found.site_class, found.classes,
                             found.scenarios, found.failed),
                            ("run", "26.4.1", facing, mirrored, made.layout_digest(),
                             index, 256, (scenario,), None), str(found))
                        self.assertTrue(str(found).startswith(
                            f"run, 26.4.1: the game ran this exact layout "
                            f"{turn_words(facing, mirrored)}, "), str(found))

    def test_a_seamed_site_it_did_not_run_at_is_static(self):
        """At a site whose footprint crosses a hash seam, at a residue the
        game did not run at, each sample's lookup in each frame is
        ``static``, says so and names every shift ``nearest_interior``
        gives, and the sample moved by the first is ``run``; and in each
        sample's two frames of :data:`SAMPLE_FRAMES`, one unmirrored and one
        mirrored, at each of the 16 seamed residues the game ran that frame
        at, the lookup is ``run``."""
        for sample in SAMPLES:
            rule = CASE[sample][0]
            made = sample.circuit()
            for facing, mirrored in FRAMES:
                with self.subTest(rule=rule, facing=facing, mirrored=mirrored):
                    verdict = self.pinned(made, facing, mirrored, rule)
                    self.assertEqual(len(verdict.seams), 16)
                    size = turned_once(made, facing, mirrored).size
                    site = sc.hash_class(SEAM, size)
                    self.assertFalse(site.interior)
                    self.assertNotIn(site.residue, verdict.seams)
                    found = self.look(made, facing, mirrored, SEAM)
                    self.assertEqual((found.level, found.site_class, found.failed),
                                     ("static", None, None), str(found))
                    self.assertIn(f"this site is {site}: its footprint crosses a "
                                  f"hash seam", found.why)
                    shifts = sc.nearest_interior(SEAM, size)
                    self.assertTrue(shifts)
                    for shift in shifts:
                        self.assertIn(str(shift), found.why)
                    moved = tuple(a + b for a, b in zip(SEAM, shifts[0]))
                    self.assertEqual(self.look(made, facing, mirrored, moved).level,
                                     "run")
                    if (facing, mirrored) not in SAMPLE_FRAMES[sample]:
                        continue
                    for residue in sorted(verdict.seams):
                        corner = (residue - 31 * 64, 64, 0)
                        seamed = sc.hash_class(corner, size)
                        self.assertEqual((seamed.interior, seamed.residue),
                                         (False, residue))
                        ran = self.look(made, facing, mirrored, corner)
                        self.assertEqual((ran.level, ran.site_class), ("run", None),
                                         str(ran))


class _Pin:
    """What ``scenario.pin_message`` reads of a case."""

    def __init__(self, rule, facing, mirrored, pin):
        self.rule, self.facing, self.mirrored, self.pin = rule, facing, mirrored, pin


class WriteTests(MachineSceneCase):
    """``Builder.machine`` over the shipped tables, nothing patched: each
    sample written at its default proof and left as written through
    ``finish()``; the twins refused as failed; and what the game never ran
    refused, by the rule as it is made or by the proof."""

    def test_each_sample_is_written_at_run_and_left_as_written_through_finish(self):
        """Each of the four samples, in its two frames of
        :data:`SAMPLE_FRAMES` -- every frame written by one sample or
        another -- at an interior site of a 26.4 scene: written by ``Builder.machine`` at its
        default proof, ``run, 26.4.1`` at the site's class, the game having
        run its one scenario at every class; every one of its cells written
        or found standing -- the floor course's stone the door's sill and
        the sorter's plinth stand in -- none cleared, every block entity its
        rule's (five a slice of the sorter and two more, none of the door's),
        every declared stroke at rest, and the machine standing as its rule
        says at rest. ``finish()`` then checks it once, finds no fault in it
        and finds it at rest, changes none of its cells and leaves it
        standing as its rule says; what it does not judge it says in the
        static model's words, of the one net the sample declares -- the
        sorter's ``items``, the door's ``switch``, each of whose four
        pistons may travel as the circuit settles -- and of nothing else."""
        for sample in SAMPLES:
            rule, _, scenario = CASE[sample]
            net, = (net.name for net in sample.circuit().nets)
            for facing, mirrored in SAMPLE_FRAMES[sample]:
                with self.subTest(rule=rule, facing=facing, mirrored=mirrored):
                    _, save = self.scene()
                    b = Builder(save)
                    placed = sample.turned(Frame(AT, facing, mirrored=mirrored))
                    index = sc.site_class(placed.corner(), cells_size(placed))
                    self.assertIsNotNone(index, "an interior site")
                    result = write(b, placed)
                    found = result.proof
                    self.assertEqual(
                        (found.level, found.game, found.facing, found.mirrored,
                         found.digest, found.site_class, found.classes,
                         found.scenarios, found.failed),
                        ("run", "26.4.1", facing, mirrored,
                         sample.circuit().layout_digest(), index, 256, (scenario,),
                         None), str(found))
                    planned = placed.world_cells()
                    kept = (5 * len(sample.items) + 2 if sample in SORTERS else 0)
                    self.assertEqual(
                        (result.written + result.already, result.cleared,
                         result.block_entities, result.entities),
                        (len(planned), 0, kept, 0))
                    self.assertEqual(result.strokes, tuple(
                        (stroke.name, "rest")
                        for stroke in sorted(placed.strokes, key=lambda s: s.name)))
                    standing = {cell: save.get_block(*cell) for cell in planned}
                    self.assertSequencesEqual(
                        texts({cell: state.canonical()
                               for cell, state in standing.items()}),
                        texts(planned))
                    self.assertEqual(placed.verify(save, at_rest=True), [])
                    report = b.finish()
                    self.assertEqual(
                        (report.machines, report.machines_not_at_rest,
                         report.machines_checked), ([], [], 1))
                    self.assertTrue(report.machines_unjudged)
                    for said in report.machines_unjudged:
                        self.assertTrue(said.startswith(
                            f"machine '{placed.name}': not judged: net {net}: "), said)
                    self.assertEqual({cell: save.get_block(*cell) for cell in planned},
                                     standing)
                    self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_the_twins_are_refused_as_failed_whatever_proof_says(self):
        """The sorter's twin and the door's, in each of the eight frames, at
        each of the five proof levels -- ``static``, which says nothing ran,
        among them -- are refused with the game's own failure, the one the
        shipped verdict at that frame holds, said in the cells its scenario
        was written in, and the one fault: the sorter's chest empty when its
        first item was due, and the door's lower west leaf left in the
        doorway once it opened. Nothing is written."""
        twins = ((SORTERS[0].twin(), "item_sorter_1_twin", "sorters"),
                 (DOOR.twin(), "piston_door_twin", "doors"))
        for twin, rule, family in twins:
            directory, save = self.scene()
            b = Builder(save)
            before = regions(directory)
            drawn = b.rng.getstate()
            for facing, mirrored in FRAMES:
                shipped = sc.verdict_for(twin.layout_digest(), facing, mirrored)
                self.assertIsNotNone(shipped, sc.pin_message(_Pin(
                    rule, facing, mirrored, twin.layout_digest())))
                self.assertEqual((shipped.outcome, shipped.rule, shipped.family,
                                  shipped.classes, shipped.game),
                                 ("fail", rule, family, proven.ALL_CLASSES, "26.4.1"))
                self.assertTrue(shipped.failed.startswith(TWIN_FAILED[rule]),
                                shipped.failed)
                placed = twin.turned(Frame(AT, facing, mirrored=mirrored))
                for level in PROOF_LEVELS:
                    with self.subTest(rule=rule, facing=facing, mirrored=mirrored,
                                      proof=level):
                        with self.assertRaises(Refused) as caught:
                            write(b, placed, proof=level)
                        self.assertTrue(str(caught.exception).startswith(
                            f"machine '{twin.name}' failed in the game: "
                            f"{shipped.failed}. The layout does not do what its "
                            f"rule says"), str(caught.exception))
                        self.assertEqual(caught.exception.faults, [shipped.failed])
                        self.assertNothingWritten(directory, save, b, before=before,
                                                  drawn=drawn)

    def test_a_fourth_kind_is_built_and_another_size_refused_in_the_rules_words(
            self):
        """The sample of three kinds with the stray put after them makes a
        fourth slice, which the sorter builds now, its tiling the three
        kinds' (the tiled path is the proof's, below); a door three wide or
        three high is still refused as it is made, nothing read, naming
        M2's piston doors."""
        stray = SORTERS[-1].stray
        four = ItemSorter(SORTERS[-1].items + (stray,), casing=STONE)
        self.assertEqual(four.items, SORTERS[-1].items + (stray,))
        self.assertEqual(len(four.circuit().blocks), 18 * 4 + 4)
        self.assertEqual(four.circuit().tiling_digest(),
                         SORTERS[-1].circuit().tiling_digest())
        self.assertEqual(four.circuit().tiles.count, 4)
        for width, height in ((3, 2), (2, 3)):
            with self.subTest(width=width, height=height):
                with self.assertRaises(NBTError) as caught:
                    PistonDoor(width, height, casing=STONE, leaf=DOOR.leaf)
                self.assertEqual(
                    str(caught.exception),
                    f"PistonDoor is built 2 wide and 2 high: a doorway {width} wide "
                    f"and {height} high comes with the piston doors of M2")

    @mock.patch.object(proven, "TILINGS", {}, create=True)
    def test_another_kind_order_casing_or_leaf_is_refused_in_the_proofs_words(self):
        """A layout the game never ran is refused at the default proof in
        the proof's own words, its one fault, nothing written, whatever the
        rule takes: a sorter sorting another kind (copper ingots for gold),
        the same kinds in another order, or on another casing (stone
        bricks), and the door on stone bricks or with stone brick leaves.
        No casing class is open for either rule, and the tiling table is
        patched empty -- a sorter of another kind or order is
        ``equivalent`` once the table holds the sorter's tiling, which the
        test after this one holds -- so each is a layout nothing here has
        run, and ``proof_of`` over the shipped tables says so in the words
        the refusal quotes."""
        three = SORTERS[-1]
        others = (
            ItemSorter((three.items[0], "minecraft:copper_ingot"), casing=STONE),
            ItemSorter(tuple(reversed(three.items)), casing=STONE),
            ItemSorter(three.items, casing="minecraft:stone_bricks"),
            PistonDoor(casing="minecraft:stone_bricks", leaf=DOOR.leaf),
            PistonDoor(casing=STONE, leaf="minecraft:stone_bricks"),
        )
        for other in others:
            with self.subTest(other=repr(other)):
                directory, save = self.scene()
                b = Builder(save)
                placed = other.turned(Frame(AT, "south"))
                found = proof_of(
                    placed.layout_digest(), facing="south", mirrored=False,
                    placed=placed.placed_digest(), reference=placed.corner(),
                    size=cells_size(placed), world_version=DATA_VERSION,
                    class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest())
                self.assertEqual((found.level, found.failed), ("static", None))
                self.assertIn("nothing here has run this layout in the game",
                              str(found))
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused) as caught:
                    write(b, placed)
                self.assertEqual(caught.exception.faults, [str(found)])
                self.assertTrue(str(caught.exception).startswith(
                    f"machine '{placed.name}' has not been run in the game as it "
                    f"would stand here -- {found}. Run it with "
                    f"tools/probe_machines.py, or pass proof='static'"),
                    str(caught.exception))
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)


    @staticmethod
    def sorter_tilings() -> dict:
        """The sorter's tiling as a run of its family records it, made here
        from the shipped verdicts: each count's pin, each frame's placed
        tiling digest, and the fillings of the three samples, one a kind."""
        made = SORTERS[0].circuit()
        placed = tuple((facing, mirrored, made.turned(Frame(
            (0, 0, 0), facing, mirrored=mirrored)).placed_tiling_digest())
            for facing, mirrored in FRAMES)
        counts = tuple((len(sorter.items), sorter.circuit().layout_digest())
                       for sorter in SORTERS)
        fillings = tuple(sorted({filling for sorter in SORTERS
                                 for filling in unit_fillings(sorter.circuit())}))
        return {made.tiling_digest(): _Tiling(counts, placed, fillings)}

    def test_more_kinds_are_tiled_and_other_kinds_equivalent_by_the_tiling(self):
        """Under the shipped verdicts and the sorter's tiling table made
        here: the samples' three kinds and copper ingots, a count the game
        never ran, written at ``tiled`` in the frames of the sample of
        three kinds, and copper for gold at two kinds, a count it ran,
        written at ``equivalent``; each at an interior site, every cell as
        planned, five block entities a slice and two more, left as written
        through ``finish()``."""
        three = SORTERS[-1]
        cases = ((ItemSorter(three.items + ("minecraft:copper_ingot",),
                             casing=STONE), "tiled"),
                 (ItemSorter((three.items[0], "minecraft:copper_ingot"),
                             casing=STONE), "equivalent"))
        with mock.patch.object(proven, "TILINGS", self.sorter_tilings(),
                               create=True):
            for sorter, level in cases:
                for facing, mirrored in SAMPLE_FRAMES[three]:
                    with self.subTest(n=len(sorter.items), facing=facing,
                                      mirrored=mirrored):
                        _, save = self.scene()
                        b = Builder(save)
                        placed = sorter.turned(Frame(AT, facing,
                                                     mirrored=mirrored))
                        self.assertIsNotNone(sc.site_class(
                            placed.corner(), cells_size(placed)))
                        result = write(b, placed)
                        self.assertEqual(result.proof.level, level,
                                         str(result.proof))
                        planned = placed.world_cells()
                        self.assertEqual(
                            (result.written + result.already, result.cleared,
                             result.block_entities, result.entities),
                            (len(planned), 0, 5 * len(sorter.items) + 2, 0))
                        self.assertEqual(placed.verify(save, at_rest=True), [])
                        report = b.finish()
                        self.assertEqual(
                            (report.machines, report.machines_not_at_rest,
                             report.machines_checked), ([], [], 1))
                        self.assertEqual(placed.verify(save, at_rest=True), [])

    @mock.patch.object(proven, "TILINGS", {}, create=True)
    def test_more_kinds_with_no_tiling_in_the_table_are_refused(self):
        """With no tiling in the table, four kinds are a layout the game
        never ran: ``static``, which the default proof refuses, nothing
        written."""
        three = SORTERS[-1]
        four = ItemSorter(three.items + ("minecraft:copper_ingot",),
                          casing=STONE)
        directory, save = self.scene()
        b = Builder(save)
        placed = four.turned(Frame(AT, "south"))
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            write(b, placed)
        self.assertIn("has not been run in the game as it would stand here",
                      str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


class _Tiling(NamedTuple):
    """``proven.TILINGS``'s entry, as the tiled path reads it
    (``proof.py``'s module docstring)."""

    counts: tuple
    placed: tuple
    fillings: tuple


if __name__ == "__main__":
    unittest.main()
