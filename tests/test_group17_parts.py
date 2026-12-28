"""Group 17's segment S1: ``Part.bed`` and ``Part.portal``.

``Part.bed(at, head=, half="foot", color="red")`` is one half of a bed, a
plain block: ``minecraft:red_bed[facing=<head>,occupied=false,part=<half>]``,
``head`` the side of the foot's cell the pillow lies on, the same for both
halves. It holds no contents and keeps no block entity, since no game read
here has one for a bed. ``Part.portal(at, axis=)`` is one cell of a lit
portal, its sheet running along ``axis``. ``Part.block`` sends any bed and
any portal's cell to them, and each is read back as the part it is: a bed
somebody sleeps in and a bed of a color no part lays are kept as found, as
any state no part writes is.

Which side the pillow lies on is held to two things that are not this code:
the lower tier's ``place_block``, which lays a bed whole as the game does,
and the survival audit, which finds a lone half and nothing wrong with the
two. How each turns is held to the lower tier's own turn of a schematic.

Every circuit here is one the game would keep, both halves of a bed and a
portal in a whole frame, so what a circuit asks of either moves nothing in
this file. That no committed layout or schematic moves is held where it
was: ``CommittedPinTests`` in ``tests/test_group14_parts.py`` recomputes
every shipped verdict, and ``tests/test_circuit.py`` the committed
schematics' bytes. Nothing here starts the game: the two parts meet it in
``IronFarm`` and ``PortalGoldFarm`` (``SLICE_MET`` in
``tests/test_motion_rigs.py``).
"""

from __future__ import annotations

import copy
import json
import os
import pickle
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.block_facts import (block_entity_of,  # noqa: E402
                                            classes_of)
from heaton_voxel.craft.block_registry import (BLOCK_IDS,  # noqa: E402
                                               properties_of)
from heaton_voxel.craft.build.machines import parts  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.parts import (  # noqa: E402
    BEDS, PART_KINDS, Part, _found, _inferred, _plain)
from heaton_voxel.craft.contents import Contents  # noqa: E402
from heaton_voxel.craft.errors import IllegalItem  # noqa: E402
from heaton_voxel.craft.geometry import Frame, axis_of  # noqa: E402
from heaton_voxel.craft.iteminfo import check_block_entity  # noqa: E402
from heaton_voxel.craft.survey import unsupported  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.schem.transforms import (properties_mirrored,  # noqa: E402
                                           properties_rotated_cw)
from tests import machine_scene  # noqa: E402
from tests.machine_scene import MachineSceneCase  # noqa: E402

AT = (0, 1, 0)
RED = "minecraft:red_bed"
WHITE = "minecraft:white_bed"
STRAW = "minecraft:straw_bed"
PORTAL = "minecraft:nether_portal"
OBSIDIAN = "minecraft:obsidian"

SIDES = ("north", "south", "east", "west")
HALVES = ("foot", "head")
STEP = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
        "east": (1, 0, 0)}
#: Every bed the game has: the sixteen colors, ``BedBlock``, and the straw
#: bed, ``StrawBedBlock``, by the class both have behind their own.
ALL_BEDS = sorted(name for name in BLOCK_IDS
                  if "AbstractBedBlock" in classes_of(name))

#: The eight frames a circuit is placed by.
FRAMES = tuple(Frame((20, 70, -4), facing, mirrored=mirrored)
               for mirrored in (False, True)
               for facing in ("south", "west", "north", "east"))


def beside(cell, side) -> tuple:
    return tuple(a + b for a, b in zip(cell, STEP[side]))


def bed(foot=AT, head="north") -> list:
    """The two halves of a red bed, its foot at ``foot``."""
    return [Part.bed(foot, head=head),
            Part.bed(beside(foot, head), head=head, half="head")]


def gate() -> list:
    """The smallest portal the game keeps, two wide and three high along x
    from (0, 1, 5), in a whole frame of obsidian."""
    return [Part.portal((a, u, 5), axis="x") if a in (0, 1) and 1 <= u <= 3
            else Part.block((a, u, 5), OBSIDIAN)
            for a in range(-1, 3) for u in range(5)]


def room() -> Circuit:
    """A bed facing each way of the compass and a portal, on nothing."""
    made = gate()
    for k, head in enumerate(SIDES):
        made += bed((4 * k + 1, 0, 1), head)
    return Circuit(made, name="room")


class Words:
    def refused(self, kind, make, words):
        with self.assertRaises(kind) as caught:
            make()
        self.assertEqual(str(caught.exception), words)

    def refused_in(self, kind, make, *fragments):
        with self.assertRaises(kind) as caught:
            make()
        for fragment in fragments:
            self.assertIn(fragment, str(caught.exception))


