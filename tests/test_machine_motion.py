"""The writer for motion, below the writer: check 13 (``standing.
motion_check``), a piston held back at rest (check 12), how a declared
stroke stands (``standing.stroke_poses``), ``verify`` by pose and with
``motion=True``, and the surroundings rule's clauses for a stroke.

Two circuits carry it, each built here and naming no rule: :func:`pusher`,
a piston pushing one block east into a cell it keeps clear, fed by a floor
lever on a block beside it, and :func:`bridge`, the retractable bridge's
nine cells (a sticky piston two below a walkway, the deck block on its
arm, a lever feeding it through one dust kept a dot), made from parts.
Each expected push set is written out by hand from what the game's piston
does (javap, 26.3): the arm leaves by the piston's ``facing``
(``PistonBaseBlock.checkIfExtend`` builds its resolver toward ``FACING``),
and only a sticky piston pulls the block before its arm back as it
retracts (``triggerEvent``) -- never read from ``motion``. The words of a
fault are this library's own texts, pinned as such; where a fault carries
the motion model's own words (a travel it calls blocked), only what this
module adds round them is pinned.

The poses a scene is written to here are rest, out and neither, each laid
by hand from the circuit's own pose, and moving, laid by hand from what
``moveBlocks`` leaves mid-extension (javap, 26.3): the base set
``extended=true`` at once, and a moving piston in the arm's cell carrying
the arm and one in the pushed block's new cell carrying it, each block
entity's ``blockState`` the carried block. The two poses the game's own
snapshots of the retractable bridge give, ``mid`` and ``out``, are read
by ``PoseTests``' vendored half from ``fixtures/machines/pistons.json``,
which the game's run of the pistons family wrote on 2026-11-29, and laid
in all eight frames: every state and block entity the game recorded in
the box and its margin.

What play moves here is the shipped play table's word for a piston's base
alone, ``extended`` (:data:`PISTON_PLAY`, held to the shipped table): the
named choices of ``standing._PLAY_CHOICES`` carried it until the game's
runs showed it, and the table holds it since.

The writer itself is held here too, through ``Builder.machine`` over a
scene, the verdict and class tables patched empty and the play table
:data:`PISTON_PLAY` (:class:`WriterMotionCase`): check 9 by pose (``OccupancyTests``), check 13
(``WriterTests``, the retractable bridge's twin among them, refused by its
motion fault alone at ``proof="static"``), a piston held back at rest
refused at check 12 (``JammedWriterTests``), and ``finish()`` reading a
machine by pose (``FinishTests``). The rule itself is
:class:`~heaton_voxel.craft.build.machines.pistons.RetractableBridge` there.
"""

from __future__ import annotations

import functools
import json
import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.pistons import (  # noqa: E402
    RetractableBridge)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.redstone import settle  # noqa: E402
from heaton_voxel.craft.build.machines import proven  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit, Net, Stroke)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.standing import (  # noqa: E402
    MotionCheck, _JammedFault, _PLAY_CHOICES, motion_check, signal_check,
    stroke_poses, verify)
from heaton_voxel.craft.block_facts import block_entity_of  # noqa: E402
from heaton_voxel.craft.build.machines.scenario import FRAMES  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    TAG_COMPOUND, NBTError, TagByte, TagCompound, TagFloat, TagInt, TagList,
    TagString)
from tests.machine_scene import MachineSceneCase, regions  # noqa: E402
from tests.test_machine import switch_verdicts  # noqa: E402

STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"
OBSIDIAN = "minecraft:obsidian"
REDSTONE = "minecraft:redstone_block"
AIR = "minecraft:air"

#: Where the pusher stands in every scene here: its floor block, so its
#: piston is at (4, 64, 4), the block it pushes at (5, 64, 4), the cell it
#: keeps clear at (6, 64, 4), its feed at (4, 64, 5) and its lever on that,
#: at (4, 65, 5).
AT = (4, 63, 4)
PISTON = (4, 64, 4)
BLOCK = (5, 64, 4)
SWEEP = (6, 64, 4)

#: Where the bridge stands: its floor course at y=63, so its piston is at
#: (10, 61, 10), the deck block at home over it at (10, 62, 10), and the
#: walkway's gap, the cell the deck comes out into, at (10, 63, 10).
BRIDGE_AT = (10, 63, 10)
HOME = (10, 62, 10)
DECK = (10, 63, 10)


def pusher(*, sticky: bool = False, moved: str = STONE, returns=None,
           stroke: bool = True, volume: bool = True, extra=(),
           moves=((1, 0, 0),), sweep=((2, 0, 0),)) -> Circuit:
    """A piston at local (0, 0, 0) pushing east the block at (1, 0, 0)
    into (2, 0, 0), a cell it keeps clear (``sweep``); a smooth stone feed
    south of the piston and a floor lever off on it, which gives the
    piston 15 at its own cell once thrown. Its stroke ``push`` moves
    ``moves`` and returns where it is sticky, unless ``returns`` says;
    ``stroke=False`` declares none and ``volume=False`` keeps nothing
    clear. ``extra`` adds parts."""
    parts = [Part.piston((0, 0, 0), pushing="east", sticky=sticky),
             Part.block((1, 0, 0), moved),
             Part.block((0, 0, 1), SMOOTH, casing=True),
             Part.lever((0, 1, 1), on="down"), *extra]
    return Circuit(
        parts, name="pusher",
        volume=dict.fromkeys(sweep, "sweep") if volume else None,
        strokes=[Stroke("push", (0, 0, 0), tuple(moves),
                        sticky if returns is None else returns)]
        if stroke else ())


def bridge(*, sticky: bool = True, deck: str = STONE) -> Circuit:
    """The retractable bridge's nine cells, from parts, facing south: a
    piston two below the walkway pushing up, sticky unless told, the deck
    block on its arm at home, a casing feed beside the piston, a dust kept
    a dot over it, a casing floor block over that with a floor lever on
    it, and three bank cells of casing, two near and one far; the gap kept
    clear for the deck to sweep into, and the two cells over it for a
    walker. Its one stroke, ``deck``, pushes the deck block up and brings
    it back."""
    banks = ((0, -1, -2), (0, -1, -1), (0, -1, 1))
    return Circuit(
        [Part.piston((0, -3, 0), pushing="up", sticky=sticky),
         Part.block((0, -2, 0), deck, casing=True),
         Part.block((1, -3, 0), STONE, casing=True),
         Part.dust((1, -2, 0), dot=True),
         Part.block((1, -1, 0), STONE, casing=True),
         Part.lever((1, 0, 0), on="down"),
         *[Part.block(cell, STONE, casing=True) for cell in banks]],
        name="bridge" if sticky else "bridge twin",
        volume={(0, -1, 0): "sweep", (0, 0, 0): "access",
                (0, 1, 0): "access"},
        strokes=[Stroke("deck", (0, -3, 0), ((0, -2, 0),))])


def lay(save, placed, cells=None) -> None:
    """``cells`` (the placed circuit's own where None) set into ``save``,
    and every cell it keeps clear made air, with no update."""
    for cell in placed.world_volume():
        save.set_block(*cell, AIR)
    for cell, state in (placed.world_cells() if cells is None
                        else cells).items():
        if not save.set_block(*cell, state):
            raise AssertionError(f"{cell} could not be set to {state}")


def put_tiles(save, tiles: dict) -> None:
    """``{cell: TagCompound}`` written as block entities into the scene's
    chunks, beside whatever each chunk holds, each given its ``x``, ``y``
    and ``z``."""
    by_chunk: dict = {}
    for cell, tag in tiles.items():
        by_chunk.setdefault((cell[0] >> 4, cell[2] >> 4), []).append(
            (cell, tag))
    for chunk_at, found in by_chunk.items():
        chunk = save.dimension().chunk(*chunk_at)
        held = list(chunk.data.get("block_entities", ()))
        for cell, tag in found:
            entry = TagCompound(tag)
            entry["x"], entry["y"], entry["z"] = (TagInt(v) for v in cell)
            held.append(entry)
        chunk.data["block_entities"] = TagList(held,
                                               element_type=TAG_COMPOUND)


def carrier(carried: str, *, facing: int, extending: bool,
            source: bool) -> TagCompound:
    """A moving piston's block entity as 26.3 stores one
    (``PistonMovingBlockEntity.saveAdditional``, javap 26.3): what it
    carries as a palette entry in the 26.3 form, its ``facing`` as a byte
    id (``Direction.LEGACY_ID_CODEC``: east is 5, up 1), ``progress`` 0.0
    as at its first moving reading, ``extending`` and ``source``."""
    state = BlockState.parse(carried).to_nbt(modern=True)
    if isinstance(state, str):
        state = TagString(state)
    return TagCompound({"id": TagString("minecraft:piston"),
                        "blockState": state, "facing": TagByte(facing),
                        "progress": TagFloat(0.0),
                        "extending": TagByte(int(extending)),
                        "source": TagByte(int(source))})


def mid_extension(save, *, carried: str = STONE, tiles: bool = True) -> None:
    """The sticky pusher at :data:`AT` written as ``moveBlocks`` leaves it
    mid-extension, the form of the vendored ``mid`` snapshot
    (``fixtures/machines/pistons.json``): the base ``extended=true`` at
    once, a moving piston of the piston's own ``type`` at the arm's cell
    carrying the arm (``source``, as the arm going out says) and one at
    the pushed block's new cell carrying it (no ``source``), which is
    ``type=normal`` whatever the piston, since ``moveBlocks`` makes it
    from the default state with ``facing`` alone (javap 26.3, 395-405).
    ``carried`` is the block the second carries; with ``tiles=False``
    neither moving piston keeps a block entity."""
    save.set_block(*PISTON, "minecraft:sticky_piston[extended=true,"
                            "facing=east]")
    save.set_block(*BLOCK, "minecraft:moving_piston[facing=east,"
                           "type=sticky]")
    save.set_block(*SWEEP, "minecraft:moving_piston[facing=east,"
                           "type=normal]")
    if tiles:
        put_tiles(save, {
            BLOCK: carrier("minecraft:piston_head[facing=east,short=false,"
                           "type=sticky]", facing=5, extending=True,
                           source=True),
            SWEEP: carrier(carried, facing=5, extending=True, source=False)})


