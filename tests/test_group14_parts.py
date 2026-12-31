"""Group 14's segment S2: ``Part.lava``, ``Part.turf``, bins and pens.

``Part.lava(at)`` is one still source, ``minecraft:lava[level=0]``, the
only way a circuit holds lava: ``Part.block`` refuses lava at every level
and points to it, a circuit read off a world or out of a schematic reads a
source as it and refuses flowing lava, and a circuit holding one needs
``("box", cell)``, a need of its own kind the writer judges.
``Part.turf(at)`` is ``minecraft:grass_block[snowy=false]``, the grass a
sheep bites: its cell found as dirt, the other block of its pair, stands
at rest (``parts._turf_rests``, what the writer asks), and a grass block
laid with ``Part.block`` is no turf, nor a circuit of it a circuit of turf;
a schematic names its turf as ``Turf``, so one read back with its intent
knows its turf again, while off a world a grass block is a plain block.

A **bin** is a track of one rail whose cart is a hopper cart: nothing
travels on it, so it claims no cell over its rail -- a slab or turf may
stand there -- and what its cart holds is play, so a loaded one over a
hopper is no refusal; a chest cart on one rail, and a hopper cart on two,
still claim the cell over every rail. **Pens**, ``Circuit(pens={cell:
kind})``, are intent no digest reads, carried through every composition
and through a schematic as ``Pens``, said only where declared, so every
schematic written before keeps its bytes.

No committed layout moves: every verdict the shipped table holds is
recomputed from the committed rules, rigs and self-tests -- its pin, its
frame and its placed digest -- and every captured unit from the capture
rules. Nothing here starts the game.
"""

from __future__ import annotations

import contextlib
import gzip
import hashlib
import io
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))
sys.path.insert(0, os.path.join(_ROOT, "tools"))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build.machines import parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Tiles,
    Track,
)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    _inferred,
    _plain,
    _turf_rests,
    Part,
    PART_KINDS,
)
from heaton_voxel.craft.contents import Occupant, Stack  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (NBTError, TagCompound, TagIntArray,  # noqa: E402
                              TagList, TagString, TAG_COMPOUND)
from tests import machine_records  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

LAVA = "minecraft:lava[level=0]"
GRASS = "minecraft:grass_block[snowy=false]"
DIRT = "minecraft:dirt"
STONE = "minecraft:stone"
GLASS = "minecraft:glass"
SLAB = "minecraft:smooth_stone_slab"
CHICKEN = "minecraft:chicken"
COW = "minecraft:cow"
SHEEP = "minecraft:sheep"

#: _plain's words for lava, which Part.block keeps and adds to.
LAVA_WORDS = ("lava, never: the one fluid a circuit holds is still water, "
              "Part.water")

#: What Part.block adds, pointing to the one part that writes lava.
LAVA_POINTER = "one still source of lava, in a box, which Part.lava writes"

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))


def boxed() -> Circuit:
    """A lava source boxed in stone on its four sides and under it, glass
    over it, with turf beside the box and a hen's cell over the glass."""
    cells = [Part.lava((1, 1, 1)), Part.turf((3, 0, 1))]
    for a, u, o in ((1, 0, 1), (0, 1, 1), (2, 1, 1), (1, 1, 0), (1, 1, 2),
                    (3, -1, 1)):
        cells.append(Part.block((a, u, o), STONE))
    cells.append(Part.block((1, 2, 1), GLASS))
    return Circuit(cells, name="boxed", volume={(1, 3, 1): "clear"})


def bin_circuit(kind="hopper", *, rails=1, over="slab", items=(),
                hopper=False, pens=None) -> Circuit:
    """A cart on ``rails`` rails running north to south from (0, 0, 0),
    each rail under a bottom slab (``over="slab"``), turf (``"turf"``), or
    nothing kept clear (``None``), over stone -- or, with ``hopper``, the
    first rail over a hopper into a chest."""
    made = []
    for o in range(rails):
        if o or not hopper:
            made.append(Part.block((0, -1, o), STONE))
        made.append(Part.rail((0, 0, o), ("north", "south")))
        if over == "slab":
            made.append(Part.block((0, 1, o), SLAB))
        elif over == "turf":
            made.append(Part.turf((0, 1, o)))
    if hopper:
        made += [Part.hopper((0, -1, 0), into="down"),
                 Part.chest((0, -2, 0), front="north")]
    made.append(Part.cart((0, 0, 0), kind=kind, items=items))
    volume = ({(0, 1, o): "access" for o in range(rails)} if over is None
              else None)
    return Circuit(made, name="bin", volume=volume, pens=pens)


