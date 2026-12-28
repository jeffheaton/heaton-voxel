"""Group 15's segment S2: ``Part.hive``, ``Part.sapling``, grown blocks pushed.

``Part.hive(at, front=)`` is ``minecraft:beehive`` at ``honey_level`` 0
holding the empty hive's block entity: ``Part.block`` sends a beehive to it
and refuses a bee nest, its class's other block, and the writer leaves a
hive the owner's bees live in byte for byte. ``Part.sapling(at,
tree="birch")`` is a sapling of ``parts.SAPLINGS`` and stands to its tree as
a crop does to its plant: its cell grows the sapling at any stage and the
log without being told, found empty it is at rest, said ``cut:`` and
planted again, and holding the log it is grown and left. It declares no
light.

Then the motion check: a block an extension pushes that is none of the
machine's is a fault, but for one its rule lets grow where it stands, a
trunk beside a ram, the very cells a pop is let in. A stone in the trunk's
place is still a fault, a declared stroke is still held to its moves, and
every catalog sample up to group 14 is judged as it was.

The play table is patched where a hive's level has moved, since no run has
played one yet. Nothing here starts the game: the two parts meet it in
``HoneyStation`` and ``TreeFarm`` (``SLICE_MET`` in
``tests/test_motion_rigs.py``).
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of  # noqa: E402
from heaton_voxel.craft.block_registry import (BLOCK_IDS,  # noqa: E402
                                               properties_of)
from heaton_voxel.craft.build.machines import (catalog, parts,  # noqa: E402
                                               standing, stock)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit, Stroke)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    PART_KINDS, SAPLINGS, Part, _inferred)
from heaton_voxel.craft.contents import Contents  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import (NBTError, TagIntArray, TagList)  # noqa: E402
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from tests import machine_scene  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402
from tests.test_machine import WriterCase, switch_verdicts  # noqa: E402

AT = (0, 1, 0)
HIVE = "minecraft:beehive"
NEST = "minecraft:bee_nest"
SAPLING = "minecraft:birch_sapling"
LOG = "minecraft:birch_log"
LEAVES = "minecraft:birch_leaves"
DIRT = "minecraft:coarse_dirt"
STEM = "minecraft:crimson_stem"
STONE = "minecraft:stone"
OBSIDIAN = "minecraft:obsidian"
EMPTY = Contents.empty(HIVE)

SIDES = ("north", "south", "east", "west")

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))

#: What ``motion_check`` says of every catalog sample and twin up to group
#: 14, placed alone: the sha256 of its faults, its entries not judged, its
#: poses and what it sweeps, taken before a grown block could be pushed.
MOTION_SAID = (
    "90a28c4114bd17d930a590ef48f8e32e3485e9de8849cc1a2316d8298a2a2b06")


def apiary() -> Circuit:
    """A hive on stone, its door kept clear, beside a sapling."""
    return Circuit([Part.block((0, 0, 0), STONE),
                    Part.hive((0, 1, 0), front="south"),
                    Part.block((2, 0, 0), DIRT), Part.sapling((2, 1, 0))],
                   name="apiary", volume={(0, 1, 1): "clear"})


def grove(*, strokes=()) -> Circuit:
    """A tree farm's bank three rows high: a sapling on its soil with a
    plain piston beside it, a ram on a sticky piston beside each of the two
    cells its trunk grows into, and a rack two deep behind the trunk with
    an end wall. The trunk's cells and the rack grow the log, the trunk's
    its leaves as well. Its pistons declare no stroke but those given."""
    made = [Part.block((0, -1, 0), DIRT), Part.sapling((0, 0, 0)),
            Part.piston((1, 0, 0), pushing="west"),
            Part.block((-3, 0, 0), OBSIDIAN)]
    volume, grows = {}, {}
    for k in (1, 2):
        made += [Part.block((1, k, 0), STEM),
                 Part.piston((2, k, 0), pushing="west", sticky=True),
                 Part.block((-3, k, 0), OBSIDIAN)]
        volume[(0, k, 0)] = "sweep"
        grows[(0, k, 0)] = (LOG, LEAVES)
    for k in (0, 1, 2):
        for a in (-1, -2):
            volume[(a, k, 0)] = "sweep"
            grows[(a, k, 0)] = (LOG,)
    return Circuit(made, name="grove", volume=volume, grows=grows,
                   strokes=strokes)


def bees() -> dict:
    """What a hive one bee lives in stores: test input, in the shape
    ``BeehiveBlockEntity`` writes."""
    return {"bees": TagList([parse_snbt(
        "{entity_data:{Age:0,HasNectar:1b,id:\"%s\"},"
        "min_ticks_in_hive:2400,ticks_in_hive:7}" % stock.BEE)]),
        "flower_pos": TagIntArray([30, 64, 31])}


class Words:
    def refused(self, kind, make, *words):
        with self.assertRaises(kind) as caught:
            make()
        for said in words:
            self.assertIn(said, str(caught.exception))
        return caught.exception


class HivePartTests(Words, unittest.TestCase):
    def test_it_writes_an_empty_hive_at_level_0(self):
        for front in SIDES:
            with self.subTest(front=front):
                part = Part.hive(AT, front=front)
                state = part.cells[AT]
                self.assertEqual(part.kind, "hive")
                self.assertEqual(str(state),
                                 f"{HIVE}[facing={front},honey_level=0]")
                self.assertIs(state.canonical(), state)
                self.assertEqual(part.contents, EMPTY)
                self.assertFalse(part.contents.raw)
                self.assertIsNone(part.occupant)
                self.assertEqual(dict(part.intent), {"front": front})
                self.assertEqual(repr(part),
                                 f"Part.hive((0, 1, 0), front={front!r})")
                self.assertEqual(part.describe(), f"beehive at (0, 1, 0) "
                                                  f"front {front}, empty")
                self.assertIs(copy.copy(part), part)
                self.assertEqual(pickle.loads(pickle.dumps(part)), part)

    def test_what_it_takes(self):
        self.refused(TypeError, lambda: Part.hive(AT),
                     "Part.hive needs front=, the side its bees fly in and "
                     "out by")
        for front in ("up", "down", None, 3):
            with self.subTest(front=front):
                self.refused(NBTError, lambda: Part.hive(AT, front=front),
                             "Part.hive's front is one of north, south, "
                             "east, west")
        self.refused(TypeError, lambda: Part.hive(AT, front="south",
                                                  honey_level=5),
                     "Part.hive takes no honey_level=", "laid at level 0")
        self.refused(TypeError, lambda: Part.hive(AT, front="south",
                                                  facing="south"),
                     "Part.hive takes front=", "and no facing=")
        self.refused(TypeError, lambda: Part.hive(AT, front="south",
                                                  bees=3),
                     "Part.hive's arguments are front=")

    def test_part_block_sends_a_hive_here_and_refuses_a_nest(self):
        # The class is the two of them, and no third.
        self.assertEqual({name for name in BLOCK_IDS
                          if classes_of(name)[:1] == ("BeehiveBlock",)},
                         {HIVE, NEST})
        for level in range(6):
            with self.subTest(level=level):
                said = self.refused(NBTError, lambda: Part.block(
                    AT, f"{HIVE}[honey_level={level}]"))
                self.assertTrue(str(said).endswith("use Part.hive"),
                                str(said))
                said = self.refused(NBTError, lambda: Part.block(
                    AT, f"{NEST}[honey_level={level}]"),
                    "no part writes a bee nest", "Part.hive")
                self.assertNotIn("use Part.hive", str(said))

    def test_read_back(self):
        for front in SIDES:
            state = f"{HIVE}[facing={front},honey_level=0]"
            self.assertEqual(_inferred(AT, state, contents=EMPTY),
                             Part.hive(AT, front=front))
        # With bees in it, it is the hive the rule laid.
        tag = EMPTY.nbt(machine_scene.NEWEST)
        tag.update(bees())
        lived_in = Contents.read(tag, machine_scene.NEWEST)
        self.assertEqual(_inferred(AT, f"{HIVE}[facing=west]",
                                   contents=lived_in),
                         Part.hive(AT, front="west"))
        # Honey in it is play, and a circuit is read at rest.
        self.refused(NBTError, lambda: _inferred(
            AT, f"{HIVE}[honey_level=3]", contents=EMPTY),
            "a hive at honey_level 3", "which is play")
        self.refused(NBTError, lambda: _inferred(AT, NEST, contents=EMPTY),
                     "which is no part: no part writes a bee nest")
        self.refused(NBTError, lambda: _inferred(AT, HIVE),
                     "nothing was read with it")


class SaplingPartTests(Words, unittest.TestCase):
    def test_the_table(self):
        self.assertEqual(list(SAPLINGS), ["birch"])
        birch = SAPLINGS["birch"]
        self.assertEqual((birch.sapling, birch.log, birch.leaves, birch.soil,
                          birch.trunk), (SAPLING, LOG, LEAVES, DIRT, (5, 7)))
        for block in (SAPLING, LOG, LEAVES, DIRT):
            self.assertIn(block, BLOCK_IDS)
        self.assertEqual(properties_of(SAPLING), {"stage": ("0", "1")})
        self.assertIn("SAPLINGS", parts.__all__)
        with self.assertRaises(TypeError):
            SAPLINGS["oak"] = birch

    def test_it_writes_a_sapling_at_stage_0(self):
        part = Part.sapling(AT)
        state = part.cells[AT]
        self.assertEqual((part.kind, str(state)),
                         ("sapling", f"{SAPLING}[stage=0]"))
        self.assertIs(state.canonical(), state)
        self.assertEqual(dict(part.intent), {"tree": "birch"})
        self.assertIsNone(part.contents)
        self.assertIsNone(part.occupant)
        self.assertEqual(part, Part.sapling(AT, tree="birch"))
        self.assertEqual(repr(part), "Part.sapling((0, 1, 0))")
        self.assertEqual(part.describe(), "birch sapling at (0, 1, 0)")
        self.assertIs(copy.copy(part), part)
        self.assertEqual(pickle.loads(pickle.dumps(part)), part)

    def test_what_it_takes(self):
        for tree in ("oak", SAPLING, "Birch", None, 1, ["birch"]):
            with self.subTest(tree=tree):
                self.refused(NBTError, lambda: Part.sapling(AT, tree=tree),
                             f"Part.sapling's tree is one of birch -- a tree "
                             f"a machine here fells -- not {tree!r}")
        self.refused(TypeError, lambda: Part.sapling(AT, stage=1),
                     "Part.sapling takes tree=", "and no stage=")
        self.refused(TypeError, lambda: Part.sapling(AT, facing="north"),
                     "has no side to aim")

    def test_part_block_refuses_a_birch_sapling_and_no_other(self):
        for stage in (0, 1):
            said = self.refused(NBTError, lambda: Part.block(
                AT, f"{SAPLING}[stage={stage}]"))
            self.assertTrue(str(said).endswith("use Part.sapling"), str(said))
        plain = [name for name in BLOCK_IDS
                 if "SaplingBlock" in classes_of(name) and name != SAPLING]
        self.assertIn("minecraft:oak_sapling", plain)
        for name in plain:
            with self.subTest(name=name):
                self.assertEqual(Part.block(AT, name).kind, "block")
                self.assertEqual(_inferred(AT, name).kind, "block")

    def test_read_back(self):
        self.assertEqual(_inferred(AT, SAPLING), Part.sapling(AT))
        # No part writes the next stage, so it is kept as found, never a
        # plain block and never forced to stage 0.
        found = _inferred(AT, f"{SAPLING}[stage=1]")
        self.assertEqual((found.kind, str(found.cells[AT])),
                         ("found", f"{SAPLING}[stage=1]"))


class CircuitTests(Words, unittest.TestCase):
    """What a circuit holds of the two."""

    def test_the_two_kinds_are_appended(self):
        self.assertEqual(PART_KINDS[-4:-2], ("hive", "sapling"))
        self.assertEqual(PART_KINDS[-2:], ("bed", "portal"),
                         "group 17's two, after them")

    def test_a_saplings_cell_grows_the_sapling_and_the_log(self):
        c = apiary()
        self.assertEqual(dict(c.grows), {(2, 1, 0): (LOG, SAPLING)})
        again = Circuit(c.parts, name=c.name, volume=c.volume,
                        grows={(2, 1, 0): (SAPLING, LOG)})
        self.assertEqual(again, c, "naming both there is naming what grows")
        placed = c.at(8, 64, 8)
        self.assertEqual(placed.world_grows(), {(10, 66, 8): (LOG, SAPLING)})
        for named in ((SAPLING,), (LOG,), (LOG, SAPLING, LEAVES), (STONE,)):
            with self.subTest(named=named):
                self.refused(NBTError, lambda: Circuit(
                    c.parts, name="x", volume=c.volume,
                    grows={(2, 1, 0): named}),
                    f"names {', '.join(sorted(named))} among the blocks that "
                    f"grow at (2, 1, 0), which holds {SAPLING}: a sapling's "
                    f"cell grows the sapling and its tree's log, {LOG}, and "
                    f"nothing else, and the circuit names both there itself")

    def test_neither_needs_anything_of_its_site(self):
        # A sapling survives in the dark: a light need is a farmland crop's.
        self.assertEqual(apiary().needs, ())

    def test_the_words(self):
        said = apiary().describe()
        self.assertIn("1 beehive, 1 sapling", said)
        self.assertIn("  beehive at (0, 1, 0) front south, empty", said)
        self.assertIn("  birch sapling at (2, 1, 0)", said)
        self.refused(NBTError, lambda: Circuit(
            [Part.sapling(AT), Part.block(AT, STONE)], name="x"),
            "puts two things in (0, 1, 0)")

    def test_a_stroke_cuts_a_sapling_and_never_moves_one(self):
        made = [Part.block((0, 0, 0), DIRT), Part.sapling((0, 1, 0)),
                Part.piston((1, 1, 0), pushing="west")]
        c = Circuit(made, name="x", strokes=[Stroke("cut", (1, 1, 0))])
        self.assertEqual(c.cuts("cut"), ((0, 1, 0),))
        placed = c.at(8, 64, 8)
        check = standing.motion_check(placed)
        self.assertEqual((check.faults, check.unjudged), ((), ()))
        for state, pose in (("minecraft:air", ("rest", None)),
                            (f"{SAPLING}[stage=1]", ("rest", None)),
                            (LOG, ("rest", None)),
                            (LEAVES, ("neither", (8, 66, 8)))):
            with self.subTest(state=state):
                view = PlanView.of({**placed.world_cells(),
                                    (8, 66, 8): state})
                self.assertEqual(standing.stroke_poses(placed, view),
                                 {"cut": pose})
        self.refused(NBTError, lambda: Circuit(
            made, name="x", volume={(-1, 1, 0): "sweep"},
            strokes=[Stroke("cut", (1, 1, 0), ((0, 1, 0),))]),
            f"which holds {SAPLING}[stage=0], a sapling: a stroke cuts a "
            f"sapling and never moves one, so leave it out of the moves")

    def test_turned_mirrored_moved_and_pickled(self):
        c = apiary()
        for made in (c.mirrored().mirrored(), c.moved(3, 1, 2),
                     pickle.loads(pickle.dumps(c))):
            self.assertEqual(made.layout_digest(), c.layout_digest())
            self.assertEqual(sorted(part.kind for part in made.parts),
                             sorted(part.kind for part in c.parts))
        flipped = Circuit([Part.hive(AT, front="east")], name="x").mirrored()
        self.assertEqual(flipped.parts, (Part.hive(AT, front="west"),))
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                cell = placed.world_cell((0, 1, 0))
                self.assertEqual(str(placed.world_cells()[cell]),
                                 f"{HIVE}[facing={frame.heading('south')},"
                                 f"honey_level=0]")
                self.assertEqual(placed.world_block_entities(), {cell: EMPTY})

    def test_through_a_schematic_and_back(self):
        c = apiary()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            schematic = placed.to_schematic(machine_scene.NEWEST)
            for intent in (True, False):
                with self.subTest(frame=placed.frame, intent=intent):
                    read = Circuit.from_schematic(schematic, intent=intent)
                    self.assertEqual(sorted(part.kind for part in read.parts),
                                     ["block", "block", "hive", "sapling"])
                    self.assertEqual(read.layout_digest(),
                                     placed.placed_digest())
                    # No growth travels in a schematic: a sapling's is its
                    # part's own.
                    self.assertEqual(list(read.grows.values()),
                                     [(LOG, SAPLING)])
            if placed.frame is None:
                self.assertEqual(Circuit.from_schematic(schematic), c)


class ReadBackTests(Words, MachineSceneCase):
    """Off a world."""

    def laid(self, frame):
        placed = apiary().turned(frame)
        _, save = self.scene()
        save.import_schem(placed.to_schematic(machine_scene.NEWEST),
                          frame.origin, anchor="origin")
        return save, placed

    def test_both_read_back_as_their_parts(self):
        frame = Frame((8, 70, 8), "west", mirrored=True)
        save, placed = self.laid(frame)
        read = Circuit.read(save, *placed.box(), frame=frame)
        self.assertIn(Part.hive((0, 1, 0), front="south"), read.parts)
        self.assertIn(Part.sapling((2, 1, 0)), read.parts)
        self.assertEqual(read.layout_digest(), apiary().layout_digest())
        # And with the owner's bees in the hive.
        hive_of(save, placed.world_cell((0, 1, 0))).update(bees())
        read = Circuit.read(save, *placed.box(), frame=frame)
        self.assertEqual(read.layout_digest(), apiary().layout_digest())

    def test_a_nest_or_a_hive_with_honey_is_refused(self):
        frame = Frame((8, 70, 8), "south")
        save, placed = self.laid(frame)
        cell = placed.world_cell((0, 1, 0))
        for block, words in (
                (f"{HIVE}[facing=south,honey_level=4]",
                 "a hive at honey_level 4"),
                (f"{NEST}[facing=south]", "no part writes a bee nest")):
            with self.subTest(block=block):
                swap(save, cell, block)
                self.refused(Refused, lambda: Circuit.read(
                    save, *placed.box(), frame=frame), str(cell), words)


def hive_of(save, cell):
    """The block entity stored at ``cell``, as its chunk stores it, the
    chunk kept loaded so a change made to it is the world's."""
    x, y, z = cell
    (tag,) = [tag for tag
              in save.dimension().chunk(x >> 4, z >> 4).data["block_entities"]
              if (tag["x"], tag["y"], tag["z"]) == cell]
    return tag