def mid_retraction(save, *, at_sweep: str = AIR) -> None:
    """The sticky pusher at :data:`AT` written as ``triggerEvent`` leaves it
    as it starts to retract (event type 1, javap 26.3): a moving piston of
    the piston's own ``type`` in the base's cell carrying the piston's
    default state facing its way (``extending`` 0, ``source`` 1), and, the
    block before the arm pulled back, a moving piston in the arm's cell
    carrying it (no ``source``), the cell the block stood out in left
    ``at_sweep``. The pulled block's is ``moveBlocks``' (javap 26.3,
    395-446): ``type=normal`` from the default state with ``facing``
    alone, and its block entity given the piston's own direction, east
    (5), on a retraction as on an extension."""
    save.set_block(*PISTON, "minecraft:moving_piston[facing=east,"
                            "type=sticky]")
    save.set_block(*BLOCK, "minecraft:moving_piston[facing=east,"
                           "type=normal]")
    save.set_block(*SWEEP, at_sweep)
    put_tiles(save, {
        PISTON: carrier("minecraft:sticky_piston[facing=east]", facing=5,
                        extending=False, source=True),
        BLOCK: carrier(STONE, facing=5, extending=False, source=False)})


#: The play of a piston's base the game's runs showed: ``extended`` while
#: its arm is out (``PistonBaseBlock.triggerEvent``, javap 26.3). The
#: shipped ``proven.PLAYED`` holds it since the motion rigs and the
#: retractable bridge were vendored, and ``standing._PLAY_CHOICES`` named
#: it before; what every test here patches the play table with, held to
#: the shipped table by ``PoseTests``.
PISTON_PLAY = {"minecraft:piston": frozenset({"extended"}),
               "minecraft:sticky_piston": frozenset({"extended"})}

#: The shipped play table, as imported, before any test patches it.
SHIPPED_PLAYED = proven.PLAYED


class MotionCase(MachineSceneCase):
    """A scene with nothing played but a piston's base: the shipped play
    table patched to :data:`PISTON_PLAY`, so it and the named choices of
    ``standing._PLAY_CHOICES`` alone say what play moves, and no run of
    the game read here."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(proven, "PLAYED", dict(PISTON_PLAY))
        patcher.start()
        self.addCleanup(patcher.stop)


class MotionCheckTests(MotionCase):
    """Check 13 over the circuit alone and over a scene: a declared stroke
    that does what it says has no fault, and each fault is raised by its
    own cause."""

    def test_a_stroke_that_does_what_it_declares_has_no_fault(self):
        """The pusher, plain and sticky, and the bridge: no fault, nothing
        unjudged, the stroke at rest, and ``swept`` the cells the extension
        enters -- the arm's cell, which is the pushed block's, and the cell
        that block lands in -- written out by hand."""
        cases = ((pusher().at(*AT), {BLOCK, SWEEP}, "push"),
                 (pusher(sticky=True).at(*AT), {BLOCK, SWEEP}, "push"),
                 (bridge().at(*BRIDGE_AT), {HOME, DECK}, "deck"))
        for placed, swept, name in cases:
            with self.subTest(circuit=placed.name, sticky=name):
                found = motion_check(placed)
                self.assertIsInstance(found, MotionCheck)
                self.assertEqual(found, MotionCheck(
                    (), (), ("motion",), ((name, "rest"),),
                    frozenset(swept)))
        _, save = self.scene()
        placed = pusher(sticky=True).at(*AT)
        lay(save, placed)
        self.assertEqual(motion_check(placed, save), motion_check(placed))
        self.assertEqual(motion_check(placed, save,
                                      overlay=placed.world_cells()),
                         motion_check(placed))

    def test_a_circuit_with_no_piston_judges_nothing(self):
        lamp = Circuit([Part.lever((0, 0, 0), on="down"),
                        Part.lamp((1, 0, 0))], name="lamp")
        self.assertEqual(motion_check(lamp.at(*AT)),
                         MotionCheck((), (), (), (), frozenset()))

    def test_an_immovable_block_where_the_stroke_pushes_is_blocked(self):
        """Obsidian for the pushed block: the game does not push it
        (``IMMOVEABLE``), so the travel is blocked at its cell, a fault of
        the stroke's in the model's words; the return of a travel that
        never went out is not judged, and nothing is swept."""
        found = motion_check(pusher(moved=OBSIDIAN).at(*AT))
        self.assertEqual(len(found.faults), 1, found.faults)
        self.assertTrue(found.faults[0].startswith(
            f"stroke 'push': the piston at {PISTON} "), found.faults)
        self.assertIn(f"{OBSIDIAN} at {BLOCK}", found.faults[0])
        self.assertEqual(found.unjudged, ())
        self.assertEqual(found.swept, frozenset())

    def test_a_thirteenth_block_is_refused_as_the_circuit_is_made(self):
        """Twelve is the most a piston pushes (``MAX_PUSH_DEPTH``): a
        stroke declaring thirteen moves never reaches the writer."""
        line = [Part.block((a, 0, 0), STONE) for a in range(1, 14)]
        with self.assertRaises(NBTError):
            Circuit([Part.piston((0, 0, 0), pushing="east"), *line],
                    name="long", volume={(14, 0, 0): "sweep"},
                    strokes=[Stroke("push", (0, 0, 0),
                                    tuple((a, 0, 0) for a in range(1, 14)))])

    def test_a_torch_of_the_machines_in_the_line_is_broken(self):
        """A torch standing where the pushed stone lands is broken, never
        pushed (``POPPED``): a fault naming it, and the push set is not the
        two blocks the stroke declares."""
        placed = pusher(extra=[Part.block((2, 0, 0), "minecraft:torch")],
                        moves=((1, 0, 0), (2, 0, 0)),
                        sweep=((3, 0, 0),)).at(*AT)
        found = motion_check(placed)
        self.assertIn(f"stroke 'push': the piston at {PISTON} would pop "
                      f"minecraft:torch at {SWEEP}, which the rule does not "
                      f"say its strokes pop", found.faults)
        self.assertIn(f"stroke 'push' would move 1 block -- {BLOCK} -- where "
                      f"its rule declares {BLOCK}, {SWEEP}", found.faults)

    def test_an_undeclared_piston_pushing_into_an_unclaimed_cell(self):
        """A piston declaring no stroke, keeping nothing clear: its arm's
        push into a cell the circuit does not claim is a fault, and what it
        would move is named and not judged."""
        found = motion_check(pusher(stroke=False, volume=False).at(*AT))
        self.assertEqual(found.faults, (
            f"the piston at {PISTON} pushes into {SWEEP}, which the rule "
            f"does not claim",))
        self.assertEqual(found.unjudged, (
            f"the piston at {PISTON} declares no stroke: pushed east it "
            f"would move 1 block, and whether it should is not judged",))
        self.assertEqual(found.poses, ())
        self.assertEqual(found.judged, ("motion",))

    def test_slime_drags_a_block_of_the_worlds(self):
        """Slime for the pushed block, standing in the air over a scene's
        floor, and a stone of the world's north of it: the slime drags the
        stone (both stick, and stone is pushed both ways), so the stroke
        would move a block that is not the machine's, into a cell it does
        not claim, and its push set is not the one block declared. (On the
        floor itself the slime would drag the floor.)"""
        _, save = self.scene()
        placed = Circuit(
            [Part.piston((0, 0, 0), pushing="east"), Part.slime((1, 0, 0)),
             Part.block((0, 0, 1), SMOOTH, casing=True),
             Part.lever((0, 1, 1), on="down")],
            name="slime", volume={(2, 0, 0): "sweep"},
            strokes=[Stroke("push", (0, 0, 0), ((1, 0, 0),), False)]
        ).at(4, 66, 4)
        piston, slime = (4, 67, 4), (5, 67, 4)
        lay(save, placed)
        self.assertEqual(motion_check(placed, save).faults, (),
                         "nothing beside the slime")
        stray = (5, 67, 3)
        save.set_block(*stray, STONE)
        faults = motion_check(placed, save).faults
        self.assertIn(f"stroke 'push' would move {STONE} at {stray}, which "
                      f"is not the machine's", faults)
        self.assertIn(f"stroke 'push': the piston at {piston} pushes into "
                      f"{stray}, which the rule does not claim", faults)
        self.assertIn(f"stroke 'push' would move 2 blocks -- {stray}, "
                      f"{slime} -- where its rule declares {slime}", faults)

    def test_a_stroke_declaring_two_moves_where_one_moves(self):
        """A plain stone pushed east drags nothing over it, so a stroke
        declaring that block and the one over it moves one."""
        over = (5, 65, 4)
        placed = pusher(extra=[Part.block((1, 1, 0), STONE)],
                        moves=((1, 0, 0), (1, 1, 0)),
                        sweep=((2, 0, 0), (2, 1, 0))).at(*AT)
        self.assertEqual(motion_check(placed).faults, (
            f"stroke 'push' would move 1 block -- {BLOCK} -- where its rule "
            f"declares {BLOCK}, {over}",))

    def test_the_bridges_twin_does_not_come_back(self):
        """Not sticky, the bridge's piston pushes the deck out and leaves
        it there as it retracts: the stroke, declared to return, does not,
        and the fault names the deck's home, which holds air where its
        rest has the deck block."""
        found = motion_check(bridge(sticky=False).at(*BRIDGE_AT))
        self.assertEqual(found.faults, (
            f"stroke 'deck' does not come back as its rule declares: pulled "
            f"back, {HOME} holds {AIR}, where its rest has {STONE}",))
        self.assertEqual(found.swept, frozenset({HOME, DECK}))

    def test_a_stroke_left_out_is_held_to_staying_out(self):
        """The plain pusher declared not to return is right; declared to
        return it is a fault, since a plain piston pulls nothing back. And
        the sticky one declared not to return is a fault: it brings the
        block back."""
        self.assertEqual(motion_check(pusher().at(*AT)).faults, ())
        self.assertEqual(motion_check(pusher(returns=True).at(*AT)).faults, (
            f"stroke 'push' does not come back as its rule declares: pulled "
            f"back, {BLOCK} holds {AIR}, where its rest has {STONE}",))
        self.assertEqual(
            motion_check(pusher(sticky=True, returns=False).at(*AT)).faults,
            (f"stroke 'push' does not leave its blocks out as its rule "
             f"declares: pulled back, {SWEEP} holds {AIR}, where its "
             f"extension left {STONE}",))

    def test_a_stroke_found_out_is_judged_from_its_rest(self):
        """A scene holding the sticky pusher out judges as one at rest:
        the rule's rest is laid over the stroke's cells first."""
        _, save = self.scene()
        placed = pusher(sticky=True).at(*AT)
        lay(save, placed, placed.world_pose("push"))
        found = motion_check(placed, save)
        self.assertEqual(found.poses, (("push", "out"),))
        self.assertEqual(found._replace(poses=()),
                         motion_check(placed)._replace(poses=()))

    def test_a_stroke_found_moving_is_named_and_not_judged(self):
        _, save = self.scene()
        placed = pusher(sticky=True).at(*AT)
        lay(save, placed)
        mid_extension(save)
        found = motion_check(placed, save)
        self.assertEqual(found, MotionCheck(
            (), (f"stroke 'push': mid-stroke, a moving piston at {BLOCK}: "
                 f"what it moves is judged once it has come to rest",),
            (), (("push", "moving"),), frozenset()))

    def test_two_pistons_whose_cells_meet_are_named_once(self):
        """A second piston, declaring no stroke, pushing south into the
        cell the first's block lands in: the pair is named once, at the
        first cell they share, beside what each finds alone, the pistons
        in ``(y, z, x)`` order of their cells."""
        second = Part.piston((2, 0, -1), pushing="south")
        placed = pusher(extra=[second]).at(*AT)
        found = motion_check(placed)
        self.assertIn(f"the piston at (6, 64, 3) and stroke 'push' move "
                      f"through one cell, {SWEEP}: the order they fire in is "
                      f"not judged until strokes are programmed (M2)",
                      found.unjudged)
        self.assertEqual(sum("move through one cell" in entry
                             for entry in found.unjudged), 1)

    def test_an_undeclared_piston_that_would_not_move_is_not_judged(self):
        """Obsidian before a piston declaring no stroke: blocked, which for
        a declared stroke is a fault, is here an entry not judged, the
        model's words inside it."""
        found = motion_check(pusher(moved=OBSIDIAN, stroke=False).at(*AT))
        self.assertEqual(found.faults, ())
        self.assertEqual(len(found.unjudged), 1, found.unjudged)
        entry = found.unjudged[0]
        self.assertTrue(entry.startswith(
            f"the piston at {PISTON} declares no stroke: pushed east it "
            f"would not move -- "), entry)
        self.assertTrue(entry.endswith(
            " -- and whether it should is not judged"), entry)
        self.assertIn(f"{OBSIDIAN} at {BLOCK}", entry)

    def test_a_travel_the_model_cannot_judge_is_named(self):
        """The sticky pusher at the last generated column of the scene,
        its stone pushed into a chunk that is not there: the model's
        ``Unknown``, an entry not judged and never a fault."""
        _, save = self.scene()
        placed = pusher(sticky=True).at(46, 63, 4)
        lay(save, placed)
        found = motion_check(placed, save)
        self.assertEqual(found.faults, ())
        self.assertEqual(found.unjudged,
                         ("stroke 'push': chunk (3, 0) is not generated",))
        self.assertEqual(found.judged, ("motion",))

    def test_the_pose_out_is_held_to_what_the_model_leaves(self):
        """A guard on the declaration's geometry: where the stroke's pose
        out says gold lands where the model leaves the stone, the first
        cell that differs is named."""
        placed = pusher(sticky=True).at(*AT)
        honest = type(placed).world_pose

        def pose(self, name):
            out = dict(honest(self, name))
            out[SWEEP] = BlockState.parse("minecraft:gold_block")
            return out

        with mock.patch.object(type(placed), "world_pose", pose):
            found = motion_check(placed)
        self.assertEqual(found.faults, (
            f"stroke 'push' leaves {SWEEP} holding {STONE} once out, where "
            f"its rule's pose has minecraft:gold_block",))

    def test_a_sticky_return_dragging_a_block_of_the_machines(self):
        """Slime on a sticky piston's arm, and a stone of the machine's
        beside the cell the slime is pushed into, kept clear for access:
        the extension moves the slime alone, as declared, and the return
        pulls the stone back with it, one cell west into the access cell
        -- inside the claim, so the model says nothing, and still the
        machine no longer stands as its rule lays it."""
        placed = Circuit(
            [Part.piston((0, 0, 0), pushing="east", sticky=True),
             Part.slime((1, 0, 0)), Part.block((2, 0, 1), STONE),
             Part.block((0, 0, -1), SMOOTH, casing=True),
             Part.lever((0, 1, -1), on="down")],
            name="drag", volume={(2, 0, 0): "sweep", (1, 0, 1): "access"},
            strokes=[Stroke("push", (0, 0, 0), ((1, 0, 0),), True)]
        ).at(4, 66, 4)
        self.assertEqual(motion_check(placed).faults, (
            "stroke 'push' would pull back 1 block its extension did not "
            "move -- (6, 67, 5) -- where its rule moves (6, 67, 4)",))

    def test_a_piston_taken_away_is_a_fault_and_the_model_is_not_asked(self):
        """The world's cell of the machine's piston holding stone, air or
        a plain piston where the rule has a sticky one: a fault naming
        what stands there, the model asked nothing of it. A piston whose
        cell cannot be read is named and not judged."""
        rule = "minecraft:sticky_piston[extended=false,facing=east]"
        for found in (STONE, AIR, "minecraft:piston[facing=east]"):
            with self.subTest(found=found):
                _, save = self.scene()
                placed = pusher(sticky=True).at(*AT)
                lay(save, placed)
                save.set_block(*PISTON, found)
                stands = BlockState.parse(found).canonical()
                with mock.patch("heaton_voxel.craft.motion.replay",
                                side_effect=AssertionError("asked")):
                    checked = motion_check(placed, save)
                self.assertEqual(checked.faults, (
                    f"stroke 'push': {PISTON} holds {stands}, where the rule "
                    f"has its {rule}",))
                self.assertEqual(checked.unjudged, ())
                self.assertIn(f"stroke 'push': {PISTON} holds {stands}, where "
                              f"the rule has its {rule}",
                              verify(placed, save, motion=True))
        _, save = self.scene()
        found = motion_check(pusher(sticky=True).at(4000, 63, 4000), save)
        self.assertEqual(found.faults, ())
        self.assertEqual(found.unjudged, (
            "stroke 'push': (4000, 64, 4000): nothing to read -- chunk "
            "(250, 250) is not generated",))

    def test_an_undeclared_piston_mid_retraction_is_named(self):
        """A piston with no stroke, found as it starts to retract -- its
        own cell a moving piston -- has no pose to skip it by: it is named
        mid-stroke and not judged, never asked of the model."""
        _, save = self.scene()
        placed = pusher(sticky=True, stroke=False).at(*AT)
        lay(save, placed)
        mid_retraction(save)
        found = motion_check(placed, save)
        self.assertEqual(found.faults, ())
        self.assertEqual(found.unjudged, (
            f"the piston at {PISTON}: mid-stroke, a moving piston at "
            f"{PISTON}: what it moves is judged once it has come to rest",))
        self.assertIn(f"not judged: {found.unjudged[0]}",
                      verify(placed, save, motion=True))


