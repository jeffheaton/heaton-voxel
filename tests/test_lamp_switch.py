"""Tests for craft.build.machines.amenities: ``LampSwitch``, the phase-1
rule, and its twin.

A lamp switch is a floor lever lighting a redstone lamp twenty cells of
wire away, round a corner, on a casing course; its twin is the same parts
with the repeater turned round, built to fail. What it lays is written out
here literally -- its 44 cells with the states the game's wire rule gives
the dust, its port and net, its layout text and digest, its scenario --
never read back from the code under test, so a change to any of them,
which reruns its family in the game, fails here by name.

* ``RuleTests`` hold the rule: its cells, port, net and casing marks, each
  in the role ``line``; the twin differing in the repeater's cell alone;
  every refusal of a casing the line cannot stand on, in the words it was
  refused in before roles, and the twelve blocks the role ``line`` refuses
  besides; the casings it takes, a Material as its block; its value
  semantics; its scenario and cases as the probe reads them; its catalog
  entry; and what the static signal model reads of the line, the power
  falling along it and the twin's lamp unreached.
* ``MixRuleTests`` hold a switch on a Mix: each casing cell the Mix's pick
  at the world cell it stands in, turned by the frame; one site one
  circuit; its layout not stone's and its casing class stone's; and no
  unplaced circuit, twin or case.
* ``FrameTests`` hold its eight frames: each lays the local cells through
  the frame, one row up, with the frame's turn of each state; the eight
  are eight layouts; the schematic route -- the lower tier's flip and
  turn of the unturned layout, ``scenario.compile_cases`` -- lays the
  same blocks and asks the same scenario as the circuit's own turn; and
  the identity of the layout text, ``schematic_digest(c.to_schematic(dv))
  == c.layout_digest()`` unplaced and ``placed_digest()`` placed.

* ``WriteTests`` hold the writer to it: ``Builder.machine`` writes it in
  every frame, at ``run`` where the verdict table has it, every cell as
  planned and nothing for ``finish()`` to find; it refuses the twin by its
  unreached lamp, and a 26.2 world by default.
* ``ExampleTests`` run ``examples/lamp_switch.py`` on a scene. Its
  session is ``lay``, which ``run`` calls with the switch, its label and
  its doorstep, handing on everything else, and which says, called so,
  what ``run`` said before there was a ``lay``, line for line: where the
  switch stands and its hash class, the result, the aftercare, the blocks
  changed, and what was saved. A dry run saves nothing, a write saves
  and accepts, two writes are one in bytes, a lamp beside the spot
  refuses it and leaves no snapshot behind -- the
  same name then writing it elsewhere -- while a worksite an earlier write
  left is never taken out, and is resumed at its own site, nor a
  directory or a file made by hand under the name, which refuses a
  write, even one made while the world is read; a take-out cut short
  leaves no manifest over part of a snapshot and says what it left, an
  interrupt takes the snapshot out, and a save that stops short keeps it
  and says so; what a check finds is saved nowhere and exits 1; a casing
  that does not parse, a path that is no save, a name that is no plain
  name on any system the world is copied to -- Windows' devices and its
  own reading of a name included -- or that the worksite tools read as no
  worksite, and an open world are errors, the world's, the name's and a
  directory's made by hand each said before a casing's given with it;
  and a seamed site says how far to move and claims no run.

The writer's and the example's tests run on a verdict table they patch,
so the shipped table, which a new run of the game moves, is never what
they read. What the game answered is held by two classes that read
the shipped ``proven.py`` and ``fixtures/machines/amenities.json``, its
family's fixture, and patch nothing:

* ``ProofTests`` hold the verdicts: the family's twenty-four cases, the
  switch, its cross-run on andesite and its twin in every frame, on three
  pins; the switch ``run`` at hash classes 0, 137 and 255 in every frame,
  each verdict over all 256 classes and pinned to the turned layout the
  game placed; the twin failed in every frame and in every copy; the
  measures and the wake no verdict keeps,
  read per case through ``scenario.read_cases`` -- ``lit_after`` 2 and
  ``dark_after`` 6 in every turn, inside the scenario's windows; a
  repeater at delay 2 no verdict pins, and a seamed site, each static;
  and the table the writer's tests patch in, the
  shipped one but for the seams. The fixture is read once a module run
  (:func:`vendored`), and that memo is held to the loaders it stands in
  for.
* ``ShippedTests`` hold the writer to them: a write in each of the eight
  frames, and the example's write, at ``run, 26.4.1``; and the line the
  game ran, snapshotted at rest and at work, laid as the rule laid it and
  standing so at work under the shipped ``PLAYED``, as the static model
  settles it. The twin refused as failed, and a running switch read as
  standing by the writer, are ``tests/test_machine.py``'s
  ``ShippedTests``.

A layout, a turn or a scenario changed since the family ran fails these by
name, saying how to run it again; a verdict, a measure or a snapshot the
fixture no longer holds as the game gave it fails them too.
"""

from __future__ import annotations

import copy
import functools
import hashlib
import io
import json
import ntpath
import os
import pickle
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import lamp_switch  # noqa: E402

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build._common import _same_standing  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    amenities,
    casing as casing_roles,
    catalog,
    proven,
)
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch,
)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    MachineMixin,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    Proof,
    proof_of,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Case,
    compile_cases,
    Expect,
    hash_class,
    layout_cells,
    nearest_interior,
    pin_message,
    Scenario,
    schematic_digest,
    Snapshot,
    Unchanged,
    Use,
    verdict_for,
    verdicts,
    Wait,
    Wake,
    site_class,
)
from heaton_voxel.craft.build.machines.standing import played  # noqa: E402
from heaton_voxel.craft import worksite  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.worksite import Worksite  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.schem import (  # noqa: E402
    properties_mirrored,
    properties_rotated_cw,
)
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: The game's 26.4 DataVersion, which a layout that runs is stamped with.
DATA_VERSION = 5141

#: The eight frames: the four facings, each mirrored or not.
FACINGS = ("south", "west", "north", "east")
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in FACINGS)

#: Where the frames are laid: no origin is special.
ORIGIN = (37, 63, -20)

#: The states of a lamp switch, designed facing south as the table of
#: ``LampSwitch``'s docstring has them: a floor lever, dust along out, the
#: corner, dust along across, the repeater whose signal leaves east (so its
#: facing, its input side, is west), the lamp.
STONE = "minecraft:stone"
LEVER = "minecraft:lever[face=floor,facing=north,powered=false]"
ALONG_OUT = ("minecraft:redstone_wire[east=none,north=side,power=0,"
             "south=side,west=none]")
CORNER = ("minecraft:redstone_wire[east=side,north=side,power=0,south=none,"
          "west=none]")
ALONG_ACROSS = ("minecraft:redstone_wire[east=side,north=none,power=0,"
                "south=none,west=side]")
REPEATER = "minecraft:repeater[delay=1,facing=west,locked=false,powered=false]"
REVERSED = "minecraft:repeater[delay=1,facing=east,locked=false,powered=false]"
LAMP = "minecraft:redstone_lamp[lit=false]"

#: The 22 casing cells: under the lever and the run along out, then under
#: the run along across.
CASING = tuple([(0, -1, o) for o in range(12)]
               + [(a, -1, 11) for a in range(1, 11)])


def local_cells(casing: str = STONE, repeater: str = REPEATER) -> dict:
    """The 44 local cells of ``LampSwitch``'s table, as state text."""
    cells = {cell: casing for cell in CASING}
    cells[(0, 0, 0)] = LEVER
    cells.update({(0, 0, o): ALONG_OUT for o in range(1, 11)})
    cells[(0, 0, 11)] = CORNER
    cells.update({(a, 0, 11): ALONG_ACROSS for a in (1, 2, 3, 4, 6, 7, 8, 9)})
    cells[(5, 0, 11)] = repeater
    cells[(10, 0, 11)] = LAMP
    return cells


#: The layout text of LampSwitch(casing="minecraft:stone"), written out by
#: hand from the table: size 11 x 2 x 12, the casing row first, then the
#: line, each in (z, x) order, every cell less the box's low corner.
LAYOUT_TEXT = "".join(
    ["heaton-voxel circuit layout 1\n", "size 11 2 12\n"]
    + [f"0 0 {o} {STONE}\n" for o in range(12)]
    + [f"{a} 0 11 {STONE}\n" for a in range(1, 11)]
    + [f"0 1 0 {LEVER}\n"]
    + [f"0 1 {o} {ALONG_OUT}\n" for o in range(1, 11)]
    + [f"0 1 11 {CORNER}\n"]
    + [f"{a} 1 11 {ALONG_ACROSS}\n" for a in (1, 2, 3, 4)]
    + [f"5 1 11 {REPEATER}\n"]
    + [f"{a} 1 11 {ALONG_ACROSS}\n" for a in (6, 7, 8, 9)]
    + [f"10 1 11 {LAMP}\n"])

#: What the game's verdicts for it are pinned to, and its twin's. A change
#: to either reruns the amenities family in the game.
LAYOUT_DIGEST = ("7891893749ffe115809cb3728b3cff7b"
                 "c36d6ec58a4f3d7d4e1a2a4cdeb23433")
TWIN_DIGEST = ("440f3fe81ec58b1316a751201949021d"
               "d8bf79cf13e889578eb3c5a5d6a5029f")

#: The digest of on_off's steps (``Scenario.digest``): a change to the
#: scenario reruns the family too.
ON_OFF_DIGEST = ("e7f30f8e7346833b02e1be398890b9e8"
                 "b2730d7ac8e17655dfb240b33b1bd408")

#: The power each dust carries with the lever thrown, as ``LampSwitch``'s
#: docstring gives it: 15 beside the lever, one less a cell to 1 before the
#: repeater, 15 again after it, 12 at the lamp.
POWER = {**{(0, 0, o): 16 - o for o in range(1, 12)},
         **{(a, 0, 11): 5 - a for a in (1, 2, 3, 4)},
         **{(a, 0, 11): 21 - a for a in (6, 7, 8, 9)}}


