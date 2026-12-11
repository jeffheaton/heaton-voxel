"""Tests for craft.build.machines.pistons' ``PistonDoor``: a doorway two wide
and two high shut by four sticky pistons, and its twin.

A piston door is two stacked pairs of sticky pistons either side of a
doorway, the upper piston of each pair under a lintel line of dust the
lever powers through its post, the lower one powered by quasi-connectivity
alone; open at rest, the lever shuts it. Its twin is the same parts with
the low west piston not sticky, built to fail. What it lays is written out
here literally -- its thirty-one cells, its port, net, volume and strokes,
its layout text and digest, its scenario -- never read back from the code
under test, so a change to any of them, which reruns its family in the
game, fails here by name.

Nothing here reads a verdict: every test runs from the rule and the stone
scenes of ``tests/machine_scene.py`` alone. What the game answered for the
door is held where its family's fixture is.

* ``RuleTests`` hold the rule as a value: its cells against the table of
  its docstring, its layout text and digest and its twin's, its port, net,
  volume, strokes and casing marks; the twin differing in the low west
  piston's block alone; its size, 2 by 2, 3 by 3 and 4 by 4 refused
  naming their own rules and every other naming M2;
  every refusal of a casing and of a leaf in its words, the role's row
  said before the door's own; its value semantics; and its scenario,
  ``toggle``, step for step, the mid-stroke ``Expect`` kept, its two poses
  ``shut`` and ``back``, and its cases.
* ``FrameTests`` hold its eight frames: each lays the local cells through
  the frame, its port, net, volume and strokes moving with them; the eight
  are eight layouts and one layout digest; the identity of the layout text;
  the schematic route, each case positional; and the feed by the static
  signal model, the oracle here: every piston powered with the lever
  thrown and none at rest, each upper piston by the lintel block over it,
  each lower one by quasi-connectivity alone.
* ``MotionTests`` hold what moves and who passes: the motion check of the
  door, no fault, and of the twin, ``low_left`` not coming back; and
  ``passage`` over the stone scene: ``[]`` in all eight frames and for the
  twin; a block over the far floor, the first fault alone; a block over
  the near floor, the first and nothing more; an iron door nothing opens
  over the near floor, reached and stranded, the first; the doorway and
  its access cells filled with stone, the circuit's volume laid as air
  over them, ``[]``; a leaf of powder snow, which a walker passes through,
  the second; chunks that are not there and a chunk
  only partly generated, an ``NBTError`` naming them; and anything but a
  placed circuit of the value, an ``NBTError``.
"""

from __future__ import annotations

import copy
import hashlib
import os
import pickle
import sys
import unittest
from types import MappingProxyType

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import (  # noqa: E402
    BLOCK_BIOMES_DATA_VERSION,
    BlockState,
)
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build.machines import pistons  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
    Stroke,
)
from heaton_voxel.craft.build.machines.pistons import (  # noqa: E402
    PistonDoor,
    RetractableBridge,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    compile_cases,
    Expect,
    FRAMES,
    Scenario,
    schematic_digest,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    MotionCheck,
    motion_check,
)
from heaton_voxel.craft.errors import IllegalBlock  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError, TagString  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: Where a placement is laid: no origin is special.
ORIGIN = (-41, 70, 12)

#: The DataVersion its schematics are written at: 26.3's.
DATA_VERSION = 5023

AIR = "minecraft:air"
STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"
STICKY_EAST = "minecraft:sticky_piston[extended=false,facing=east]"
STICKY_WEST = "minecraft:sticky_piston[extended=false,facing=west]"
PLAIN_EAST = "minecraft:piston[extended=false,facing=east]"
LEVER_OFF = "minecraft:lever[face=wall,facing=south,powered=false]"
#: The post's dust climbs east to the lintel line; the lintel's runs east
#: and west along it.
POST_WIRE = ("minecraft:redstone_wire[east=up,north=none,power=0,"
             "south=none,west=side]")
LINE_WIRE = ("minecraft:redstone_wire[east=side,north=none,power=0,"
             "south=none,west=side]")

#: The named cells, local (across, up, out), designed facing south.
DOORWAY = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
PISTONS = {"low_left": (-2, 0, 0), "high_left": (-2, 1, 0),
           "low_right": (3, 0, 0), "high_right": (3, 1, 0)}
HOMES = {"low_left": (-1, 0, 0), "high_left": (-1, 1, 0),
         "low_right": (2, 0, 0), "high_right": (2, 1, 0)}
LEVER, POST_DUST, STAND = (-3, 1, 1), (-3, 2, 0), (-3, -1, 2)
NEAR, FAR = (0, -1, -2), (0, -1, 2)

#: The fifteen casing cells: the sill, the post and the lintel.
CASING = (tuple((across, -1, 0) for across in range(-3, 4))
          + ((-3, 0, 0), (-3, 1, 0))
          + tuple((across, 2, 0) for across in range(-2, 4)))

#: The lintel line's dust.
LINE = tuple((across, 3, 0) for across in range(-2, 4))


def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