class JammedTests(MotionCase):
    """A piston of the machine's held back at rest -- powered, its
    structure not resolving -- is a fault of the rest check (check 12):
    the game holds it retracted and extends it at its next update once
    what holds it has gone (``checkIfExtend`` asked from
    ``neighborChanged``, ``onPlace`` and ``setPlacedBy`` alone, javap
    26.3), and no rule declares one. Each row is the signal check over a
    scene with the circuit as the plan, as the writer runs it."""

    WORDS = ("a piston held back at rest extends at its next update once "
             "what holds it has gone -- at once where that stands beside it "
             "-- and no rule here declares one")

    @staticmethod
    def jam(*, before=OBSIDIAN, power: bool = True) -> Circuit:
        """A piston pushing east; ``before`` the block before it, the
        machine's own, unless None; a block of redstone south of it, which
        powers it at its own cell, unless ``power`` is false."""
        parts = [Part.piston((0, 0, 0), pushing="east")]
        if before is not None:
            parts.append(Part.block((1, 0, 0), before))
        if power:
            parts.append(Part.block((0, 0, 1), REDSTONE))
        return Circuit(parts, name="jam")

    def faults(self, circuit, world=()) -> list:
        _, save = self.scene()
        for cell, state in world:
            save.set_block(*cell, state)
        placed = circuit.at(*AT)
        return [str(fault) for fault in signal_check(
            placed, save, overlay=placed.world_cells()).faults]

    def jammed(self) -> list:
        """The one fault of a piston at :data:`PISTON` held back by
        obsidian at :data:`BLOCK`: the rest report's note on it, then the
        words of the refusal."""
        return [f"{PISTON} minecraft:piston[extended=false,facing=east]: is "
                f"powered and stays retracted: the piston at {PISTON} cannot "
                f"push {OBSIDIAN} at {BLOCK}: it is IMMOVEABLE: {self.WORDS}"]

    def test_a_piston_powered_against_obsidian_of_its_own_is_refused(self):
        self.assertEqual(self.faults(self.jam()), self.jammed())

    def test_the_fault_is_a_type_of_its_own_and_no_string(self):
        """The surroundings rule's faults are strings and the model's are
        not, so a caller -- the writer's refusal -- tells a jam from a
        thing beside the machine by its type: a ``_JammedFault`` carrying
        the rest report's ``Jammed``, its cell the piston's, and its words
        the refusal's."""
        _, save = self.scene()
        placed = self.jam().at(*AT)
        faults = signal_check(placed, save,
                              overlay=placed.world_cells()).faults
        self.assertEqual(len(faults), 1, faults)
        fault = faults[0]
        self.assertIsInstance(fault, _JammedFault)
        self.assertNotIsInstance(fault, str)
        self.assertEqual(fault.cell, PISTON)
        self.assertEqual((fault.jam.cell, fault.jam.at), (PISTON, BLOCK))
        self.assertEqual([str(fault)], self.jammed())

    def test_against_stone_it_would_extend_a_rest_fault_of_its_own(self):
        faults = self.faults(self.jam(before=STONE))
        self.assertEqual(len(faults), 1, faults)
        self.assertTrue(faults[0].startswith(
            f"{PISTON} minecraft:piston[extended=false,facing=east]: would "
            f"extend"), faults)
        self.assertNotIn("held back", faults[0])

    def test_unpowered_it_is_at_rest(self):
        self.assertEqual(self.faults(self.jam(power=False)), [])

    def test_held_by_obsidian_of_the_worlds_it_is_refused_still(self):
        self.assertEqual(self.faults(self.jam(before=None),
                                     [(BLOCK, OBSIDIAN)]), self.jammed())

    def test_a_jammed_piston_of_the_worlds_own_adds_no_fault(self):
        """A piston of the world's, powered by a block of redstone and
        held by obsidian, three blocks and more from every machine cell
        (out of the skin's two): the machine's faults are the same with it
        as without it, since the rest check reads the machine's cells."""
        world = [((10, 64, 4), "minecraft:piston[facing=east]"),
                 ((11, 64, 4), OBSIDIAN), ((10, 64, 5), REDSTONE)]
        for circuit in (self.jam(power=False), self.jam(before=STONE)):
            with self.subTest(circuit=circuit.parts):
                self.assertEqual(self.faults(circuit, world),
                                 self.faults(circuit))