def swap(save, cell, block) -> None:
    """``block`` in ``cell`` as the game changes a state there: the block
    entity kept as it is."""
    x, _, z = cell
    chunk = save.dimension().chunk(x >> 4, z >> 4)
    kept = to_snbt(hive_of(save, cell))
    save.set_block(*cell, block)
    tiles = chunk.data["block_entities"]
    if not any((tag["x"], tag["y"], tag["z"]) == cell for tag in tiles):
        tiles.append(parse_snbt(kept))


class MotionTests(unittest.TestCase):
    """What grew is no stranger to the motion check."""

    BASE = (8, 65, 8)

    def over(self, circuit, **laid):
        """``circuit`` at its place with ``laid``, ``{local cell: block}``,
        over it: what the motion check says."""
        placed = circuit.at(8, 64, 8)
        cells = dict(placed.world_cells())
        for cell, block in laid["laid"].items():
            cells[placed.world_cell(cell)] = block
        return placed, standing.motion_check(placed, overlay=cells)

    TRUNK = {(0, k, 0): LOG for k in range(3)}

    def test_a_trunk_over_an_empty_rack_is_no_fault(self):
        for rack in ((), ((-1, 0, 0),), ((-1, 0, 0), (-1, 1, 0)),
                     tuple((-1, k, 0) for k in range(3))):
            with self.subTest(rack=rack):
                placed, check = self.over(grove(), laid={
                    **self.TRUNK, **{cell: LOG for cell in rack}})
                self.assertEqual(check.faults, ())
                self.assertEqual(check.judged, ("motion",))
                # Every ram pushes the trunk on, and its own cell is swept.
                self.assertIn(placed.world_cell((-1, 2, 0)), check.swept)
        # At rest, and with the rack full, which holds every piston back.
        full = {(a, k, 0): LOG for a in (-1, -2) for k in range(3)}
        for laid in ({}, {**self.TRUNK, **full}):
            _, check = self.over(grove(), laid=laid)
            self.assertEqual(check.faults, ())

    def test_leaves_in_a_rams_way_are_popped_as_before(self):
        _, check = self.over(grove(), laid={(0, 1, 0): LEAVES,
                                            (0, 2, 0): LEAVES})
        self.assertEqual(check.faults, ())

    def test_a_stone_in_the_trunks_place_is_still_one(self):
        placed, check = self.over(grove(), laid={(0, 1, 0): STONE,
                                                 (0, 2, 0): LOG})
        self.assertEqual(check.faults, (
            f"the piston at {placed.world_cell((2, 1, 0))} would move "
            f"{STONE} at {placed.world_cell((0, 1, 0))}, which is not the "
            f"machine's",))
        # So is the grown block where the rule lets none grow, or another
        # block than the one it names there.
        for cell, block in (((-1, 1, 0), LEAVES.replace("birch", "oak")),
                            ((-1, 1, 0), "minecraft:oak_log")):
            _, check = self.over(grove(), laid={**self.TRUNK, cell: block})
            self.assertEqual(len(check.faults), 1, check.faults)

    def test_a_declared_stroke_is_still_held_to_its_moves(self):
        circuit = grove(strokes=[Stroke("ram", (2, 1, 0), ((1, 1, 0),))])
        _, check = self.over(circuit, laid={})
        self.assertEqual(check.faults, ())
        placed, check = self.over(circuit, laid={(0, 1, 0): LOG})
        ram, trunk = (placed.world_cell(cell)
                      for cell in ((1, 1, 0), (0, 1, 0)))
        self.assertEqual(check.faults, (
            f"stroke 'ram' would move 2 blocks -- {trunk}, {ram} -- where "
            f"its rule declares {ram}",))

    def test_every_sample_up_to_group_14_is_judged_as_it_was(self):
        """Over the empty space a rule's own test asks it in, where nothing
        has grown."""
        from tests.test_group14_parts import GROUP14
        from tests.test_probe_machines import FAMILIES_BEFORE_GROUP14
        named = FAMILIES_BEFORE_GROUP14 | set(GROUP14)
        said = []
        for entry in catalog.RULES:
            if entry.family not in named:
                continue
            for index, rule in enumerate(catalog.samples(entry)):
                for which in ("circuit", "twin"):
                    placed = getattr(rule, which)().at(8, 70, 8)
                    check = standing.motion_check(placed)
                    said.append([entry.rule, index, which, check.faults,
                                 check.unjudged, check.poses,
                                 sorted(check.swept)])
        self.assertEqual(len(said), 246)
        self.assertEqual(hashlib.sha256(json.dumps(said).encode(
            "utf-8")).hexdigest(), MOTION_SAID,
            "the motion check says something else of a sample")