def local_cells(casing: str = STONE, leaf: str = SMOOTH,
                low_left: str = STICKY_EAST) -> dict:
    """The thirty-one local cells of the door's table, as state text."""
    cells = {cell: casing for cell in CASING}
    cells.update({home: leaf for home in HOMES.values()})
    cells.update({PISTONS["low_left"]: low_left,
                  PISTONS["high_left"]: STICKY_EAST,
                  PISTONS["low_right"]: STICKY_WEST,
                  PISTONS["high_right"]: STICKY_WEST,
                  LEVER: LEVER_OFF, POST_DUST: POST_WIRE})
    cells.update(dict.fromkeys(LINE, LINE_WIRE))
    return cells


#: The layout text of the door on stone with smooth-stone leaves, written
#: out by hand from the table: format 1, size 7 x 5 x 2, every cell less
#: the box's low corner (-3, -1, 0), in (y, z, x) order.
LAYOUT_TEXT = "".join(
    ["heaton-voxel circuit layout 1\n", "size 7 5 2\n"]
    + [f"{x} 0 0 {STONE}\n" for x in range(7)]
    + [f"0 1 0 {STONE}\n", f"1 1 0 {STICKY_EAST}\n", f"2 1 0 {SMOOTH}\n",
       f"5 1 0 {SMOOTH}\n", f"6 1 0 {STICKY_WEST}\n"]
    + [f"0 2 0 {STONE}\n", f"1 2 0 {STICKY_EAST}\n", f"2 2 0 {SMOOTH}\n",
       f"5 2 0 {SMOOTH}\n", f"6 2 0 {STICKY_WEST}\n", f"0 2 1 {LEVER_OFF}\n"]
    + [f"0 3 0 {POST_WIRE}\n"] + [f"{x} 3 0 {STONE}\n" for x in range(1, 7)]
    + [f"{x} 4 0 {LINE_WIRE}\n" for x in range(1, 7)])

#: What the game's verdicts for it will be pinned to, and its twin's. A
#: change to either reruns the doors family in the game. The door's is the
#: layout the design's review built cell for cell and ran on 2026-11-29.
LAYOUT_DIGEST = ("9eeab31cc27b550884305a2898fa6c68"
                 "07535aecf10a0ec2ca65b4efb0060e45")
TWIN_DIGEST = ("bb4c93bf6b3ae69bd14dd479184eb01d"
               "49f95c3fc543c71eeef52675e641d3f0")

#: The digest of toggle's steps for smooth-stone leaves
#: (``Scenario.digest``): a change to the scenario reruns the family too.
TOGGLE_DIGEST = ("8a0b2399d4bd9878cb82ed70b3884dd2"
                 "51e704f2c4454e8cc257d9e47157e9b6")


