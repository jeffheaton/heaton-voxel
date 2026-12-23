"""Tests for craft.build.machines.pistons: ``RetractableBridge``, the phase-3
rule, and its twin.

A retractable bridge is a sticky piston lifting one block into the gap of a
walkway and pulling it back, fed by a floor lever through one dot of dust
and a block of casing; its twin is the same parts with a piston that is not
sticky, built to fail. What it lays is written out here literally -- its
nine cells, its port, net, volume and stroke, its layout text and digest,
its scenario -- never read back from the code under test, so a change to
any of them, which reruns its family in the game, fails here by name.

* ``RuleTests`` hold the rule: its cells against the table of its
  docstring, the dust a dot at power 0; its port, net, volume, stroke and
  casing marks, the five casing cells in the role ``line`` and the deck in
  ``leaf``; the twin differing in the piston's block alone; every refusal
  of a casing and of a deck, each in its words and the first that applies
  said -- the roles' rows, then the bridge's own row for each (a casing
  that conducts, a deck with a full top) -- and the blocks it takes:
  stone, stone bricks and planks as casing, glass refused as casing and
  taken as deck, and obsidian, slime, a chest, sand and a bottom stair
  refused as deck; its span; its value semantics; and its scenario,
  ``toggle``, step for step, with its two poses and its cases as the probe
  reads them.
* ``FrameTests`` hold its eight frames: each lays the local cells through
  the frame, one row up, with the frame's turn of each state, its port,
  net, volume and stroke moving with them; the eight are eight layouts and
  one layout digest; the identity of the layout text,
  ``schematic_digest(c.to_schematic(5141)) == c.layout_digest()``
  unplaced and ``placed_digest()`` placed; the schematic route laying the
  layout the circuit's own turn places, each case positional; and the feed
  by the static signal model, which is the oracle here and says so: with
  the lever on, the piston's cell reads 15 from the feed's side alone, and
  the five cells its quasi-connectivity reads beside and over the deck's
  home read 0.

* ``MotionTests`` hold what moves and who crosses: the motion check of the
  rule alone, no fault, its stroke at rest and ``swept`` the deck's home
  and the deck's cell; of the twin, the one fault, its stroke not coming
  back; and ``crossing`` over stone scenes cut by a trench across the
  walkway three wide, the deck's own column left for the bridge to take:
  ``[]`` in all eight frames; a block over the far bank, so nobody reaches
  it with the deck out, the first fault -- the far bank is a cell of the
  machine, laid by the plan whatever stands there, so the way to take it
  from a walker is to fill the room over it; slabs laid in the trench
  beside the gap, which bridge it at rest, the second -- the gap itself is
  the machine's to keep clear, laid as air, so nothing laid in it is read;
  a trench one wide, whose ground beside the lever's block is a way round
  the gap, the second; flat stone, the second; a block over the near bank,
  where nobody stands to start, the first and nothing more; an iron door
  nothing opens over the near bank, which a walk steps out through and
  never back in, so the far bank is reached and stranded, the first; a box
  over chunks that are not there, an ``NBTError`` naming them, and over a
  chunk only partly generated, one naming it and its status; and anything
  but a placed circuit of the value, an ``NBTError``.
* ``WriteTests`` hold ``Builder.machine`` writing it, under patched
  verdict, play and class tables, in two frames, standing in the open
  over the scene's stone so that its box holds its own nine cells and
  nothing else: written at ``run``, nine cells written; ``finish()``
  changes no cell of it and finds nothing; ``verify`` at rest and in play
  says nothing; read back through ``Circuit.read`` it is its layout, its
  piston a ``Part.piston`` and no stroke declared, since a read cannot know
  what a piston was declared to move, and with one cell moved it is
  another layout; and at the default proof with no verdict it is refused
  in the proof's own words, nothing written.
* ``ExampleTests`` hold ``examples/retractable_bridge.py`` on the trench
  scene, under a patched table of the bridge's verdicts: its session is
  the lamp switch's ``lay``, its default ``--name`` its label hyphenated;
  a dry run exits 0 and leaves the world's files byte for byte; ``--write``
  saves and accepts, and read back from disk the bridge stands as its rule
  says and the crossing still holds; ``--deck minecraft:obsidian`` exits
  2 in the rule's words; on flat stone the crossing does not hold, exit 2,
  nothing saved; and the line after its result names the lever's and the
  deck's world cells.

* ``ShippedTests`` hold what the game answered for the bridge, read from
  the shipped ``proven.py`` and its family's fixture,
  ``fixtures/machines/pistons.json``, which the game's run of 2026-11-29
  wrote and its run in 26.4 wrote again, nothing patched: ``run, 26.4.1``
  in every frame at interior sites of hash classes 0, 137 and 255, and
  ``static`` at a seamed residue it did not run at, naming the shifts;
  the twin failed in every frame and every copy, at the deck's cell after
  ``retracted``; ``extended`` and ``retracted`` each an ``int``, 3, in
  all eight frames, every copy held and the wake changing nothing; and
  the rule's declared stroke against the travels each record shows, its
  piston extending by the pose ``out`` and, since it declares its return,
  retracting by ``back``.

The writer's and the example's tests patch the verdict table, so the
shipped one, which a rerun of the family moves, is read only by
``ShippedTests``. The
words of every refusal are this library's own text, pinned as written;
which blocks are refused is the generated facts', each test saying which
row.
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import pickle
import sys
import types
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
sys.path.insert(0, os.path.join(_ROOT, "examples"))

import lamp_switch  # noqa: E402
import retractable_bridge  # noqa: E402

from heaton_voxel.blocks import (  # noqa: E402
    BLOCK_BIOMES_DATA_VERSION,
    BlockState,
)
from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines import pistons, proven  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    Net,
    Port,
    Stroke,
)
from heaton_voxel.craft.build.machines.pistons import (  # noqa: E402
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
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.proof import proof_of  # noqa: E402
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    MotionCheck,
    motion_check,
)
from heaton_voxel.craft.errors import IllegalBlock, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.style import FROM_PALETTE, Material, Mix  # noqa: E402
from heaton_voxel.nbt import NBTError, TagString  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from tests.machine_scene import FLOOR, MachineSceneCase, regions  # noqa: E402
from tests.test_blocks import SequenceAssertions  # noqa: E402

#: Where a placement is laid: no origin is special.
ORIGIN = (-41, 70, 12)

#: The DataVersion its schematics are written at: 26.4's.
DATA_VERSION = 5141

STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"
STICKY = "minecraft:sticky_piston[extended=false,facing=up]"
PLAIN = "minecraft:piston[extended=false,facing=up]"
DOT = ("minecraft:redstone_wire[east=none,north=none,power=0,south=none,"
       "west=none]")
LEVER_OFF = "minecraft:lever[face=floor,facing=north,powered=false]"

def _status_key(chunk) -> str:
    """The key a chunk's status is stored under: ``status`` from 26.4's
    MoveNoiseBiomesFix (DataVersion 5116) and ``Status`` before it, as the
    reader reads it by the chunk's own DataVersion."""
    return ("status" if int(chunk.data["DataVersion"])
            >= BLOCK_BIOMES_DATA_VERSION else "Status")


#: The named cells, local (across, up, out), designed facing south.
DECK, HOME, PISTON = (0, -1, 0), (0, -2, 0), (0, -3, 0)
FEED, DUST, LEVER = (1, -3, 0), (1, -2, 0), (1, 0, 0)
STAND, FAR = (0, -1, -1), (0, -1, 1)

#: The five casing cells: the feed, the lever's block, the near bank's two
#: and the far bank.
CASING = (FEED, (1, -1, 0), (0, -1, -2), STAND, FAR)


def local_cells(casing: str = STONE, deck: str = SMOOTH,
                piston: str = STICKY) -> dict:
    """The nine local cells of the bridge's table, as state text."""
    cells = {cell: casing for cell in CASING}
    cells.update({PISTON: piston, HOME: deck, DUST: DOT, LEVER: LEVER_OFF})
    return cells


#: The layout text of the bridge on stone with a smooth-stone deck, written
#: out by hand from the table: format 1, size 2 x 4 x 4, every cell less
#: the box's low corner (0, -3, -2), in (y, z, x) order.
LAYOUT_TEXT = "".join([
    "heaton-voxel circuit layout 1\n",
    "size 2 4 4\n",
    f"0 0 2 {STICKY}\n",
    f"1 0 2 {STONE}\n",
    f"0 1 2 {SMOOTH}\n",
    f"1 1 2 {DOT}\n",
    f"0 2 0 {STONE}\n",
    f"0 2 1 {STONE}\n",
    f"1 2 2 {STONE}\n",
    f"0 2 3 {STONE}\n",
    f"1 3 2 {LEVER_OFF}\n",
])

#: What the game's verdicts for it will be pinned to, and its twin's. A
#: change to either reruns the pistons family in the game.
LAYOUT_DIGEST = ("92bd92f1c45a747ead81d4cfffc629c9"
                 "72e46290af6f8318960ed619afcc3e65")
TWIN_DIGEST = ("34bd7753a95a5a1517c8a9d802834f43"
               "95a70c46e75cad1e58cbe1a2d627fae5")

#: The digest of toggle's steps for a smooth-stone deck
#: (``Scenario.digest``): a change to the scenario reruns the family too.
TOGGLE_DIGEST = ("27e913320942e8e29ff0bfd690e384ce"
                 "25fea49c78a14acf1454761b0f28fb05")


def toggle(deck: str = SMOOTH) -> Scenario:
    """The bridge's one scenario, written out again by hand, step for
    step, from ``RetractableBridge.scenarios``' docstring: at rest and
    woken; the lever pulled and, a tick on, the deck's cell a moving
    piston; still within 20 ticks, the deck out and the piston extended;
    the lever pushed back and still within 20, the deck's cell air, the
    deck home and every state as at rest."""
    return Scenario("toggle", (
        Snapshot("rest"), Wake(), Unchanged("rest"),
        Use(LEVER), Wait(1), Snapshot("mid"),
        Expect(DECK, block="minecraft:moving_piston"),
        Still(timeout=20, name="extended"),
        Expect(DECK, block=deck), Expect(PISTON, {"extended": "true"}),
        Snapshot("out"),
        Use(LEVER), Still(timeout=20, name="retracted"),
        Expect(DECK, block="minecraft:air"), Expect(HOME, block=deck),
        Unchanged("rest", name="restored"), Snapshot("back"),
    ))


