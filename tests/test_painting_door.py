"""PaintingDoor: the catalog's "painting door", a doorway hidden behind a
pair of paintings on each face, hung on dead coral wall fans
(``craft/build/machines/gallery.py``).

* ``RuleTests`` hold the rule as a value: the cells of the design's table,
  its floor widened to five by five so
  that a dropped painting lies inside the box ``hung`` counts, pinned by
  their layout digests; its twin differing in the upper fan's cell alone; no port, no
  net, no volume; what it refuses as it is made; and the two scenarios the
  game is asked, step for step.
* ``FrameTests`` hold its eight turns: each painting hangs on a fan, the
  fans on a jamb, and a mirrored frame lays the turn opposite it.
* ``PassageTests`` hold ``PaintingDoor.passage`` over the stone scene,
  whole and broken.
* ``WriterTests`` hold ``Builder.machine`` over it: the sample and another
  layout -- another casing, fan and pair of variants -- written at
  ``proof="static"`` in all eight frames, verified, read back with their
  paintings, and walked through both ways; and the twin refused at
  ``static``, its repeater standing on nothing a repeater stands on.

Nothing here reads a shipped verdict: the writer's tests patch the shipped
tables empty, as ``tests/test_hatch_entrance.py``'s do, so a run of the
game that vendors the ``paintings`` family moves nothing here. A
painting's entity is the game's own empty one, which
``tools/probe_contents.py`` vendored; the writer's tests fail naming it if
it is ever lost, rather than passing on a guess. What the rule and its
refusals say is this library's own text, pinned as written.
"""

from __future__ import annotations

import copy
import importlib
import os
import pickle
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import contents_facts  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import gallery, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import Circuit  # noqa: E402
from heaton_voxel.craft.build.machines.gallery import FANS, PaintingDoor  # noqa: E402
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Lying,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.stock import PAINTING  # noqa: E402
from heaton_voxel.craft.contents import Occupant  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: The survey module itself: ``heaton_voxel.craft.survey`` names its
#: function ``survey`` once the package is imported.
survey = importlib.import_module("heaton_voxel.craft.survey")

STONE = "minecraft:stone"
ANDESITE = "minecraft:andesite"
TUBE = "minecraft:dead_tube_coral_wall_fan"
BRAIN = "minecraft:dead_brain_coral_wall_fan"
FAN = f"{TUBE}[facing=east,waterlogged=false]"
REPEATER = ("minecraft:repeater[delay=1,facing=west,locked=false,"
            "powered=false]")
NEWEST = 5136

#: Where a placement is laid: no origin is special.
ORIGIN = (-41, 70, 12)

#: The cells of the design's table, local (across, up, out).
FLOOR_CELLS = [(a, -1, o) for a in range(-2, 3) for o in range(-2, 3)]
JAMBS = [(-1, 0, 0), (-1, 1, 0), (1, 0, 0), (1, 1, 0)]
LINTEL = [(-1, 2, 0), (0, 2, 0), (1, 2, 0)]
LOW_FAN, HIGH_FAN = (0, 0, 0), (0, 1, 0)
PAINTED = {(0, 0, -1): ("minecraft:kebab", "south"),
           (0, 1, -1): ("minecraft:aztec", "south"),
           (0, 0, 1): ("minecraft:kebab", "north"),
           (0, 1, 1): ("minecraft:aztec", "north")}

#: The layouts with the floor five by five. The development runs before it
#: (2026-12-03, and two of the twin at five repeats on 2026-12-09) ran the
#: floor three by three, over which a dropped painting could come to rest
#: outside the box ``hung`` counts: the twin's count was one, not two, in
#: 26 of 80 copies. A change to either is a layout the game has not run.
DIGEST = "42d1ce5a94aaadbd570411d91a891b69cd99b09530fed3892b1299b11abbcc81"
TWIN_DIGEST = "28bd63aafb75e10aa5ab7e3e8aa56156da88a2d66d0a020db96956009cf51d5b"
#: The two scenarios, counting over the whole box (``Scenario.digest``).
HUNG_DIGEST = "7ffc4223d53e6f39297571feb8b49092e9036f09eb073ef4c2efa831481321d7"
TWIN_HUNG_DIGEST = ("f91fc27667ffeccbb894cce75274e3f2572adb2fdcf268a86e1cbb54"
                    "4d7cbb27")