def toggle(leaf: str = SMOOTH) -> Scenario:
    """The door's one scenario, written out again by hand, step for step,
    from ``PistonDoor.scenarios``' docstring."""
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Use(LEVER), Wait(1), Snapshot("mid"),
        Expect((0, 1, 0), block="minecraft:moving_piston"),
        Still(timeout=20, name="closed"),
        Expect((0, 0, 0), block=leaf), Expect((0, 1, 0), block=leaf),
        Expect((1, 0, 0), block=leaf), Expect((1, 1, 0), block=leaf),
        Expect((-2, 0, 0), {"extended": "true"}),
        Expect((-2, 1, 0), {"extended": "true"}),
        Expect((3, 0, 0), {"extended": "true"}),
        Expect((3, 1, 0), {"extended": "true"}),
        Snapshot("shut"),
        Use(LEVER), Still(timeout=20, name="opened"),
        Expect((0, 0, 0), block=AIR), Expect((0, 1, 0), block=AIR),
        Expect((1, 0, 0), block=AIR), Expect((1, 1, 0), block=AIR),
        Expect((-1, 0, 0), block=leaf), Expect((-1, 1, 0), block=leaf),
        Expect((2, 0, 0), block=leaf), Expect((2, 1, 0), block=leaf),
        Unchanged("rest", name="restored"), Snapshot("back"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def frames(origin=ORIGIN) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def door(casing=STONE, leaf=SMOOTH, width=2, height=2) -> PistonDoor:
    return PistonDoor(width, height, casing=casing, leaf=leaf)


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks.

    The words of every refusal are this library's own text, pinned here as
    written; which blocks it refuses is the generated facts', each test
    saying which row."""

    DOOR = door()

    def refused(self, words: str, **given):
        """Assert ``PistonDoor(**given)`` is an ``NBTError`` in exactly
        ``words``."""
        given.setdefault("casing", STONE)
        given.setdefault("leaf", SMOOTH)
        with self.assertRaises(NBTError) as caught:
            PistonDoor(**given)
        self.assertEqual(str(caught.exception), words)

    # -- what it lays --------------------------------------------------------

    def test_the_door_lays_the_thirty_one_cells_of_its_table(self):
        made = self.DOOR.circuit()
        self.assertIsInstance(made, Circuit)
        self.assertIsNone(made.frame)
        self.assertEqual(made.name, "piston door 2x2")
        self.assertEqual(len(made), 31)
        self.assertSequencesEqual(texts(made.blocks),
                                  sorted(local_cells().items()))
        self.assertEqual(dict(made.block_entities), {})
        self.assertEqual(dict(made.occupants), {})
        self.assertEqual(made.layout_format, 1)

    def test_its_layout_text_and_digest_are_pinned(self):
        made = self.DOOR.circuit()
        self.assertEqual(made.layout_text(), LAYOUT_TEXT)
        self.assertEqual(
            hashlib.sha256(LAYOUT_TEXT.encode("utf-8")).hexdigest(),
            LAYOUT_DIGEST)
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        twin = self.DOOR.twin()
        self.assertEqual(twin.layout_text(),
                         LAYOUT_TEXT.replace(f"1 1 0 {STICKY_EAST}\n",
                                             f"1 1 0 {PLAIN_EAST}\n"))
        self.assertEqual(twin.layout_digest(), TWIN_DIGEST)

    def test_its_port_net_volume_strokes_and_casing_marks(self):
        made = self.DOOR.circuit()
        self.assertEqual(dict(made.ports), {
            "switch": Port("switch", LEVER, "south", "hand", STAND)})
        self.assertEqual(made.nets, (Net(
            "switch", (LEVER,), ((-2, 0, 0), (-2, 1, 0), (3, 0, 0),
                                 (3, 1, 0)), None, "signal"),))
        volume = dict.fromkeys(DOORWAY, "sweep")
        for across, up, _ in DOORWAY:
            volume[(across, up, -1)] = "access"
            volume[(across, up, 1)] = "access"
        volume[(-3, 3, 0)] = "clear"
        self.assertEqual(dict(made.volume), volume)
        # Declared low_left, high_left, low_right, high_right; a circuit
        # keeps its strokes in name order.
        self.assertEqual(made.strokes, tuple(
            Stroke(name, PISTONS[name], (HOMES[name],), True)
            for name in ("high_left", "high_right", "low_left",
                         "low_right")))
        self.assertEqual(made.casing,
                         frozenset(CASING + tuple(HOMES.values())))
        self.assertEqual(made.roles, {
            **dict.fromkeys(CASING, "line"),
            **dict.fromkeys(HOMES.values(), "leaf")})
        self.assertEqual(made.needs, ())
        self.assertFalse(made.destructive)
        # Placed on the floor block (0, 0, 0): local (a, u, o) at
        # (a, u + 1, o), so the box runs from the sill to the lintel's
        # dust, out to the access cells either side of the doorway, and to
        # the lever without the volume: 7 x 5 x 2.
        placed = self.DOOR.at(0, 0, 0)
        self.assertEqual(placed.box(), ((-3, 0, -1), (3, 4, 1)))
        self.assertEqual(placed.box(volume=False), ((-3, 0, 0), (3, 4, 1)))
        self.assertEqual(len(placed.claim()), 44)

    def test_its_named_cells_are_the_parts_they_name(self):
        named = {"DOORWAY": DOORWAY, "LEVER": LEVER, "POST_DUST": POST_DUST,
                 "STAND": STAND, "NEAR": NEAR, "FAR": FAR}
        for name, value in named.items():
            self.assertEqual(getattr(PistonDoor, name), value, name)
        self.assertEqual(dict(PistonDoor.PISTONS), PISTONS)
        self.assertEqual(list(PistonDoor.PISTONS), list(PISTONS))
        self.assertEqual(dict(PistonDoor.HOMES), HOMES)
        self.assertIsInstance(PistonDoor.PISTONS, MappingProxyType)
        self.assertIsInstance(PistonDoor.HOMES, MappingProxyType)
        self.assertEqual(PistonDoor.SIZES, ((2, 2),))
        made = self.DOOR.circuit()
        for cell in DOORWAY:
            self.assertNotIn(cell, made.blocks)
        # Each stroke pushes its leaf one cell into the doorway, toward
        # the doorway's middle, its arm standing at the leaf's home.
        for name in PISTONS:
            pose = made.pose(name)
            home = HOMES[name]
            into = (home[0] + (1 if home[0] < 0 else -1),) + home[1:]
            self.assertIn(into, DOORWAY)
            self.assertEqual(pose[into], BlockState(SMOOTH), name)
            self.assertEqual(pose[home].name, "minecraft:piston_head", name)
            self.assertEqual(pose[PISTONS[name]].properties["extended"],
                             "true", name)

    def test_the_twin_differs_in_the_low_west_pistons_block_alone(self):
        made, twin = self.DOOR.circuit(), self.DOOR.twin()
        self.assertEqual(twin.name, "piston door 2x2, a piston not sticky")
        self.assertIsNone(twin.frame)
        self.assertSequencesEqual(
            texts(twin.blocks),
            sorted(local_cells(low_left=PLAIN_EAST).items()))
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]],
                         [PISTONS["low_left"]])
        self.assertEqual(
            (twin.ports, twin.nets, twin.volume, twin.strokes, twin.casing,
             twin.roles),
            (made.ports, made.nets, made.volume, made.strokes, made.casing,
             made.roles))

    # -- its size ------------------------------------------------------------

    def test_it_is_built_2_wide_and_2_high(self):
        self.assertEqual((self.DOOR.width, self.DOOR.height), (2, 2))
        self.assertEqual(door(width=2, height=2), self.DOOR)
        self.assertEqual(PistonDoor(casing=STONE, leaf=SMOOTH), self.DOOR)
        for width, height in ((3, 2), (2, 3), (1, 1), (4, 3), (3, 4),
                              (5, 5), (2, 1)):
            with self.subTest(width=width, height=height):
                self.refused(f"PistonDoor is built 2 wide and 2 high: a "
                             f"doorway {width} wide and {height} high comes "
                             f"with the piston doors of M2",
                             width=width, height=height)

    def test_3_wide_and_3_high_names_the_rule_of_its_own(self):
        """The 3x3 door is ``PistonDoor3``, whose layout shares nothing
        with this one's: ``PistonDoor(3, 3)`` refuses naming it, before the
        casing and the leaf are read."""
        words = ("PistonDoor is built 2 wide and 2 high: the doorway 3 wide "
                 "and 3 high is a rule of its own, PistonDoor3(casing=, "
                 "leaf=), from heaton_voxel.craft.build.machines.door3")
        self.refused(words, width=3, height=3)
        self.refused(words, width=3, height=3, casing="minecraft:glass",
                     leaf="minecraft:obsidian")

    def test_4_wide_and_4_high_names_the_rule_of_its_own(self):
        """The 4x4 door is ``PistonDoor4``, whose layout shares nothing
        with this one's: ``PistonDoor(4, 4)`` refuses naming it, before the
        casing and the leaf are read."""
        words = ("PistonDoor is built 2 wide and 2 high: the doorway 4 wide "
                 "and 4 high is a rule of its own, PistonDoor4(casing=, "
                 "leaf=), from heaton_voxel.craft.build.machines.door4")
        self.refused(words, width=4, height=4)
        self.refused(words, width=4, height=4, casing="minecraft:glass",
                     leaf="minecraft:obsidian")

    def test_a_size_that_is_no_whole_number_of_1_or_more_says_so(self):
        for value in (0, -1, 2.0, True, "2", None):
            for name in ("width", "height"):
                with self.subTest(name=name, value=value):
                    self.refused(f"PistonDoor's {name} is a whole number of 1 "
                                 f"or more, the doorway's {name} in blocks, "
                                 f"not {value!r}", **{name: value})

    # -- what it takes and refuses as casing ---------------------------------

    def test_a_casing_that_carries_it_is_taken(self):
        for casing in (STONE, "minecraft:stone_bricks", "minecraft:oak_planks",
                       BlockState(STONE), (STONE, {})):
            with self.subTest(casing=casing):
                made = door(casing=casing)
                name = casing if isinstance(casing, str) else STONE
                self.assertEqual(made.casing, BlockState(name))
                for cell in CASING:
                    self.assertEqual(made.circuit().blocks[cell],
                                     BlockState(name))

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        """Glass and a top slab pass every row of the role ``line`` and
        conduct nothing (``Facts.conductor``), which the post and the
        lintel need."""
        tail = ("it carries no signal, and the lever's power must pass "
                "through the post to its dust, and from the lintel's dust to "
                "the pistons")
        self.refused(f"PistonDoor refuses casing=minecraft:glass: {tail}",
                     casing="minecraft:glass")
        self.refused(f"PistonDoor refuses casing=minecraft:oak_slab"
                     f"[type=top,waterlogged=false]: {tail}",
                     casing="minecraft:oak_slab[type=top]")

    def test_a_casing_the_role_line_refuses_is_refused_in_its_words(self):
        """The rows of the role ``line`` (``casing.unfit``), each named in
        ``PistonDoor``'s words -- the role's row said before the door's
        own, as a hopper, no conductor either, shows."""
        words = {
            "minecraft:air": "it is nothing to stand dust on",
            "minecraft:oak_slab": (
                "minecraft:oak_slab[type=bottom,waterlogged=false]",
                "dust does not stand on it (RedstoneWireBlock.canSurviveOn: "
                "a sturdy top, or a hopper)"),
            "minecraft:hopper": (
                "minecraft:hopper[enabled=true,facing=down]",
                "a floor lever does not stand on it: it needs a full top"),
            "minecraft:redstone_block": ("it gives a signal of its own, which "
                                         "would power the line"),
            "minecraft:sand": "it falls where nothing holds it up",
        }
        for casing, said in words.items():
            written, why = said if isinstance(said, tuple) else (casing, said)
            with self.subTest(casing=casing):
                self.refused(f"PistonDoor refuses casing={written}: {why}",
                             casing=casing)

    def test_a_casing_that_is_no_plain_block_is_refused_as_parts_are(self):
        self.refused("PistonDoor refuses casing=minecraft:slime_block: "
                     "Part.block takes a plain block -- casing, a carrier, a "
                     "floor, glass -- and minecraft:slime_block is not one: "
                     "use Part.slime", casing="minecraft:slime_block")

    # -- what it takes and refuses as leaf -----------------------------------

    def test_a_leaf_it_pushes_is_taken_full_on_top_or_not(self):
        """Nobody walks on a leaf, so unlike the bridge's deck a bottom
        slab is one, beside smooth stone, glass and a log."""
        for leaf in (SMOOTH, "minecraft:glass", "minecraft:oak_log",
                     "minecraft:oak_slab"):
            with self.subTest(leaf=leaf):
                made = door(leaf=leaf)
                for home in HOMES.values():
                    self.assertEqual(made.circuit().blocks[home],
                                     BlockState.parse(leaf).canonical())
        with self.assertRaises(NBTError):
            RetractableBridge(casing=STONE, deck="minecraft:oak_slab")

    def test_a_leaf_the_role_leaf_refuses_is_refused_in_its_words(self):
        words = {
            "minecraft:obsidian": ("a piston does not push and pull it: its "
                                   "push reaction is IMMOVEABLE "
                                   "(PushReaction)"),
            "minecraft:slime_block": ("it is sticky, and would carry what "
                                      "stands beside it"),
            "minecraft:chest": (
                "minecraft:chest[facing=north,type=single,waterlogged=false]",
                "it holds a block entity"),
            "minecraft:sand": "it falls where nothing holds it up",
            "minecraft:torch": ("it stands only where the block under it "
                                "holds it (block_facts.footing), and what the "
                                "stroke moves must stand by itself, wherever "
                                "it is moved"),
        }
        for leaf, said in words.items():
            written, why = said if isinstance(said, tuple) else (leaf, said)
            with self.subTest(leaf=leaf):
                self.refused(f"PistonDoor refuses leaf={written}: {why}",
                             leaf=leaf)

    def test_the_size_then_the_casing_then_the_leaf(self):
        self.refused("PistonDoor is built 2 wide and 2 high: a doorway 3 wide "
                     "and 2 high comes with the piston doors of M2", width=3,
                     casing="minecraft:glass", leaf="minecraft:obsidian")
        self.refused("PistonDoor refuses casing=minecraft:glass: it carries "
                     "no signal, and the lever's power must pass through the "
                     "post to its dust, and from the lintel's dust to the "
                     "pistons", casing="minecraft:glass",
                     leaf="minecraft:obsidian")

    # -- what is no block ----------------------------------------------------

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        material = Material(STONE)
        for argument, stands in (("casing", "its lever and its dust stand on"),
                                 ("leaf", "its pistons push into the "
                                          "doorway")):
            cases = {
                FROM_PALETTE: (f"PistonDoor's {argument} is named at the "
                               f"call, not read from a Builder's palette: a "
                               f"machine has no material default, so pass the "
                               f"block's id"),
                None: (f"PistonDoor's {argument} is None, which names no "
                       f"block: name the block {stands}, as "
                       f"{argument}='minecraft:stone'"),
                3: (f"PistonDoor's {argument} is a block -- an id, a "
                    f"BlockState or (name, properties) -- not 3"),
                (STONE,): (f"PistonDoor's {argument} is a block -- an id, a "
                           f"BlockState or (name, properties) -- not "
                           f"('minecraft:stone',)"),
            }
            for value, words in cases.items():
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        PistonDoor(**{"casing": STONE, "leaf": SMOOTH,
                                      argument: value})
                    self.assertEqual(str(caught.exception), words)
            for value, word in ((mix, "is a Mix"), (material,
                                                    "is a Material")):
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        PistonDoor(**{"casing": STONE, "leaf": SMOOTH,
                                      argument: value})
                    self.assertIn(word, str(caught.exception))

    def test_a_block_the_game_lacks_or_text_that_does_not_parse(self):
        for argument in ("casing", "leaf"):
            with self.subTest(argument=argument):
                with self.assertRaises(IllegalBlock):
                    PistonDoor(**{"casing": STONE, "leaf": SMOOTH,
                                  argument: "minecraft:stne"})
                with self.assertRaises(ValueError):
                    PistonDoor(**{"casing": STONE, "leaf": SMOOTH,
                                  argument: "minecraft:stone["})

    # -- a value -------------------------------------------------------------

    def test_equal_by_size_casing_and_leaf_however_they_are_spelled(self):
        self.assertEqual(door(casing=BlockState(STONE), leaf=(SMOOTH, {})),
                         self.DOOR)
        self.assertEqual(hash(door()), hash(self.DOOR))
        self.assertNotEqual(door(casing="minecraft:stone_bricks"), self.DOOR)
        self.assertNotEqual(door(leaf="minecraft:glass"), self.DOOR)
        self.assertNotEqual(door(leaf="minecraft:bone_block[axis=x]"),
                            door(leaf="minecraft:bone_block"))
        self.assertNotEqual(self.DOOR, RetractableBridge(casing=STONE,
                                                         deck=SMOOTH))
        self.assertNotEqual(self.DOOR, STONE)

    def test_its_repr_names_its_size_casing_and_leaf(self):
        self.assertEqual(repr(self.DOOR),
                         "<PistonDoor 2x2 casing=minecraft:stone "
                         "leaf=minecraft:smooth_stone>")

    def test_immutable_and_copied_as_itself(self):
        made = door()
        for name in ("width", "height", "casing", "leaf", "_memo"):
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
        # The origin is the floor block under the doorway's low west cell:
        # the sill's cell there.
        self.assertEqual(self.DOOR.at(*ORIGIN).world_cell((0, -1, 0)), ORIGIN)

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_toggle_step_for_step(self):
        found, = self.DOOR.scenarios()
        self.assertEqual(found, toggle())
        self.assertEqual(found.steps, toggle().steps)
        self.assertEqual(found.digest(), TOGGLE_DIGEST)
        self.assertEqual(len(found.steps), 29)

    def test_its_poses_are_shut_and_back_and_mid_is_none(self):
        found, = self.DOOR.scenarios()
        self.assertEqual(found.poses(), ((7, 16, "shut"), (18, 28, "back")))
        self.assertNotIn("mid", [name for _, _, name in found.poses()])

    def test_the_game_is_asked_that_it_moves(self):
        """The step straight after ``mid`` holds the upper west doorway
        cell a moving piston, whatever else the run finds: the review's run
        held it in every copy of every frame, so it is kept without a
        condition."""
        steps = self.DOOR.scenarios()[0].steps
        mid = steps.index(Snapshot("mid"))
        self.assertEqual(steps[mid - 2:mid], (Use(LEVER), Wait(1)))
        self.assertEqual(steps[mid + 1],
                         Expect((0, 1, 0), block="minecraft:moving_piston"))
        self.assertIsInstance(steps[mid + 2], Still)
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
                         [("piston_door", "pass"),
                          ("piston_door_twin", "fail")])
        self.assertEqual(cases[0][1], self.DOOR.circuit())
        self.assertEqual(cases[1][1], self.DOOR.twin())
        for case in cases:
            self.assertEqual(case[2], (toggle(),))


class FrameTests(SequenceAssertions):
    """The eight frames, the identity of the layout text in each, the
    schematic route, and the feed by the static signal model."""

    DOOR = door()

    @staticmethod
    def laid(frame: Frame, cell) -> tuple:
        x, y, z = frame.cell(*cell)
        return (x, y + 1, z)

    def test_every_frame_lays_the_local_cells_through_it(self):
        for name, made, cells in (
                ("door", self.DOOR.circuit(), local_cells()),
                ("twin", self.DOOR.twin(),
                 local_cells(low_left=PLAIN_EAST))):
            for frame in frames():
                with self.subTest(circuit=name, frame=frame):
                    placed = made.turned(frame)
                    expected = sorted(
                        (self.laid(frame, cell),
                         str(frame.state(BlockState.parse(text))
                             .canonical()))
                        for cell, text in cells.items())
                    self.assertSequencesEqual(texts(placed.world_cells()),
                                              expected)

    def test_its_port_net_volume_and_strokes_go_with_it(self):
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.DOOR.turned(frame)
                laid = [self.laid(frame, PISTONS[name]) for name in PISTONS]
                self.assertEqual(placed.world_ports(), {
                    "switch": Port("switch", self.laid(frame, LEVER),
                                   frame.heading("south"), "hand",
                                   self.laid(frame, STAND))})
                self.assertEqual(placed.world_nets(), (
                    Net("switch", (self.laid(frame, LEVER),),
                        tuple(sorted(laid)), None, "signal"),))
                self.assertEqual(
                    placed.world_volume(),
                    {self.laid(frame, cell): role
                     for cell, role in self.DOOR.circuit().volume.items()})
                self.assertEqual(placed.world_strokes(), tuple(
                    Stroke(name, self.laid(frame, PISTONS[name]),
                           (self.laid(frame, HOMES[name]),), True)
                    for name in sorted(PISTONS)))

    def test_the_eight_frames_are_eight_layouts_and_one_layout_digest(self):
        """The post stands on one side, so no turn of it is its mirror
        image: no two of the sixteen placed layouts are one, and the south
        frame's is the layout itself."""
        made = [self.DOOR.turned(frame).placed_digest()
                for frame in frames()]
        twin = [self.DOOR.twin().turned(frame).placed_digest()
                for frame in frames()]
        self.assertEqual(len(set(made)), 8)
        self.assertEqual(len(set(twin)), 8)
        self.assertEqual(set(made) & set(twin), set())
        self.assertEqual((made[0], twin[0]), (LAYOUT_DIGEST, TWIN_DIGEST))
        for frame in frames():
            with self.subTest(frame=frame):
                self.assertEqual(self.DOOR.turned(frame).layout_digest(),
                                 LAYOUT_DIGEST)
                self.assertEqual(self.DOOR.twin().turned(frame)
                                 .layout_digest(), TWIN_DIGEST)

    def test_the_identity_of_the_layout_text_in_eight_frames(self):
        for rule in (self.DOOR.circuit(), self.DOOR.twin()):
            with self.subTest(circuit=rule.name, frame=None):
                self.assertEqual(
                    schematic_digest(rule.to_schematic(DATA_VERSION)),
                    rule.layout_digest())
            for frame in frames():
                with self.subTest(circuit=rule.name, frame=frame):
                    placed = rule.turned(frame)
                    self.assertEqual(
                        schematic_digest(placed.to_schematic(DATA_VERSION)),
                        placed.placed_digest())

    def test_the_schematic_route_lays_what_the_circuits_turn_places(self):
        """``scenario.compile_cases`` over the unturned schematic, local
        ``(0, 0, 0)`` at its cell ``(3, 1, 1)`` -- the box's low corner is
        local ``(-3, -1, -1)`` with the access cells before the doorway:
        one case a frame, pinned to the layout digest, its placed layout
        the circuit's own turn, and positional."""
        for case_id, made, scenarios, expect in self.DOOR.cases():
            compiled = compile_cases(case_id, "doors",
                                     made.to_schematic(DATA_VERSION),
                                     scenarios, origin=(3, 1, 1),
                                     expect=expect)
            self.assertEqual(len(compiled), 8)
            for case, (facing, mirrored) in zip(compiled, FRAMES):
                with self.subTest(case=case_id, facing=facing,
                                  mirrored=mirrored):
                    self.assertEqual((case.facing, case.mirrored),
                                     (facing, mirrored))
                    self.assertEqual(case.pin, made.layout_digest())
                    self.assertEqual(case.placed, made.turned(
                        Frame((0, 0, 0), facing, mirrored=mirrored))
                        .placed_digest())
                    self.assertTrue(case.positional)
                    self.assertEqual(case.expect, expect)

    def test_each_upper_piston_by_the_lintel_each_lower_by_quasi_alone(self):
        """By the static signal model -- the oracle here, which
        ``fixtures/redstone.json`` holds to the game; the game's own answer
        is the door's verdict -- in every frame: at rest no piston is
        powered; with the lever thrown and the circuit settled the post's
        dust comes to 15 and the lintel line to 14 down to 9 away from the
        post; every piston is powered; each upper piston reads the lintel
        block over it; and each lower one reads nothing at its own cell or
        from its own neighbors, powered through the cells round the one
        above it alone."""
        sides = redstone.SIDES
        steps = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
                 "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}

        def beside(cell, side):
            return tuple(a + b for a, b in zip(cell, steps[side]))

        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.DOOR.turned(frame)
                cells = dict(placed.world_cells())
                lever = placed.world_cell(LEVER)
                rest = PlanView.of(cells)
                thrown = BlockState(cells[lever].name, {
                    **cells[lever].properties, "powered": "true"})
                settled = redstone.settle(rest, list(cells),
                                          forced={lever: thrown})
                states = dict(cells)
                states.update(settled.states)
                on = PlanView.of(states)
                self.assertEqual(
                    states[placed.world_cell(POST_DUST)].properties["power"],
                    "15")
                self.assertEqual(
                    [states[placed.world_cell(cell)].properties["power"]
                     for cell in LINE],
                    ["14", "13", "12", "11", "10", "9"])
                for name, local in PISTONS.items():
                    piston = placed.world_cell(local)
                    facing = cells[piston].properties["facing"]
                    self.assertIs(redstone.quasi_powered(rest, piston,
                                                         facing), False, name)
                    self.assertIs(redstone.quasi_powered(on, piston, facing),
                                  True, name)
                    own = [redstone.signal(on, beside(piston, side),
                                           redstone.OPPOSITE[side])
                           for side in sides if side != facing]
                    own.append(redstone.signal(on, piston, "up"))
                    over = redstone.signal(on, beside(piston, "up"), "down")
                    if name.startswith("high"):
                        self.assertGreater(over, 0, name)
                    else:
                        self.assertEqual(own, [0] * 6, name)


class MotionTests(MachineSceneCase):
    """What moves, by the motion check, and who passes, by
    ``PistonDoor.passage``, which reads the plan laid over the world: the
    same before the door is written and after."""

    DOOR = door()

    #: Where the scenes' doors stand: the floor block under the doorway's
    #: low west cell, on the scene's stone.
    AT = (8, FLOOR, 8)

    def passage(self, frame=None, *, prepare=None, made=None) -> tuple:
        """``(faults, placed)``: the door placed by ``frame`` (facing south
        at :data:`AT` unless told) and ``passage`` over a fresh scene,
        ``prepare(save, placed)`` having shaped it first."""
        circuit = made or self.DOOR.circuit()
        placed = circuit.turned(frame or Frame(self.AT, "south"))
        _, save = self.scene()
        if prepare is not None:
            prepare(save, placed)
        return self.DOOR.passage(placed, save), placed

    @staticmethod
    def words(template: str, placed) -> str:
        return template.format(near=placed.world_cell(NEAR),
                               far=placed.world_cell(FAR))

    #: The fault words of ``PistonDoor.passage``, this library's own.
    OPEN = ("with the door open nobody walks through from {near} to {far} "
            "and back")
    SHUT = "with the door shut a walk passes from {near} to {far}"

    def test_the_door_moves_what_it_declares(self):
        """No fault and nothing unjudged, every stroke at rest, and
        ``swept`` the four homes and the four doorway cells, in every
        frame."""
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.DOOR.turned(frame)
                self.assertEqual(motion_check(placed), MotionCheck(
                    (), (), ("motion",),
                    (("high_left", "rest"), ("high_right", "rest"),
                     ("low_left", "rest"), ("low_right", "rest")),
                    frozenset(placed.world_cell(cell)
                              for cell in DOORWAY + tuple(HOMES.values()))))

    def test_the_twin_names_low_left_not_coming_back(self):
        placed = self.DOOR.twin().at(*ORIGIN)
        found = motion_check(placed)
        self.assertEqual(found.faults, (
            f"stroke 'low_left' does not come back as its rule declares: "
            f"pulled back, {placed.world_cell(HOMES['low_left'])} holds "
            f"{AIR}, where its rest has {SMOOTH}",))
        self.assertEqual(found.unjudged, ())

    def test_on_flat_stone_it_passes_open_and_not_shut(self):
        """In every frame, and for the twin, whose shut pose is the door's:
        open, a walk passes the doorway and comes back with no jump; shut,
        not even a jump passes it -- ``[]``, the same with the door
        written as before it."""
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                faults, _ = self.passage(frame)
                self.assertEqual(faults, [])
        faults, _ = self.passage(made=self.DOOR.twin())
        self.assertEqual(faults, [])
        placed = self.DOOR.turned(Frame(self.AT, "south"))
        _, save = self.scene()
        for cell in placed.world_volume():
            save.set_block(*cell, AIR)
        for cell, state in placed.world_cells().items():
            save.set_block(*cell, state)
        self.assertEqual(self.DOOR.passage(placed, save), [])

    def test_a_block_over_the_far_floor_is_the_first_alone(self):
        """Stone in the room over the far floor: open, nobody stands there,
        so the first fault; shut, nobody reaches it either."""
        def blocked(save, placed):
            save.set_block(*placed.world_cell((0, 0, 2)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_nobody_standing_on_the_near_floor_is_the_first_alone(self):
        def blocked(save, placed):
            save.set_block(*placed.world_cell((0, 0, -2)), STONE)

        faults, placed = self.passage(prepare=blocked)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_far_floor_reached_with_no_way_back_is_the_first(self):
        """An iron door nothing opens over the near floor: a walk steps out
        of it and through the doorway, and nothing lets it back in, so the
        far floor is reached and stranded."""
        def one_way(save, placed):
            x, y, z = placed.world_cell(NEAR)
            save.set_block(x, y + 1, z, "minecraft:iron_door[facing=north,"
                           "half=lower,hinge=left,open=false,powered=false]")
            save.set_block(x, y + 2, z, "minecraft:iron_door[facing=north,"
                           "half=upper,hinge=left,open=false,powered=false]")

        faults, placed = self.passage(prepare=one_way)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_doorway_reached_only_by_a_jump_is_the_first(self):
        """The open walk is made with no jump: a hole in the floor before
        the doorway's west column, which only a jump climbs out of, and
        stone in the east column's near cell, which only a jump climbs
        onto, leave the far floor reached with a jump and not without
        one, so the first fault, and the shut door no fault."""
        def jump_only(save, placed):
            save.set_block(*placed.world_cell((0, -1, -1)), AIR)
            save.set_block(*placed.world_cell((1, 0, -2)), STONE)

        faults, placed = self.passage(prepare=jump_only)
        self.assertEqual(faults, [self.words(self.OPEN, placed)])

    def test_a_door_set_into_a_wall_reads_its_volume_as_air(self):
        """Stone in the doorway and in the four access cells each side, as
        in a wall the door is to be set into: ``passage`` lays the
        circuit's volume as air over the world, so the walk is the one the
        written door will have, ``[]``."""
        def walled(save, placed):
            for across in (0, 1):
                for up in (0, 1):
                    for out in (-1, 0, 1):
                        save.set_block(*placed.world_cell((across, up, out)),
                                       STONE)

        faults, _ = self.passage(prepare=walled)
        self.assertEqual(faults, [])

    def test_a_leaf_a_walker_passes_through_is_the_second(self):
        """The role ``leaf`` asks nothing of a leaf's collision, so a door
        of powder snow is taken and its motion check is clean; shut, its
        leaves stop nobody, and ``passage`` says so."""
        snow = door(leaf="minecraft:powder_snow")
        placed = snow.turned(Frame(self.AT, "south"))
        self.assertEqual(motion_check(placed).faults, ())
        _, save = self.scene()
        self.assertEqual(snow.passage(placed, save),
                         [self.words(self.SHUT, placed)])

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
        chunk.data[_status_key(chunk)] = TagString("minecraft:full")
        self.assertEqual(self.DOOR.passage(placed, save), [])

    def test_a_box_over_chunks_that_are_not_there_is_refused(self):
        _, save = self.scene()
        placed = self.DOOR.at(100000, FLOOR, 8)
        with self.assertRaises(NBTError) as caught:
            self.DOOR.passage(placed, save)
        self.assertEqual(
            str(caught.exception),
            "passage walks blocks that are not there yet, which it would "
            "read as air: chunk (6250, 0) has never been generated")

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        _, save = self.scene()
        bridge = RetractableBridge(casing=STONE, deck=SMOOTH)
        for given in (door(leaf=STONE).at(*self.AT), bridge.at(*self.AT),
                      "a door"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    self.DOOR.passage(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "passage reads a placed circuit of <PistonDoor 2x2 "
                    "casing=minecraft:stone leaf=minecraft:smooth_stone>"),
                    str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            self.DOOR.passage(self.DOOR.circuit(), save)
        self.assertIn("is not placed yet", str(caught.exception))

    def test_the_bridges_walk_keeps_its_own_words(self):
        """``crossing`` and ``passage`` share the refusal of chunks not
        there yet, each in its own name."""
        _, save = self.scene()
        bridge = RetractableBridge(casing=STONE, deck=SMOOTH)
        with self.assertRaises(NBTError) as caught:
            bridge.crossing(bridge.at(100000, FLOOR, 8), save)
        self.assertTrue(str(caught.exception).startswith(
            "crossing walks blocks that are not there yet"))


class ExportTests(unittest.TestCase):

    def test_the_module_exports_both_rules(self):
        self.assertEqual(pistons.__all__, ["RetractableBridge", "PistonDoor"])
        self.assertIs(pistons.PistonDoor, PistonDoor)


if __name__ == "__main__":
    unittest.main()