class PistonSinkTests(MotionCase):
    """A piston as a signal net's sink, read by the signal check (check
    12): the model's settle follows no stroke, reading a cell a carried
    block reaches as laid wherever another cell reads it, and counts no
    delay, so beside another piston of the machine's, or a redstone torch
    or a comparator of it that may pulse the sink, whether the net reaches
    it is named as not judged, reached or not, and never a fault. A lone
    piston with neither keeps the model's answer, reached or unreached.
    What the settle alone reads of each case the guard is kept for is held
    below, so that the guard is narrowed once the settle sees one."""

    NOT_JUDGED = (f"net n: {PISTON}: whether the net reaches the piston at "
                  f"{PISTON} is not judged: ")
    UNREACHED = (f"with the lever at (4, 64, 1) thrown the piston at "
                 f"{PISTON} stays retracted, as it is at rest")

    @staticmethod
    def netted(extra=(), *, source=(0, 1, 1)) -> Circuit:
        """The pusher with ``extra`` parts and one net, ``n``, from the
        lever at ``source`` to its piston."""
        made = pusher(extra=extra)
        return Circuit(made.parts, name="pusher", volume={(2, 0, 0): "sweep"},
                       strokes=made.strokes,
                       nets=[Net("n", (source,), ((0, 0, 0),))])

    #: A floor lever three north of the piston, at (4, 64, 1), which
    #: reaches nothing of it.
    FAR = Part.lever((0, 0, -3), on="down")

    def check(self, circuit):
        _, save = self.scene()
        placed = circuit.at(*AT)
        overlay = placed.world_cells()
        overlay.update(dict.fromkeys(placed.world_volume(), AIR))
        found = signal_check(placed, save, overlay=overlay)
        return [str(fault) for fault in found.faults], list(found.unjudged)

    def test_a_lone_piston_reached_says_nothing(self):
        self.assertEqual(self.check(self.netted()), ([], []))

    def test_a_lone_piston_unreached_is_the_models_fault(self):
        faults, unjudged = self.check(
            self.netted([self.FAR], source=(0, 0, -3)))
        self.assertEqual(faults, [f"net n: {PISTON}: unreached: "
                                  f"{self.UNREACHED}"])
        self.assertEqual(unjudged, [])

    def test_beside_another_piston_reached_is_not_judged(self):
        """The second piston, unpowered and declaring no stroke, meets no
        cell of the first's."""
        faults, unjudged = self.check(self.netted(
            [Part.piston((2, 0, -2), pushing="north")]))
        self.assertEqual(faults, [])
        self.assertEqual(unjudged, [
            f"{self.NOT_JUDGED}another piston of the machine's, at "
            f"(6, 64, 2), may travel as the circuit settles, and the signal "
            f"model, which follows no stroke, reads a cell a block is "
            f"carried into as it was laid wherever another cell reads it -- "
            f"dust beside a block of redstone carried up to it, say"])

    def test_beside_another_piston_unreached_is_not_judged(self):
        faults, unjudged = self.check(self.netted(
            [self.FAR, Part.piston((2, 0, -2), pushing="north")],
            source=(0, 0, -3)))
        self.assertEqual(faults, [])
        self.assertEqual(len(unjudged), 1, unjudged)
        self.assertTrue(unjudged[0].startswith(self.NOT_JUDGED), unjudged)
        self.assertTrue(unjudged[0].endswith(
            f"; the model alone reads: {self.UNREACHED}"), unjudged)

    def test_a_torch_of_the_machines_that_may_pulse_it(self):
        """A lit torch on the floor at (4, 64, -1), two blocks past the
        far lever, powering nothing of the piston's: unreached is named as
        not judged, with what the model alone read."""
        faults, unjudged = self.check(self.netted(
            [self.FAR, Part.torch((0, 0, -5), on="down")], source=(0, 0, -3)))
        self.assertEqual(faults, [])
        self.assertEqual(unjudged, [
            f"{self.NOT_JUDGED}a redstone torch or a comparator of the "
            f"machine's, at (4, 64, -1), may pulse it as the circuit "
            f"settles, and the signal model counts each update as one round "
            f"and never its delay, so a pulse made by paths of unequal delay "
            f"meeting at the piston is not seen; the model alone reads: "
            f"{self.UNREACHED}"])

    @staticmethod
    def settled(cells: dict, lever, thrown: str):
        """``cells`` floored with stone, brought to rest by the settle, then
        settled again with the lever at ``lever`` laid as ``thrown``."""
        cells = dict(cells)
        for (x, y, z) in list(cells):
            if y == 0:
                cells.setdefault((x, -1, z), STONE)
        cells.update(settle(PlanView.of(cells), list(cells)).states)
        return settle(PlanView.of(cells), list(cells),
                      forced={lever: BlockState.parse(thrown)})

    def test_the_settle_alone_misses_a_block_of_redstone_carried_to_dust(self):
        """The other-piston clause's residual. A piston at the origin
        facing east pushes a block of redstone from (1, 0, 0) to (2, 0, 0),
        beside the dust at (3, 0, 0) that feeds a second piston at
        (4, 0, 0): in the game the second extends. The settle names the
        first's travel and reads the dust as laid, so the second stays
        retracted and is not named. When this fails the settle sees it,
        and ``_piston_sinks_unsettled``'s clause may narrow."""
        wire = ("minecraft:redstone_wire[east=side,north=side,power=0,"
                "south=side,west=side]")
        found = self.settled({
            (0, 0, 0): "minecraft:piston[extended=false,facing=east]",
            (1, 0, 0): REDSTONE,
            (0, 1, 0): "minecraft:lever[face=floor,facing=north,powered=false]",
            (3, 0, 0): wire,
            (4, 0, 0): "minecraft:piston[extended=false,facing=east]"},
            (0, 1, 0), "minecraft:lever[face=floor,facing=north,powered=true]")
        self.assertEqual(str(found.states[(0, 0, 0)]),
                         "minecraft:piston[extended=true,facing=east]")
        self.assertEqual(str(found.states[(4, 0, 0)]),
                         "minecraft:piston[extended=false,facing=east]")
        self.assertNotIn((4, 0, 0), [entry.cell for entry in found.unjudged])

    def test_the_settle_alone_misses_a_pulse_of_unequal_delays(self):
        """The inverter clause's residual. A wall lever on the stone at
        the origin feeds a wall torch at (1, 0, 0), beside the piston at
        (2, 0, 0) it holds out, and a repeater at delay 4 whose dust comes
        round to the piston: thrown, the torch drops the piston's power
        after two game ticks and the repeater restores it after eight, so
        in the game the piston comes in and goes out again. The settle
        counts no delay: it reads the piston extended, with nothing
        unjudged. When this fails the settle sees it, and the clause may
        narrow."""
        wire = ("minecraft:redstone_wire[east=side,north=side,power=0,"
                "south=side,west=side]")
        found = self.settled({
            (0, 0, 0): STONE,
            (-1, 0, 0): "minecraft:lever[face=wall,facing=west,powered=false]",
            (1, 0, 0): "minecraft:redstone_wall_torch[facing=east,lit=true]",
            (0, 0, -1): "minecraft:repeater[delay=4,facing=south,"
                        "locked=false,powered=false]",
            (0, 0, -2): wire, (1, 0, -2): wire, (2, 0, -2): wire,
            (2, 0, -1): wire,
            (2, 0, 0): "minecraft:piston[extended=true,facing=south]",
            (2, 0, 1): "minecraft:piston_head[facing=south,short=false,"
                       "type=normal]"},
            (-1, 0, 0), "minecraft:lever[face=wall,facing=west,powered=true]")
        self.assertEqual(str(found.states[(1, 0, 0)]),
                         "minecraft:redstone_wall_torch[facing=east,lit=false]")
        self.assertEqual(str(found.states[(2, 0, 0)]),
                         "minecraft:piston[extended=true,facing=south]")
        self.assertEqual(list(found.unjudged), [])


#: The pistons family's fixture, which the game's run of the retractable
#: bridge wrote, and the command that writes it again.
PISTONS = os.path.join(_ROOT, "fixtures", "machines", "pistons.json")
PISTONS_RERUN = ("to run the family again: python tools/probe_machines.py "
                 "--version 26.3 --rule RetractableBridge")

#: The bridge the game ran: the catalog's sample, on stone with a smooth
#: stone deck.
VENDORED = RetractableBridge(casing=STONE, deck=SMOOTH)


