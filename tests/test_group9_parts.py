"""Group 9's groundwork G1: ``Part.crop``, and a stroke that cuts it.

A crop (``parts.CROPS``: nether wart, and tranche C's wheat, carrots,
potatoes and beetroots) is the one part a machine's own work takes away.
Held here: the part itself -- every plant at every age, the state it writes
complete and canonical, its refusals, its read-back by block id with the
torchflower crop and the pitcher crop never read as one; what a circuit
holds of it -- its cell's growth named without being told, a stroke's arm
let into its cell (``Circuit.cuts``), a caller's other growth there and a
stroke over any other part refused as before; the motion check, which holds
a cutting stroke's return to the rest with the cut cell empty and faults
everything else as before; ``stroke_poses`` and ``verify``, which read the
empty cell and the plant at any age as at rest; and the writer in a stone
scene, its words pinned as they come out: a young wart already standing by
play, a young wheat counted grown, an empty cell planted. ``stock.WART``
beside them. Nothing here starts the game: a crop meets it in
``PistonHarvester`` (``SLICE_MET`` in ``tests/test_motion_rigs.py``).
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from tests.machine_scene import MachineSceneCase  # noqa: E402
except ImportError:  # run from tests/ as a script
    from machine_scene import MachineSceneCase  # noqa: E402

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import Builder  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of  # noqa: E402
from heaton_voxel.craft.block_registry import (BLOCK_IDS,  # noqa: E402
                                               properties_of)
from heaton_voxel.craft.build.machines import standing, stock  # noqa: E402
from heaton_voxel.craft.build.machines import parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    HAND, Circuit, Net, Port, Stroke)
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    CROPS, PART_KINDS, Part, _inferred)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402

AT = (0, 1, 0)
WART = "minecraft:nether_wart"
WHEAT = "minecraft:wheat"
SOUL_SAND = "minecraft:soul_sand"
FARMLAND = "minecraft:farmland"
STONE = "minecraft:stone"

#: The table, written out here: each crop's last age and its soil.
TABLE = {WART: (3, SOUL_SAND), WHEAT: (7, FARMLAND),
         "minecraft:carrots": (7, FARMLAND),
         "minecraft:potatoes": (7, FARMLAND),
         "minecraft:beetroots": (3, FARMLAND)}

#: The two blocks a crop's class is shared with or close to that are no
#: crop of the table: ``CropBlock`` is the torchflower crop's class too,
#: and the pitcher crop is a double plant.
NOT_CROPS = ("minecraft:torchflower_crop", "minecraft:pitcher_crop")


def row(n: int = 1, *, age=None, returns: bool = True, grows=None,
        plant: str = WART, soil: str = SOUL_SAND) -> Circuit:
    """A row of ``n`` crops, each on its soil, a plain piston east of each
    pushing west into it -- a stroke that cuts it -- and a clear cell west
    of each for the arm's reach past it."""
    made = []
    for k in range(n):
        made += [Part.block((0, 0, k), soil), Part.crop((0, 1, k), plant, age=age),
                 Part.block((1, 0, k), STONE),
                 Part.piston((1, 1, k), pushing="west")]
    return Circuit(made, name="row", volume={(-1, 1, k): "clear"
                                             for k in range(n)},
                   grows=grows,
                   strokes=[Stroke(f"cut{k}", (1, 1, k), (), returns)
                            for k in range(n)])


def levered() -> Circuit:
    """One wart on soul sand cut by a piston a floor lever beside it
    powers, the lever's net reaching the piston: what the writer takes at
    ``proof="static"``."""
    made = [Part.lever((2, 0, 0), on="down"), Part.block((2, -1, 0), STONE),
            Part.block((0, -1, 0), SOUL_SAND), Part.crop((0, 0, 0), WART),
            Part.piston((1, 0, 0), pushing="west")]
    return Circuit(made, name="row", volume={(-1, 0, 0): "clear"},
                   ports=[Port("cut", (2, 0, 0), "up", HAND, walked=False)],
                   nets=[Net("cut", ((2, 0, 0),), ((1, 0, 0),))],
                   strokes=[Stroke("cut0", (1, 0, 0))])


