"""Group 17 on a circuit: what a ``Circuit`` says and holds of a bed and a
portal, of villagers in a pen, of what its catches hold and of where golems
are summoned.

A circuit holds a bed whole: each half's other half, of its color and facing
its way, on the side the bed says, or the circuit is refused naming the cell.
It holds a portal framed: each sheet of portal cells one whole rectangle of
one axis, 2 to 21 wide and 3 to 21 high, in a whole frame of its own
obsidian, or it is refused naming what is wrong and where. Both are held
through every way a circuit is made again. Read off a world, a red bed and a
portal are their parts, a red bed somebody sleeps in the bed it was laid as,
and a bed of another color is refused by name; a schematic's is kept as
found.

``Circuit.describe`` counts its parts by kind, each kind in the words
``circuit._KIND_WORDS`` gives it, so a kind the table lacks is a ``KeyError``
at the first circuit that holds one and nothing before. The table is held
here to ``PART_KINDS`` whole, for these two kinds and any after them.

A villager is penned where the circuit lays none of its own.
``Circuit(quarry=kinds)`` is what its catches hold in place of
``ecology.MONSTERS``, and a portal's cell may be a catch.
``Circuit(summons=cells)`` is where the villagers it pens may summon a golem,
held as the circuit is made to every floor ``ecology.golem_floors`` finds
over it alone, and gives the need ``("golems", cell)`` for each cell a
villager is penned in. Both are intent: no digest reads either, each is
carried through every composition, and a schematic says each only where the
circuit declares some.

Nothing here starts the game.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import block_registry  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of  # noqa: E402
from heaton_voxel.craft.build.machines import circuit, stock  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    _rebuilt_circuit, Circuit, Tiles)
from heaton_voxel.craft.build.machines.ecology import MONSTERS  # noqa: E402
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    PART_KINDS, Part, _found)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    NBTError, TagInt, TagIntArray, TagList, TagString, TAG_INT,
    TAG_INT_ARRAY, TAG_STRING)
from tests import machine_scene  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

OBSIDIAN = "minecraft:obsidian"
STONE = "minecraft:stone"
RED = "minecraft:red_bed"
WHITE = "minecraft:white_bed"
STRAW = "minecraft:straw_bed"

#: The step to the pillow's cell from the foot's, by the bed's head.
PILLOW = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}

#: The eight frames a machine is proven in.
FRAMES = [Frame((8, 70, 8), facing, mirrored=mirrored)
          for facing in ("south", "west", "north", "east")
          for mirrored in (False, True)]

#: The kinds ``Circuit._counts`` says in words of its own.
SAID_APART = {"block", "dust", "found"}


def bed_parts(foot=(0, 0, 1)) -> list:
    """Both halves of a red bed, its head north of its foot."""
    a, u, o = foot
    return [Part.bed(foot, head="north"),
            Part.bed((a, u, o - 1), head="north", half="head")]


def portal_parts(wide=2, high=3, *, axis="x", put=None, at=(0, 0, 0)) -> list:
    """A portal ``wide`` by ``high`` along ``axis`` in its whole frame, the
    frame's low corner at ``at``; ``put`` is ``{(along, up): make}``, what
    stands there instead, made at the cell, or None for nothing."""
    put = put or {}
    parts = []
    for along in range(wide + 2):
        for up in range(high + 2):
            cell = ((at[0] + along, at[1] + up, at[2]) if axis == "x"
                    else (at[0], at[1] + up, at[2] + along))
            if (along, up) in put:
                make = put[along, up]
                if make is not None:
                    parts.append(make(cell))
            elif along in (0, wide + 1) or up in (0, high + 1):
                parts.append(Part.block(cell, OBSIDIAN))
            else:
                parts.append(Part.portal(cell, axis=axis))
    return parts


def stone(cell) -> Part:
    return Part.block(cell, STONE)


VILLAGER, GOLEM = stock.VILLAGER, stock.IRON_GOLEM
PIGLIN, HEN = stock.ZOMBIFIED_PIGLIN, stock.HEN

#: The pod: two cells a villager stands in on glass, and two blocks of
#: stone three across, one under water. The one floor besides those is
#: where a golem is summoned beside the water.
PENS = {(0, 1, 0): VILLAGER, (0, 2, 0): VILLAGER}
WATER, DRY = (3, 1, 0), (3, 1, 1)
SUMMONS = (WATER, DRY)
CATCHES = (WATER, DRY)


def pod(*, name="pod", extra=(), pens=PENS, catches=CATCHES,
        quarry=(GOLEM,), summons=SUMMONS, **given) -> Circuit:
    return Circuit([Part.block((0, 0, 0), "minecraft:glass"),
                    stone((3, 0, 0)), stone((3, 0, 1)), Part.water(WATER),
                    *extra], name=name,
                   volume={**{cell: "clear" for cell in PENS}, DRY: "clear"},
                   pens=pens, catches=catches, quarry=quarry,
                   summons=summons, **given)


def undeclared(**given) -> Circuit:
    return pod(quarry=None, summons=None, **given)


class Words(unittest.TestCase):

    def refused(self, make, *said, error=NBTError):
        with self.assertRaises(error) as caught:
            make()
        for words in said:
            self.assertIn(words, str(caught.exception))
        return str(caught.exception)


class KindWordsTests(unittest.TestCase):

    def test_every_kind_has_its_words(self):
        self.assertEqual(set(circuit._KIND_WORDS),
                         set(PART_KINDS) - SAID_APART,
                         "a kind with no words is a KeyError at describe()")

    def test_a_circuit_counts_a_beds_halves(self):
        made = Circuit(bed_parts(), name="bed")
        self.assertIn("2 bed halves", made.describe())

    def test_a_circuit_counts_a_portals_cells(self):
        said = Circuit(portal_parts(), name="portal").describe()
        self.assertIn("6 portal cells", said)
        self.assertIn("14 obsidian", said)


class BedTests(Words):
    """Each half with its other half, as the circuit is made."""

    def test_a_bed_facing_each_way_is_held(self):
        for head, (da, do) in PILLOW.items():
            with self.subTest(head=head):
                made = Circuit([Part.bed((5, 0, 5), head=head),
                                Part.bed((5 + da, 0, 5 + do), head=head,
                                         half="head")], name="bed")
                self.assertEqual(len(made), 2)

    def test_a_lone_half_is_refused(self):
        foot, pillow = bed_parts()
        self.refused(lambda: Circuit([foot], name="b"),
                     "circuit 'b' holds the foot of a red_bed at (0, 0, 1), "
                     "its head to the north, whose head belongs at "
                     "(0, 0, 0), where it holds no block of the circuit")
        self.refused(lambda: Circuit([pillow], name="b"),
                     "circuit 'b' holds the head of a red_bed at (0, 0, 0), "
                     "its head to the north, whose foot belongs at "
                     "(0, 0, 1), where it holds no block of the circuit")
        self.refused(lambda: Circuit([foot, stone((0, 0, 0))], name="b"),
                     "where it holds minecraft:stone")

    def test_a_lone_half_of_a_bed_no_part_lays_is_refused(self):
        # Of another color, and of straw, a bed by another class.
        for block in (WHITE, STRAW):
            halves = {half: _found((0, 0, o), f"{block}[facing=north,"
                                              f"occupied=false,part={half}]")
                      for o, half in enumerate(("head", "foot"))}
            self.assertEqual(len(Circuit(halves.values(), name="b")), 2)
            for o, (half, part) in enumerate(halves.items()):
                with self.subTest(block=block, half=half):
                    self.refused(
                        lambda: Circuit([part], name="b"),
                        f"holds the {half} of a {block.partition(':')[2]} at "
                        f"{(0, 0, o)}, its head to the north, whose ",
                        "where it holds no block of the circuit")

    def test_two_heads_and_two_feet_are_refused(self):
        for half in ("head", "foot"):
            with self.subTest(half=half):
                self.refused(lambda: Circuit(
                    [Part.bed((0, 0, o), head="north", half=half)
                     for o in (0, 1)], name="b"),
                    f"holds the {half} of a red_bed at ", "belongs at")

    def test_halves_of_two_beds_are_refused(self):
        # The pillow on the wrong side; facing another way; another color.
        foot = Part.bed((0, 0, 1), head="north")
        self.refused(lambda: Circuit(
            [foot, Part.bed((0, 0, 2), head="north", half="head")],
            name="b"), "the foot of a red_bed at (0, 0, 1)")
        self.refused(lambda: Circuit(
            [foot, Part.bed((0, 0, 0), head="east", half="head")], name="b"),
            "holds the head of a red_bed at (0, 0, 0)")
        self.refused(lambda: Circuit(
            [foot, _found((0, 0, 0), f"{WHITE}[facing=north,occupied=false,"
                                     f"part=head]")], name="b"),
            "holds the head of a white_bed at (0, 0, 0)",
            "where it holds minecraft:red_bed[")
        # The head where the foot wants one is another bed's, whole itself,
        # so its facing alone tells them apart.
        self.refused(lambda: Circuit(
            [foot, Part.bed((0, 0, 0), head="east", half="head"),
             Part.bed((-1, 0, 0), head="east")], name="b"),
            "holds the foot of a red_bed at (0, 0, 1), its head to the north, "
            "whose head belongs at (0, 0, 0), where it holds minecraft:red_bed"
            "[facing=east,")

    def test_beds_side_by_side_are_each_their_own(self):
        made = Circuit(bed_parts((0, 0, 1)) + bed_parts((1, 0, 1))
                       + bed_parts((0, 0, 3)), name="three")
        self.assertIn("6 bed halves", made.describe())

    def test_every_bed_of_the_game_is_known(self):
        self.assertEqual(circuit._BED_BLOCKS,
                         {block for block in block_registry.BLOCK_IDS
                          if "AbstractBedBlock" in classes_of(block)})
        self.assertLessEqual({RED, WHITE, STRAW}, circuit._BED_BLOCKS)


class PortalTests(Words):
    """Each sheet one rectangle in a whole frame, as the circuit is made."""

    def test_the_least_and_the_most_are_held(self):
        for axis in ("x", "z"):
            for wide, high in ((2, 3), (21, 21), (2, 21), (21, 3)):
                with self.subTest(axis=axis, wide=wide, high=high):
                    made = Circuit(portal_parts(wide, high, axis=axis),
                                   name="p")
                    self.assertEqual(sum(part.kind == "portal"
                                         for part in made.parts),
                                     wide * high)

    def test_a_size_the_game_does_not_keep_is_refused(self):
        for axis in ("x", "z"):
            for wide, high, said in (
                    (1, 3, "1 wide: the game keeps a portal 2 to 21 wide"),
                    (22, 3, "22 wide: the game keeps a portal 2 to 21 wide"),
                    (2, 2, "2 high: the game keeps a portal 3 to 21 high"),
                    (2, 22, "22 high: the game keeps a portal 3 to 21 high")):
                with self.subTest(axis=axis, wide=wide, high=high):
                    self.refused(lambda: Circuit(
                        portal_parts(wide, high, axis=axis), name="p"),
                        f"circuit 'p' holds a portal along {axis} from ",
                        said)

    def test_a_frame_with_one_cell_wrong_is_refused(self):
        # Every cell of the least frame in turn, the corners among them.
        ring = [(along, up) for along in range(4) for up in range(5)
                if along in (0, 3) or up in (0, 4)]
        self.assertEqual(len(ring), 14)
        for axis in ("x", "z"):
            for along, up in ring:
                cell = (along, up, 0) if axis == "x" else (0, up, along)
                for make, holds in ((stone, STONE),
                                    (None, "no block of the circuit")):
                    with self.subTest(axis=axis, cell=cell, holds=holds):
                        self.refused(lambda: Circuit(portal_parts(
                            axis=axis, put={(along, up): make}), name="p"),
                            f"and {cell} of its frame holds {holds}",
                            "a whole frame of the circuit's own "
                            "minecraft:obsidian")

    def test_a_portal_with_no_frame_is_refused(self):
        self.refused(lambda: Circuit(
            [Part.portal((a, u, 0), axis="x") for a in range(2)
             for u in range(3)], name="p"),
            "(-1, -1, 0) of its frame holds no block of the circuit")
        self.refused(lambda: Circuit([Part.portal((0, 0, 0), axis="x")],
                                     name="p"), "1 wide")

    def test_a_cell_of_the_other_axis_is_refused(self):
        # In a corner of the sheet, in its middle, and a whole column of it.
        def across(cell) -> Part:
            return Part.portal(cell, axis="z")

        self.refused(lambda: Circuit(portal_parts(put={(1, 1): across}),
                                     name="p"),
                     "a portal along z from (1, 1, 0) to (1, 1, 0), 1 wide")
        self.refused(lambda: Circuit(portal_parts(3, 3, put={(2, 2): across}),
                                     name="p"),
                     "(2, 2, 0) in it holds minecraft:nether_portal[axis=z]")
        self.refused(lambda: Circuit(portal_parts(
            3, 3, put={(3, up): across for up in (1, 2, 3)}), name="p"),
            "(3, 1, 0) of its frame holds minecraft:nether_portal[axis=z]")

    def test_a_sheet_that_is_no_rectangle_is_refused(self):
        self.refused(lambda: Circuit(portal_parts(
            3, 4, put={(3, 4): lambda cell: Part.block(cell, OBSIDIAN)}),
            name="p"), "(3, 4, 0) in it holds minecraft:obsidian",
            "one whole rectangle")
        self.refused(lambda: Circuit(portal_parts(3, 3, put={(2, 2): None}),
                                     name="p"),
                     "(2, 2, 0) in it holds no block of the circuit")

    def test_two_portals_are_each_held(self):
        # Back to back on two planes, and sharing a post on one.
        self.assertEqual(len(Circuit(
            portal_parts() + portal_parts(at=(0, 0, 1)), name="two")), 40)
        self.assertEqual(len(Circuit(
            portal_parts() + portal_parts(at=(3, 0, 0)), name="two")), 35)
        self.refused(lambda: Circuit(
            portal_parts() + portal_parts(put={(0, 2): stone}, at=(0, 0, 1)),
            name="two"), "(0, 2, 1) of its frame holds minecraft:stone")


class MadeAgainTests(Words):
    """Both through every composition, a schematic and a world."""

    def room(self) -> Circuit:
        parts = portal_parts(3, 4) + bed_parts((1, 0, 4))
        parts += [Part.bed((5, 0, 3), head="east"),
                  Part.bed((6, 0, 3), head="east", half="head")]
        return Circuit(parts, name="room")

    def test_every_composition_makes_it_again(self):
        c = self.room()
        self.assertEqual(c.mirrored().mirrored().layout_digest(),
                         c.layout_digest())
        self.assertEqual(c.moved(3, 2, 1).layout_digest(), c.layout_digest())
        self.assertEqual(len(c.joined(c.moved(20, 0, 0), name="both")),
                         2 * len(c))
        self.assertEqual(len(c.tiled(3, (20, 0, 0))), 3 * len(c))

    def test_a_schematic_gives_it_back(self):
        c = self.room()
        for intent in (True, False):
            read = Circuit.from_schematic(
                c.to_schematic(machine_scene.NEWEST), intent=intent)
            self.assertEqual(read.layout_digest(), c.layout_digest())

    def test_a_schematic_keeps_another_colors_bed_as_found(self):
        schematic = Circuit(bed_parts(), name="b").to_schematic(
            machine_scene.NEWEST)
        for z, half in ((0, "head"), (1, "foot")):
            schematic.set_block(0, 0, z, f"{WHITE}[facing=north,"
                                         f"occupied=false,part={half}]")
        read = Circuit.from_schematic(schematic, intent=False)
        self.assertEqual([part.kind for part in read.parts], ["found"] * 2)
        # Whole or not at all, whatever its color.
        schematic.set_block(0, 0, 0, STONE)
        self.refused(lambda: Circuit.from_schematic(schematic, intent=False),
                     "holds the foot of a white_bed at (0, 0, 1)",
                     "where it holds minecraft:stone")


class ReadTests(Words, MachineSceneCase):
    """Off a world."""

    def laid(self, made: Circuit, frame: Frame):
        _, save = self.scene()
        placed = made.turned(frame)
        save.import_schem(placed.to_schematic(machine_scene.NEWEST),
                          frame.origin, anchor="origin")
        return save, placed

    def test_a_red_bed_and_a_portal_read_as_their_parts(self):
        c = MadeAgainTests.room(self)
        for frame in FRAMES:
            with self.subTest(frame=frame):
                save, placed = self.laid(c, frame)
                read = Circuit.read(save, *placed.box(), frame=frame)
                self.assertEqual(set(read.parts), set(c.parts))
                self.assertEqual(read.layout_digest(), c.layout_digest())

    def test_a_bed_somebody_sleeps_in_reads_as_it_was_laid(self):
        c = Circuit(bed_parts(), name="b")
        for frame in FRAMES:
            with self.subTest(frame=frame):
                save, placed = self.laid(c, frame)
                for cell, state in placed.world_cells().items():
                    save.set_block(*cell, state.with_properties(
                        occupied="true"))
                read = Circuit.read(save, *placed.box(), frame=frame)
                self.assertEqual(set(read.parts), set(c.parts))
                self.assertEqual(read.layout_digest(), c.layout_digest())

    def test_a_bed_no_part_lays_is_refused_by_name(self):
        # Fifteen colors, and straw.
        c = Circuit(bed_parts(), name="b")
        frame = Frame((8, 70, 8))
        save, placed = self.laid(c, frame)
        for block in sorted(circuit._BED_BLOCKS - {RED}):
            with self.subTest(block=block):
                for (x, y, z), state in placed.world_cells().items():
                    save.set_block(x, y, z, BlockState(
                        block, dict(state.properties)))
                with self.assertRaises(Refused) as caught:
                    Circuit.read(save, *placed.box(), frame=frame)
                faults = caught.exception.faults
                self.assertEqual(len(faults), 2)
                for fault, cell in zip(faults, ((8, 71, 8), (8, 71, 9))):
                    self.assertTrue(fault.startswith(f"{cell} holds {block}"),
                                    fault)
                    self.assertIn(f"a {block.partition(':')[2]}: a circuit "
                                  f"holds a red bed, Part.bed, and no other",
                                  fault)

    def test_a_box_that_cuts_a_bed_or_a_frame_is_refused(self):
        frame = Frame((8, 70, 8))
        save, placed = self.laid(Circuit(bed_parts(), name="b"), frame)
        low, _ = placed.box()
        self.refused(lambda: Circuit.read(save, low, low, frame=frame),
                     "holds the head of a red_bed at (0, 0, 0)")
        save, placed = self.laid(Circuit(portal_parts(), name="p"), frame)
        low, high = placed.box()
        self.refused(lambda: Circuit.read(
            save, low, (high[0], high[1] - 1, high[2]), frame=frame),
            "of its frame holds no block of the circuit")


class PenTests(Words):
    """A villager in a pen."""

    def test_a_villager_is_penned_where_none_is_laid(self):
        c = undeclared()
        self.assertEqual(dict(c.pens), PENS)
        self.assertEqual(c.needs, (),
                         "a circuit that says nothing of golems needs "
                         "nothing of them")
        self.assertIn("villager at (0, 1, 0) and (0, 2, 0)", c.describe())

    def test_beside_a_villager_of_its_own_it_is_refused(self):
        stall = [stone((9, 0, 0)), Part.villager((9, 1, 0))]
        volume = {(0, 1, 0): "clear", (9, 2, 0): "access"}
        self.refused(lambda: Circuit(
            [stone((0, 0, 0)), *stall], name="hall", volume=volume,
            pens={(0, 1, 0): VILLAGER}),
            "circuit 'hall' pens minecraft:villager at (0, 1, 0), and lays "
            "a villager of its own at (9, 1, 0), Part.villager",
            "never both")
        # Any other animal's pen stands beside a stall as it did.
        made = Circuit([stone((0, 0, 0)), *stall], name="hall",
                       volume=volume, pens={(0, 1, 0): HEN})
        self.assertEqual(dict(made.pens), {(0, 1, 0): HEN})
        # And a join of the two is refused as either way of making it is.
        hall = Circuit(stall, name="hall", volume={(9, 2, 0): "access"})
        self.refused(lambda: undeclared().joined(hall),
                     "circuit 'pod + hall' pens minecraft:villager at ")


class QuarryTests(Words):
    """What its catches hold."""

    def test_its_quarry(self):
        c = pod()
        self.assertEqual(c.quarry, (GOLEM,))
        self.assertIn("catches: 2 cells iron_golem is brought into",
                      c.describe())
        self.assertEqual(pod(quarry=["iron_golem"]), c,
                         "a kind is its whole id")
        self.assertEqual(pod(quarry=(PIGLIN, HEN)).quarry, (PIGLIN, HEN))
        self.assertIn("zombified_piglin or chicken is brought into",
                      pod(quarry=(PIGLIN, HEN)).describe())
        self.assertNotEqual(pod(quarry=(PIGLIN, GOLEM)), c)
        for none in (None, (), []):
            plain = pod(quarry=none)
            self.assertEqual(plain.quarry, ())
            self.assertIn("catches: 2 cells monsters are brought into",
                          plain.describe())
            self.assertNotEqual(plain, c)

    def test_what_a_quarry_is_refused_for(self):
        self.refused(lambda: pod(catches=()),
                     "circuit 'pod' names a quarry, minecraft:iron_golem, "
                     "and catches nothing")
        self.refused(lambda: pod(quarry=(GOLEM, "iron_golem")),
                     "names minecraft:iron_golem twice in its quarry")
        self.refused(lambda: pod(quarry=("minecraft:iron_golum",)),
                     "names 'minecraft:iron_golum' in its quarry: ")
        self.refused(lambda: pod(quarry=GOLEM),
                     "the kinds in the quarry of circuit 'pod' are given "
                     "as a list",
                     error=TypeError)
        self.refused(lambda: pod(quarry=(7,)),
                     "names 7 in its quarry", error=TypeError)

    def test_a_portals_cell_is_a_catch(self):
        cells = [(a, u, 0) for a in (1, 2) for u in (1, 2, 3)]
        c = Circuit(portal_parts(), name="farm", catches=cells,
                    quarry=(PIGLIN, HEN))
        self.assertEqual(c.catches, tuple(sorted(cells)))
        read = Circuit.from_schematic(c.to_schematic(machine_scene.NEWEST))
        self.assertEqual((read.catches, read.quarry),
                         (c.catches, (PIGLIN, HEN)))
        # Its frame is none, nor a bed.
        said = ("a catch is a cell it keeps clear, lays as water, or a "
                "hopper's or a portal's")
        self.refused(lambda: Circuit(portal_parts(), name="farm",
                                     catches=[(0, 1, 0)]),
                     "where it puts minecraft:obsidian", said)
        self.refused(lambda: Circuit(bed_parts(), name="b",
                                     catches=[(0, 0, 0)]), said)


class SummonsTests(Words):
    """Where its villagers may summon a golem, as the circuit is made."""

    def test_its_summons_and_the_needs(self):
        c = pod()
        self.assertEqual(c.summons, SUMMONS)
        self.assertEqual(c.needs, (("golems", (0, 1, 0)),
                                   ("golems", (0, 2, 0))))
        self.assertIn("summons: 2 cells its villagers may summon a golem "
                      "into", c.describe())
        self.assertEqual(pod(summons=[DRY, WATER]), c)
        self.assertNotEqual(pod(summons=None), c)
        self.assertEqual(pod(summons=()), pod(summons=None))
        self.assertNotIn("summons", undeclared().describe())

    def test_only_villagers_pens_need_it(self):
        c = pod(pens={**PENS, WATER: HEN})
        self.assertEqual([cell for _, cell in c.needs], sorted(PENS))

    def test_a_floor_left_out_is_refused(self):
        self.refused(lambda: pod(summons=(WATER,)),
                     "circuit 'pod' leaves (3, 1, 1) out of its summons",
                     "golem_floors")
        # A wall top nobody thought of: stone 8 off is one, 9 is not, and
        # glass over it is none.
        far = (0, 3, 8)
        self.refused(lambda: pod(extra=[stone(far)]),
                     "circuit 'pod' leaves (0, 4, 8) out of its summons")
        self.assertEqual(len(pod(extra=[stone((0, 3, 9))])), 5)
        self.assertEqual(len(pod(extra=[
            stone(far), Part.block((0, 4, 8), "minecraft:glass")])), 6)
        # Many are counted, not listed.
        self.refused(lambda: pod(extra=[
            Part.block((a, 0, 7), STONE) for a in range(-5, 6)]),
            "(2, 1, 7) and 3 more out of its summons")

    def test_a_cell_that_is_no_floor_is_refused(self):
        self.refused(lambda: pod(summons=SUMMONS + ((0, 1, 0),)),
                     "says a golem may be summoned into (0, 1, 0), and by "
                     "the game's rule none is")
        # A lid over its feet or water over that, and it is one no more.
        for lid in (Part.block((3, 2, 1), "minecraft:glass"),
                    Part.water((3, 3, 1))):
            with self.subTest(lid=lid):
                self.refused(lambda: pod(extra=[lid]),
                             "summoned into (3, 1, 1), and by the game's "
                             "rule")

    def test_what_else_is_refused(self):
        self.refused(lambda: pod(pens={(0, 1, 0): HEN}),
                     "circuit 'pod' says a golem may be summoned into "
                     "(3, 1, 0), and pens no villager")
        self.refused(lambda: pod(summons=(WATER, WATER)),
                     "the summons of circuit 'pod' name (3, 1, 0) twice")
        self.refused(lambda: pod(summons=(3, 1, 0)),
                     "a cell of the summons of circuit 'pod'")
        self.refused(lambda: pod(summons=7),
                     "the summons of circuit 'pod'", error=TypeError)


class IntentTests(Words):
    """What catches are held to, both intents are."""

    def carries(self, c, move=lambda cell: cell):
        self.assertEqual(c.quarry, (GOLEM,))
        self.assertEqual(c.summons, tuple(sorted(map(move, SUMMONS))))
        self.assertEqual(c.needs, tuple(
            ("golems", cell) for cell in sorted(map(move, PENS))))

    def test_no_digest_reads_them(self):
        c, plain = pod(), undeclared()
        for first, second in [(c, plain)] + [(c.turned(frame),
                                              plain.turned(frame))
                                             for frame in FRAMES]:
            self.assertEqual(first.layout_text(), second.layout_text())
            self.assertEqual(first.layout_digest(), second.layout_digest())
            self.assertEqual(first.class_digest(), second.class_digest())
            self.assertEqual(first.placed_digest(), second.placed_digest())
        unit = Tiles(1, (0, 0, 4), tuple(c.blocks) + tuple(c.volume), ())
        self.assertEqual(pod(tiles=unit).tiling_digest(),
                         undeclared(tiles=unit).tiling_digest())

    def test_placed(self):
        c = pod()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                self.carries(placed)
                self.assertEqual(placed.world_summons(), tuple(sorted(
                    placed.world_cell(cell) for cell in SUMMONS)))
                self.assertEqual(placed.world_needs(), tuple(
                    ("golems", cell) for cell in sorted(
                        placed.world_cell(cell) for cell in PENS)))
        self.refused(c.world_summons)

    def test_mirrored_moved_relabeled_and_pickled(self):
        c = pod()
        self.carries(c.mirrored(), lambda cell: (-cell[0],) + cell[1:])
        self.assertEqual(c.mirrored().mirrored(), c)
        self.carries(c.moved(2, 1, 3),
                     lambda cell: (cell[0] + 2, cell[1] + 1, cell[2] + 3))
        self.carries(c.relabeled())
        for other in (pickle.loads(pickle.dumps(c)), copy.deepcopy(c)):
            self.assertEqual(other, c)
            self.assertEqual(hash(other), hash(c))
            self.carries(other)
        placed = c.turned(FRAMES[5])
        self.assertEqual(pickle.loads(pickle.dumps(placed)), placed)

    def test_a_pickle_made_before_them_rebuilds_with_neither(self):
        arguments = undeclared().__reduce__()[1]
        self.assertEqual(arguments[-2:], ((), ()))
        self.assertEqual(_rebuilt_circuit(*arguments[:-2]), undeclared())

    def test_tiled(self):
        # Clear of one another's villagers, and within their reach.
        for step in (30, 2):
            c = pod().tiled(3, (0, 0, step))
            self.assertEqual(c.quarry, (GOLEM,))
            self.assertEqual(c.summons, tuple(sorted(
                (a, u, o + step * k) for a, u, o in SUMMONS
                for k in range(3))))
            self.assertEqual(len(c.needs), 6)

    def test_joined(self):
        c = pod()
        other = Circuit([Part.water((0, 0, 0))], name="well",
                        catches=[(0, 0, 0)])
        # Beside a member whose catches hold any monster, the join's hold
        # them all; beside one that catches nothing, its own quarry.
        self.assertEqual(c.joined(other.moved(40)).quarry,
                         (GOLEM, *MONSTERS))
        bare = Circuit([stone((0, 0, 0))], name="bare")
        self.carries(c.joined(bare.moved(40)))
        self.assertEqual(other.joined(other.moved(40)).quarry, (),
                         "none named, none said")
        farm = Circuit(portal_parts(), name="farm", catches=[(1, 1, 0)],
                       quarry=(PIGLIN, GOLEM))
        self.assertEqual(c.joined(farm.moved(40)).quarry, (GOLEM, PIGLIN))
        # A member whose blocks give another's villagers a floor.
        self.refused(lambda: c.joined(bare.moved(0, 0, 5)),
                     "circuit 'pod + bare' leaves (0, 1, 5) out of its "
                     "summons")

    def test_shelled(self):
        def charged(up, **given) -> Circuit:
            return pod(extra=[Part.tnt((0, up, 4)), Part.block(
                (0, 10, 4), "minecraft:glass")], **given)

        # Both come with it, where the box's floor and lid are out of its
        # villagers' reach.
        falls = [(0, -6, 4)]
        shelled = charged(-6).shelled(falls)
        self.carries(shelled)
        self.assertEqual(shelled.layout_digest(), charged(
            -6, quarry=None, summons=None).shelled(falls).layout_digest())
        # Held over the box as well: its obsidian floor in reach is a floor.
        self.refused(lambda: charged(0).shelled([(0, 0, 4)]),
                     "circuit 'pod, shelled' leaves (")

    def test_through_a_schematic_and_back(self):
        c = pod()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            for void in (False, True):
                with self.subTest(frame=placed.frame, void=void):
                    schematic = placed.to_schematic(machine_scene.NEWEST,
                                                    void=void)
                    meta = schematic.metadata["HeatonVoxel"]
                    self.assertEqual(list(map(str, meta["Quarry"])), [GOLEM])
                    self.assertEqual(len(meta["Summons"]), 2)
                    read = Circuit.from_schematic(schematic)
                    self.assertIn("quarry", read.provenance.taken)
                    self.assertIn("summons", read.provenance.taken)
                    if placed.frame is None:
                        self.carries(read)
                        continue
                    again = read.at(*placed.frame.origin)
                    self.assertEqual(again.quarry, (GOLEM,))
                    self.assertEqual(again.world_summons(),
                                     placed.world_summons())
                    self.assertEqual(again.world_needs(),
                                     placed.world_needs())
        alone = Circuit.from_schematic(c.to_schematic(machine_scene.NEWEST),
                                       intent=False)
        self.assertEqual((alone.quarry, alone.summons), ((), ()))

    def test_a_schematic_that_declares_none_names_none(self):
        from circuits import SAMPLES
        for name, sample in [*SAMPLES.items(), ("pod", undeclared()),
                             ("room", MadeAgainTests.room(self))]:
            with self.subTest(name=name):
                schematic = sample.to_schematic(machine_scene.NEWEST)
                meta = schematic.metadata["HeatonVoxel"]
                self.assertNotIn("Quarry", meta)
                self.assertNotIn("Summons", meta)
                taken = Circuit.from_schematic(schematic).provenance.taken
                self.assertNotIn("quarry", taken)
                self.assertNotIn("summons", taken)
        only = pod(summons=None).to_schematic(machine_scene.NEWEST)
        self.assertNotIn("Summons", only.metadata["HeatonVoxel"])
        only = pod(quarry=None).to_schematic(machine_scene.NEWEST)
        self.assertNotIn("Quarry", only.metadata["HeatonVoxel"])

    def test_damaged_in_a_schematic_they_are_refused(self):
        def summons(*cells):
            return "Summons", TagList([TagIntArray(list(cell))
                                       for cell in cells], TAG_INT_ARRAY)

        def quarry(*kinds):
            return "Quarry", TagList(map(TagString, kinds), TAG_STRING)

        for (key, value), words in (
                (summons(WATER, WATER), "names a summons at (3, 1, 0) twice"),
                (summons(WATER), "makes no circuit of its cells"),
                (summons(WATER, DRY, (0, 1, 0)),
                 "makes no circuit of its cells"),
                (summons((1, 1)), "a summons cell that is no three numbers"),
                (("Summons", TagInt(1)), "no Summons list"),
                (quarry(GOLEM, GOLEM), "makes no circuit of its cells"),
                (("Quarry", TagList([TagInt(3)], TAG_INT)),
                 "names a kind in its quarry that is no text"),
                (("Quarry", TagInt(1)), "no Quarry list")):
            with self.subTest(key=key, words=words):
                schematic = pod().to_schematic(machine_scene.NEWEST)
                schematic.metadata["HeatonVoxel"][key] = value
                self.refused(lambda: Circuit.from_schematic(schematic),
                             words, error=Refused)


if __name__ == "__main__":
    unittest.main()