class HiveWriterTests(WriterCase):
    """The writer over a hive its bees live in. No rest rule judges a
    beehive, so a circuit holding one is written under a verdict of the
    game's, made for it here."""

    AT = (20, machine_scene.FLOOR, 20)

    def written(self):
        circuit = apiary()
        self.verdicts.update(switch_verdicts(circuit,
                                             frames=(("south", False),)))
        directory, save, b = self.session()
        placed = circuit.at(*self.AT)
        result = b.machine(placed, walk=False)
        self.assertEqual((result.proof.level, result.written,
                          result.block_entities), ("run", 4, 1))
        return save, b, placed, placed.world_cell((0, 1, 0))

    def test_no_static_check_judges_a_hive(self):
        directory, save, b = self.session()
        self.assertRefused(b, directory, save, lambda: b.machine(
            apiary().at(*self.AT), proof="static", walk=False),
            "not judged, and the game has not run this layout",
            f"{HIVE}[facing=south,honey_level=0]: no rest rule for a "
            f"beehive")

    def test_it_is_written_empty(self):
        save, b, placed, cell = self.written()
        self.assertEqual(str(save.get_block(*cell)),
                         f"{HIVE}[facing=south,honey_level=0]")
        tag = hive_of(save, cell)
        self.assertEqual(Contents.read(tag, machine_scene.NEWEST), EMPTY)
        self.assertEqual(len(tag["bees"]), 0)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))

    def test_a_hive_with_bees_is_left_byte_for_byte(self):
        """At level 0, and at 3 and 5 where the play table names the level,
        as it does once the game has run a station."""
        for level in (0, 3, 5):
            with self.subTest(level=level):
                self.played.clear()
                if level:
                    self.played[HIVE] = frozenset({"honey_level"})
                save, b, placed, cell = self.written()
                block = f"{HIVE}[facing=south,honey_level={level}]"
                swap(save, cell, block)
                hive_of(save, cell).update(bees())
                before = to_snbt(hive_of(save, cell))
                self.assertIn(stock.BEE, before)
                self.assertEqual(placed.verify(save), [])
                # A later session's, since the one that wrote it holds
                # what it wrote as written.
                session = Builder(save)
                again = session.machine(placed, walk=False, dig=True)
                self.assertEqual((again.written, again.already, again.kept,
                                  again.unread, again.block_entities),
                                 (0, 4, 0, 0, 0))
                report = session.finish(strict=True)
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest), ([], []))
                self.assertEqual(to_snbt(hive_of(save, cell)), before)
                self.assertEqual(str(save.get_block(*cell)), block)