def field() -> Circuit:
    """One ripe wheat on farmland, cut by nothing: a crop PLAYED does not
    name."""
    return Circuit([Part.block((0, -1, 0), FARMLAND),
                    Part.crop((0, 0, 0), WHEAT)], name="field")


class CropPartTests(unittest.TestCase):
    """The part: every plant at every age, its state, its intent and its
    words, its refusals, and its read-back by block id."""

    def test_the_table(self):
        self.assertEqual({plant: (crop.ripe, crop.soil)
                          for plant, crop in CROPS.items()}, TABLE)
        for plant, (ripe, soil) in TABLE.items():
            ages = properties_of(plant)["age"]
            self.assertEqual(ages, tuple(str(k) for k in range(ripe + 1)),
                             plant)
            self.assertIn(soil, BLOCK_IDS)
        self.assertIn("CROPS", parts.__all__)
        for name in NOT_CROPS:
            self.assertNotIn(name, CROPS)
        # CropBlock is no test of a crop: the torchflower crop has it.
        self.assertIn("CropBlock", classes_of(NOT_CROPS[0]))
        self.assertNotIn("CropBlock", classes_of(WART))

    def test_every_plant_at_every_age(self):
        for plant, (ripe, _) in TABLE.items():
            for age in range(ripe + 1):
                with self.subTest(plant=plant, age=age):
                    part = Part.crop(AT, plant, age=age)
                    self.assertEqual(part.kind, "crop")
                    self.assertEqual(part.at, AT)
                    state = part.cells[AT]
                    self.assertEqual(str(state), f"{plant}[age={age}]")
                    self.assertIs(state.canonical(), state)
                    self.assertEqual(dict(part.intent),
                                     {"plant": plant, "age": age})
                    self.assertIsNone(part.contents)
                    self.assertIsNone(part.occupant)
                    self.assertFalse(part.casing)
                    self.assertIsNone(part.role)
            with self.subTest(plant=plant, age=None):
                self.assertEqual(Part.crop(AT, plant),
                                 Part.crop(AT, plant, age=ripe),
                                 "ripe is the last age")
                self.assertEqual(Part.crop(AT, plant.partition(":")[2]),
                                 Part.crop(AT, plant),
                                 "a bare name and its id are one part")

    def test_the_canonical_state_and_the_words(self):
        ripe = Part.crop(AT, "nether_wart")
        self.assertEqual(str(ripe.cells[AT]), "minecraft:nether_wart[age=3]")
        self.assertEqual(repr(ripe), "Part.crop((0, 1, 0), "
                                     "'minecraft:nether_wart')")
        self.assertEqual(ripe.describe(), "ripe nether wart at (0, 1, 0)")
        young = Part.crop(AT, WART, age=1)
        self.assertEqual(repr(young), "Part.crop((0, 1, 0), "
                                      "'minecraft:nether_wart', age=1)")
        self.assertEqual(young.describe(),
                         "nether wart at (0, 1, 0), age 1 of 3")
        self.assertEqual(Part.crop(AT, WHEAT, age=0).describe(),
                         "wheat at (0, 1, 0), age 0 of 7")
        self.assertEqual(Part.crop(AT, "minecraft:carrots").describe(),
                         "ripe carrots at (0, 1, 0)")

    def test_it_copies_and_pickles_as_itself(self):
        for part in (Part.crop(AT, WART), Part.crop(AT, WHEAT, age=4)):
            self.assertIs(copy.copy(part), part)
            self.assertIs(copy.deepcopy(part), part)
            self.assertEqual(pickle.loads(pickle.dumps(part)), part)

    def test_the_kind_is_appended(self):
        crop = PART_KINDS.index("crop")
        self.assertEqual(PART_KINDS[crop - 1], "note",
                         "group 9's crop, appended after group 8's note")
        self.assertEqual(PART_KINDS[crop + 1:],
                         ("rail", "villager", "tnt", "stream", "bubbles",
                          "lava", "turf", "hive", "sapling", "bed", "portal"),
                         "and group 10's two, group 11's one, group 12's "
                         "two, group 14's two, group 15's two and group "
                         "17's two after it")

    def refused(self, kind, make, words):
        with self.assertRaises(kind) as caught:
            make()
        self.assertEqual(str(caught.exception), words)

    def test_a_plant_outside_the_table_is_refused(self):
        listed = ("minecraft:nether_wart, minecraft:wheat, minecraft:carrots, "
                  "minecraft:potatoes or minecraft:beetroots")
        for plant in NOT_CROPS + (STONE, "nether_wart_block", "wart"):
            with self.subTest(plant=plant):
                self.refused(NBTError, lambda: Part.crop(AT, plant),
                             f"Part.crop's plant is one of {listed} -- a "
                             f"crop a machine cuts, by its id -- not "
                             f"{plant!r}")
        for plant in (None, 3, ("minecraft:wheat",)):
            with self.subTest(plant=plant):
                self.refused(NBTError, lambda: Part.crop(AT, plant),
                             f"Part.crop's plant is one of {listed} -- a "
                             f"crop a machine cuts, by its id -- not "
                             f"{plant!r}")
        self.refused(TypeError, lambda: Part.crop(AT),
                     f"Part.crop needs plant=, one of {listed}")

    def test_a_plant_given_with_its_properties_is_refused(self):
        for plant in ("minecraft:nether_wart[age=1]",
                      BlockState(WART, {"age": "1"}), BlockState(WART)):
            with self.subTest(plant=plant):
                self.refused(NBTError, lambda: Part.crop(AT, plant),
                             f"Part.crop's plant is a crop by its id, and "
                             f"{str(plant)!r} names its properties: a "
                             f"crop's age is age=")

    def test_an_age_outside_its_range_is_refused(self):
        for plant, ages in ((WART, (-1, 4, 7)), (WHEAT, (-1, 8)),
                            ("minecraft:beetroots", (4,))):
            ripe = TABLE[plant][0]
            for age in ages + (True, 1.0, "3"):
                with self.subTest(plant=plant, age=age):
                    self.refused(
                        NBTError, lambda: Part.crop(AT, plant, age=age),
                        f"{plant.partition(':')[2]} grows from age 0 to "
                        f"{ripe}, so Part.crop's age is a whole number in "
                        f"that range, or None for ripe, not {age!r}")

    def test_a_raw_property_or_another_word_is_refused(self):
        self.refused(TypeError, lambda: Part.crop(AT, WART, facing="north"),
                     "Part.crop takes the plant, one of the crops a machine "
                     "cuts, and age=, and no facing=: a crop stands on the "
                     "block below it and has no side to aim, and its age is "
                     "age=")
        self.refused(TypeError, lambda: Part.crop(AT, WART, moisture=7),
                     "Part.crop takes the plant, one of the crops a machine "
                     "cuts, and age=, and no moisture=: Part.crop's "
                     "arguments are the plant and age=")
        self.refused(NBTError, lambda: Part.crop((0, 1), WART),
                     "a part's cell must be three whole numbers, got (0, 1)")

    def test_part_block_sends_a_crop_to_its_part(self):
        for plant in TABLE:
            with self.subTest(plant=plant):
                with self.assertRaises(NBTError) as caught:
                    Part.block(AT, plant)
                self.assertTrue(str(caught.exception).endswith(
                    "is not one: use Part.crop"), str(caught.exception))
        for name in NOT_CROPS:
            self.assertEqual(Part.block(AT, name).kind, "block", name)

    def test_read_back_by_block_id(self):
        for plant, (ripe, _) in TABLE.items():
            for age in range(ripe + 1):
                with self.subTest(plant=plant, age=age):
                    self.assertEqual(_inferred(AT, f"{plant}[age={age}]"),
                                     Part.crop(AT, plant, age=age))
        # The torchflower crop and the pitcher crop are no crop of the
        # table: read back as what they were before Part.crop came, plain
        # blocks, never a crop.
        for name in NOT_CROPS:
            with self.subTest(name=name):
                found = _inferred(AT, name)
                self.assertEqual(found.kind, "block")
                self.assertEqual(found, Part.block(AT, name))

    def test_read_back_from_a_schematic(self):
        made = [Part.block((0, 0, 0), SOUL_SAND),
                Part.crop((0, 1, 0), WART, age=1),
                Part.piston((1, 1, 0), pushing="west"),
                Part.block((0, 0, 1), FARMLAND),
                Part.block((0, 1, 1), NOT_CROPS[0]),
                Part.block((0, 0, 2), FARMLAND),
                Part.block((0, 1, 2), NOT_CROPS[1]),
                Part.block((0, 0, 3), FARMLAND),
                Part.crop((0, 1, 3), WHEAT)]
        c = Circuit(made, name="row", volume={(-1, 1, 0): "clear"},
                    strokes=[Stroke("cut", (1, 1, 0))])
        back = Circuit.from_schematic(c.to_schematic(5136))
        self.assertEqual(back, c)
        self.assertEqual(
            {part.at: part.kind for part in back.parts if part.at[1] == 1},
            {(0, 1, 0): "crop", (1, 1, 0): "piston", (0, 1, 1): "block",
             (0, 1, 2): "block", (0, 1, 3): "crop"})
        self.assertEqual(dict(back.grows), {(0, 1, 0): (WART,),
                                            (0, 1, 3): (WHEAT,)},
                         "no growth travels in a schematic: a crop's is its "
                         "part's own")
        self.assertEqual(back.cuts("cut"), ((0, 1, 0),))