class KindTests(unittest.TestCase):
    def test_the_two_kinds_are_appended(self):
        start = PART_KINDS.index("bed")
        self.assertEqual(PART_KINDS[start - 1:start + 2],
                         ("sapling", "bed", "portal"),
                         "after group 15's sapling")
        self.assertEqual(parts._PART_CLASSES["AbstractBedBlock"], "bed")
        self.assertEqual(parts._PART_CLASSES["NetherPortalBlock"], "portal")


class BedTests(Words, unittest.TestCase):
    def test_the_table_is_red_alone(self):
        self.assertEqual(dict(BEDS), {"red": RED})
        self.assertIn("BEDS", parts.__all__)
        with self.assertRaises(TypeError):
            BEDS["white"] = WHITE
        self.assertEqual(len(ALL_BEDS), 17)
        self.assertEqual([name for name in ALL_BEDS
                          if "BedBlock" not in classes_of(name)], [STRAW])
        self.assertEqual(properties_of(RED),
                         {"facing": ("east", "north", "south", "west"),
                          "occupied": ("false", "true"),
                          "part": ("foot", "head")})

    def test_it_writes_one_half_with_nobody_in_it(self):
        for head in SIDES:
            for half in HALVES:
                with self.subTest(head=head, half=half):
                    part = Part.bed(AT, head=head, half=half)
                    state = part.cells[AT]
                    self.assertEqual(part.kind, "bed")
                    self.assertEqual(list(part.cells), [AT])
                    self.assertEqual(
                        str(state),
                        f"{RED}[facing={head},occupied=false,part={half}]")
                    self.assertIs(state.canonical(), state)
                    self.assertEqual(dict(part.intent),
                                     {"head": head, "half": half,
                                      "color": "red"})
                    self.assertFalse(part.casing)
                    self.assertEqual(part.describe(),
                                     f"red bed's {half} at (0, 1, 0), head "
                                     f"{head}")
                    self.assertIs(copy.copy(part), part)
                    self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertEqual(Part.bed(AT, head="north"),
                         Part.bed([0, 1, 0], head="north", half="foot",
                                  color="red"))
        self.assertEqual(repr(Part.bed(AT, head="north")),
                         "Part.bed((0, 1, 0), head='north')")
        self.assertEqual(repr(Part.bed(AT, head="east", half="head")),
                         "Part.bed((0, 1, 0), head='east', half='head')")

    def test_it_holds_nothing_and_no_game_keeps_a_block_entity_for_one(self):
        for part in bed():
            self.assertIsNone(part.contents)
            self.assertIsNone(part.occupant)
        for name in ALL_BEDS:
            self.assertIsNone(block_entity_of(name), name)
        with self.assertRaises(IllegalItem):
            check_block_entity("minecraft:bed")
        with open(os.path.join(_ROOT, "fixtures", "items.json"),
                  encoding="utf-8") as handle:
            items = json.load(handle)
        for game in items["games"]:
            with self.subTest(game=game):
                kept = items[game]["block_entities"]
                self.assertIn("minecraft:beehive", kept)
                self.assertNotIn("minecraft:bed", kept)
        placed = Circuit(bed(), name="bed")
        self.assertEqual(dict(placed.block_entities), {})
        self.assertEqual(placed.to_schematic(
            machine_scene.NEWEST).block_entities, {})

    def test_what_it_refuses(self):
        self.refused(TypeError, lambda: Part.bed(AT),
                     "Part.bed needs head=, the side of its foot's cell the "
                     "pillow lies on")
        for head in ("up", "down", "foot", None, 3):
            with self.subTest(head=head):
                self.refused(NBTError, lambda: Part.bed(AT, head=head),
                             f"Part.bed's head is one of north, south, east, "
                             f"west -- the side of its foot's cell the "
                             f"pillow lies on -- not {head!r}")
        for half in ("upper", "lower", "Foot", None, True):
            with self.subTest(half=half):
                self.refused(NBTError, lambda: Part.bed(AT, head="north",
                                                        half=half),
                             f"Part.bed's half is one of foot, head -- which "
                             f"of a bed's two cells it is -- not {half!r}")
        for color in ("white", RED, "Red", None, ["red"]):
            with self.subTest(color=color):
                self.refused(NBTError, lambda: Part.bed(AT, head="north",
                                                        color=color),
                             f"Part.bed's color is one of red -- a bed the "
                             f"game has been run with -- not {color!r}")
        self.refused(TypeError, lambda: Part.bed(AT, facing="north"),
                     "Part.bed takes head=, the side of its foot's cell the "
                     "pillow lies on, half= and color=, and no facing=: a "
                     "bed's facing is the side of its foot's cell the pillow "
                     "lies on, which head= names for both halves alike, and "
                     "its part is half=")
        for value in (True, False, "true"):
            self.refused(TypeError, lambda: Part.bed(AT, head="north",
                                                     occupied=value),
                         "Part.bed takes no occupied=: a bed is laid with "
                         "nobody in it, and who sleeps there is play")
        self.refused_in(TypeError, lambda: Part.bed(AT, head="north",
                                                    part="head"),
                        "and no part=", "arguments are head=, half= and "
                                        "color=")

    def test_part_block_points_every_bed_here(self):
        for name in ALL_BEDS:
            for head in SIDES:
                for half in HALVES:
                    for occupied in ("false", "true"):
                        state = (f"{name}[facing={head},occupied={occupied},"
                                 f"part={half}]")
                        want = "use Part.bed"
                        if name != RED:
                            want += ", which lays a red bed and no other"
                        elif occupied == "true":
                            want += ", which lays it with nobody in it"
                        self.assertEqual(_plain(state), want, state)
            with self.subTest(name=name):
                self.refused_in(NBTError, lambda: Part.block(AT, name),
                                "Part.block takes a plain block",
                                "is not one: use Part.bed")

    def test_read_back(self):
        for head in SIDES:
            for half in HALVES:
                state = f"{RED}[facing={head},occupied=false,part={half}]"
                self.assertEqual(_inferred(AT, state),
                                 Part.bed(AT, head=head, half=half))
        # A sleeper's bed, another color's and one of straw are states no
        # part writes.
        for state in (f"{RED}[facing=north,occupied=true,part=foot]",
                      f"{WHITE}[facing=north,occupied=false,part=foot]",
                      f"{STRAW}[facing=north,occupied=false,part=foot]"):
            with self.subTest(state=state):
                found = _inferred(AT, state)
                self.assertEqual((found.kind, str(found.cells[AT])),
                                 ("found", state))
                self.assertEqual(found, _found(AT, state))
        self.refused_in(NBTError, lambda: _inferred(
            AT, RED, contents=Contents.empty("minecraft:chest")),
            "whose block keeps no block entity")