def texts(cells) -> list:
    """``{cell: BlockState}`` as sorted ``(cell, text)`` pairs."""
    return sorted((cell, str(state)) for cell, state in cells.items())


def frames(origin=ORIGIN) -> list:
    """The eight frames, each with its origin the floor block ``origin``."""
    return [Frame(origin, facing, mirrored=mirrored)
            for facing, mirrored in FRAMES]


def bridge(casing=STONE, deck=SMOOTH, span=1) -> RetractableBridge:
    return RetractableBridge(span, casing=casing, deck=deck)


class RuleTests(SequenceAssertions):
    """The rule as a value: what it lays, what it refuses, what it asks.

    The words of every refusal are this library's own text, pinned here as
    written; which blocks it refuses is the generated facts', each test
    saying which row."""

    BRIDGE = bridge()

    def refused(self, words: str, **given):
        """Assert ``RetractableBridge(**given)`` is an ``NBTError`` in
        exactly ``words``."""
        given.setdefault("casing", STONE)
        given.setdefault("deck", SMOOTH)
        with self.assertRaises(NBTError) as caught:
            RetractableBridge(**given)
        self.assertEqual(str(caught.exception), words)

    # -- what it lays --------------------------------------------------------

    def test_the_bridge_lays_the_nine_cells_of_its_table(self):
        made = self.BRIDGE.circuit()
        self.assertIsInstance(made, Circuit)
        self.assertIsNone(made.frame)
        self.assertEqual(made.name, "retractable bridge")
        self.assertEqual(len(made), 9)
        self.assertSequencesEqual(texts(made.blocks),
                                  sorted(local_cells().items()))
        self.assertEqual(dict(made.block_entities), {})
        self.assertEqual(dict(made.occupants), {})
        self.assertEqual(made.layout_format, 1)

    def test_its_layout_text_and_digest_are_pinned(self):
        """The layout text is this library's own text (``layout.py``'s
        format 1), pinned here by hand: what the game's verdicts for the
        bridge are keyed by."""
        made = self.BRIDGE.circuit()
        self.assertEqual(made.layout_text(), LAYOUT_TEXT)
        self.assertEqual(
            hashlib.sha256(LAYOUT_TEXT.encode("utf-8")).hexdigest(),
            LAYOUT_DIGEST)
        self.assertEqual(made.layout_digest(), LAYOUT_DIGEST)
        twin = self.BRIDGE.twin()
        self.assertEqual(twin.layout_text(),
                         LAYOUT_TEXT.replace(f"0 0 2 {STICKY}\n",
                                             f"0 0 2 {PLAIN}\n"))
        self.assertEqual(twin.layout_digest(), TWIN_DIGEST)

    def test_the_dust_is_a_dot_at_power_0(self):
        """A dot gives its power to the block it stands on and nothing
        sideways: all four sides ``none``, the game's own default, and its
        power 0 at rest."""
        dust = self.BRIDGE.circuit().blocks[DUST]
        self.assertEqual(dust.name, "minecraft:redstone_wire")
        self.assertEqual({side: dust.properties[side]
                          for side in ("north", "south", "west", "east")},
                         dict.fromkeys(("north", "south", "west", "east"),
                                       "none"))
        self.assertEqual(dust.properties["power"], "0")

    def test_its_port_net_volume_stroke_and_casing_marks(self):
        made = self.BRIDGE.circuit()
        self.assertEqual(dict(made.ports), {
            "switch": Port("switch", LEVER, "north", "hand", STAND)})
        self.assertEqual(made.nets, (Net("switch", (LEVER,), (PISTON,),
                                         None, "signal"),))
        self.assertEqual(dict(made.volume), {DECK: "sweep",
                                             (0, 0, 0): "access",
                                             (0, 1, 0): "access"})
        self.assertEqual(made.strokes, (Stroke("deck", PISTON, (HOME,),
                                               True),))
        self.assertEqual(made.stroke("deck").moves, (HOME,))
        self.assertEqual(made.casing, frozenset(CASING + (HOME,)))
        self.assertEqual(made.roles, {
            **dict.fromkeys(sorted(CASING), "line"), HOME: "leaf"})
        self.assertEqual(made.needs, ())
        self.assertFalse(made.destructive)
        # Placed on the floor block (0, 0, 0): local (a, u, o) at
        # (a, u + 1, o), so the box runs from the piston's row to the top of
        # the room a walker crosses in, and to the lever without the volume.
        placed = self.BRIDGE.at(0, 0, 0)
        self.assertEqual(placed.box(), ((0, -2, -2), (1, 2, 1)))
        self.assertEqual(placed.box(volume=False), ((0, -2, -2), (1, 1, 1)))

    def test_its_named_cells_are_the_parts_they_name(self):
        named = {"DECK": DECK, "HOME": HOME, "PISTON": PISTON, "FEED": FEED,
                 "DUST": DUST, "LEVER": LEVER, "STAND": STAND, "FAR": FAR}
        for name, cell in named.items():
            self.assertEqual(getattr(RetractableBridge, name), cell, name)
        self.assertEqual(RetractableBridge.SPANS, (1,))
        made = self.BRIDGE.circuit()
        self.assertEqual(str(made.blocks[RetractableBridge.PISTON]), STICKY)
        self.assertEqual(str(made.blocks[RetractableBridge.HOME]), SMOOTH)
        self.assertEqual(str(made.blocks[RetractableBridge.LEVER]),
                         LEVER_OFF)
        self.assertNotIn(RetractableBridge.DECK, made.blocks)
        self.assertEqual(made.ports["switch"].stand, RetractableBridge.STAND)
        # The deck rises from home into the deck cell, the arm's cell above
        # the piston, and the near bank meets it from the north.
        self.assertEqual(made.pose("deck")[DECK], BlockState(SMOOTH))
        self.assertEqual(made.pose("deck")[HOME].name,
                         "minecraft:piston_head")

    def test_the_twin_differs_in_the_pistons_block_alone(self):
        made, twin = self.BRIDGE.circuit(), self.BRIDGE.twin()
        self.assertEqual(twin.name, "retractable bridge, piston not sticky")
        self.assertIsNone(twin.frame)
        self.assertSequencesEqual(texts(twin.blocks),
                                  sorted(local_cells(piston=PLAIN).items()))
        self.assertEqual([cell for cell in made.blocks
                          if made.blocks[cell] != twin.blocks[cell]],
                         [PISTON])
        self.assertEqual(
            (twin.ports, twin.nets, twin.volume, twin.strokes, twin.casing,
             twin.roles),
            (made.ports, made.nets, made.volume, made.strokes, made.casing,
             made.roles))

    # -- what it takes and refuses as casing ---------------------------------

    def test_a_casing_that_carries_it_is_taken(self):
        """Stone, stone bricks and planks are conductors dust and a floor
        lever stand on; each is kept as its canonical state, however it is
        spelled."""
        for casing in (STONE, "minecraft:stone_bricks", "minecraft:oak_planks",
                       BlockState(STONE), (STONE, {})):
            with self.subTest(casing=casing):
                made = bridge(casing=casing)
                name = casing if isinstance(casing, str) else STONE
                self.assertEqual(made.casing, BlockState(name))
                for cell in CASING:
                    self.assertEqual(made.circuit().blocks[cell],
                                     BlockState(name))

    def test_a_casing_that_carries_no_signal_is_refused_by_its_own_row(self):
        """Glass and a top slab pass every row of the role ``line`` -- dust
        and a floor lever stand on them -- and conduct nothing
        (``Facts.conductor``), which the bridge's feed needs."""
        tail = ("it carries no signal, and the lever's power must pass "
                "through it to the dust and from the dust to the piston")
        self.refused(f"RetractableBridge refuses casing=minecraft:glass: "
                     f"{tail}", casing="minecraft:glass")
        self.refused(f"RetractableBridge refuses casing=minecraft:oak_slab"
                     f"[type=top,waterlogged=false]: {tail}",
                     casing="minecraft:oak_slab[type=top]")

    def test_a_casing_the_role_line_refuses_is_refused_in_its_words(self):
        """The rows of the role ``line`` (``casing.unfit``), in its words,
        each named in ``RetractableBridge``'s."""
        words = {
            "minecraft:air": "it is nothing to stand dust on",
            "minecraft:water": ("minecraft:water[level=0]",
                                "it holds fluid, which is nothing to stand "
                                "dust on"),
            "minecraft:oak_slab": (
                "minecraft:oak_slab[type=bottom,waterlogged=false]",
                "dust does not stand on it (RedstoneWireBlock.canSurviveOn: "
                "a sturdy top, or a hopper)"),
            "minecraft:hopper": (
                "minecraft:hopper[enabled=true,facing=down]",
                "a floor lever does not stand on it: it needs a full top"),
            "minecraft:redstone_block": ("it gives a signal of its own, which "
                                         "would power the line"),
            "minecraft:redstone_lamp": (
                "minecraft:redstone_lamp[lit=false]",
                "it reads a signal (RedstoneLampBlock), so powering the line "
                "would change it"),
            "minecraft:barrel": ("minecraft:barrel[facing=north,open=false]",
                                 "it holds a block entity"),
            "minecraft:sand": "it falls where nothing holds it up",
            "minecraft:grass_block": ("minecraft:grass_block[snowy=false]",
                                      "it changes by itself (it takes random "
                                      "ticks)"),
        }
        for casing, said in words.items():
            written, why = said if isinstance(said, tuple) else (casing, said)
            with self.subTest(casing=casing):
                self.refused(f"RetractableBridge refuses casing={written}: "
                             f"{why}", casing=casing)

    def test_the_roles_row_is_said_before_the_bridges_own(self):
        """A hopper conducts nothing and has no full top: the role's row,
        asked first, is the one said."""
        self.refused("RetractableBridge refuses casing=minecraft:hopper"
                     "[enabled=true,facing=down]: a floor lever does not "
                     "stand on it: it needs a full top",
                     casing="minecraft:hopper")

    def test_a_casing_that_is_no_plain_block_is_refused_as_parts_are(self):
        self.refused("RetractableBridge refuses casing=minecraft:slime_block: "
                     "Part.block takes a plain block -- casing, a carrier, a "
                     "floor, glass -- and minecraft:slime_block is not one: "
                     "use Part.slime", casing="minecraft:slime_block")

    # -- what it takes and refuses as deck -----------------------------------

    def test_a_deck_it_lifts_and_walks_on_is_taken(self):
        """Smooth stone, glass, a top slab, a top stair and a log: pushed
        and pulled, standing by themselves, and full on top."""
        for deck in (SMOOTH, "minecraft:glass", "minecraft:oak_slab[type=top]",
                     "minecraft:oak_stairs[half=top]", "minecraft:oak_log"):
            with self.subTest(deck=deck):
                made = bridge(deck=deck)
                self.assertEqual(made.circuit().blocks[HOME],
                                 BlockState.parse(deck).canonical())
        self.assertEqual(bridge(deck="minecraft:glass").deck,
                         BlockState("minecraft:glass"))

    def test_a_deck_with_no_full_top_is_refused_by_its_own_row(self):
        """A bottom stair and a bottom slab pass every row of the role
        ``leaf`` and are not full on top (``Facts.holds("up")``), which a
        walker crossing on the deck needs."""
        tail = "nobody walks on it: its top is not full"
        self.refused(f"RetractableBridge refuses deck=minecraft:oak_stairs"
                     f"[facing=north,half=bottom,shape=straight,"
                     f"waterlogged=false]: {tail}", deck="minecraft:oak_stairs")
        self.refused(f"RetractableBridge refuses deck=minecraft:oak_slab"
                     f"[type=bottom,waterlogged=false]: {tail}",
                     deck="minecraft:oak_slab")

    def test_a_deck_the_role_leaf_refuses_is_refused_in_its_words(self):
        """The rows of the role ``leaf`` (``casing.unfit``), in its words,
        each named as ``deck=``: obsidian a piston neither pushes nor pulls,
        slime and honey sticky, a chest a block entity, sand falling,
        bedrock unbreakable, a torch standing on what is under it."""
        words = {
            "minecraft:air": "it is nothing for the stroke to move",
            "minecraft:water": ("minecraft:water[level=0]",
                                "it holds fluid, which is nothing for the "
                                "stroke to move"),
            "minecraft:obsidian": ("a piston does not push and pull it: its "
                                   "push reaction is IMMOVEABLE "
                                   "(PushReaction)"),
            "minecraft:slime_block": ("it is sticky, and would carry what "
                                      "stands beside it"),
            "minecraft:honey_block": ("it is sticky, and would carry what "
                                      "stands beside it"),
            "minecraft:chest": (
                "minecraft:chest[facing=north,type=single,waterlogged=false]",
                "it holds a block entity"),
            "minecraft:sand": "it falls where nothing holds it up",
            "minecraft:bedrock": "no piston moves it: it is unbreakable",
            "minecraft:redstone_block": ("it gives a signal of its own, which "
                                         "the stroke would carry with it"),
            "minecraft:torch": ("it stands only where the block under it "
                                "holds it (block_facts.footing), and what the "
                                "stroke moves must stand by itself, wherever "
                                "it is moved"),
        }
        for deck, said in words.items():
            written, why = said if isinstance(said, tuple) else (deck, said)
            with self.subTest(deck=deck):
                self.refused(f"RetractableBridge refuses deck={written}: "
                             f"{why}", deck=deck)

    def test_the_casing_is_judged_before_the_deck(self):
        self.refused("RetractableBridge refuses casing=minecraft:glass: it "
                     "carries no signal, and the lever's power must pass "
                     "through it to the dust and from the dust to the piston",
                     casing="minecraft:glass", deck="minecraft:obsidian")

    # -- what is no block ----------------------------------------------------

    def test_a_palette_none_a_mix_a_material_or_no_block_is_refused(self):
        """Each of ``casing`` and ``deck`` is named at the call: the
        palette's sentinel, None, a Mix, a Material and anything that is no
        block are ``TypeError`` naming the argument, nothing read."""
        mix = Mix([(STONE, 1), ("minecraft:andesite", 1)])
        material = Material(STONE)
        for argument, stands in (("casing", "its lever, its dust and its "
                                            "feed stand on"),
                                 ("deck", "its piston lifts")):
            cases = {
                FROM_PALETTE: (f"RetractableBridge's {argument} is named at "
                               f"the call, not read from a Builder's palette: "
                               f"a machine has no material default, so pass "
                               f"the block's id"),
                None: (f"RetractableBridge's {argument} is None, which names "
                       f"no block: name the block {stands}, as "
                       f"{argument}='minecraft:stone'"),
                3: (f"RetractableBridge's {argument} is a block -- an id, a "
                    f"BlockState or (name, properties) -- not 3"),
            }
            # A tuple that is no (name, properties) pair is no block either,
            # refused in the bridge's words and never in keep's, which
            # offer a Mix or a Material the bridge refuses.
            for value in ((STONE,), (STONE, None, None), (3, None),
                          (STONE, 5)):
                cases[value] = (f"RetractableBridge's {argument} is a block "
                                f"-- an id, a BlockState or (name, "
                                f"properties) -- not {value!r}")
            for value, words in cases.items():
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        RetractableBridge(**{"casing": STONE, "deck": SMOOTH,
                                             argument: value})
                    self.assertEqual(str(caught.exception), words)
            for value, word in ((mix, "is a Mix"), (material,
                                                    "is a Material")):
                with self.subTest(argument=argument, value=value):
                    with self.assertRaises(TypeError) as caught:
                        RetractableBridge(**{"casing": STONE, "deck": SMOOTH,
                                             argument: value})
                    self.assertIn(word, str(caught.exception))
                    self.assertNotIn("a Mix of them",
                                     str(caught.exception))

    def test_a_block_the_game_lacks_or_text_that_does_not_parse(self):
        for argument in ("casing", "deck"):
            with self.subTest(argument=argument):
                with self.assertRaises(IllegalBlock):
                    RetractableBridge(**{"casing": STONE, "deck": SMOOTH,
                                         argument: "minecraft:stne"})
                with self.assertRaises(ValueError):
                    RetractableBridge(**{"casing": STONE, "deck": SMOOTH,
                                         argument: "minecraft:stone["})

    # -- its span ------------------------------------------------------------

    def test_it_is_built_at_span_1(self):
        self.assertEqual(self.BRIDGE.span, 1)
        self.assertEqual(bridge(span=1), self.BRIDGE)
        self.refused("RetractableBridge is built at span 1: a longer deck is "
                     "a bank of pistons, which comes with the piston doors "
                     "(M2)", span=2)
        self.refused("RetractableBridge is built at span 1: a longer deck is "
                     "a bank of pistons, which comes with the piston doors "
                     "(M2)", span=7)

    def test_a_span_that_is_no_whole_number_of_1_or_more_says_so(self):
        for span in (0, -1, 1.0, True, "1", None):
            with self.subTest(span=span):
                self.refused(f"RetractableBridge's span is a whole number of "
                             f"1 or more, the deck's length in blocks, not "
                             f"{span!r}", span=span)

    # -- a value -------------------------------------------------------------

    def test_equal_by_span_casing_and_deck_however_they_are_spelled(self):
        self.assertEqual(bridge(casing=BlockState(STONE),
                                deck=(SMOOTH, {})), self.BRIDGE)
        self.assertEqual(hash(bridge()), hash(self.BRIDGE))
        self.assertNotEqual(bridge(casing="minecraft:stone_bricks"),
                            self.BRIDGE)
        self.assertNotEqual(bridge(deck="minecraft:glass"), self.BRIDGE)
        self.assertNotEqual(self.BRIDGE, STONE)

    def test_equal_by_the_properties_of_casing_and_deck_too(self):
        log_x = bridge(casing="minecraft:oak_log[axis=x]")
        log = bridge(casing="minecraft:oak_log")
        self.assertNotEqual(log_x, log)
        self.assertEqual(len({log_x, log}), 2)
        self.assertEqual(log, bridge(casing="minecraft:oak_log[axis=y]"))
        bone_x = bridge(deck="minecraft:bone_block[axis=x]")
        bone_y = bridge(deck="minecraft:bone_block[axis=y]")
        self.assertNotEqual(bone_x, bone_y)
        self.assertEqual(len({bone_x, bone_y}), 2)
        self.assertEqual(bone_y, bridge(deck="minecraft:bone_block"))
        self.assertEqual(len({self.BRIDGE, bridge(), bridge(deck=STONE)}), 2)

    def test_its_repr_names_its_span_casing_and_deck(self):
        self.assertEqual(repr(self.BRIDGE),
                         "<RetractableBridge span=1 casing=minecraft:stone "
                         "deck=minecraft:smooth_stone>")

    def test_immutable_and_copied_as_itself(self):
        made = bridge()
        for name in ("span", "casing", "deck", "_memo"):
            with self.assertRaises(AttributeError):
                setattr(made, name, None)
            with self.assertRaises(AttributeError):
                delattr(made, name)
        self.assertIs(copy.copy(made), made)
        self.assertIs(copy.deepcopy(made), made)

    def test_a_pickle_rebuilds_it_through_its_constructor(self):
        made = bridge(deck="minecraft:glass")
        made.circuit()
        again = pickle.loads(pickle.dumps(made))
        self.assertEqual(again, made)
        self.assertEqual(again.circuit(), made.circuit())

    def test_its_circuits_are_built_once_a_value(self):
        self.assertIs(self.BRIDGE.circuit(), self.BRIDGE.circuit())
        self.assertIs(self.BRIDGE.twin(), self.BRIDGE.twin())

    def test_a_placement_is_the_circuits(self):
        frame = Frame(ORIGIN, "west", mirrored=True)
        self.assertEqual(self.BRIDGE.turned(frame),
                         self.BRIDGE.circuit().turned(frame))
        self.assertEqual(self.BRIDGE.at(*ORIGIN),
                         self.BRIDGE.circuit().at(*ORIGIN))
        x, y, z = ORIGIN
        # The origin is the floor block under the deck's cell, which is the
        # deck's cell itself: the floor course is up=-1.
        self.assertEqual(self.BRIDGE.at(*ORIGIN).world_cell(DECK), ORIGIN)
        self.assertEqual(self.BRIDGE.at(*ORIGIN).world_cell(PISTON),
                         (x, y - 2, z))

    def test_the_module_exports_the_rules(self):
        """The bridge and, beside it, the piston door: the module's rules
        and nothing else."""
        self.assertEqual(pistons.__all__, ["RetractableBridge", "PistonDoor"])

    # -- what the game is asked ----------------------------------------------

    def test_its_one_scenario_is_toggle_step_for_step(self):
        found, = self.BRIDGE.scenarios()
        self.assertEqual(found, toggle())
        self.assertEqual(found.steps, toggle().steps)
        self.assertEqual(found.digest(), TOGGLE_DIGEST)
        self.assertEqual(len(found.steps), 17)

    def test_its_poses_are_out_and_back_and_mid_is_none(self):
        """``out`` and ``back`` are taken in the tick a ``Still`` ends, so
        they are poses; ``mid`` is taken a tick after the pull, the machine
        moving, and is not."""
        found, = self.BRIDGE.scenarios()
        self.assertEqual(found.poses(), ((7, 10, "out"), (12, 16, "back")))
        self.assertNotIn("mid", [name for _, _, name in found.poses()])

    def test_the_game_is_asked_that_it_moves(self):
        """The step straight after ``mid`` holds the deck's cell a moving
        piston, so the ``Still`` behind it measures from a reading that
        shows the box moving."""
        steps = self.BRIDGE.scenarios()[0].steps
        mid = steps.index(Snapshot("mid"))
        self.assertEqual(steps[mid - 2:mid], (Use(LEVER), Wait(1)))
        self.assertEqual(steps[mid + 1],
                         Expect(DECK, block="minecraft:moving_piston"))
        self.assertIsInstance(steps[mid + 2], Still)
        self.assertEqual([step.name for step in steps
                          if isinstance(step, Still)],
                         ["extended", "retracted"])
        self.assertEqual([step.timeout for step in steps
                          if isinstance(step, Still)], [20, 20])

    def test_the_scenario_is_built_for_the_deck_it_names(self):
        glass = bridge(deck="minecraft:glass").scenarios()[0]
        self.assertEqual(glass, toggle("minecraft:glass"))
        self.assertNotEqual(glass, toggle())
        self.assertIs(bridge(casing="minecraft:stone_bricks").scenarios()[0],
                      self.BRIDGE.scenarios()[0])

    def test_its_cases_are_the_bridge_to_pass_and_the_twin_to_fail(self):
        """No cross case in phase 3: a bridge in another casing is
        ``static``."""
        cases = self.BRIDGE.cases()
        self.assertEqual([(case[0], case[3]) for case in cases],
                         [("retractable_bridge", "pass"),
                          ("retractable_bridge_twin", "fail")])
        self.assertEqual(cases[0][1], self.BRIDGE.circuit())
        self.assertEqual(cases[1][1], self.BRIDGE.twin())
        for case in cases:
            self.assertEqual(case[2], (toggle(),))