def on_off() -> Scenario:
    """The switch's one scenario, on_off, written out again."""
    lever, lamp = (0, 0, 0), (10, 0, 11)
    return Scenario("on_off", (
        Snapshot("rest"),
        Wake(),
        Expect(lamp, {"lit": "false"}),
        Use(lever),
        Expect(lamp, {"lit": "true"}, within=4, name="lit_after"),
        Wait(20),
        Expect(lamp, {"lit": "true"}),
        Snapshot("on"),
        Use(lever),
        Wait(1),
        Expect(lamp, {"lit": "true"}),
        Expect(lamp, {"lit": "false"}, within=10, name="dark_after"),
        Wait(4),
        Unchanged("rest"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def frames(origin=ORIGIN) -> list:
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def turn_props(mirrored: bool, quarters: int):
    """A frame's turn of a props mapping, as the probe's circuit path turns
    a scenario's: mirrored along x, then a clockwise quarter per
    quarter."""
    def turn(props, block):
        if mirrored:
            props = properties_mirrored(props, "x", block=block)
        for _ in range(quarters):
            props = properties_rotated_cw(props)
        return props
    return turn


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks."""

    SWITCH = LampSwitch(casing=STONE)

    # -- what it lays --------------------------------------------------------

    def test_the_switch_lays_the_44_cells_of_its_table(self):
        made = self.SWITCH.circuit()
        self.assertIsInstance(made, Circuit)
        self.assertIsNone(made.frame)
        self.assertEqual(made.name, "lamp switch")
        self.assertEqual(len(made), 44)
        self.assertSequencesEqual(texts(made.blocks),
                                  sorted(local_cells().items()))

    def test_its_layout_text_and_digest_are_pinned(self):
        made = self.SWITCH.circuit()
        self.assertEqual(made.layout_text(), LAYOUT_TEXT)
        self.assertEqual(
            hashlib.sha256(LAYOUT_TEXT.encode("utf-8")).hexdigest(),
            LAYOUT_DIGEST)
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(self.SWITCH.twin().layout_digest(), TWIN_DIGEST)
        self.assertEqual(self.SWITCH.twin().layout_text(),
                         LAYOUT_TEXT.replace(REPEATER, REVERSED))

    def test_the_port_the_net_and_the_casing_marks(self):
        made = self.SWITCH.circuit()
        self.assertEqual(dict(made.ports),
                         {"switch": Port("switch", (0, 0, 0), "north", "hand",
                                         (0, -1, -1))})
        self.assertEqual(made.nets,
                         (Net("switch", ((0, 0, 0),), ((10, 0, 11),), None),))
        self.assertEqual(dict(made.volume), {})
        self.assertEqual(made.casing, frozenset(CASING))
        self.assertEqual(len(made.casing), 22)
        self.assertEqual(made.roles, dict.fromkeys(sorted(CASING), "line"))
        self.assertEqual(self.SWITCH.twin().roles, made.roles)
        self.assertEqual(made.needs, ())
        self.assertFalse(made.destructive)

    def test_its_named_cells_are_the_parts_they_name(self):
        made = self.SWITCH.circuit()
        self.assertEqual(LampSwitch.LEVER, (0, 0, 0))
        self.assertEqual(LampSwitch.REPEATER, (5, 0, 11))
        self.assertEqual(LampSwitch.LAMP, (10, 0, 11))
        self.assertEqual(LampSwitch.STAND, (0, -1, -1))
        self.assertEqual(made.blocks[LampSwitch.LEVER].name, "minecraft:lever")
        self.assertEqual(str(made.blocks[LampSwitch.REPEATER]), REPEATER)
        self.assertEqual(str(made.blocks[LampSwitch.LAMP]), LAMP)
        self.assertEqual(made.ports["switch"].stand, LampSwitch.STAND)
        self.assertNotIn(LampSwitch.STAND, made.blocks)
        wire = [cell for cell, state in made.blocks.items()
                if state.name in ("minecraft:redstone_wire",
                                  "minecraft:repeater")]
        self.assertEqual(len(wire), LampSwitch.ROUTE)
        self.assertEqual(len(made.wire_cells), LampSwitch.ROUTE - 1)

    def test_the_twin_differs_in_the_repeaters_cell_alone(self):
        made, twin = self.SWITCH.circuit(), self.SWITCH.twin()
        self.assertEqual(twin.name, "lamp switch, repeater reversed")
        self.assertIsNone(twin.frame)
        self.assertSequencesEqual(
            texts(twin.blocks), sorted(local_cells(repeater=REVERSED).items()))
        self.assertEqual(sorted(made.blocks), sorted(twin.blocks))
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]],
                         [LampSwitch.REPEATER])
        self.assertEqual((twin.ports, twin.nets, twin.casing),
                         (made.ports, made.nets, made.casing))

    def test_the_casing_class_is_kept_across_a_casing_of_its_class(self):
        """Stone and smooth stone share every generated record, so their
        switches share a class digest and not a layout one."""
        stone = self.SWITCH.circuit()
        smooth = LampSwitch(casing="minecraft:smooth_stone").circuit()
        self.assertNotEqual(stone.layout_digest(), smooth.layout_digest())
        self.assertEqual(stone.class_digest(), smooth.class_digest())
        glass = LampSwitch(casing="minecraft:glass").circuit()
        self.assertNotEqual(stone.class_digest(), glass.class_digest())

    # -- casings it takes, and refuses ----------------------------------------

    def test_a_casing_the_line_stands_on_is_taken(self):
        for block in ("minecraft:stone", "minecraft:smooth_stone",
                      "minecraft:stone_bricks", "minecraft:glass",
                      "minecraft:dirt"):
            with self.subTest(block=block):
                switch = LampSwitch(casing=block)
                self.assertEqual(switch.casing, BlockState(block))
                self.assertEqual(
                    {str(switch.circuit().blocks[cell]) for cell in CASING},
                    {block})
                self.assertSequencesEqual(
                    texts(switch.circuit().blocks),
                    sorted(local_cells(casing=block).items()))

    def test_a_casing_is_kept_whole_but_for_what_an_update_derives(self):
        slab = LampSwitch(casing="minecraft:oak_slab[type=top]")
        self.assertEqual(str(slab.casing),
                         "minecraft:oak_slab[type=top,waterlogged=false]")
        log = LampSwitch(casing="minecraft:oak_log[axis=x]")
        self.assertEqual(str(log.casing), "minecraft:oak_log[axis=x]")
        self.assertNotEqual(log, LampSwitch(casing="minecraft:oak_log"))
        stairs = LampSwitch(casing="minecraft:oak_stairs[half=top]")
        self.assertEqual(str(stairs.casing),
                         "minecraft:oak_stairs[facing=north,half=top,"
                         "waterlogged=false]")
        self.assertEqual(
            {str(stairs.circuit().blocks[cell]) for cell in CASING},
            {"minecraft:oak_stairs[facing=north,half=top,shape=straight,"
             "waterlogged=false]"})

    def test_a_palette_none_or_what_is_no_block_is_refused(self):
        """``casing.keep``'s words, the rule's own (pinned here as words);
        the last gains "a Mix of them or a Material", which it takes."""
        for casing, words in (
                (FROM_PALETTE,
                 "LampSwitch's casing is named at the call, not read from a "
                 "Builder's palette: a machine has no material default, so "
                 "pass the block's id"),
                (None,
                 "LampSwitch's casing is None, which names no block: name "
                 "the block its line stands on, as "
                 "casing='minecraft:stone'"),
                (5,
                 "LampSwitch's casing is a block -- an id, a BlockState or "
                 "(name, properties) -- a Mix of them or a Material, not 5"),
                (["minecraft:stone", {}],
                 "LampSwitch's casing is a block -- an id, a BlockState or "
                 "(name, properties) -- a Mix of them or a Material, not "
                 "['minecraft:stone', {}]")):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError) as caught:
                    LampSwitch(casing=casing)
                self.assertEqual(str(caught.exception), words)
        with self.assertRaises(TypeError):
            LampSwitch()
        with self.assertRaises(TypeError):
            LampSwitch(STONE)

    def test_a_material_is_its_block(self):
        bricks = LampSwitch(casing=Material("minecraft:stone_brick_stairs"))
        self.assertEqual(bricks, LampSwitch(casing="minecraft:stone_bricks"))
        self.assertEqual(bricks.casing, BlockState("minecraft:stone_bricks"))
        self.assertEqual(bricks.circuit(),
                         LampSwitch(casing="minecraft:stone_bricks").circuit())
        self.assertRefused(Material("minecraft:sand"),
                           "it falls where nothing holds it up")

    def test_text_that_does_not_parse_is_the_parsers_error(self):
        for text in ("minecraft:stone[", "minecraft:stone[a"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    LampSwitch(casing=text)

    def test_a_block_or_value_the_game_lacks_is_refused_with_suggestions(self):
        with self.assertRaises(IllegalBlock) as caught:
            LampSwitch(casing="minecraft:stoen")
        self.assertIn("minecraft:stone", caught.exception.suggestions)
        for text in ("minecraft:oak_slab[type=middle]", "stone",
                     "minecraft:stone[facing=north]"):
            with self.subTest(text=text):
                with self.assertRaises(IllegalBlock):
                    LampSwitch(casing=text)

    def assertRefused(self, casing, reason: str):
        with self.assertRaises(NBTError) as caught:
            LampSwitch(casing=casing)
        message = str(caught.exception)
        self.assertTrue(message.startswith("LampSwitch refuses casing="),
                        message)
        self.assertIn(reason, message)
        return message

    def test_nothing_and_fluid_are_nothing_to_stand_dust_on(self):
        for block in ("minecraft:air", "minecraft:cave_air",
                      "minecraft:void_air", "minecraft:structure_void"):
            with self.subTest(block=block):
                self.assertRefused(block, "it is nothing to stand dust on")
        for block in ("minecraft:water", "minecraft:lava",
                      "minecraft:oak_slab[type=top,waterlogged=true]"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "it holds fluid, which is nothing to stand dust on")

    def test_a_casing_dust_does_not_stand_on_is_refused(self):
        for block in ("minecraft:oak_slab", "minecraft:oak_fence",
                      "minecraft:white_carpet", "minecraft:farmland",
                      "minecraft:chest"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "dust does not stand on it (RedstoneWireBlock."
                           "canSurviveOn: a sturdy top, or a hopper)")

    def test_a_top_that_is_not_rigid_is_refused(self):
        """No state the game has stands dust on a top that is not rigid (a
        full top is a rigid one, and the hopper's rim is rigid), so the
        rule is reached with the facts told otherwise."""
        real = casing_roles.mechanics

        def soft(name, properties=None):
            found = real(name, properties)
            return found._replace(rigid=False) if name == STONE else found

        # The role's answers are memoized, so the memo is emptied for the
        # stand-in and put back after it.
        with mock.patch.object(casing_roles, "mechanics", side_effect=soft), \
                mock.patch.dict(casing_roles._MEMO, clear=True):
            self.assertRefused(
                STONE, "a repeater does not stand on it: its top is not rigid")
        self.assertEqual(LampSwitch(casing=STONE), self.SWITCH)

    def test_a_top_that_is_not_full_is_refused_for_the_lever(self):
        """The hopper alone: dust stands on its rim, and a repeater, but a
        floor lever needs a full top -- the first of its reasons, said
        before that it reads a signal and holds a block entity."""
        message = self.assertRefused(
            "minecraft:hopper",
            "a floor lever does not stand on it: it needs a full top")
        self.assertNotIn("reads a signal", message)
        self.assertNotIn("block entity", message)

    def test_a_signal_source_is_refused(self):
        for block in ("minecraft:observer", "minecraft:redstone_block",
                      "minecraft:target", "minecraft:jukebox"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "it gives a signal of its own, which would power "
                           "the line")

    def test_a_signal_reader_is_refused(self):
        for block, family in (("minecraft:redstone_lamp", "RedstoneLampBlock"),
                              ("minecraft:piston", "PistonBaseBlock"),
                              ("minecraft:tnt", "TntBlock"),
                              ("minecraft:note_block", "NoteBlock"),
                              ("minecraft:copper_bulb", "CopperBulbBlock")):
            with self.subTest(block=block):
                self.assertRefused(
                    block, f"it reads a signal ({family}), so powering the "
                           f"line would change it")

    def test_a_block_entity_a_fall_and_random_ticks_are_refused(self):
        for block in ("minecraft:spawner", "minecraft:barrel"):
            with self.subTest(block=block):
                self.assertRefused(block, "it holds a block entity")
        for block in ("minecraft:sand", "minecraft:gravel",
                      "minecraft:red_concrete_powder"):
            with self.subTest(block=block):
                self.assertRefused(block, "it falls where nothing holds it up")
        for block in ("minecraft:grass_block", "minecraft:ice",
                      "minecraft:copper_block"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "it changes by itself (it takes random ticks)")

    def test_the_twelve_blocks_the_line_refuses_besides(self):
        """The role ``line`` refuses twelve blocks the lamp switch took
        before roles, in rows of its own (``casing.unfit``): what their
        neighbors set at a block update -- a huge mushroom block's sides,
        scaffolding's distance -- a snowy podzol, which the block over it
        sets, and the four classes that change in a course of themselves.
        The words are this library's own, pinned as words."""
        sides = ("its sides are set by its neighbors at a block update, "
                 "which the circuit does not settle")
        coral = ("it is live coral, which the game turns dead with no water "
                 "beside it (CoralBlock.updateShape schedules the tick), and "
                 "the line holds none")
        for block, why in (
                ("minecraft:brown_mushroom_block", sides),
                ("minecraft:red_mushroom_block[up=false]", sides),
                ("minecraft:mushroom_stem", sides),
                ("minecraft:podzol[snowy=true]",
                 "the block over it sets snowy (SnowyBlock.updateShape), and "
                 "nothing a line stands on it is snow"),
                ("minecraft:brain_coral_block", coral),
                ("minecraft:bubble_coral_block", coral),
                ("minecraft:fire_coral_block", coral),
                ("minecraft:horn_coral_block", coral),
                ("minecraft:tube_coral_block", coral),
                ("minecraft:frosted_ice",
                 "it melts when frosted ice beside it changes and fewer than "
                 "two stand beside it (FrostedIceBlock.neighborChanged), as "
                 "at either end of the course"),
                ("minecraft:sponge",
                 "a change beside it makes it soak up any water near it and "
                 "turn wet (SpongeBlock.neighborChanged)"),
                ("minecraft:scaffolding",
                 "its distance is set by its neighbors at a block update, "
                 "which the circuit does not settle")):
            with self.subTest(block=block):
                message = self.assertRefused(block, why)
                self.assertTrue(message.endswith(why), message)
        # The same blocks bare of what refuses them are taken.
        for block in ("minecraft:podzol", "minecraft:dead_brain_coral_block",
                      "minecraft:wet_sponge"):
            with self.subTest(block=block):
                self.assertIsInstance(LampSwitch(casing=block), LampSwitch)

    def test_what_stands_on_soil_is_taken_and_an_arm_is_no_plain_block(self):
        """``line`` asks no footing, so an azalea, which stands only on
        soil, is the writer's survival audit's to judge where it stands;
        a piston's arm is refused by ``Part.block`` as it was."""
        self.assertEqual(LampSwitch(casing="minecraft:azalea").casing,
                         BlockState("minecraft:azalea"))
        message = self.assertRefused(
            "minecraft:piston_head[facing=up]",
            "a piston's arm stands only while its piston is out, and a part "
            "writes a piston retracted")
        self.assertIn("Part.block takes a plain block", message)

    def test_a_casing_that_is_no_plain_block_is_refused_as_parts_are(self):
        """``Part.block``'s own refusals, in its words: slime is
        ``Part.slime``'s, and a piston's arm stands only while its piston
        is out, which no part writes. (Honey is refused before, by the
        dust that cannot stand on it.) Each reason ends the message, so
        a tail after it -- the phase pointer the slime row once carried --
        fails."""
        for block, why in (
                ("minecraft:slime_block", "is not one: use Part.slime"),
                ("minecraft:piston_head[facing=up]",
                 "a piston's arm stands only while its piston is out, and a "
                 "part writes a piston retracted"),
                ("minecraft:oak_stairs[half=top,shape=outer_left]",
                 "it names shape, which the circuit derives from its "
                 "neighbors")):
            with self.subTest(block=block):
                message = self.assertRefused(block, why)
                self.assertIn("Part.block takes a plain block", message)
                self.assertTrue(message.endswith(why), message)

    # -- a value -------------------------------------------------------------

    def test_equal_by_casing_however_it_is_spelled(self):
        spelled = (STONE, BlockState(STONE), (STONE, {}), (STONE, None))
        for casing in spelled:
            with self.subTest(casing=casing):
                self.assertEqual(LampSwitch(casing=casing), self.SWITCH)
                self.assertEqual(hash(LampSwitch(casing=casing)),
                                 hash(self.SWITCH))
        self.assertEqual(LampSwitch(casing="minecraft:oak_slab[type=top]"),
                         LampSwitch(casing="minecraft:oak_slab[waterlogged="
                                           "false,type=top]"))
        self.assertNotEqual(self.SWITCH,
                            LampSwitch(casing="minecraft:smooth_stone"))
        self.assertNotEqual(self.SWITCH, STONE)
        self.assertEqual(len({self.SWITCH, LampSwitch(casing=STONE),
                              LampSwitch(casing="minecraft:glass")}), 2)

    def test_its_repr_names_its_casing(self):
        self.assertEqual(repr(self.SWITCH),
                         "<LampSwitch casing=minecraft:stone>")
        self.assertEqual(
            repr(LampSwitch(casing="minecraft:oak_slab[type=top]")),
            "<LampSwitch casing=minecraft:oak_slab[type=top,"
            "waterlogged=false]>")

    def test_immutable_and_copied_as_itself(self):
        switch = LampSwitch(casing=STONE)
        with self.assertRaises(AttributeError):
            switch.casing = BlockState("minecraft:glass")
        with self.assertRaises(AttributeError):
            switch._casing = BlockState("minecraft:glass")
        with self.assertRaises(AttributeError):
            del switch._casing
        self.assertIs(copy.copy(switch), switch)
        self.assertIs(copy.deepcopy(switch), switch)
        self.assertIs(switch.circuit(), switch.circuit())
        self.assertIs(switch.twin(), switch.twin())

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        for casing in (STONE, "minecraft:oak_slab[type=top]",
                       "minecraft:oak_stairs[half=top]"):
            with self.subTest(casing=casing):
                switch = LampSwitch(casing=casing)
                back = pickle.loads(pickle.dumps(switch))
                self.assertEqual(back, switch)
                self.assertIsNot(back, switch)
                self.assertEqual(back.circuit(), switch.circuit())
                self.assertEqual(back.twin(), switch.twin())

    def test_a_placement_is_the_circuits(self):
        self.assertEqual(self.SWITCH.at(*ORIGIN),
                         self.SWITCH.circuit().at(*ORIGIN))
        frame = Frame(ORIGIN, "west", mirrored=True)
        self.assertEqual(self.SWITCH.turned(frame),
                         self.SWITCH.circuit().turned(frame))
        with self.assertRaises(NBTError):
            self.SWITCH.turned((0, 0, 0))

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_on_off(self):
        found = self.SWITCH.scenarios()
        self.assertEqual(found, (on_off(),))
        scenario = found[0]
        self.assertEqual(scenario.digest(), ON_OFF_DIGEST)
        self.assertEqual(scenario.ports(), ())
        self.assertFalse(hasattr(scenario, "max_ticks"))
        self.assertEqual(set(scenario.cells()),
                         {LampSwitch.LEVER, LampSwitch.LAMP})
        self.assertEqual([step.measure for step in scenario.steps
                          if step.measure is not None],
                         ["lit_after", "dark_after"])
        self.assertEqual(LampSwitch(casing="minecraft:glass").scenarios(),
                         found)

    def test_its_catalog_entry_builds_it(self):
        entry, = [found for found in catalog.RULES
                  if found.rule == "LampSwitch"]
        self.assertEqual((entry.module, entry.family, entry.depth),
                         ("amenities", "amenities", "F"))
        self.assertIs(catalog.rule_class(entry), LampSwitch)
        self.assertEqual(catalog.samples(entry),
                         (LampSwitch(casing="minecraft:stone"),))

    # -- what the static model reads of it -----------------------------------

    def settled(self, made: Circuit):
        cells = dict(made.blocks)
        lever = LampSwitch.LEVER
        return redstone.settle(PlanView.of(cells), list(cells),
                               forced={lever: redstone.worked(cells[lever])})

    def test_the_line_carries_the_lever_to_the_lamp_as_designed(self):
        """The power the rule is designed to carry, read by the static
        model: 15 beside the lever, one less a cell to 1 at the repeater's
        input, 15 again after it, 12 into the lamp, which lights."""
        settled = self.settled(self.SWITCH.circuit())
        powers = {cell: int(state.properties["power"])
                  for cell, state in settled.states.items()
                  if state.name == "minecraft:redstone_wire"}
        self.assertEqual(powers, POWER)
        repeater = settled.states[LampSwitch.REPEATER]
        self.assertEqual(repeater.properties["powered"], "true")
        self.assertEqual(str(settled.states[LampSwitch.LAMP]),
                         "minecraft:redstone_lamp[lit=true]")
        self.assertEqual(settled.unjudged, ())

    def test_the_twins_repeater_takes_nothing_and_its_lamp_stays_dark(self):
        settled = self.settled(self.SWITCH.twin())
        powers = {cell: int(state.properties["power"])
                  for cell, state in settled.states.items()
                  if state.name == "minecraft:redstone_wire"}
        self.assertEqual(powers, {cell: (power if cell[0] < 5 else 0)
                                  for cell, power in POWER.items()})
        repeater = settled.states[LampSwitch.REPEATER]
        self.assertEqual(repeater.properties["powered"], "false")
        self.assertEqual(str(settled.states[LampSwitch.LAMP]), LAMP)

    def test_the_net_reaches_the_lamp_and_the_twins_does_not(self):
        for made, kinds in ((self.SWITCH.circuit(), []),
                            (self.SWITCH.twin(), [("unreached", "switch",
                                                   LampSwitch.LAMP)])):
            with self.subTest(circuit=made.name):
                cells = dict(made.blocks)
                found = redstone.unreached(
                    PlanView.of(cells),
                    [(net.name, net.sources, net.sinks) for net in made.nets],
                    cells=list(cells))
                self.assertEqual([(each.kind, each.net, each.cell)
                                  for each in found], kinds)

    def test_both_stand_at_rest_and_the_casing_is_never_unjudged(self):
        for made in (self.SWITCH.circuit(), self.SWITCH.twin()):
            with self.subTest(circuit=made.name):
                cells = dict(made.blocks)
                report = redstone.rest_state(PlanView.of(cells), list(cells))
                self.assertEqual(report.read, 44)
                self.assertEqual(report.judged, 22)
                self.assertEqual(report.faults, ())
                self.assertEqual(report.unjudged, ())


class MixRuleTests(SequenceAssertions):
    """A switch on a Mix: picked at the world cells it stands in."""

    MIX = Mix([(STONE, 1), ("minecraft:cobblestone", 1),
               ("minecraft:andesite", 1)])
    SWITCH = LampSwitch(casing=MIX)
    FRAMES = (Frame(ORIGIN), Frame(ORIGIN, "west", mirrored=True))

    def test_each_casing_cell_is_the_picks_at_its_world_cell(self):
        """In two frames, every casing cell is the Mix's own pick at the
        world cell it stands in, every other cell the stone switch's, and
        the picks are the Mix's three blocks, not one of them."""
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                placed = self.SWITCH.turned(frame).world_cells()
                stone = RuleTests.SWITCH.turned(frame)
                stood = stone.world_cells()
                picks = set()
                for cell in CASING:
                    world = stone.world_cell(cell)
                    picked = BlockState(self.MIX.pick(*world))
                    self.assertEqual(placed[world], picked, world)
                    picks.add(str(picked))
                self.assertEqual(picks, {STONE, "minecraft:cobblestone",
                                         "minecraft:andesite"})
                casing = {stone.world_cell(cell) for cell in CASING}
                self.assertEqual(sorted(placed), sorted(stood))
                self.assertEqual(
                    {cell: state for cell, state in placed.items()
                     if cell not in casing},
                    {cell: state for cell, state in stood.items()
                     if cell not in casing})
                self.assertEqual(self.SWITCH.turned(frame).roles,
                                 stone.roles)

    def test_a_pick_is_in_the_rules_terms_and_the_frame_turns_it(self):
        """A log lying along across in the rule lies along across in every
        frame: where the Mix picks it, the cell is the log-cased switch's
        own turn of it."""
        log = "minecraft:oak_log[axis=x]"
        switch = LampSwitch(casing=Mix([(STONE, 1), (log, 1)]))
        logged = LampSwitch(casing=log)
        frame = self.FRAMES[1]
        placed = switch.turned(frame).world_cells()
        laid = logged.turned(frame)
        found = set()
        for cell in CASING:
            world = laid.world_cell(cell)
            if str(placed[world]) != STONE:
                self.assertEqual(placed[world], laid.world_cells()[world])
                found.add(str(placed[world]))
        self.assertEqual(found, {"minecraft:oak_log[axis=z]"})

    def test_one_site_is_one_circuit(self):
        first = self.SWITCH.at(*ORIGIN)
        self.assertEqual(LampSwitch(casing=self.MIX).at(*ORIGIN), first)
        self.assertEqual(self.SWITCH.turned(Frame(ORIGIN)), first)
        self.assertEqual(first.frame, Frame(ORIGIN))
        self.assertEqual(first.name, "lamp switch")

    def test_its_layout_is_not_stones_and_its_casing_class_is(self):
        placed = self.SWITCH.at(*ORIGIN)
        stone = RuleTests.SWITCH.circuit()
        self.assertNotEqual(placed.layout_digest(), stone.layout_digest())
        self.assertEqual(placed.class_digest(), stone.class_digest())
        glassy = LampSwitch(casing=Mix([(STONE, 1), ("minecraft:glass", 1)]))
        self.assertNotEqual(glassy.at(*ORIGIN).class_digest(),
                            stone.class_digest())

    def test_it_has_no_unplaced_circuit_twin_or_case(self):
        words = ("LampSwitch on a Mix is picked at the world cells it stands "
                 "in: place it with at(x, y, z) or turned(frame)")
        for ask in (self.SWITCH.circuit, self.SWITCH.twin, self.SWITCH.cases):
            with self.subTest(ask=ask.__name__):
                with self.assertRaises(NBTError) as caught:
                    ask()
                self.assertEqual(str(caught.exception), words)
        self.assertEqual(self.SWITCH.scenarios(), RuleTests.SWITCH.scenarios())
        with self.assertRaises(NBTError):
            self.SWITCH.turned((0, 0, 0))

    def test_cases_refuses_a_mix_before_it_asks_anything_else(self):
        """``cases()`` names the Mix before it reaches the circuit, the
        twin or the scenarios, so a case added to it later cannot be
        consulted for a Mix first."""
        words = ("LampSwitch on a Mix is picked at the world cells it stands "
                 "in: place it with at(x, y, z) or turned(frame)")
        asked = AssertionError("cases() asked before refusing the Mix")
        with mock.patch.object(LampSwitch, "circuit", side_effect=asked), \
                mock.patch.object(LampSwitch, "twin", side_effect=asked), \
                mock.patch.object(LampSwitch, "scenarios",
                                  side_effect=asked), \
                mock.patch.object(LampSwitch, "cross", side_effect=asked), \
                mock.patch.object(amenities, "cross_of", side_effect=asked):
            with self.assertRaises(NBTError) as caught:
                self.SWITCH.cases()
        self.assertEqual(str(caught.exception), words)

    def test_an_entry_the_line_cannot_stand_on_is_refused_by_name(self):
        for entry, why in (
                ("minecraft:sand", "it falls where nothing holds it up"),
                ("minecraft:sponge",
                 "a change beside it makes it soak up any water near it and "
                 "turn wet (SpongeBlock.neighborChanged)")):
            mix = Mix([(STONE, 3), (entry, 1)])
            with self.subTest(entry=entry):
                with self.assertRaises(NBTError) as caught:
                    LampSwitch(casing=mix)
                self.assertEqual(str(caught.exception),
                                 f"LampSwitch refuses casing={mix!r}: its "
                                 f"entry {entry}: {why}")

    def test_a_value_by_its_mix(self):
        spelled = LampSwitch(casing=Mix([(BlockState(STONE), 1),
                                         ("minecraft:cobblestone", 1),
                                         ("minecraft:andesite", 1)]))
        self.assertIs(self.SWITCH.casing, self.MIX)
        self.assertEqual(spelled, self.SWITCH)
        self.assertEqual(hash(spelled), hash(self.SWITCH))
        self.assertNotEqual(self.SWITCH, RuleTests.SWITCH)
        self.assertNotEqual(self.SWITCH, LampSwitch(casing=Mix(
            [(STONE, 1), ("minecraft:cobblestone", 1),
             ("minecraft:andesite", 1)], seed=1)))
        self.assertEqual(repr(self.SWITCH),
                         f"<LampSwitch casing={self.MIX!r}>")
        back = pickle.loads(pickle.dumps(self.SWITCH))
        self.assertEqual(back, self.SWITCH)
        self.assertEqual(back.at(*ORIGIN), self.SWITCH.at(*ORIGIN))
        self.assertIs(copy.copy(self.SWITCH), self.SWITCH)


class CaseTests(SequenceAssertions):
    """What the probe runs for the rule: the switch to pass, its
    twin to fail, and the cross-run, the same switch on the second member
    of its casing's class, to pass -- which is how a casing class is
    opened to ``equivalent``. The second member is read off the generated
    facts by ``casing.cross_of`` (stone's is andesite, the first other
    member of its class in sorted order that the line stands on), so these
    pin this library's own choice of it, not anything the game said."""

    SWITCH = LampSwitch(casing=STONE)
    ANDESITE = "minecraft:andesite"

    def test_its_cases_are_the_switch_its_twin_and_its_cross(self):
        cases = self.SWITCH.cases()
        self.assertEqual([len(case) for case in cases], [4, 4, 4])
        self.assertEqual([(rule, expect) for rule, _, _, expect in cases],
                         [("lamp_switch", "pass"),
                          ("lamp_switch_twin", "fail"),
                          ("lamp_switch_cross", "pass")])
        self.assertEqual(cases[0][1], self.SWITCH.circuit())
        self.assertEqual(cases[1][1], self.SWITCH.twin())
        self.assertEqual(cases[2][1],
                         LampSwitch(casing=self.ANDESITE).circuit())
        for rule, made, scenarios, expect in cases:
            with self.subTest(rule=rule):
                self.assertIsNone(made.frame)
                self.assertEqual(made.name, "lamp switch" if expect == "pass"
                                 else "lamp switch, repeater reversed")
                self.assertIsInstance(scenarios, tuple)
                self.assertEqual(scenarios, self.SWITCH.scenarios())

    def test_the_cross_is_andesite_of_stones_class(self):
        """The cross is andesite, a block of stone's casing class: the
        cross case's class digest is the switch's and its layout digest
        is not, and it differs from the switch at the 22 casing cells
        alone, each andesite playing the line role."""
        self.assertEqual(self.SWITCH.cross(), BlockState(self.ANDESITE))
        self.assertEqual(self.SWITCH.cross(),
                         casing_roles.cross_of(STONE, "line"))
        made, _, cross = (case[1] for case in self.SWITCH.cases())
        self.assertEqual(cross.class_digest(), made.class_digest())
        self.assertNotEqual(cross.layout_digest(), made.layout_digest())
        self.assertNotEqual(cross.layout_digest(), LAYOUT_DIGEST)
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        ours, theirs = dict(made.blocks), dict(cross.blocks)
        self.assertEqual(sorted(ours), sorted(theirs))
        self.assertEqual(sorted(cell for cell in ours
                                if ours[cell] != theirs[cell]),
                         sorted(CASING))
        self.assertEqual({str(theirs[cell]) for cell in CASING},
                         {self.ANDESITE})
        self.assertEqual(cross.roles, made.roles)
        self.assertEqual(set(cross.roles.values()), {"line"})

    def test_a_casing_of_stones_class_crosses_to_andesite_too(self):
        for casing in ("minecraft:smooth_stone", "minecraft:stone_bricks"):
            with self.subTest(casing=casing):
                switch = LampSwitch(casing=casing)
                self.assertEqual(switch.cross(), BlockState(self.ANDESITE))
                self.assertEqual(switch.cases()[2][1],
                                 LampSwitch(casing=self.ANDESITE).circuit())
        # Andesite's own cross is the next member in the class's order,
        # never itself.
        andesite = LampSwitch(casing=self.ANDESITE)
        self.assertEqual(andesite.cross(),
                         BlockState("minecraft:black_concrete"))

    def test_a_class_of_one_has_no_cross_and_two_cases(self):
        """Glass is the one member of its casing class, so there is no
        second member to cross to: ``cross()`` is None and the rule runs
        the switch and its twin alone."""
        from heaton_voxel.craft.build.machines.circuit import casing_members
        glass = LampSwitch(casing="minecraft:glass")
        self.assertEqual([str(member) for member
                          in casing_members("minecraft:glass")],
                         ["minecraft:glass"])
        self.assertIsNone(glass.cross())
        self.assertEqual([case[0] for case in glass.cases()],
                         ["lamp_switch", "lamp_switch_twin"])

    def test_a_mix_has_no_cross_and_its_cases_are_refused(self):
        switch = LampSwitch(casing=MixRuleTests.MIX)
        self.assertIsNone(switch.cross())
        with self.assertRaises(NBTError) as caught:
            switch.cases()
        self.assertEqual(str(caught.exception),
                         "LampSwitch on a Mix is picked at the world cells "
                         "it stands in: place it with at(x, y, z) or "
                         "turned(frame)")

    def test_the_cross_is_asked_for_the_line_role(self):
        """The second member is the line's, never another role's: an
        azalea crosses to a flowering azalea as a line stands on it, while
        a course or a leaf on an azalea has no second member at all."""
        azalea = "minecraft:azalea"
        switch = LampSwitch(casing=azalea)
        self.assertEqual(switch.cross(),
                         BlockState("minecraft:flowering_azalea"))
        self.assertEqual(switch.cross(),
                         casing_roles.cross_of(azalea, "line"))
        for role in ("course", "leaf"):
            with self.subTest(role=role):
                self.assertNotEqual(casing_roles.cross_of(azalea, role),
                                    switch.cross())
        self.assertEqual([case[0] for case in switch.cases()],
                         ["lamp_switch", "lamp_switch_twin",
                          "lamp_switch_cross"])

    def test_the_cross_is_read_once_a_value(self):
        switch = LampSwitch(casing=STONE)
        first = switch.cross()
        with mock.patch.object(amenities, "cross_of",
                               side_effect=AssertionError("read again")):
            self.assertIs(switch.cross(), first)
            switch.cases()


class FrameTests(SequenceAssertions):
    """The eight frames: each lays the rule's local cells through the
    frame, as its own layout, and the schematic route agrees."""

    SWITCH = LampSwitch(casing=STONE)

    def expected(self, frame: Frame, cells: dict) -> list:
        """``cells`` (local, state text) laid by ``frame``: each at
        ``frame.cell`` one row up, its state as ``frame.state`` turns it."""
        laid = []
        for (a, u, o), text in cells.items():
            x, y, z = frame.cell(a, u, o)
            laid.append(((x, y + 1, z),
                         str(frame.state(BlockState.parse(text)).canonical())))
        return sorted(laid)

    def test_every_frame_lays_the_local_cells_through_it(self):
        twin = self.SWITCH.twin()
        for name, place, cells in (
                ("switch", self.SWITCH.turned, local_cells()),
                ("twin", twin.turned, local_cells(repeater=REVERSED))):
            for frame in frames():
                with self.subTest(circuit=name, frame=frame):
                    placed = place(frame)
                    self.assertEqual(placed.frame, frame)
                    self.assertSequencesEqual(texts(placed.world_cells()),
                                              self.expected(frame, cells))

    def test_at_is_turned_by_a_frame_on_the_floor_block(self):
        placed = self.SWITCH.at(*ORIGIN)
        self.assertEqual(placed, self.SWITCH.turned(Frame(ORIGIN)))
        self.assertEqual(placed.frame, Frame(ORIGIN))
        x, y, z = ORIGIN
        self.assertEqual(placed.world_cells()[(x, y + 1, z)],
                         BlockState.parse(LEVER))
        self.assertEqual(placed.world_cells()[(x + 10, y + 1, z + 11)],
                         BlockState.parse(LAMP))
        self.assertEqual(placed.world_cells()[(x, y, z)], BlockState(STONE))
        self.assertEqual(placed.box(), ((x, y, z), (x + 10, y + 1, z + 11)))

    def test_the_port_and_the_net_turn_with_the_frame(self):
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.SWITCH.turned(frame)

                def laid(cell):
                    x, y, z = frame.cell(*cell)
                    return (x, y + 1, z)

                self.assertEqual(placed.world_ports(), {
                    "switch": Port("switch", laid(LampSwitch.LEVER),
                                   frame.heading("north"), "hand",
                                   laid(LampSwitch.STAND))})
                self.assertEqual(placed.world_nets(), (
                    Net("switch", (laid(LampSwitch.LEVER),),
                        (laid(LampSwitch.LAMP),), None),))
                self.assertEqual(placed.corner(), placed.box()[0])
                self.assertEqual(len(placed.claim()), 44)

    def test_the_eight_frames_are_eight_layouts(self):
        """An L turns every way, and its mirror the other: no two of the
        sixteen placed layouts, switch and twin, are one."""
        switch = [self.SWITCH.turned(frame).placed_digest()
                  for frame in frames()]
        twin = [self.SWITCH.twin().turned(frame).placed_digest()
                for frame in frames()]
        self.assertEqual(len(set(switch)), 8)
        self.assertEqual(len(set(twin)), 8)
        self.assertEqual(set(switch) & set(twin), set())
        self.assertEqual(switch[0], LAYOUT_DIGEST)
        self.assertEqual(twin[0], TWIN_DIGEST)
        for frame in frames():
            placed = self.SWITCH.turned(frame)
            self.assertEqual(placed.layout_digest(), LAYOUT_DIGEST)

    def test_the_identity_of_the_layout_text_in_eight_frames(self):
        """``schematic_digest(c.to_schematic(dv))`` is ``c.layout_digest()``
        unplaced and ``placed_digest()`` placed."""
        for rule in (self.SWITCH.circuit(), self.SWITCH.twin(),
                     LampSwitch(casing="minecraft:glass").circuit()):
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

    def test_each_frames_structure_is_its_cells_and_220_voids(self):
        """The structure the game is given: the cells' box, 44 blocks and a
        structure void in each of its 220 other cells, which the game
        leaves as its fresh box's air."""
        for frame in frames((0, 0, 0)):
            with self.subTest(frame=frame):
                placed = self.SWITCH.turned(frame)
                layout = placed.to_schematic(DATA_VERSION)
                turned = frame.quarters % 2 == 1
                self.assertEqual(layout.size,
                                 (12, 2, 11) if turned else (11, 2, 12))
                names = [layout.palette[slot].name
                         for slot in layout.indices()]
                self.assertEqual(len(names), 264)
                self.assertEqual(names.count("minecraft:structure_void"), 220)
                self.assertEqual(names.count("minecraft:air"), 0)
                self.assertEqual(len(layout_cells(layout)), 44)
                self.assertEqual(layout.block_entities, {})
                self.assertEqual(len(layout.entities), 0)

    def test_the_schematic_route_and_the_circuits_turn_agree(self):
        """``scenario.compile_cases`` turns the unturned layout by the lower
        tier's flip and turn, and the scenario's cells and props with it;
        the probe turns the circuit itself and maps each local cell to its
        world cell less the box's corner. In every frame the two give one
        layout, one placed digest and one compiled scenario, which
        ``scenario.Case`` takes -- woken at rest before the lever is used,
        every cell inside the box -- with the lever and the lamp where the
        scenario asks for them."""
        for rule, made, expect in (
                ("lamp_switch", self.SWITCH.circuit(), "pass"),
                ("lamp_switch_twin", self.SWITCH.twin(), "fail")):
            scenarios = self.SWITCH.scenarios()
            unturned = made.to_schematic(DATA_VERSION)
            routed = compile_cases(rule, "amenities", unturned, scenarios,
                                   origin=(0, 1, 0), expect=expect)
            self.assertEqual([(case.facing, case.mirrored) for case in routed],
                             list(FRAMES))
            for case in routed:
                frame = Frame((0, 0, 0), case.facing, mirrored=case.mirrored)
                with self.subTest(rule=rule, frame=frame):
                    placed = made.turned(frame)
                    layout = placed.to_schematic(DATA_VERSION)
                    low = placed.box()[0]

                    def cell_map(cell, placed=placed, low=low):
                        x, y, z = placed.world_cell(cell)
                        return (x - low[0], y - low[1], z - low[2])

                    compiled = scenarios[0].mapped(
                        cell_map, turn_props(case.mirrored, frame.quarters))
                    self.assertEqual(case.pin, made.layout_digest())
                    self.assertEqual(case.placed, placed.placed_digest())
                    self.assertSequencesEqual(texts(layout_cells(case.layout)),
                                              texts(layout_cells(layout)))
                    self.assertEqual(case.scenario, compiled)
                    circuit_case = Case(rule, "amenities", case.facing,
                                        case.mirrored, made.layout_digest(),
                                        layout, placed.placed_digest(),
                                        scenarios[0], compiled, expect)
                    self.assertEqual(circuit_case, case)
                    found = layout_cells(layout)
                    self.assertEqual(found[cell_map(LampSwitch.LEVER)].name,
                                     "minecraft:lever")
                    self.assertEqual(found[cell_map(LampSwitch.LAMP)],
                                     BlockState.parse(LAMP))


def switch_verdicts(made: Circuit) -> dict:
    """A verdict table as a run of the game would ship one for ``made``:
    a pass at each of the eight frames, over every hash class, each pinned
    to the turned layout's own placed digest. What the writer's tests
    patch ``proven.VERDICTS`` with, so the shipped table, which a new run
    of the game moves, is never what they read."""
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
            scenarios=("on_off",), scenario_digests=(ON_OFF_DIGEST,),
            failed=None, rule="lamp_switch", family="amenities",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class _PatchedTables(MachineSceneCase):
    """A test over patched verdict and play tables: ``self.verdicts`` and
    ``self.played`` stand in for ``proven.VERDICTS`` and ``proven.PLAYED``,
    both empty unless the test fills them."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.played: dict = {}
        self.classes: dict = {}
        for name, table in (("VERDICTS", self.verdicts),
                            ("PLAYED", self.played),
                            ("CLASSES", self.classes)):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)


class WriteTests(_PatchedTables):
    """``Builder.machine`` writing the switch: in each of the eight frames
    at a site of the scene that is interior, at ``run`` where the patched
    table has its verdicts; the twin refused by its unreached lamp; and a
    26.2 world refused, since the game ran it in 26.4 chunks."""

    SWITCH = LampSwitch(casing=STONE)

    #: Where the frames are laid in a scene: room for the switch every way,
    #: and an interior site in every frame.
    AT = (20, 63, 20)

    def test_the_class_table_is_patched_beside_the_verdicts(self):
        """``proven.CLASSES`` is the test's own empty table while
        ``VERDICTS`` and ``PLAYED`` are, so a smooth-stone switch is never
        ``equivalent`` from the shipped table once a run opens stone's
        class: ``proof.proof_of`` reads the table at the call."""
        self.assertIs(proven.CLASSES, self.classes)
        self.assertEqual(proven.CLASSES, {})
        self.assertIs(proven.VERDICTS, self.verdicts)
        self.assertIs(proven.PLAYED, self.played)

    def test_every_frame_is_written_at_run_and_stands_as_planned(self):
        self.verdicts.update(switch_verdicts(self.SWITCH.circuit()))
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = self.SWITCH.turned(frame)
                size = tuple(high - low + 1 for low, high
                             in zip(*placed.box(volume=False)))
                self.assertIsNotNone(site_class(placed.corner(), size))
                result = b.machine(placed,
                                   doorstep=placed.world_cell((0, -1, -3)))
                self.assertEqual(result.proof.level, "run")
                self.assertEqual((result.written, result.already), (22, 22))
                planned = placed.world_cells()
                standing = {cell: save.get_block(*cell) for cell in planned}
                self.assertSequencesEqual(
                    texts({cell: state.canonical()
                           for cell, state in standing.items()}),
                    texts(planned))
                report = b.finish()
                self.assertEqual(report.machines, [])
                self.assertEqual(report.machines_checked, 1)
                self.assertEqual({cell: save.get_block(*cell)
                                  for cell in planned}, standing)

    def test_the_twin_is_refused_by_its_lamp_the_lever_never_reaches(self):
        """With no verdict, and proof="static" said out loud, every check
        before the signals passes the twin -- it rests as written -- and
        the declared net finds its lamp unreached."""
        twin = self.SWITCH.twin().at(*self.AT)
        directory, save = self.scene()
        b = Builder(save)
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(twin, doorstep=twin.world_cell((0, -1, -3)),
                      proof="static")
        lamp = twin.world_cell(LampSwitch.LAMP)
        self.assertEqual(str(caught.exception).split(" -- ")[0],
                         "machine 'lamp switch, repeater reversed' would not "
                         "be wired as its rule says")
        finding, = caught.exception.faults
        self.assertIsInstance(finding, redstone.Finding)
        self.assertEqual((finding.kind, finding.net, finding.cell),
                         ("unreached", "switch", lamp))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_a_26_2_world_is_refused_by_default(self):
        self.verdicts.update(switch_verdicts(self.SWITCH.circuit()))
        directory, save = self.scene(4903)
        b = Builder(save)
        placed = self.SWITCH.at(*self.AT)
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=placed.world_cell((0, -1, -3)))
        self.assertIn("static, 26.4.1: the world was last saved by DataVersion "
                      "4903", str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)


class ExampleTests(_PatchedTables):
    """``examples/lamp_switch.py`` on a scene, its lever at a site that is
    interior, under a patched table of the switch's verdicts: a dry run,
    a write, two writes alike, a refusal and an open world."""

    #: The lever's column: the switch runs from (8, 63, 8) to (18, 64, 19),
    #: its doorstep at (8, 63, 5), in hash class 1.
    AT = (8, 8)

    def setUp(self):
        super().setUp()
        self.verdicts.update(switch_verdicts(LampSwitch(
            casing=STONE).circuit()))

    #: What the session says first at :data:`AT`, before anything is
    #: opened: where the switch stands, and the hash class of its site.
    FIRST = ("lamp switch at ((8, 63, 8), (18, 64, 19)), facing south, on "
             "minecraft:stone: hash class 1")

    def run_example(self, directory, **arguments) -> tuple:
        """``lamp_switch.run`` over the world at ``directory``: what it
        returned and what it printed."""
        printed: list = []
        found = lamp_switch.run(directory, *self.AT, out=printed.append,
                                **arguments)
        return found, printed

    def said(self, found, last: str) -> list:
        """What a session at :data:`AT` that wrote the switch says, line for
        line, as ``run`` said it before there was a ``lay``: where it
        stands and its hash class (:data:`FIRST`), the result described,
        the aftercare's report, the blocks the session changed, and
        ``last``, what was saved. The example's own words, pinned as it
        writes them; the result's and the report's are the library's, read
        off the session ``found``."""
        return [self.FIRST, found["result"].describe(),
                f"  {found['report']!r}", "the session changed 22 blocks",
                last]

    def test_run_is_lay_with_the_switch_and_says_what_lay_says(self):
        """``run`` is one call of ``lay``: a function making the switch of
        its casing -- which ``lay`` calls once the world and the name are
        checked, so a refusal of either comes before the casing's, as it
        always did: a name that is no plain name, or a write under a name
        whose directory somebody made by hand, which is left as it was,
        is said and a casing that does not parse, given with it, is not
        -- its label, its doorstep and nothing to say after its result,
        everything else handed on as given. And ``lay`` called so, over a
        scene of its own, says what ``run`` says, line for line."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(lamp_switch, "lay", recorded):
            found = lamp_switch.run(
                "a world", 3, 4, y=70, facing="west", mirrored=True,
                casing="minecraft:glass", write=True, name="switch-two",
                dimension="minecraft:the_nether", out=print)
        self.assertEqual(found, {"problems": []})
        (world, rule, x, z, keywords), = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, LampSwitch)
        self.assertEqual(rule(), LampSwitch(casing="minecraft:glass"))
        self.assertEqual(lamp_switch.DOORSTEP, (0, -1, -3))
        self.assertEqual(keywords, {
            "label": "lamp switch", "doorstep": (0, -1, -3), "y": 70,
            "facing": "west", "mirrored": True, "write": True,
            "name": "switch-two", "dimension": "minecraft:the_nether",
            "out": print})
        directory, _ = self.scene()
        unparsed = ("--casing", "minecraft:stone[")
        code, stdout, err = self.main(directory, "--at", "8", "8", *unparsed,
                                      "--name", "a/b")
        self.assertEqual((code, stdout), (2, ""))
        self.assertIn("error: the name is the worksite's directory under the "
                      "world's worksites, so a plain name such as "
                      "lamp-switch, not 'a/b', which holds '/'", err)
        self.assertNotIn("cannot parse", err)
        hand = os.path.join(os.path.abspath(directory), "worksites",
                            "lamp-switch")
        os.makedirs(hand)
        code, stdout, err = self.main(directory, "--at", "8", "8", *unparsed,
                                      "--write")
        self.assertEqual((code, stdout), (2, ""))
        self.assertIn(f"error: {hand} holds no manifest.json, so it is no "
                      f"worksite", err)
        self.assertNotIn("cannot parse", err)
        self.assertEqual(os.listdir(hand), [])
        said = []
        for session in (lamp_switch.run, functools.partial(
                lamp_switch.lay, rule=LampSwitch(casing=STONE),
                label="lamp switch", doorstep=lamp_switch.DOORSTEP,
                name="lamp-switch")):
            directory, _ = self.scene()
            printed: list = []
            found = session(directory, x=self.AT[0], z=self.AT[1],
                            out=printed.append)
            self.assertEqual(printed,
                             self.said(found, "dry run: nothing was saved"))
            said.append(printed)
        self.assertEqual(said[0], said[1])

    def test_the_name_it_offers_is_its_label_hyphenated(self):
        """A name that is no plain name is refused offering the example's
        own default in its place, which is its label hyphenated: the
        command line's default ``--name`` is ``lamp-switch``, the label
        ``lamp switch`` with its space a hyphen; ``worksite_directory``
        offers whatever ``example=`` names, and ``lamp-switch`` when it
        names none; and ``lay`` offers its label hyphenated, whatever rule
        it lays, so a session labeled ``retractable bridge`` offers
        ``retractable-bridge`` with no argument of its own -- before it
        makes the rule, which here would fail if it were made."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append(keywords)
            return {"problems": []}

        with mock.patch.object(lamp_switch, "lay", recorded):
            code, said, err = self.main("a world", "--at", "3", "4")
        self.assertEqual((code, said, err), (0, "", ""))
        keywords, = calls
        self.assertEqual(keywords["name"], "lamp-switch")
        self.assertEqual(keywords["name"],
                         keywords["label"].replace(" ", "-"))
        world = os.path.abspath("World")
        for example, words in (({}, "lamp-switch"), ({"example": "x"}, "x")):
            with self.subTest(example=example):
                with self.assertRaises(NBTError) as caught:
                    lamp_switch.worksite_directory(world, "a/b", **example)
                self.assertEqual(
                    str(caught.exception),
                    f"the name is the worksite's directory under the "
                    f"world's worksites, so a plain name such as {words}, "
                    f"not 'a/b', which holds '/'")

        def unmade():
            raise AssertionError("the rule is made only once the name is "
                                 "checked")

        directory, _ = self.scene()
        before = regions(directory)
        for label in ("retractable bridge", "hopper run", "lamp switch"):
            with self.subTest(label=label):
                printed: list = []
                with self.assertRaises(NBTError) as caught:
                    lamp_switch.lay(directory, unmade, *self.AT, label=label,
                                    name="a/b", write=True,
                                    out=printed.append)
                self.assertIn(f"so a plain name such as "
                              f"{label.replace(' ', '-')}, not 'a/b', which "
                              f"holds '/'", str(caught.exception))
                self.assertEqual(printed, [])
                self.assertLeftAsFound(directory, before)

    def test_a_dry_run_saves_nothing(self):
        directory, _ = self.scene()
        before = regions(directory)
        found, printed = self.run_example(directory)
        self.assertEqual(found["problems"], [])
        self.assertFalse(found["saved"])
        self.assertEqual(found["result"].proof.level, "run")
        self.assertEqual(printed,
                         self.said(found, "dry run: nothing was saved"))
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")))

    def test_a_write_builds_it_at_run_saves_and_accepts(self):
        """Saved and accepted, saying so last, line for line as ``run``
        said it before there was a ``lay``; its worksite over the switch
        and four blocks round it, and its protected ring three to four
        blocks out, each strip named beside the switch -- the example's
        own boxes and words, pinned as it records them."""
        directory, _ = self.scene()
        found, printed = self.run_example(directory, write=True)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        self.assertEqual(found["report"].machines, [])
        self.assertEqual(len(found["diff"]), 22)
        placed = found["result"].circuit
        self.assertEqual(placed.verify(MinecraftSave.load(directory)), [])
        with open(os.path.join(directory, "worksites", "lamp-switch",
                               "manifest.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        self.assertIsNotNone(manifest.get("accepted"))
        self.assertEqual(manifest["box"], [4, 4, 22, 23])
        self.assertEqual(
            {name: zone["box"] for name, zone in manifest["zones"].items()},
            {"beside the switch, north": [4, 59, 4, 22, 67, 5],
             "beside the switch, south": [4, 59, 22, 22, 67, 23],
             "beside the switch, west": [4, 59, 4, 5, 67, 23],
             "beside the switch, east": [21, 59, 4, 22, 67, 23]})
        self.assertEqual(printed, self.said(
            found, "saved and accepted; Worksite.rollback(world, "
                   "'lamp-switch') undoes it"))
        with mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            code = lamp_switch.main([directory, "--at", "8", "8"])
        self.assertEqual(code, 0, "a dry run over the switch standing finds "
                                  "it so")
        self.assertIn("0 written, 44 already standing", said.getvalue())

    def test_two_writes_encode_the_same_bytes(self):
        found = []
        for _ in range(2):
            directory, _ = self.scene()
            self.run_example(directory, write=True)
            found.append(regions(directory))
        self.assertEqual(sorted(found[0]), sorted(found[1]))
        for name in found[0]:
            self.assertTrue(found[0][name] == found[1][name], name)

    def main(self, *argv) -> tuple:
        """``lamp_switch.main(argv)``: its exit status, and what it printed
        to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            code = lamp_switch.main(list(argv))
        return code, said.getvalue(), err.getvalue()

    def assertLeftAsFound(self, directory, before):
        """Every region file the bytes it held, and no worksite left in the
        world: nothing was saved, so the snapshot a write took went with
        it."""
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    def test_a_lamp_beside_the_spot_refuses_it_and_nothing_is_saved(self):
        """Refused, with the reason on stderr: the world as it was, and the
        snapshot the write took taken out, so the same name writes the
        switch at another site."""
        directory, save = self.scene()
        save.set_block(10, 64, 10, "minecraft:redstone_lamp")
        save.save()
        before = regions(directory)
        code, _, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual(code, 2)
        self.assertIn("error: machine 'lamp-switch' would stand where a "
                      "thing beside it is not its own to change", err)
        self.assertLeftAsFound(directory, before)
        code, _, err = self.main(directory, "--at", "20", "20", "--write")
        self.assertEqual((code, err), (0, ""))
        with open(os.path.join(directory, "worksites", "lamp-switch",
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))

    def test_a_worksite_an_earlier_session_left_is_never_taken_out(self):
        """A write refused under a name an earlier write saved and accepted
        leaves that worksite as it stands: it is the way back from the
        earlier build."""
        directory, _ = self.scene()
        self.assertEqual(self.main(directory, "--at", "8", "8",
                                   "--write")[0], 0)
        manifest = os.path.join(directory, "worksites", "lamp-switch",
                                "manifest.json")
        with open(manifest, "rb") as handle:
            kept = handle.read()
        code, _, err = self.main(directory, "--at", "20", "20", "--write")
        self.assertEqual(code, 2)
        self.assertIn("resuming with different corners", err)
        with open(manifest, "rb") as handle:
            self.assertTrue(handle.read() == kept, "the manifest as it was")

    @staticmethod
    def tree(top) -> dict:
        """Everything under ``top``, by its path relative to it: each
        directory as None and each file as its bytes."""
        found = {}
        for root, directories, files in os.walk(top):
            for name in directories:
                found[os.path.relpath(os.path.join(root, name), top)] = None
            for name in files:
                path = os.path.join(root, name)
                with open(path, "rb") as handle:
                    found[os.path.relpath(path, top)] = handle.read()
        return found

    def assertHolds(self, top, kept):
        """``top`` holds what :meth:`tree` found in it before, no more and
        no less -- compared file by file, never as one diff of bytes."""
        found = self.tree(top)
        self.assertEqual(sorted(found), sorted(kept), f"what {top} holds")
        for name in found:
            self.assertTrue(found[name] == kept[name], name)

    def test_a_directory_made_by_hand_under_the_name_is_left_as_it_is(self):
        """A directory under the worksite's name that holds no manifest is
        no worksite: it is a backup somebody made by hand, as JeffWorld's
        building-swap-backup is. A write under that name is refused before
        anything is opened, whether the write would have been refused --
        which once took the directory out, backup and all -- or saved,
        which took its snapshot into it: the directory keeps what it held,
        and nothing of the session's goes into it. A dry run, whose
        snapshot is taken elsewhere, leaves it as it is too."""
        for lamp in (True, False):
            with self.subTest(refused_at_the_site=lamp):
                directory, save = self.scene()
                if lamp:
                    save.set_block(10, 64, 10, "minecraft:redstone_lamp")
                    save.save()
                home = os.path.join(os.path.abspath(directory), "worksites")
                hand = os.path.join(home, "handmade")
                os.makedirs(os.path.join(hand, "20260818-124001"))
                with open(os.path.join(hand, "20260818-124001", "backup.txt"),
                          "wb") as handle:
                    handle.write(b"a person's own backup")
                before, kept = regions(directory), self.tree(hand)
                code, said, err = self.main(directory, "--at", "8", "8",
                                            "--name", "handmade", "--write")
                self.assertHolds(hand, kept)
                self.assertEqual((code, said), (2, ""))
                self.assertIn(f"error: {hand} holds no manifest.json, so it "
                              f"is no worksite: what somebody made there by "
                              f"hand", err)
                code, _, _ = self.main(directory, "--at", "8", "8",
                                       "--name", "handmade")
                self.assertEqual(code, 2 if lamp else 0)
                self.assertHolds(hand, kept)
                self.assertEqual(os.listdir(home), ["handmade"])
                after = regions(directory)
                self.assertEqual(sorted(after), sorted(before))
                for name in after:
                    self.assertTrue(after[name] == before[name], name)

    def test_a_file_under_the_name_is_left_as_it_is(self):
        """What stands under the worksite's name and is no directory -- a
        file somebody left there -- is no worksite either: a write is
        refused before anything is printed, and the file keeps its
        bytes."""
        directory, _ = self.scene()
        home = os.path.join(os.path.abspath(directory), "worksites")
        os.makedirs(home)
        left = os.path.join(home, "lamp-switch")
        with open(left, "wb") as handle:
            handle.write(b"a person's own notes")
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertIn(f"error: {left} holds no manifest.json, so it is no "
                      f"worksite", err)
        self.assertHolds(home, {"lamp-switch": b"a person's own notes"})
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)

    def test_a_refused_write_takes_out_only_what_it_made(self):
        """In a world whose worksites already hold a backup made by hand,
        or nothing at all -- as a retire of its last worksite leaves them
        -- a write under another name that the writer refuses, after its
        snapshot was taken, takes that snapshot out and nothing else: the
        backup holds what it held, and the worksites directory, there
        before the call, stays."""
        for backup in (True, False):
            with self.subTest(backup=backup):
                directory, save = self.scene()
                save.set_block(10, 64, 10, "minecraft:redstone_lamp")
                save.save()
                home = os.path.join(os.path.abspath(directory), "worksites")
                os.makedirs(home)
                if backup:
                    os.makedirs(os.path.join(home, "handmade"))
                    with open(os.path.join(home, "handmade", "backup.txt"),
                              "wb") as handle:
                        handle.write(b"a person's own backup")
                before, kept = regions(directory), self.tree(home)
                code, _, err = self.main(directory, "--at", "8", "8",
                                         "--write")
                self.assertEqual(code, 2)
                self.assertIn("error: machine 'lamp-switch' would stand where "
                              "a thing beside it is not its own to change",
                              err)
                self.assertTrue(os.path.isdir(home), "the worksites stay")
                self.assertHolds(home, kept)
                after = regions(directory)
                self.assertEqual(sorted(after), sorted(before))
                for name in after:
                    self.assertTrue(after[name] == before[name], name)

    def test_a_directory_made_while_the_world_is_read_is_left_as_it_is(self):
        """The check for a directory under the name comes before anything
        is printed, and the snapshot's own directory is made after it in
        one step nothing can come between, so a directory somebody makes
        there in between -- here while the first line is printed -- is no
        more written into than one there before the call: the write is
        refused as the check refuses, its snapshot taken nowhere, and the
        directory keeps what it held."""
        directory, _ = self.scene()
        before = regions(directory)
        target = os.path.join(os.path.abspath(directory), "worksites",
                              "lamp-switch")
        printed: list = []

        def out(line):
            if not printed:
                os.makedirs(target)
                with open(os.path.join(target, "theirs.txt"),
                          "wb") as handle:
                    handle.write(b"somebody else's")
            printed.append(line)

        with self.assertRaises(NBTError) as caught:
            lamp_switch.run(directory, *self.AT, write=True, out=out)
        self.assertTrue(str(caught.exception).startswith(
            f"{target} holds no manifest.json, so it is no worksite"),
            str(caught.exception))
        self.assertEqual(len(printed), 1)
        self.assertHolds(target, {"theirs.txt": b"somebody else's"})
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)

    def assertWholeSnapshot(self, target):
        """``target`` holds a worksite's manifest and every copy it
        records, as it recorded it; the manifest, read."""
        left = self.tree(target)
        self.assertIn("manifest.json", left)
        manifest = json.loads(left["manifest.json"])
        copies = {os.path.join("files", *rel.split("/")): digest
                  for rel, digest in manifest["files"].items()
                  if digest is not None}
        self.assertTrue(copies)
        for rel, digest in copies.items():
            self.assertIn(rel, left, "the whole snapshot")
            self.assertEqual(hashlib.sha256(left[rel]).hexdigest(), digest,
                             rel)
        return manifest

    def test_a_take_out_cut_short_leaves_no_manifest_over_part_of_one(self):
        """A write that saves nothing takes its snapshot out manifest
        first, so a file there it cannot remove -- one another process
        holds open, as Windows' indexer and Defender hold a file just
        written -- leaves the whole snapshot or no worksite: never a
        manifest over part of a snapshot, which a write at the same site
        would resume and then find its copies gone. What it leaves is the
        last thing it says."""
        fault = "machine 'lamp-switch': (8, 64, 9) holds what nothing planned"
        unlink = os.unlink
        for held in ("manifest.json", "r.0.0.mca"):
            with self.subTest(held=held):
                directory, _ = self.scene()
                before = regions(directory)
                target = os.path.join(os.path.abspath(directory),
                                      "worksites", "lamp-switch")

                def stuck(path, *args, held=held, **kwargs):
                    if os.path.basename(os.fsdecode(path)) == held:
                        raise PermissionError(13, "held open by another "
                                                  "process", os.fsdecode(path))
                    return unlink(path, *args, **kwargs)

                with mock.patch.object(MachineMixin, "_machines_checked_again",
                                       return_value=([fault], [], [])), \
                        mock.patch("os.unlink", stuck):
                    found, printed = self.run_example(directory, write=True)
                self.assertEqual(found["problems"], [f"finish(): {fault}"])
                self.assertFalse(found["saved"])
                if held == "manifest.json":
                    self.assertWholeSnapshot(target)
                    self.assertTrue(printed[-1].startswith(
                        f"{target} stays whole, the snapshot of a write that "
                        f"saved nothing, since its manifest.json could not "
                        f"be taken out ("), printed[-1])
                    self.assertTrue(printed[-1].endswith(
                        "): remove it by hand"), printed[-1])
                else:
                    left = self.tree(target)
                    self.assertTrue(left)
                    self.assertNotIn("manifest.json", left)
                    self.assertEqual(printed[-1], (
                        f"part of {target} stays, which could not be taken "
                        f"out; it holds no manifest.json, so it is no "
                        f"worksite: remove it by hand"))
                after = regions(directory)
                self.assertEqual(sorted(after), sorted(before))
                for name in after:
                    self.assertTrue(after[name] == before[name], name)

    def test_an_interrupt_before_the_save_takes_the_snapshot_out(self):
        """An interrupt before the save -- here in finish() -- takes the
        snapshot out as a refusal does, and is raised: nothing was saved,
        so nothing of the session stays."""
        directory, _ = self.scene()
        before = regions(directory)
        with mock.patch.object(Builder, "finish",
                               side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.main(directory, "--at", "8", "8", "--write")
        self.assertLeftAsFound(directory, before)

    def test_a_save_that_stops_short_keeps_its_snapshot_and_says_so(self):
        """Once the save has begun, the snapshot is the way back from
        whatever of the world it wrote, so a save that stops short -- a
        disk that fills, an interrupt -- keeps it whole and not accepted,
        and the last thing said is where it is and what puts the world
        back; the stop itself is raised."""
        for stop in (OSError(28, "No space left on device"),
                     KeyboardInterrupt()):
            with self.subTest(stop=type(stop).__name__):
                directory, _ = self.scene()
                target = os.path.join(os.path.abspath(directory),
                                      "worksites", "lamp-switch")
                printed: list = []
                with mock.patch.object(MinecraftSave, "save",
                                       side_effect=stop):
                    with self.assertRaises(type(stop)):
                        lamp_switch.run(directory, *self.AT, write=True,
                                        out=printed.append)
                self.assertIsNone(
                    self.assertWholeSnapshot(target)["accepted"])
                self.assertEqual(printed[-1], (
                    f"the save stopped short: {target} stays, not accepted, "
                    f"and Worksite.rollback(world, 'lamp-switch') puts back "
                    f"whatever of the world it wrote"))

    def test_a_save_left_unaccepted_says_how_to_undo_it(self):
        """A save that went through and was not accepted keeps its snapshot,
        not accepted, and the last thing said is what undoes the save: when
        what reached the disk is not what was built -- found, saved, and an
        exit of 1 -- and when the accept itself fails, which is raised."""
        def unread(site, *corners, save=None):
            found = diff(site, *corners, save=save)
            return found if save is None else type(found)()

        diff = Worksite.diff
        undo = ("stays, not accepted: Worksite.rollback(world, 'lamp-switch') "
                "puts back what was saved")
        with mock.patch.object(Worksite, "diff", unread):
            directory, _ = self.scene()
            target = os.path.join(os.path.abspath(directory), "worksites",
                                  "lamp-switch")
            found, printed = self.run_example(directory, write=True)
            self.assertTrue(found["saved"])
            self.assertEqual(found["problems"],
                             ["what reached the disk is not what was built"])
            self.assertEqual(printed[-2:], [
                "FOUND: what reached the disk is not what was built",
                f"{target} {undo}"])
            self.assertIsNone(self.assertWholeSnapshot(target)["accepted"])
            directory, _ = self.scene()
            self.assertEqual(self.main(directory, "--at", "8", "8",
                                       "--write")[0], 1)
        directory, _ = self.scene()
        target = os.path.join(os.path.abspath(directory), "worksites",
                              "lamp-switch")
        printed = []
        with mock.patch.object(Worksite, "accept",
                               side_effect=OSError(13, "Permission denied")):
            with self.assertRaises(OSError):
                lamp_switch.run(directory, *self.AT, write=True,
                                out=printed.append)
        self.assertEqual(printed[-1], f"{target} {undo}")
        self.assertIsNone(self.assertWholeSnapshot(target)["accepted"])

    def test_a_write_at_an_earlier_worksites_own_site_resumes_it(self):
        """An earlier worksite is never taken out, but a write at its own
        site resumes it, as Worksite.open resumes one: once its build is
        rolled back, the switch is written again under the same name,
        saved, and the same snapshot accepted again."""
        directory, _ = self.scene()
        self.assertEqual(self.main(directory, "--at", "8", "8",
                                   "--write")[0], 0)
        manifest = os.path.join(directory, "worksites", "lamp-switch",
                                "manifest.json")
        with open(manifest, encoding="utf-8") as handle:
            first = json.load(handle)
        Worksite.rollback(directory, "lamp-switch")
        code, _, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, err), (0, ""))
        with open(manifest, encoding="utf-8") as handle:
            again = json.load(handle)
        self.assertEqual((again["created"], again["files"]),
                         (first["created"], first["files"]),
                         "the same snapshot")
        self.assertIsNotNone(again["accepted"])

    def test_a_path_that_is_no_save_is_refused_before_anything_is_made(self):
        """A directory that is no save -- no level.dat -- is refused as the
        library refuses one, before anything is printed and before a write
        makes its snapshot's directory there, ``--y`` given or not."""
        directory = tempfile.mkdtemp(prefix="no-save-")
        self.addCleanup(shutil.rmtree, directory, ignore_errors=True)
        for argv in ((), ("--y", "63")):
            with self.subTest(argv=argv):
                code, said, err = self.main(directory, "--at", "8", "8",
                                            *argv, "--write")
                self.assertEqual((code, said), (2, ""))
                self.assertIn("does not look like a Minecraft save: no "
                              "level.dat", err)
                self.assertEqual(os.listdir(directory), [])

    def test_a_casing_that_does_not_parse_is_an_error_and_writes_nothing(self):
        directory, _ = self.scene()
        before = regions(directory)
        code, _, err = self.main(directory, "--at", "8", "8", "--casing",
                                 "minecraft:stone[", "--write")
        self.assertEqual(code, 2)
        self.assertIn("error: cannot parse block state 'minecraft:stone['",
                      err)
        self.assertLeftAsFound(directory, before)

    def test_a_name_that_is_no_plain_name_is_refused(self):
        """The name is one directory under the world's worksites, and a
        world is copied from one system to another, so it is refused on
        every system where it is no plain name on any: a separator of
        either kind; a colon, since on Windows ``C:x`` is a directory on
        drive C wherever the world is and ``C:`` that drive's current one;
        a NUL; a space or a period at its end, which Windows drops, so
        that ``.. `` is the world itself; a name Windows keeps for a
        device, in any case and whatever follows a period, which there is
        the device wherever the world is; any other character Windows
        refuses in a name; and a name beginning ``.retiring-``, in any
        case, which the worksite tools read as no worksite: so spelled, a
        retire cut short, which a retire of the name after it deletes, and
        in another case misnamed. Each is refused before anything is opened
        or printed, saying why where a reason is not plain, and nothing is
        written."""
        device = ", which Windows reads as one of its devices"
        retire = (", which the worksite tools read as a retire cut short, "
                  "never a worksite")
        why = {"aux": device, "CON": device, "nul.txt": device,
               "Com1": device, "lpt\u00b9": device, "conout$.log": device,
               ".retiring-lamp": retire, ".Retiring-lamp": retire}
        why.update((f"lamp{mark}switch", f", which holds {mark!r}")
                   for mark in '?*|"<>\t')
        for name in ("../elsewhere", "..\\elsewhere", "C:x", "C:", "", ".",
                     "..", ".. ", "lamp-switch.", "lamp-switch ",
                     "lamp\0switch", *why):
            with self.subTest(name=name):
                directory, _ = self.scene()
                before = regions(directory)
                code, said, err = self.main(directory, "--at", "8", "8",
                                            "--name", name, "--write")
                self.assertEqual((code, said), (2, ""))
                self.assertIn("so a plain name such as lamp-switch", err)
                if name in why:
                    self.assertIn(f"not {name!r}{why[name]}\n", err)
                self.assertLeftAsFound(directory, before)

    #: Names a person would give a worksite, which every system takes.
    PLAIN = ("lamp-switch", "lamp switch", "Lamp Switch 2", "lamp.switch",
             "lamp_switch.v2", "caf\u00e9", "\u706f", "console",
             "auxiliary", "aux-lamp", "com10", "lpt0", "nul-check",
             "2026-11-23", "lamp (north)", "lamp's", "#1", "retiring-lamp",
             ".lamp")

    #: Names Windows reads as something else -- a device, in the cases and
    #: forms it reads one in, a character it refuses, a stream of a file
    #: (``lamp:switch`` is the stream switch of the file lamp), an end it
    #: drops.
    WINDOWS_KEEPS = ("CON", "con", "Con.txt", "nul .tar.gz", "AUX", "prn",
                     "COM1", "com9", "LPT\u00b2", "COM\u00b3.log", "conin$",
                     "CONOUT$.x", "a<b", "a>b", 'a"b', "a|b", "a?b", "a*b",
                     "a\x01b", "a\x1fb", "tab\tname", "lamp:switch", "x.",
                     "x ")

    #: Names a drive qualifies on Windows -- ``a:b`` is the directory b in
    #: drive a's current one, wherever the world is, and ``c:`` that one
    #: itself -- which the standard library reads as a path on that drive,
    #: not as a reserved name: ``ntpath.isreserved`` splits the drive off
    #: and judges what is left, so it passes every one of them.
    ON_A_DRIVE = ("a:b", "c:", "Z:lamp")

    def test_the_names_windows_keeps_are_refused_and_plain_ones_taken(self):
        """Each name the standard library reads as reserved on Windows --
        ``ntpath.isreserved``, from Python 3.13, which these are held to
        where it is there -- is refused on every system and under
        ``ntpath``, and so is each name a drive qualifies, which that
        function passes, the drive split off; each name a person would give
        a worksite is taken by both; and the prefix of a retire cut short
        is the worksite tools' own, refused in any case."""
        reserved = getattr(ntpath, "isreserved", None)
        systems = ((os.path, os.path.abspath("World")),
                   (ntpath, "D:\\saves\\World"))
        for name in self.WINDOWS_KEEPS:
            with self.subTest(name=name):
                if reserved is not None:
                    self.assertTrue(reserved(name))
                for path, world in systems:
                    with self.assertRaises(NBTError):
                        lamp_switch.worksite_directory(world, name, path=path)
        for name in self.ON_A_DRIVE:
            with self.subTest(name=name):
                self.assertNotEqual(ntpath.splitdrive(name)[0], "")
                if reserved is not None:
                    self.assertFalse(reserved(name),
                                     "the standard library reads it as "
                                     "reserved now: it belongs in "
                                     "WINDOWS_KEEPS")
                for path, world in systems:
                    with self.assertRaises(NBTError):
                        lamp_switch.worksite_directory(world, name, path=path)
        for name in self.PLAIN:
            with self.subTest(name=name):
                if reserved is not None:
                    self.assertFalse(reserved(name))
                for path, world in systems:
                    self.assertEqual(
                        lamp_switch.worksite_directory(world, name, path=path),
                        path.join(world, "worksites", name))
        self.assertEqual(lamp_switch.RETIRING, worksite._RETIRING)
        for name in (".retiring-lamp", ".Retiring-lamp", ".RETIRING-x"):
            with self.subTest(name=name):
                for path, world in systems:
                    with self.assertRaises(NBTError):
                        lamp_switch.worksite_directory(world, name, path=path)
        # The example keeps its own copy of the rule the library holds every
        # worksite name to; the two answer alike, refusal for refusal.
        for name in (self.PLAIN + self.WINDOWS_KEEPS + self.ON_A_DRIVE
                     + (".retiring-lamp", ".Retiring-lamp", "../x", "")):
            for path, world in systems:
                with self.subTest(name=name, path=path.__name__):
                    answers = []
                    for rule in (lamp_switch.worksite_directory,
                                 worksite.worksite_directory):
                        try:
                            answers.append(rule(world, name, path=path))
                        except NBTError:
                            answers.append(None)
                    self.assertEqual(answers[0], answers[1])

    def test_a_name_is_held_to_what_windows_makes_of_it(self):
        """``worksite_directory`` joined and resolved as Windows does, by
        ``ntpath``: a name a drive qualifies is a path on that drive,
        wherever the world is -- ``C:x`` the directory x in drive C's
        current one and ``C:`` that one itself, and ``D:x`` on the world's
        own drive x under worksites, under another name -- so each is
        refused, as are the devices Windows keeps and the characters it
        refuses, which only Windows itself would resolve; and a plain name
        lands under the world's worksites."""
        world = "D:\\saves\\World"
        self.assertEqual(ntpath.join(world, "worksites", "C:x"), "C:x")
        self.assertEqual(ntpath.join(world, "worksites", "C:"), "C:")
        self.assertEqual(ntpath.join(world, "worksites", "D:x"),
                         "D:\\saves\\World\\worksites\\x")
        for name in ("C:x", "C:", "c:", "D:x", "..\\elsewhere",
                     "../elsewhere", "lamp-switch.", ".. ", "aux", "CON",
                     "nul.txt", "lamp?", "lamp|switch"):
            with self.subTest(name=name):
                with self.assertRaises(NBTError) as caught:
                    lamp_switch.worksite_directory(world, name, path=ntpath)
                self.assertIn("so a plain name such as lamp-switch",
                              str(caught.exception))
        self.assertEqual(
            lamp_switch.worksite_directory(world, "lamp-switch", path=ntpath),
            "D:\\saves\\World\\worksites\\lamp-switch")

    def test_a_name_the_system_resolves_elsewhere_is_refused(self):
        """Whatever else a system makes of a name, it is a plain name only
        where it resolves directly under the world's worksites: under a
        stand-in system that resolves ``mirror`` in any directory to
        another drive, ``mirror`` is refused and ``lamp-switch`` taken.
        (Windows' own devices are refused by name, before any system is
        asked: ``CON`` is the device rule's.)"""
        def abspath(path):
            if ntpath.basename(path) == "mirror":
                return "E:\\mirror"
            return ntpath.abspath(path)

        windows = types.SimpleNamespace(join=ntpath.join,
                                        dirname=ntpath.dirname,
                                        abspath=abspath)
        world = "D:\\saves\\World"
        with self.assertRaises(NBTError) as caught:
            lamp_switch.worksite_directory(world, "mirror", path=windows)
        self.assertEqual(str(caught.exception).split(" so ")[-1],
                         "a plain name such as lamp-switch, not 'mirror', "
                         "which resolves elsewhere")
        self.assertEqual(
            lamp_switch.worksite_directory(world, "lamp-switch",
                                           path=windows),
            "D:\\saves\\World\\worksites\\lamp-switch")

    def test_what_a_check_finds_is_saved_nowhere_and_exits_1(self):
        """Moving water in the box, far from the line: the switch is
        written, the audit finds the water moving, and nothing is saved --
        the dry run and the write each exit 1."""
        directory, save = self.scene()
        save.set_block(17, 64, 9, "minecraft:water[level=3]")
        save.save()
        before = regions(directory)
        found, printed = self.run_example(directory, write=True)
        self.assertTrue(found["problems"])
        self.assertTrue(any(problem.startswith("audit: moving water")
                            for problem in found["problems"]),
                        found["problems"])
        self.assertFalse(found["saved"])
        self.assertIn("nothing was saved", printed[-1])
        self.assertLeftAsFound(directory, before)
        for argv in (("--at", "8", "8"), ("--at", "8", "8", "--write")):
            with self.subTest(argv=argv):
                self.assertEqual(self.main(directory, *argv)[0], 1)
                self.assertLeftAsFound(directory, before)

    def test_what_each_check_finds_is_one_of_its_problems(self):
        """A water source in the box, far from the line, runs at the next
        update, which the box's audit names; sand over a hole two blocks
        from the line and above the box, which finish() names. Each is a
        problem in its own words, and nothing is saved."""
        leaks = [f"audit: {cell}: the water at (17, 64, 9) spreads into the "
                 f"minecraft:air"
                 for cell in ((16, 64, 9), (17, 64, 8), (17, 64, 10),
                              (18, 64, 9))]
        sand = ("the game will not keep (10, 65, 9): minecraft:sand -- it "
                "falls through the minecraft:air under it at the next block "
                "update")
        for blocks, problems in (
                ({(17, 64, 9): "minecraft:water"}, leaks),
                ({(10, 64, 9): "minecraft:air",
                  (10, 65, 9): "minecraft:sand"}, [sand])):
            with self.subTest(blocks=blocks):
                directory, save = self.scene()
                for cell, block in blocks.items():
                    save.set_block(*cell, block)
                save.save()
                before = regions(directory)
                found, _ = self.run_example(directory, write=True)
                for problem in problems:
                    self.assertIn(problem, found["problems"])
                if len(problems) == 1:
                    self.assertEqual(found["problems"], problems)
                self.assertFalse(found["saved"])
                self.assertLeftAsFound(directory, before)

    def test_a_machine_fault_finish_finds_is_a_problem(self):
        """What finish() lists checking the machine again is one of the
        problems, and keeps the build from the disk."""
        directory, _ = self.scene()
        before = regions(directory)
        fault = "machine 'lamp-switch': (8, 64, 9) holds what nothing planned"
        with mock.patch.object(MachineMixin, "_machines_checked_again",
                               return_value=([fault], [], [])):
            found, _ = self.run_example(directory, write=True)
            self.assertEqual(found["problems"], [f"finish(): {fault}"])
            self.assertFalse(found["saved"])
            self.assertEqual(self.main(directory, "--at", "8", "8")[0], 1)
        self.assertLeftAsFound(directory, before)

    def test_a_seamed_site_says_how_far_to_move_and_claims_no_run(self):
        """At a site whose footprint crosses a hash seam the first line
        names the seam and the shifts that would make it interior, before
        anything is opened, and says nothing of what the game ran; the
        default proof then refuses it."""
        directory, _ = self.scene()
        printed: list = []
        with self.assertRaises(Refused) as caught:
            lamp_switch.run(directory, 0, -12, out=printed.append)
        self.assertEqual(printed, [
            "lamp switch at ((0, 63, -12), (10, 64, -1)), facing south, on "
            "minecraft:stone: hash seamed, residue 0xfda95; moved by any of "
            "[(0, 0, -3), (0, 0, 12), (0, -66, 0), (0, 342, 0), (-2027, 0, "
            "0), (10572, 0, 0)] it stands on an interior site, which a "
            "verdict can cover"])
        self.assertIn("static, 26.4.1", str(caught.exception))

    def test_a_log_of_both_streams_says_the_class_before_the_refusal(self):
        """Run into one log, as a report or CI captures a run, stdout is
        held in a buffer until it is flushed and stderr is not: the site's
        class, printed before anything is opened, still comes first in the
        log, ahead of the refusal it explains."""
        directory, _ = self.scene()
        log: list = []

        class Held(io.StringIO):
            """stdout into a pipe or a file: nothing lands until a flush."""

            def flush(self):
                log.append(self.getvalue())
                self.seek(0)
                self.truncate()

        class Said(io.StringIO):
            """stderr: each write lands as it is made."""

            def write(self, text):
                log.append(text)
                return len(text)

        held = Held()
        with mock.patch("sys.stdout", held), mock.patch("sys.stderr", Said()):
            code = lamp_switch.main([directory, "--at", "0", "-12"])
        held.flush()  # what the process's exit flushes
        text = "".join(log)
        self.assertEqual(code, 2)
        self.assertIn("hash seamed", text)
        self.assertLess(text.index("lamp switch at ((0, 63, -12)"),
                        text.index("error: "), text)

    def test_an_open_world_is_refused(self):
        """Refused before anything else is asked of the call: a casing that
        does not parse, given with it, is not what is said."""
        directory, _ = self.scene()
        with mock.patch.object(lamp_switch, "world_is_open",
                               return_value=True):
            with self.assertRaises(NBTError) as caught:
                self.run_example(directory)
            self.assertIn("is open in Minecraft", str(caught.exception))
            with mock.patch("sys.stderr", new_callable=io.StringIO):
                self.assertEqual(lamp_switch.main([directory, "--at", "8",
                                                   "8"]), 2)
            with mock.patch("sys.stderr", new_callable=io.StringIO) as err:
                self.assertEqual(lamp_switch.main(
                    [directory, "--at", "8", "8", "--casing",
                     "minecraft:stone["]), 2)
            self.assertIn("is open in Minecraft", err.getvalue())
            self.assertNotIn("cannot parse", err.getvalue())