class SaplingWriterTests(WriterCase):
    """The writer over a tree farm's bank, its tree grown and felled. Its
    pistons declare no stroke, so it is written under a verdict made for
    it."""

    AT = (20, machine_scene.FLOOR + 1, 20)

    def written(self):
        circuit = grove()
        self.verdicts.update(switch_verdicts(circuit,
                                             frames=(("south", False),)))
        directory, save, b = self.session()
        placed = circuit.at(*self.AT)
        result = b.machine(placed, walk=False)
        self.assertEqual((result.proof.level, result.grown), ("run", 0))
        self.assertEqual(placed.verify(save, at_rest=True), [])
        return save, b, placed

    def left(self, save, b, placed, grown):
        """Every cell of ``grown`` (``{local cell: block}``) set in the
        world: ``finish()`` faults nothing and says each grown, and the
        machine written over itself with ``dig=True`` leaves each and
        counts it."""
        stands = {}
        for cell, block in grown.items():
            at = placed.world_cell(cell)
            save.set_block(*at, block)
            stands[at] = str(save.get_block(*at))
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_not_at_rest, [
            f"machine 'grove': not at rest: grown: {at} holds {block}"
            for at, block in sorted(stands.items())])
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(sorted(placed.verify(save, at_rest=True)), sorted(
            f"grown: {at} holds {block}, which its rule lets grow there"
            for at, block in stands.items()))
        again = Builder(save).machine(placed, walk=False, dig=True)
        self.assertEqual((again.written, again.grown, again.removed),
                         (0, len(grown), {}))
        for at, block in stands.items():
            self.assertEqual(str(save.get_block(*at)), block)

    def test_a_standing_tree_is_left_with_dig(self):
        """The trunk and its leaves over an empty rack, over one part full,
        and over a full one: what the world holds is what ``dig=True``
        takes, and none of it is taken."""
        trunk = {(0, k, 0): f"{LOG}[axis=y]" for k in range(3)}
        rack = [(a, k, 0) for a in (-2, -1) for k in range(3)]
        for stored in ((), rack[:2], rack):
            with self.subTest(stored=len(stored)):
                save, b, placed = self.written()
                self.left(save, b, placed, {
                    **trunk, **{cell: LOG for cell in stored}})
        save, b, placed = self.written()
        self.left(save, b, placed, {
            (0, 0, 0): LOG, (0, 1, 0): LOG,
            (0, 2, 0): f"{LEAVES}[distance=1]"})

    def test_a_sapling_at_its_next_stage_is_left(self):
        save, b, placed = self.written()
        self.left(save, b, placed, {(0, 0, 0): f"{SAPLING}[stage=1]"})

    def test_a_felled_cell_is_at_rest_and_planted_again(self):
        save, b, placed = self.written()
        cell = placed.world_cell((0, 0, 0))
        save.set_block(*cell, "minecraft:air")
        said = f"cut: {cell} is empty, where its rule plants {SAPLING}"
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], [f"machine 'grove': not at rest: {said}"]))
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [said])
        self.assertEqual([line for line in placed.verify(save, motion=True)
                          if not line.startswith("not judged: ")], [])
        again = Builder(save).machine(placed, walk=False)
        self.assertEqual((again.written, again.grown), (1, 0))
        self.assertEqual(str(save.get_block(*cell)), f"{SAPLING}[stage=0]")
        self.assertEqual(placed.verify(save, at_rest=True), [])

    def test_a_stranger_in_the_trunks_place_is_refused(self):
        save, b, placed = self.written()
        cell = placed.world_cell((0, 1, 0))
        save.set_block(*cell, "minecraft:oak_planks")
        with self.assertRaises(Refused) as caught:
            Builder(save).machine(placed, walk=False, dig=True)
        self.assertIn(f"{cell} holds minecraft:oak_planks",
                      str(caught.exception))
        self.assertTrue([fault for fault in b.finish().machines
                         if f"{cell} holds minecraft:oak_planks" in fault])


if __name__ == "__main__":
    unittest.main()