class FrameTests(SequenceAssertions):
    """The eight frames: each lays the rule's local cells through the
    frame, as its own layout, its port, net, volume and stroke going with
    them; the identity of the layout text in each; the schematic route
    agreeing with the circuit's own turn; and the feed by the static
    signal model in each."""

    BRIDGE = bridge()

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
        twin = self.BRIDGE.twin()
        for name, place, cells in (
                ("bridge", self.BRIDGE.turned, local_cells()),
                ("twin", twin.turned, local_cells(piston=PLAIN))):
            for frame in frames():
                with self.subTest(circuit=name, frame=frame):
                    placed = place(frame)
                    self.assertEqual(placed.frame, frame)
                    self.assertSequencesEqual(texts(placed.world_cells()),
                                              self.expected(frame, cells))

    def test_its_port_net_volume_and_stroke_go_with_it(self):
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.BRIDGE.turned(frame)

                def laid(cell, frame=frame):
                    x, y, z = frame.cell(*cell)
                    return (x, y + 1, z)

                self.assertEqual(placed.world_ports(), {
                    "switch": Port("switch", laid(LEVER),
                                   frame.heading("north"), "hand",
                                   laid(STAND))})
                self.assertEqual(placed.world_nets(), (
                    Net("switch", (laid(LEVER),), (laid(PISTON),), None,
                        "signal"),))
                self.assertEqual(placed.world_volume(), {
                    laid(DECK): "sweep", laid((0, 0, 0)): "access",
                    laid((0, 1, 0)): "access"})
                self.assertEqual(placed.world_strokes(), (
                    Stroke("deck", laid(PISTON), (laid(HOME),), True),))
                self.assertEqual(len(placed.claim()), 12)
                # The deck rises straight up in every frame.
                self.assertEqual(laid(DECK),
                                 tuple(a + b for a, b in
                                       zip(laid(HOME), (0, 1, 0))))

    def test_the_eight_frames_are_eight_layouts_and_one_layout_digest(self):
        """Its banks are two cells and one, so no turn of it is its mirror
        image: no two of the sixteen placed layouts, bridge and twin, are
        one, while each is the one layout its verdicts are keyed by, and
        the south frame's placed layout is that layout itself."""
        made = [self.BRIDGE.turned(frame).placed_digest()
                for frame in frames()]
        twin = [self.BRIDGE.twin().turned(frame).placed_digest()
                for frame in frames()]
        self.assertEqual(len(set(made)), 8)
        self.assertEqual(len(set(twin)), 8)
        self.assertEqual(set(made) & set(twin), set())
        self.assertEqual(made[0], LAYOUT_DIGEST)
        self.assertEqual(twin[0], TWIN_DIGEST)
        for frame in frames():
            with self.subTest(frame=frame):
                self.assertEqual(self.BRIDGE.turned(frame).layout_digest(),
                                 LAYOUT_DIGEST)
                self.assertEqual(self.BRIDGE.twin().turned(frame)
                                 .layout_digest(), TWIN_DIGEST)

    def test_the_identity_of_the_layout_text_in_eight_frames(self):
        """``schematic_digest(c.to_schematic(5141))`` is ``c.layout_digest()``
        unplaced and ``placed_digest()`` placed, in every frame, for the
        bridge and its twin: the digest a verdict is looked up by is the
        digest of the structure the game is given."""
        for rule in (self.BRIDGE.circuit(), self.BRIDGE.twin()):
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
        ``(0, 0, 0)`` at its cell ``(0, 3, 2)``: one case a frame, each
        pinned to the layout digest, its placed layout the circuit's own
        turn, and positional, since it holds dust and a piston."""
        for case_id, made, scenarios, expect in self.BRIDGE.cases():
            compiled = compile_cases(case_id, "pistons",
                                     made.to_schematic(DATA_VERSION),
                                     scenarios, origin=(0, 3, 2),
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

    def test_the_feed_reaches_the_piston_at_its_own_cell_alone(self):
        """By the static signal model -- the oracle here, which
        ``fixtures/redstone.json`` holds to the game; the game's own answer
        is the bridge's verdict -- in every frame: with the lever thrown and
        the circuit settled, the dot comes to 15; the piston's cell reads
        15 from the feed's side and 0 from every other side it reads (its
        face, the arm's cell, it never reads), and 0 from itself as its own
        neighbor below; each of the five cells its quasi-connectivity reads
        beside and over the deck's home reads 0. So the piston is powered
        with the lever on and not at rest."""
        sides = redstone.SIDES
        steps = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
                 "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}

        def beside(cell, side):
            return tuple(a + b for a, b in zip(cell, steps[side]))

        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.BRIDGE.turned(frame)
                cells = dict(placed.world_cells())
                lever = placed.world_cell(LEVER)
                piston = placed.world_cell(PISTON)
                feed = placed.world_cell(FEED)
                home = placed.world_cell(HOME)
                rest = PlanView.of(cells)
                self.assertIs(redstone.quasi_powered(rest, piston, "up"),
                              False)
                thrown = BlockState(cells[lever].name, {
                    **cells[lever].properties, "powered": "true"})
                settled = redstone.settle(rest, list(cells),
                                          forced={lever: thrown})
                states = dict(cells)
                states.update(settled.states)
                on = PlanView.of(states)
                self.assertEqual(
                    states[placed.world_cell(DUST)].properties["power"],
                    "15")
                reads = {side: redstone.signal(on, beside(piston, side),
                                               redstone.OPPOSITE[side])
                         for side in sides if side != "up"}
                fed = [side for side in sides if beside(piston, side) == feed]
                self.assertEqual(len(fed), 1)
                self.assertEqual(reads, {side: 15 if side == fed[0] else 0
                                         for side in reads})
                self.assertEqual(redstone.signal(on, piston, "up"), 0)
                quasi = {side: redstone.signal(on, beside(home, side),
                                               redstone.OPPOSITE[side])
                         for side in sides if side != "down"}
                self.assertEqual(quasi, dict.fromkeys(quasi, 0))
                self.assertEqual(len(quasi), 5)
                self.assertIs(redstone.quasi_powered(on, piston, "up"), True)


AIR = "minecraft:air"

#: The fault words of ``RetractableBridge.crossing``, this library's own.
NOBODY = "with the deck out nobody walks from {near} to {far} and back"
BRIDGED = ("at rest a walk crosses from {near} to {far} with no jump: the "
           "gap is bridged by what stands round it")


def dig_trench(save, placed, *, outs=(-1, 0, 1)) -> None:
    """Cut a trench one block deep across the walkway of ``placed``, in the
    walkway's floor course: every cell ``(across, -1, out)`` for across
    from -6 to 7 -- further either way than the two blocks ``crossing``
    walks beside the claim, so nothing walks round its ends inside the box
    -- and each ``out`` in ``outs``, but the deck's own column, which the
    bridge's sweep takes. Three wide by default, the near bank's cell
    beside the gap, the gap and the far bank's row, so no ground stands
    beside the lever's block on either bank; the heightmaps are rebuilt
    over it, as a build would leave them."""
    dug = [placed.world_cell((across, -1, out))
           for across in range(-6, 8) for out in outs
           if (across, out) != (0, 0)]
    for cell in dug:
        save.set_block(*cell, AIR)
    save.rebuild_heightmaps(min(dug), max(dug))


def bridge_verdicts(made: Circuit) -> dict:
    """A verdict table as a run of the game would ship one for ``made``,
    the bridge's unturned circuit: a pass of ``toggle`` at each of the
    eight frames over every interior hash class -- it holds dust and a
    piston, so every verdict of it is positional -- each pinned to the
    turned layout's own placed digest. What the writer's and the example's
    tests patch ``proven.VERDICTS`` with; no number of the game's is in
    it."""
    found = []
    for facing, mirrored in FRAMES:
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        found.append(proven.Verdict(
            facing=facing, mirrored=mirrored, outcome="pass",
            classes=proven.ALL_CLASSES, seams=frozenset(), positional=True,
            scenarios=("toggle",), scenario_digests=(TOGGLE_DIGEST,),
            failed=None, rule="retractable_bridge", family="pistons",
            placed=turned.placed_digest(), deterministic=True, launches=2,
            repeats=5, game=proven.GAME_VERSION,
            data_version=proven.DATA_VERSION))
    return {made.layout_digest(): tuple(found)}


class MotionTests(MachineSceneCase):
    """What moves, by the motion check, and who crosses, by
    ``RetractableBridge.crossing``, which reads the plan laid over the
    world: the same before the bridge is written and after."""

    BRIDGE = bridge()

    #: Where the scenes' bridges stand: their deck's cell, on the floor.
    AT = (8, FLOOR, 8)

    def crossing(self, frame=None, *, prepare=None) -> tuple:
        """``(faults, placed)``: the bridge placed by ``frame`` (facing
        south at :data:`AT` unless told) and ``crossing`` over a fresh
        scene, ``prepare(save, placed)`` having shaped it first."""
        placed = self.BRIDGE.turned(frame or Frame(self.AT, "south"))
        _, save = self.scene()
        if prepare is not None:
            prepare(save, placed)
        return self.BRIDGE.crossing(placed, save), placed

    @staticmethod
    def words(template: str, placed) -> str:
        return template.format(near=placed.world_cell(STAND),
                               far=placed.world_cell(FAR))

    def test_the_rule_alone_moves_what_it_declares(self):
        """No fault and nothing unjudged, the stroke ``deck`` at rest, and
        ``swept`` the cells its extension enters: the deck's home, the
        arm's cell, and the deck's cell the block lands in, in every
        frame."""
        for frame in frames():
            with self.subTest(frame=frame):
                placed = self.BRIDGE.turned(frame)
                self.assertEqual(motion_check(placed), MotionCheck(
                    (), (), ("motion",), (("deck", "rest"),),
                    frozenset({placed.world_cell(HOME),
                               placed.world_cell(DECK)})))

    def test_the_twin_does_not_come_back(self):
        """Not sticky, its piston leaves the deck block out as it retracts:
        the one fault, naming the deck's home, air where its rest has the
        deck block."""
        placed = self.BRIDGE.twin().at(*ORIGIN)
        found = motion_check(placed)
        self.assertEqual(found.faults, (
            f"stroke 'deck' does not come back as its rule declares: pulled "
            f"back, {placed.world_cell(HOME)} holds {AIR}, where its rest "
            f"has {SMOOTH}",))
        self.assertEqual(found.unjudged, ())

    def test_over_a_trench_three_wide_it_crosses_out_and_not_at_rest(self):
        """Over the trench, in every frame: with the deck out a walk
        crosses from the near bank to the far bank and back with no jump,
        and at rest it stops at the gap -- ``[]``, the same with the
        bridge written as before it."""
        for frame in frames(self.AT):
            with self.subTest(frame=frame):
                faults, _ = self.crossing(frame, prepare=dig_trench)
                self.assertEqual(faults, [])
        placed = self.BRIDGE.turned(Frame(self.AT, "south"))
        _, save = self.scene()
        dig_trench(save, placed)
        for cell in placed.world_volume():
            save.set_block(*cell, AIR)
        for cell, state in placed.world_cells().items():
            save.set_block(*cell, state)
        self.assertEqual(self.BRIDGE.crossing(placed, save), [])

    def test_nobody_reaching_the_far_bank_with_the_deck_out_is_the_first(
            self):
        """Stone filling the room over the far bank: with the deck out
        nobody stands there, so the first fault; at rest nobody crosses
        either, so not the second. (The far bank is a cell of the machine,
        laid by the plan whatever stands there: what keeps a walker from it
        is the room over it.)"""
        def blocked(save, placed):
            dig_trench(save, placed)
            save.set_block(*placed.world_cell((0, 0, 1)), STONE)

        faults, placed = self.crossing(prepare=blocked)
        self.assertEqual(faults, [self.words(NOBODY, placed)])

    def test_slabs_beside_the_gap_bridge_it_at_rest_the_second(self):
        """Bottom slabs laid in the trench beside the gap, from the near
        bank's row to the far bank's: at rest a walk steps down half a
        block onto them, round the gap and up half a block onto the far
        bank, so the second fault. (Nothing laid in the gap itself is read:
        the deck's cell is the machine's to keep clear, laid as air.)"""
        def slabs(save, placed):
            dig_trench(save, placed)
            for out in (-1, 0, 1):
                save.set_block(*placed.world_cell((-1, -1, out)),
                               "minecraft:stone_slab[type=bottom]")

        faults, placed = self.crossing(prepare=slabs)
        self.assertEqual(faults, [self.words(BRIDGED, placed)])
        _, save = self.scene()
        dig_trench(save, placed)
        save.set_block(*placed.world_cell(DECK),
                       "minecraft:stone_slab[type=bottom]")
        self.assertEqual(self.BRIDGE.crossing(placed, save), [])

    def test_the_lever_block_is_a_way_round_a_trench_one_wide(self):
        """A trench of the gap's row alone leaves ground on either side of
        the lever's block, which is the machine's own floor-course cell
        beside the gap, and a floor lever has no collision: a walk goes
        round the gap over it, the second fault. On flat stone, the
        second too."""
        def narrow(save, placed):
            dig_trench(save, placed, outs=(0,))

        for prepare in (narrow, None):
            with self.subTest(trench=prepare is not None):
                faults, placed = self.crossing(prepare=prepare)
                self.assertEqual(faults, [self.words(BRIDGED, placed)])

    def test_nobody_standing_on_the_near_bank_is_the_first_alone(self):
        """Stone over the near bank, inside the box: nobody stands there to
        start, so the first fault, and nothing said of the walk at rest,
        which could not cross either."""
        def blocked(save, placed):
            dig_trench(save, placed)
            save.set_block(*placed.world_cell((0, 0, -1)), STONE)

        faults, placed = self.crossing(prepare=blocked)
        self.assertEqual(faults, [self.words(NOBODY, placed)])

    def test_a_far_bank_reached_with_no_way_back_is_the_first(self):
        """An iron door nothing opens hung over the near bank: a walk
        starting in it steps out over the deck to the far bank, since a
        door you came through you have opened, and nothing lets it back in,
        so the far bank is reached and stranded -- the first fault, the
        round trip being half the walk. At rest it does not cross, so not
        the second."""
        def one_way(save, placed):
            dig_trench(save, placed)
            x, y, z = placed.world_cell(STAND)
            save.set_block(x, y + 1, z, "minecraft:iron_door[facing=north,"
                           "half=lower,hinge=left,open=false,powered=false]")
            save.set_block(x, y + 2, z, "minecraft:iron_door[facing=north,"
                           "half=upper,hinge=left,open=false,powered=false]")

        faults, placed = self.crossing(prepare=one_way)
        self.assertEqual(faults, [self.words(NOBODY, placed)])

    def test_a_box_over_a_chunk_only_partly_generated_is_refused(self):
        """The game generates over what is written into a chunk it has not
        finished, so a walk over one says nothing of the crossing the world
        will have: a chunk of the box restamped to its features stage is an
        ``NBTError`` naming it and its status, and the same chunk finished
        walks."""
        placed = self.BRIDGE.turned(Frame(self.AT, "south"))
        _, save = self.scene()
        dig_trench(save, placed)
        x, _, z = placed.world_cell(STAND)
        chunk = save.dimension().chunk(x >> 4, z >> 4)
        chunk.data[_status_key(chunk)] = TagString("minecraft:features")
        with self.assertRaises(NBTError) as caught:
            self.BRIDGE.crossing(placed, save)
        self.assertEqual(
            str(caught.exception),
            f"crossing walks blocks that are not there yet, which it would "
            f"read as air: chunk ({x >> 4}, {z >> 4}) is only partly "
            f"generated (minecraft:features)")
        chunk.data[_status_key(chunk)] = TagString("minecraft:full")
        self.assertEqual(self.BRIDGE.crossing(placed, save), [])

    def test_a_box_over_chunks_that_are_not_there_is_refused(self):
        """A walk over blocks that are not there would read them as air:
        a bridge placed where the scene has no chunks is an ``NBTError``
        naming every chunk its walk's box reaches."""
        _, save = self.scene()
        placed = self.BRIDGE.at(100000, FLOOR, 8)
        with self.assertRaises(NBTError) as caught:
            self.BRIDGE.crossing(placed, save)
        self.assertEqual(
            str(caught.exception),
            "crossing walks blocks that are not there yet, which it would "
            "read as air: chunk (6249, 0) has never been generated; chunk "
            "(6250, 0) has never been generated")

    def test_it_reads_a_placed_circuit_of_its_own_value_alone(self):
        """A placed circuit of another bridge, or what is no circuit, is
        refused in ``crossing``'s words; an unplaced circuit of its own in
        the circuit's, which asks for a floor; its twin, placed, is walked
        as the bridge is."""
        _, save = self.scene()
        for given in (bridge(deck="minecraft:stone").at(*self.AT),
                      "a bridge"):
            with self.subTest(given=given):
                with self.assertRaises(NBTError) as caught:
                    self.BRIDGE.crossing(given, save)
                self.assertTrue(str(caught.exception).startswith(
                    "crossing reads a placed circuit of <RetractableBridge "
                    "span=1 casing=minecraft:stone "
                    "deck=minecraft:smooth_stone>"), str(caught.exception))
        with self.assertRaises(NBTError) as caught:
            self.BRIDGE.crossing(self.BRIDGE.circuit(), save)
        self.assertIn("is not placed yet", str(caught.exception))
        self.assertEqual(
            self.BRIDGE.crossing(self.BRIDGE.twin().at(*self.AT), save),
            [BRIDGED.format(near=(8, FLOOR, 7), far=(8, FLOOR, 9))])