@functools.lru_cache(maxsize=None)
def pistons_fixture():
    """``fixtures/machines/pistons.json`` as JSON, read once a process, or
    None where the file is not there; a test reading it fails, naming
    the file, rather than skipping."""
    try:
        with open(PISTONS, encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return None


def box_cells(snapshot, size) -> dict:
    """``{cell: state text}`` of one snapshot of a vendored trace: each
    cell of the case's structure box -- its cells and the volume it keeps
    clear -- and a margin of one round it, ``x`` fastest, then ``z``, then
    ``y`` -- the order a structure box is indexed in -- relative to the
    low corner of the layout's cells. Across ``x`` and ``z`` the margin
    runs from -1 to the case's ``size``; up ``y`` it runs from -1 past the
    top of the volume, which may stand a row or more over the cells'
    ``size``, and since ``y`` is the slowest index and the volume reaches
    only upward, the low corner is shared and no row is misread. The
    snapshot's cell count must be a whole number of ``x``-``z`` layers."""
    width, _, length = (side + 2 for side in size)
    if len(snapshot["cells"]) % (width * length):
        raise AssertionError(
            f"a snapshot of {len(snapshot['cells'])} cells is no whole "
            f"number of {width} x {length} layers")
    palette = snapshot["palette"]
    return {(index % width - 1, index // (width * length) - 1,
             index // width % length - 1): palette[slot]
            for index, slot in enumerate(snapshot["cells"])}


class PoseTests(MotionCase):
    """``stroke_poses`` over a scene written to a pose: at rest as the
    circuit lays it, and neither with the pushed block one cell aside;
    out and moving laid here by hand, and laid from the game's own
    snapshots ``out`` and ``mid`` of the retractable bridge
    (``fixtures/machines/pistons.json``) in each of its eight frames --
    every state and block entity the game recorded in the box and its
    margin, a moving piston's block entity given the id the game's own
    type for its block names, since the driver records it without one.
    Where the fixture or either snapshot is missing a test fails, naming
    the file and the command that writes it, and never skips."""

    def vendored_pose(self, name: str, facing: str, mirrored: bool):
        """``(cells, tiles, size)`` of snapshot ``name`` of
        ``retractable_bridge`` at ``(facing, mirrored)``, read from
        :data:`PISTONS`: ``{layout cell: BlockState}`` over the box and its
        margin, ``{layout cell: TagCompound}`` of its block entities, each
        with its ``id``, and the layout's size. Fails, naming the
        fixture, where it holds no such snapshot."""
        where = (f"fixtures/machines/pistons.json holds no snapshot "
                 f"{name!r} of retractable_bridge facing {facing}"
                 f"{' mirrored' if mirrored else ''}; {PISTONS_RERUN}")
        data = pistons_fixture()
        if data is None:
            self.fail(f"fixtures/machines/pistons.json is not there; "
                      f"{PISTONS_RERUN}")
        found = [case for case in data.get("cases", ())
                 if (case.get("rule"), case.get("facing"),
                     case.get("mirrored")) == ("retractable_bridge", facing,
                                               mirrored)]
        if len(found) != 1:
            self.fail(where)
        case, = found
        snapshot = (data.get("traces", {}).get(case.get("trace"), {})
                    .get("snapshots", {}).get(name))
        if snapshot is None:
            self.fail(where)
        cells = {cell: BlockState.parse(text) for cell, text
                 in box_cells(snapshot, case["size"]).items()}
        tiles = {}
        for key, text in snapshot["block_entities"].items():
            cell = tuple(int(part) for part in key.split(","))
            tag = parse_snbt(text)
            tag["id"] = TagString(block_entity_of(cells[cell].name)[0])
            tiles[cell] = tag
        return cells, tiles, tuple(case["size"])

    def lay_vendored(self, name: str, facing: str, mirrored: bool):
        """``(save, placed)``: a fresh scene with the bridge the game ran
        placed facing ``facing`` at :data:`BRIDGE_AT`, its box and margin
        laid from snapshot ``name`` at that frame -- each cell at the low
        corner of the placed cells plus its cell in the snapshot -- and
        the snapshot's block entities written beside them."""
        _, save = self.scene()
        placed = VENDORED.turned(Frame(BRIDGE_AT, facing, mirrored=mirrored))
        cells, tiles, size = self.vendored_pose(name, facing, mirrored)
        low, high = placed.box(volume=False)
        self.assertEqual(tuple(b - a + 1 for a, b in zip(low, high)), size)
        corner = placed.corner()

        def world(cell, corner=corner):
            return tuple(a + b for a, b in zip(corner, cell))

        for cell, state in sorted(cells.items()):
            if not save.set_block(*world(cell), state):
                raise AssertionError(f"{world(cell)} could not be set to "
                                     f"{state}")
        put_tiles(save, {world(cell): tag for cell, tag in tiles.items()})
        return save, placed

    def test_the_piston_play_patched_in_is_the_shipped_tables(self):
        """:data:`PISTON_PLAY`, what every test here patches the play table
        with, is what the shipped ``proven.PLAYED`` holds of a piston's
        base, from the game's runs; and no named choice carries it."""
        for block, props in sorted(PISTON_PLAY.items()):
            with self.subTest(block=block):
                self.assertLessEqual(props, SHIPPED_PLAYED.get(block,
                                                               frozenset()))
                for prop in sorted(props):
                    self.assertNotIn((block, prop), _PLAY_CHOICES)

    def test_the_games_out_reads_out_in_every_frame(self):
        """The game's own snapshot ``out`` of the bridge -- three ticks
        after the lever's pull, the deck block in the gap, the arm under
        it and the base extended -- reads ``out`` in each of the eight
        frames; and ``verify`` in play has nothing to say of it, with the
        lever thrown and the dust powered as the game left them."""
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                save, placed = self.lay_vendored("out", facing, mirrored)
                self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                                 {"deck": ("out", None)})
                with mock.patch.object(proven, "PLAYED",
                                       {**PISTON_PLAY, **BRIDGE_PLAY}):
                    self.assertEqual(verify(placed, save), [])

    def test_the_games_mid_reads_moving_at_the_arms_cell_in_every_frame(self):
        """The game's own snapshot ``mid`` -- a tick after the lever's pull,
        the base standing ``extended=true``, a moving piston in the deck's
        home carrying the arm and saying ``source``, and one in the gap
        carrying the deck block and not saying it (``moveBlocks``, javap
        26.3) -- reads ``moving`` at the deck's home, the first of the
        stroke's cells to hold a moving piston, in each of the eight
        frames. ``verify`` in play finds its blocks conserved, each
        carried block read by its ``blockState`` alone, and at rest says
        it is mid-stroke there."""
        _, tiles, _ = self.vendored_pose("mid", "south", False)
        # Facing south the layout's low corner is the local (0, -3, -2):
        # the deck's home is (0, 1, 2) of the box, the gap (0, 2, 2).
        self.assertEqual(
            sorted((cell, str(BlockState.from_nbt(tag["blockState"])),
                    int(tag["source"]), int(tag["extending"]))
                   for cell, tag in tiles.items()),
            [((0, 1, 2), "minecraft:piston_head[facing=up,short=false,"
                         "type=sticky]", 1, 1),
             ((0, 2, 2), SMOOTH, 0, 1)])
        for facing, mirrored in FRAMES:
            with self.subTest(facing=facing, mirrored=mirrored):
                save, placed = self.lay_vendored("mid", facing, mirrored)
                home = placed.world_cell((0, -2, 0))
                self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                                 {"deck": ("moving", home)})
                with mock.patch.object(proven, "PLAYED",
                                       {**PISTON_PLAY, **BRIDGE_PLAY}):
                    self.assertEqual(verify(placed, save), [])
                    complaints = verify(placed, save, at_rest=True)
                self.assertIn(f"stroke 'deck': not at rest -- mid-stroke, a "
                              f"moving piston at {home}", complaints)

    def test_the_mid_stroke_helpers_lay_the_games_moving_pistons(self):
        """What :func:`mid_extension` and :func:`mid_retraction` lay is the
        form the game leaves: the vendored ``mid`` holds a moving piston of
        the piston's own ``type`` (sticky) at the arm's cell and a
        ``type=normal`` one at the pushed block's, each carrier's
        ``facing`` the piston's own direction (up, 1); laid here facing
        east, the same types, and every carrier facing east (5), the pulled
        block's on a retraction as much as the pushed block's on an
        extension (``moveBlocks``, javap 26.3, 395-446)."""
        cells, tiles, _ = self.vendored_pose("mid", "south", False)
        self.assertEqual(
            [(str(cells[cell]), int(tiles[cell]["facing"]))
             for cell in ((0, 1, 2), (0, 2, 2))],
            [("minecraft:moving_piston[facing=up,type=sticky]", 1),
             ("minecraft:moving_piston[facing=up,type=normal]", 1)])

        def laid(save, cells):
            held = {}
            for cell in cells:
                chunk = save.dimension().chunk(cell[0] >> 4, cell[2] >> 4)
                for tag in chunk.data.get("block_entities", ()):
                    if (int(tag["x"]), int(tag["y"]), int(tag["z"])) == cell:
                        held[cell] = int(tag["facing"])
            return [(str(save.get_block(*cell)), held.get(cell))
                    for cell in cells]

        for lay_mid, cells in ((mid_extension, (BLOCK, SWEEP)),
                               (mid_retraction, (PISTON, BLOCK))):
            with self.subTest(helper=lay_mid.__name__):
                _, save = self.scene()
                lay_mid(save)
                self.assertEqual(laid(save, cells), [
                    ("minecraft:moving_piston[facing=east,type=sticky]", 5),
                    ("minecraft:moving_piston[facing=east,type=normal]", 5)])

    def test_rest(self):
        _, save = self.scene()
        for placed in (pusher(sticky=True).at(*AT), bridge().at(*BRIDGE_AT)):
            with self.subTest(circuit=placed.name):
                lay(save, placed)
                name = placed.strokes[0].name
                self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                                 {name: ("rest", None)})

    def test_neither_names_the_first_cell_that_holds_neither(self):
        """The pushed block one cell north of where the rule lays it: its
        cell holds air, which is neither the block of the rest nor the arm
        of the pose out."""
        _, save = self.scene()
        placed = pusher(sticky=True).at(*AT)
        lay(save, placed)
        save.set_block(*BLOCK, AIR)
        save.set_block(5, 64, 3, STONE)
        self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                         {"push": ("neither", BLOCK)})

    def test_out_and_moving_as_laid_here(self):
        """The circuit's own pose out reads out; the scene ``moveBlocks``
        leaves mid-extension reads moving, at the first cell holding a
        moving piston; and a plan alone reads at rest."""
        _, save = self.scene()
        placed = pusher(sticky=True).at(*AT)
        lay(save, placed, placed.world_pose("push"))
        self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                         {"push": ("out", None)})
        lay(save, placed)
        mid_extension(save)
        self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                         {"push": ("moving", BLOCK)})
        self.assertEqual(stroke_poses(placed,
                                      PlanView.of(placed.world_cells())),
                         {"push": ("rest", None)})
        self.assertEqual(stroke_poses(pusher(stroke=False).at(*AT),
                                      PlanView.over(save)), {})


