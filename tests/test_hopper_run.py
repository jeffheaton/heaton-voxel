"""Tests for craft.build.machines.itemways: ``HopperRun``, the phase-2 rule,
and its twin.

A hopper run is five hoppers round a corner carrying what is put in the
first into a chest, on a casing course; its twin is the same parts with the
corner hopper turned away from the run, built to fail. What it lays is
written out here literally -- its 12 cells, what its block entities hold,
its port and net, its layout text and digest, its scenario -- never read
back from the code under test, so a change to any of them, which reruns its
family in the game, fails here by name.

* ``RuleTests`` hold the rule: its cells, contents, port, net and casing
  marks, each in the role ``course``; the twin differing in the corner's
  cell alone; every refusal of a casing the run cannot stand on as it is
  written -- among them one that does not stand anywhere, one whose sides
  its neighbors set, a snowy one, and one its class changes in a course of
  itself, each read off the jar
  -- each in its words and the first that applies said, and the casings it
  takes; its value semantics; its scenario and cases as the probe reads
  them, the scenario's windows against the hoppers' timing as the bytecode
  gives it (javap, 26.3); its catalog entry; and what the static signal
  model reads of it -- both circuits at rest, the run's items net reaching
  its chest and the twin's not.
* ``MixRuleTests`` hold a run on a Mix: each casing cell the Mix's pick at
  the world cell it stands in, turned by the frame; one site one circuit;
  its layout not stone's and its casing class stone's; and no unplaced
  circuit, twin or case.
* ``FrameTests`` hold its eight frames: each lays the local cells through
  the frame, one row up, with the frame's turn of each state, its port,
  its net and what its blocks hold moving with them and nothing it holds
  turning; the eight are eight layouts; the identity of the layout text,
  ``schematic_digest(c.to_schematic(5141)) == c.layout_digest()`` unplaced
  and ``placed_digest()`` placed; the structure the game is given, its 12
  cells, voids elsewhere, and at its five hoppers and its chest the game's
  own texts for an idle hopper and an empty chest, as
  ``fixtures/contents.json`` vendors them; and the schematic route --
  ``scenario.compile_cases``, the lower tier's flip and turn -- laying the
  same blocks, block entities and scenario as the circuit's own turn.
* ``WriteTests`` hold the writer to it: ``Builder.machine`` writes it in
  every frame at ``run`` where the verdict table has it, every cell as
  planned and every block entity the game's own text for its case,
  standing as its rule says at rest and in play, and nothing for
  ``finish()`` to find; its result names its items net judged and never
  unjudged; and a 26.2 world is refused by default and written on the
  static checks alone, each block entity in the game's 26.2 text.
* ``ExampleTests`` run ``examples/hopper_run.py`` on a scene, whose
  session is ``examples/lamp_switch.py``'s ``lay`` and whose exit status
  is that example's, a refusal of the world, the name or a directory made
  by hand under it said before the casing's: a dry run saves nothing; a
  write saves and accepts, saying right after its result where items go
  in and come out; a write through ``run`` and one through the command
  line are one in bytes and in words; natural cover in its cells is taken
  out of its way; a lever two blocks off refuses it; what a check finds
  is saved nowhere and exits 1; a save that loses what the run holds is
  left unaccepted and exits 1, while one over a run standing as it was
  played is held to how the session left it; a dry run over a run laid
  before, not told its floor, is refused as the writer refuses a cell
  taken; a seamed site says a verdict of it covers every site; and its
  options reach the rule, its frame and its name.
* ``ShippedTests`` hold the writer over the shipped table, nothing
  patched: the family's fixture holding twenty-four cases on three pins,
  the cross-run on andesite among them; the run written in every frame at
  ``run, 26.4.1``, at a seamed
  site as at an interior one, and by the example; and the twin, which the
  game failed in every frame, refused as failed whatever ``proof=`` says.

The writer's and the example's tests run on a verdict table they patch,
so the shipped table, which a new run of the game moves, is never what
they read; ``ShippedTests`` alone read it. What the game answered for the
run -- its verdicts, measures, copies and wakes -- is read from its
family's fixture, ``fixtures/machines/itemways.json``, by
``tests/test_item_runs.py``; this module holds the rule itself, which is
what that fixture's verdicts are pinned to, its frames, its writes, its
example and what the writer makes of the shipped table. The words the
example and the writer say are this library's own text, pinned as
written; a stored block entity is held to the game's own text for its
case, never to this library's rendering alone.
"""

from __future__ import annotations

import copy
import hashlib
import io
import itertools
import json
import os
import pickle
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import hopper_run  # noqa: E402
import lamp_switch  # noqa: E402

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft import block_registry, redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of, footing  # noqa: E402
from heaton_voxel.craft.blockinfo import check_state  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import (  # noqa: E402
    casing as casing_roles,
    catalog,
    itemways,
    proven,
    stock,
)
from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    LampSwitch,
)
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.itemways import HopperRun  # noqa: E402
from heaton_voxel.craft.build.machines.mixin import (  # noqa: E402
    MachineMixin,
)
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    PROOF_LEVELS,
)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    Case,
    compile_cases,
    hash_class,
    Holds,
    layout_cells,
    Put,
    read_cases,
    read_verdicts,
    Scenario,
    schematic_digest,
    site_class,
    Snapshot,
    Unchanged,
    verdict_for,
    Wake,
)
from heaton_voxel.craft.contents import Contents  # noqa: E402
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError, TagCompound  # noqa: E402
from heaton_voxel.schem import (  # noqa: E402
    properties_mirrored,
    properties_rotated_cw,
)
from heaton_voxel.snbt import parse_snbt, to_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: Where a placement is laid: no origin is special.
ORIGIN = (-41, 70, 12)

#: What the run carries, ``stock.CARGO``, written out here.
CARGO = "minecraft:iron_ingot"

#: The states of a hopper run, designed facing south: three hoppers along
#: out sending items south, the corner and the hopper after it sending them
#: east, the chest the items come to, its front north.
STONE = "minecraft:stone"
SOUTH = "minecraft:hopper[enabled=true,facing=south]"
EAST = "minecraft:hopper[enabled=true,facing=east]"
WEST = "minecraft:hopper[enabled=true,facing=west]"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"

#: The six casing cells: under the hoppers along out, then under the corner,
#: the hopper after it and the chest.
CASING = ((0, -1, 0), (0, -1, 1), (0, -1, 2), (0, -1, 3), (1, -1, 3),
          (2, -1, 3))

#: The five hoppers, in the order items pass them, and the chest.
HOPPERS = ((0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 0, 3), (1, 0, 3))
INTAKE, CORNER, CHEST_CELL = (0, 0, 0), (0, 0, 3), (2, 0, 3)


def local_cells(casing: str = STONE, corner: str = EAST) -> dict:
    """The 12 local cells of the run's table, as state text."""
    cells = {cell: casing for cell in CASING}
    cells.update({(0, 0, 0): SOUTH, (0, 0, 1): SOUTH, (0, 0, 2): SOUTH,
                  (0, 0, 3): corner, (1, 0, 3): EAST, (2, 0, 3): CHEST})
    return cells


#: The layout text of HopperRun(casing="minecraft:stone"), written out by
#: hand from the table: format 2, since it holds block entities -- size 3 x
#: 2 x 4, the casing row, then the run, each in (z, x) order, every cell
#: less the box's low corner; then each block entity's line, its type and
#: what it holds, a hopper at TransferCooldown 0 and the chest empty.
LAYOUT_TEXT = "".join([
    "heaton-voxel circuit layout 2\n",
    "size 3 2 4\n",
    f"0 0 0 {STONE}\n", f"0 0 1 {STONE}\n", f"0 0 2 {STONE}\n",
    f"0 0 3 {STONE}\n", f"1 0 3 {STONE}\n", f"2 0 3 {STONE}\n",
    f"0 1 0 {SOUTH}\n", f"0 1 1 {SOUTH}\n", f"0 1 2 {SOUTH}\n",
    f"0 1 3 {EAST}\n", f"1 1 3 {EAST}\n", f"2 1 3 {CHEST}\n",
    "block_entity 0 1 0 minecraft:hopper {TransferCooldown:0}\n",
    "block_entity 0 1 1 minecraft:hopper {TransferCooldown:0}\n",
    "block_entity 0 1 2 minecraft:hopper {TransferCooldown:0}\n",
    "block_entity 0 1 3 minecraft:hopper {TransferCooldown:0}\n",
    "block_entity 1 1 3 minecraft:hopper {TransferCooldown:0}\n",
    "block_entity 2 1 3 minecraft:chest {}\n",
])

#: What the game's verdicts for it are pinned to, and its twin's. A change
#: to either reruns the itemways family in the game.
LAYOUT_DIGEST = ("fff90de786ec5d681f3116e2bc663bd4"
                 "678488c353869e68d2c479f24334c076")
TWIN_DIGEST = ("de31f6c1bcfaea30d46d482d4624235"
               "390604efaeabf06effe7b0ba6c98bcdfe")

#: The digest of carry's steps (``Scenario.digest``): a change to the
#: scenario reruns the family too.
CARRY_DIGEST = ("91845595bdc6da90684d227a8e4bd383"
                "f5744c4d5b4563b6adc562fffe17a704")