class _PatchedTables(MachineSceneCase):
    """A test over patched verdict, play and class tables:
    ``self.verdicts``, ``self.played`` and ``self.classes`` stand in for
    ``proven.VERDICTS``, ``proven.PLAYED`` and ``proven.CLASSES``, all
    empty unless the test fills them, so the shipped table, which the
    game's run of the bridge moves, is never what a test reads."""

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
    """``Builder.machine`` writing the bridge, in two frames, standing in
    the open on the scene's stone -- its piston and feed on the floor, the
    rest over air -- so that its box holds its nine cells and nothing else,
    and reads back as its layout. Its hand port's stand is in the air, so
    the walk is left out here; the example's tests walk it."""

    BRIDGE = bridge()

    #: The two frames, each its origin the floor block three over the
    #: scene's floor, at an interior site.
    FRAMES = (Frame((20, FLOOR + 3, 20), "south"),
              Frame((20, FLOOR + 3, 20), "west", mirrored=True))

    def test_written_at_run_and_left_as_written(self):
        """At ``run`` under the patched verdicts: nine cells written, none
        standing already or cleared; every cell as planned; ``verify`` says
        nothing at rest or in play; ``finish()`` finds nothing of it, not
        judged or not at rest, and changes none of its cells."""
        self.verdicts.update(bridge_verdicts(self.BRIDGE.circuit()))
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                _, save = self.scene()
                b = Builder(save)
                placed = self.BRIDGE.turned(frame)
                result = b.machine(placed, walk=False)
                self.assertEqual(result.proof.level, "run")
                self.assertEqual(
                    (result.written, result.already, result.cleared,
                     result.block_entities, result.entities),
                    (9, 0, 0, 0, 0))
                self.assertEqual(result.strokes, (("deck", "rest"),))
                planned = placed.world_cells()
                standing = {cell: save.get_block(*cell) for cell in planned}
                self.assertSequencesEqual(
                    texts({cell: state.canonical()
                           for cell, state in standing.items()}),
                    texts(planned))
                self.assertEqual(placed.verify(save, at_rest=True), [])
                self.assertEqual(placed.verify(save), [])
                report = b.finish()
                self.assertEqual(
                    (report.machines, report.machines_unjudged,
                     report.machines_not_at_rest), ([], [], []))
                self.assertEqual(report.machines_checked, 1)
                self.assertEqual({cell: save.get_block(*cell)
                                  for cell in planned}, standing)

    def test_what_it_wrote_reads_back_as_its_layout_with_no_stroke(self):
        """Read back through ``Circuit.read`` over its box, in its frame:
        its layout and placed digests, its cells, its piston a
        ``Part.piston(pushing="up", sticky=True)`` and its dust a dot, and
        no stroke, which a read cannot know; with the near bank's outer
        cell moved a block across it is another layout, its piston still
        read."""
        self.verdicts.update(bridge_verdicts(self.BRIDGE.circuit()))
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                _, save = self.scene()
                placed = self.BRIDGE.turned(frame)
                Builder(save).machine(placed, walk=False)
                read = Circuit.read(save, *placed.box(), frame=frame)
                self.assertEqual(read.strokes, ())
                self.assertEqual(read.unplaced().strokes, ())
                self.assertIn(Part.piston(PISTON, pushing="up", sticky=True),
                              read.unplaced().parts)
                self.assertIn(Part.dust(DUST, dot=True),
                              read.unplaced().parts)
                self.assertEqual(read.layout_digest(), LAYOUT_DIGEST)
                self.assertEqual(read.placed_digest(),
                                 placed.placed_digest())
                self.assertEqual(read.world_cells(), placed.world_cells())
                bank = placed.world_cell((0, -1, -2))
                save.set_block(*placed.world_cell((1, -1, -2)),
                               save.get_block(*bank))
                save.set_block(*bank, AIR)
                moved = Circuit.read(save, *placed.box(), frame=frame)
                self.assertNotEqual(moved.layout_digest(), LAYOUT_DIGEST)
                self.assertNotEqual(moved.placed_digest(),
                                    placed.placed_digest())
                self.assertIn(Part.piston(PISTON, pushing="up", sticky=True),
                              moved.unplaced().parts)

    def test_refused_at_the_default_proof_with_no_verdict(self):
        """With no verdict for it, the default proof refuses it in the
        proof's own words -- ``proof_of``'s answer over the same empty
        table, its one fault -- and nothing is written; ``proof="static"``
        writes it."""
        for frame in self.FRAMES:
            with self.subTest(frame=frame):
                directory, save = self.scene()
                b = Builder(save)
                placed = self.BRIDGE.turned(frame)
                low, high = placed.box(volume=False)
                found = proof_of(
                    placed.layout_digest(), facing=frame.facing,
                    mirrored=frame.mirrored,
                    placed=placed.placed_digest(),
                    reference=placed.corner(),
                    size=tuple(b - a + 1 for a, b in zip(low, high)),
                    world_version=DATA_VERSION, verdicts={},
                    class_digest=placed.class_digest(),
                    placed_class=placed.placed_class_digest(),
                    classes={})
                self.assertEqual(found.level, "static")
                before = regions(directory)
                drawn = b.rng.getstate()
                with self.assertRaises(Refused) as caught:
                    b.machine(placed, walk=False)
                self.assertEqual(caught.exception.faults, [str(found)])
                self.assertTrue(str(caught.exception).startswith(
                    f"machine 'retractable bridge' has not been run in the "
                    f"game as it would stand here -- {found}. "),
                    str(caught.exception))
                self.assertNothingWritten(directory, save, b, before=before,
                                          drawn=drawn)
                result = b.machine(placed, walk=False, proof="static")
                self.assertEqual(result.proof.level, "static")
                self.assertEqual(result.written, 9)


