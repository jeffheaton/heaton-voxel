"""HiddenDoor: the catalog's "bookshelf door", a niche in a wall face that
two sticky pistons fill from behind (``craft/build/machines/hidden.py``).

* ``RuleTests`` hold the rule as a value: the twenty-three cells of the
  design's table (``core-set/group2/DESIGN.md`` 4.2), pinned by the layout
  digest of the scratch prototype that ran in the game on 2026-11-30, its
  twin differing in the lower piston alone, its port, net, volume, strokes
  and casing roles, what it refuses as it is made, and the scenario the
  game is asked, step for step.
* ``FrameTests`` hold its eight turns: eight layouts, one rule.
* ``MotionTests`` hold the motion check over it and its twin, and
  ``HiddenDoor.passage`` over the stone scene, whole and broken.
* ``WriterTests`` hold ``Builder.machine`` over it: written at ``run``
  under a verdict table made here (``Builder(verdicts=)``), set into the
  ground with ``dig=True``, in all eight frames, both pistons' reach named
  not judged; and refused at ``proof="static"``, naming the net.

Nothing here reads a shipped verdict: the writer's tests patch the shipped
tables empty, as ``tests/test_machine.py``'s ``WriterCase`` does, so a run
of the game that vendors the ``entrances`` family moves nothing here. What
the rule and its refusals say is this library's own text, pinned as
written; which blocks it refuses is the generated facts'.
"""

from __future__ import annotations

import copy
import os
import pickle
import sys
import unittest
from types import MappingProxyType
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.blocks import (  # noqa: E402
    BLOCK_BIOMES_DATA_VERSION,
    BlockState,
)
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import hidden, proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
    Stroke,
)
from heaton_voxel.craft.build.machines.hidden import HiddenDoor  # noqa: E402
from heaton_voxel.craft.build.machines.pistons import PistonDoor  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    FRAMES,
    Expect,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    motion_check,
)
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError, TagString  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: Where a placement is laid: no origin is special.
ORIGIN = (-41, 70, 12)

AIR = "minecraft:air"
STONE = "minecraft:stone"
SHELF = "minecraft:bookshelf"
DIRT = "minecraft:dirt"
STICKY_EAST = "minecraft:sticky_piston[extended=false,facing=east]"
PLAIN_EAST = "minecraft:piston[extended=false,facing=east]"
LEVER_OFF = "minecraft:lever[face=wall,facing=north,powered=false]"

#: The named cells, local (across, up, out), designed facing south.
OPENING = ((0, 0, 0), (0, 1, 0))
SWEEP = ((0, 0, 1), (0, 1, 1))
PISTONS = {"low": (-2, 0, 1), "high": (-2, 1, 1)}
HOMES = {"low": (-1, 0, 1), "high": (-1, 1, 1)}
LEVER, MOUNT, STAND = (-2, 1, -1), (-2, 1, 0), (-2, -1, -2)
NEAR, FAR = (0, -1, -2), (0, -1, 3)

#: The table's cells: the sill, (-2..1, -1, 0..1), and the face,
#: (-2..1, 0..2, 0) less the opening.
SILL = tuple((across, -1, out) for across in range(-2, 2) for out in (0, 1))
FACE = tuple((across, up, 0) for across in range(-2, 2) for up in range(3)
             if (across, up, 0) not in OPENING)

#: What the game ran: the layout digest of the design's scratch prototype
#: (``core-set/group2/proto/small.py``, ``hidden()`` and ``hidden(...,
#: False)``), which a development run held in all eight frames, and its
#: twin failed in every one, on 2026-11-30. A change to either is a layout
#: the game has not run.
LAYOUT_DIGEST = ("2dd3f2fdd52dd4878501e4c6033af5ae"
                 "7997d7b5a177f4af5b65936554a38465")
TWIN_DIGEST = ("cb38fa1f135882132720b8c078e51657"
               "d7e78af660ef95f043e84d710aaaeac9")

#: The prototype's ``toggle`` for bookshelf leaves (``Scenario.digest``).
TOGGLE_DIGEST = ("8eb1e15b9b73c80d6f99e4059bf55169"
                 "5befd6ac548282b788e3a1123b21a5fe")


def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


def local_cells(face: str = SHELF, leaf: str = SHELF, casing: str = STONE,
                low: str = STICKY_EAST) -> dict:
    """The twenty-three local cells of the design's table, as state
    text."""
    cells = dict.fromkeys(SILL, casing)
    cells.update(dict.fromkeys(FACE, face))
    cells.update({PISTONS["low"]: low, PISTONS["high"]: STICKY_EAST,
                  HOMES["low"]: leaf, HOMES["high"]: leaf,
                  LEVER: LEVER_OFF})
    return cells