class VerifyTests(MotionCase):
    """``verify`` reads a declared stroke by its pose: at rest as every
    cell is, out as no complaint but at rest, moving by its blocks
    conserved, and with ``motion=True`` what check 13 finds."""

    def scene_with(self, cells=None):
        _, save = self.scene()
        placed = pusher(sticky=True).at(*AT)
        lay(save, placed, cells(placed) if cells is not None else None)
        return save, placed

    def test_at_rest_there_is_nothing_to_say_in_either_mode(self):
        save, placed = self.scene_with()
        self.assertEqual(verify(placed, save), [])
        self.assertEqual(verify(placed, save, at_rest=True), [])
        self.assertEqual(verify(placed, save, motion=True), [])

    def test_out_is_nothing_in_play_and_one_complaint_at_rest(self):
        save, placed = self.scene_with(lambda p: p.world_pose("push"))
        self.assertEqual(verify(placed, save), [])
        self.assertEqual(verify(placed, save, at_rest=True), [
            f"stroke 'push': not at rest -- the sticky piston at {PISTON} "
            f"stands with its arm out"])

    def test_moving_with_its_blocks_conserved_passes_in_play(self):
        save, placed = self.scene_with()
        mid_extension(save)
        self.assertEqual(verify(placed, save), [])
        self.assertEqual(verify(placed, save, at_rest=True), [
            f"stroke 'push': not at rest -- mid-stroke, a moving piston at "
            f"{BLOCK}"])

    def test_a_carried_block_changed_is_a_complaint_in_both_modes(self):
        """The moving piston carrying gold where the stroke moves stone:
        the blocks are not conserved, whatever its ``source`` says."""
        save, placed = self.scene_with()
        mid_extension(save, carried="minecraft:gold_block")
        complaint = [
            f"stroke 'push': mid-stroke, and the cells it moves hold "
            f"minecraft:sticky_piston[extended=true,facing=east], "
            f"minecraft:piston_head[facing=east,short=false,type=sticky], "
            f"minecraft:gold_block, where its rule moves minecraft:"
            f"sticky_piston[extended=false,facing=east], at most its arm, "
            f"and {STONE}"]
        self.assertEqual(verify(placed, save), complaint)
        self.assertEqual(verify(placed, save, at_rest=True), complaint)

    def test_a_moving_piston_with_no_block_entity_is_a_complaint(self):
        save, placed = self.scene_with()
        mid_extension(save, tiles=False)
        complaints = [f"{cell}: a moving piston with no minecraft:piston "
                      f"block entity to say what it carries"
                      for cell in (BLOCK, SWEEP)]
        self.assertEqual(verify(placed, save), complaints)
        self.assertEqual(verify(placed, save, at_rest=True), complaints)

    def test_the_block_taken_from_the_pose_out_is_compared_cell_by_cell(self):
        """The pose out with its pushed block gone is neither pose, so its
        cells are compared with the rest: the arm where the rule lays the
        stone. The base's ``extended`` is play, and the cell the stone
        would have landed in is the empty sweep."""
        save, placed = self.scene_with(lambda p: p.world_pose("push"))
        save.set_block(*SWEEP, AIR)
        self.assertEqual(verify(placed, save), [
            f"{BLOCK}: holds minecraft:piston_head[facing=east,short=false,"
            f"type=sticky], where the rule has {STONE}"])

    def test_motion_true_adds_the_fault_a_world_obsidian_makes(self):
        save, placed = self.scene_with()
        save.set_block(*SWEEP, OBSIDIAN)
        plain = verify(placed, save)
        self.assertEqual(plain, [
            f"{SWEEP}: holds {OBSIDIAN}, in the space the machine keeps clear "
            f"(sweep)"])
        moved = verify(placed, save, motion=True)
        self.assertEqual(moved[:1], plain)
        self.assertEqual(len(moved), 2, moved)
        self.assertTrue(moved[1].startswith(
            f"stroke 'push': the line the piston at {PISTON} pushes meets "
            f"{OBSIDIAN} at {SWEEP}"), moved)

    def _not_conserved(self, holds: str) -> list:
        return [f"stroke 'push': mid-stroke, and the cells it moves hold "
                f"{holds}, where its rule moves minecraft:sticky_piston"
                f"[extended=false,facing=east], at most its arm, and {STONE}"]

    def test_mid_extension_with_its_base_gone_is_a_complaint(self):
        """Exactly one base: the arm and the stone carried with no piston
        behind them are not the stroke's blocks."""
        save, placed = self.scene_with()
        mid_extension(save)
        save.set_block(*PISTON, AIR)
        complaint = self._not_conserved(
            f"minecraft:piston_head[facing=east,short=false,type=sticky], "
            f"{STONE}")
        self.assertEqual(verify(placed, save), complaint)
        self.assertEqual(verify(placed, save, at_rest=True), complaint)

    def test_mid_retraction_classifies_each_carried_block_by_what_it_is(self):
        """As the retraction starts the base is carried with ``source`` and
        the pulled stone without it: each is read by its ``blockState``
        alone, so the base is the base and the stone the stone, and the
        blocks are conserved."""
        save, placed = self.scene_with()
        mid_retraction(save)
        self.assertEqual(verify(placed, save), [])
        self.assertEqual(verify(placed, save, at_rest=True), [
            f"stroke 'push': not at rest -- mid-stroke, a moving piston at "
            f"{PISTON}"])

    def test_a_block_more_in_the_cells_it_moves_is_a_complaint(self):
        """Each moved block once and nothing more: mid-retraction with gold
        standing where the stone stood out holds a block the stroke does
        not move. And mid-extension carrying a second arm where the stone
        should be carried holds two arms and no stone."""
        gold = "minecraft:gold_block"
        arm = "minecraft:piston_head[facing=east,short=false,type=sticky]"
        save, placed = self.scene_with()
        mid_retraction(save, at_sweep=gold)
        self.assertEqual(verify(placed, save), self._not_conserved(
            f"minecraft:sticky_piston[extended=false,facing=east], {STONE}, "
            f"{gold}"))
        save, placed = self.scene_with()
        mid_extension(save, carried=arm)
        self.assertEqual(verify(placed, save), self._not_conserved(
            f"minecraft:sticky_piston[extended=true,facing=east], {arm}, "
            f"{arm}"))

    def test_motion_is_a_flag(self):
        save, placed = self.scene_with()
        with self.assertRaises(NBTError):
            verify(placed, save, motion="yes")


class SurroundingsTests(MotionCase):
    """The surroundings rule (check 12's first part) with a stroke: a
    sculk sensor hears a piston as it moves; a block of the world's that
    stands on what a stroke moves away goes; and water within two blocks
    of a cell a stroke moves runs. Each beside a twin it does not
    refuse."""

    def faults(self, circuit, world=()) -> list:
        _, save = self.scene()
        for cell, state in world:
            save.set_block(*cell, state)
        placed = circuit.at(*AT)
        overlay = placed.world_cells()
        overlay.update(dict.fromkeys(placed.world_volume(), AIR))
        return [str(fault) for fault in signal_check(
            placed, save, overlay=overlay).faults]

    def test_a_sculk_sensor_hears_the_piston_when_it_moves(self):
        """Six blocks from the piston and seven from the lever, a sculk
        sensor hears the piston first (``triggerEvent`` sends
        ``BLOCK_ACTIVATE`` from its base, javap 26.3); nine from the piston
        and ten from the lever it hears neither."""
        near = (4, 64, -2)
        sensor = "minecraft:sculk_sensor"
        self.assertEqual(self.faults(pusher(), [(near, sensor)]),
                         [f"minecraft:sculk_sensor[power=0,sculk_sensor_phase="
                          f"inactive,waterlogged=false] at {near} hears the "
                          f"piston at {PISTON} when it moves, and answers "
                          f"what it hears within 8 blocks with a signal of "
                          f"its own"])
        self.assertEqual(self.faults(pusher(), [((4, 64, -5), sensor)]), [])

    def test_a_world_torch_on_the_pushed_blocks_side_goes_once_out(self):
        """A wall torch hung on the north side of the block the stroke
        pushes stands at rest, and once out the arm's side does not hold
        it. Declaring no stroke, the same piston is judged at rest
        alone."""
        torch = (5, 64, 3)
        world = [(torch, "minecraft:wall_torch[facing=north]")]
        faults = self.faults(pusher(), world)
        self.assertEqual(len(faults), 1, faults)
        self.assertTrue(faults[0].startswith(
            f"minecraft:wall_torch[facing=north] at {torch} stands on what "
            f"stroke 'push' moves away: "), faults)
        self.assertEqual(self.faults(pusher(stroke=False), world), [])

    def test_water_two_blocks_from_the_sweep_runs(self):
        """A water source two blocks east of the cell the pushed block
        lands in: that cell changes in play, so the water is a fault. Four
        from the piston and further from the lever, it is none where the
        piston declares no stroke."""
        water = (8, 64, 4)
        faults = self.faults(pusher(), [(water, "minecraft:water")])
        self.assertTrue(faults, "the water is a fault")
        self.assertTrue(all(fault.startswith(
            f"an update from {SWEEP} in play reaches the water at {water}, "
            f"which then ") for fault in faults), faults)
        self.assertEqual(self.faults(pusher(stroke=False, volume=False),
                                     [(water, "minecraft:water")]), [])


# --------------------------------------------------------------------------
# The writer
# --------------------------------------------------------------------------

#: The bridge as its rule lays it in stone, and its twin, each at
#: :data:`BRIDGE_AT`, whose cells are :func:`bridge`'s.
RULE = RetractableBridge(casing=STONE, deck=STONE)

#: Where the bridge's lever and dust stand, at :data:`BRIDGE_AT`.
LEVER = (11, 64, 10)
DUST = (11, 62, 10)

#: The play a bridge at work stands in: its lever thrown and its dust
#: powered, what a test patches ``proven.PLAYED`` with to lay one so.
BRIDGE_PLAY = {"minecraft:lever": frozenset({"powered"}),
               "minecraft:redstone_wire": frozenset({"power"})}


def thrown(placed) -> dict:
    """The bridge ``placed`` out, its lever thrown and its dust carrying
    the 15 the lever's block gives it: the pose its stroke ``deck`` stands
    in with the lever on, laid by hand from the circuit's own pose."""
    cells = placed.world_pose("deck")
    cells[LEVER] = BlockState.parse(
        "minecraft:lever[face=floor,facing=north,powered=true]")
    cells[DUST] = BlockState.parse("minecraft:redstone_wire[power=15]")
    return cells


def netted(circuit, name: str = "push", lever=(0, 1, 1),
           sink=(0, 0, 0)) -> Circuit:
    """``circuit`` with one signal net, ``name``, from its lever at
    ``lever`` to ``sink`` -- its piston by default -- so the writer's
    signal check judges what reaches what, as a rule's net makes it."""
    return Circuit(circuit.parts, name=circuit.name,
                   volume=circuit.volume or None, strokes=circuit.strokes,
                   nets=[Net(name, (lever,), (sink,))])


#: A lever and a lamp on the scene's own stone, its net the lever to the
#: lamp: a machine with no piston.
LAMP_LINE = Circuit([Part.block((0, -1, 0), STONE, casing=True),
                     Part.block((1, -1, 0), STONE, casing=True),
                     Part.lever((0, 0, 0), on="down"), Part.lamp((1, 0, 0))],
                    name="lamp", nets=[Net("light", ((0, 0, 0),),
                                           ((1, 0, 0),))])