def carry() -> Scenario:
    """HopperRun's one scenario, written out again: the run at rest, 64
    iron ingots put into the intake's first slot, the first of them in the
    chest within 60 ticks and all 64 within 640, then none in any hopper
    and every state as it stood at rest."""
    return Scenario("carry", (
        Snapshot("rest"),
        Wake(),
        Put((0, 0, 0), CARGO, 64),
        Holds((2, 0, 3), CARGO, 1, within=60, name="first_in_chest"),
        Holds((2, 0, 3), CARGO, 64, within=640, name="all_in_chest"),
        Holds((0, 0, 0), CARGO, 0),
        Holds((0, 0, 1), CARGO, 0),
        Holds((0, 0, 2), CARGO, 0),
        Holds((0, 0, 3), CARGO, 0),
        Holds((1, 0, 3), CARGO, 0),
        Unchanged("rest"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks.

    The words of every refusal are this library's own text, pinned here as
    written; which casings it refuses is the game's, read off the jar
    (javap 26.3) or the generated facts, each test saying which."""

    RUN = HopperRun(casing=STONE)

    # -- what it lays --------------------------------------------------------

    def test_the_run_lays_the_12_cells_of_its_table(self):
        made = self.RUN.circuit()
        self.assertIsInstance(made, Circuit)
        self.assertIsNone(made.frame)
        self.assertEqual(made.name, "hopper run")
        self.assertEqual(len(made), 12)
        self.assertSequencesEqual(texts(made.blocks),
                                  sorted(local_cells().items()))

    def test_what_its_blocks_hold(self):
        """Every hopper empty at TransferCooldown 0, what an idle hopper
        holds once the game has ticked it, and the chest empty; no entity
        stands in it."""
        made = self.RUN.circuit()
        self.assertEqual(dict(made.block_entities),
                         {**{cell: Contents.hopper(cooldown=0)
                             for cell in HOPPERS},
                          CHEST_CELL: Contents.chest()})
        for cell in HOPPERS:
            with self.subTest(cell=cell):
                self.assertEqual(made.block_entities[cell].kind,
                                 "minecraft:hopper")
                self.assertEqual(made.block_entities[cell].cooldown, 0)
                self.assertEqual(made.block_entities[cell].items, ())
        self.assertEqual(made.block_entities[CHEST_CELL].kind,
                         "minecraft:chest")
        self.assertEqual(made.block_entities[CHEST_CELL].items, ())
        self.assertEqual(dict(made.occupants), {})
        self.assertEqual(made.layout_format, 2)

    def test_its_layout_text_and_digest_are_pinned(self):
        """The layout text, its block-entity lines included, is this
        library's own text (``layout.py``'s format 2, each contents value's
        canonical text), pinned here by hand: what the game's verdicts for
        the run are keyed by."""
        made = self.RUN.circuit()
        self.assertEqual(made.layout_text(), LAYOUT_TEXT)
        self.assertEqual(
            hashlib.sha256(LAYOUT_TEXT.encode("utf-8")).hexdigest(),
            LAYOUT_DIGEST)
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        twin = self.RUN.twin()
        self.assertEqual(twin.layout_text(),
                         LAYOUT_TEXT.replace(f"0 1 3 {EAST}\n",
                                             f"0 1 3 {WEST}\n"))
        self.assertEqual(twin.layout_digest(), TWIN_DIGEST)

    def test_the_port_the_net_and_the_casing_marks(self):
        made = self.RUN.circuit()
        self.assertEqual(dict(made.ports),
                         {"in": Port("in", (0, 0, 0), "up", "item_in",
                                     None)})
        self.assertEqual(made.nets, (Net("items", ((0, 0, 0),), ((2, 0, 3),),
                                         None, "items"),))
        self.assertEqual(dict(made.volume), {})
        self.assertEqual(made.casing, frozenset(CASING))
        self.assertEqual(len(made.casing), 6)
        self.assertEqual(made.roles, dict.fromkeys(sorted(CASING), "course"))
        self.assertEqual(self.RUN.twin().roles, made.roles)
        self.assertEqual(made.needs, ())
        self.assertFalse(made.destructive)

    def test_its_named_cells_are_the_parts_they_name(self):
        made = self.RUN.circuit()
        self.assertEqual(HopperRun.INTAKE, INTAKE)
        self.assertEqual(HopperRun.CORNER, CORNER)
        self.assertEqual(HopperRun.CHEST, CHEST_CELL)
        self.assertEqual(HopperRun.HOPPERS, HOPPERS)
        self.assertEqual(str(made.blocks[HopperRun.INTAKE]), SOUTH)
        self.assertEqual(str(made.blocks[HopperRun.CORNER]), EAST)
        self.assertEqual(str(made.blocks[HopperRun.CHEST]), CHEST)
        self.assertEqual(made.ports["in"].cell, HopperRun.INTAKE)
        self.assertEqual(made.nets[0].sources, (HopperRun.INTAKE,))
        self.assertEqual(made.nets[0].sinks, (HopperRun.CHEST,))
        self.assertEqual(
            sorted(cell for cell in made.blocks if cell not in made.casing),
            sorted(HopperRun.HOPPERS + (HopperRun.CHEST,)))
        # Each hopper sends its items into the next cell items pass.
        passed = HopperRun.HOPPERS + (HopperRun.CHEST,)
        steps = {(0, 0, 1): "south", (1, 0, 0): "east"}
        for here, there in zip(passed, passed[1:]):
            with self.subTest(hopper=here):
                step = tuple(b - a for a, b in zip(here, there))
                self.assertEqual(made.blocks[here].properties["facing"],
                                 steps[step])

    def test_the_twin_differs_at_the_corner_alone(self):
        made, twin = self.RUN.circuit(), self.RUN.twin()
        self.assertEqual(twin.name, "hopper run, corner turned away")
        self.assertIsNone(twin.frame)
        self.assertSequencesEqual(
            texts(twin.blocks), sorted(local_cells(corner=WEST).items()))
        self.assertEqual(sorted(made.blocks), sorted(twin.blocks))
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]],
                         [HopperRun.CORNER])
        self.assertEqual((twin.ports, twin.nets, twin.casing, twin.volume),
                         (made.ports, made.nets, made.casing, made.volume))
        self.assertEqual(dict(twin.block_entities), dict(made.block_entities))
        self.assertEqual(dict(twin.occupants), {})

    def test_the_casing_class_is_kept_across_a_casing_of_its_class(self):
        """Stone and smooth stone share every generated record, so their
        runs share a class digest and not a layout one."""
        stone = self.RUN.circuit()
        smooth = HopperRun(casing="minecraft:smooth_stone").circuit()
        self.assertNotEqual(stone.layout_digest(), smooth.layout_digest())
        self.assertEqual(stone.class_digest(), smooth.class_digest())
        glass = HopperRun(casing="minecraft:glass").circuit()
        self.assertNotEqual(stone.class_digest(), glass.class_digest())

    # -- casings it takes, and refuses ----------------------------------------

    def test_a_casing_the_run_stands_on_is_taken(self):
        """A hopper and a chest stand on anything, so the run asks nothing
        of the casing's top: a bottom slab carries it, which a lamp
        switch's dust does not stand on."""
        for block in ("minecraft:stone", "minecraft:smooth_stone",
                      "minecraft:stone_bricks", "minecraft:glass",
                      "minecraft:dirt", "minecraft:oak_planks"):
            with self.subTest(block=block):
                run = HopperRun(casing=block)
                self.assertEqual(run.casing, BlockState(block))
                self.assertSequencesEqual(
                    texts(run.circuit().blocks),
                    sorted(local_cells(casing=block).items()))
        slab = "minecraft:oak_slab[type=bottom,waterlogged=false]"
        run = HopperRun(casing="minecraft:oak_slab")
        self.assertEqual(str(run.casing), slab)
        self.assertSequencesEqual(texts(run.circuit().blocks),
                                  sorted(local_cells(casing=slab).items()))
        with self.assertRaises(NBTError):
            LampSwitch(casing="minecraft:oak_slab")

    def test_a_casing_is_kept_whole_but_for_what_an_update_derives(self):
        slab = HopperRun(casing="minecraft:oak_slab[type=top]")
        self.assertEqual(str(slab.casing),
                         "minecraft:oak_slab[type=top,waterlogged=false]")
        log = HopperRun(casing="minecraft:oak_log[axis=x]")
        self.assertEqual(str(log.casing), "minecraft:oak_log[axis=x]")
        self.assertNotEqual(log, HopperRun(casing="minecraft:oak_log"))
        stairs = HopperRun(casing="minecraft:oak_stairs[half=top]")
        self.assertEqual(str(stairs.casing),
                         "minecraft:oak_stairs[facing=north,half=top,"
                         "waterlogged=false]")
        self.assertEqual(
            {str(stairs.circuit().blocks[cell]) for cell in CASING},
            {"minecraft:oak_stairs[facing=north,half=top,shape=straight,"
             "waterlogged=false]"})
        # A fence's sides are the circuit's to settle, joined along the
        # course: the casing keeps the fence, and names no side.
        fence = HopperRun(casing="minecraft:oak_fence")
        self.assertEqual(str(fence.casing),
                         "minecraft:oak_fence[waterlogged=false]")
        self.assertEqual(fence, HopperRun(
            casing="minecraft:oak_fence[waterlogged=false]"))
        self.assertEqual(
            {fence.circuit().blocks[cell].name for cell in CASING},
            {"minecraft:oak_fence"})
        self.assertEqual(
            str(fence.circuit().blocks[(0, -1, 1)]),
            "minecraft:oak_fence[east=false,north=true,south=true,"
            "waterlogged=false,west=false]")

    def test_a_palette_none_or_what_is_no_block_is_refused(self):
        """``casing.keep``'s words, the rule's own (pinned here as words);
        the last gains "a Mix of them or a Material", which it takes."""
        for casing, words in (
                (FROM_PALETTE,
                 "HopperRun's casing is named at the call, not read from a "
                 "Builder's palette: a machine has no material default, so "
                 "pass the block's id"),
                (None,
                 "HopperRun's casing is None, which names no block: name "
                 "the block its hoppers and chest stand on, as "
                 "casing='minecraft:stone'"),
                (5,
                 "HopperRun's casing is a block -- an id, a BlockState or "
                 "(name, properties) -- a Mix of them or a Material, not 5"),
                (["minecraft:stone", {}],
                 "HopperRun's casing is a block -- an id, a BlockState or "
                 "(name, properties) -- a Mix of them or a Material, not "
                 "['minecraft:stone', {}]")):
            with self.subTest(casing=casing):
                with self.assertRaises(TypeError) as caught:
                    HopperRun(casing=casing)
                self.assertEqual(str(caught.exception), words)
        with self.assertRaises(TypeError):
            HopperRun()
        with self.assertRaises(TypeError):
            HopperRun(STONE)

    def test_a_material_is_its_block(self):
        oak = HopperRun(casing=Material("minecraft:oak_slab"))
        self.assertEqual(oak, HopperRun(casing="minecraft:oak_planks"))
        self.assertEqual(oak.casing, BlockState("minecraft:oak_planks"))
        self.assertEqual(oak.circuit(),
                         HopperRun(casing="minecraft:oak_planks").circuit())
        self.assertRefused(Material("minecraft:sand"),
                           "it falls where nothing holds it up")

    def test_text_that_does_not_parse_is_the_parsers_error(self):
        for text in ("minecraft:stone[", "minecraft:stone[a"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    HopperRun(casing=text)

    def test_a_block_or_value_the_game_lacks_is_refused_with_suggestions(self):
        with self.assertRaises(IllegalBlock) as caught:
            HopperRun(casing="minecraft:stoen")
        self.assertIn("minecraft:stone", caught.exception.suggestions)
        for text in ("minecraft:oak_slab[type=middle]", "stone",
                     "minecraft:stone[facing=north]"):
            with self.subTest(text=text):
                with self.assertRaises(IllegalBlock):
                    HopperRun(casing=text)

    def assertRefused(self, casing, reason: str) -> str:
        with self.assertRaises(NBTError) as caught:
            HopperRun(casing=casing)
        message = str(caught.exception)
        self.assertTrue(message.startswith("HopperRun refuses casing="),
                        message)
        self.assertIn(reason, message)
        return message

    def test_nothing_and_fluid_are_nothing_for_the_run_to_stand_on(self):
        for block in ("minecraft:air", "minecraft:cave_air",
                      "minecraft:void_air", "minecraft:structure_void"):
            with self.subTest(block=block):
                self.assertRefused(block,
                                   "it is nothing for the run to stand on")
        for block in ("minecraft:water", "minecraft:lava",
                      "minecraft:oak_slab[type=top,waterlogged=true]"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "it holds fluid, which is nothing for the run to "
                           "stand on")

    def test_a_signal_source_is_refused_for_the_hoppers_it_would_lock(self):
        for block in ("minecraft:redstone_block", "minecraft:target",
                      "minecraft:observer", "minecraft:lever",
                      "minecraft:redstone_torch"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "it gives a signal of its own, and a hopper it "
                           "powers is locked (HopperBlock.checkPoweredState)")

    def test_a_signal_reader_is_refused(self):
        """Each named by the class that reads, as the generated facts give
        it: a dropper reads through the dispenser's class."""
        for block, family in (("minecraft:redstone_lamp", "RedstoneLampBlock"),
                              ("minecraft:piston", "PistonBaseBlock"),
                              ("minecraft:tnt", "TntBlock"),
                              ("minecraft:note_block", "NoteBlock"),
                              ("minecraft:hopper", "HopperBlock"),
                              ("minecraft:dispenser", "DispenserBlock"),
                              ("minecraft:dropper", "DispenserBlock")):
            with self.subTest(block=block):
                self.assertRefused(
                    block, f"it reads a signal ({family}), so a signal "
                           f"reaching the casing would change it")

    def test_a_block_entity_a_fall_and_random_ticks_are_refused(self):
        for block in ("minecraft:spawner", "minecraft:barrel",
                      "minecraft:chest", "minecraft:furnace"):
            with self.subTest(block=block):
                self.assertRefused(block, "it holds a block entity")
        for block in ("minecraft:sand", "minecraft:gravel",
                      "minecraft:red_concrete_powder"):
            with self.subTest(block=block):
                self.assertRefused(block, "it falls where nothing holds it up")
        for block in ("minecraft:grass_block", "minecraft:ice",
                      "minecraft:copper_block", "minecraft:farmland"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "it changes by itself (it takes random ticks)")

    def test_the_first_reason_that_applies_is_the_one_said(self):
        """A jukebox and a comparator give a signal and hold a block
        entity, a hopper reads one and holds one, a waterlogged lightning
        rod holds water and gives a signal, suspicious sand holds a block
        entity and falls, a sapling takes random ticks and stands on the
        soil under it, and glow lichen stands by a rule the generated facts
        do not model and names the sides its neighbors set: each is refused
        by its first reason, and the later one is not said."""
        for block in ("minecraft:jukebox", "minecraft:comparator"):
            with self.subTest(block=block):
                message = self.assertRefused(block, "it gives a signal of "
                                                    "its own")
                self.assertNotIn("reads a signal", message)
                self.assertNotIn("block entity", message)
        message = self.assertRefused("minecraft:hopper", "it reads a signal")
        self.assertNotIn("block entity", message)
        message = self.assertRefused(
            "minecraft:lightning_rod[waterlogged=true]", "it holds fluid")
        self.assertNotIn("gives a signal", message)
        message = self.assertRefused("minecraft:suspicious_sand",
                                     "it holds a block entity")
        self.assertNotIn("falls", message)
        message = self.assertRefused("minecraft:oak_sapling",
                                     "it changes by itself")
        self.assertNotIn("stands only where", message)
        message = self.assertRefused("minecraft:glow_lichen",
                                     "what holds it up is a rule")
        self.assertNotIn("set by its neighbors", message)

    def test_a_casing_that_is_no_plain_block_is_refused_as_parts_are(self):
        """``Part.block``'s own refusals, said after every row of the
        run's: a piston arm, which ``Part.block`` refuses too, stands only
        with its piston, so its footing refuses it first
        (``test_a_casing_that_does_not_stand_anywhere_is_refused``). Each
        reason ends the message, so a tail after it -- the phase pointer
        the slime and honey rows once carried -- fails."""
        for block, why in (
                ("minecraft:slime_block", "is not one: use Part.slime"),
                ("minecraft:honey_block", "is not one: use Part.honey"),
                ("minecraft:oak_stairs[half=top,shape=outer_left]",
                 "it names shape, which the circuit derives from its "
                 "neighbors")):
            with self.subTest(block=block):
                message = self.assertRefused(block, why)
                self.assertIn("Part.block takes a plain block", message)
                self.assertTrue(message.endswith(why), message)

    def test_a_casing_that_does_not_stand_anywhere_is_refused(self):
        """The casing must stand as it is written whatever stands round
        it -- more of the course beside it, a hopper or the chest over it,
        whatever the world has under it -- so it must stand anywhere: its
        generated footing (``block_facts.footing``) is ``()``. A block held
        by a neighbor is refused by the sides its footing names, any one
        of which holds it: a torch, a carpet, a candle, an amethyst cluster
        facing up, leaf litter, grass, a tall plant's lower half, an
        attached stem and dry coral stand on the block under them, a ladder
        and a wall torch, each facing north, hang on the block south of
        them, and hanging roots and a spore blossom hang from the block
        over them, where a hopper stands. A block whose footing the facts
        do not model is refused by that, the facts' own words said: among
        them a dirt path, which breaks under a solid block
        (``PathBlock.canSurvive``, javap 26.3), and so under a hopper or a
        chest, and a piston arm, which stands only with its piston."""
        for block, where in (
                ("minecraft:torch", "the block under it"),
                ("minecraft:white_carpet", "the block under it"),
                ("minecraft:candle", "the block under it"),
                ("minecraft:amethyst_cluster", "the block under it"),
                ("minecraft:leaf_litter", "the block under it"),
                ("minecraft:short_grass", "the block under it"),
                ("minecraft:tall_grass", "the block under it"),
                ("minecraft:attached_melon_stem", "the block under it"),
                ("minecraft:brain_coral[waterlogged=false]",
                 "the block under it"),
                ("minecraft:ladder", "the block to its south"),
                ("minecraft:wall_torch", "the block to its south"),
                ("minecraft:hanging_roots", "the block over it"),
                ("minecraft:spore_blossom", "the block over it")):
            with self.subTest(block=block):
                self.assertRefused(
                    block, f"it stands only where {where} holds it "
                           f"(block_facts.footing), and a casing must stand "
                           f"by itself, whatever stands round it")
        for block in ("minecraft:dirt_path", "minecraft:piston_head"
                      "[facing=up]", "minecraft:chorus_plant",
                      "minecraft:glow_lichen", "minecraft:sculk_vein",
                      "minecraft:fire", "minecraft:frogspawn",
                      "minecraft:scaffolding", "minecraft:wither_rose",
                      "minecraft:lily_pad",
                      "minecraft:sea_pickle[waterlogged=false]",
                      "minecraft:tall_grass[half=upper]"):
            with self.subTest(block=block):
                state = check_state(block).canonical()
                held = footing(state.name, state.properties)
                self.assertIsInstance(held, str)
                self.assertTrue(held.startswith("unmodeled:"), held)
                self.assertRefused(
                    block, f"what holds it up is a rule the generated facts "
                           f"do not model (block_facts.footing: "
                           f"{held.partition(':')[2]}), and a casing must "
                           f"stand by itself, whatever stands round it")

    def test_a_casing_whose_sides_or_distance_its_neighbors_set_is_refused(
            self):
        """What its neighbors set at a block update, and the circuit does
        not settle, is refused, read off the jar (javap 26.3): a huge
        mushroom block's faces, each set false toward one of its own kind
        (``HugeMushroomBlock.updateShape``), a tripwire's joins
        (``TripWireBlock.updateShape``) and a leaf's distance, which
        ``LeavesBlock.updateShape`` schedules the tick to set from the logs
        and leaves round it. Every cell of the course has more of it beside
        it, so no one state is what the game leaves in each; the rule is
        the block's, so a mushroom block with every face false is refused
        with the rest. The copper bars were refused here until
        ``connect_blocks`` derived their sides; they are taken now, as iron
        bars are (the test below)."""
        for block in ("minecraft:brown_mushroom_block",
                      "minecraft:red_mushroom_block",
                      "minecraft:mushroom_stem",
                      "minecraft:brown_mushroom_block[down=false,east=false,"
                      "north=false,south=false,up=false,west=false]",
                      "minecraft:tripwire"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "its sides are set by its neighbors at a block "
                           "update, which the circuit does not settle")
        for block in ("minecraft:oak_leaves[persistent=true]",
                      "minecraft:cherry_leaves[distance=1,persistent=true]"):
            with self.subTest(block=block):
                self.assertRefused(
                    block, "its distance is set by its neighbors at a block "
                           "update, which the circuit does not settle")

    def test_a_casing_whose_sides_the_circuit_settles_is_taken(self):
        """A fence's, a pane's, a wall's and bars' sides, iron or copper
        (``WeatheringCopperBarsBlock`` is an ``IronBarsBlock``, javap
        26.3), and a wall's post, are the circuit's to settle, joined along
        the course as ``connect_blocks`` joins them, so the casing keeps
        none of them and is taken."""
        for block in ("minecraft:oak_fence", "minecraft:glass_pane",
                      "minecraft:iron_bars", "minecraft:waxed_copper_bars",
                      "minecraft:oxidized_copper_bars",
                      "minecraft:cobblestone_wall"):
            with self.subTest(block=block):
                self.assertEqual(str(HopperRun(casing=block).casing),
                                 f"{block}[waterlogged=false]")

    def test_a_snowy_casing_is_refused_and_a_bare_one_taken(self):
        """``SnowyBlock.updateShape`` sets snowy from the block over it,
        true under snow alone (javap 26.3), and a hopper or the chest
        stands over every cell of the course: podzol written snowy turns
        bare at its first update, and bare podzol stays as it is."""
        self.assertRefused("minecraft:podzol[snowy=true]",
                           "the block over it sets snowy "
                           "(SnowyBlock.updateShape), and a hopper or a "
                           "chest is no snow")
        self.assertEqual(str(HopperRun(casing="minecraft:podzol").casing),
                         "minecraft:podzol[snowy=false]")

    def test_a_casing_its_class_changes_in_a_course_is_refused(self):
        """Blocks that stand anywhere and still change in a course, each by
        its class's own code (javap 26.3): a bed's half is taken away
        without its other half beside it (``AbstractBedBlock.updateShape``),
        live coral turns dead with no water beside it
        (``CoralBlock.updateShape`` schedules the tick), frosted ice melts
        when frosted ice beside it changes and fewer than two stand beside
        it (``FrostedIceBlock.neighborChanged``), and a sponge soaks up the
        water near it when a block beside it changes
        (``SpongeBlock.neighborChanged``). The table holds those four
        classes and no other, each a class the generated facts give the
        block refused here, so a game that renames one fails by name; a
        dead coral block is a plain block, and is taken. Every block of the
        four stands anywhere, as the table says, so the footing row never
        speaks first for one: a game that gives one a footing fails here
        by name, its row's place to be looked at again."""
        self.assertEqual(sorted(casing_roles.CHANGED),
                         ["AbstractBedBlock", "CoralBlock", "FrostedIceBlock",
                          "SpongeBlock"])
        bed = ("it is one half of a bed, which the game takes away without "
               "its other half beside it (AbstractBedBlock.updateShape)")
        for block, kind, why in (
                ("minecraft:white_bed", "AbstractBedBlock", bed),
                ("minecraft:red_bed[part=head]", "AbstractBedBlock", bed),
                ("minecraft:brain_coral_block", "CoralBlock",
                 "it is live coral, which the game turns dead with no water "
                 "beside it (CoralBlock.updateShape schedules the tick), and "
                 "the run holds none"),
                ("minecraft:frosted_ice", "FrostedIceBlock",
                 "it melts when frosted ice beside it changes and fewer than "
                 "two stand beside it (FrostedIceBlock.neighborChanged), as "
                 "at either end of the course"),
                ("minecraft:sponge", "SpongeBlock",
                 "a change beside it makes it soak up any water near it and "
                 "turn wet (SpongeBlock.neighborChanged)")):
            with self.subTest(block=block):
                self.assertIn(kind, classes_of(check_state(block).name))
                self.assertRefused(block, why)
        self.assertEqual(
            str(HopperRun(casing="minecraft:dead_brain_coral_block").casing),
            "minecraft:dead_brain_coral_block")
        # Every block of the four classes stands anywhere, in every state
        # the game has, so no footing speaks for one before its class does.
        held = []
        for name in sorted(block_registry.BLOCK_IDS):
            if not set(classes_of(name)) & set(casing_roles.CHANGED):
                continue
            values = block_registry.properties_of(name)
            keys = sorted(values)
            for combo in itertools.product(*(values[key] for key in keys)):
                found = footing(name, dict(zip(keys, combo)))
                if found != ():
                    held.append((name, combo, found))
        self.assertEqual(held, [])

    # -- a value -------------------------------------------------------------

    def test_equal_by_casing_however_it_is_spelled(self):
        spelled = (STONE, BlockState(STONE), (STONE, {}), (STONE, None))
        for casing in spelled:
            with self.subTest(casing=casing):
                self.assertEqual(HopperRun(casing=casing), self.RUN)
                self.assertEqual(hash(HopperRun(casing=casing)),
                                 hash(self.RUN))
        self.assertEqual(HopperRun(casing="minecraft:oak_slab[type=top]"),
                         HopperRun(casing="minecraft:oak_slab[waterlogged="
                                          "false,type=top]"))
        self.assertNotEqual(self.RUN,
                            HopperRun(casing="minecraft:smooth_stone"))
        self.assertNotEqual(self.RUN, STONE)
        self.assertNotEqual(self.RUN, LampSwitch(casing=STONE))
        self.assertEqual(len({self.RUN, HopperRun(casing=STONE),
                              HopperRun(casing="minecraft:glass")}), 2)

    def test_its_repr_names_its_casing(self):
        self.assertEqual(repr(self.RUN),
                         "<HopperRun casing=minecraft:stone>")
        self.assertEqual(
            repr(HopperRun(casing="minecraft:oak_slab[type=top]")),
            "<HopperRun casing=minecraft:oak_slab[type=top,"
            "waterlogged=false]>")

    def test_immutable_and_copied_as_itself(self):
        run = HopperRun(casing=STONE)
        with self.assertRaises(AttributeError):
            run.casing = BlockState("minecraft:glass")
        with self.assertRaises(AttributeError):
            run._casing = BlockState("minecraft:glass")
        with self.assertRaises(AttributeError):
            del run._casing
        self.assertIs(copy.copy(run), run)
        self.assertIs(copy.deepcopy(run), run)
        self.assertIs(run.circuit(), run.circuit())
        self.assertIs(run.twin(), run.twin())

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        for casing in (STONE, "minecraft:oak_slab[type=top]",
                       "minecraft:oak_stairs[half=top]"):
            with self.subTest(casing=casing):
                run = HopperRun(casing=casing)
                back = pickle.loads(pickle.dumps(run))
                self.assertEqual(back, run)
                self.assertIsNot(back, run)
                self.assertEqual(back.circuit(), run.circuit())
                self.assertEqual(back.twin(), run.twin())

    def test_a_placement_is_the_circuits(self):
        self.assertEqual(self.RUN.at(*ORIGIN), self.RUN.circuit().at(*ORIGIN))
        frame = Frame(ORIGIN, "east", mirrored=True)
        self.assertEqual(self.RUN.turned(frame),
                         self.RUN.circuit().turned(frame))
        with self.assertRaises(NBTError):
            self.RUN.turned((0, 0, 0))

    def test_the_module_exports_the_rules(self):
        self.assertEqual(itemways.__all__,
                         ["HopperClock", "HopperRun", "ItemSorter"])

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_carry(self):
        """Its steps as written out above; its digest is this library's own
        (``Scenario.digest``), pinned here by hand."""
        self.assertEqual(stock.CARGO, CARGO)
        found = self.RUN.scenarios()
        self.assertEqual(found, (carry(),))
        scenario = found[0]
        self.assertEqual(scenario.name, "carry")
        self.assertEqual(scenario.digest(), CARRY_DIGEST)
        self.assertEqual(scenario.ports(), ())
        self.assertEqual(set(scenario.cells()),
                         set(HOPPERS) | {CHEST_CELL})
        self.assertEqual([step.measure for step in scenario.steps
                          if step.measure is not None],
                         ["first_in_chest", "all_in_chest"])
        self.assertEqual([type(step) for step in scenario.steps
                          if step.stimulus], [Put])
        self.assertEqual(HopperRun(casing="minecraft:glass").scenarios(),
                         found)
        self.assertIs(self.RUN.scenarios()[0], scenario)

    def test_its_windows_leave_room_for_the_hoppers_timing(self):
        """The bytecode's arithmetic (javap 26.3): a hopper waits
        ``HopperBlockEntity.MOVE_ITEM_SPEED``, 8 ticks, after it moves an
        item, and one that was empty acts 7 ticks after an item comes to it
        (``tryMoveInItem``'s ``8 - k``, counted down by ``pushItemsTick``
        before it acts). So the k-th item leaves the intake 1 + 8 (k - 1)
        ticks after the put and reaches the chest four hops of 7 later, and
        each window holds the item it waits for with room to spare. What
        the game measures is its family's fixture's to say, never this
        test's."""
        self.assertEqual(HopperRun.PERIOD, 8)
        hops = len(HopperRun.HOPPERS) - 1
        first = 1 + 7 * hops
        last = 1 + HopperRun.PERIOD * (64 - 1) + 7 * hops
        windows = {step.name: step.within for step in carry().steps
                   if isinstance(step, Holds) and step.name is not None}
        self.assertEqual(windows, {"first_in_chest": 60,
                                   "all_in_chest": 640})
        self.assertLess(first, windows["first_in_chest"])
        self.assertLess(last, windows["all_in_chest"])
        self.assertGreater(windows["first_in_chest"] - first, 7)
        self.assertGreater(windows["all_in_chest"] - last, 7 * hops)

    def test_its_catalog_entry_builds_it(self):
        entry, = [found for found in catalog.RULES
                  if found.rule == "HopperRun"]
        self.assertEqual(entry, catalog.RuleEntry(
            "HopperRun", "itemways", "itemways",
            ((("casing", "minecraft:stone"),),), "F", ()))
        self.assertIs(catalog.rule_class(entry), HopperRun)
        self.assertEqual(catalog.samples(entry),
                         (HopperRun(casing="minecraft:stone"),))

    # -- what the static signal model reads of it ----------------------------

    def view(self, made: Circuit):
        """``made``'s cells, and a view of them alone holding what each of
        its block entities holds."""
        cells = dict(made.blocks)
        return cells, PlanView.of(
            cells, block_entities={cell: contents.tag() for cell, contents
                                   in made.block_entities.items()})

    def test_both_stand_at_rest_every_container_judged(self):
        """Its five hoppers and its chest are each judged at rest by a rule
        of the static model -- an enabled hopper nothing powers, a single
        dry chest no chest beside it pairs with -- and none would change at
        its next update; the casing is no part the model judges."""
        for made in (self.RUN.circuit(), self.RUN.twin()):
            with self.subTest(circuit=made.name):
                cells, view = self.view(made)
                report = redstone.rest_state(view, list(cells))
                self.assertEqual(report.read, 12)
                self.assertEqual(report.judged, 6)
                self.assertEqual(report.faults, ())
                self.assertEqual(report.unjudged, ())

    def test_the_items_net_reaches_the_chest_and_the_twins_does_not(self):
        """The run's net is reached, hopper by hopper. The twin's corner
        faces no container, so the chest is unreached and the hoppers the
        items do reach can pass them on neither to the chest nor out of the
        machine: stranded."""
        for made, kinds in (
                (self.RUN.circuit(), []),
                (self.RUN.twin(),
                 [("stranded", "items", (0, 0, 0)),
                  ("stranded", "items", (0, 0, 1)),
                  ("stranded", "items", (0, 0, 2)),
                  ("stranded", "items", (0, 0, 3)),
                  ("unreached", "items", (2, 0, 3))])):
            with self.subTest(circuit=made.name):
                cells, view = self.view(made)
                found = redstone.unreached_items(
                    view, [(net.name, net.sources, net.sinks)
                           for net in made.nets if net.kind == "items"],
                    cells=list(cells))
                self.assertEqual([(each.kind, each.net, each.cell)
                                  for each in found], kinds)


# --------------------------------------------------------------------------
# Its frames, its writes and its example
# --------------------------------------------------------------------------

#: The game's 26.4 DataVersion, which a layout that runs is stamped with,
#: and 26.2's, a world the run is written into on the static checks alone.
DATA_VERSION = 5141
OLD_DATA_VERSION = 4903

#: The eight frames: the four facings, each mirrored or not.
FACINGS = ("south", "west", "north", "east")
FRAMES = tuple((facing, mirrored) for mirrored in (False, True)
               for facing in FACINGS)

#: What a paste supplies of a stored block entity: its position.
POSITION = ("x", "y", "z", "keepPacked")

#: The case of ``fixtures/contents.json`` each block entity of the run is:
#: an idle hopper, at the TransferCooldown 0 a hopper the game has ticked
#: holds, and an empty chest.
HELD = {**{cell: "hopper.rest" for cell in HOPPERS},
        CHEST_CELL: "empty.chest"}

#: What a machine result names as not judged whatever it writes, and what
#: it names where the circuit holds a hopper: this library's own words.
ASPECT = ("what a control powers inside the machine beyond its declared "
          "nets: not judged until phase 4 (the surroundings rule judges the "
          "world beside it)")
ITEMS_ASPECT = ("where items go outside the circuit's declared item nets, "
                "and when a hopper moves them: not judged until phase 4; "
                "the proof line says whether the game has run it")

#: A floor lever, off: a signal source of the world's.
LEVER = "minecraft:lever[face=floor,facing=north,powered=false]"

# The game's own texts of the contents cases, read once a module run.
_CORPUS: dict = {}


def vendored(case: str, version: int) -> str:
    """The game's own text for the block-entity case ``case`` of
    ``fixtures/contents.json`` at DataVersion ``version``: what the game
    saved it as when ``tools/probe_contents.py`` gave it the case."""
    if not _CORPUS:
        with open(os.path.join(_ROOT, "fixtures", "contents.json"),
                  encoding="utf-8") as handle:
            _CORPUS.update(json.load(handle)["block_entities"])
    return _CORPUS[case]["game"][str(version)]


def held(placed: Circuit, version: int) -> dict:
    """``{world cell: text}``: for each block entity of the placed run, the
    game's own text at ``version`` for the case it is (:data:`HELD`)."""
    return {placed.world_cell(cell): vendored(case, version)
            for cell, case in HELD.items()}


def stored(save, cell):
    """The block entity stored at world ``cell``, its position set aside,
    as SNBT, or None where none is stored."""
    tile = PlanView.over(save).block_entity(cell)
    if tile is None:
        return None
    return to_snbt(TagCompound((key, value) for key, value in tile.items()
                               if key not in POSITION))


def frames(origin=ORIGIN) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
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


def run_verdicts(made: Circuit) -> dict:
    """A verdict table as a run of the game would ship one for ``made``:
    a pass at each of the eight frames, at every site -- the run holds no
    dust and no piston, so no verdict of it is positional -- each pinned to
    the turned layout's own placed digest. What the writer's and the
    example's tests patch ``proven.VERDICTS`` with."""
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=False,
            scenarios=("carry",), scenario_digests=(CARRY_DIGEST,),
            failed=None, rule="hopper_run", family="itemways",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class MixRuleTests(SequenceAssertions):
    """A run on a Mix: picked at the world cells it stands in."""

    MIX = Mix([(STONE, 1), ("minecraft:cobblestone", 1),
               ("minecraft:andesite", 1)])
    RUN = HopperRun(casing=MIX)
    FRAMES = (Frame(ORIGIN), Frame(ORIGIN, "east", mirrored=True))

    def test_each_casing_cell_is_the_picks_at_its_world_cell(self):
        """In two frames, every casing cell is the Mix's own pick at the
        world cell it stands in, every other cell and what it holds the
        stone run's, and the picks are more than one block of the Mix."""
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                mixed = self.RUN.turned(frame)
                placed = mixed.world_cells()
                stone = RuleTests.RUN.turned(frame)
                stood = stone.world_cells()
                picks = set()
                for cell in CASING:
                    world = stone.world_cell(cell)
                    picked = BlockState(self.MIX.pick(*world))
                    self.assertEqual(placed[world], picked, world)
                    picks.add(str(picked))
                self.assertGreater(len(picks), 1)
                self.assertLessEqual(picks, {STONE, "minecraft:cobblestone",
                                             "minecraft:andesite"})
                casing = {stone.world_cell(cell) for cell in CASING}
                self.assertEqual(sorted(placed), sorted(stood))
                self.assertEqual(
                    {cell: state for cell, state in placed.items()
                     if cell not in casing},
                    {cell: state for cell, state in stood.items()
                     if cell not in casing})
                self.assertEqual(mixed.world_block_entities(),
                                 stone.world_block_entities())
                self.assertEqual(mixed.roles, stone.roles)

    def test_a_pick_is_in_the_rules_terms_and_the_frame_turns_it(self):
        """A log lying along across in the rule lies along across in every
        frame: where the Mix picks it, the cell is the log-cased run's own
        turn of it."""
        log = "minecraft:oak_log[axis=x]"
        frame = Frame(ORIGIN, "west")
        laid = HopperRun(casing=log).turned(frame)
        found = set()
        for seed in range(4):
            mix = Mix([(STONE, 1), (log, 1)], seed=seed)
            placed = HopperRun(casing=mix).turned(frame).world_cells()
            for cell in CASING:
                world = laid.world_cell(cell)
                if str(placed[world]) != STONE:
                    self.assertEqual(placed[world], laid.world_cells()[world])
                    found.add(str(placed[world]))
        self.assertEqual(found, {"minecraft:oak_log[axis=z]"})

    def test_one_site_is_one_circuit(self):
        first = self.RUN.at(*ORIGIN)
        self.assertEqual(HopperRun(casing=self.MIX).at(*ORIGIN), first)
        self.assertEqual(self.RUN.turned(Frame(ORIGIN)), first)
        self.assertEqual(first.frame, Frame(ORIGIN))
        self.assertEqual(first.name, "hopper run")

    def test_its_layout_is_not_stones_and_its_casing_class_is(self):
        placed = self.RUN.at(*ORIGIN)
        stone = RuleTests.RUN.circuit()
        self.assertNotEqual(placed.layout_digest(), stone.layout_digest())
        self.assertEqual(placed.class_digest(), stone.class_digest())
        glassy = HopperRun(casing=Mix([(STONE, 1), ("minecraft:glass", 1)]))
        self.assertNotEqual(glassy.at(*ORIGIN).class_digest(),
                            stone.class_digest())

    def test_it_has_no_unplaced_circuit_twin_or_case(self):
        words = ("HopperRun on a Mix is picked at the world cells it stands "
                 "in: place it with at(x, y, z) or turned(frame)")
        for ask in (self.RUN.circuit, self.RUN.twin, self.RUN.cases):
            with self.subTest(ask=ask.__name__):
                with self.assertRaises(NBTError) as caught:
                    ask()
                self.assertEqual(str(caught.exception), words)
        self.assertEqual(self.RUN.scenarios(), RuleTests.RUN.scenarios())
        with self.assertRaises(NBTError):
            self.RUN.turned((0, 0, 0))

    def test_cases_refuses_a_mix_before_it_asks_anything_else(self):
        """``cases()`` names the Mix before it reaches the circuit, the
        twin or the scenarios, so a case added to it later cannot be
        consulted for a Mix first."""
        words = ("HopperRun on a Mix is picked at the world cells it stands "
                 "in: place it with at(x, y, z) or turned(frame)")
        asked = AssertionError("cases() asked before refusing the Mix")
        with mock.patch.object(HopperRun, "circuit", side_effect=asked), \
                mock.patch.object(HopperRun, "twin", side_effect=asked), \
                mock.patch.object(HopperRun, "scenarios", side_effect=asked), \
                mock.patch.object(HopperRun, "cross", side_effect=asked), \
                mock.patch.object(itemways, "cross_of", side_effect=asked):
            with self.assertRaises(NBTError) as caught:
                self.RUN.cases()
        self.assertEqual(str(caught.exception), words)

    def test_an_entry_the_run_cannot_stand_on_is_refused_by_name(self):
        for entry, why in (
                ("minecraft:sand", "it falls where nothing holds it up"),
                ("minecraft:sponge",
                 "a change beside it makes it soak up any water near it and "
                 "turn wet (SpongeBlock.neighborChanged)")):
            mix = Mix([(STONE, 3), (entry, 1)])
            with self.subTest(entry=entry):
                with self.assertRaises(NBTError) as caught:
                    HopperRun(casing=mix)
                self.assertEqual(str(caught.exception),
                                 f"HopperRun refuses casing={mix!r}: its "
                                 f"entry {entry}: {why}")

    def test_a_value_by_its_mix(self):
        spelled = HopperRun(casing=Mix([(BlockState(STONE), 1),
                                        ("minecraft:cobblestone", 1),
                                        ("minecraft:andesite", 1)]))
        self.assertIs(self.RUN.casing, self.MIX)
        self.assertEqual(spelled, self.RUN)
        self.assertEqual(hash(spelled), hash(self.RUN))
        self.assertNotEqual(self.RUN, RuleTests.RUN)
        self.assertNotEqual(self.RUN, LampSwitch(casing=self.MIX))
        self.assertEqual(repr(self.RUN), f"<HopperRun casing={self.MIX!r}>")
        back = pickle.loads(pickle.dumps(self.RUN))
        self.assertEqual(back, self.RUN)
        self.assertEqual(back.at(*ORIGIN), self.RUN.at(*ORIGIN))
        self.assertIs(copy.copy(self.RUN), self.RUN)


class CaseTests(SequenceAssertions):
    """What the probe runs for the rule: the run to pass, its twin
    to fail, and the cross-run, the same run on the second member of its
    casing's class, to pass -- which is how a casing class is opened to
    ``equivalent``. The second member is read off the generated facts by
    ``casing.cross_of`` (stone's is andesite, the first other member of its
    class in sorted order that the course stands on), so these pin this
    library's own choice of it, not anything the game said."""

    RUN = HopperRun(casing=STONE)
    ANDESITE = "minecraft:andesite"

    def test_its_cases_are_the_run_its_twin_and_its_cross(self):
        cases = self.RUN.cases()
        self.assertEqual([len(case) for case in cases], [4, 4, 4])
        self.assertEqual([(rule, expect) for rule, _, _, expect in cases],
                         [("hopper_run", "pass"),
                          ("hopper_run_twin", "fail"),
                          ("hopper_run_cross", "pass")])
        self.assertEqual(cases[0][1], self.RUN.circuit())
        self.assertEqual(cases[1][1], self.RUN.twin())
        self.assertEqual(cases[2][1],
                         HopperRun(casing=self.ANDESITE).circuit())
        for rule, made, scenarios, expect in cases:
            with self.subTest(rule=rule):
                self.assertIsNone(made.frame)
                self.assertEqual(made.name, "hopper run" if expect == "pass"
                                 else "hopper run, corner turned away")
                self.assertIsInstance(scenarios, tuple)
                self.assertEqual(scenarios, self.RUN.scenarios())

    def test_the_cross_is_andesite_of_stones_class(self):
        """The cross is andesite, a block of stone's casing class: the
        cross case's class digest is the run's and its layout digest is
        not, and it differs from the run at the six casing cells alone,
        each andesite playing the course role, its hoppers and chest
        holding what the run's hold."""
        self.assertEqual(self.RUN.cross(), BlockState(self.ANDESITE))
        self.assertEqual(self.RUN.cross(),
                         casing_roles.cross_of(STONE, "course"))
        made, _, cross = (case[1] for case in self.RUN.cases())
        self.assertEqual(cross.class_digest(), made.class_digest())
        self.assertNotEqual(cross.layout_digest(), made.layout_digest())
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        ours, theirs = dict(made.blocks), dict(cross.blocks)
        self.assertEqual(sorted(ours), sorted(theirs))
        self.assertEqual(sorted(cell for cell in ours
                                if ours[cell] != theirs[cell]),
                         sorted(CASING))
        self.assertEqual({str(theirs[cell]) for cell in CASING},
                         {self.ANDESITE})
        self.assertEqual(cross.block_entities, made.block_entities)
        self.assertEqual(cross.roles, made.roles)
        self.assertEqual(set(cross.roles.values()), {"course"})

    def test_a_casing_of_stones_class_crosses_to_andesite_too(self):
        for casing in ("minecraft:smooth_stone", "minecraft:stone_bricks"):
            with self.subTest(casing=casing):
                run = HopperRun(casing=casing)
                self.assertEqual(run.cross(), BlockState(self.ANDESITE))
                self.assertEqual(run.cases()[2][1],
                                 HopperRun(casing=self.ANDESITE).circuit())
        # Andesite's own cross is the next member in the class's order,
        # never itself.
        self.assertEqual(HopperRun(casing=self.ANDESITE).cross(),
                         BlockState("minecraft:black_concrete"))

    def test_a_class_of_one_has_no_cross_and_two_cases(self):
        """Glass is the one member of its casing class, so there is no
        second member to cross to: ``cross()`` is None and the rule runs
        the run and its twin alone."""
        from heaton_voxel.craft.build.machines.circuit import casing_members
        glass = HopperRun(casing="minecraft:glass")
        self.assertEqual([str(member) for member
                          in casing_members("minecraft:glass")],
                         ["minecraft:glass"])
        self.assertIsNone(glass.cross())
        self.assertEqual([case[0] for case in glass.cases()],
                         ["hopper_run", "hopper_run_twin"])

    def test_a_mix_has_no_cross_and_its_cases_are_refused(self):
        run = HopperRun(casing=MixRuleTests.MIX)
        self.assertIsNone(run.cross())
        with self.assertRaises(NBTError) as caught:
            run.cases()
        self.assertEqual(str(caught.exception),
                         "HopperRun on a Mix is picked at the world cells "
                         "it stands in: place it with at(x, y, z) or "
                         "turned(frame)")

    def test_the_cross_is_asked_for_the_course_role(self):
        """The second member is the course's, never another role's: a
        flower pot crosses to a potted acacia sapling as a course stands
        on it, while a line or a leaf on a flower pot has no second member
        at all."""
        pot = "minecraft:flower_pot"
        run = HopperRun(casing=pot)
        self.assertEqual(run.cross(),
                         BlockState("minecraft:potted_acacia_sapling"))
        self.assertEqual(run.cross(), casing_roles.cross_of(pot, "course"))
        for role in ("line", "leaf"):
            with self.subTest(role=role):
                self.assertIsNone(casing_roles.cross_of(pot, role))
        self.assertEqual([case[0] for case in run.cases()],
                         ["hopper_run", "hopper_run_twin",
                          "hopper_run_cross"])

    def test_the_cross_is_read_once_a_value(self):
        run = HopperRun(casing=STONE)
        first = run.cross()
        with mock.patch.object(itemways, "cross_of",
                               side_effect=AssertionError("read again")):
            self.assertIs(run.cross(), first)
            run.cases()


class FrameTests(SequenceAssertions):
    """The eight frames: each lays the rule's local cells through the
    frame, as its own layout, what its blocks hold moving with them and
    never turning; the identity of the layout text in each; the structure
    the game is given in each; and the schematic route agreeing with the
    circuit's own turn."""

    RUN = HopperRun(casing=STONE)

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
        twin = self.RUN.twin()
        for name, place, cells in (
                ("run", self.RUN.turned, local_cells()),
                ("twin", twin.turned, local_cells(corner=WEST))):
            for frame in frames():
                with self.subTest(circuit=name, frame=frame):
                    placed = place(frame)
                    self.assertEqual(placed.frame, frame)
                    self.assertSequencesEqual(texts(placed.world_cells()),
                                              self.expected(frame, cells))

    def test_at_is_turned_by_a_frame_on_the_floor_block(self):
        placed = self.RUN.at(*ORIGIN)
        self.assertEqual(placed, self.RUN.turned(Frame(ORIGIN)))
        self.assertEqual(placed.frame, Frame(ORIGIN))
        x, y, z = ORIGIN
        world = placed.world_cells()
        self.assertEqual(world[(x, y + 1, z)], BlockState.parse(SOUTH))
        self.assertEqual(world[(x, y + 1, z + 3)], BlockState.parse(EAST))
        self.assertEqual(world[(x + 2, y + 1, z + 3)],
                         BlockState.parse(CHEST))
        self.assertEqual(world[(x, y, z)], BlockState(STONE))
        self.assertEqual(placed.box(), ((x, y, z), (x + 2, y + 1, z + 3)))

    def test_its_port_net_and_what_its_blocks_hold_go_with_it(self):
        """The port and the net land on the intake and the chest wherever
        the frame puts them, the port met from above in every frame; what
        each block holds goes with its block and never turns -- an idle
        hopper at TransferCooldown 0, an empty chest -- and nothing stands
        in it."""
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.RUN.turned(frame)

                def laid(cell, frame=frame):
                    x, y, z = frame.cell(*cell)
                    return (x, y + 1, z)

                self.assertEqual(placed.world_ports(), {
                    "in": Port("in", laid(INTAKE), "up", "item_in", None)})
                self.assertEqual(placed.world_nets(), (
                    Net("items", (laid(INTAKE),), (laid(CHEST_CELL),), None,
                        "items"),))
                self.assertEqual(placed.world_block_entities(), {
                    **{laid(cell): Contents.hopper(cooldown=0)
                       for cell in HOPPERS},
                    laid(CHEST_CELL): Contents.chest()})
                self.assertEqual(placed.world_entities(), {})
                self.assertEqual(placed.corner(), placed.box()[0])
                self.assertEqual(len(placed.claim()), 12)

    def test_the_eight_frames_are_eight_layouts(self):
        """Its arms are four and three cells long, so no turn of it is its
        mirror image: no two of the sixteen placed layouts, run and twin,
        are one, while each is the one layout its verdicts are keyed by,
        and the south frame's placed layout is that layout itself."""
        run = [self.RUN.turned(frame).placed_digest() for frame in frames()]
        twin = [self.RUN.twin().turned(frame).placed_digest()
                for frame in frames()]
        self.assertEqual(len(set(run)), 8)
        self.assertEqual(len(set(twin)), 8)
        self.assertEqual(set(run) & set(twin), set())
        self.assertEqual(run[0], LAYOUT_DIGEST)
        self.assertEqual(twin[0], TWIN_DIGEST)
        for frame in frames():
            with self.subTest(frame=frame):
                self.assertEqual(self.RUN.turned(frame).layout_digest(),
                                 LAYOUT_DIGEST)
                self.assertEqual(self.RUN.twin().turned(frame)
                                 .layout_digest(), TWIN_DIGEST)

    def test_the_identity_of_the_layout_text_in_eight_frames(self):
        """``schematic_digest(c.to_schematic(5141))`` is ``c.layout_digest()``
        unplaced and ``placed_digest()`` placed, in every frame, for the
        run, its twin and the run in another casing: the digest a verdict
        is looked up by is the digest of the structure the game is given,
        its block entities read back at 26.4 by ``Contents.read``."""
        for rule in (self.RUN.circuit(), self.RUN.twin(),
                     HopperRun(casing="minecraft:glass").circuit()):
            casing = str(rule.blocks[CASING[0]])
            with self.subTest(circuit=rule.name, casing=casing, frame=None):
                self.assertEqual(
                    schematic_digest(rule.to_schematic(DATA_VERSION)),
                    rule.layout_digest())
            for frame in frames():
                with self.subTest(circuit=rule.name, casing=casing,
                                  frame=frame):
                    placed = rule.turned(frame)
                    self.assertEqual(
                        schematic_digest(placed.to_schematic(DATA_VERSION)),
                        placed.placed_digest())

    def test_each_frames_structure_is_its_cells_block_entities_and_voids(
            self):
        """The structure the game is given, in each frame, run and twin: the
        cells' box, 3 by 2 by 4 or, a quarter turned, 4 by 2 by 3; its 12
        cells and a structure void in each of its 12 others, which the game
        leaves as its fresh box's air; at each of the five hoppers the
        game's own text for an idle hopper at 26.4 -- ``hopper.rest`` in
        ``fixtures/contents.json``, TransferCooldown 0 -- and at the chest
        the game's own for an empty chest, ``empty.chest``; and no
        entity."""
        hopper = vendored("hopper.rest", DATA_VERSION)
        chest = vendored("empty.chest", DATA_VERSION)
        for made in (self.RUN.circuit(), self.RUN.twin()):
            for frame in frames((0, 0, 0)):
                with self.subTest(circuit=made.name, frame=frame):
                    placed = made.turned(frame)
                    layout = placed.to_schematic(DATA_VERSION)
                    turned = frame.quarters % 2 == 1
                    self.assertEqual(layout.size,
                                     (4, 2, 3) if turned else (3, 2, 4))
                    names = [layout.palette[slot].name
                             for slot in layout.indices()]
                    self.assertEqual(len(names), 24)
                    self.assertEqual(
                        names.count("minecraft:structure_void"), 12)
                    self.assertEqual(names.count("minecraft:air"), 0)
                    self.assertEqual(len(layout_cells(layout)), 12)
                    low = placed.box()[0]

                    def there(cell, placed=placed, low=low):
                        x, y, z = placed.world_cell(cell)
                        return (x - low[0], y - low[1], z - low[2])

                    self.assertEqual(
                        {cell: to_snbt(tag)
                         for cell, tag in layout.block_entities.items()},
                        {**{there(cell): hopper for cell in HOPPERS},
                         there(CHEST_CELL): chest})
                    self.assertEqual(len(layout.entities), 0)

    def test_the_schematic_route_and_the_circuits_turn_agree(self):
        """``scenario.compile_cases`` turns the unturned layout by the lower
        tier's flip and turn -- its block entities going with their cells --
        and the scenario's cells with it; the probe turns the circuit
        itself and maps each local cell to its world cell less the box's
        corner. In every frame the two give one layout, the same block
        entities, one placed digest and one compiled scenario, which
        ``scenario.Case`` takes, with the intake and the chest where the
        scenario puts the items and finds them."""
        scenarios = self.RUN.scenarios()
        for rule, made, expect in (
                ("hopper_run", self.RUN.circuit(), "pass"),
                ("hopper_run_twin", self.RUN.twin(), "fail")):
            unturned = made.to_schematic(DATA_VERSION)
            routed = compile_cases(rule, "itemways", unturned, scenarios,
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
                    self.assertEqual(
                        {cell: to_snbt(tag)
                         for cell, tag in case.layout.block_entities.items()},
                        {cell: to_snbt(tag)
                         for cell, tag in layout.block_entities.items()})
                    self.assertEqual(case.scenario, compiled)
                    self.assertEqual(case, Case(
                        rule, "itemways", case.facing, case.mirrored,
                        made.layout_digest(), layout, placed.placed_digest(),
                        scenarios[0], compiled, expect))
                    found = layout_cells(case.layout)
                    self.assertEqual(found[cell_map(INTAKE)],
                                     placed.world_cells()[
                                         placed.world_cell(INTAKE)])
                    self.assertEqual(found[cell_map(CHEST_CELL)].name,
                                     "minecraft:chest")
                    self.assertEqual(
                        [step.at for step in case.scenario.steps
                         if isinstance(step, (Put, Holds))][:3],
                        [cell_map(INTAKE), cell_map(CHEST_CELL),
                         cell_map(CHEST_CELL)])


class _PatchedTables(MachineSceneCase):
    """A test over patched verdict and play tables: ``self.verdicts`` and
    ``self.played`` stand in for ``proven.VERDICTS`` and ``proven.PLAYED``,
    both empty unless the test fills them, so the shipped table, which a
    new run of the game moves, is never what a test reads."""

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
    """``Builder.machine`` writing the run: in each of the eight frames at
    ``run`` where the patched table has its verdicts, every cell as
    planned and every block entity the game's own text for its case,
    standing as its rule says at rest and in play, and nothing for
    ``finish()`` to find; its result naming its items net judged, never
    unjudged; and a 26.2 world refused by default, and written on the
    static checks alone, each block entity the game's 26.2 text."""

    RUN = HopperRun(casing=STONE)

    #: Where the frames are laid in a scene: room for the run every way.
    AT = (20, 63, 20)

    def test_the_class_table_is_patched_beside_the_verdicts(self):
        """``proven.CLASSES`` is the test's own empty table while
        ``VERDICTS`` and ``PLAYED`` are, so a smooth-stone run is never
        ``equivalent`` from the shipped table once a run opens stone's
        class: ``proof.proof_of`` reads the table at the call."""
        self.assertIs(proven.CLASSES, self.classes)
        self.assertEqual(proven.CLASSES, {})
        self.assertIs(proven.VERDICTS, self.verdicts)
        self.assertIs(proven.PLAYED, self.played)

    def test_every_frame_is_written_at_run_and_stands_as_planned(self):
        """In each frame: written at ``run``, its five hoppers and its
        chest on the scene's own stone, which is its casing already, each
        with its block entity, stored as the game stored its case at 26.4;
        ``verify`` finds nothing at rest or in play; and ``finish()`` finds
        nothing and leaves every cell and every block entity as written."""
        self.verdicts.update(run_verdicts(self.RUN.circuit()))
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = self.RUN.turned(frame)
                result = b.machine(placed)
                self.assertEqual(result.proof.level, "run")
                self.assertEqual(
                    (result.written, result.already, result.cleared,
                     result.block_entities, result.entities),
                    (6, 6, 0, 6, 0))
                planned = placed.world_cells()
                standing = {cell: save.get_block(*cell) for cell in planned}
                self.assertSequencesEqual(
                    texts({cell: state.canonical()
                           for cell, state in standing.items()}),
                    texts(planned))
                expected = held(placed, DATA_VERSION)
                self.assertEqual({cell: stored(save, cell)
                                  for cell in expected}, expected)
                self.assertEqual(placed.verify(save, at_rest=True), [])
                self.assertEqual(placed.verify(save), [])
                report = b.finish()
                self.assertEqual(report.machines, [])
                self.assertEqual(report.machines_checked, 1)
                self.assertEqual({cell: save.get_block(*cell)
                                  for cell in planned}, standing)
                self.assertEqual({cell: stored(save, cell)
                                  for cell in expected}, expected)

    def test_its_result_names_its_routes_judged_never_unjudged(self):
        """The static check follows the run's items net from the intake to
        the chest, hopper by hopper, and judges it: the result says the
        declared nets among the checks made, and of what it did not judge
        names only the two aspects no static check reaches -- what a
        control powers beyond the declared nets, and where items go outside
        them and when a hopper moves them -- never the net, a route, a
        hopper or the chest."""
        self.verdicts.update(run_verdicts(self.RUN.circuit()))
        _, save = self.scene()
        result = Builder(save).machine(self.RUN.at(*self.AT))
        self.assertEqual(result.unjudged, (ASPECT, ITEMS_ASPECT))
        lines = result.describe().splitlines()
        made, = [line for line in lines if line.startswith("checks made: ")]
        made = made[len("checks made: "):].split(", ")
        for check in ("surroundings", "rest", "declared nets"):
            with self.subTest(check=check):
                self.assertIn(check, made)
        heading = lines.index("not judged by the static checks (2):")
        self.assertEqual(lines[heading + 1:],
                         [f"  {ASPECT}", f"  {ITEMS_ASPECT}"])

    def test_a_26_2_world_is_refused_by_default_and_written_statically(self):
        """A 26.2 world is refused at the default proof -- the game ran the
        run in 26.4 chunks, so here it is static -- and nothing is written.
        Written with ``proof="static"``, every check passes: the static
        checks judge every cell of it and its items net, leaving nothing
        unjudged, which a static write would refuse. Each block entity is
        stored as the game stored its case at 26.2, in a chunk still at
        4903, and the run stands as its rule says."""
        self.verdicts.update(run_verdicts(self.RUN.circuit()))
        directory, save = self.scene(OLD_DATA_VERSION)
        b = Builder(save)
        placed = self.RUN.at(*self.AT)
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            b.machine(placed)
        self.assertIn("static, 26.4.1: the world was last saved by DataVersion "
                      "4903", str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        result = b.machine(placed, proof="static")
        self.assertEqual(result.proof.level, "static")
        self.assertEqual((result.written, result.block_entities), (6, 6))
        self.assertEqual(result.unjudged, (ASPECT, ITEMS_ASPECT))
        expected = held(placed, OLD_DATA_VERSION)
        self.assertEqual({cell: stored(save, cell) for cell in expected},
                         expected)
        for chunk in sorted({(x >> 4, z >> 4) for x, _, z in expected}):
            with self.subTest(chunk=chunk):
                self.assertEqual(
                    save.dimension().chunk(*chunk).data["DataVersion"],
                    OLD_DATA_VERSION)
        self.assertEqual(placed.verify(save, at_rest=True), [])


class ExampleTests(_PatchedTables):
    """``examples/hopper_run.py`` on a scene, its intake at a site that is
    interior, under a patched table of the run's verdicts. Its session is
    ``examples/lamp_switch.py``'s ``lay``, and its exit status that
    example's, a refusal of the world, the name or a directory made by hand
    under it said before the casing's: a dry run saves nothing; a write
    lays it at ``run``, saves and accepts, saying right after its result
    where items go in and where they come out; a write through ``run``
    and one through the command line are one in bytes and in words;
    natural cover in its cells is taken out of its way; a lever two blocks
    off refuses it, leaving nothing behind; what a check finds is saved
    nowhere and exits 1; a save that loses what the run holds is left
    unaccepted and exits 1, while one over a run standing as it was played
    is held to how the session left it; a dry run over a run laid before
    finds it standing given its floor, and is refused without it; at a
    seamed site the first line says a verdict of it covers every site; and
    its options reach the rule, its frame and its name."""

    #: The intake's column: the run stands from (8, 63, 8) to (10, 64, 11),
    #: in hash class 1.
    AT = (8, 8)

    #: What its session says first at :data:`AT`, before anything is
    #: opened: where the run stands, the hash class of its site, and that a
    #: verdict of a run covers every site.
    FIRST = ("hopper run at ((8, 63, 8), (10, 64, 11)), facing south, on "
             "minecraft:stone: hash class 1; it holds no dust and no "
             "piston, so a verdict of it covers every site")

    #: What it says right after its result at :data:`AT`.
    USE = ("put items in the hopper at (8, 64, 8) from above: they come out "
           "in the chest at (10, 64, 11), one each 8 game ticks")

    def setUp(self):
        super().setUp()
        self.verdicts.update(run_verdicts(HopperRun(casing=STONE).circuit()))

    def run_example(self, directory, **arguments) -> tuple:
        """``hopper_run.run`` over the world at ``directory``: what it
        returned and what it printed."""
        printed: list = []
        found = hopper_run.run(directory, *self.AT, out=printed.append,
                               **arguments)
        return found, printed

    def main(self, *argv) -> tuple:
        """``hopper_run.main(argv)``: its exit status, and what it printed
        to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            code = hopper_run.main(list(argv))
        return code, said.getvalue(), err.getvalue()

    def said(self, found, last: str) -> list:
        """What a session at :data:`AT` that wrote the run says, line for
        line: where it stands and its hash class (:data:`FIRST`), the
        result described, where items go in and come out (:data:`USE`),
        the aftercare's report, the blocks the session changed, and
        ``last``, what was saved. The example's own words, pinned as it
        writes them; the result's and the report's are the library's, read
        off the session ``found``."""
        return [self.FIRST, found["result"].describe(), self.USE,
                f"  {found['report']!r}", "the session changed 6 blocks",
                last]

    def assertLeftAsFound(self, directory, before):
        """Every region file and every entity file the bytes it held, and
        no worksite left in the world: nothing was saved, so the snapshot a
        write took went with it."""
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)
        self.assertEqual(sorted(after.entities), sorted(before.entities))
        for name in after.entities:
            self.assertTrue(after.entities[name] == before.entities[name],
                            name)
        self.assertFalse(os.path.exists(os.path.join(directory, "worksites")),
                         "no snapshot left behind")

    def test_its_session_is_the_lamp_switchs(self):
        """It lays through ``examples/lamp_switch.py``'s ``lay`` and exits
        by that example's ``exit_status``, so the worksite, the protected
        ring, the name guards, the take-out and the exit status are one
        implementation: ``run`` is one call of ``lay``, with a function
        making the run of its casing, its label, no doorstep -- nothing of
        it is worked by hand -- and ``use`` to say after its result,
        everything else handed on as given. ``lay`` makes the run only
        once the world and the name are checked, so an open world, as
        ``lay`` reads one, a name that is no plain name, and a write under
        a name whose directory somebody made by hand are each refused
        before a casing the run cannot stand on, given with it; and the
        directory made by hand is left as it was."""
        self.assertIs(hopper_run.lay, lamp_switch.lay)
        self.assertIs(hopper_run.exit_status, lamp_switch.exit_status)
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(hopper_run, "lay", recorded):
            found = hopper_run.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                casing="minecraft:glass", write=True, name="run-two",
                dimension="minecraft:the_nether", out=print)
        self.assertEqual(found, {"problems": []})
        (world, rule, x, z, keywords), = calls
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, HopperRun)
        self.assertEqual(rule(), HopperRun(casing="minecraft:glass"))
        self.assertEqual(keywords, {
            "label": "hopper run", "y": 70, "facing": "north",
            "mirrored": True, "write": True, "name": "run-two",
            "dimension": "minecraft:the_nether", "out": print,
            "then": hopper_run.use})
        directory, _ = self.scene()
        torch = ("--casing", "minecraft:torch")
        with mock.patch.object(lamp_switch, "world_is_open",
                               return_value=True):
            code, said, err = self.main(directory, "--at", "8", "8", *torch)
        self.assertEqual((code, said), (2, ""))
        self.assertIn("is open in Minecraft", err)
        self.assertNotIn("HopperRun refuses", err)
        code, said, err = self.main(directory, "--at", "8", "8", *torch,
                                    "--name", "a/b")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("error: the name is the worksite's directory under the "
                      "world's worksites, so a plain name such as "
                      "hopper-run, not 'a/b', which holds '/'", err)
        self.assertNotIn("HopperRun refuses", err)
        hand = os.path.join(os.path.abspath(directory), "worksites",
                            "hopper-run")
        os.makedirs(hand)
        code, said, err = self.main(directory, "--at", "8", "8", *torch,
                                    "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertIn(f"error: {hand} holds no manifest.json, so it is no "
                      f"worksite", err)
        self.assertNotIn("HopperRun refuses", err)
        self.assertEqual(os.listdir(hand), [])

    def test_the_name_it_offers_is_its_label_hyphenated(self):
        """Its default ``--name`` is its label hyphenated, ``hopper-run``,
        and a name that is no plain name is refused offering that, not the
        lamp switch's: ``lay`` offers the label of the session it runs."""
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append(keywords)
            return {"problems": []}

        with mock.patch.object(hopper_run, "lay", recorded):
            code, said, err = self.main("a world", "--at", "3", "4")
        self.assertEqual((code, said, err), (0, "", ""))
        keywords, = calls
        self.assertEqual(keywords["name"], "hopper-run")
        self.assertEqual(keywords["name"],
                         keywords["label"].replace(" ", "-"))
        directory, _ = self.scene()
        before = regions(directory)
        printed: list = []
        with self.assertRaises(NBTError) as caught:
            hopper_run.run(directory, *self.AT, name="a/b", write=True,
                           out=printed.append)
        self.assertEqual(
            str(caught.exception),
            "the name is the worksite's directory under the world's "
            "worksites, so a plain name such as hopper-run, not 'a/b', "
            "which holds '/'")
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
        self.assertLeftAsFound(directory, before)

    def test_a_write_lays_it_at_run_saves_and_accepts(self):
        """Saved and accepted, saying so last; its worksite over the run and
        four blocks round it, and its protected ring three to four blocks
        out, each strip named beside the run, as ``lay`` records them for
        the lamp switch. Read back from disk, the run stands as its rule
        says at rest and in play, each block entity the game's own text for
        its case; and a dry run over it, given its floor -- the ground at
        the intake's column is the intake now -- finds every cell standing
        and writes none, while one not given it plans the run a block
        higher, its casing course where the hoppers and the chest stand,
        which the writer refuses, exit 2, as ``API.md`` says it does: 6
        cells are taken, and ``overwrite=True`` is the way past them, which
        the example does not offer. The words are the writer's own, pinned
        as written."""
        directory, _ = self.scene()
        found, printed = self.run_example(directory, write=True)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        self.assertEqual(found["report"].machines, [])
        self.assertEqual(len(found["diff"]), 6)
        self.assertEqual(printed, self.said(
            found, "saved and accepted; Worksite.rollback(world, "
                   "'hopper-run') undoes it"))
        placed = found["result"].circuit
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        expected = held(placed, DATA_VERSION)
        self.assertEqual({cell: stored(back, cell) for cell in expected},
                         expected)
        with open(os.path.join(directory, "worksites", "hopper-run",
                               "manifest.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        self.assertIsNotNone(manifest.get("accepted"))
        self.assertEqual(manifest["box"], [4, 4, 14, 15])
        self.assertEqual(
            {name: zone["box"] for name, zone in manifest["zones"].items()},
            {"beside the run, north": [4, 59, 4, 14, 67, 5],
             "beside the run, south": [4, 59, 14, 14, 67, 15],
             "beside the run, west": [4, 59, 4, 5, 67, 15],
             "beside the run, east": [13, 59, 4, 14, 67, 15]})
        code, said, err = self.main(directory, "--at", "8", "8", "--y", "63")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("0 written, 12 already standing", said)
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8")
        self.assertEqual((code, said), (2, (
            "hopper run at ((8, 64, 8), (10, 65, 11)), facing south, on "
            "minecraft:stone: hash class 0; it holds no dust and no piston, "
            "so a verdict of it covers every site\n")))
        self.assertTrue(err.startswith(
            "error: machine 'hopper-run' cannot be written: 6 cells are "
            "taken, first: (8, 64, 8) holds minecraft:hopper[enabled=true,"
            "facing=south], where the machine needs minecraft:stone: pass "
            "overwrite=True to write over it"), err)
        after = regions(directory)
        self.assertEqual(sorted(after), sorted(before))
        for name in after:
            self.assertTrue(after[name] == before[name], name)

    def test_two_writes_encode_the_same_bytes(self):
        """A write through ``run`` and one through the command line's
        ``--write``, each over a scene of its own, save the same region
        bytes and no entity file; the command line says what ``run`` says,
        line for line, saved and accepted last, accepts its worksite and
        exits 0, so its ``--write`` reaches the session."""
        directory, _ = self.scene()
        _, printed = self.run_example(directory, write=True)
        self.assertEqual(printed[-1], "saved and accepted; Worksite.rollback("
                                      "world, 'hopper-run') undoes it")
        found = [regions(directory)]
        directory, _ = self.scene()
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said, "".join(f"{line}\n" for line in printed))
        with open(os.path.join(directory, "worksites", "hopper-run",
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        found.append(regions(directory))
        self.assertEqual(sorted(found[0]), sorted(found[1]))
        for name in found[0]:
            self.assertTrue(found[0][name] == found[1][name], name)
        self.assertEqual(found[0].entities, {})
        self.assertEqual(found[1].entities, {})

    def test_natural_cover_in_its_cells_is_taken_out_of_its_way(self):
        """Short grass standing in a hopper's cell is natural cover, which
        the session takes out of the run's way -- the writer's ``dig`` --
        rather than refusing the site: the run is laid as planned, the
        grass named among what was taken, its cell a hopper like the
        others."""
        directory, save = self.scene()
        cell = (8, 64, 9)
        save.set_block(*cell, "minecraft:short_grass")
        save.save()
        found, _ = self.run_example(directory)
        result = found["result"]
        self.assertEqual(found["problems"], [])
        self.assertEqual((result.written, result.already, result.removed),
                         (6, 6, {"minecraft:short_grass": 1}))
        change = found["diff"][cell]
        self.assertEqual((change.before.canonical(), change.after.canonical()),
                         (BlockState("minecraft:short_grass").canonical(),
                          BlockState.parse(SOUTH).canonical()))

    def test_a_lever_two_blocks_off_refuses_it_and_nothing_is_saved(self):
        """A lever of the world's two blocks north of the intake: a signal
        source the run does not own, within the two blocks a machine stands
        clear of one, since what passes between a machine and the world is
        not judged yet. Refused after the first line, with the reason on
        stderr: the world as it was, and the snapshot the write took taken
        out."""
        directory, save = self.scene()
        save.set_block(8, 64, 6, LEVER)
        save.save()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, said), (2, f"{self.FIRST}\n"))
        self.assertTrue(err.startswith(
            "error: machine 'hopper-run' would stand where a thing beside it "
            "is not its own to change, first: minecraft:lever[face=floor,"
            "facing=north,powered=false] at (8, 64, 6), a signal source or "
            "reader the machine does not own, 2 blocks from its hopper at "
            "(8, 64, 8)"), err)
        self.assertLeftAsFound(directory, before)

    def test_what_a_check_finds_is_saved_nowhere_and_exits_1(self):
        """What ``finish()`` lists checking the machine again is a problem,
        and keeps the build from the disk: exit 1, said last."""
        directory, _ = self.scene()
        before = regions(directory)
        fault = "machine 'hopper-run': (8, 64, 8) holds what nothing planned"
        with mock.patch.object(MachineMixin, "_machines_checked_again",
                               return_value=([fault], [], [])):
            code, said, err = self.main(directory, "--at", "8", "8",
                                        "--write")
        self.assertEqual((code, err), (1, ""))
        self.assertIn(f"\nFOUND: finish(): {fault}\n", said)
        self.assertTrue(said.endswith("\nnothing was saved (1 found)\n"),
                        said)
        self.assertLeftAsFound(directory, before)

    def test_a_save_that_loses_what_the_run_holds_is_left_unaccepted(self):
        """What reached the disk is read back with what the run's blocks
        hold, not block by block alone: a save that loses the chest's block
        entity, though every block reaches the disk, is not what was built.
        Exit 1, said with the rule's own complaint of the chest -- the
        library's words, pinned as written -- and the save left unaccepted
        beside its snapshot, the last line what undoes it."""
        directory, _ = self.scene()
        target = os.path.join(os.path.abspath(directory), "worksites",
                              "hopper-run")
        chest = (10, 64, 11)
        real = MinecraftSave.save

        def losing_the_chest(save, *args, **kwargs):
            """``save.save()``, its chunk losing the chest's block entity
            just before it is written."""
            tags = save.dimension().chunk(0, 0).data["block_entities"]
            tags[:] = [tag for tag in tags if tag["id"] != "minecraft:chest"]
            return real(save, *args, **kwargs)

        with mock.patch.object(MinecraftSave, "save", losing_the_chest):
            code, said, err = self.main(directory, "--at", "8", "8",
                                        "--write")
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(said.splitlines()[-2:], [
            "FOUND: what reached the disk is not what was built: "
            "(10, 64, 11): minecraft:chest[facing=north,type=single,"
            "waterlogged=false] holds no minecraft:chest block entity, which "
            "its rule keeps there",
            f"{target} stays, not accepted: Worksite.rollback(world, "
            f"'hopper-run') puts back what was saved"])
        with open(os.path.join(target, "manifest.json"),
                  encoding="utf-8") as handle:
            self.assertIsNone(json.load(handle)["accepted"])
        back = MinecraftSave.load(directory)
        self.assertEqual(back.get_block(*chest).canonical(),
                         BlockState.parse(CHEST).canonical())
        self.assertIsNone(stored(back, chest))

    def test_a_save_over_a_played_run_is_held_to_how_it_was_left(self):
        """What reached the disk is held to how the session left the run,
        not to its rule at rest. Laid over a run standing as it was played
        -- its second hopper holding an iron ingot mid-cooldown, as the game
        stores one (``hopper.cooldown`` in ``fixtures/contents.json``) -- a
        session writes nothing, keeps that hopper as it stood, and saves
        and accepts: the disk holds the game's text for that hopper still,
        which the rule's own reading at rest names as other than its rule's
        there and nowhere else -- so the read-back held the disk to what
        the session left, and not to the rule at rest."""
        directory, _ = self.scene()
        self.run_example(directory, write=True)
        save = MinecraftSave.load(directory)
        hopper = (8, 64, 9)
        played = parse_snbt(vendored("hopper.cooldown", DATA_VERSION))
        for tag in save.dimension().chunk(0, 0).data["block_entities"]:
            if (tag["x"], tag["y"], tag["z"]) == hopper:
                tag.update(played)
        save.save()
        found, printed = self.run_example(directory, y=63, write=True,
                                          name="run-two")
        result = found["result"]
        self.assertEqual((result.written, result.already, result.kept),
                         (0, 12, 1))
        self.assertEqual((found["problems"], found["saved"]), ([], True))
        self.assertEqual(printed[-1], "saved and accepted; Worksite.rollback("
                                      "world, 'run-two') undoes it")
        back = MinecraftSave.load(directory)
        self.assertEqual(stored(back, hopper),
                         vendored("hopper.cooldown", DATA_VERSION))
        complaints = result.circuit.verify(back, at_rest=True)
        self.assertEqual(len(complaints), 1, complaints)
        self.assertTrue(complaints[0].startswith("(8, 64, 9): "), complaints)

    def test_a_seamed_site_says_a_verdict_of_it_covers_every_site(self):
        """At a site whose footprint crosses a hash seam -- the intake's
        column (0, -6) -- the first line says, as at an interior site, that
        the run holds no dust and no piston, so a verdict of it covers every
        site, and names no shift to move by, as a lamp switch's does; and
        the verdict covers it: it is laid at ``run``."""
        self.assertFalse(hash_class((0, 63, -6), (3, 2, 4)).interior)
        directory, _ = self.scene()
        printed: list = []
        found = hopper_run.run(directory, 0, -6, out=printed.append)
        self.assertEqual(printed[0], (
            "hopper run at ((0, 63, -6), (2, 64, -3)), facing south, on "
            "minecraft:stone: hash seamed, residue 0xff11b; it holds no dust "
            "and no piston, so a verdict of it covers every site"))
        self.assertEqual((found["result"].proof.level, found["problems"]),
                         ("run", []))

    def test_its_options_reach_the_rule_its_frame_and_its_name(self):
        """``--facing``, ``--mirrored``, ``--casing`` and ``--name`` reach
        the run, its frame and its name, and the first line says them: a
        run in glass is another layout, which nothing has run, so the
        default proof refuses it, saying how to run it. A casing the run
        cannot stand on is refused in the rule's own words before anything
        is said, and a name that is no plain name by the lamp switch's own
        guard; each leaves the world as it was found."""
        directory, _ = self.scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--facing",
                                    "west", "--mirrored", "--casing",
                                    "minecraft:glass", "--name", "glass-run",
                                    "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said, "hopper run at ((5, 63, 6), (8, 64, 8)), "
                               "facing west mirrored, on minecraft:glass: "
                               "hash class 12; it holds no dust and no "
                               "piston, so a verdict of it covers every "
                               "site\n")
        self.assertIn("error: machine 'glass-run' has not been run in the "
                      "game as it would stand here -- static, 26.4.1: nothing "
                      "here has run this layout in the game", err)
        self.assertLeftAsFound(directory, before)
        for argv, words in (
                (("--casing", "minecraft:torch"),
                 "error: HopperRun refuses casing=minecraft:torch: it stands "
                 "only where the block under it holds it"),
                (("--name", "a/b"),
                 "error: the name is the worksite's directory under the "
                 "world's worksites, so a plain name such as hopper-run, "
                 "not 'a/b', which holds '/'")):
            with self.subTest(argv=argv):
                code, said, err = self.main(directory, "--at", "8", "8",
                                            *argv, "--write")
                self.assertEqual((code, said), (2, ""))
                self.assertIn(words, err)
                self.assertLeftAsFound(directory, before)


def turn_words(facing: str, mirrored: bool) -> str:
    """A turn and hand as a proof says them: ``facing west mirrored``."""
    return f"facing {facing}" + (" mirrored" if mirrored else "")


def cells_size(placed: Circuit) -> tuple:
    """The size of a placed circuit's cells' box, as a site is classed."""
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


class ShippedTests(MachineSceneCase):
    """The writer over the shipped ``proven.py``, nothing patched: what the
    game answered for the run and its twin, which
    ``fixtures/machines/itemways.json`` vendors and the shipped table is
    composed from. The run is written in each of the eight frames at its
    default proof, ``run, 26.4.1`` -- at an interior site and at a seamed one
    alike, since it holds no dust and no piston -- and so by the example;
    the twin, which the game failed in every frame, is refused as failed
    whatever ``proof=`` says, and nothing is written. The run's vendored
    measures, copies and wakes are ``tests/test_item_runs.py``'s. What a
    proof and a refusal say is this library's own text, pinned as written;
    the verdicts and the failure they quote are the game's.

    Shown on a scratch copy: the shipped table as it stood before the
    game's run of the itemways family, holding no verdict of the run,
    fails every test here, and the twin's verdict at one frame made a
    pass fails the twin's."""

    RUN = HopperRun(casing=STONE)

    #: Where the frames are laid in a scene, as ``WriteTests`` lays them:
    #: room for the run every way.
    AT = WriteTests.AT

    def test_every_frame_is_written_at_run_26_4_1(self):
        """Each of the eight frames, at an interior site of a 26.4 scene,
        is written by ``Builder.machine`` at its default proof: its lookup
        in the shipped table is ``run, 26.4.1``, the verdict for that turn
        and hand covering every class -- this site's among them -- and
        every site alike, the run passing its one scenario, ``carry``; its
        five hoppers and its chest written on the scene's own stone, each
        with its block entity. And the run laid at a site whose footprint
        crosses a hash seam is ``run, 26.4.1`` too, the verdict not being
        positional."""
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = self.RUN.turned(frame)
                index = site_class(placed.corner(), cells_size(placed))
                self.assertIsNotNone(index, "an interior site")
                result = Builder(save).machine(placed)
                found = result.proof
                self.assertEqual(
                    (found.level, found.game, found.facing, found.mirrored,
                     found.digest, found.site_class, found.classes,
                     found.scenarios, found.failed),
                    ("run", "26.4.1", frame.facing, frame.mirrored,
                     LAYOUT_DIGEST, index, 256, ("carry",), None), str(found))
                self.assertTrue(str(found).startswith(
                    f"run, 26.4.1: the game ran this exact layout "
                    f"{turn_words(frame.facing, frame.mirrored)}, at every "
                    f"site alike, "), str(found))
                self.assertEqual(
                    (result.written, result.already, result.block_entities,
                     result.entities), (6, 6, 6, 0))
        seamed = self.RUN.at(0, 63, -6)
        self.assertFalse(hash_class(seamed.corner(),
                                    cells_size(seamed)).interior)
        _, save = self.scene()
        found = Builder(save).machine(seamed).proof
        self.assertEqual((found.level, found.game, found.site_class),
                         ("run", "26.4.1", None), str(found))

    def test_the_examples_write_is_at_run_26_4_1(self):
        """``examples/hopper_run.py`` writes the run at its default proof,
        which the shipped table gives as ``run, 26.4.1`` at its site of class
        1; it prints that proof, finds nothing, saves and accepts, and the
        run read back from disk stands as its rule says at rest and in
        play."""
        directory, _ = self.scene()
        printed: list = []
        found = hopper_run.run(directory, *ExampleTests.AT, write=True,
                               out=printed.append)
        proof = found["result"].proof
        self.assertEqual((proof.level, proof.game, proof.site_class,
                          proof.classes), ("run", "26.4.1", 1, 256))
        self.assertTrue(str(proof).startswith(
            "run, 26.4.1: the game ran this exact layout facing south, at "
            "every site alike, "), str(proof))
        self.assertTrue(any(f"\nproof: {proof}\n" in said for said in printed),
                        "describe() prints the proof line")
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        placed = found["result"].circuit
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])

    def test_its_familys_fixture_holds_its_twenty_four_cases(self):
        """The catalog entry's family is the fixture the game's run
        vendored: twenty-four cases, the run, its cross-run and its twin in
        each of the eight frames, in the fixture's order -- by rule name,
        then the frames -- on the three layouts they lay, each the scenario
        the rule asks today, ``carry``, for the game the shipped table
        names. The cross-run is the run on andesite, ``cross()``, the
        second member of stone's casing class: its class digest is the
        run's and its layout digest is not, and its record carries the
        run's class digest unturned and as placed at every frame. And the
        shipped table, composed from every vendored family, answers for all
        three layouts as the fixture does, the twin failing at every frame.

        Shown before the game's run of phase 3: the fixture holding the run
        and its twin alone, sixteen cases on two pins, fails the pins and
        the records here."""
        rerun = ("to run the family again: python tools/probe_machines.py "
                 "--version 26.4.1 --rule HopperRun")
        entry, = [found for found in catalog.RULES
                  if found.rule == "HopperRun"]
        fixture = os.path.join(_ROOT, "fixtures", "machines",
                               f"{entry.family}.json")
        self.assertEqual(entry.family, "itemways")
        table, records = read_verdicts(fixture), read_cases(fixture)
        made, twin = self.RUN.circuit(), self.RUN.twin()
        self.assertEqual(self.RUN.cross(), BlockState("minecraft:andesite"))
        crossed = HopperRun(casing=self.RUN.cross()).circuit()
        self.assertEqual([(case[0], case[1].layout_digest(), case[3])
                          for case in self.RUN.cases()],
                         [("hopper_run", made.layout_digest(), "pass"),
                          ("hopper_run_twin", twin.layout_digest(), "fail"),
                          ("hopper_run_cross", crossed.layout_digest(),
                           "pass")])
        pins = {"hopper_run": LAYOUT_DIGEST,
                "hopper_run_cross": crossed.layout_digest(),
                "hopper_run_twin": TWIN_DIGEST}
        self.assertEqual((made.layout_digest(), twin.layout_digest()),
                         (LAYOUT_DIGEST, TWIN_DIGEST))
        self.assertEqual(len(set(pins.values())), 3)
        self.assertEqual(crossed.class_digest(), made.class_digest())
        self.assertEqual(sorted(table), sorted(pins.values()), rerun)
        self.assertEqual(len(records), 24, rerun)
        self.assertEqual(
            [(record.rule, record.facing, record.mirrored,
              record.scenario_name) for record in records],
            [(rule, facing, mirrored, "carry")
             for rule in ("hopper_run", "hopper_run_cross", "hopper_run_twin")
             for facing, mirrored in FRAMES], rerun)
        asked = self.RUN.scenarios()[0].digest()
        self.assertEqual(asked, CARRY_DIGEST)
        circuits = {"hopper_run": made, "hopper_run_cross": crossed,
                    "hopper_run_twin": twin}
        for record in records:
            with self.subTest(rule=record.rule, facing=record.facing,
                              mirrored=record.mirrored):
                self.assertEqual(record.pin, pins[record.rule], rerun)
                self.assertEqual(record.scenario, asked, rerun)
                self.assertEqual(record.game, proven.GAME_VERSION)
                laid = circuits[record.rule]
                turned = laid.turned(Frame((0, 0, 0), record.facing,
                                           mirrored=record.mirrored))
                self.assertEqual(record.placed, turned.placed_digest(), rerun)
                self.assertEqual(
                    (record.klass, record.placed_class),
                    (laid.class_digest(), turned.placed_class_digest()),
                    rerun)
        outcomes = {"hopper_run": "pass", "hopper_run_cross": "pass",
                    "hopper_run_twin": "fail"}
        for rule, pin in pins.items():
            with self.subTest(rule=rule):
                self.assertEqual([(verdict.facing, verdict.mirrored)
                                  for verdict in table[pin]], list(FRAMES))
                self.assertEqual({(verdict.rule, verdict.outcome)
                                  for verdict in table[pin]},
                                 {(rule, outcomes[rule])})
                self.assertEqual(proven.VERDICTS.get(pin), table[pin],
                                 "the shipped table answers as the fixture")
        self.assertEqual((proven.GAME_VERSION, proven.DATA_VERSION),
                         ("26.4.1", DATA_VERSION))

    def test_the_twin_is_refused_as_failed_whatever_proof_says(self):
        """In each of the eight frames, at each of the five proof levels --
        ``static``, which says nothing ran, among them -- the twin is
        refused with the game's own failure, its chest still empty when the
        first item was to have reached it: the failure the shipped verdict
        at that frame holds, said in the cells its scenario was written
        in, and the one fault. Nothing is written."""
        twin = self.RUN.twin()
        directory, save = self.scene()
        b = Builder(save)
        before = regions(directory)
        drawn = b.rng.getstate()
        for frame in frames(self.AT):
            shipped = verdict_for(twin.layout_digest(), frame.facing,
                                  frame.mirrored)
            self.assertIsNotNone(shipped, "the twin's verdict at this frame")
            self.assertEqual((shipped.outcome, shipped.rule),
                             ("fail", "hopper_run_twin"))
            self.assertTrue(shipped.failed.startswith(
                f"carry: first_in_chest at {HopperRun.CHEST} asked holds 1 "
                f"{CARGO}, found holds 0 {CARGO}"), shipped.failed)
            placed = twin.turned(frame)
            for level in PROOF_LEVELS:
                with self.subTest(frame=frame, proof=level):
                    with self.assertRaises(Refused) as caught:
                        b.machine(placed, proof=level)
                    self.assertTrue(str(caught.exception).startswith(
                        f"machine 'hopper run, corner turned away' failed in "
                        f"the game: {shipped.failed}. The layout does not do "
                        f"what its rule says"), str(caught.exception))
                    self.assertEqual(caught.exception.faults,
                                     [shipped.failed])
                    self.assertNothingWritten(directory, save, b,
                                              before=before, drawn=drawn)


if __name__ == "__main__":
    unittest.main()