def toggle(leaf: str = SHELF) -> Scenario:
    """The door's one scenario, written out again by hand, step for step,
    as the prototype ran it."""
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Use(LEVER), Wait(1), Snapshot("mid"),
        Expect((0, 1, 1), block="minecraft:moving_piston"),
        Still(timeout=20, name="closed"),
        Expect((0, 0, 1), block=leaf), Expect((0, 1, 1), block=leaf),
        Expect((-2, 0, 1), {"extended": "true"}),
        Expect((-2, 1, 1), {"extended": "true"}),
        Snapshot("shut"),
        Use(LEVER), Still(timeout=20, name="opened"),
        Expect((0, 0, 1), block=AIR), Expect((0, 1, 1), block=AIR),
        Expect((-1, 0, 1), block=leaf), Expect((-1, 1, 1), block=leaf),
        Unchanged("rest", name="restored"), Snapshot("back"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def frames(origin=ORIGIN) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def door(face=SHELF, leaf=SHELF, casing=STONE) -> HiddenDoor:
    return HiddenDoor(face=face, leaf=leaf, casing=casing)


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    DOOR = door()

    def refused(self, words: str, **given):
        """Assert ``HiddenDoor(**given)`` is an ``NBTError`` in exactly
        ``words``."""
        for name, value in (("face", SHELF), ("leaf", SHELF),
                            ("casing", STONE)):
            given.setdefault(name, value)
        with self.assertRaises(NBTError) as caught:
            HiddenDoor(**given)
        self.assertEqual(str(caught.exception), words)

    # -- what it lays --------------------------------------------------------

    def test_the_door_lays_the_twenty_three_cells_of_its_table(self):
        made = self.DOOR.circuit()
        self.assertIsInstance(made, Circuit)
        self.assertIsNone(made.frame)
        self.assertEqual(made.name, "hidden door")
        self.assertEqual(len(made), 23)
        self.assertSequencesEqual(texts(made.blocks),
                                  sorted(local_cells().items()))
        self.assertEqual(dict(made.block_entities), {})
        self.assertEqual(dict(made.occupants), {})
        self.assertEqual(made.layout_format, 1)

    def test_its_layout_is_the_prototypes_that_ran(self):
        self.assertEqual(self.DOOR.circuit().layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(self.DOOR.twin().layout_digest(), TWIN_DIGEST)

    def test_its_port_net_volume_strokes_and_casing_roles(self):
        made = self.DOOR.circuit()
        self.assertEqual(dict(made.ports), {
            "switch": Port("switch", LEVER, "north", "hand", STAND)})
        self.assertEqual(made.nets, (Net(
            "switch", (LEVER,), (PISTONS["low"], PISTONS["high"]), None,
            "signal"),))
        volume = dict.fromkeys(SWEEP, "sweep")
        for up in (0, 1):
            for out in (-1, 0, 2):
                volume[(0, up, out)] = "access"
        self.assertEqual(dict(made.volume), volume)
        # A circuit keeps its strokes in name order.
        self.assertEqual(made.strokes, (
            Stroke("high", PISTONS["high"], (HOMES["high"],), True),
            Stroke("low", PISTONS["low"], (HOMES["low"],), True)))
        self.assertEqual(made.roles, {
            **dict.fromkeys(SILL + FACE, "course"),
            **dict.fromkeys(HOMES.values(), "leaf")})
        self.assertEqual(made.casing,
                         frozenset(SILL + FACE + tuple(HOMES.values())))
        self.assertEqual(made.needs, ())
        self.assertFalse(made.destructive)
        # Placed on the floor block (0, 0, 0): local (a, u, o) at
        # (a, u + 1, o). The box runs from the sill to the face's top, and
        # from the lever out to the pistons; the volume takes it out to the
        # access cells behind the sweep: 4 x 4 x 3, and 4 x 4 x 4.
        placed = self.DOOR.at(0, 0, 0)
        self.assertEqual(placed.box(volume=False), ((-2, 0, -1), (1, 3, 1)))
        self.assertEqual(placed.box(), ((-2, 0, -1), (1, 3, 2)))
        self.assertEqual(len(placed.claim()), 31)

    def test_its_named_cells_are_the_parts_they_name(self):
        named = {"OPENING": OPENING, "SWEEP": SWEEP, "LEVER": LEVER,
                 "MOUNT": MOUNT, "STAND": STAND, "NEAR": NEAR, "FAR": FAR}
        for name, value in named.items():
            self.assertEqual(getattr(HiddenDoor, name), value, name)
        self.assertEqual(list(HiddenDoor.PISTONS.items()),
                         list(PISTONS.items()))
        self.assertEqual(list(HiddenDoor.HOMES.items()), list(HOMES.items()))
        self.assertIsInstance(HiddenDoor.PISTONS, MappingProxyType)
        self.assertIsInstance(HiddenDoor.HOMES, MappingProxyType)
        made = self.DOOR.circuit()
        for cell in OPENING + SWEEP:
            self.assertNotIn(cell, made.blocks)
        self.assertEqual(made.blocks[MOUNT], BlockState(SHELF))
        # Each stroke pushes its leaf one cell east into the sweep behind
        # the opening, its arm standing at the leaf's home.
        for name, home in HOMES.items():
            pose = made.pose(name)
            into = (home[0] + 1,) + home[1:]
            self.assertIn(into, SWEEP)
            self.assertEqual(pose[into], BlockState(SHELF), name)
            self.assertEqual(pose[home].name, "minecraft:piston_head", name)
            self.assertEqual(pose[PISTONS[name]].properties["extended"],
                             "true", name)

    def test_the_twin_differs_in_the_lower_pistons_block_alone(self):
        made, twin = self.DOOR.circuit(), self.DOOR.twin()
        self.assertEqual(twin.name, "hidden door, a piston not sticky")
        self.assertSequencesEqual(texts(twin.blocks),
                                  sorted(local_cells(low=PLAIN_EAST).items()))
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]],
                         [PISTONS["low"]])
        self.assertEqual(
            (twin.ports, twin.nets, twin.volume, twin.strokes, twin.casing,
             twin.roles),
            (made.ports, made.nets, made.volume, made.strokes, made.casing,
             made.roles))

    # -- what it takes and refuses -------------------------------------------

    def test_a_face_leaf_and_casing_it_carries_are_taken(self):
        made = door(face="minecraft:oak_planks", leaf="minecraft:glass",
                    casing=BlockState("minecraft:stone_bricks"))
        cells = made.circuit().blocks
        for cell in FACE:
            self.assertEqual(cells[cell], BlockState("minecraft:oak_planks"))
        for cell in HOMES.values():
            self.assertEqual(cells[cell], BlockState("minecraft:glass"))
        for cell in SILL:
            self.assertEqual(cells[cell], BlockState("minecraft:stone_bricks"))
        self.assertEqual((made.face, made.leaf, made.casing),
                         (BlockState("minecraft:oak_planks"),
                          BlockState("minecraft:glass"),
                          BlockState("minecraft:stone_bricks")))

    def test_a_face_that_carries_no_signal_is_refused_by_its_own_row(self):
        """Glass and a top slab pass every row of the role ``course`` and
        conduct nothing (``Facts.conductor``), which the lever's block
        needs."""
        tail = ("it carries no signal, and the lever's power must pass "
                "through the face block it hangs on to the pistons behind "
                "it")
        self.refused(f"HiddenDoor refuses face=minecraft:glass: {tail}",
                     face="minecraft:glass")
        self.refused(f"HiddenDoor refuses face=minecraft:oak_slab"
                     f"[type=top,waterlogged=false]: {tail}",
                     face="minecraft:oak_slab[type=top]")

    def test_a_face_or_casing_the_role_course_refuses_says_why(self):
        words = {
            "minecraft:air": "it is nothing for the run to stand on",
            "minecraft:sand": "it falls where nothing holds it up",
            "minecraft:chest": (
                "minecraft:chest[facing=north,type=single,waterlogged=false]",
                "it holds a block entity"),
        }
        for argument in ("face", "casing"):
            for block, said in words.items():
                written, why = (said if isinstance(said, tuple)
                                else (block, said))
                with self.subTest(argument=argument, block=block):
                    self.refused(f"HiddenDoor refuses {argument}={written}: "
                                 f"{why}", **{argument: block})

    def test_a_leaf_the_role_leaf_refuses_is_refused_in_its_words(self):
        words = {
            "minecraft:obsidian": ("a piston does not push and pull it: its "
                                   "push reaction is IMMOVEABLE "
                                   "(PushReaction)"),
            "minecraft:slime_block": ("it is sticky, and would carry what "
                                      "stands beside it"),
            "minecraft:sand": "it falls where nothing holds it up",
        }
        for leaf, why in words.items():
            with self.subTest(leaf=leaf):
                self.refused(f"HiddenDoor refuses leaf={leaf}: {why}",
                             leaf=leaf)

    def test_what_is_no_plain_block_is_refused_as_parts_are(self):
        self.refused("HiddenDoor refuses casing=minecraft:slime_block: "
                     "Part.block takes a plain block -- casing, a carrier, a "
                     "floor, glass -- and minecraft:slime_block is not one: "
                     "use Part.slime", casing="minecraft:slime_block")

    def test_the_face_then_the_leaf_then_the_casing(self):
        self.refused("HiddenDoor refuses face=minecraft:glass: it carries no "
                     "signal, and the lever's power must pass through the "
                     "face block it hangs on to the pistons behind it",
                     face="minecraft:glass", leaf="minecraft:obsidian",
                     casing="minecraft:sand")
        self.refused("HiddenDoor refuses leaf=minecraft:obsidian: a piston "
                     "does not push and pull it: its push reaction is "
                     "IMMOVEABLE (PushReaction)",
                     leaf="minecraft:obsidian", casing="minecraft:sand")

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        material = Material(STONE)
        stands = {"face": "its lever hangs on",
                  "leaf": "its pistons push behind the opening",
                  "casing": "its face, its pistons and its leaves stand on"}
        given = {"face": SHELF, "leaf": SHELF, "casing": STONE}
        for argument, what in stands.items():
            cases = {
                FROM_PALETTE: (f"HiddenDoor's {argument} is named at the "
                               f"call, not read from a Builder's palette: a "
                               f"machine has no material default, so pass the "
                               f"block's id"),
                None: (f"HiddenDoor's {argument} is None, which names no "
                       f"block: name the block {what}, as "
                       f"{argument}='minecraft:stone'"),
                3: (f"HiddenDoor's {argument} is a block -- an id, a "
                    f"BlockState or (name, properties) -- not 3"),
                (STONE,): (f"HiddenDoor's {argument} is a block -- an id, a "
                           f"BlockState or (name, properties) -- not "
                           f"('minecraft:stone',)"),
            }
            for value, words in cases.items():
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        HiddenDoor(**{**given, argument: value})
                    self.assertEqual(str(caught.exception), words)
            for value, word in ((mix, "is a Mix"),
                                (material, "is a Material")):
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        HiddenDoor(**{**given, argument: value})
                    self.assertIn(word, str(caught.exception))

    def test_a_block_the_game_lacks_or_text_that_does_not_parse(self):
        given = {"face": SHELF, "leaf": SHELF, "casing": STONE}
        for argument in given:
            with self.subTest(argument=argument):
                with self.assertRaises(IllegalBlock):
                    HiddenDoor(**{**given, argument: "minecraft:stne"})
                with self.assertRaises(ValueError):
                    HiddenDoor(**{**given, argument: "minecraft:stone["})

    def test_every_argument_is_named(self):
        with self.assertRaises(TypeError):
            HiddenDoor(SHELF, SHELF, STONE)
        with self.assertRaises(TypeError):
            HiddenDoor(face=SHELF, leaf=SHELF)

    # -- a value -------------------------------------------------------------

    def test_equal_by_face_leaf_and_casing_however_they_are_spelled(self):
        self.assertEqual(door(face=BlockState(SHELF), casing=(STONE, {})),
                         self.DOOR)
        self.assertEqual(hash(door()), hash(self.DOOR))
        self.assertNotEqual(door(face="minecraft:oak_planks"), self.DOOR)
        self.assertNotEqual(door(leaf="minecraft:glass"), self.DOOR)
        self.assertNotEqual(door(casing="minecraft:stone_bricks"), self.DOOR)
        self.assertNotEqual(self.DOOR, PistonDoor(casing=STONE, leaf=SHELF))
        self.assertNotEqual(self.DOOR, SHELF)

    def test_its_repr_names_its_face_leaf_and_casing(self):
        self.assertEqual(repr(self.DOOR),
                         "<HiddenDoor face=minecraft:bookshelf "
                         "leaf=minecraft:bookshelf casing=minecraft:stone>")

    def test_immutable_and_copied_as_itself(self):
        made = door()
        for name in ("face", "leaf", "casing", "_memo"):
            with self.assertRaises(AttributeError):
                setattr(made, name, None)
            with self.assertRaises(AttributeError):
                delattr(made, name)
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        made = door(leaf="minecraft:glass")
        made.circuit()
        again = pickle.loads(pickle.dumps(made))
        self.assertEqual(again, made)
        self.assertEqual(again.circuit(), made.circuit())

    def test_its_circuits_are_built_once_a_value(self):
        self.assertIs(self.DOOR.circuit(), self.DOOR.circuit())
        self.assertIs(self.DOOR.twin(), self.DOOR.twin())

    def test_a_placement_is_the_circuits(self):
        frame = Frame(ORIGIN, "west", mirrored=True)
        self.assertEqual(self.DOOR.turned(frame),
                         self.DOOR.circuit().turned(frame))
        self.assertEqual(self.DOOR.at(*ORIGIN),
                         self.DOOR.circuit().at(*ORIGIN))
        # The origin is the floor block under the opening's low cell: the
        # sill's cell there.
        self.assertEqual(self.DOOR.at(*ORIGIN).world_cell((0, -1, 0)), ORIGIN)

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_toggle_step_for_step(self):
        found, = self.DOOR.scenarios()
        self.assertEqual(found, toggle())
        self.assertEqual(found.steps, toggle().steps)
        self.assertEqual(found.digest(), TOGGLE_DIGEST)
        self.assertEqual(len(found.steps), 21)

    def test_its_poses_are_shut_and_back_and_mid_is_none(self):
        found, = self.DOOR.scenarios()
        self.assertEqual([name for _, _, name in found.poses()],
                         ["shut", "back"])

    def test_the_game_is_asked_that_it_moves(self):
        steps = self.DOOR.scenarios()[0].steps
        mid = steps.index(Snapshot("mid"))
        self.assertEqual(steps[mid - 2:mid], (Use(LEVER), Wait(1)))
        self.assertEqual(steps[mid + 1],
                         Expect((0, 1, 1), block="minecraft:moving_piston"))
        self.assertEqual([(step.name, step.timeout) for step in steps
                          if isinstance(step, Still)],
                         [("closed", 20), ("opened", 20)])

    def test_the_scenario_is_built_for_the_leaf_it_names(self):
        glass = door(leaf="minecraft:glass").scenarios()[0]
        self.assertEqual(glass, toggle("minecraft:glass"))
        self.assertNotEqual(glass, toggle())
        self.assertIs(door(casing="minecraft:stone_bricks").scenarios()[0],
                      self.DOOR.scenarios()[0])

    def test_its_cases_are_the_door_to_pass_and_the_twin_to_fail(self):
        cases = self.DOOR.cases()
        self.assertEqual([(case[0], case[3]) for case in cases],
                         [("hidden_door", "pass"),
                          ("hidden_door_twin", "fail")])
        self.assertEqual(cases[0][1], self.DOOR.circuit())
        self.assertEqual(cases[1][1], self.DOOR.twin())
        for case in cases:
            self.assertEqual(case[2], (toggle(),))