def penned() -> Circuit:
    """A pen: a cell two high of glass open above over a hopper into a
    chest, its two cells kept clear and penned for cows."""
    made = [Part.hopper((0, 0, 0), into="south"),
            Part.chest((0, 0, 1), front="north")]
    for a, o in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        for u in (1, 2):
            made.append(Part.block((a, u, o), GLASS))
    return Circuit(made, name="pen", volume={(0, 1, 0): "clear",
                                             (0, 2, 0): "clear"},
                   pens={(0, 1, 0): COW, (0, 2, 0): COW})


def digest_of(c: Circuit, directory: str) -> str:
    """The sha256 of ``c``'s schematic and its eight frames', uncompressed
    (the gzip header moves with the Python version)."""
    path = os.path.join(directory, "c.schem")
    digest = hashlib.sha256()
    for placed in [c] + [c.turned(frame) for frame in FRAMES]:
        placed.to_schematic(5141).save(path)
        with open(path, "rb") as handle:
            digest.update(gzip.decompress(handle.read()))
    return digest.hexdigest()


class Words:
    def refused_in(self, kind, make, *fragments):
        with self.assertRaises(kind) as caught:
            make()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))
        return caught.exception


class KindTests(unittest.TestCase):
    def test_the_two_kinds_are_appended(self):
        self.assertEqual(PART_KINDS[-6:-4], ("lava", "turf"))
        self.assertEqual(PART_KINDS[-8:-6], ("stream", "bubbles"),
                         "group 12's two, before them")
        self.assertEqual(PART_KINDS[-4:-2], ("hive", "sapling"),
                         "group 15's two, after them")
        self.assertEqual(PART_KINDS[-2:], ("bed", "portal"),
                         "group 17's two, after those")


class LavaTests(Words, unittest.TestCase):
    def test_it_writes_one_still_source(self):
        part = Part.lava((1, 2, 3))
        self.assertEqual(part.kind, "lava")
        self.assertEqual(dict(part.cells),
                         {(1, 2, 3): BlockState.parse(LAVA).canonical()})
        self.assertEqual(dict(part.intent), {})
        self.assertIsNone(part.contents)
        self.assertIsNone(part.occupant)
        self.assertEqual(repr(part), "Part.lava((1, 2, 3))")
        self.assertEqual(part.describe(), "lava source at (1, 2, 3)")
        self.assertEqual(Part.lava([1, 2, 3]), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)

    def test_what_it_takes(self):
        self.refused_in(TypeError, lambda: Part.lava((0, 0, 0), level=3),
                        "Part.lava takes its cell alone, and no level=")
        self.refused_in(TypeError, lambda: Part.lava((0, 0, 0),
                                                     facing="north"),
                        "Part.lava takes its cell alone")
        self.refused_in(NBTError, lambda: Part.lava((0, 0)),
                        "a part's cell")

    def test_part_block_refuses_lava_at_every_level_naming_it(self):
        for level in range(16):
            block = f"minecraft:lava[level={level}]"
            with self.subTest(level=level):
                said = self.refused_in(NBTError,
                                       lambda: Part.block((0, 0, 0), block),
                                       "Part.block takes a plain block",
                                       LAVA_WORDS, LAVA_POINTER)
                self.assertIn("Part.lava", str(said))
                # _plain keeps its words: what Part.block adds is its own.
                self.assertEqual(_plain(block), LAVA_WORDS)
        # Still water is still sent to its own part, and said nothing of
        # lava.
        said = self.refused_in(NBTError,
                               lambda: Part.block((0, 0, 0),
                                                  "minecraft:water"),
                               "use Part.water")
        self.assertNotIn("Part.lava", str(said))

    def test_a_circuit_holding_one_needs_its_box(self):
        c = boxed()
        self.assertEqual(c.needs, (("box", (1, 1, 1)),))
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                self.assertEqual(placed.world_needs(),
                                 (("box", placed.world_cell((1, 1, 1))),))
        self.assertEqual(Circuit([Part.block((0, 0, 0), STONE)],
                                 name="none").needs, ())

    def test_turned_mirrored_and_moved_it_stays_itself(self):
        c = boxed()
        for label, made in (("mirrored", c.mirrored()),
                            ("moved", c.moved(2, 0, -1)),
                            ("mirrored twice", c.mirrored().mirrored()),
                            ("pickled", pickle.loads(pickle.dumps(c)))):
            with self.subTest(made=label):
                self.assertEqual(sorted(part.kind for part in made.parts),
                                 sorted(part.kind for part in c.parts))
                if label != "mirrored":
                    self.assertEqual(made.layout_digest(),
                                     c.layout_digest())
        self.assertIn(Part.lava((-1, 1, 1)), c.mirrored().parts)
        for frame in FRAMES:
            placed = c.turned(frame)
            self.assertEqual(str(placed.world_cells()[
                placed.world_cell((1, 1, 1))]), LAVA)

    def test_the_part_alone_keeps_a_source_as_found(self):
        # A state alone is read as the part it is by _inferred, which keeps
        # lava as found, as it always did: the readers make a source
        # Part.lava, below.
        self.assertEqual(_inferred((0, 0, 0), LAVA).kind, "found")

    def test_through_a_schematic_and_back(self):
        c = boxed()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            schematic = placed.to_schematic(5141)
            for intent in (True, False):
                with self.subTest(frame=placed.frame, intent=intent):
                    read = Circuit.from_schematic(schematic, intent=intent)
                    self.assertEqual(
                        [part.kind for part in read.parts
                         if part.kind in ("lava", "found")], ["lava"])
                    self.assertEqual(read.layout_digest(),
                                     placed.placed_digest())
                    self.assertEqual([what for what, _ in read.needs],
                                     ["box"])

    def test_flowing_lava_out_of_a_schematic_is_refused(self):
        schematic = boxed().to_schematic(5141)
        # Named by its cell in the schematic, a row up from the rule's.
        schematic.set_block(1, 2, 1, BlockState.parse(
            "minecraft:lava[level=3]"))
        for intent in (True, False):
            with self.subTest(intent=intent):
                self.refused_in(Refused, lambda: Circuit.from_schematic(
                    schematic, intent=intent),
                    "(1, 2, 1) holds minecraft:lava[level=3], flowing lava, "
                    "which runs: a circuit holds lava only as one still "
                    "source, Part.lava")