class PortalTests(Words, unittest.TestCase):
    def test_it_writes_one_cell_of_a_sheet(self):
        for axis in ("x", "z"):
            with self.subTest(axis=axis):
                part = Part.portal(AT, axis=axis)
                state = part.cells[AT]
                self.assertEqual((part.kind, str(state)),
                                 ("portal", f"{PORTAL}[axis={axis}]"))
                self.assertIs(state.canonical(), state)
                self.assertEqual(dict(part.intent), {"axis": axis})
                self.assertIsNone(part.contents)
                self.assertIsNone(part.occupant)
                self.assertFalse(part.casing)
                self.assertEqual(repr(part),
                                 f"Part.portal((0, 1, 0), axis={axis!r})")
                self.assertEqual(part.describe(),
                                 f"portal at (0, 1, 0) along {axis}")
                self.assertIs(copy.copy(part), part)
                self.assertEqual(pickle.loads(pickle.dumps(part)), part)
        self.assertEqual(properties_of(PORTAL), {"axis": ("x", "z")})
        self.assertIsNone(block_entity_of(PORTAL))

    def test_what_it_refuses(self):
        self.refused(TypeError, lambda: Part.portal(AT),
                     "Part.portal needs axis=, the way its sheet runs")
        for axis in ("y", "X", "east", None, 0):
            with self.subTest(axis=axis):
                self.refused(NBTError, lambda: Part.portal(AT, axis=axis),
                             f"Part.portal's axis is one of x, z -- the way "
                             f"its sheet runs, east to west or north to "
                             f"south -- not {axis!r}")
        self.refused(TypeError, lambda: Part.portal(AT, axis="x",
                                                    facing="north"),
                     "Part.portal takes axis=, the way its sheet runs, and "
                     "no facing=: a portal has no side to aim, and the way "
                     "its sheet runs is axis=")
        self.refused_in(TypeError, lambda: Part.portal(AT, axis="x", lit=1),
                        "and no lit=", "arguments are axis=")

    def test_part_block_points_a_portal_here(self):
        for axis in ("x", "z"):
            self.refused(NBTError, lambda: Part.block(
                AT, f"{PORTAL}[axis={axis}]"),
                f"Part.block takes a plain block -- casing, a carrier, a "
                f"floor, glass -- and {PORTAL}[axis={axis}] is not one: use "
                f"Part.portal")
        # The end's two are other blocks, and what they were.
        self.assertEqual(Part.block(AT, "minecraft:end_portal_frame").kind,
                         "block")
        self.assertNotIn("Part.portal",
                         _plain("minecraft:end_portal") or "")

    def test_read_back(self):
        for axis in ("x", "z"):
            self.assertEqual(_inferred(AT, f"{PORTAL}[axis={axis}]"),
                             Part.portal(AT, axis=axis))