class FrameTests(SequenceAssertions):

    DOOR = door()

    @staticmethod
    def laid(frame: Frame, cell) -> tuple:
        """Where a frame lays a local cell: its origin is the floor block
        under local ``(0, 0, 0)``."""
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_every_frame_lays_the_local_cells_through_it(self):
        for name, made, cells in (
                ("door", self.DOOR.circuit(), local_cells()),
                ("twin", self.DOOR.twin(), local_cells(low=PLAIN_EAST))):
            for frame in frames():
                with self.subTest(circuit=name, frame=frame):
                    expected = sorted(
                        (self.laid(frame, cell),
                         str(frame.state(BlockState.parse(text)).canonical()))
                        for cell, text in cells.items())
                    self.assertSequencesEqual(
                        texts(made.turned(frame).world_cells()), expected)

    def test_eight_layouts_and_one_layout_digest(self):
        """Chiral: a mirror image is no turn of it, so its eight frames
        place eight layouts, each the rule's one layout digest."""
        placed = [self.DOOR.turned(frame) for frame in frames()]
        self.assertEqual({made.layout_digest() for made in placed},
                         {LAYOUT_DIGEST})
        self.assertEqual(len({made.placed_digest() for made in placed}), 8)


class MotionTests(MachineSceneCase):
    """What moves, by the motion check, and who passes, by
    ``HiddenDoor.passage``, which reads the plan laid over the world: the
    same before the door is written and after."""

    DOOR = door()

    #: Where the scenes' doors stand: the floor block under the opening's
    #: low cell, on the scene's stone.
    AT = (8, FLOOR, 8)

    #: The fault words of ``HiddenDoor.passage``, this library's own.
    OPEN = ("with the door open nobody walks through from {near} to {far} "
            "and back")
    SHUT = "with the door shut a walk passes from {near} to {far}"

    def passage(self, frame=None, *, prepare=None, made=None) -> tuple:
        """``(faults, placed)``: the door placed by ``frame`` (facing south
        at :data:`AT` unless told) and ``passage`` over a fresh scene,
        ``prepare(save, placed)`` having shaped it first."""
        rule = made or self.DOOR
        placed = rule.circuit().turned(frame or Frame(self.AT, "south"))
        _, save = self.scene()
        if prepare is not None:
            prepare(save, placed)
        return rule.passage(placed, save), placed

    @staticmethod
    def words(template: str, placed) -> str:
        return template.format(near=placed.world_cell(NEAR),
                               far=placed.world_cell(FAR))

    def test_the_door_moves_what_it_declares(self):
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.DOOR.turned(frame)
                found = motion_check(placed)
                self.assertEqual(
                    (found.faults, found.unjudged, found.poses, found.swept),
                    ((), (), (("high", "rest"), ("low", "rest")),
                     frozenset(placed.world_cell(cell)
                               for cell in SWEEP + tuple(HOMES.values()))))

    def test_the_twin_names_low_not_coming_back(self):
        """In every frame, the one fault of the stroke ``low``, said of the
        first of its two cells that differ, in world order: the leaf's home
        left empty, or the sweep cell behind the opening left holding it."""
        prefix = "stroke 'low' does not come back as its rule declares: "
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.DOOR.twin().turned(frame)
                home = placed.world_cell(HOMES["low"])
                left = placed.world_cell(SWEEP[0])
                said = {home: (f"{prefix}pulled back, {home} holds {AIR}, "
                               f"where its rest has {SHELF}"),
                        left: (f"{prefix}pulled back, {left} holds {SHELF}, "
                               f"where its rest has nothing")}
                found = motion_check(placed)
                self.assertEqual(found.faults, (said[min(said)],))
                self.assertEqual(found.unjudged, ())

    def test_on_flat_stone_it_passes_open_and_not_shut(self):
        """In every frame, and for the twin, whose shut pose is the door's:
        open, a walk passes the opening and comes back with no jump; shut,
        not even a jump passes it -- ``[]``, the same with the door written
        as before it."""
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                faults, _ = self.passage(frame)
                self.assertEqual(faults, [])
        twin = self.DOOR.twin().turned(Frame(self.AT, "south"))
        _, save = self.scene()
        self.assertEqual(self.DOOR.passage(twin, save), [])
        placed = self.DOOR.turned(Frame(self.AT, "south"))
        for cell in placed.world_volume():
            save.set_block(*cell, AIR)
        for cell, state in placed.world_cells().items():
            save.set_block(*cell, state)
        self.assertEqual(self.DOOR.passage(placed, save), [])

    def test_a_block_over_the_far_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((0, 0, 3)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_nobody_standing_on_the_near_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((0, 0, -2)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_far_floor_reached_with_no_way_back_is_the_first(self):
        """An iron door nothing opens over the near floor: a walk steps out
        of it and through the opening, and nothing lets it back in."""
        def one_way(save, placed):
            x, y, z = placed.world_cell(NEAR)
            save.set_block(x, y + 1, z, "minecraft:iron_door[facing=north,"
                           "half=lower,hinge=left,open=false,powered=false]")
            save.set_block(x, y + 2, z, "minecraft:iron_door[facing=north,"
                           "half=upper,hinge=left,open=false,powered=false]")

        faults, placed = self.passage(prepare=one_way)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_gap_in_the_floor_before_the_opening_is_the_first(self):
        """A hole in the floor before the opening: its bottom is under the
        walk's box, so the walk has nowhere to land in it and is cut,
        jump or none -- the first fault alone, the shut door none. It says
        nothing of the jump; the next test pins that."""
        def gap(save, placed):
            save.set_block(*placed.world_cell((0, -1, -1)), AIR)

        faults, placed = self.passage(prepare=gap)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_the_open_walk_takes_no_jump_and_the_shut_one_any(self):
        """No scene in the one column tells a jump from none: the volume
        lays ``out`` -1 to 2 as air over the floor, the sill holds ``out``
        0 and 1 at ``up`` -1, and a block over :attr:`NEAR` or :attr:`FAR`
        leaves nowhere to stand, so every floor a walk meets is at ``up``
        -1 or under the box, and no step rises a block. So the two flags
        are pinned by the calls themselves: the open walk with
        ``allow_jump=False``, the shut one with ``allow_jump=True``."""
        survey = sys.modules["heaton_voxel.craft.survey"]
        calls = []
        real = survey.reachable

        def recorded(*args, **kwargs):
            calls.append(kwargs.get("allow_jump"))
            return real(*args, **kwargs)

        with mock.patch.object(survey, "reachable", recorded):
            faults, _ = self.passage()
        self.assertEqual(faults, [])
        self.assertEqual(calls, [False, True])

    def test_the_circuits_own_cells_are_laid_over_the_world(self):
        """Air where the sill goes, under the opening and the sweep, before
        the door is written: ``passage`` lays the circuit's own cells over
        the world, so the walk crosses the sill it will have."""
        def no_sill(save, placed):
            for cell in ((0, -1, 0), (0, -1, 1)):
                save.set_block(*placed.world_cell(cell), AIR)

        faults, _ = self.passage(prepare=no_sill)
        self.assertEqual(faults, [])

    def test_a_casing_nobody_stands_on_is_the_first(self):
        """The role ``course`` asks nothing of a sill's top, so a casing of
        light blocks is taken; nobody crosses it, and ``passage`` says so
        of the open walk."""
        light = door(casing="minecraft:light")
        faults, placed = self.passage(made=light)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_door_set_into_a_wall_reads_its_volume_as_air(self):
        """Stone in the opening and in its access and sweep cells, as in a
        wall the door is to be set into: ``passage`` lays the volume as
        air, so the walk is the one the written door will have."""
        def walled(save, placed):
            for cell in placed.world_volume():
                save.set_block(*cell, STONE)

        faults, _ = self.passage(prepare=walled)
        self.assertEqual(faults, [])

    def test_a_leaf_a_walker_passes_through_is_the_second(self):
        """The role ``leaf`` asks nothing of a leaf's collision, so a door
        of powder snow leaves is taken and its motion check finds no fault;
        shut, its leaves stop nobody, and ``passage`` says so."""
        snow = door(leaf="minecraft:powder_snow")
        placed = snow.turned(Frame(self.AT, "south"))
        self.assertEqual(motion_check(placed).faults, ())
        faults, placed = self.passage(made=snow)
        self.assertEqual(faults, [self.words(self.SHUT, placed)])

    def test_a_box_over_a_chunk_only_partly_generated_is_refused(self):
        placed = self.DOOR.turned(Frame(self.AT, "south"))
        _, save = self.scene()
        x, _, z = placed.world_cell(NEAR)
        chunk = save.dimension().chunk(x >> 4, z >> 4)
        chunk.data[_status_key(chunk)] = TagString("minecraft:features")
        with self.assertRaises(NBTError) as caught:
            self.DOOR.passage(placed, save)
        self.assertEqual(
            str(caught.exception),
            f"passage walks blocks that are not there yet, which it would "
            f"read as air: chunk ({x >> 4}, {z >> 4}) is only partly "
            f"generated (minecraft:features)")

    def test_a_box_over_chunks_that_are_not_there_is_refused(self):
        _, save = self.scene()
        with self.assertRaises(NBTError) as caught:
            self.DOOR.passage(self.DOOR.at(100000, FLOOR, 8), save)
        self.assertEqual(
            str(caught.exception),
            "passage walks blocks that are not there yet, which it would "
            "read as air: chunk (6250, 0) has never been generated")

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        for given in (door(leaf="minecraft:glass").at(*self.AT),
                      PistonDoor(casing=STONE, leaf=SHELF).at(*self.AT),
                      "a door"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    self.DOOR.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <HiddenDoor "
                    "face=minecraft:bookshelf leaf=minecraft:bookshelf "
                    "casing=minecraft:stone>"), str(caught.exception))


#: The words the writer names a piston's reach not judged in, by the
#: piston's world cell, the other's and the lever's: the static model's own,
#: either that the other may travel as the circuit settles, or -- for the
#: lower piston where the frame sets its update order so -- that which of
#: the two moves first is the game's order, which the model does not follow.
_REACH = ("net switch: {piston}: whether the net reaches the piston at "
          "{piston} is not judged: another piston of the machine's, at "
          "{other}, may travel as the circuit settles")
_ORDER = ("net switch: {piston}: whether throwing the lever at {lever} "
          "changes the sticky piston at {piston} cannot be said: whether the "
          "piston at {piston} moves reads cells the piston at {other} moves "
          "in the same round")


class WriterTests(MachineSceneCase):
    """``Builder.machine`` over the door, the shipped verdict, play and
    class tables patched empty: written at ``run`` under a table made here,
    and refused at ``proof="static"``."""

    DOOR = door()

    #: Where the door stands: the floor block under the opening's low cell,
    #: on the scene's top course, at an interior site in every frame.
    AT = (20, FLOOR, 20)

    def setUp(self):
        super().setUp()
        for name in ("VERDICTS", "PLAYED", "CLASSES"):
            patcher = mock.patch.object(proven, name, {}, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def table(self) -> dict:
        """A pass of ``toggle`` for the door at each of the eight frames,
        over every class, each pinned to its turned layout's own digest, as
        a run of the game would pin it."""
        made = self.DOOR.circuit()
        scenario, = self.DOOR.scenarios()
        found = []
        for facing, mirrored in FRAMES:
            turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
            found.append(proven.Verdict(
                facing=facing, mirrored=mirrored, outcome="pass",
                classes=proven.ALL_CLASSES, seams=frozenset(),
                positional=True, scenarios=("toggle",),
                scenario_digests=(scenario.digest(),), failed=None,
                rule="hidden_door", family="entrances",
                placed=turned.placed_digest(), deterministic=True,
                launches=2, repeats=5, game=proven.GAME_VERSION,
                data_version=proven.DATA_VERSION))
        return {made.layout_digest(): tuple(found)}

    @staticmethod
    def reach(placed) -> list:
        """For the lower piston and then the upper, the words that name its
        reach not judged: each a tuple of the forms it may take."""
        low, high = (placed.world_cell(PISTONS[name]) for name in PISTONS)
        lever = placed.world_cell(LEVER)
        return [(_REACH.format(piston=low, other=high),
                 _ORDER.format(piston=low, other=high, lever=lever)),
                (_REACH.format(piston=high, other=low),
                 _ORDER.format(piston=high, other=low, lever=lever))]

    def assertNamesReach(self, entries, placed):
        """``entries`` are two, the lower piston's reach and the upper's,
        each said not judged in one of the static model's forms."""
        self.assertEqual(len(entries), 2, entries)
        for entry, forms in zip(entries, self.reach(placed)):
            self.assertTrue(entry.startswith(forms), entry)

    @staticmethod
    def doorstep(placed) -> tuple:
        """The floor block one out from the lever's stand, which the walk
        to the lever starts from."""
        return placed.world_cell((-2, -1, -3))

    def test_it_is_written_at_run_dug_in_in_all_eight_frames(self):
        """Its sill set into the ground -- dirt there, taken by ``dig=True``
        -- in each frame: written at ``run`` at the site's class, every
        cell as planned, both strokes at rest, and each piston's reach
        named not judged, beside the writer's own lines; ``finish()`` finds
        no fault, finds it at rest, and names the same two."""
        table = self.table()
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = self.DOOR.turned(frame)
                low, high = placed.box(volume=False)
                size = tuple(top - bottom + 1
                             for bottom, top in zip(low, high))
                index = site_class(low, size)
                self.assertIsNotNone(index, "an interior site")
                for cell in SILL:
                    save.set_block(*placed.world_cell(cell), DIRT)
                b = Builder(save, verdicts=table)
                result = b.machine(placed, dig=True,
                                   doorstep=self.doorstep(placed))
                self.assertEqual(
                    (result.proof.level, result.proof.site_class,
                     result.proof.digest),
                    ("run", index, LAYOUT_DIGEST), str(result.proof))
                self.assertEqual((result.written, result.already,
                                  result.cleared, result.removed),
                                 (23, 0, 0, {DIRT: 8}))
                self.assertEqual(result.strokes,
                                 (("high", "rest"), ("low", "rest")))
                self.assertNamesReach(
                    [entry for entry in result.unjudged
                     if entry.startswith("net switch: ")], placed)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                finished = b.finish()
                self.assertEqual(
                    (finished.machines, finished.machines_not_at_rest,
                     finished.machines_checked), ([], [], 1))
                head = "machine 'hidden door': not judged: "
                for said in finished.machines_unjudged:
                    self.assertTrue(said.startswith(head), said)
                self.assertNamesReach(
                    [said[len(head):] for said in finished.machines_unjudged],
                    placed)
                self.assertEqual(self.DOOR.passage(placed, save), [])

    def test_without_dig_the_ground_under_it_is_refused(self):
        _, save = self.scene()
        placed = self.DOOR.at(*self.AT)
        for cell in SILL:
            save.set_block(*placed.world_cell(cell), DIRT)
        b = Builder(save, verdicts=self.table())
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=self.doorstep(placed))
        self.assertIn("8 cells are taken", str(caught.exception))
        self.assertIn("pass dig=True to set it into the ground",
                      str(caught.exception))
        self.assertEqual(b.blocks_set, 0)

    def test_at_static_it_is_refused_naming_its_net_not_judged(self):
        """With no game's run, both pistons' reach is not judged, and so a
        fault: refused at ``proof="static"`` in every frame, both named,
        nothing written."""
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                directory, save = self.scene()
                placed = self.DOOR.turned(frame)
                b = Builder(save)
                save.save()
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused) as caught:
                    b.machine(placed, proof="static", dig=True,
                              doorstep=self.doorstep(placed))
                said = str(caught.exception)
                self.assertTrue(said.startswith(
                    "machine 'hidden door' would not be wired as its rule "
                    "says -- 2 faults, first: not judged, and the game has "
                    "not run this layout: net switch: "), said)
                head = "not judged, and the game has not run this layout: "
                for fault in caught.exception.faults:
                    self.assertTrue(fault.startswith(head), fault)
                self.assertNamesReach(
                    [fault[len(head):] for fault in caught.exception.faults],
                    placed)
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)

    def test_the_twin_is_refused_by_its_low_stroke_whatever_a_table_says(self):
        """The twin under a table made here that says it passed: the net is
        then the game's, and the writer's motion check refuses it, the
        stroke ``low`` not coming back, nothing written."""
        directory, save = self.scene()
        twin = self.DOOR.twin()
        table = {twin.layout_digest(): tuple(
            verdict._replace(placed=twin.turned(Frame(
                (0, 0, 0), verdict.facing,
                mirrored=verdict.mirrored)).placed_digest())
            for verdict in self.table()[LAYOUT_DIGEST])}
        placed = twin.at(*self.AT)
        b = Builder(save, verdicts=table)
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=self.doorstep(placed))
        home = placed.world_cell(HOMES["low"])
        self.assertEqual(
            str(caught.exception),
            f"machine 'hidden door, a piston not sticky' cannot be written: "
            f"its pistons would not move as its rule says -- stroke 'low' "
            f"does not come back as its rule declares: pulled back, {home} "
            f"holds {AIR}, where its rest has {SHELF}. Nothing was written")
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


class ExportTests(unittest.TestCase):

    def test_the_module_exports_its_rule(self):
        self.assertEqual(hidden.__all__, ["HiddenDoor"])


if __name__ == "__main__":
    unittest.main()