# --------------------------------------------------------------------------
# What the game answered: the shipped proven.py and the family's
# fixture, nothing patched
# --------------------------------------------------------------------------

#: Where the game's answers for the switch and its twin are vendored, by
#: ``python tools/probe_machines.py --version 26.4 --rule LampSwitch``.
AMENITIES = os.path.join(_ROOT, "fixtures", "machines", "amenities.json")

#: What a pin that no longer holds says: how to run the family again.
RERUN = ("to run the family again: python tools/probe_machines.py --version "
         "26.4 --rule LampSwitch")

#: The twin's failure, the same in every frame since it is said in the
#: cells its scenario was written in: four ticks after the lever's pull,
#: the window lit_after gives it, its lamp is still dark.
TWIN_FAILED = ("on_off: lit_after at (10, 0, 11) asked {lit: true}, found "
               "minecraft:redstone_lamp[lit=false] at tick 24")

#: A seamed site: its position hash is 100, under the 993 an interior
#: site's footprint needs below it.
SEAM = (100 - 31 * 64, 64, 0)


def box_cells(snapshot, size) -> dict:
    """``{cell: state text}`` of one snapshot of a vendored trace: a state
    a cell of the case's structure box in its margin of one, ``x``
    fastest, then ``z``, then ``y`` -- the order a structure box is
    indexed in -- each cell relative to the low corner of the layout's
    cells, so the margin runs from -1 to the size on each axis."""
    width, _, length = (side + 2 for side in size)
    palette = snapshot["palette"]
    return {(index % width - 1, index // (width * length) - 1,
             index // width % length - 1): palette[slot]
            for index, slot in enumerate(snapshot["cells"])}


@functools.lru_cache(maxsize=None)
def vendored() -> tuple:
    """``(verdicts, records, snapshots)``: :data:`AMENITIES` read once a
    module run and handed out read-only, so no test changes what the next
    one reads -- through the harness's two loaders,
    ``scenario.read_verdicts`` (``{pin: (Verdict, ...)}``) and
    ``scenario.read_cases`` (one ``CaseRecord`` a case, in the fixture's
    order), and, for what neither keeps, as the JSON it is: each case's
    snapshots by name, decoded by :func:`box_cells`, by ``(rule, facing,
    mirrored)``. A memo, held to the loaders and to the file read
    uncached by ``ProofTests``."""
    table = sc.read_verdicts(AMENITIES)
    records = sc.read_cases(AMENITIES)
    with open(AMENITIES, encoding="utf-8") as handle:
        data = json.load(handle)
    snapshots = {}
    for case in data["cases"]:
        taken = data["traces"][case["trace"]]["snapshots"]
        snapshots[(case["rule"], case["facing"], case["mirrored"])] = (
            types.MappingProxyType({
                name: types.MappingProxyType(box_cells(snapshot, case["size"]))
                for name, snapshot in taken.items()}))
    return (types.MappingProxyType(table),
            tuple(record._replace(
                measures=types.MappingProxyType(record.measures))
                for record in records),
            types.MappingProxyType(snapshots))


def interior_site(index: int) -> tuple:
    """A world cell at which the low corner of a lamp switch's cells, in
    any frame, stands on an interior site of hash class ``index``: its
    position hash's bits 16-19 are the class's high nibble, and its low 16
    bits 2000 and the low nibble -- over the 993 the switch's footprint
    needs below it, and under the 65535 less the 11,605 it needs above."""
    low, high = index % 16, index // 16
    return (65536 * high + 2000 + low - 31 * 64, 64, 0)


def placed_at(made: Circuit, facing: str, mirrored: bool, corner) -> Circuit:
    """``made`` turned facing ``facing``, mirrored or not, by a frame whose
    origin puts the low corner of its cells at ``corner``."""
    turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
    origin = tuple(want - have for want, have in zip(corner, turned.corner()))
    return made.turned(Frame(origin, facing, mirrored=mirrored))


def turn_words(facing: str, mirrored: bool) -> str:
    """A turn and hand as a proof says them: ``facing west mirrored``."""
    return f"facing {facing}" + (" mirrored" if mirrored else "")


def cells_size(placed: Circuit) -> tuple:
    """The size of a placed circuit's cells' box, as a site is classed."""
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


class ProofTests(MachineSceneCase):
    """What the game answered for the switch and its twin, as the shipped
    ``proven.py`` and ``fixtures/machines/amenities.json`` hold it, nothing
    patched: the family's three layouts, the cross-run on andesite among
    them; the switch run in every frame at every hash class, each
    verdict pinned to the turned layout the game placed; the twin failed
    in every frame and in every copy; the measures and the wake, which no
    verdict keeps, read per case through ``scenario.read_cases``; a cell
    moved, and a seamed site, static.

    Every lookup is ``proof_of`` over the shipped table, called as the
    writer calls it, for the switch placed so the low corner of its cells
    is the site asked about; a layout no verdict pins at a frame fails by
    name, with the command that runs it (``scenario.pin_message``).
    Shown on a scratch copy, each pin fails when what it pins moves: a
    case's measure, held count, wake or placed digest in the fixture; a
    verdict's placed digest, or the twin's outcome, in ``proven.py``; the
    repeater's delay, or a window of the scenario, in the rule."""

    SWITCH = LampSwitch(casing=STONE)

    def pinned(self, made: Circuit, facing: str, mirrored: bool,
               rule: str = "lamp_switch"):
        """The shipped verdict for ``made`` at ``(facing, mirrored)``, or
        the test failed by name: the rule, the frame, the layout and the
        command that runs it (``scenario.pin_message``)."""
        found = verdict_for(made.layout_digest(), facing, mirrored)
        if found is None:
            self.fail(pin_message(types.SimpleNamespace(
                rule=rule, facing=facing, mirrored=mirrored,
                pin=made.layout_digest())))
        return found

    def look(self, made: Circuit, facing: str, mirrored: bool,
             corner) -> Proof:
        """What the writer looks up for ``made`` placed facing ``facing``,
        mirrored or not, the low corner of its cells at ``corner``, in a
        26.4 world before it reads a chunk: ``proof_of`` over the shipped
        table, called as ``Builder.machine`` calls it."""
        placed = placed_at(made, facing, mirrored, corner)
        self.assertEqual(placed.corner(), tuple(corner))
        low, _ = placed.box(volume=False)
        return proof_of(placed.layout_digest(), facing=placed.frame.facing,
                        mirrored=placed.frame.mirrored,
                        placed=placed.placed_digest(), reference=low,
                        size=cells_size(placed), world_version=DATA_VERSION)

    def records(self) -> dict:
        """The vendored cases by ``(rule, facing, mirrored)``."""
        _, read, _ = vendored()
        return {(record.rule, record.facing, record.mirrored): record
                for record in read}

    def test_the_fixture_is_read_once_as_its_loaders_read_it(self):
        """The module reads the vendored fixture once, and what it keeps is
        what ``scenario.read_verdicts`` and ``scenario.read_cases`` read
        from it uncached, and each case's snapshots as the file holds
        them, all handed out read-only."""
        table, records, snapshots = vendored()
        again = AssertionError("read again")
        with mock.patch.object(sc, "read_verdicts", side_effect=again), \
                mock.patch.object(sc, "read_cases", side_effect=again):
            twice = vendored()
        self.assertIs(twice[0], table)
        self.assertIs(twice[1], records)
        self.assertIs(twice[2], snapshots)
        self.assertEqual(dict(table), sc.read_verdicts(AMENITIES))
        self.assertEqual(records, sc.read_cases(AMENITIES))
        with open(AMENITIES, encoding="utf-8") as handle:
            data = json.load(handle)
        fresh = {(case["rule"], case["facing"], case["mirrored"]): {
            name: box_cells(snapshot, case["size"]) for name, snapshot
            in data["traces"][case["trace"]]["snapshots"].items()}
            for case in data["cases"]}
        kept = {key: {name: dict(cells) for name, cells in found.items()}
                for key, found in snapshots.items()}
        # Never assertEqual on these: a diff of 16 traces' snapshots takes
        # long to build and nobody reads it.
        self.assertTrue(kept == fresh, "the snapshots as the file holds them")
        with self.assertRaises(TypeError):
            table["0" * 64] = ()
        for record in records:
            with self.assertRaises(TypeError):
                record.measures["lit_after"] = 0
        with self.assertRaises(TypeError):
            snapshots[("lamp_switch", "south", False)]["on"][(0, 0, 0)] = ""

    def test_its_familys_fixture_holds_its_twenty_four_cases(self):
        """The catalog entry's family is the fixture the game's run
        vendored: twenty-four cases, the switch, its cross-run and its twin
        in each of the eight frames, in the fixture's order -- by rule
        name, then the frames -- on the three layouts they lay, each the
        scenario the rule asks today, for the game the shipped table names.
        The cross-run is the switch on andesite, ``cross()``, the second
        member of stone's casing class: its class digest is the switch's
        and its layout digest is not, and its record carries the switch's
        class digest unturned and as placed at every frame. And the shipped
        table, composed from every vendored family, answers for all three
        layouts as the fixture does.

        Shown before the game's run of phase 3: the fixture holding the
        switch and its twin alone, sixteen cases on two pins, fails the
        pins and the records here."""
        entry, = [found for found in catalog.RULES
                  if found.rule == "LampSwitch"]
        self.assertEqual(os.path.join(_ROOT, "fixtures", "machines",
                                      f"{entry.family}.json"), AMENITIES)
        table, records, _ = vendored()
        made, twin = self.SWITCH.circuit(), self.SWITCH.twin()
        self.assertEqual(self.SWITCH.cross(), BlockState("minecraft:andesite"))
        crossed = LampSwitch(casing=self.SWITCH.cross()).circuit()
        self.assertEqual([(name, case[1].layout_digest(), case[3])
                          for case in self.SWITCH.cases()
                          for name in (case[0],)],
                         [("lamp_switch", made.layout_digest(), "pass"),
                          ("lamp_switch_twin", twin.layout_digest(), "fail"),
                          ("lamp_switch_cross", crossed.layout_digest(),
                           "pass")])
        pins = {"lamp_switch": made.layout_digest(),
                "lamp_switch_cross": crossed.layout_digest(),
                "lamp_switch_twin": twin.layout_digest()}
        self.assertEqual(len(set(pins.values())), 3)
        self.assertEqual(crossed.class_digest(), made.class_digest())
        self.assertEqual(sorted(table), sorted(pins.values()), RERUN)
        self.assertEqual(len(records), 24, RERUN)
        self.assertEqual(
            [(record.rule, record.facing, record.mirrored,
              record.scenario_name) for record in records],
            [(rule, facing, mirrored, "on_off")
             for rule in ("lamp_switch", "lamp_switch_cross",
                          "lamp_switch_twin")
             for facing, mirrored in FRAMES], RERUN)
        asked = self.SWITCH.scenarios()[0].digest()
        circuits = {"lamp_switch": made, "lamp_switch_cross": crossed,
                    "lamp_switch_twin": twin}
        for record in records:
            with self.subTest(rule=record.rule, facing=record.facing,
                              mirrored=record.mirrored):
                self.assertEqual(record.pin, pins[record.rule], RERUN)
                self.assertEqual(record.scenario, asked, RERUN)
                self.assertEqual(record.game, proven.GAME_VERSION)
                laid = circuits[record.rule]
                turned = laid.turned(Frame((0, 0, 0), record.facing,
                                           mirrored=record.mirrored))
                self.assertEqual(
                    (record.klass, record.placed_class),
                    (laid.class_digest(), turned.placed_class_digest()),
                    RERUN)
        for rule, pin in pins.items():
            with self.subTest(rule=rule):
                self.assertEqual([(verdict.facing, verdict.mirrored)
                                  for verdict in table[pin]], list(FRAMES))
                self.assertEqual({verdict.rule for verdict in table[pin]},
                                 {rule})
                self.assertEqual(proven.VERDICTS.get(pin), table[pin],
                                 "the shipped table answers as the fixture")
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION),
                         ("26.4.1", DATA_VERSION))

    def test_the_switch_is_run_at_classes_0_137_and_255_in_every_frame(self):
        """At an interior site of hash class 0, 137 and 255, in each of the
        eight frames, the switch is ``run, 26.4.1``: its verdict at that
        frame covers every class, and names the site's."""
        made = self.SWITCH.circuit()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                self.pinned(made, facing, mirrored)
            for index in (0, 137, 255):
                with self.subTest(facing=facing, mirrored=mirrored,
                                  index=index):
                    found = self.look(made, facing, mirrored,
                                      interior_site(index))
                    self.assertEqual(
                        (found.level, found.game, found.facing, found.mirrored,
                         found.digest, found.site_class, found.classes,
                         found.scenarios, found.failed),
                        ("run", "26.4.1", facing, mirrored, LAYOUT_DIGEST,
                         index, 256, ("on_off",), None), str(found))
                    self.assertTrue(str(found).startswith(
                        f"run, 26.4.1: the game ran this exact layout "
                        f"{turn_words(facing, mirrored)}, "), str(found))

    def test_each_switch_verdict_ran_its_scenario_at_every_class(self):
        """Each of the switch's eight verdicts passed the scenario the rule
        asks today at all 256 interior classes and at 16 seamed residues,
        every trace alike, over two launches of five repeats -- the
        harness's protocol -- in the game and DataVersion the shipped
        table names."""
        made = self.SWITCH.circuit()
        asked = self.SWITCH.scenarios()[0]
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                verdict = self.pinned(made, facing, mirrored)
                self.assertEqual(
                    (verdict.outcome, verdict.failed, verdict.classes,
                     len(verdict.seams), verdict.positional,
                     verdict.deterministic, verdict.launches, verdict.repeats),
                    ("pass", None, proven.ALL_CLASSES, 16, True, True, 2, 5))
                self.assertEqual((verdict.scenarios, verdict.scenario_digests),
                                 ((asked.name,), (asked.digest(),)), RERUN)
                self.assertEqual((verdict.rule, verdict.family, verdict.game,
                                  verdict.data_version),
                                 ("lamp_switch", "amenities", "26.4.1",
                                  DATA_VERSION))

    def test_every_verdicts_placed_is_the_turned_layouts(self):
        """Each verdict, the switch's and the twin's, in each frame, is
        pinned to ``LampSwitch(casing="minecraft:stone").turned(F)
        .placed_digest()`` -- the turned layout the game placed -- in the
        shipped table and in the fixture's case alike: a turn that
        has moved since its run is no layout the game placed."""
        records = self.records()
        for rule, made in (("lamp_switch", self.SWITCH.circuit()),
                           ("lamp_switch_twin", self.SWITCH.twin())):
            for frame in frames():
                with self.subTest(rule=rule, frame=frame):
                    placed = made.turned(frame).placed_digest()
                    verdict = self.pinned(made, frame.facing, frame.mirrored,
                                          rule)
                    self.assertEqual(verdict.placed, placed, RERUN)
                    self.assertEqual(
                        records[(rule, frame.facing, frame.mirrored)].placed,
                        placed, RERUN)

    def test_lit_after_and_dark_after_are_2_and_6_in_every_turn(self):
        """What no verdict keeps, read per case through
        ``scenario.read_cases``: in every frame the switch lit its lamp 2
        ticks after the lever's pull and put it out 6 after the push --
        the repeater's two, then the lamp's own four -- each inside the
        window its scenario gives (4 and 10); every copy held, two
        launches of five repeats at 272 sites (the 256 classes and the 16
        seams), and its wake changed no cell: it was written at rest."""
        windows = {step.measure: step.within
                   for step in self.SWITCH.scenarios()[0].steps
                   if step.measure is not None}
        self.assertEqual(windows, {"lit_after": 4, "dark_after": 10})
        records = self.records()
        made = self.SWITCH.circuit()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                record = records[("lamp_switch", facing, mirrored)]
                verdict = self.pinned(made, facing, mirrored)
                self.assertEqual(dict(record.measures),
                                 {"lit_after": 2, "dark_after": 6})
                for name, ticks in record.measures.items():
                    self.assertTrue(0 <= ticks <= windows[name],
                                    f"{name} {ticks} inside its window")
                self.assertEqual((record.verdict, record.deterministic,
                                  record.wake_changes), ("pass", True, 0))
                self.assertEqual(record.copies, 2 * 5 * 272)
                self.assertEqual(record.copies, verdict.launches
                                 * verdict.repeats * (len(verdict.classes)
                                                      + len(verdict.seams)))
                self.assertEqual(record.held, record.copies,
                                 "every copy held")

    def test_the_twin_failed_in_every_frame_and_every_copy(self):
        """The twin failed in each of the eight frames, in every copy --
        held by none of its 2,720 -- by what it does: its wake changed no
        cell, so it was at rest, and four ticks after the lever's pull its
        lamp was still dark, so neither measure counted anything. The
        writer's lookup at an interior site carries that failure."""
        records = self.records()
        twin = self.SWITCH.twin()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                verdict = self.pinned(twin, facing, mirrored,
                                      "lamp_switch_twin")
                self.assertEqual((verdict.outcome, verdict.failed,
                                  verdict.classes, verdict.rule),
                                 ("fail", TWIN_FAILED, proven.ALL_CLASSES,
                                  "lamp_switch_twin"))
                record = records[("lamp_switch_twin", facing, mirrored)]
                self.assertEqual((record.verdict, record.held, record.copies,
                                  record.wake_changes, dict(record.measures)),
                                 ("fail", 0, 2 * 5 * 272, 0,
                                  {"lit_after": None, "dark_after": None}))
                found = self.look(twin, facing, mirrored, interior_site(137))
                self.assertEqual((found.level, found.failed, found.digest),
                                 ("static", TWIN_FAILED, TWIN_DIGEST))
                self.assertIn(f"and it failed {TWIN_FAILED}", found.why)

    def test_one_cell_moved_has_no_verdict_and_names_the_tool(self):
        """One cell moved -- the repeater at delay 2 -- is another layout,
        which no verdict pins in any frame: the message a missing pin
        fails with names the command that runs it, each lookup is
        static, and the writer refuses it by default, naming
        ``tools/probe_machines.py``, and writes nothing."""
        made = self.SWITCH.circuit()
        moved = Circuit(
            [Part.repeater(part.at, toward="east", delay=2)
             if part.at == LampSwitch.REPEATER else part
             for part in made.parts],
            name=made.name, ports=list(made.ports.values()), nets=made.nets)
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != moved.blocks[cell]],
                         [LampSwitch.REPEATER])
        self.assertEqual(str(moved.blocks[LampSwitch.REPEATER]),
                         REPEATER.replace("delay=1", "delay=2"))
        pin = moved.layout_digest()
        self.assertEqual(verdicts(pin), ())
        self.assertEqual(pin_message(types.SimpleNamespace(
            rule="lamp_switch", facing="south", mirrored=False, pin=pin)),
            f"lamp_switch facing south, layout {pin[:12]}...: no verdict "
            f"pins this layout, so nothing in the game has run it at any "
            f"frame; to run it: python tools/probe_machines.py --version "
            f"26.4.1 --rule lamp_switch")
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                self.assertIsNone(verdict_for(pin, facing, mirrored))
                self.assertEqual(
                    str(self.look(moved, facing, mirrored,
                                  interior_site(137))),
                    f"static, 26.4.1: nothing here has run this layout in the "
                    f"game (layout {pin[:12]}...)")
        directory, save = self.scene()
        b = Builder(save)
        placed = moved.at(20, 63, 20)
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed, doorstep=placed.world_cell((0, -1, -3)))
        self.assertIn(f"static, 26.4.1: nothing here has run this layout in "
                      f"the game (layout {pin[:12]}...). Run it with "
                      f"tools/probe_machines.py, or pass proof='static'",
                      str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)

    def test_a_seamed_site_is_static_and_names_its_shifts(self):
        """At a site whose footprint crosses a hash seam, at a residue the
        game did not run at, each frame's lookup is static, says so, and
        names every shift ``nearest_interior`` gives; the switch moved by
        the first is ``run``. At each of the 16 seamed residues the game
        did run a frame at, that frame is ``run``, saying so."""
        made = self.SWITCH.circuit()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                verdict = self.pinned(made, facing, mirrored)
                size = cells_size(made.turned(Frame((0, 0, 0), facing,
                                                    mirrored=mirrored)))
                site = hash_class(SEAM, size)
                self.assertFalse(site.interior)
                self.assertNotIn(site.residue, verdict.seams)
                found = self.look(made, facing, mirrored, SEAM)
                self.assertEqual((found.level, found.site_class, found.failed),
                                 ("static", None, None), str(found))
                self.assertIn(f"this site is {site}: its footprint crosses a "
                              f"hash seam", found.why)
                shifts = nearest_interior(SEAM, size)
                self.assertTrue(shifts)
                for shift in shifts:
                    self.assertIn(str(shift), found.why)
                moved = tuple(a + b for a, b in zip(SEAM, shifts[0]))
                self.assertEqual(self.look(made, facing, mirrored,
                                           moved).level, "run")
                for residue in sorted(verdict.seams):
                    corner = (residue - 31 * 64, 64, 0)
                    seamed = hash_class(corner, size)
                    self.assertEqual((seamed.interior, seamed.residue),
                                     (False, residue))
                    ran = self.look(made, facing, mirrored, corner)
                    self.assertEqual((ran.level, ran.site_class),
                                     ("run", None), str(ran))
                    self.assertIn(f"at this seamed site's residue "
                                  f"(0x{residue:05x}), one of the 16 residues "
                                  f"it ran at", ran.why)

    def test_the_table_the_writers_tests_patch_in_is_the_shipped_one(self):
        """``switch_verdicts``, which the writer's and the example's tests
        here patch ``proven.VERDICTS`` with, is the shipped table's
        entry for the switch field for field, but for the seamed residues,
        which no interior site those tests stand on reads."""
        made = self.SWITCH.circuit()
        shipped = proven.VERDICTS.get(LAYOUT_DIGEST)
        self.assertIsNotNone(shipped, RERUN)
        self.assertEqual(
            tuple(verdict._replace(seams=frozenset()) for verdict in shipped),
            switch_verdicts(made)[LAYOUT_DIGEST])