class ExampleTests(_PatchedTables):
    """``examples/retractable_bridge.py`` on the trench scene, its deck at
    an interior site, under a patched table of the bridge's verdicts. Its
    session is ``examples/lamp_switch.py``'s ``lay``, and its exit status
    that example's."""

    #: The deck's column: the bridge stands from (8, 61, 6) to (9, 65, 9),
    #: in hash class 1.
    AT = (8, 8)

    #: Where it stands, facing south, as the trench is cut for it.
    PLACED = bridge().turned(Frame((8, FLOOR, 8), "south"))

    #: What its session says first at :data:`AT`, before anything is
    #: opened: where the bridge stands and the hash class of its site.
    FIRST = ("retractable bridge at ((8, 61, 6), (9, 65, 9)), facing south, "
             "on minecraft:stone: hash class 1")

    #: What it says right after its result at :data:`AT`: the lever's
    #: world cell, the deck's home and its cell out, and the crossing.
    USE = ("pull the lever at (9, 64, 8) from the near bank and the piston "
           "lifts the deck block from (8, 62, 8) into (8, 63, 8); pull it "
           "again and it lowers it home; with the deck out a walk crosses "
           "from (8, 63, 7) to (8, 63, 9) and back with no jump; at rest it "
           "stops at the gap, one block deep")

    def setUp(self):
        super().setUp()
        self.verdicts.update(bridge_verdicts(bridge().circuit()))

    def trench_scene(self) -> str:
        """A scene with the trench cut across the walkway at :data:`AT`,
        saved: its directory."""
        directory, save = self.scene()
        dig_trench(save, self.PLACED)
        save.save()
        return directory

    def run_example(self, directory, **arguments) -> tuple:
        printed: list = []
        found = retractable_bridge.run(directory, *self.AT,
                                       out=printed.append, **arguments)
        return found, printed

    def main(self, *argv) -> tuple:
        """``retractable_bridge.main(argv)``: its exit status, and what it
        printed to stdout and to stderr."""
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, \
                mock.patch("sys.stdout", new_callable=io.StringIO) as said:
            code = retractable_bridge.main(list(argv))
        return code, said.getvalue(), err.getvalue()

    def said(self, found, last: str) -> list:
        """What a session at :data:`AT` that wrote the bridge says, line
        for line: :data:`FIRST`, the result described, :data:`USE`, the
        aftercare's report, the blocks the session changed -- seven
        written and the stone of the gap cleared -- and ``last``."""
        return [self.FIRST, found["result"].describe(), self.USE,
                f"  {found['report']!r}", "the session changed 8 blocks",
                last]

    def assertLeftAsFound(self, directory, before):
        """Every region file and entity file the bytes it held, and no
        worksite left in the world."""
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
        """``run`` is one call of ``lay``: a function making the bridge of
        its casing and deck, its label, the doorstep before the near bank,
        every other argument handed on, and a line after its result; its
        default ``--name`` is its label hyphenated, which a name that is no
        plain name is refused offering."""
        self.assertIs(retractable_bridge.lay, lamp_switch.lay)
        self.assertIs(retractable_bridge.exit_status, lamp_switch.exit_status)
        self.assertEqual(retractable_bridge.DOORSTEP, (0, -1, -3))
        calls = []

        def recorded(world, rule, x, z, **keywords):
            calls.append((world, rule, x, z, keywords))
            return {"problems": []}

        with mock.patch.object(retractable_bridge, "lay", recorded):
            found = retractable_bridge.run(
                "a world", 3, 4, y=70, facing="north", mirrored=True,
                casing="minecraft:stone_bricks", deck="minecraft:glass",
                write=True, name="bridge-two",
                dimension="minecraft:the_nether", out=print)
            code, said, err = self.main("a world", "--at", "3", "4")
            given = self.main(
                "a world", "--at", "5", "6", "--y", "70", "--facing",
                "north", "--mirrored", "--casing", "minecraft:stone_bricks",
                "--deck", "minecraft:glass", "--write", "--name", "n")
        self.assertEqual(found, {"problems": []})
        self.assertEqual((code, said, err), (0, "", ""))
        self.assertEqual(given, (0, "", ""))
        ((world, rule, x, z, keywords), (_, _, _, _, default),
         (cli_world, cli_rule, cli_x, cli_z, cli)) = calls
        self.assertEqual((cli_world, cli_x, cli_z), ("a world", 5, 6))
        self.assertEqual(cli_rule(), bridge("minecraft:stone_bricks",
                                            "minecraft:glass"))
        self.assertTrue(callable(cli.pop("then")))
        self.assertEqual(cli.pop("out"), print)
        self.assertEqual(cli, {
            "label": "retractable bridge", "doorstep": (0, -1, -3), "y": 70,
            "facing": "north", "mirrored": True, "write": True, "name": "n",
            "dimension": None})
        self.assertEqual((world, x, z), ("a world", 3, 4))
        self.assertNotIsInstance(rule, RetractableBridge)
        self.assertEqual(rule(), bridge("minecraft:stone_bricks",
                                        "minecraft:glass"))
        then = keywords.pop("then")
        self.assertTrue(callable(then))
        self.assertEqual(keywords, {
            "label": "retractable bridge", "doorstep": (0, -1, -3), "y": 70,
            "facing": "north", "mirrored": True, "write": True,
            "name": "bridge-two", "dimension": "minecraft:the_nether",
            "out": print})
        # The line after its result walks the crossing in the session's
        # dimension, over a fresh read of the world it was handed.
        asked = []

        def crossing(self_, placed, save, *, dimension=None):
            asked.append((self_, placed, save, dimension))
            return []

        with mock.patch.object(RetractableBridge, "crossing", crossing), \
                mock.patch.object(retractable_bridge.MinecraftSave, "load",
                                  lambda path: ("read", path)):
            line = then(self.PLACED)
        (made, placed, save, dimension), = asked
        self.assertEqual(made, bridge("minecraft:stone_bricks",
                                      "minecraft:glass"))
        self.assertIs(placed, self.PLACED)
        self.assertEqual(save, ("read", os.path.abspath("a world")))
        self.assertEqual(dimension, "minecraft:the_nether")
        self.assertTrue(line.startswith("pull the lever at "), line)
        self.assertEqual(default["name"], "retractable-bridge")
        self.assertEqual(default["name"],
                         default["label"].replace(" ", "-"))
        directory = self.trench_scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--name",
                                    "a/b", "--deck", "minecraft:obsidian",
                                    "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertIn("error: the name is the worksite's directory under the "
                      "world's worksites, so a plain name such as "
                      "retractable-bridge, not 'a/b', which holds '/'", err)
        self.assertNotIn("RetractableBridge refuses", err)
        self.assertLeftAsFound(directory, before)

    def test_a_dry_run_exits_0_and_leaves_the_world_as_it_was(self):
        directory = self.trench_scene()
        before = regions(directory)
        found, printed = self.run_example(directory)
        self.assertEqual(found["problems"], [])
        self.assertFalse(found["saved"])
        self.assertEqual(found["result"].proof.level, "run")
        self.assertEqual(printed,
                         self.said(found, "dry run: nothing was saved"))
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", "8", "8")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertIn(self.USE, said.splitlines())
        self.assertLeftAsFound(directory, before)

    def test_a_write_saves_accepts_and_reads_back(self):
        """``--write``: saved and accepted, saying so last; read back from
        disk the bridge stands as its rule says at rest and in play, every
        cell as planned and the gap clear, and the crossing over the world
        as saved still holds."""
        directory = self.trench_scene()
        found, printed = self.run_example(directory, write=True)
        self.assertEqual(found["problems"], [])
        self.assertTrue(found["saved"])
        self.assertEqual(found["report"].machines, [])
        self.assertEqual(found["report"].machines_not_at_rest, [])
        self.assertEqual(printed, self.said(
            found, "saved and accepted; Worksite.rollback(world, "
                   "'retractable-bridge') undoes it"))
        placed = found["result"].circuit
        self.assertEqual(placed.placed_digest(), self.PLACED.placed_digest())
        back = MinecraftSave.load(directory)
        self.assertEqual(placed.verify(back, at_rest=True), [])
        self.assertEqual(placed.verify(back), [])
        self.assertEqual(
            {cell: back.get_block(*cell).canonical()
             for cell in placed.world_cells()}, placed.world_cells())
        self.assertEqual(str(back.get_block(*placed.world_cell(DECK))), AIR)
        self.assertEqual(bridge().crossing(placed, back), [])
        with open(os.path.join(directory, "worksites", "retractable-bridge",
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))

    def test_the_command_lines_write_saves_and_accepts(self):
        """``main`` hands ``--write`` on: exit 0, saying last that it saved
        and accepted, the manifest accepted and the bridge on disk."""
        directory = self.trench_scene()
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(said.splitlines()[-1], (
            "saved and accepted; Worksite.rollback(world, "
            "'retractable-bridge') undoes it"))
        with open(os.path.join(directory, "worksites", "retractable-bridge",
                               "manifest.json"), encoding="utf-8") as handle:
            self.assertIsNotNone(json.load(handle).get("accepted"))
        back = MinecraftSave.load(directory)
        self.assertEqual(self.PLACED.verify(back, at_rest=True), [])

    def test_an_obsidian_deck_exits_2_in_the_rules_words(self):
        directory = self.trench_scene()
        before = regions(directory)
        code, said, err = self.main(directory, "--at", "8", "8", "--deck",
                                    "minecraft:obsidian", "--write")
        self.assertEqual((code, said), (2, ""))
        self.assertTrue(err.startswith(
            "error: RetractableBridge refuses deck=minecraft:obsidian: "), err)
        self.assertLeftAsFound(directory, before)

    def test_a_crossing_that_does_not_hold_saves_nothing(self):
        """On flat stone the ground beside the gap bridges it at rest: the
        crossing does not hold, and the session is refused as the writer
        refuses one -- a ``Refused`` naming the fault, exit 2 with the
        first line said and the reason on stderr, the snapshot the write
        took taken back."""
        directory, _ = self.scene()
        before = regions(directory)
        fault = BRIDGED.format(near=(8, 63, 7), far=(8, 63, 9))
        with self.assertRaises(Refused) as caught:
            self.run_example(directory, write=True)
        self.assertEqual(caught.exception.faults, [fault])
        self.assertLeftAsFound(directory, before)
        code, said, err = self.main(directory, "--at", "8", "8", "--write")
        self.assertEqual(code, 2)
        self.assertEqual(said.splitlines()[0], self.FIRST)
        self.assertNotIn(self.USE, said)
        self.assertEqual(err, (
            f"error: machine 'retractable-bridge': the crossing it is laid "
            f"for does not hold -- {fault}. Nothing was saved\n"))
        self.assertLeftAsFound(directory, before)

    def test_its_use_line_names_the_lever_and_the_deck(self):
        """The line after its result names the lever's world cell and the
        deck's, home and out, in each frame it is laid in."""
        placed = bridge().turned(Frame((8, FLOOR, 8), "west", mirrored=True))
        directory, save = self.scene()
        dig_trench(save, placed)
        save.save()
        line = retractable_bridge.use(placed, directory, bridge())
        for cell in (LEVER, HOME, DECK):
            with self.subTest(cell=cell):
                self.assertIn(str(placed.world_cell(cell)), line)
        self.assertTrue(line.startswith(
            f"pull the lever at {placed.world_cell(LEVER)} from the near "
            f"bank and the piston lifts the deck block from "
            f"{placed.world_cell(HOME)} into {placed.world_cell(DECK)}; "),
            line)
        self.assertTrue(line.endswith(
            "; at rest it stops at the gap, one block deep"), line)