class TurnTests(unittest.TestCase):
    """Both turn with a circuit as their states do."""

    def test_each_turns_as_its_words_and_as_a_schematic_does(self):
        c = room()
        for frame in FRAMES:
            with self.subTest(frame=frame):
                placed = c.turned(frame)
                cells = placed.world_cells()
                for part in c.parts:
                    if part.kind not in ("bed", "portal"):
                        continue
                    written = cells[placed.world_cell(part.at)]
                    state = part.cells[part.at]
                    properties = dict(state.properties)
                    if frame.mirrored:
                        properties = properties_mirrored(
                            properties, "x", block=state.name)
                    for _ in range(frame.quarters):
                        properties = properties_rotated_cw(properties)
                    self.assertEqual(written, BlockState(
                        state.name, properties).canonical())
                    intent = dict(part.intent)
                    if part.kind == "bed":
                        intent["head"] = frame.heading(intent["head"])
                    else:
                        intent["axis"] = axis_of(frame.heading("east"))
                    self.assertEqual(
                        _inferred(AT, written),
                        getattr(Part, part.kind)(AT, **intent))

    def test_mirrored_moved_and_pickled(self):
        c = room()
        for made in (c.mirrored().mirrored(), c.moved(3, 1, 2),
                     pickle.loads(pickle.dumps(c))):
            self.assertEqual(made.layout_digest(), c.layout_digest())
            self.assertEqual(sorted(part.kind for part in made.parts),
                             sorted(part.kind for part in c.parts))
        flipped = Circuit(bed(AT, "east"), name="x").mirrored()
        self.assertEqual({(part.intent["head"], part.intent["half"])
                          for part in flipped.parts},
                         {("west", "foot"), ("west", "head")})

    def test_through_a_schematic_and_back(self):
        c = room()
        for placed in [c] + [c.turned(frame) for frame in FRAMES]:
            schematic = placed.to_schematic(machine_scene.NEWEST)
            self.assertEqual(schematic.block_entities, {})
            for intent in (True, False):
                with self.subTest(frame=placed.frame, intent=intent):
                    read = Circuit.from_schematic(schematic, intent=intent)
                    self.assertEqual(sorted(part.kind for part in read.parts),
                                     sorted(part.kind for part in c.parts))
                    self.assertEqual(read.layout_digest(),
                                     placed.placed_digest())


class WorldTests(MachineSceneCase):
    """The side the pillow lies on, held to what lays and judges a bed."""

    FOOT = (8, 64, 8)

    def test_the_two_halves_are_the_bed_the_lower_tier_places(self):
        _, save = self.scene()
        for head in SIDES:
            with self.subTest(head=head):
                save.place_block(*self.FOOT, f"{RED}[facing={head}]")
                pillow = beside(self.FOOT, head)
                for part in bed(self.FOOT, head):
                    self.assertEqual(
                        save.get_block(*part.at).canonical(),
                        part.cells[part.at], part)
                self.assertEqual(
                    [_inferred(cell, save.get_block(*cell))
                     for cell in (self.FOOT, pillow)], bed(self.FOOT, head))
                for cell in (self.FOOT, pillow):
                    save.set_block(*cell, "minecraft:air")

    def test_the_audit_keeps_the_two_and_not_one(self):
        _, save = self.scene()
        lo, hi = (6, 63, 6), (10, 66, 10)
        for head in SIDES:
            foot, pillow = bed(self.FOOT, head)
            with self.subTest(head=head):
                self.assertEqual(unsupported(
                    save, lo, hi,
                    overlay={**foot.cells, **pillow.cells}), [])
                for alone in (foot, pillow):
                    (fault,) = unsupported(save, lo, hi,
                                           overlay=dict(alone.cells))
                    self.assertEqual((tuple(fault.cell), fault.kind),
                                     (alone.at, "lone half"))
                # The twin of the check: the pillow on the other side.
                wrong = Part.bed(beside(self.FOOT, parts.OPPOSITE[head]),
                                 head=head, half="head")
                self.assertEqual(len(unsupported(
                    save, lo, hi,
                    overlay={**foot.cells, **wrong.cells})), 2)


if __name__ == "__main__":
    unittest.main()