class ShippedTests(MachineSceneCase):
    """The writer over the shipped ``proven.py``, nothing patched: the
    switch written in each of the eight frames, and by the example, at
    ``run, 26.4.1``; and the line as the game ran it, at rest and at work,
    held to the rule, to the static model and to the shipped play table.
    The twin refused as failed whatever ``proof=`` says, and a running
    switch the writer finds standing, are ``tests/test_machine.py``'s
    ``ShippedTests``. Shown on a scratch copy: a verdict's placed digest
    moved in ``proven.py``, the dust's ``power`` gone from its ``PLAYED``,
    or a state at work or a cell at rest changed in a snapshot, fails
    these."""

    SWITCH = LampSwitch(casing=STONE)

    #: Where the frames are laid in a scene, as ``WriteTests`` lays them:
    #: room for the switch every way, at an interior site in every frame.
    AT = WriteTests.AT

    def test_every_frame_is_written_at_run_26_4_1(self):
        """Each of the eight frames, at an interior site of a 26.4 scene,
        is written by ``Builder.machine`` at its default proof: its lookup
        in the shipped table is ``run, 26.4.1``, at every class and this
        site's, its 22 line cells written on the scene's own stone."""
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = self.SWITCH.turned(frame)
                index = site_class(placed.corner(), cells_size(placed))
                self.assertIsNotNone(index, "an interior site")
                result = b.machine(placed,
                                   doorstep=placed.world_cell((0, -1, -3)))
                found = result.proof
                self.assertEqual((found.level, found.game, found.site_class,
                                  found.classes, found.digest),
                                 ("run", "26.4.1", index, 256, LAYOUT_DIGEST))
                self.assertTrue(str(found).startswith(
                    f"run, 26.4.1: the game ran this exact layout "
                    f"{turn_words(frame.facing, frame.mirrored)}, "),
                    str(found))
                self.assertEqual((result.written, result.already), (22, 22))

    def test_the_examples_write_is_at_run_26_4_1(self):
        """``examples/lamp_switch.py`` writes the switch at its default
        proof, which the shipped table gives as ``run, 26.4.1`` at its site
        of class 1; it prints that proof, finds nothing, saves and
        accepts, and the switch read back from disk stands as planned."""
        directory, _ = self.scene()
        printed: list = []
        found = lamp_switch.run(directory, *ExampleTests.AT, write=True,
                                out=printed.append)
        proof = found["result"].proof
        self.assertEqual((proof.level, proof.game, proof.site_class,
                          proof.classes), ("run", "26.4.1", 1, 256))
        self.assertTrue(str(proof).startswith(
            "run, 26.4.1: the game ran this exact layout facing south, "),
            str(proof))
        self.assertTrue(any(f"\nproof: {proof}\n" in said for said in printed),
                        "describe() prints the proof line")
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        placed = found["result"].circuit
        self.assertEqual(placed.verify(MinecraftSave.load(directory)), [])

    def test_the_line_the_game_ran_stands_as_laid_at_rest_and_at_work(self):
        """The game's own snapshots of the line, in every frame. At rest,
        before its wake, every cell of the box is what the rule laid -- its
        44 cells, and air in the margin and at every structure void -- and
        at work, twenty ticks after its lamp lit, it is what the static
        model settles the line to with the lever thrown, cell for cell:
        the power falling by one a cell to the repeater and restored past
        it, the lamp lit, and air round it still. Every cell at work
        stands as the rule laid it by the writer's own test,
        ``_same_standing``, under the shipped play table -- which is how
        the writer finds a switch running and leaves it as it stands
        (``tests/test_machine.py``'s ``ShippedTests`` lays that line by the
        same model). The twin's line at work is the model's too, its lamp
        dark."""
        _, _, snapshots = vendored()
        for rule, made in (("lamp_switch", self.SWITCH.circuit()),
                           ("lamp_switch_twin", self.SWITCH.twin())):
            for facing, mirrored in FRAMES:
                with self.subTest(rule=rule, facing=facing,
                                  mirrored=mirrored):
                    placed = made.turned(Frame((0, 0, 0), facing,
                                               mirrored=mirrored))
                    corner = placed.corner()

                    def boxed(cell, corner=corner):
                        return tuple(a - b for a, b in zip(cell, corner))

                    laid = dict(placed.world_cells())
                    lever = placed.world_cell(LampSwitch.LEVER)
                    settled = redstone.settle(
                        PlanView.of(laid), list(laid),
                        forced={lever: redstone.worked(laid[lever])}).states
                    planned = {boxed(cell): state
                               for cell, state in laid.items()}
                    worked = {boxed(cell): settled.get(cell, state)
                              for cell, state in laid.items()}
                    taken = snapshots[(rule, facing, mirrored)]
                    width, height, length = cells_size(placed)
                    for name, expected in (("rest", planned), ("on", worked)):
                        found = taken[name]
                        self.assertEqual(len(found), (width + 2) * (height + 2)
                                         * (length + 2), name)
                        standing = sorted(
                            (cell, str(BlockState.parse(text).canonical()))
                            for cell, text in found.items()
                            if text != "minecraft:air")
                        self.assertSequencesEqual(
                            standing, sorted((cell, str(state.canonical()))
                                             for cell, state
                                             in expected.items()))
                    for cell, state in planned.items():
                        at_work = BlockState.parse(taken["on"][cell])
                        self.assertTrue(
                            _same_standing(at_work, state, played(state.name)),
                            f"{cell} at work, {at_work}, stands as the "
                            f"{state} laid there")
                    lamp = boxed(placed.world_cell(LampSwitch.LAMP))
                    self.assertEqual(
                        taken["on"][lamp],
                        "minecraft:redstone_lamp[lit=%s]"
                        % ("true" if rule == "lamp_switch" else "false"))


if __name__ == "__main__":
    unittest.main()