class WriterMotionCase(MotionCase):
    """A test of the writer with pistons, over the verdict and class tables
    patched empty (``proven.CLASSES`` made where the shipped table has none
    yet), so no shipped verdict is read; the play table is ``self.played``,
    :data:`PISTON_PLAY` until a test adds to it."""

    def setUp(self):
        super().setUp()
        self.verdicts: dict = {}
        self.played: dict = dict(PISTON_PLAY)
        for name, table in (("VERDICTS", self.verdicts),
                            ("PLAYED", self.played), ("CLASSES", {})):
            patcher = mock.patch.object(proven, name, table, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def session(self):
        """``(directory, save, b)``: a fresh scene and a Builder over it."""
        directory, save = self.scene()
        return directory, save, Builder(save)

    def assertRefused(self, b, directory, save, call, *pieces):
        """``call()`` is refused, its message holding each of ``pieces``,
        and leaves nothing written: the scene as set up is saved first.
        Returns the refusal."""
        save.save()
        before = regions(directory)
        drawn = b.rng.getstate()
        with self.assertRaises(Refused) as caught:
            call()
        for piece in pieces:
            self.assertIn(piece, str(caught.exception))
        self.assertNothingWritten(directory, save, b, before=before,
                                  drawn=drawn)
        return caught.exception

    @staticmethod
    def write(b, placed, **given):
        """The bridge's way through the writer: at ``proof="static"`` unless
        told, into the scene's stone, its walk left out."""
        given.setdefault("proof", "static")
        return b.machine(placed, walk=False, dig=True, **given)


class WriterTests(WriterMotionCase):
    """Check 13 through ``Builder.machine``: the twin and each hand-built
    faulty circuit refused with nothing written; a piston declaring no
    stroke refused as not judged at ``proof="static"`` and, under a patched
    ``run`` verdict, written and named; the check and the aspect a piston
    adds, and neither where there is none."""

    def test_the_twin_is_refused_by_its_motion_fault_alone(self):
        """Not sticky, the bridge's piston leaves the deck block out as it
        retracts: over an empty verdict table at ``proof="static"`` the
        twin's refusal carries exactly that motion fault, naming the deck's
        home, and nothing is written -- so the check that refuses it is 13,
        not a verdict wanting or a failure in the game. The rule itself is
        written under the same patch, its stroke at rest."""
        twin = RULE.twin().at(*BRIDGE_AT)
        fault = (f"stroke 'deck' does not come back as its rule declares: "
                 f"pulled back, {HOME} holds {AIR}, where its rest has "
                 f"{STONE}")
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save, lambda: self.write(b, twin),
            f"machine 'retractable bridge, piston not sticky' cannot be "
            f"written: its pistons would not move as its rule says -- "
            f"{fault}. Nothing was written")
        self.assertEqual(refused.faults, [fault])
        result = self.write(b, RULE.at(*BRIDGE_AT))
        self.assertEqual(result.proof.level, "static")
        self.assertEqual(result.strokes, (("deck", "rest"),))
        lines = result.describe().splitlines()
        self.assertIn("strokes: deck at rest", lines)
        checks = next(line for line in lines
                      if line.startswith("checks made: "))
        self.assertIn(", rest, declared nets, motion, written as planned",
                      checks)
        self.assertIn(
            "what a stroke does to whatever stands in its way that is no "
            "block -- a player, a mob, a cart, an item -- and the order "
            "strokes fire in: the proof line says whether the game has run "
            "it", result.unjudged)

    def test_each_hand_built_faulty_circuit_is_refused(self):
        """Each fault check 13 finds refuses the write whole: obsidian
        where the stroke pushes (blocked); a torch of the machine's where
        the pushed block lands (popped, and the push set short); a stroke
        declaring a block it does not move; and slime beside a stone of the
        world's (the world's block moved). Each written under a patched
        ``run`` verdict, so its declared nets, or a net it lacks, are
        named rather than refused at check 12, and the refusal is check
        13's alone: its faults are check 13's over the world with the plan
        laid, and nothing is written."""
        stray = (5, 67, 3)
        slime = Circuit(
            [Part.piston((0, 0, 0), pushing="east"), Part.slime((1, 0, 0)),
             Part.block((0, 0, 1), SMOOTH, casing=True),
             Part.lever((0, 1, 1), on="down")],
            name="slime", volume={(2, 0, 0): "sweep"},
            strokes=[Stroke("push", (0, 0, 0), ((1, 0, 0),), False)]
        ).at(4, 66, 4)
        cases = (
            ("obsidian", pusher(moved=OBSIDIAN).at(*AT), (),
             f"{OBSIDIAN} at {BLOCK}"),
            ("torch", pusher(extra=[Part.block((2, 0, 0),
                                               "minecraft:torch")],
                             moves=((1, 0, 0), (2, 0, 0)),
                             sweep=((3, 0, 0),)).at(*AT), (),
             f"would pop minecraft:torch at {SWEEP}"),
            ("two moves", pusher(extra=[Part.block((1, 1, 0), STONE)],
                                 moves=((1, 0, 0), (1, 1, 0)),
                                 sweep=((2, 0, 0), (2, 1, 0))).at(*AT), (),
             f"stroke 'push' would move 1 block -- {BLOCK} -- where its rule "
             f"declares {BLOCK}, (5, 65, 4)"),
            ("slime", slime, ((stray, STONE),),
             f"stroke 'push' would move {STONE} at {stray}, which is not the "
             f"machine's"))
        for label, placed, world, piece in cases:
            with self.subTest(circuit=label):
                self.verdicts.clear()
                self.verdicts.update(switch_verdicts(circuit=placed))
                directory, save, b = self.session()
                for cell, state in world:
                    save.set_block(*cell, state)
                expected = motion_check(placed, save,
                                        overlay=placed.world_cells()).faults
                refused = self.assertRefused(
                    b, directory, save,
                    lambda: self.write(b, placed, proof="run"),
                    f"machine {placed.name!r} cannot be written: its pistons "
                    f"would not move as its rule says -- ")
                self.assertEqual(refused.faults, list(expected))
                self.assertTrue(any(piece in fault
                                    for fault in refused.faults),
                                refused.faults)

    def test_an_undeclared_piston_is_not_judged_below_run(self):
        """The pusher declaring no stroke pushes its block into the cell it
        keeps clear, so nothing is a fault, and what it moves is not judged:
        at ``proof="static"`` that entry refuses it, nothing written; under
        a patched ``run`` verdict it is written and the entry named in the
        result, beside the aspect a piston adds."""
        placed = netted(pusher(stroke=False)).at(*AT)
        entry = (f"the piston at {PISTON} declares no stroke: pushed east it "
                 f"would move 1 block, and whether it should is not judged")
        directory, save, b = self.session()
        refused = self.assertRefused(
            b, directory, save, lambda: b.machine(placed, proof="static"),
            f"machine 'pusher' cannot be written: what its pistons would "
            f"move is not all judged -- not judged, and the game has not run "
            f"this layout: {entry}. Nothing was written")
        self.assertEqual(refused.faults, [
            f"not judged, and the game has not run this layout: {entry}"])
        self.verdicts.update(switch_verdicts(circuit=placed))
        result = b.machine(placed)
        self.assertEqual(result.proof.level, "run")
        self.assertIn(entry, result.unjudged)
        self.assertEqual(result.strokes, ())
        self.assertIn("strokes: none declared",
                      result.describe().splitlines())

    def test_a_circuit_with_no_piston_lists_no_motion_check(self):
        """A lever and a lamp: no ``motion`` among the checks made, no
        stroke line and no motion aspect."""
        lamp = LAMP_LINE.at(*AT)
        directory, save, b = self.session()
        result = b.machine(lamp, proof="static")
        self.assertEqual(result.strokes, ())
        lines = result.describe().splitlines()
        checks = next(line for line in lines
                      if line.startswith("checks made: "))
        self.assertNotIn("motion", checks)
        self.assertFalse(any(line.startswith("strokes:") for line in lines))
        self.assertFalse(any("a stroke does" in entry
                             for entry in result.unjudged))


class OccupancyTests(WriterMotionCase):
    """Check 9 by pose: a bridge found out is left as it stands, and the
    rest check judges the world's own fixed point; one found moving is
    refused; and a block of the world's in its sweep at rest is a cell
    taken, as every machine's volume is."""

    def test_found_out_it_is_left_and_the_rest_check_judges_its_lever(self):
        """Laid out with its lever on, every cell stands already, nothing
        is written and the result says the stroke is out; with its lever
        off the extended piston would come back, which the rest check
        refuses, nothing written."""
        self.played.update(BRIDGE_PLAY)
        placed = RULE.at(*BRIDGE_AT)
        directory, save, b = self.session()
        lay(save, placed, placed.world_pose("deck"))
        refused = self.assertRefused(
            b, directory, save, lambda: self.write(b, placed),
            f"machine 'retractable bridge' would not be wired as its rule "
            f"says -- (10, 61, 10) minecraft:sticky_piston[extended=true,"
            f"facing=up]: would retract")
        self.assertEqual(len(refused.faults), 1, refused.faults)
        directory, save, b = self.session()
        lay(save, placed, thrown(placed))
        result = self.write(b, placed)
        self.assertEqual((result.written, result.already, result.cleared),
                         (0, 10, 0))
        self.assertEqual(result.strokes, (("deck", "out"),))
        self.assertIn("strokes: deck out, left as it stands",
                      result.describe().splitlines())

    def test_found_moving_it_is_refused(self):
        """A moving piston in the deck block's home, a travel in progress:
        refused in this library's own words before any cell is judged,
        nothing written."""
        placed = RULE.at(*BRIDGE_AT)
        directory, save, b = self.session()
        lay(save, placed)
        save.set_block(*HOME, "minecraft:moving_piston[facing=up,"
                              "type=sticky]")
        refused = self.assertRefused(
            b, directory, save, lambda: self.write(b, placed),
            f"machine 'retractable bridge' cannot be written: stroke 'deck' "
            f"is mid-stroke -- a moving piston at {HOME} -- and nothing here "
            f"settles a stroke: it is written once its pistons have come to "
            f"rest. Nothing was written")
        self.assertEqual(len(refused.faults), 1)

    def test_a_block_of_the_worlds_in_the_sweep_at_rest_is_taken(self):
        """The bridge standing at rest with a stone of the world's in the
        gap: the stroke stands in neither pose, so its cells are judged one
        by one, and the stone is in the space the machine keeps clear."""
        placed = RULE.at(*BRIDGE_AT)
        directory, save, b = self.session()
        lay(save, placed)
        save.set_block(*DECK, STONE)
        self.assertEqual(stroke_poses(placed, PlanView.over(save)),
                         {"deck": ("neither", DECK)})
        self.assertRefused(
            b, directory, save,
            lambda: b.machine(placed, walk=False, proof="static"),
            f"machine 'retractable bridge' cannot be written: {DECK} holds "
            f"{STONE}, in the space the machine keeps clear (sweep). "
            f"Nothing was written")