class LavaReadBackTests(Words, MachineSceneCase):
    """Off a world: a source is Part.lava, and flowing lava is refused."""

    def test_a_source_reads_back_as_its_part(self):
        c = boxed()
        frame = Frame((8, 70, 8), "west")
        _, save = self.scene()
        save.import_schem(c.turned(frame).to_schematic(5141), frame.origin,
                          anchor="origin")
        read = Circuit.read(save, *c.turned(frame).box(), frame=frame)
        self.assertIn(Part.lava((1, 1, 1)), read.parts)
        self.assertIn(Part.block((3, 0, 1), GRASS), read.parts,
                      "a grass block off a world is a plain block")
        self.assertEqual(read.layout_digest(), c.layout_digest())

    def test_flowing_lava_is_refused(self):
        c = boxed()
        frame = Frame((8, 70, 8), "south")
        _, save = self.scene()
        save.import_schem(c.turned(frame).to_schematic(5141), frame.origin,
                          anchor="origin")
        cell = c.turned(frame).world_cell((1, 1, 1))
        save.set_block(*cell, "minecraft:lava[level=2]")
        self.refused_in(Refused, lambda: Circuit.read(
            save, *c.turned(frame).box(), frame=frame),
            f"{cell} holds minecraft:lava[level=2], flowing lava, which "
            f"runs")