# --------------------------------------------------------------------------
# What the game answered
# --------------------------------------------------------------------------

#: The pistons family's fixture, and the command that writes it again.
PISTONS = os.path.join(_ROOT, "fixtures", "machines", "pistons.json")
RERUN = ("to run the family again: python tools/probe_machines.py --version "
         "26.4 --rule RetractableBridge")

#: The twin's failure, the same in every frame since it is said in the
#: cells its scenario was written in: after ``retracted`` the deck's cell
#: still holds the deck block, which a piston that is not sticky leaves out.
TWIN_FAILED = ("toggle: expect #13 at (0, -1, 0) asked minecraft:air, found "
               "minecraft:smooth_stone at tick 28")

#: A seamed site: its position hash is 100, under the footprint any frame
#: of the bridge needs below it.
SEAM = (100 - 31 * 64, 64, 0)


def interior_site(index: int) -> tuple:
    """A world cell at which the low corner of the bridge's cells, in any
    frame, stands on an interior site of hash class ``index``: its
    position hash's bits 16-19 the class's high nibble, and its low 16 bits
    2000 and the low nibble, well clear of a seam either way for a box of
    2 by 4 by 4."""
    low, high = index % 16, index // 16
    return (65536 * high + 2000 + low - 31 * 64, 64, 0)