class StockTests(unittest.TestCase):

    def test_wart(self):
        self.assertEqual(stock.WART, WART)
        self.assertIn("WART", stock.__all__)
        self.assertIn(stock.WART, CROPS)


class CutTests(unittest.TestCase):
    """What a circuit holds of a crop: its growth, the stroke that enters
    its cell, and the motion check and poses over it."""

    def test_its_cell_grows_its_plant_without_being_told(self):
        c = row(2)
        self.assertEqual(dict(c.grows), {(0, 1, 0): (WART,),
                                         (0, 1, 1): (WART,)})
        self.assertEqual(row(2, grows={(0, 1, 0): (WART,)}), c,
                         "naming the plant there is naming what it grows")
        placed = c.at(8, 64, 8)
        self.assertEqual(placed.world_grows(), {(8, 66, 8): (WART,),
                                                (8, 66, 9): (WART,)})
        self.assertEqual(dict(field().grows), {(0, 0, 0): (WHEAT,)})

    def test_a_callers_other_growth_there_is_refused(self):
        for grown, said in (((WHEAT,), WHEAT),
                            ((WART, WHEAT), f"{WART}, {WHEAT}"),
                            (("minecraft:short_grass",),
                             "minecraft:short_grass")):
            with self.subTest(grown=grown):
                with self.assertRaises(NBTError) as caught:
                    row(1, grows={(0, 1, 0): grown})
                self.assertEqual(
                    str(caught.exception),
                    f"circuit 'row' names {said} among the blocks that grow "
                    f"at (0, 1, 0), which holds a crop of {WART}: a crop's "
                    f"cell grows its own plant and nothing else, and the "
                    f"circuit names it there itself")

    def test_a_stroke_cuts_it(self):
        c = row(2)
        self.assertEqual(c.cuts("cut0"), ((0, 1, 0),))
        self.assertEqual(c.cuts("cut1"), ((0, 1, 1),))
        pose = c.pose("cut0")
        self.assertEqual(str(pose[(0, 1, 0)]),
                         "minecraft:piston_head[facing=west,short=false,"
                         "type=normal]")
        self.assertEqual(str(pose[(1, 1, 0)]),
                         "minecraft:piston[extended=true,facing=west]")
        self.assertEqual(pose[(0, 1, 1)], c.blocks[(0, 1, 1)])
        placed = c.at(8, 64, 8)
        self.assertEqual(placed.world_cuts("cut1"), ((8, 66, 9),))
        turned = c.turned(Frame((5, 64, 5), "east"))
        self.assertEqual(turned.world_cuts("cut0"),
                         (turned.world_cell((0, 1, 0)),))
        self.assertEqual(c.mirrored().cuts("cut0"), ((0, 1, 0),))
        self.assertIn("stroke cut0: the piston at (1, 1, 0) pushes west "
                      "nothing, and cuts the nether_wart at (0, 1, 0)",
                      c.describe().splitlines())
        with self.assertRaises(NBTError) as caught:
            c.cuts("cut9")
        self.assertEqual(str(caught.exception),
                         "circuit 'row' has no stroke 'cut9': its strokes "
                         "are 'cut0' and 'cut1'")
        with self.assertRaises(NBTError) as caught:
            c.world_cuts("cut0")
        self.assertIn("not placed", str(caught.exception))

    def test_a_stroke_that_cuts_nothing_says_so(self):
        made = [Part.block((0, 1, 0), STONE),
                Part.piston((1, 1, 0), pushing="west")]
        c = Circuit(made, name="push", volume={(-1, 1, 0): "sweep"},
                    strokes=[Stroke("push", (1, 1, 0), ((0, 1, 0),))])
        self.assertEqual(c.cuts("push"), ())

    def test_the_same_stroke_over_any_other_part_is_refused_as_before(self):
        for other in (Part.block((0, 1, 0), STONE),
                      Part.block((0, 1, 0), NOT_CROPS[0]),
                      Part.lamp((0, 1, 0))):
            with self.subTest(other=other):
                with self.assertRaises(NBTError) as caught:
                    Circuit([Part.block((0, 0, 0), FARMLAND), other,
                             Part.piston((1, 1, 0), pushing="west")],
                            name="row", strokes=[Stroke("cut", (1, 1, 0))])
                self.assertEqual(
                    str(caught.exception),
                    f"circuit 'row' has stroke 'cut' push into (0, 1, 0), "
                    f"which holds {other.cells[(0, 1, 0)]} of the circuit "
                    f"and is none of its moves: name it among them")

    def test_a_crop_among_the_moves_is_refused(self):
        with self.assertRaises(NBTError) as caught:
            Circuit([Part.block((0, 0, 0), SOUL_SAND),
                     Part.crop((0, 1, 0), WART),
                     Part.piston((1, 1, 0), pushing="west")],
                    name="row", volume={(-1, 1, 0): "sweep"},
                    strokes=[Stroke("cut", (1, 1, 0), ((0, 1, 0),))])
        self.assertEqual(str(caught.exception),
                         "circuit 'row' has stroke 'cut' move (0, 1, 0), "
                         "which holds minecraft:nether_wart[age=3], a crop: "
                         "a stroke cuts a crop and never moves one, so leave "
                         "it out of the moves")

    def overlaid(self, placed, state):
        cells = dict(placed.world_cells())
        cells[placed.world_cell((0, 1, 0))] = state
        return cells

    def test_the_motion_check_holds_a_cut_that_returns(self):
        """``returns=True``, the stroke's return held to the rest with the
        cut cell empty: no fault and nothing unjudged, the plant ripe,
        young or absent."""
        placed = row(1).at(8, 64, 8)
        self.assertTrue(placed.stroke("cut0").returns)
        for state in (None, f"{WART}[age=0]", f"{WART}[age=2]",
                      "minecraft:air"):
            with self.subTest(state=state):
                cells = (None if state is None
                         else self.overlaid(placed, state))
                check = standing.motion_check(placed, overlay=cells)
                self.assertEqual(check.faults, ())
                self.assertEqual(check.unjudged, ())
                self.assertEqual(check.judged, ("motion",))
                self.assertEqual(check.poses, (("cut0", "rest"),))
                self.assertIn((8, 66, 8), check.swept)
        # This holds the motion model alone, which models no update on
        # arrival: in the game an arm standing in the wheat's cell, a solid
        # block maintains_farmland does not name, turns the farmland under
        # it to dirt (not run), so no farmland crop is cut this way.
        wheat = row(1, plant=WHEAT, soil=FARMLAND).at(8, 64, 8)
        for age in (0, 3, 7):
            check = standing.motion_check(
                wheat, overlay=self.overlaid(wheat, f"{WHEAT}[age={age}]"))
            self.assertEqual((check.faults, check.unjudged), ((), ()), age)

    def test_the_motion_check_still_faults_what_it_did(self):
        # A pop of anything its growth does not name.
        placed = row(1).at(8, 64, 8)
        check = standing.motion_check(
            placed, overlay=self.overlaid(placed, "minecraft:dandelion"))
        self.assertEqual(check.faults, (
            "stroke 'cut0': the piston at (9, 66, 8) would pop "
            "minecraft:dandelion at (8, 66, 8), which the rule does not say "
            "its strokes pop",))
        # A return that leaves any other cell off its rest, beside a cut.
        made = [Part.block((0, 0, 0), SOUL_SAND), Part.crop((0, 1, 0), WART),
                Part.piston((1, 1, 0), pushing="west"),
                Part.block((0, 1, 1), STONE),
                Part.piston((1, 1, 1), pushing="west")]
        both = Circuit(made, name="row",
                       volume={(-1, 1, 0): "clear", (-1, 1, 1): "sweep"},
                       strokes=[Stroke("cut", (1, 1, 0)),
                                Stroke("push", (1, 1, 1), ((0, 1, 1),))])
        check = standing.motion_check(both.at(8, 64, 8))
        self.assertEqual(check.faults, (
            "stroke 'push' does not come back as its rule declares: pulled "
            "back, (7, 66, 9) holds minecraft:stone, where its rest has "
            "nothing",))
        self.assertEqual(both.cuts("push"), ())

    def test_stroke_poses_read_the_cut_cell_at_rest(self):
        placed = row(1).at(8, 64, 8)
        for state in [f"{WART}[age={age}]" for age in range(4)] + [
                "minecraft:air", "minecraft:cave_air"]:
            with self.subTest(state=state):
                view = PlanView.of(self.overlaid(placed, state))
                self.assertEqual(standing.stroke_poses(placed, view),
                                 {"cut0": ("rest", None)})
        wheat = row(1, plant=WHEAT, soil=FARMLAND).at(8, 64, 8)
        for age in range(8):
            view = PlanView.of(self.overlaid(wheat, f"{WHEAT}[age={age}]"))
            self.assertEqual(standing.stroke_poses(wheat, view),
                             {"cut0": ("rest", None)}, age)
        # Out, and another block there, as before.
        self.assertEqual(standing.stroke_poses(
            placed, PlanView.of(placed.world_pose("cut0"))),
            {"cut0": ("out", None)})
        view = PlanView.of(self.overlaid(placed, STONE))
        self.assertEqual(standing.stroke_poses(placed, view),
                         {"cut0": ("neither", (8, 66, 8))})