class TurfTests(Words, unittest.TestCase):
    def test_it_writes_grass_with_no_snow(self):
        part = Part.turf((0, 1, 2))
        self.assertEqual(part.kind, "turf")
        self.assertEqual(dict(part.cells),
                         {(0, 1, 2): BlockState.parse(GRASS).canonical()})
        self.assertEqual(dict(part.intent), {})
        self.assertEqual(repr(part), "Part.turf((0, 1, 2))")
        self.assertEqual(part.describe(), "turf at (0, 1, 2)")
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        # A grass block laid as a plain block writes the same state and is
        # no turf.
        plain = Part.block((0, 1, 2), "minecraft:grass_block")
        self.assertEqual(plain.cells, part.cells)
        self.assertNotEqual(plain, part)
        self.assertEqual(plain.kind, "block")

    def test_what_it_takes(self):
        self.refused_in(TypeError, lambda: Part.turf((0, 0, 0), snowy=True),
                        "Part.turf takes its cell alone, and no snowy=")
        self.refused_in(TypeError, lambda: Part.turf((0, 0, 0),
                                                     block=DIRT),
                        "Part.turf takes its cell alone")

    def test_bitten_it_is_at_rest_as_dirt(self):
        self.assertEqual(parts._BITTEN, DIRT)
        self.assertTrue(_turf_rests(GRASS))
        self.assertTrue(_turf_rests("minecraft:grass_block[snowy=true]"))
        self.assertTrue(_turf_rests(DIRT))
        self.assertTrue(_turf_rests(BlockState.parse(DIRT)))
        for other in ("minecraft:coarse_dirt", "minecraft:dirt_path",
                      "minecraft:farmland", "minecraft:air", STONE):
            with self.subTest(other=other):
                self.assertFalse(_turf_rests(other))
        self.assertFalse(_turf_rests(None), "a cell not read is not at rest")
        # The part writes grass, never dirt: a rule lays it as grass.
        self.assertEqual(str(Part.turf((0, 0, 0)).cells[(0, 0, 0)]), GRASS)

    def test_turned_mirrored_and_moved_it_stays_turf(self):
        c = boxed()
        for made in (c.mirrored(), c.moved(0, 3, 0),
                     pickle.loads(pickle.dumps(c)),
                     c.tiled(2, (0, 0, 4))):
            with self.subTest(made=made.name):
                self.assertTrue(any(part.kind == "turf"
                                    for part in made.parts))
                self.assertFalse(any(part.kind == "block"
                                     and part.cells[part.at].name
                                     == "minecraft:grass_block"
                                     for part in made.parts))
        self.assertIn("1 turf block", c.describe())

    def test_a_circuit_of_turf_is_no_circuit_of_grass(self):
        # The writer treats the two otherwise, so neither equals nor
        # hashes as the other, though every digest reads them alike.
        turf = Circuit([Part.turf((0, 0, 0))], name="x")
        grass = Circuit([Part.block((0, 0, 0), GRASS)], name="x")
        self.assertNotEqual(turf, grass)
        self.assertEqual(turf.layout_digest(), grass.layout_digest())
        self.assertEqual(len({turf, grass}), 2)

    def test_a_grass_block_sharing_its_cell_gives_way_to_turf(self):
        turf = Circuit([Part.turf((0, 0, 0))], name="x")
        for given in ([Part.turf((0, 0, 0)), Part.block((0, 0, 0), GRASS)],
                      [Part.block((0, 0, 0), GRASS, casing=True),
                       Part.turf((0, 0, 0))]):
            with self.subTest(given=given):
                both = Circuit(given, name="x")
                self.assertEqual([part.kind for part in both.parts],
                                 ["turf"])
                self.assertEqual(both, turf)
                self.assertEqual(sorted(both.casing), [])

    def test_through_a_schematic_and_back(self):
        c = boxed()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            schematic = placed.to_schematic(5141)
            for intent in (True, False):
                with self.subTest(frame=placed.frame, intent=intent):
                    read = Circuit.from_schematic(schematic, intent=intent)
                    kinds = sorted(part.kind for part in read.parts
                                   if part.cells.get(part.at) is not None
                                   and part.cells[part.at].name
                                   == "minecraft:grass_block")
                    # With its intent its turf is turf again; by its cells
                    # alone, a plain grass block.
                    self.assertEqual(kinds, ["turf"] if intent else ["block"])
                    self.assertEqual(read.layout_digest(),
                                     placed.placed_digest())
                    self.assertEqual("turf" in read.provenance.taken, intent)
            if placed.frame is None:
                self.assertEqual(Circuit.from_schematic(schematic), placed)

    def test_a_schematic_without_turf_names_none(self):
        grass = Circuit([Part.block((0, 0, 0), GRASS)], name="x")
        self.assertNotIn("Turf", grass.to_schematic(5141).metadata[
            "HeatonVoxel"])
        turf = Circuit([Part.turf((0, 0, 0))], name="x")
        told = turf.to_schematic(5141).metadata["HeatonVoxel"]["Turf"]
        self.assertEqual([tuple(cell) for cell in told], [(0, 0, 0)])

    def test_damaged_turf_in_a_schematic_is_refused(self):
        c = Circuit([Part.turf((0, 0, 0)), Part.block((1, 0, 0), STONE)],
                    name="x")

        def damaged(cells):
            schematic = c.to_schematic(5141)
            schematic.metadata["HeatonVoxel"]["Turf"] = cells
            return schematic

        for cells, words in (
                (TagList([TagIntArray([1, 0, 0])], 11),
                 "names turf at (1, 0, 0), which holds no plain "
                 "minecraft:grass_block[snowy=false] of the schematic"),
                (TagList([TagIntArray([0, 0, 0]), TagIntArray([0, 0, 0])],
                         11),
                 "names turf at (0, 0, 0) twice"),
                (TagList([TagIntArray([0, 1])], 11),
                 "holds a turf cell that is no three numbers"),
                (TagString("x"), "gives the circuit no Turf list")):
            with self.subTest(words=words):
                self.refused_in(Refused, lambda: Circuit.from_schematic(
                    damaged(cells)), words)