class JammedWriterTests(WriterMotionCase):
    """A piston held back at rest through the writer, at ``proof="static"``
    over an empty verdict table (``JammedTests`` hold the words at the
    signal check): refused at check 12, nothing written, with obsidian of
    its own and of the world's; with stone before it, the rest fault of a
    piston that would extend; and a jammed piston of the world's beside it
    adds nothing. With no block of redstone it stands at rest, and is then
    a piston declaring no stroke that would not move -- refused at check
    13 as not judged at ``proof="static"``, never as held back, and written
    under a patched ``run`` verdict."""

    def refused(self, circuit, world=(), *pieces):
        directory, save, b = self.session()
        for cell, state in world:
            save.set_block(*cell, state)
        return self.assertRefused(
            b, directory, save,
            lambda: b.machine(circuit.at(*AT), proof="static"), *pieces)

    def test_held_back_by_obsidian_of_its_own_or_the_worlds(self):
        """The refusal is the wiring's, never the surroundings': the jam is
        its first fault, in the rest check's words, and the block of
        redstone that holds it powered -- which no rest rule judges yet --
        and the net it declares none of are not judged below ``run``,
        faults after it."""
        jammed = (f"{PISTON} minecraft:piston[extended=false,facing=east]: "
                  f"is powered and stays retracted: the piston at {PISTON} "
                  f"cannot push {OBSIDIAN} at {BLOCK}: it is IMMOVEABLE: "
                  f"{JammedTests.WORDS}")
        for label, circuit, world in (
                ("its own", JammedTests.jam(), ()),
                ("the world's", JammedTests.jam(before=None),
                 ((BLOCK, OBSIDIAN),))):
            with self.subTest(obsidian=label):
                refused = self.refused(
                    circuit, world, f"machine 'jam' would not be wired as "
                    f"its rule says -- 3 faults, first: {jammed}. Nothing "
                    f"was written")
                unread = "not judged, and the game has not run this layout: "
                self.assertEqual(
                    [str(fault) for fault in refused.faults],
                    [jammed, f"{unread}(4, 64, 5) {REDSTONE}: no rest rule "
                             f"for a redstone block before phase 4",
                     f"{unread}declared nets: none, so what reaches what is "
                     f"not judged"])
                self.assertNotIn("not its own to change", str(refused))

    def test_against_stone_it_would_extend(self):
        refused = self.refused(JammedTests.jam(before=STONE), (),
                               f"{PISTON} minecraft:piston[extended=false,"
                               f"facing=east]: would extend")
        self.assertNotIn("held back", str(refused))

    def test_unpowered_it_is_not_judged_below_run_and_written_at_run(self):
        circuit = JammedTests.jam(power=False)
        refused = self.refused(
            circuit, (), "what its pistons would move is not all judged -- ",
            f"the piston at {PISTON} declares no stroke: pushed east it "
            f"would not move")
        self.assertNotIn("held back", str(refused))
        self.verdicts.update(switch_verdicts(circuit=circuit.at(*AT)))
        directory, save, b = self.session()
        result = b.machine(circuit.at(*AT))
        self.assertEqual(result.proof.level, "run")
        self.assertTrue(any(entry.startswith(
            f"the piston at {PISTON} declares no stroke: pushed east it "
            f"would not move") for entry in result.unjudged),
            result.unjudged)

    def test_a_jammed_piston_of_the_worlds_own_adds_no_fault(self):
        world = ((((10, 64, 4), "minecraft:piston[facing=east]"),
                  ((11, 64, 4), OBSIDIAN), ((10, 64, 5), REDSTONE)))
        for circuit in (JammedTests.jam(power=False),
                        JammedTests.jam(before=STONE)):
            with self.subTest(circuit=circuit.parts):
                self.assertEqual(self.refused(circuit, world).faults,
                                 self.refused(circuit).faults)


class FinishTests(WriterMotionCase):
    """``finish()`` reads a machine by pose: a bridge set out after it was
    written is not at rest, listed and never a fault; a block set into its
    sweep at rest is a fault; and a session with no piston reports as it
    did."""

    def test_a_bridge_set_out_is_not_at_rest_and_no_fault(self):
        """Written, then set out with its lever thrown: no machine fault,
        one entry not at rest, and the report's repr says so last; the
        cells of the stroke and the lever it threw stand as play leaves
        them."""
        self.played.update(BRIDGE_PLAY)
        placed = RULE.at(*BRIDGE_AT)
        directory, save, b = self.session()
        self.write(b, placed)
        for cell, state in thrown(placed).items():
            b.set(*cell, state)
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_unjudged, [])
        self.assertEqual(report.machines_not_at_rest, [
            "machine 'retractable bridge': not at rest: stroke 'deck' stands "
            "with its arm out"])
        self.assertTrue(repr(report).endswith(
            " 1 machines checked again: 0 faults, 0 not judged, 1 not at "
            "rest>"), repr(report))

    def test_a_block_set_into_the_sweep_at_rest_is_a_fault(self):
        """Stone set into the gap after the write: the space the machine
        keeps clear holds it, and the stroke would move a block that is not
        the machine's -- each a fault of the machine, none not at rest."""
        placed = RULE.at(*BRIDGE_AT)
        directory, save, b = self.session()
        self.write(b, placed)
        b.set(*DECK, STONE)
        report = b.finish()
        name = "machine 'retractable bridge': "
        self.assertIn(f"{name}{DECK} holds {STONE}, in the space the machine "
                      f"keeps clear", report.machines)
        self.assertIn(f"{name}stroke 'deck' would move {STONE} at {DECK}, "
                      f"which is not the machine's", report.machines)
        self.assertEqual(report.machines_not_at_rest, [])
        self.assertNotIn("not at rest", repr(report))

    def test_mid_stroke_it_is_not_at_rest_and_its_blocks_are_held(self):
        """The pusher, sticky, written and then laid as ``moveBlocks``
        leaves it mid-extension, or as ``triggerEvent`` leaves it
        mid-retraction: one entry not at rest naming the first moving
        piston, and with its blocks conserved no fault and nothing not
        judged -- under a patched ``run`` verdict and at ``proof="static"``
        alike, since what the signal check says of a moving piston's cells
        reads a travel, and the motion check's own word that the stroke is
        mid-stroke is the entry not at rest. With the carried block another
        than its rule moves, a fault besides, and ``strict=True`` refuses
        it; conserved, ``strict=True`` passes."""
        placed = netted(pusher(sticky=True)).at(*AT)
        cases = (("extension", mid_extension, BLOCK),
                 ("retraction", mid_retraction, PISTON))
        for proof in ("run", "static"):
            for travel, lay_mid, first in cases:
                with self.subTest(proof=proof, travel=travel):
                    self.verdicts.clear()
                    if proof == "run":
                        self.verdicts.update(switch_verdicts(circuit=placed))
                    directory, save, b = self.session()
                    self.assertEqual(b.machine(placed, proof=proof)
                                     .proof.level, proof)
                    lay_mid(save)
                    report = b.finish(strict=True)
                    self.assertEqual(report.machines, [])
                    self.assertEqual(report.machines_unjudged, [])
                    self.assertEqual(report.machines_not_at_rest, [
                        f"machine 'pusher': not at rest: stroke 'push' is "
                        f"mid-stroke, a moving piston at {first}"])
                    self.assertTrue(repr(report).endswith(
                        " 1 machines checked again: 0 faults, 0 not judged, "
                        "1 not at rest>"), repr(report))
        self.verdicts.clear()
        self.verdicts.update(switch_verdicts(circuit=placed))
        directory, save, b = self.session()
        b.machine(placed)
        mid_extension(save, carried="minecraft:gold_block")
        report = b.finish()
        self.assertEqual(report.machines_not_at_rest, [
            f"machine 'pusher': not at rest: stroke 'push' is mid-stroke, a "
            f"moving piston at {BLOCK}"])
        self.assertTrue(report.machines)
        self.assertTrue(all("mid-stroke, and the cells it moves hold" in fault
                            for fault in report.machines), report.machines)
        with self.assertRaises(Refused):
            b.finish(strict=True)

    def test_an_undeclared_piston_is_named_at_run_and_a_fault_below(self):
        """The pusher declaring no stroke, written under a patched ``run``
        verdict: what it moves is not judged, named in
        ``machines_unjudged`` and no fault; with the record's proof set
        below ``equivalent`` the same entry is a fault, as the signal
        check's are."""
        placed = netted(pusher(stroke=False)).at(*AT)
        entry = (f"the piston at {PISTON} declares no stroke: pushed east it "
                 f"would move 1 block, and whether it should is not judged")
        self.verdicts.update(switch_verdicts(circuit=placed))
        directory, save, b = self.session()
        result = b.machine(placed)
        self.assertEqual(result.proof.level, "run")
        report = b.finish()
        self.assertEqual(report.machines, [])
        self.assertIn(f"machine 'pusher': not judged: {entry}",
                      report.machines_unjudged)
        self.assertEqual(report.machines_not_at_rest, [])
        b._machines[0] = b._machines[0]._replace(
            proof=result.proof._replace(level="static"))
        report = b.finish()
        self.assertEqual(report.machines_unjudged, [])
        self.assertIn(f"machine 'pusher': not judged, and the game has not "
                      f"run this layout: {entry}", report.machines)

    def test_a_bridge_found_out_at_the_write_is_not_at_rest(self):
        """Laid out with its lever on before the write, every cell stands
        already and nothing is journaled, so ``finish()`` takes its first
        return -- and still lists the stroke not at rest, no fault, its
        repr saying so last."""
        self.played.update(BRIDGE_PLAY)
        placed = RULE.at(*BRIDGE_AT)
        directory, save, b = self.session()
        lay(save, placed, thrown(placed))
        self.assertEqual(self.write(b, placed).written, 0)
        report = b.finish()
        self.assertIsNone(report.connections)
        self.assertEqual(report.machines, [])
        self.assertEqual(report.machines_not_at_rest, [
            "machine 'retractable bridge': not at rest: stroke 'deck' stands "
            "with its arm out"])
        self.assertTrue(repr(report).endswith(
            " 1 machines checked again: 0 faults, 0 not judged, 1 not at "
            "rest>"), repr(report))

    def test_a_session_with_no_piston_reports_as_it_did(self):
        lamp = LAMP_LINE.at(*AT)
        directory, save, b = self.session()
        b.machine(lamp, proof="static")
        report = b.finish()
        self.assertEqual(report.machines_not_at_rest, [])
        self.assertTrue(repr(report).endswith(
            " poi_dropped=0 1 machines checked again: 0 faults, 0 not "
            "judged>"), repr(report))


if __name__ == "__main__":
    unittest.main()