class WriterTests(MachineSceneCase, unittest.TestCase):
    """The writer and ``verify`` over a crop in a stone scene, every word
    pinned as it comes out: written ripe; a young wart already standing by
    play and not counted grown; a young wheat, whose age no trace has
    played, left and counted grown; an empty cell planted."""

    AT = (8, 63, 8)

    def write(self, circuit, at=None):
        directory, save = self.scene()
        b = Builder(save)
        placed = circuit.at(*(at or self.AT))
        result = b.machine(placed, proof="static", walk=False, dig=True)
        return save, b, placed, result

    def again(self, save, placed):
        b = Builder(save)
        return b, b.machine(placed, proof="static", walk=False, dig=True)

    def test_written_ripe(self):
        save, b, placed, result = self.write(levered())
        crop = placed.world_cell((0, 0, 0))
        self.assertEqual(crop, (8, 64, 8))
        self.assertEqual((result.written, result.already, result.grown),
                         (4, 1, 0))
        self.assertEqual(str(save.get_block(*crop)), f"{WART}[age=3]")
        self.assertIn("strokes: cut0 at rest", result.describe().splitlines())
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [])
        self.assertEqual(placed.verify(save, motion=True), [])
        report = b.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest,
                          report.unsupported), ([], [], []))
        read = Circuit.read(save, *placed.box(), frame=placed.frame)
        self.assertEqual({part.kind for part in read.parts
                          if part.at == (0, 0, 0)}, {"crop"})
        self.assertEqual(dict(read.grows), {(0, 0, 0): (WART,)})

    def test_a_young_wart_is_already_standing_by_play(self):
        save, b, placed, _ = self.write(levered())
        crop = placed.world_cell((0, 0, 0))
        b.set(*crop, f"{WART}[age=1]")
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "grown: (8, 64, 8) holds minecraft:nether_wart[age=1], which its "
            "rule lets grow there"])
        self.assertEqual(standing.stroke_poses(placed, PlanView.over(save)),
                         {"cut0": ("rest", None)})
        self.assertEqual(placed.verify(save, motion=True), [])
        b2, result = self.again(save, placed)
        self.assertEqual((result.written, result.already, result.grown),
                         (0, 5, 0))
        self.assertNotIn("grown", result.describe())
        self.assertEqual(str(save.get_block(*crop)), f"{WART}[age=1]")
        report = b2.finish()
        self.assertEqual((report.machines, report.machines_not_at_rest),
                         ([], []))

    def test_a_young_wheat_is_left_and_counted_grown(self):
        save, b, placed, _ = self.write(field())
        crop = placed.world_cell((0, 0, 0))
        b.set(*crop, f"{WHEAT}[age=1]")
        self.assertEqual(placed.verify(save), [])
        self.assertEqual(placed.verify(save, at_rest=True), [
            "grown: (8, 64, 8) holds minecraft:wheat[age=1], which its rule "
            "lets grow there"])
        b2, result = self.again(save, placed)
        self.assertEqual((result.written, result.already, result.grown),
                         (0, 1, 1))
        self.assertIn("grown, left as they stand: 1 cell holding what its "
                      "rule lets grow there", result.describe().splitlines())
        self.assertEqual(str(save.get_block(*crop)), f"{WHEAT}[age=1]")

    def test_an_empty_cell_is_at_rest_and_planted(self):
        for circuit, plant in ((levered(), WART), (field(), WHEAT)):
            with self.subTest(plant=plant):
                save, b, placed, _ = self.write(circuit)
                crop = placed.world_cell((0, 0, 0))
                b.set(*crop, "minecraft:air")
                self.assertEqual(placed.verify(save), [])
                self.assertEqual(placed.verify(save, at_rest=True), [
                    f"cut: (8, 64, 8) is empty, where its rule plants "
                    f"{plant}"])
                if circuit.strokes:
                    self.assertEqual(
                        standing.stroke_poses(placed, PlanView.over(save)),
                        {"cut0": ("rest", None)})
                    self.assertEqual(placed.verify(save, motion=True), [])
                b2, result = self.again(save, placed)
                self.assertEqual((result.written, result.grown), (1, 0))
                self.assertEqual(str(save.get_block(*crop)),
                                 f"{plant}[age={TABLE[plant][0]}]")
                self.assertEqual(placed.verify(save, at_rest=True), [])
                report = b2.finish()
                self.assertEqual((report.machines,
                                  report.machines_not_at_rest), ([], []))

    def test_finish_reads_an_empty_cell_at_rest(self):
        # The session that wrote the machine finishes over the cell after a
        # harvest: no fault, one line not at rest, as verify(at_rest=True)
        # says it.
        for circuit, plant in ((levered(), WART), (field(), WHEAT)):
            with self.subTest(plant=plant):
                save, b, placed, _ = self.write(circuit)
                b.set(*placed.world_cell((0, 0, 0)), "minecraft:air")
                report = b.finish()
                self.assertEqual(report.machines, [])
                self.assertEqual(report.machines_not_at_rest, [
                    f"machine '{placed.name}': not at rest: cut: (8, 64, 8) "
                    f"is empty, where its rule plants {plant}"])


if __name__ == "__main__":
    unittest.main()