class OccupantWordsTests(Words, unittest.TestCase):
    def test_no_part_puts_livestock(self):
        # The animals are the owner's stock, which a pen holds and no part
        # lays, so a reader never says a part puts one.
        from heaton_voxel.craft.build.machines import circuit
        for animal in (CHICKEN, COW, SHEEP):
            with self.subTest(animal=animal):
                self.assertNotIn(animal, circuit._PART_ENTITIES)
        self.assertEqual(circuit._OCCUPANTS_SAID,
                         "a chest minecart, a glow item frame, a hopper "
                         "minecart, an item frame, a minecart, a painting "
                         "or a villager")


class BinTests(Words, unittest.TestCase):
    def test_a_hopper_cart_on_one_rail_under_a_slab_is_a_bin(self):
        c = bin_circuit()
        self.assertEqual(c.bins, ((0, 0, 0),))
        self.assertEqual(c.tracks, (Track((0, 0, 0), ((0, 0, 0),),
                                          ((0, 0, 0),)),),
                         "a bin is a track, of one rail")
        self.assertEqual(dict(c.volume), {}, "it claims nothing")
        self.assertIn("bin: a hopper cart rests at (0, 0, 0) on one rail, "
                      "which claims no cell over it; what it holds is play",
                      c.describe())
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                self.assertEqual(placed.world_bins(),
                                 (placed.world_cell((0, 0, 0)),))

    def test_a_hopper_cart_on_one_rail_under_turf_is_a_bin(self):
        c = bin_circuit(over="turf")
        self.assertEqual(c.bins, ((0, 0, 0),))
        self.assertIn(Part.turf((0, 1, 0)), c.parts)

    def test_a_bin_kept_clear_over_it_claims_nothing(self):
        # Kept clear as access or not, the cell over it is no claim: the
        # circuit is made either way.
        c = bin_circuit(over=None)
        self.assertEqual(c.bins, ((0, 0, 0),))

    def test_a_chest_cart_there_is_still_refused(self):
        for over in ("slab", "turf"):
            with self.subTest(over=over):
                self.refused_in(NBTError,
                                lambda: bin_circuit("chest", over=over),
                                "in (0, 1, 0), over the rail at (0, 0, 0) "
                                "its cart runs on: the cell over every rail "
                                "of a track is kept clear as access")
        self.assertEqual(bin_circuit("chest", over=None).bins, ())

    def test_a_two_rail_track_there_is_still_refused(self):
        for over in ("slab", "turf"):
            with self.subTest(over=over):
                self.refused_in(NBTError,
                                lambda: bin_circuit(rails=2, over=over),
                                "over the rail at (0, 0, 0) its cart runs "
                                "on: the cell over every rail of a track is "
                                "kept clear as access")
        two = bin_circuit(rails=2, over=None)
        self.assertEqual(two.bins, ())
        self.assertEqual(len(two.tracks), 1)

    def test_what_a_bins_cart_holds_is_play(self):
        # Over an enabled hopper, a loaded hopper cart on one rail is a bin
        # being emptied, never a cart standing away from rest.
        held = {0: Stack("minecraft:cooked_chicken", 3)}
        c = bin_circuit(items=held, hopper=True)
        self.assertEqual(c.bins, ((0, 0, 0),))
        # A chest cart loaded over a hopper is refused as before.
        self.refused_in(NBTError, lambda: bin_circuit(
            "chest", items=held, hopper=True, over=None),
            "a loaded cart is not at rest over a hopper")

    def test_through_a_schematic_and_back(self):
        c = bin_circuit()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            schematic = placed.to_schematic(5141)
            for intent in (True, False):
                with self.subTest(frame=placed.frame, intent=intent):
                    read = Circuit.from_schematic(schematic, intent=intent)
                    self.assertEqual(read.bins, ((0, 0, 0),))
                    self.assertEqual(dict(read.volume), {})
                    self.assertEqual(read.layout_digest(),
                                     placed.placed_digest())
        mirrored = c.mirrored()
        self.assertEqual(mirrored.bins, ((0, 0, 0),))

    def test_the_empty_cell_over_a_bin_reads_back_as_clear(self):
        # A bin claims nothing, so by its cells alone a reader keeps the
        # empty cell over its rail as any empty cell, "clear", never as
        # the access a track's claim would make it; with its intent, the
        # kind the circuit gave it.
        c = bin_circuit(over=None)
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            schematic = placed.to_schematic(5141)
            for intent, kind in ((False, "clear"), (True, "access")):
                with self.subTest(frame=placed.frame, intent=intent):
                    read = Circuit.from_schematic(schematic, intent=intent)
                    self.assertEqual(read.bins, ((0, 0, 0),))
                    self.assertEqual(dict(read.volume), {(0, 1, 0): kind})