#: What the writer never judges of a machine holding entities, and of a
#: control, its own words.
UNJUDGED = (
    "what a control powers inside the machine beyond its declared nets: not "
    "judged until phase 4 (the surroundings rule judges the world beside it)",
    "what its entities do once the game loads them -- a cart's own hopper, a "
    "frame a player turns: the proof line says whether the game has run it")


def door(**given) -> PaintingDoor:
    given.setdefault("casing", STONE)
    return PaintingDoor(**given)


def frames(origin=ORIGIN) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def stood_in() -> None:
    """The painting's template at :data:`NEWEST`, the game's own as the
    probe vendored it: an ``AssertionError`` naming it where it is not, so
    a painting is never written here on a guess."""
    if contents_facts.entity_empty(PAINTING, NEWEST) is None:
        raise AssertionError(f"no vendored template for {PAINTING} at "
                             f"DataVersion {NEWEST}: rerun "
                             f"tools/probe_contents.py")


def blocks(circuit) -> dict:
    """``{cell: state text}`` of an unplaced circuit's blocks."""
    return {cell: str(state) for cell, state in circuit.blocks.items()}


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    def refused(self, words: str, error=NBTError, **given):
        """Assert ``door(**given)`` is ``error`` in exactly ``words``."""
        with self.assertRaises(error) as caught:
            door(**given)
        self.assertEqual(str(caught.exception), words)

    def test_the_cells_of_the_design(self):
        """Thirty-two casing cells, the floor, jambs and lintel, of role
        ``course``; the fan facing east, dry, in both doorway cells; and
        the four paintings, kebab low and aztec high on each face, each
        hung on the fan behind it. No port, net, volume, stroke or block
        entity."""
        c = door().circuit()
        want = {cell: str(BlockState.parse(STONE).canonical())
                for cell in FLOOR_CELLS + JAMBS + LINTEL}
        want[LOW_FAN] = want[HIGH_FAN] = FAN
        self.assertEqual(blocks(c), want)
        self.assertEqual(len(c.blocks), 34)
        self.assertEqual(dict(c.roles),
                         dict.fromkeys(FLOOR_CELLS + JAMBS + LINTEL, "course"))
        self.assertEqual(dict(c.occupants), {
            cell: Occupant.painting(variant, on=on)
            for cell, (variant, on) in PAINTED.items()})
        self.assertEqual((dict(c.ports), c.nets, dict(c.volume), c.strokes,
                          dict(c.block_entities)), ({}, (), {}, (), {}))
        self.assertEqual(c.name, "painting door")
        self.assertEqual(c.layout_digest(), DIGEST)

    def test_the_twin_differs_in_the_upper_fan_alone(self):
        """The upper fan a repeater sending east, which the game drops off
        the lower fan; every other cell and every painting as the door's."""
        made = door()
        c, t = made.circuit(), made.twin()
        self.assertEqual(t.name, "painting door, its upper fan a repeater on "
                                 "nothing")
        theirs, ours = blocks(t), blocks(c)
        self.assertEqual({cell for cell in ours if ours[cell] != theirs[cell]},
                         {HIGH_FAN})
        self.assertEqual(set(theirs), set(ours))
        self.assertEqual(theirs[HIGH_FAN], REPEATER)
        self.assertEqual(dict(t.occupants), dict(c.occupants))
        self.assertEqual(t.layout_digest(), TWIN_DIGEST)

    def test_a_painting_hung_on_air_is_no_circuit(self):
        """Why the twin is not the design's, the fans taken out: a circuit
        holds each painting to a block of its own that bears it."""
        made = door()
        parts = [p for p in made.circuit().parts
                 if LOW_FAN not in p.cells and HIGH_FAN not in p.cells]
        with self.assertRaises(NBTError) as caught:
            Circuit(parts, name="x")
        self.assertIn("which holds nothing of the circuit",
                      str(caught.exception))
        with self.assertRaises(NBTError):
            Part.block(HIGH_FAN, "minecraft:air")

    def test_its_named_cells(self):
        self.assertEqual(PaintingDoor.NEAR, (0, -1, -2))
        self.assertEqual(PaintingDoor.FAR, (0, -1, 2))
        self.assertEqual(PaintingDoor.DOORWAY, (LOW_FAN, HIGH_FAN))
        self.assertEqual(set(PaintingDoor.PAINTINGS.values()), set(PAINTED))

    def test_its_fans_are_the_five_dead_wall_fans(self):
        self.assertEqual(sorted(FANS), sorted(
            f"minecraft:dead_{kind}_coral_wall_fan"
            for kind in ("tube", "brain", "bubble", "fire", "horn")))
        for fan in FANS:
            with self.subTest(fan=fan):
                made = door(fan=fan)
                self.assertEqual(made.fan, BlockState(fan))
                self.assertEqual(str(made.circuit().blocks[LOW_FAN]),
                                 f"{fan}[facing=east,waterlogged=false]")

    def test_the_variants_are_in_the_layout(self):
        """Another pair, another fan or another casing is another layout,
        which the game has not run."""
        sample = door().circuit().layout_digest()
        for given in ({"low": "bomb"}, {"high": "plant"}, {"fan": BRAIN},
                      {"casing": ANDESITE}):
            with self.subTest(**given):
                self.assertNotEqual(door(**given).circuit().layout_digest(),
                                    sample)
        self.assertEqual(door(low="minecraft:kebab", high="aztec"), door())
        self.assertEqual(door().low, "minecraft:kebab")
        self.assertEqual(door().high, "minecraft:aztec")

    def test_the_scenario_the_game_is_asked(self):
        made = door()
        (hung,) = made.scenarios()
        self.assertEqual(hung, Scenario("hung", (
            Snapshot("rest"), Wake(), Unchanged("rest"), Wait(210),
            Lying((-2, -1, -2), (2, 2, 2), PAINTING, 0, name="hung"),
            Unchanged("rest", name="after"))))
        self.assertEqual(hung.digest(), HUNG_DIGEST)
        (twin,) = made.twin_scenarios()
        self.assertEqual(twin, Scenario("hung", (
            Snapshot("rest"), Wake(changes=1), Wait(210),
            Lying((-2, -1, -2), (2, 2, 2), PAINTING, 0, name="hung"))))
        self.assertEqual(twin.digest(), TWIN_HUNG_DIGEST)
        self.assertEqual(PAINTING, "minecraft:painting")

    def test_its_cases(self):
        made = door()
        self.assertEqual(made.case_id(), "painting_door_tube_kebab_aztec")
        self.assertEqual(door(fan=BRAIN, low="bomb", high="plant").case_id(),
                         "painting_door_brain_bomb_plant")
        self.assertEqual(made.cases(), (
            ("painting_door_tube_kebab_aztec", made.circuit(),
             made.scenarios(), "pass"),
            ("painting_door_tube_kebab_aztec_twin", made.twin(),
             made.twin_scenarios(), "fail")))

    def test_placing_it(self):
        made = door()
        self.assertEqual(made.at(3, 64, 5), made.circuit().at(3, 64, 5))
        frame = Frame((3, 64, 5), "west", mirrored=True)
        self.assertEqual(made.turned(frame), made.circuit().turned(frame))

    def test_a_value(self):
        made = door()
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)
        self.assertEqual(pickle.loads(pickle.dumps(made)), made)
        self.assertEqual(hash(made), hash(door()))
        self.assertNotEqual(made, door(low="bomb"))
        with self.assertRaises(AttributeError):
            made.low = "bomb"
        with self.assertRaises(AttributeError):
            del made.low
        self.assertEqual(repr(made), (
            "<PaintingDoor casing=minecraft:stone "
            "fan=minecraft:dead_tube_coral_wall_fan low=minecraft:kebab "
            "high=minecraft:aztec>"))

    def test_what_its_casing_refuses(self):
        """Its own words for the casing: named at the call, one block,
        fit for ``course``, and a sturdy face toward the doorway."""
        with self.assertRaises(TypeError) as caught:
            door(casing=FROM_PALETTE)
        self.assertIn("PaintingDoor's casing is named at the call",
                      str(caught.exception))
        with self.assertRaises(TypeError) as caught:
            door(casing=None)
        self.assertIn("PaintingDoor's casing is None", str(caught.exception))
        for many in (Mix([(STONE, 1), (ANDESITE, 1)]), Material("minecraft:stone")):
            with self.subTest(casing=many), self.assertRaises(TypeError):
                door(casing=many)
        with self.assertRaises(IllegalBlock):
            door(casing="minecraft:no_such_block")
        with self.assertRaises(NBTError) as caught:
            door(casing="minecraft:sand")
        self.assertTrue(str(caught.exception).startswith(
            "PaintingDoor refuses casing=minecraft:sand: "),
            str(caught.exception))
        self.refused(
            "PaintingDoor refuses casing=minecraft:stone_slab[type=bottom,"
            "waterlogged=false]: the face it turns to the doorway is not "
            "sturdy, and each fan hangs on the west jamb's east face, which "
            "must be", casing="minecraft:stone_slab[type=bottom]")

    def test_what_its_fan_refuses(self):
        self.refused(
            "PaintingDoor refuses fan=minecraft:tube_coral_wall_fan: the "
            "doorway is hung with a dead coral wall fan, solid with no "
            "collision and no block entity, one of "
            + ", ".join(FANS), fan="minecraft:tube_coral_wall_fan")
        self.refused(
            "PaintingDoor refuses fan=minecraft:dead_tube_coral_wall_fan"
            "[facing=west]: it names a property, and the rule sets each -- "
            "facing east, hung on the west jamb, and not waterlogged -- so "
            "name the fan by its id alone",
            fan="minecraft:dead_tube_coral_wall_fan[facing=west]")
        for given, words in ((None, "PaintingDoor's fan is None"),
                             (FROM_PALETTE,
                              "PaintingDoor's fan is named at the call")):
            with self.subTest(fan=given), self.assertRaises(TypeError) as caught:
                door(fan=given)
            self.assertIn(words, str(caught.exception))
        with self.assertRaises(TypeError):
            door(fan=Material("minecraft:stone"))

    def test_what_its_variants_refuse(self):
        with self.assertRaises(NBTError) as caught:
            door(low="minecraft:wanderer")
        self.assertTrue(str(caught.exception).startswith(
            "PaintingDoor refuses low='minecraft:wanderer': "),
            str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            door(high="nothing_at_all")
        self.assertTrue(str(caught.exception).startswith(
            "PaintingDoor refuses high='nothing_at_all': "))
        with self.assertRaises(TypeError) as caught:
            door(low=7)
        self.assertTrue(str(caught.exception).startswith(
            "PaintingDoor's low is the variant of a painting one block "
            "square: "))

    def test_it_takes_its_arguments_by_name(self):
        with self.assertRaises(TypeError):
            PaintingDoor(STONE)
        with self.assertRaises(TypeError):
            PaintingDoor()


class FrameTests(unittest.TestCase):
    """Its eight turns."""

    def test_each_painting_hangs_on_a_fan_in_every_frame(self):
        made = door()
        for frame in frames():
            with self.subTest(frame=frame):
                placed = made.turned(frame)
                cells = placed.world_cells()
                fans = {placed.world_cell(c) for c in (LOW_FAN, HIGH_FAN)}
                entities = placed.world_entities()
                self.assertEqual(len(entities), 4)
                for cell, hung in entities.items():
                    step = {"north": (0, 0, -1), "south": (0, 0, 1),
                            "east": (1, 0, 0), "west": (-1, 0, 0)}[hung.on]
                    behind = tuple(a + b for a, b in zip(cell, step))
                    self.assertIn(behind, fans)
                    self.assertTrue(cells[behind].name.endswith(
                        "_coral_wall_fan"))
                    self.assertEqual(cells[behind].properties["facing"],
                                     frame.heading("east"))

    def test_a_mirrored_frame_lays_the_turn_opposite_it(self):
        made = door()
        opposite = {"south": "north", "north": "south", "east": "west",
                    "west": "east"}
        for facing in opposite:
            with self.subTest(facing=facing):
                mirrored = made.turned(Frame((0, 0, 0), facing,
                                            mirrored=True))
                turned = made.turned(Frame((0, 0, 0), opposite[facing]))
                self.assertEqual(mirrored.placed_digest(),
                                 turned.placed_digest())


class PassageTests(MachineSceneCase):
    """``PaintingDoor.passage`` over the stone scene."""

    AT = (20, FLOOR, 20)

    def test_the_walk_holds_in_every_frame_before_it_is_written(self):
        made = door()
        _, save = self.scene()
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                self.assertEqual(made.passage(made.turned(frame), save), [])

    def test_a_block_before_the_far_face_stops_it(self):
        made = door()
        _, save = self.scene()
        placed = made.at(*self.AT)
        far = placed.world_cell((0, 0, 2))
        save.set_block(*far, STONE)
        near = placed.world_cell(PaintingDoor.NEAR)
        reached = placed.world_cell(PaintingDoor.FAR)
        self.assertEqual(made.passage(placed, save), [
            f"nobody walks through the paintings from {near} to {reached} "
            f"and back"])

    def test_with_nowhere_to_stand_it_has_nowhere_to_start(self):
        made = door()
        _, save = self.scene()
        placed = made.at(*self.AT)
        for up in (0, 1):
            save.set_block(*placed.world_cell((0, up, -2)), STONE)
        self.assertEqual(len(made.passage(placed, save)), 1)

    def test_a_block_where_a_painting_hangs_is_not_the_walks(self):
        """A painting's cell reads as air whatever the world holds there:
        stone in all four, which a walk over the world as it stands could
        not pass, leaves the walk as it was."""
        made = door()
        _, save = self.scene()
        placed = made.at(*self.AT)
        for cell in placed.world_entities():
            save.set_block(*cell, STONE)
        self.assertEqual(made.passage(placed, save), [])

    def test_a_one_way_walk_is_refused(self):
        """An iron door nothing opens on the near doorstep: the walk goes
        out through it, a door already passed, and reaches the far side,
        but never comes back in, so the far side is reached and stranded,
        and that alone is the fault."""
        made = door()
        _, save = self.scene()
        placed = made.at(*self.AT)
        lower = placed.world_cell((0, 0, -2))
        inward = tuple(b - a for a, b in
                       zip(lower, placed.world_cell((0, 0, -1))))
        facing = {(0, 0, 1): "south", (0, 0, -1): "north",
                  (1, 0, 0): "east", (-1, 0, 0): "west"}[inward]
        for half, cell in (("lower", lower),
                           ("upper", placed.world_cell((0, 1, -2)))):
            save.set_block(*cell, BlockState("minecraft:iron_door", {
                "facing": facing, "half": half, "hinge": "left",
                "open": "false", "powered": "false"}))
        near = placed.world_cell(PaintingDoor.NEAR)
        far = placed.world_cell(PaintingDoor.FAR)
        rest = dict.fromkeys(placed.world_entities(), "minecraft:air")
        rest.update(placed.world_cells())
        walked = survey.reachable(
            save, near, placed.world_cell((0, -1, -2)),
            placed.world_cell((0, 3, 2)), overlay=rest, allow_jump=False)
        self.assertIn(far, walked.reached)
        self.assertIn(far, walked.stranded)
        self.assertEqual(made.passage(placed, save), [
            f"nobody walks through the paintings from {near} to {far} "
            f"and back"])

    def test_it_walks_with_no_jump(self):
        """The walk is asked with no jump. No world can show it: every cell
        it crosses between the two faces is the rule's own, at one level,
        and the two it does not are the near and the far cell themselves,
        so a jump is never the difference -- the call is held instead."""
        made = door()
        _, save = self.scene()
        with mock.patch.object(survey, "reachable",
                               wraps=survey.reachable) as walk:
            self.assertEqual(made.passage(made.at(*self.AT), save), [])
        self.assertEqual(walk.call_count, 1)
        self.assertIs(walk.call_args.kwargs.get("allow_jump"), False)

    def test_it_reads_only_a_placed_circuit_of_its_own(self):
        made = door()
        _, save = self.scene()
        for given in (made.circuit(), door(low="bomb").at(*self.AT), None):
            with self.subTest(given=given), self.assertRaises(NBTError):
                made.passage(given, save)
        self.assertIsInstance(made.passage(made.twin().at(*self.AT), save),
                              list)


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over it, the shipped verdict, play and class
    tables patched empty."""

    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        stood_in()

    def written(self, made: PaintingDoor, frame, *, dig: bool = False):
        """``made`` written into a fresh scene by ``frame`` at
        ``proof="static"``, held there: written, verified at rest, its four
        paintings read back as hung, ``finish()`` finding nothing, and the
        walk through it both ways; the result."""
        _, save = self.scene()
        placed = made.turned(frame)
        b = Builder(save)
        result = b.machine(placed, proof="static", dig=dig)
        self.assertEqual(result.proof.level, "static", str(result.proof))
        self.assertEqual(result.proof.digest, made.circuit().layout_digest())
        # The floor course takes the scene's own stone; the jambs, the
        # lintel and the fans stand in air, and four paintings hang.
        self.assertEqual(result.written, 34 if dig else 9)
        self.assertEqual(result.entities, 4)
        self.assertEqual(result.strokes, ())
        self.assertEqual(result.unjudged, UNJUDGED)
        self.assertEqual(placed.verify(save, at_rest=True), [])
        low, high = placed.box(volume=False)
        read = Circuit.read(save, low, high)
        self.assertEqual(dict(read.world_entities()),
                         dict(placed.world_entities()))
        finished = b.finish()
        self.assertEqual(
            (finished.machines, finished.machines_not_at_rest,
             finished.machines_checked, finished.machines_unjudged),
            ([], [], 1, []))
        self.assertEqual(made.passage(placed, save), [])
        return result

    def test_the_sample_is_written_at_static_in_all_eight_frames(self):
        made = door()
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                self.written(made, frame)

    def test_another_layout_is_written_at_static(self):
        """Another casing, fan and pair of variants: a layout the game has
        not run, which the writer's painting check judges as it judges the
        sample's."""
        made = door(casing=ANDESITE, fan=BRAIN, low="bomb", high="plant")
        self.assertNotEqual(made.circuit().layout_digest(), DIGEST)
        for frame in (Frame(self.AT, "south"),
                      Frame(self.AT, "east", mirrored=True)):
            with self.subTest(frame=frame):
                self.written(made, frame, dig=True)

    def test_the_default_proof_refuses_a_layout_the_game_has_not_run(self):
        _, save = self.scene()
        b = Builder(save)
        with self.assertRaises(Refused):
            b.machine(door(low="bomb").at(*self.AT))
        self.assertEqual(b.blocks_set, 0)

    def test_the_twin_is_refused_at_static_in_all_eight_frames(self):
        """Its repeater stands on the lower fan, which no repeater stands
        on: the footing audit refuses it, nothing written."""
        made = door()
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                directory, save = self.scene()
                placed = made.twin().turned(frame)
                b = Builder(save)
                save.save()
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused) as caught:
                    b.machine(placed, proof="static")
                repeater = placed.world_cell(HIGH_FAN)
                words = str(caught.exception)
                self.assertTrue(words.startswith(
                    "machine 'painting door, its upper fan a repeater on "
                    "nothing' would leave a block the game will not keep or "
                    "nobody can open: "), words)
                self.assertIn(f"{repeater}: minecraft:repeater[", words)
                self.assertIn("a repeater needs a rigid top under it", words)
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)

    def test_something_built_where_a_fan_goes_is_refused(self):
        """Glass somebody set in the doorway is theirs: the writer takes it
        out only with ``overwrite=True``, and writes nothing."""
        made = door()
        _, save = self.scene()
        placed = made.at(*self.AT)
        fan = placed.world_cell(LOW_FAN)
        save.set_block(*fan, "minecraft:glass")
        b = Builder(save)
        with self.assertRaises(Refused) as caught:
            b.machine(placed, proof="static")
        self.assertEqual(str(caught.exception), (
            f"machine 'painting door' cannot be written: {fan} holds "
            f"minecraft:glass, where the machine needs {FAN}: pass "
            f"overwrite=True to write over it. Nothing was written"))
        self.assertEqual(b.blocks_set, 0)


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(gallery.__all__, ["PaintingDoor"])


if __name__ == "__main__":
    unittest.main()