def cells_size(placed: Circuit) -> tuple:
    """The size of a placed circuit's cells' box, as a site is classed."""
    low, high = placed.box(volume=False)
    return tuple(top - bottom + 1 for bottom, top in zip(low, high))


def turn_words(facing: str, mirrored: bool) -> str:
    """A turn and hand as a proof says them: ``facing west mirrored``."""
    return f"facing {facing}" + (" mirrored" if mirrored else "")


class ShippedTests(unittest.TestCase):
    """What the game answered for the bridge and its twin, as the shipped
    ``proven.py`` and ``fixtures/machines/pistons.json`` hold it, nothing
    patched. Every lookup is ``proof_of`` over the shipped table, called as
    the writer calls it, for the bridge placed so the low corner of its
    cells is the site asked about; a layout no verdict pins at a frame
    fails by name, with the command that runs it
    (``scenario.pin_message``), and a fixture that is not there fails too,
    naming it, rather than skipping."""

    BRIDGE = bridge()

    def records(self) -> dict:
        """The vendored cases by ``(rule, facing, mirrored)``, through the
        harness's loader."""
        if not os.path.exists(PISTONS):
            self.fail(f"fixtures/machines/pistons.json is not there; {RERUN}")
        return {(record.rule, record.facing, record.mirrored): record
                for record in sc.read_cases(PISTONS)}

    def pinned(self, made: Circuit, facing: str, mirrored: bool,
               rule: str = "retractable_bridge"):
        """The shipped verdict for ``made`` at ``(facing, mirrored)``, or
        the test failed by name."""
        found = sc.verdict_for(made.layout_digest(), facing, mirrored)
        if found is None:
            self.fail(sc.pin_message(types.SimpleNamespace(
                rule=rule, facing=facing, mirrored=mirrored,
                pin=made.layout_digest())))
        return found

    def look(self, made: Circuit, facing: str, mirrored: bool, corner):
        """What the writer looks up for ``made`` placed facing ``facing``,
        mirrored or not, the low corner of its cells at ``corner``, in a
        26.4 world before it reads a chunk: ``proof_of`` over the shipped
        tables."""
        turned = made.turned(Frame((0, 0, 0), facing, mirrored=mirrored))
        origin = tuple(want - have
                       for want, have in zip(corner, turned.corner()))
        placed = made.turned(Frame(origin, facing, mirrored=mirrored))
        self.assertEqual(placed.corner(), tuple(corner))
        return proof_of(placed.layout_digest(), facing=facing,
                        mirrored=mirrored, placed=placed.placed_digest(),
                        reference=placed.corner(), size=cells_size(placed),
                        world_version=DATA_VERSION,
                        class_digest=placed.class_digest(),
                        placed_class=placed.placed_class_digest())

    def test_the_bridge_is_run_at_classes_0_137_and_255_in_every_frame(self):
        """At an interior site of hash class 0, 137 and 255, in each of the
        eight frames, the bridge is ``run, 26.4.1``: its verdict at that
        frame passed its one scenario, ``toggle``, at every class, and the
        lookup names the site's."""
        made = self.BRIDGE.circuit()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                verdict = self.pinned(made, facing, mirrored)
                self.assertEqual(
                    (verdict.outcome, verdict.failed, verdict.classes,
                     verdict.positional, verdict.rule, verdict.family,
                     verdict.game, verdict.data_version),
                    ("pass", None, proven.ALL_CLASSES, True,
                     "retractable_bridge", "pistons", "26.4.1", DATA_VERSION))
                self.assertEqual(verdict.placed, made.turned(
                    Frame((0, 0, 0), facing, mirrored=mirrored))
                    .placed_digest(), RERUN)
            for index in (0, 137, 255):
                with self.subTest(facing=facing, mirrored=mirrored,
                                  index=index):
                    corner = interior_site(index)
                    size = cells_size(made.turned(
                        Frame((0, 0, 0), facing, mirrored=mirrored)))
                    self.assertEqual(sc.site_class(corner, size), index)
                    found = self.look(made, facing, mirrored, corner)
                    self.assertEqual(
                        (found.level, found.game, found.facing, found.mirrored,
                         found.digest, found.site_class, found.classes,
                         found.scenarios, found.failed),
                        ("run", "26.4.1", facing, mirrored, LAYOUT_DIGEST,
                         index, 256, ("toggle",), None), str(found))
                    self.assertTrue(str(found).startswith(
                        f"run, 26.4.1: the game ran this exact layout "
                        f"{turn_words(facing, mirrored)}, "), str(found))

    def test_a_seamed_site_it_did_not_run_at_is_static(self):
        """At a site whose footprint crosses a hash seam, at a residue the
        game did not run at, each frame's lookup is static, says so and
        names every shift ``nearest_interior`` gives, and the bridge moved
        by the first is ``run``; at each of the 16 seamed residues the game
        did run a frame at, that frame is ``run``."""
        made = self.BRIDGE.circuit()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                verdict = self.pinned(made, facing, mirrored)
                self.assertEqual(len(verdict.seams), 16)
                size = cells_size(made.turned(
                    Frame((0, 0, 0), facing, mirrored=mirrored)))
                site = sc.hash_class(SEAM, size)
                self.assertFalse(site.interior)
                self.assertNotIn(site.residue, verdict.seams)
                found = self.look(made, facing, mirrored, SEAM)
                self.assertEqual((found.level, found.site_class, found.failed),
                                 ("static", None, None), str(found))
                self.assertIn(f"this site is {site}: its footprint crosses a "
                              f"hash seam", found.why)
                shifts = sc.nearest_interior(SEAM, size)
                self.assertTrue(shifts)
                for shift in shifts:
                    self.assertIn(str(shift), found.why)
                moved = tuple(a + b for a, b in zip(SEAM, shifts[0]))
                self.assertEqual(self.look(made, facing, mirrored,
                                           moved).level, "run")
                for residue in sorted(verdict.seams):
                    corner = (residue - 31 * 64, 64, 0)
                    seamed = sc.hash_class(corner, size)
                    self.assertEqual((seamed.interior, seamed.residue),
                                     (False, residue))
                    ran = self.look(made, facing, mirrored, corner)
                    self.assertEqual((ran.level, ran.site_class),
                                     ("run", None), str(ran))

    def test_the_twin_failed_in_every_frame_and_every_copy(self):
        """The twin failed in each of the eight frames, at every class and
        in every copy -- held by none of its 2,720 -- by what it does: its
        wake changed no cell, so it was at rest, and after ``retracted``
        its deck block still stood in the gap. The writer's lookup at an
        interior site carries that failure, and is static."""
        records = self.records()
        twin = self.BRIDGE.twin()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                verdict = self.pinned(twin, facing, mirrored,
                                      "retractable_bridge_twin")
                self.assertEqual((verdict.outcome, verdict.failed,
                                  verdict.classes, verdict.rule),
                                 ("fail", TWIN_FAILED, proven.ALL_CLASSES,
                                  "retractable_bridge_twin"))
                record = records[("retractable_bridge_twin", facing,
                                  mirrored)]
                self.assertEqual((record.verdict, record.held, record.copies,
                                  record.wake_changes),
                                 ("fail", 0, 2 * 5 * 272, 0))
                found = self.look(twin, facing, mirrored, interior_site(137))
                self.assertEqual((found.level, found.failed, found.digest),
                                 ("static", TWIN_FAILED, TWIN_DIGEST))
                self.assertIn(f"and it failed {TWIN_FAILED}", found.why)

    def test_extended_and_retracted_are_each_3_in_every_frame(self):
        """What no verdict keeps, read per case through
        ``scenario.read_cases``: in every frame the bridge went still 3
        ticks after the lever's pull, its deck out, and 3 after the push,
        its deck home -- each an ``int``, never a measure that timed out,
        and each the 3 the bytecode's arithmetic gives
        (``PistonMovingBlockEntity``: the block event a tick on, half a
        stroke a tick, set down the tick after) -- inside the 20 its
        scenario allows; every one of its 2,720 copies held and its wake
        changed no cell."""
        windows = {step.name: step.timeout
                   for step in self.BRIDGE.scenarios()[0].steps
                   if isinstance(step, Still)}
        self.assertEqual(windows, {"extended": 20, "retracted": 20})
        records = self.records()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                record = records[("retractable_bridge", facing, mirrored)]
                self.assertEqual(sorted(record.measures),
                                 ["extended", "retracted"], RERUN)
                for name in ("extended", "retracted"):
                    ticks = record.measures[name]
                    self.assertIs(type(ticks), int,
                                  f"{name} is {ticks!r}, no count of ticks")
                    self.assertEqual(ticks, 3, name)
                self.assertEqual((record.verdict, record.deterministic,
                                  record.wake_changes, record.held,
                                  record.copies),
                                 ("pass", True, 0, 2 * 5 * 272, 2 * 5 * 272))

    def test_the_twin_went_still_in_the_same_3_and_3(self):
        """What ``RetractableBridge``'s docstring says of its twin: in every
        frame the twin too went still 3 ticks after the pull and 3 after
        the push, each an ``int``, and failed for what it left in the gap,
        never for a measure that timed out."""
        records = self.records()
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                record = records[("retractable_bridge_twin", facing,
                                  mirrored)]
                self.assertEqual(sorted(record.measures),
                                 ["extended", "retracted"], RERUN)
                for name in ("extended", "retracted"):
                    ticks = record.measures[name]
                    self.assertIs(type(ticks), int,
                                  f"{name} is {ticks!r}, no count of ticks")
                    self.assertEqual(ticks, 3, name)

    def test_each_record_shows_the_declared_stroke_and_its_return(self):
        """The rule declares one stroke, ``deck``: its piston pushes the
        deck block from its home and, declaring its return, brings it
        back. Every record, the bridge's and the twin's in each of the
        eight frames, shows the game moving exactly that piston and no
        other: extending before the pose ``out``, and retracting before
        ``back`` -- the twin's piston retracts as well, and only leaves its
        deck out. Each travel is said in the scenario's own cells, the
        stroke's piston as declared."""
        stroke, = self.BRIDGE.circuit().strokes
        self.assertEqual((stroke.name, stroke.piston, stroke.moves,
                          stroke.returns),
                         ("deck", PISTON, (HOME,), True))
        self.assertEqual(self.BRIDGE.twin().strokes, (stroke,))
        poses = [name for _, _, name in self.BRIDGE.scenarios()[0].poses()]
        self.assertEqual(poses, ["out", "back"])
        declared = ((poses[0], ((stroke.piston, "extend"),)),
                    (poses[1], ((stroke.piston, "retract"),)))
        records = self.records()
        self.assertEqual(sorted(records), sorted(
            (rule, facing, mirrored)
            for rule in ("retractable_bridge", "retractable_bridge_twin")
            for facing, mirrored in FRAMES), RERUN)
        for key, record in sorted(records.items()):
            with self.subTest(case=key):
                self.assertEqual(record.travels, declared, RERUN)


if __name__ == "__main__":
    unittest.main()