class BinReadBackTests(MachineSceneCase):
    def test_a_bin_off_a_world_claims_nothing(self):
        c = bin_circuit()
        frame = Frame((8, 70, 8), "east")
        _, save = self.scene()
        save.import_schem(c.turned(frame).to_schematic(5141), frame.origin,
                          anchor="origin")
        read = Circuit.read(save, *c.turned(frame).box(), frame=frame)
        self.assertEqual(read.bins, ((0, 0, 0),))
        self.assertEqual(read.layout_digest(), c.layout_digest())

    def test_the_empty_cell_over_a_bin_off_a_world_is_no_claim(self):
        # A read keeps nothing clear but what tracks and stalls claim, and
        # a bin claims nothing, so the air over its rail is left out.
        c = bin_circuit(over=None)
        frame = Frame((8, 70, 8), "north", mirrored=True)
        _, save = self.scene()
        save.import_schem(c.turned(frame).to_schematic(5141), frame.origin,
                          anchor="origin")
        read = Circuit.read(save, *c.turned(frame).box(), frame=frame)
        self.assertEqual(read.bins, ((0, 0, 0),))
        self.assertEqual(dict(read.volume), {})


class PenTests(Words, unittest.TestCase):
    def test_its_pens(self):
        c = penned()
        self.assertEqual(dict(c.pens), {(0, 1, 0): COW, (0, 2, 0): COW})
        with self.assertRaises(TypeError):
            c.pens[(0, 1, 0)] = SHEEP
        self.assertIn("pens:\n  cow at (0, 1, 0) and (0, 2, 0)",
                      c.describe())
        bare = Circuit(c.parts, name="pen", volume=c.volume)
        self.assertEqual(dict(bare.pens), {})
        self.assertNotIn("pens:", bare.describe())
        self.assertNotEqual(bare, c)
        self.assertEqual(Circuit(c.parts, name="pen", volume=c.volume,
                                 pens={(0, 1, 0): "cow", (0, 2, 0): COW}),
                         c, "a kind is its whole id")

    def test_no_digest_reads_them(self):
        c = penned()
        bare = Circuit(c.parts, name="pen", volume=c.volume)
        for first, second in [(c, bare)] + [(c.turned(frame),
                                             bare.turned(frame))
                                            for frame in FRAMES]:
            self.assertEqual(first.layout_digest(), second.layout_digest())
            self.assertEqual(first.class_digest(), second.class_digest())
            self.assertEqual(first.placed_digest(), second.placed_digest())
            self.assertEqual(first.layout_text(), second.layout_text())
        unit = Tiles(2, (3, 0, 0), tuple(c.blocks) + tuple(c.volume), ())
        tiled = c.tiled(2, (3, 0, 0))
        made = Circuit(tiled.parts, name="pens", volume=tiled.volume,
                       pens=tiled.pens, tiles=unit)
        plain = Circuit(tiled.parts, name="pens", volume=tiled.volume,
                        tiles=unit)
        self.assertEqual(made.tiling_digest(), plain.tiling_digest())

    def test_what_a_pen_is_refused_for(self):
        c = penned()

        def made(pens):
            return lambda: Circuit(c.parts, name="pen", volume=c.volume,
                                   pens=pens)

        self.refused_in(NBTError, made([((0, 1, 0), COW)]),
                        "the pens of circuit 'pen' are a mapping")
        self.refused_in(NBTError, made({(0, 1): COW}), "a pen cell")
        self.refused_in(NBTError, made({(5, 5, 5): COW}),
                        "circuit 'pen' pens 'minecraft:cow' at (5, 5, 5), "
                        "which is neither a cell it puts a block in nor one "
                        "it keeps clear")
        self.refused_in(NBTError, made({(0, 1, 0): 7}),
                        "a pen's kind is an entity type by its id")
        self.refused_in(NBTError, made({(0, 1, 0): "minecraft:cowboy"}),
                        "circuit 'pen' pens 'minecraft:cowboy' at (0, 1, 0)")
        self.refused_in(NBTError, made({(0, 1, 0): "minecraft:player"}),
                        "never saves")
        for kind in (Occupant.minecart("hopper").kind,
                     Occupant.item_frame(on="down").kind):
            with self.subTest(kind=kind):
                self.refused_in(NBTError, made({(0, 1, 0): kind}),
                                "which a part puts in a circuit: a pen holds "
                                "the owner's animals")
        # A pen on a block of the circuit is a pen: a hen in a hopper's
        # bowl.
        self.assertEqual(dict(Circuit(c.parts, name="pen", volume=c.volume,
                                      pens={(0, 0, 0): CHICKEN}).pens),
                         {(0, 0, 0): CHICKEN})

    def test_placed_mirrored_moved_and_pickled(self):
        c = penned()
        for frame in FRAMES:
            placed = c.turned(frame)
            self.assertEqual(placed.world_pens(),
                             {placed.world_cell((0, 1, 0)): COW,
                              placed.world_cell((0, 2, 0)): COW})
        with self.assertRaises(NBTError):
            c.world_pens()
        self.assertEqual(dict(c.moved(2, 1, 0).pens),
                         {(2, 2, 0): COW, (2, 3, 0): COW})
        lone = Circuit(c.parts, name="pen", volume=c.volume,
                       pens={(0, 1, 0): SHEEP}).moved(3)
        self.assertEqual(dict(lone.mirrored().pens), {(-3, 1, 0): SHEEP})
        self.assertEqual(pickle.loads(pickle.dumps(c)), c)
        self.assertEqual(dict(pickle.loads(pickle.dumps(c)).pens),
                         dict(c.pens))
        self.assertEqual(dict(c.relabeled().pens), dict(c.pens))

    def test_joined_and_tiled(self):
        c = penned()
        tiled = c.tiled(3, (3, 0, 0))
        self.assertEqual(dict(tiled.pens),
                         {(a, u, 0): COW for a in (0, 3, 6) for u in (1, 2)})
        other = Circuit(c.parts, name="other", volume=c.volume,
                        pens={(0, 1, 0): SHEEP})
        self.refused_in(NBTError, lambda: c.joined(other),
                        "pens two kinds at (0, 1, 0): minecraft:cow of 'pen' "
                        "and minecraft:sheep of 'other'")
        same = Circuit(c.parts, name="same", volume=c.volume,
                       pens={(0, 1, 0): COW})
        self.assertEqual(dict(c.joined(same).pens), dict(c.pens))

    def test_through_a_schematic_and_back(self):
        c = penned()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            with self.subTest(frame=placed.frame):
                schematic = placed.to_schematic(5141)
                told = schematic.metadata["HeatonVoxel"]["Pens"]
                self.assertEqual(len(told), 2)
                self.assertEqual({str(entry["Kind"]) for entry in told},
                                 {COW})
                read = Circuit.from_schematic(schematic)
                self.assertEqual(sorted(read.pens.values()), [COW, COW])
                self.assertIn("pens", read.provenance.taken)
                if placed.frame is None:
                    self.assertEqual(dict(read.pens), dict(c.pens))
                # Read by its cells alone, no pen comes with it.
                bare = Circuit.from_schematic(schematic, intent=False)
                self.assertEqual(dict(bare.pens), {})

    def test_a_schematic_without_pens_keeps_its_bytes(self):
        c = penned()
        bare = Circuit(c.parts, name="pen", volume=c.volume)
        self.assertNotIn("Pens",
                         bare.to_schematic(5141).metadata["HeatonVoxel"])
        read = Circuit.from_schematic(bare.to_schematic(5141))
        self.assertNotIn("pens", read.provenance.taken)
        import tempfile
        from circuits import SAMPLES
        from tests.test_circuit import SCHEMATIC_BYTES
        with tempfile.TemporaryDirectory() as directory:
            for name, sample in SAMPLES.items():
                with self.subTest(name=name):
                    self.assertEqual(digest_of(sample, directory),
                                     SCHEMATIC_BYTES[name])

    def test_damaged_pens_in_a_schematic_are_refused(self):
        schematic = penned().to_schematic(5141)
        meta = schematic.metadata["HeatonVoxel"]
        told = meta["Pens"]
        told.append(TagCompound({"Pos": TagIntArray(list(told[0]["Pos"])),
                                 "Kind": TagString(COW)}))
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "names a pen at (0, 1, 0) twice")
        del told[-1]
        told[0]["Pos"] = TagIntArray([4, 1, 4])
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "makes no circuit of its cells", "pens")
        meta["Pens"] = TagList([TagCompound({"Pos": TagIntArray([0, 1, 0])})],
                               TAG_COMPOUND)
        self.refused_in(Refused, lambda: Circuit.from_schematic(schematic),
                        "gives pen cell (0, 1, 0) no Kind")


#: Group 14's own three families.
GROUP14 = ("cookers", "pens", "shears")


def committed_families() -> set:
    """The families whose fixtures stand under ``fixtures/machines/``, each
    file named for its family."""
    where = os.path.join(_ROOT, "fixtures", "machines")
    return {name[:-len(".json")] for name in os.listdir(where)
            if name.endswith(".json")}


def shipped_by_group14(verdicts) -> tuple:
    """What a verdict table holds of the families named up to group 14,
    since a later group's own runs add to it: ``(before, own, distinct)``,
    how many verdicts of the families before the group, how many of each of
    its own three, and how many of both by pin, frame and placed digest."""
    # Imported here: the module is the largest of the suite.
    from tests.test_probe_machines import FAMILIES_BEFORE_GROUP14
    named = FAMILIES_BEFORE_GROUP14 | set(GROUP14)
    counted = [(pin, verdict) for pin, found in verdicts.items()
               for verdict in found if verdict.family in named]
    families = [verdict.family for _, verdict in counted]
    return (sum(family not in GROUP14 for family in families),
            {family: families.count(family) for family in GROUP14},
            len({(pin, verdict.facing, verdict.mirrored, verdict.placed)
                 for pin, verdict in counted}))


class CommittedPinTests(unittest.TestCase):
    """Every committed layout recomputed and equal: what the shipped table
    holds -- each verdict's pin, frame and placed digest -- is what the
    committed rules, rigs and self-tests compile to, and every captured
    unit is a capture rule's."""

    #: The families before the group, as the thirteenth left them, and the
    #: group's own 48, 16 each of its three families.
    COUNTED = (1964, {"cookers": 16, "pens": 16, "shears": 16}, 1964 + 48)

    @classmethod
    def setUpClass(cls):
        import probe_machines as pm
        with contextlib.redirect_stdout(io.StringIO()):
            cls.cases = (machine_records.catalog_cases()
                         + pm.rig_cases(family=pm.PARTS)
                         + pm.rig_cases(family="motion")
                         + pm.self_tests())
            cls.captures = pm.capture_cases()

    def test_every_shipped_verdict_is_recomputed(self):
        from heaton_voxel.craft.build.machines import proven
        compiled = {(case.pin, case.facing, case.mirrored, case.placed)
                    for case in self.cases}
        shipped = {(pin, verdict.facing, verdict.mirrored, verdict.placed)
                   for pin, verdicts in proven.VERDICTS.items()
                   for verdict in verdicts}
        self.assertEqual(shipped_by_group14(proven.VERDICTS), self.COUNTED)
        # Every verdict the table holds, a later family's among them.
        self.assertEqual(sorted(shipped - compiled), [])
        self.assertEqual(sorted(set(proven.VERDICTS)
                                - {case.pin for case in self.cases}), [])

    def test_a_later_family_moves_no_count(self):
        """Every family vendored since the group's own, read off the family
        fixtures that stand and never named here, has verdicts in the table,
        and one more of any of them moves no count."""
        from heaton_voxel.craft.build.machines import proven
        from tests.test_probe_machines import FAMILIES_BEFORE_GROUP14
        later = committed_families() - FAMILIES_BEFORE_GROUP14 - set(GROUP14)
        self.assertGreaterEqual(len(later), 4, "groups 15's and 16's four "
                                               "stand, and any since")
        shipped: dict = {}
        for verdicts in proven.VERDICTS.values():
            for verdict in verdicts:
                shipped.setdefault(verdict.family, verdict)
        some = next(iter(proven.VERDICTS.values()))[0]
        for family in sorted(later):
            with self.subTest(family=family):
                self.assertIn(family, shipped)
                more = shipped[family]._replace(placed="f" * 64)
                self.assertEqual(shipped_by_group14(
                    {**proven.VERDICTS, "f" * 64: (more,)}), self.COUNTED)
        # One more of a family it counts moves it.
        more = some._replace(family="pens", placed="f" * 64)
        self.assertNotEqual(shipped_by_group14(
            {**proven.VERDICTS, "f" * 64: (more,)}), self.COUNTED)

    def test_every_captured_unit_is_recomputed(self):
        from heaton_voxel.craft.build.machines import captured
        self.assertEqual(sorted(set(captured.UNITS)
                                - {case.pin for case in self.captures}), [])


if __name__ == "__main__":
    unittest.main()
