"""The machine writer: :meth:`MachineMixin.machine`, a placed circuit judged
and then written at rest, as one checked plan.

A machine is a :class:`~.circuit.Circuit` placed in the world -- a rule's
``.at(x, y, z)``, or ``circuit.turned(Frame(...))`` -- and
:meth:`MachineMixin.machine` writes it the way every craft writer writes
its rule: every check over the whole plan first, every fault named, and
then one write, or none. What it checks, in order, is the plan's fourteen
checks as the program can make them yet (the method's docstring has each);
what it cannot judge yet -- a rail, a machine that needs the dark, a
piston's arm or a travel in progress -- it refuses by name rather than
writes unjudged. A daylight detector it writes only under open sky in the
overworld, every cell over it to the world's top empty with the plan
laid, which is stricter than the game; a charge a flight spends only over
a fall, rule S -- the 9 cells under its cell empty in the nine columns
round it, a static rule never run -- a charge only out of the reach of
fire and lava, which prime one with no signal, and never a shelled
circuit, the bench's form of one; a machine that needs a spawner only
round one of a kind it names, which it leaves as it stands; one whose
villagers summon golems only where the game's rule finds them no floor but
its own, and that one and a portal in the overworld alone; and where a
machine is a clock -- the signal model finds a loop in it, or it holds a
detector -- its result
names each chunk border it crosses, since the game's test server
force-loads the chunks it runs a machine in. A piston it writes retracted,
at rest, and asks the motion model first what each one's extension and
return would move (check
13, :func:`~.standing.motion_check`); a stroke it finds out already is left
as it stands, and one it finds moving is refused. A flying machine's engine
it judges by its flights, each from rest (``motion.flight``); found whole
in a pose of one it is left as it stands, and found moving, or half out of
place, it is refused. A hand port nobody walks to (``Port.walked`` false)
is left out of the walk and named in the result.

It writes one paste a chunk, at that chunk's own DataVersion, through
:meth:`~heaton_voxel.craft.build.Builder._paste_of` and
:meth:`~heaton_voxel.craft.build.Builder._commit`: each block entity the
machine holds -- what a hopper, a chest or a furnace holds, the signal a
comparator gives -- rendered in that version's form
(:meth:`~heaton_voxel.craft.contents.Contents.nbt`), so a 26.2 chunk is
given a 26.2 block entity and a 26.3 chunk a 26.3 one, and a stale block
entity under a machine cell goes with the block it belonged to, as a
stamp's does. Then one paste an entity chunk, a structure void in one cell
carrying each item frame and minecart the machine stands in that chunk,
rendered as that entity chunk stores one
(:meth:`~heaton_voxel.craft.contents.Occupant.nbt`): a paste gives each a
fresh identity, and journals no block for it. A cell already holding its
block -- the casing course of a machine set on its own stone, the lamp of
a machine already standing and lit, a hopper standing with the rule's
contents -- is left as it stands; a machine block standing with other
contents than its rule's is left too, and counted, unless
``overwrite=True`` writes the rule's, and so is one whose block entity
this library does not read at its chunk's DataVersion, counted apart,
since what it holds is not known. An entity of the rule's standing in its
cell already, as the rule stands it, is left whatever it holds, since
nothing here removes an entity -- a track's cart wherever it rests in
either stop of its track, read by the cell and never the offset; and any
other entity standing in the
machine's cells refuses it, as does whatever would make the game drop an
item frame of it -- a fence under it the next block update turns toward
it, a painting of the world's beside it facing its way, the game dropping
whichever of the two fails first, or the world border's collision just
past its walls.

Each machine a session writes is recorded (:class:`_MachineRecord`) and its
cells claimed by its name, apart from the cells the flights and approaches
claim until every writer that reads a claim has a machine branch (phase 4).
:meth:`~heaton_voxel.craft.build.Builder.finish` checks every recorded
machine again over the world as it then stands -- its cells, the block
entities and the entities it wrote, what else stands in its claim, its
volume and its signals -- and lists what it finds in
``BuildFinish.machines``.

Nothing here imports the Builder or the build package: the Builder takes
:class:`MachineMixin` among its bases, and the mixin reaches the Builder's
write path through ``self``, as every other writer's mixin does.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import math
import os
from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBT, NBTError, TagByte, TagCompound, TagInt
from ....schem import Schematic
from ....schem.structure import STRUCTURE_VOID
from ....snbt import to_snbt
from ... import contents_facts, item_registry
from ... import motion as _motion
from ..._plan import (BORDER_CENTER_REACH, PlanView, _walls_said,
                      border_walls, read_flags)
from ...blockinfo import check_state
from ...block_facts import (block_entity_of, classes_of, facts,
                            holds_fluid, holds_water, mechanics)
from ...contents import (FACINGS, MINECART_KINDS, PAINTING_VARIANTS,
                         Contents, Occupant, entity_version_fault, noun,
                         version_fault)
from ...errors import Refused
from ...redstone import OPPOSITE, settle
from ...worksite import list_worksites
from ...survey import StepSpace, _column_over, reachable, settled
from .._common import (AIR, HEAD_ROOM, _derived, _empty, _fluid_unlaid,
                       _same_crown, _same_standing, _spill, _state_matches,
                       _takes)
from . import captured, proven
from .circuit import (_PLACEHOLDER, HAND, Circuit, _holds_frame, _meets_frame,
                      _flight_start, _shapes, _spent_at)
from .ecology import _GOLEM_ACROSS, _GOLEM_UP
from .ecology import MONSTERS, golem_floors, lava_faults, spawner_at, unwalled
from .parts import _CAPTURES_RUN as _PARTS_CAPTURES_RUN, _cell, _flag
from .parts import _BITTEN, _LAVA_SOURCE, _turf_rests
from .proof import (PROOF_LEVELS, proof_of, proof_subject, refuse_proof,
                    unit_fillings)
from .stock import HEN, VILLAGER, WATER_BUCKET
from .standing import _NEAR as _WITHIN_TWO
from .standing import (_FRAMES, _TRAVELS, _TRIP_WORDS, _anothers, _as_ruled,
                       _at, _beings, _called, _conserved, _crops,
                       _delivery_sinks,
                       _entity_word, _flight_kind, _held_as, _hung_in,
                       _bitten_line, _cut_line, _laid_at_rest, _occupants_said,
                       _penned_beings,
                       _rests, _spawner_faults, _spent_rest, _stops_words,
                       _track_carts, _track_words, _turfs, _worked_beings,
                       flight_poses, motion_check, played, signal_check,
                       stroke_poses)

__all__ = ["MachineMixin", "MachineResult"]

#: Air, as a machine writes it into a cell of its volume.
_AIR = BlockState(AIR)

#: ``MachineResult.flights`` for an engine check 9 found home again with
#: its charge spent and laid again at rest -- every cell of its rule, its
#: levers off and its charge hung. A pose of a flight is never ``k`` 0, and
#: the rest is ``("rest", 0)``, so this is read as none of them.
_REARMED = ("rearmed", 0)

#: The proof levels at which a cell the static model does not judge is
#: named and passed, the game having run the layout -- or, at ``tiled``,
#: its tiling at 1, 2 and 3 units: below them, each is a fault.
_TRUSTED = ("run", "equivalent", "tiled")

#: What every machine result names as not judged, whatever its proof: the
#: declared nets say which sinks a control must reach, and nothing yet says
#: that it reaches nothing else.
_ASPECT = ("what a control powers inside the machine beyond its declared "
           "nets: not judged until phase 4 (the surroundings rule judges the "
           "world beside it)")

#: What a machine result names as not judged where the circuit holds a
#: hopper, a dropper or a dispenser: the static checks follow the hoppers'
#: routes of its declared item nets alone, and never when an item moves.
_ITEMS_ASPECT = ("where items go outside the circuit's declared item nets, "
                 "and when a hopper moves them: not judged until phase 4; "
                 "the proof line says whether the game has run it")

#: What a machine result names as not judged where the circuit holds an
#: entity: what one does is the game's, and nothing here follows it.
_ENTITIES_ASPECT = ("what its entities do once the game loads them -- a "
                    "cart's own hopper, a frame a player turns: the proof "
                    "line says whether the game has run it")

#: What describe() always says it did not judge.
_PLAY = ("what the machine does once a control is used: the proof line says "
         "whether the game has run it")

#: What a machine result names as not judged where the circuit holds a
#: piston: the motion check follows what each stroke does to the blocks in
#: its way, and nothing else.
_MOTION_ASPECT = ("what a stroke does to whatever stands in its way that is "
                  "no block -- a player, a mob, a cart, an item -- and the "
                  "order strokes fire in: the proof line says whether the "
                  "game has run it")

#: The class of a piston's base, by which a circuit holding one is known.
_PISTON = "PistonBaseBlock"

#: The classes of the blocks of a piston that no machine is written with
#: (check 2): its arm, which stands only while it is out, and a moving
#: piston, a travel in progress. A machine is written at rest, its pistons
#: retracted; no part writes either, so this is a guard.
_MOVERS = ("PistonHeadBlock", "MovingPistonBlock")

#: How :meth:`MachineResult.describe` says each pose a stroke was found in
#: at the write.
_POSE_WORDS = {"rest": "at rest", "out": "out, left as it stands",
               "moving": "mid-stroke", "neither": "in neither pose"}

#: The classes of the blocks that move items between containers: a hopper,
#: and a dropper or a dispenser (a dropper's own chain holds
#: ``DispenserBlock``).
_MOVES_ITEMS = ("HopperBlock", "DispenserBlock")

#: What a paste supplies of a stored block entity, which the rendering of
#: its contents leaves out: its position.
_POSITION = ("x", "y", "z", "keepPacked")

#: The minecarts a machine stands, by their ids read off the values: an
#: entity's id is spelled only where the item scan allows it.
_CARTS = frozenset(Occupant.minecart(word).kind for word in MINECART_KINDS)

#: The experiment under which a minecart moves by other rules, by its bare
#: name, as ``read_flags`` names one.
_CART_EXPERIMENT = "minecart_improvements"

#: Why a world that turns that experiment on refuses a machine standing a
#: cart (check 4): ``AbstractMinecart.useExperimentalMovement`` picks
#: ``NewMinecartBehavior`` over ``OldMinecartBehavior`` by the feature
#: flag (javap 26.3), and the verdicts were all given with it off.
_CART_RULES = ("the world enables the minecart_improvements experiment, "
               "under which a minecart moves by other rules "
               "(AbstractMinecart.useExperimentalMovement), and the game's "
               "test server runs every verdict with it off "
               "(proven.DISABLED)")

#: The cells round a block that what a block update derives of it hangs on,
#: as steps from it: every cell within two steps in its own level -- the
#: four beside it, whose joins it reads, and theirs, which a stair beside
#: it reads its corner shape off -- and the one over it, which a wall reads
#: (``connect._derived_state``).
_NEAR = tuple((dx, 0, dz) for dx in range(-2, 3) for dz in range(-2, 3)
              if abs(dx) + abs(dz) <= 2) + ((0, 1, 0),)

#: A painting's id, read off the generated entity registry by its path, as
#: ``standing`` reads a lying item's, since an entity's id is spelled only
#: where the item scan allows it.
_PAINTINGS = frozenset(name for name in item_registry.ids("entity")
                       if name.partition(":")[2] == "painting")

#: The ways a painting faces by its stored ``facing`` byte, south where it
#: holds none (``Painting.readAdditionalSaveData``,
#: ``Direction.LEGACY_ID_CODEC_2D`` and ``from2DDataValue``, javap 26.3).
_FACING_2D = ("south", "west", "north", "east")

#: The step toward a horizontal facing's counterclockwise side
#: (``Direction.getCounterClockWise``), the side a painting's box is
#: centered half a block toward where its variant's width is even
#: (``Painting.calculateBoundingBox``, javap 26.3).
_CCW_STEP = {"north": (-1, 0, 0), "west": (0, 0, 1), "south": (1, 0, 0),
             "east": (0, 0, -1)}

#: How far, in cells, a painting's box reaches from the cell its
#: ``block_pos`` names: a variant is 1 to 16 blocks a side
#: (``PaintingVariant``'s codec), and an even side is centered half a block
#: counterclockwise or up of that cell (``Painting.calculateBoundingBox``,
#: javap 26.3), so at the most from 7 cells clockwise and down of it to 8
#: counterclockwise and up.
_PAINTING_SPAN = (-7, 8)

#: How far a painting's ``Pos`` stands from an item frame's cell its box
#: may reach: the game writes its ``Pos`` at its box's center, which falls
#: in the cell it hangs by or in the next one counterclockwise, over it, or
#: both, so the cell its ``Pos`` falls in is within 8 cells, on each axis,
#: of every cell of the span above.
_HANGING_REACH = 8

#: A block-attached entity hangs by its ``block_pos`` only within this many
#: blocks of the cell its ``Pos`` falls in
#: (``BlockAttachedEntity.readAdditionalSaveData``:
#: ``BlockPos.closerThan(blockPosition(), 16.0)``, javap 26.3).
_BLOCK_POS_REACH = 16

#: The step from a cell toward each of its six sides, in the world, as the
#: game's ``Direction`` steps one: north is -z, east +x, up +y.
_TOWARD = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
           "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}

#: An item frame's pop box, which the game asks a collision of: centered
#: 0.46875 back from its cell's center, against the side it hangs on, a
#: sixteenth deep along the way it faces and three quarters of a block
#: square across it (``ItemFrame.getPopBox``: ``createBoundingBox`` with
#: no map, ``AABB.ofSize``; javap 26.3). The frame's own position is that
#: center, a map in it or none (``HangingEntity.recalculateBoundingBox``
#: stands it at the center of its box, which a map widens and does not
#: move).
_POP_BACK = 0.46875
_POP_DEPTH = 0.0625
_POP_WIDTH = 0.75

#: A painting's box one block square, which is its pop box
#: (``HangingEntity.getPopBox``): centered where a frame's is, a sixteenth
#: deep along the way it faces and a whole block across it
#: (``Painting.calculateBoundingBox``, ``AABB.ofSize``; javap 26.3).
_PAINTING_WIDTH = 1.0

#: The one dimension whose sky a daylight detector's need is judged in.
#: What a detector does is its dimension type's to say: its block entity
#: ticks only where the type has sky light (``DaylightDetectorBlock.
#: getTicker``, javap 26.3), and its power is that type's sky light at
#: that type's time. The nether's type has no sky light; the end's has
#: sky light, under a fixed time and a clock of its own (``the_end.json``,
#: 26.3); and a dimension a data pack adds has a type of its own. Nothing
#: here reads any of them, so a detector in any dimension but this one is
#: refused as not judged -- stricter than the game, never a claim about
#: what the game would do there.
_SKY_DIMENSION = "minecraft:overworld"

#: What a machine result names as not judged where the circuit holds a
#: daylight detector: its power is the world's, the sky light over it and
#: the time of day, read again every 20 game ticks
#: (``DaylightDetectorBlock.updateSignalStrength``, javap 26.3), and rain
#: and thunder darken the sky toward its night level (``WeatherAttributes``).
_SKY_ASPECT = ("what the sky and the clock give its daylight detector -- "
               "its power is the sky light over it at the time of day, read "
               "again every 20 game ticks -- and rain and thunder, which "
               "darken the sky, so that a detector reads them as dusk: the "
               "proof line says whether the game has run it")

#: What a machine result names, once a border, where the machine is a clock
#: -- the model finds a loop in it, or it holds a daylight detector -- and
#: the box of its cells crosses a chunk border (PLAN.md's chunk-border
#: finding): the game's test server force-loads every chunk a case stands
#: in, and a world unloads a chunk nobody is near.
_BORDER_ASPECT = ("it crosses the chunk border {axis}={at}: the game's test "
                  "server force-loads chunks, so a clock half in a chunk "
                  "that has stopped ticking is not run")


#: What a machine result names as not judged of a flying machine, whatever
#: its proof, and a fault below run, equivalent or tiled: the motion model
#: replays the travels a flight declares, and what starts each one, and
#: when, is the game's (``motion.flight``'s "Not promised").
_FLIGHT_ASPECT = ("what starts each travel of its flights -- an observer's "
                  "pulse as the half it watches from lands -- and that a "
                  "pulse of 2 ticks, shorter than a stroke, leaves the "
                  "pushed half where its extension put it: the motion model "
                  "replays the travels its rule declares, and the proof "
                  "line says whether the game has run it")

#: What a machine result names, once a border, where the box of a flying
#: machine's cells and flight volume crosses a chunk border, opened as a
#: clock's border entry is (:data:`_BORDER_ASPECT`).
_FLIGHT_BORDER_ASPECT = ("it crosses the chunk border {axis}={at} in its "
                         "flight: the game's test server force-loads "
                         "chunks, so a half pushed into a chunk the game "
                         "has not loaded is not judged")

#: What a machine result names, once a border, for each chunk border the
#: rails of a track cross, whatever its proof and never a fault, opened as
#: a clock's border entry is (:data:`_BORDER_ASPECT`), so
#: ``examples/lamp_switch.crossings`` reads it: an unridden cart stops where
#: a chunk is not ticking, and the game's test server force-loads every
#: chunk a case stands in.
_TRACK_BORDER_ASPECT = ("it crosses the chunk border {axis}={at} along its "
                        "track: the game's test server force-loads chunks, "
                        "and an unridden cart stops where a chunk nobody is "
                        "near is not ticking, so a trip across it is not "
                        "judged")

#: What a machine result names, once, for a machine with a track, whatever
#: its proof and never a fault: a cart a player logged out riding is saved
#: with the player, not in the world's entity storage
#: (``ServerPlayer.saveParentVehicle``, javap 26.4), so check 9 cannot see
#: it, finds the track empty and writes a second cart on it.
_LOGGED_OUT_ASPECT = ("a cart a player logged out riding: the game saves it "
                      "with the player, not in the world's entity storage "
                      "(ServerPlayer.saveParentVehicle), so the writer finds "
                      "its track empty and writes a second cart -- get out "
                      "of the cart before the machine is laid again")

#: What a machine result names, once, for a circuit holding a stream of
#: flowing water or a bubble column, below ``run``, ``equivalent`` and
#: ``tiled`` -- where the game has run the layout, its scenario's ride is
#: the proof -- and never a fault: the static checks hold every water cell
#: to the state the game settled (checks 2 and 11), and nothing here
#: follows an item in water.
_RIDE_ASPECT = ("the ride: what its water carries from where an item is put "
                "in to the hopper, and when -- nothing here follows an item "
                "in water, and the proof line says the game has not run "
                "this layout")

#: What a machine result names, once a border, for each chunk border the
#: box of the ride of a circuit holding a stream or a bubble column -- its
#: water cells and the cell over each hopper an items net starts from --
#: crosses, whatever its proof and never a fault, opened as a clock's
#: border entry is (:data:`_BORDER_ASPECT`), so
#: ``examples/lamp_switch.crossings`` reads it: an item stops where a chunk
#: does not tick entities.
_WATER_BORDER_ASPECT = ("it crosses the chunk border {axis}={at} in its "
                        "water: the game's test server force-loads chunks, "
                        "and an item stops where a chunk nobody is near does "
                        "not tick entities, so a ride across it is not "
                        "judged")

#: What a machine result names in :data:`_RIDE_ASPECT`'s place where the
#: ride is a body's, not an item's -- a circuit holding a stream or a bubble
#: column with no items net and an ``entity_in`` port, as BubbleElevator is,
#: or catches (``Circuit.catches``), as SpawnerGrinder has -- below ``run``,
#: ``equivalent`` and ``tiled`` and never a fault.
_BODY_RIDE_ASPECT = ("the ride: what its water carries from one opening to "
                     "the other, and when -- nothing here follows a body in "
                     "water, and the proof line says the game has not run "
                     "this layout")

#: What a machine result names in :data:`_WATER_BORDER_ASPECT`'s place for
#: the same circuits, once a border, opened as it is so that
#: ``examples/lamp_switch.crossings`` reads it: what rides stops where a
#: chunk does not tick entities, and a player's own chunks tick.
_BODY_BORDER_ASPECT = ("it crosses the chunk border {axis}={at} in its "
                       "water: the game's test server force-loads chunks, "
                       "and what rides it stops where a chunk nobody is "
                       "near does not tick entities -- a player's own "
                       "chunks tick -- so a ride across it by anything else "
                       "is not judged")

#: What a machine result names, once, for a circuit whose dispenser holds
#: a water bucket (``stock.WATER_BUCKET``), below ``run``, ``equivalent``
#: and ``tiled`` and never a fault: a dispenser fired lays a source that
#: runs and breaks what it enters, and fired again takes it back
#: (``dispense_behavior/filled_bucket.json``, ``empty_bucket.json``, 26.4),
#: and the static checks fire none.
_FLOOD_ASPECT = ("the flood: where the water its dispensers lay runs, what "
                 "it breaks and carries, and that they take it back -- "
                 "nothing here fires a dispenser")

#: The name check 11's lava box (:func:`~.ecology.lava_faults`) is listed
#: under in ``MachineResult.describe``'s ``checks made``.
_BOX_CHECK = "the lava's box"

#: The name check 5's golem zone (:func:`_golem_faults`) is listed under
#: in ``MachineResult.describe``'s ``checks made``.
_ZONE_CHECK = "where golems are summoned"

#: What a machine result names, once, for a circuit holding lava
#: (``Part.lava``), whatever its proof and never a fault: the box rule
#: judges the plan as laid, and what a later hand does to it is not
#: followed until ``finish()`` asks again.
_LAVA_ASPECT = ("what its lava does once a wall of its box is broken, or "
                "fire spreads into its reach from farther off: the box rule "
                "judges the plan as laid, and finish() asks it again over the "
                "world as it then stands")

#: What a machine result names, once, for a circuit with pens, whatever
#: its proof and never a fault: the animals in them are the owner's.
_PENS_ASPECT = ("what the animals in its pens do -- where they stand, what "
                "they eat, breed or drop: the owner's stock, left as it "
                "stands and never held to anything")

#: What a machine result names, once, for a circuit that catches monsters
#: (``Circuit.catches``), whatever its proof and never a fault: nothing
#: here follows a mob, from where it comes to where it dies.
_CATCH_ASPECT = ("the monsters its work brings: how many come, where its "
                 "water and its drop take them, and what is left alive at "
                 "the foot of it -- nothing here follows a mob, and the "
                 "proof line says whether the game has run it")

#: What a machine result names in :data:`_PENS_ASPECT`'s place where a pen
#: holds a villager or a monster (:func:`_keeps_mobs`), no animal.
_KEPT_ASPECT = ("what the mobs in its pens do -- where they stand, whether "
                "they sleep, what they fear and what comes for them: the "
                "owner's stock, left as it stands and never held to anything")

#: What a machine result names in :data:`_CATCH_ASPECT`'s place for a
#: circuit that names what its catches hold (``Circuit.quarry``).
_QUARRY_ASPECT = ("what its work brings into its catches, {kinds}: how many "
                  "come, where its water and its drop take them, and what is "
                  "left alive at the foot of it -- nothing here follows a "
                  "mob, and the proof line says whether the game has run it")

#: What a machine result names, once, for a circuit whose villagers summon
#: golems (``Circuit.summons``), below ``run``, ``equivalent`` and
#: ``tiled`` and never a fault: check 5 judges every floor one may be put
#: on, and nothing here follows a villager's fear or its sleep.
_SUMMONS_ASPECT = ("the summoning: whether its villagers see what they fear, "
                   "whether they have slept, and when they bring a golem -- "
                   "where one may stand is judged, and the proof line says "
                   "the game has not run this layout")

#: What a machine result names, once, for a circuit holding a portal, below
#: ``run``, ``equivalent`` and ``tiled`` and never a fault.
_PORTAL_ASPECT = ("the portal's spawns: when its cells make a piglin, and "
                  "whether it walks off -- nothing here ticks a portal, and "
                  "the proof line says the game has not run this layout")

#: What a machine result names, once a spawner its circuit needs, whatever
#: its proof and never a fault: what was read of it, and that nothing here
#: runs one. Where it puts a mob is ``BaseSpawner.serverTick``'s (javap
#: 26.4.1): within its range across, and a block up or down.
_SPAWNER_ASPECT = ("the spawner at {cell}: read as {whose}, trying within "
                   "{range} blocks across of it and 1 up or down -- when it "
                   "tries, and what it brings, nothing here runs")

#: The part kinds whose water :meth:`MachineMixin.machine`'s check 11 asks
#: ``survey.settled`` of: a stream the game settled and a bubble column.
_SETTLED_KINDS = ("stream", "bubbles")

#: The kinds of part that hold the water :data:`_WATER_BORDER_ASPECT` is
#: said of.
_WATER_KINDS = ("water", "stream", "bubbles")

#: What a machine result names, once, for a machine with a stall, whatever
#: its proof and never a fault: no trade is run, and the test server runs
#: with trade_rebalance on where a vanilla world has it off.
_OFFERS_ASPECT = ("what each villager in its stall offers: no trade is run, "
                  "and the proof line says only whether the game has run "
                  "the villagers taking their stalls' professions")

#: What a machine result names, once, for a machine with a stall, whatever
#: its proof and never a fault: what comes for its villagers. A baby
#: zombie is under a block tall, and claimed job sites make a village to
#: ``VillageSiege`` and ``Raid`` (javap 26.4).
_COMERS_ASPECT = ("what comes for its villagers -- zombies, a baby zombie "
                  "through any gap a block high among them, its trading "
                  "windows too, a zombie siege and a raid, which a village "
                  "of claimed job sites draws: none is run")

#: What a machine result names as not judged of a flying machine, whatever
#: its proof, and a fault below run, equivalent or tiled.
_RIDER_ASPECT = ("an entity in its flight's way, and a player riding it: "
                 "not judged; the proof line says whether the game has run "
                 "it")


def _astray(placed, view):
    """``(cell, state)``: the first cell, in cell order, of the placed
    circuit's claim that its rule leaves empty at rest and that holds a
    block of its engine -- an id one of its flights from rest carries --
    over ``view``, where that block is its engine's own: some pose of a
    flight (``world_flight_pose``) puts that very block there, and puts
    another block of its engine in another cell of the claim that holds it
    and does not hold what the rule lays there at rest. None where there is
    none.

    So a block of an engine's kind left alone in the corridor -- slime by
    a fresh site, or beside an engine standing whole at rest -- is no part
    of this engine: it is somebody else's, and check 9 meets it as any
    block in the machine's way. Half an engine moved and half not is."""
    planned = placed.world_cells()
    engine = {planned[cell].name for flight in placed.world_flights()
              if flight.after is None for cell in flight.carries}
    claim = sorted(placed.claim())
    found = {cell: view.state(cell) for cell in claim}
    poses = [placed.world_flight_pose(flight.name, k)
             for flight in placed.world_flights()
             for k in range(1, flight.cycles + 1)]

    def posed(cell, pose) -> bool:
        want = pose.get(cell)
        return (want is not None and want.name in engine
                and _held_as(found[cell], want))

    moved = [cell for cell in claim
             if not _held_as(found[cell], planned.get(cell))]
    for cell in claim:
        if cell in planned:
            continue
        state = found[cell]
        if state is None or state.name not in engine:
            continue
        if any(posed(cell, pose)
               and any(other != cell and posed(other, pose)
                       for other in moved)
               for pose in poses):
            return cell, state
    return None


def _nearest_pose(placed, view, astray) -> str:
    """What check 9 says of a flying machine's engine in no pose, a block
    of it astray (:func:`_astray`, ``(cell, state)``). Where the engine
    stands whole in a pose of a flight -- every cell that pose gives a
    block of its engine holding it -- the first such pose in the order its
    chains run, and the first cell of the claim failing it, holding what:
    the block that keeps the engine from being read in that pose, a
    stranger in its corridor or a dock gone. Otherwise the engine's block
    astray, away from its rest and from every pose."""
    planned = placed.world_cells()
    engine = {planned[cell].name for flight in placed.world_flights()
              if flight.after is None for cell in flight.carries}
    claim = sorted(placed.claim())
    found = {cell: view.state(cell) for cell in claim}
    for flight in placed.world_flights():
        for k in range(1, flight.cycles + 1):
            pose = placed.world_flight_pose(flight.name, k)
            if not all(_held_as(found.get(cell), state)
                       for cell, state in pose.items()
                       if state.name in engine):
                continue
            cell = next(cell for cell in claim
                        if not _held_as(found[cell], pose.get(cell)))
            held = found[cell] if found[cell] is not None else "nothing"
            want = pose.get(cell)
            return (f"it stands whole {_count(k, 'cycle', 'cycles')}"
                    f" along flight {flight.name!r}, but {cell} holds "
                    f"{held}, where that pose has "
                    f"{want if want is not None else 'nothing'}")
    cell, state = astray
    return (f"{cell} holds {state}, a block of its engine, away from its "
            f"rest and from every pose of its flights")


def _sky_need(need) -> bool:
    """Whether ``need``, an entry of ``Circuit.needs`` or ``world_needs``,
    is the sky over a daylight detector, ``("sky", cell)``: the one need
    the writer judges (:func:`_sky_faults`)."""
    return (isinstance(need, tuple) and len(need) == 2
            and need[0] == "sky")


def _light_need(need) -> bool:
    """Whether ``need``, an entry of ``Circuit.needs`` or ``world_needs``,
    is the light a farmland crop asks at its own cell, ``("light", cell)``,
    which the writer judges by open sky over it (:func:`_light_faults`) --
    a kind of its own, so nothing said of a daylight detector or a clock is
    said of it."""
    return (isinstance(need, tuple) and len(need) == 2
            and need[0] == "light")


def _over_column(view, cell):
    """The first thing in the way of open sky over ``cell``, read over
    ``view`` -- the world with the plan laid, or as it stands -- from the
    cell over it up to the world's top (``view.y_range``): None where every
    cell is empty (``_empty``); ``("top", why)`` where the world's top over
    it cannot be read; ``("unread", over, why)`` for the first cell that
    cannot be read; ``("stands", over, state)`` for the first that is not
    empty, the machine's own blocks among them. The one column scan the
    sky over a daylight detector and the light over a farmland crop are
    judged by (:func:`_sky_faults`, :func:`_light_faults`)."""
    heights = view.y_range(cell)
    if heights is None:
        return ("top", view.y_range_why(cell))
    x, y, z = cell
    for above in range(y + 1, heights[1] + 1):
        over = (x, above, z)
        state = view.state(over)
        if state is None:
            return ("unread", over, view.why(over))
        if not _empty(state):
            return ("stands", over, state)
    return None


def _sky_faults(view, needs, dimension: str) -> list:
    """What the sky over each daylight detector of a machine lacks: one
    fault a need of ``needs`` (``world_needs()``, ``("sky", world cell)``
    pairs) that ``view`` -- the world with the plan laid, or as it stands
    -- does not give it. In any dimension but the overworld every need is
    one, named as not judged, since what a detector does there is its
    dimension type's to say and no type but the overworld's is read here
    (:data:`_SKY_DIMENSION`). In the overworld, the first cell
    over the detector, up to the world's top (``view.y_range``), that is
    not empty (``_empty``) -- the machine's own blocks among them -- or
    that cannot be read (:func:`_over_column`). Stricter than the game,
    whose sky light passes glass, and comes through leaves and water
    dimmed, by rules nothing here follows; the fault says so."""
    faults = []
    for need in needs:
        if not _sky_need(need):
            continue
        cell = need[1]
        if dimension != _SKY_DIMENSION:
            faults.append(
                f"the daylight detector at {cell} needs the sky over it, and "
                f"it would stand in {dimension}, which is not judged: what "
                f"a detector does is its dimension type's sky light and "
                f"time to say, and no dimension type but {_SKY_DIMENSION}'s "
                f"is read here -- stricter than the game")
            continue
        found = _over_column(view, cell)
        if found is None:
            continue
        if found[0] == "top":
            faults.append(f"the daylight detector at {cell} needs the sky "
                          f"over it, and the world's top over it cannot be "
                          f"read: {found[1]}")
        elif found[0] == "unread":
            faults.append(f"the daylight detector at {cell} needs the "
                          f"sky over it, and nothing could be read at "
                          f"{found[1]}: {found[2]}")
        else:
            faults.append(
                f"the daylight detector at {cell} needs open sky over "
                f"it, and {found[2]} stands over it at {found[1]}: every "
                f"cell over a detector to the world's top must be empty -- "
                f"stricter than the game, whose sky light passes glass "
                f"and comes through leaves and water dimmed, which "
                f"nothing here follows")
    return faults


#: How a fault of :func:`_light_faults` opens: what a farmland crop asks,
#: by the game's own rule (``CropBlock.canSurvive``, ``hasSufficientLight``,
#: ``getRawBrightness(pos, 0)`` against 8, javap 26.4), and how the writer
#: gives it.
_LIGHT_NEED = ("the crop at {cell} needs light, raw brightness 8 at its own "
               "cell (CropBlock.canSurvive), which this writer gives it only "
               "by open sky")


def _light_faults(view, needs, dimension: str) -> list:
    """What the light at each farmland crop of a machine lacks: one fault a
    need of ``needs`` (``world_needs()``, ``("light", world cell)`` pairs;
    any other need is passed over) that ``view`` -- the world with the plan
    laid, or as it stands -- does not give it, by the column scan a
    detector's sky is judged by (:func:`_over_column`): every cell over the
    crop to the world's top empty, in the overworld. Open sky is raw
    brightness 15 at every hour and in rain, since the game takes nothing
    off a crop's raw brightness for the hour, so nothing about it is left
    to the sky or the clock, and a light need is never a not-judged line
    or a clock. Stricter than the game, which keeps a crop under glass, and
    one a lamp lights to 8, which no rule here lays; the fault says so. In
    any dimension but the overworld every need is a fault, since no light
    of another dimension is read here."""
    faults = []
    for need in needs:
        if not _light_need(need):
            continue
        cell = need[1]
        opening = _LIGHT_NEED.format(cell=cell)
        if dimension != _SKY_DIMENSION:
            faults.append(
                f"{opening}, and it would stand in {dimension}, a dimension "
                f"no light of which is read here: no dimension but "
                f"{_SKY_DIMENSION} is -- stricter than the game")
            continue
        found = _over_column(view, cell)
        if found is None:
            continue
        if found[0] == "top":
            faults.append(f"{opening}, and the world's top over it cannot "
                          f"be read: {found[1]}")
        elif found[0] == "unread":
            faults.append(f"{opening}, and nothing could be read at "
                          f"{found[1]}: {found[2]}")
        else:
            faults.append(
                f"{opening}, and {found[2]} stands over it at {found[1]}: "
                f"every cell over the crop to the world's top must be "
                f"empty -- stricter than the game, which keeps a crop under "
                f"glass, and one a lamp lights to 8, which this rule does "
                f"not lay")
    return faults


#: How many cells under a charge's fall cell must be empty in each of the
#: nine columns round it (rule S, :func:`_fall_faults`): a primed charge
#: falls from the cell its flight spends it in, so it comes to rest at
#: least 9 under the lowest cell of the flight and blows at least 8.9
#: under it -- more than 8 from the engine and both docks, past the 7 a
#: block breaks within and the 8 an entity is hurt within. Arithmetic on
#: the bytecode's numbers, never run.
_FALL_CLEAR = 9

#: What a machine result names as not judged, whatever its proof and never
#: a fault, where a flight of the circuit spends a charge: rule S.
_FALL_ASPECT = "S: the fall and the blast are a static rule, never run"


def _fall_need(need) -> bool:
    """Whether ``need``, an entry of ``Circuit.needs`` or ``world_needs``,
    is the fall under a charge a flight spends, ``("fall", cell)``, which
    the writer judges by rule S (:func:`_fall_faults`)."""
    return (isinstance(need, tuple) and len(need) == 2
            and need[0] == "fall")


def _box_need(need) -> bool:
    """Whether ``need`` is the box a lava source asks, ``("box", cell)``
    (:meth:`~.parts.Part.lava`): every side of it and the cell under it
    closed to lava, no water round it, and nothing lava lights within its
    reach, which :meth:`MachineMixin.machine`'s check 11 judges
    (:func:`~.ecology.lava_faults`)."""
    return (isinstance(need, tuple) and len(need) == 2
            and need[0] == "box")


def _spawner_need(need) -> bool:
    """Whether ``need`` is a spawner that must stand in a cell the machine
    does not lay, ``("spawner", cell)`` (``Circuit.spawners``), which the
    writer judges by reading it (:func:`~.standing._spawner_faults`)."""
    return (isinstance(need, tuple) and len(need) == 2
            and need[0] == "spawner")


def _golem_need(need) -> bool:
    """Whether ``need`` is a cell a villager stands in from which no golem
    may be summoned onto any floor but the circuit's own, ``("golems",
    cell)`` (``Circuit.summons``), which the writer judges over the world
    (:func:`_golem_faults`)."""
    return (isinstance(need, tuple) and len(need) == 2
            and need[0] == "golems")


def _golem_faults(view, placed) -> tuple:
    """``(faults, said)`` of the zone round the villagers of the placed
    circuit ``placed``, read over ``view`` -- the world with the plan laid,
    or as it stands -- by the game's rule of where a villager puts an iron
    golem (:func:`~.ecology.golem_floors`), from every ``("golems", cell)``
    need at once, and held to the circuit's own summons
    (``world_summons()``) both ways.

    ``faults``: one for each floor that is none of its summons, in cell
    order, naming the cell a golem would stand in and the block under it;
    one for each chunk a cell the rule asks for could not be read in; and,
    where all of it was read, one where the world leaves it none of its own
    floors, since no golem is then ever summoned. ``said``: one line where
    the world takes some of them and leaves others, naming each and what
    stands over it, never a fault, since golems then come less often and
    nowhere else. Both empty for a circuit with no such need."""
    cells = [need[1] for need in placed.world_needs() if _golem_need(need)]
    if not cells:
        return [], []
    found = golem_floors(view, cells)
    own = placed.world_summons()
    faults = []
    for cell in found.cells:
        if cell in own:
            continue
        under = (cell[0], cell[1] - 1, cell[2])
        faults.append(
            f"a villager in its pens may summon an iron golem into {cell}, "
            f"on {view.state(under)} at {under}, which is none of its "
            f"summons: the game puts one on any whole floor within 8 blocks "
            f"across and 6 up or down (Villager.spawnGolemIfNeeded), and it "
            f"would stand there -- take that block out, lay glass or a "
            f"bottom slab over it, or move the machine")
    faults += found.unread
    lost = [cell for cell in own if cell not in found.cells]
    if found.unread or not lost:
        return faults, []
    named = "; ".join(f"{cell}, {_floor_lost(view, placed, cell, cells)}"
                      for cell in lost)
    if len(lost) == len(own):
        return faults + [
            f"no golem can be summoned: the world leaves its villagers none "
            f"of the {_count(len(own), 'floor', 'floors')} it lays for one "
            f"-- {named} -- so take out what stands there, or move the "
            f"machine"], []
    return faults, [
        f"how often a golem comes: the world takes {len(lost)} of the "
        f"{len(own)} floors it lays for one, so its villagers find one less "
        f"often -- {named}"]


def _floor_lost(view, placed, cell, villagers) -> str:
    """What the world has over ``cell``, a summons of ``placed`` the game's
    rule finds no floor at (:func:`_golem_faults`), in words: every block
    over it that is not the machine's, up to where the rule looks from the
    highest of the ``villagers``' cells it is in reach of, lowest first."""
    x, y, z = cell
    laid = placed.world_cells()
    top = max([y + 2] + [at[1] + _GOLEM_UP for at in villagers
                         if abs(at[0] - x) <= _GOLEM_ACROSS
                         and abs(at[2] - z) <= _GOLEM_ACROSS])
    over = []
    for up in range(y + 1, top + 1):
        state = view.state((x, up, z))
        if (x, up, z) not in laid and state is not None and not _empty(state):
            over.append(f"{state} at {(x, up, z)}")
    if over:
        return f"under {_listed(over)}"
    if view.in_border(cell) is False:
        return "past the world border"
    return "which does not stand as its rule has it"


def _portal_cells(placed) -> int:
    """How many cells of a lit portal the circuit ``placed`` holds
    (``Part.portal``)."""
    return sum(part.kind == "portal" for part in placed.parts)


def _dimension_faults(placed, dimension: str) -> list:
    """Why the placed circuit ``placed`` does not work in ``dimension``:
    one fault for a circuit whose villagers summon golems and one for a
    circuit holding a portal, each in any dimension but the overworld; empty
    there, and for any other circuit. A dimension a data pack adds has a type
    of its own, which nothing here reads, so it is refused with the nether
    and the end."""
    faults = []
    if dimension == _SKY_DIMENSION:
        return faults
    if placed.summons:
        faults.append(
            f"its villagers summon a golem only once they have slept, and "
            f"nothing but the overworld's day and night sends them to bed: "
            f"it would stand in {dimension}, and it is written in "
            f"{_SKY_DIMENSION} alone")
    if _portal_cells(placed):
        faults.append(
            f"its portal makes a piglin only where the dimension's type sets "
            f"nether_portal_spawns_piglin (NetherPortalBlock.randomTick), "
            f"which of the game's own only the overworld's do: it would "
            f"stand in {dimension}, and it is written in {_SKY_DIMENSION} "
            f"alone")
    return faults


def _dark_caught(placed) -> bool:
    """Whether what the catches of ``placed`` hold comes to it of itself,
    as the dark brings a monster: a circuit that catches, but for one that
    names its quarry (``Circuit.quarry``) and makes it -- a portal's
    piglins, or golems its villagers summon with no monster named beside
    them."""
    if not placed.catches:
        return False
    if not placed.quarry:
        return True
    if _portal_cells(placed):
        return False
    return (not placed.summons
            or any(kind in MONSTERS for kind in placed.quarry))


def _keeps_mobs(placed) -> bool:
    """Whether a pen of ``placed`` holds what nobody calls an animal: a
    villager, or a monster (``ecology.MONSTERS``, the chicken among them
    aside)."""
    return any(kind == VILLAGER or (kind in MONSTERS and kind != HEN)
               for kind in placed.pens.values())


def _fall_faults(view, needs) -> list:
    """Rule S over each fall need of ``needs`` (``world_needs()``,
    ``("fall", world cell)`` pairs; any other need is passed over): in the
    nine columns round the cell, the :data:`_FALL_CLEAR` cells under its
    level are empty, every one, read over ``view`` -- the world with the
    plan laid, or as it stands -- as the game loads it (``_empty``: any of
    the game's airs, and the void air the view answers past the world's
    floor). Water, a ledge, a leaf, a torch or anything else is a fault,
    one a need naming the first cell found, level by level downward and
    in ``(x, z)`` order within a level, or the first cell that cannot be
    read. A static rule, never run: the fault says so."""
    faults = []
    for need in needs:
        if not _fall_need(need):
            continue
        x, y, z = need[1]
        found = None
        for down in range(1, _FALL_CLEAR + 1):
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    under = (x + dx, y - down, z + dz)
                    state = view.state(under)
                    if state is None:
                        found = (f"a charge it spends falls from {need[1]}, "
                                 f"and nothing could be read at {under}: "
                                 f"{view.why(under)}")
                    elif not _empty(state):
                        found = (f"a charge it spends falls from {need[1]}, "
                                 f"and {state} stands at {under}: rule S "
                                 f"wants the {_FALL_CLEAR} cells under that "
                                 f"level empty in the nine columns round "
                                 f"it, so the charge blows more than 8 from "
                                 f"the engine and both docks -- water, a "
                                 f"ledge or a leaf is no fall, and S is a "
                                 f"static rule, never run")
                    if found is not None:
                        break
                if found is not None:
                    break
            if found is not None:
                break
        if found is not None:
            faults.append(found)
    return faults


#: How far a primed charge falls before it blows, in cells under the cell
#: it is spent in: it falls at 0.04 a tick squared with drag 0.98 and
#: blows after 80 ticks, 79.8 blocks down (``PrimedTnt``, javap 26.4), so
#: over a deeper drop it blows in the air, 80 under the charge. That
#: assumes a block over the cell it is spent in, as the bomber's slime is:
#: a charge is primed rising at 0.2 a tick, and with that cell open it
#: rises first and falls only 73.5 in its 80 ticks, which no rule here
#: lays. Rule S's arithmetic, never run.
FUSE_FALL = 80

#: How far round a burst point the blast box reaches: a blast of power 4
#: breaks no block 7 or more away and hurts nothing past 8
#: (``ServerExplosion``, javap 26.4). Rule S's arithmetic, never run.
_BLAST_REACH = 8


def _passable(state) -> bool:
    """Whether a falling charge passes through a cell holding ``state``,
    as rule S reads it for the blast: a cell whose collision shape shows no
    face (``block_facts``' collision faces, water's wall masks) -- water,
    lava, a vine, a torch, grass, a cobweb -- which a falling entity meets
    nothing in. A shape that shows no whole face but stands in its cell, a
    candle, reads as passable too, which can only take the reading lower,
    and the box :func:`_blast_box` makes spans both readings."""
    return not any(facts(state.name, state.properties).collision)


def _burst_points(view, needs) -> tuple:
    """``(points, faults)`` for each fall need of ``needs`` (``("fall",
    world cell)``; any other need passed over), read over ``view`` -- the
    world with the plan laid: each of the nine columns round the cell
    followed down from the level under it to its first block that is not
    empty (:func:`~.._common._empty`, as rule S reads one), the burst point
    the cell over that block; and where that block is more than
    :data:`FUSE_FALL` cells under the charge, or the column runs out of the
    world with none -- the view answers void air past its floor -- the
    point :data:`FUSE_FALL` under it, since the charge blows in the air.
    A charge falls through what has no collision (:func:`_passable`):
    water, a vine, a torch. So where the first block is one such, the
    column is followed on to its first block it is not, or to
    :data:`FUSE_FALL` under, and that lower burst is a point too: the box
    round them holds where the charge blows whichever way the game reads
    the cell. ``points`` lists them in need, column and ``(x, z)`` order,
    the lower after the higher where a column gives two; a cell that
    cannot be read on the way down is a fault naming it, since what is
    not read may be the block the charge lands on."""
    points, faults = [], []
    for need in needs:
        if not _fall_need(need):
            continue
        x, y, z = need[1]
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                high = low = None
                unread = False
                for down in range(1, FUSE_FALL + 1):
                    under = (x + dx, y - down, z + dz)
                    state = view.state(under)
                    if state is None:
                        faults.append(
                            f"a charge it spends falls from {need[1]}, and "
                            f"nothing could be read at {under}, on its way "
                            f"down, so where it blows cannot be said: "
                            f"{view.why(under)}")
                        unread = True
                        break
                    if _empty(state):
                        continue
                    if high is None:
                        high = y - down + 1
                    if not _passable(state):
                        low = y - down + 1
                        break
                if unread:
                    continue
                if high is None:
                    high = y - FUSE_FALL
                if low is None:
                    low = y - FUSE_FALL
                points.append((x + dx, high, z + dz))
                if low != high:
                    points.append((x + dx, low, z + dz))
    return tuple(points), faults


def _blast_box(points) -> tuple | None:
    """The box :data:`_BLAST_REACH` round the burst points ``points``
    (:func:`_burst_points`), ``(low, high)`` world corners -- x and z the
    span of the nine columns, y the lowest and the highest burst -- or None
    for none."""
    if not points:
        return None
    reach = _BLAST_REACH
    low = tuple(min(point[i] for point in points) - reach for i in range(3))
    high = tuple(max(point[i] for point in points) + reach for i in range(3))
    return low, high


def _blast_faults(box, *, site: str, region_dir: str, paths, zones,
                  others, dimension) -> list:
    """Why the blast box ``box`` (:func:`_blast_box`) may not be met from
    the worksite named ``site``: one fault for each region file of
    ``region_dir`` (world-relative, slashes as a manifest spells them) it
    reaches that ``paths``, the files the worksite's snapshot holds, does
    not -- the region of each chunk it spans and of each chunk round
    those, whose light and blocks a blast settles, as a guard admits a
    write -- then one for each protected zone of ``zones`` (``(name,
    (low, high))``, :meth:`~heaton_voxel.craft.worksite.SiteGuard.
    zones_meeting` of the box), then one for each worksite of ``others``
    (:func:`~heaton_voxel.craft.worksite.list_worksites`'s summaries, the
    worksite ``site`` itself left out by :func:`_other_worksites`) whose
    ground box meets the box's x and z, edges included, in ``dimension``
    or in none recorded: a restore of one undoes the other's, and a blast
    over a build somebody snapshotted is theirs to allow. A summary with no
    box -- a hand-made backup, a damaged or misnamed record -- is no
    worksite's box and is passed over. Empty where it may be met."""
    (x0, y0, z0), (x1, y1, z1) = box
    words = f"the blast box {(x0, y0, z0)}..{(x1, y1, z1)}"
    faults = []
    held = set(paths)
    seen = set()
    for rx in range(((x0 >> 4) - 1) >> 5, (((x1 >> 4) + 1) >> 5) + 1):
        for rz in range(((z0 >> 4) - 1) >> 5, (((z1 >> 4) + 1) >> 5) + 1):
            rel = f"{region_dir}/r.{rx}.{rz}.mca"
            if rel in held or rel in seen:
                continue
            seen.add(rel)
            faults.append(f"{rel} is not in worksite {site!r}'s snapshot, "
                          f"and {words} -- 8 round where the charge it "
                          f"spends blows, rule S, a static rule never run -- "
                          f"reaches it or the chunks round it: restore() "
                          f"could not take the blast back")
    for name, (low, high) in zones:
        faults.append(f"{words} meets protected zone {name!r} at "
                      f"{low}..{high}: the charge it spends would blow "
                      f"within 8 of it (rule S, a static rule never run)")
    for summary in others:
        if summary.box is None:
            continue
        if summary.dimension not in (None, dimension):
            continue
        bx0, bz0, bx1, bz1 = summary.box
        if bx0 <= x1 and x0 <= bx1 and bz0 <= z1 and z0 <= bz1:
            faults.append(f"{words} meets worksite {summary.name!r}'s box "
                          f"{summary.box} (x0, z0, x1, z1): the charge it "
                          f"spends would blow within 8 of a build another "
                          f"worksite snapshotted, whose restore and this "
                          f"one's would undo each other (rule S, a static "
                          f"rule never run)")
    return faults


def _other_worksites(world, own_directory) -> list:
    """Every worksite :func:`~heaton_voxel.craft.worksite.list_worksites`
    finds under ``world`` but the one whose directory is ``own_directory``
    -- the guard's own, matched by its real path, never by its name, so a
    worksite opened with ``directory=`` elsewhere leaves every listed one
    in, a namesake among them."""
    own = os.path.normcase(os.path.realpath(own_directory))
    return [summary for summary in list_worksites(world)
            if os.path.normcase(os.path.realpath(summary.directory)) != own]


#: Where a save keeps its game rules, under its root, as the game writes
#: it: ``data`` holding each rule by its id (fact 14).
_GAME_RULES = ("data", "minecraft", "game_rules.dat")

#: The game rule ``TntBlock.prime`` reads first (javap, 26.4): off, no
#: charge is primed and a bomber's engine carries its charge home. Joined
#: from its word, as a profession's id is: a game rule is no id of the
#: registries ``tests/test_block_ids.py`` holds the code's ids to.
_TNT_EXPLODES = "{}:{}".format("minecraft", "tnt_explodes")


def _tnt_rule(root) -> tuple:
    """``(on, words)``: the world's ``tnt_explodes`` game rule read from
    ``data/minecraft/game_rules.dat`` under the save's root ``root`` with
    the lower tier's NBT reader -- ``on`` True, False, or None where the
    file or the key is absent and the game's default, on, is taken, which
    ``words`` then says. A file that does not read, a ``data`` that is no
    compound or a rule that is no byte raises ``NBTError`` naming the
    cause: a damaged world is never taken for the default."""
    path = os.path.join(root, *_GAME_RULES)
    shown = "/".join(_GAME_RULES)
    if not os.path.exists(path):
        return None, (f"the world's {_TNT_EXPLODES}: no {shown}, so the "
                      f"game's default, on, is taken")
    try:
        loaded = NBT.load(path)
    except Exception as exc:
        # Whatever the reader raises on a damaged file -- a short payload
        # gives struct.error or IndexError, not only NBTError -- is a file
        # that does not read, never a traceback past the writer.
        raise NBTError(f"{shown} does not read, so whether the world's "
                       f"{_TNT_EXPLODES} primes a charge cannot be said: "
                       f"{type(exc).__name__}: {exc}") from exc
    rules = loaded.root.get("data") if isinstance(loaded.root,
                                                  TagCompound) else None
    if rules is None:
        return None, (f"the world's {_TNT_EXPLODES}: {shown} keeps no data, "
                      f"so the game's default, on, is taken")
    if not isinstance(rules, TagCompound):
        raise NBTError(f"{shown}'s data is no compound, so whether the "
                       f"world's {_TNT_EXPLODES} primes a charge cannot be "
                       f"said")
    value = rules.get(_TNT_EXPLODES)
    if value is None:
        return None, (f"the world's {_TNT_EXPLODES}: {shown} keeps no such "
                      f"rule, so the game's default, on, is taken")
    if not isinstance(value, TagByte):
        raise NBTError(f"{shown}'s {_TNT_EXPLODES} is {to_snbt(value)}, no "
                       f"byte, so whether it primes a charge cannot be said")
    return bool(int(value)), None


#: The two game rules a pen and a turf ask of the world (group 14's facts 8
#: and 9), joined from their words as :data:`_TNT_EXPLODES` is: how many
#: mobs meet before one is crammed, stored as an int, and whether a mob's
#: bite writes its block, stored as a byte.
_CRAMMING = "{}:{}".format("minecraft", "max_entity_cramming")
_GRIEFING = "{}:{}".format("minecraft", "mob_griefing")

#: The game's default of :data:`_CRAMMING`, taken where the world keeps
#: none (``GameRules``, javap 26.4.1).
_CRAMMING_DEFAULT = 24

#: The entity type a cramming pen holds, read off the contents value so
#: that no entity id is spelled here: a circuit penning one reads the
#: world's :data:`_CRAMMING`.
_COW = Occupant.cow().kind


def _game_rule(root, rule: str, kind, what: str) -> tuple:
    """``(value, absent)``: the game rule ``rule`` read from
    ``data/minecraft/game_rules.dat`` under the save's root ``root`` with
    the lower tier's NBT reader, as :func:`_tnt_rule` reads its own, but
    taking the rule as the tag type ``kind`` it is stored as -- a
    ``TagInt`` for a count, a ``TagByte`` for a switch -- its value an int;
    or ``(None, words)`` where the file, its ``data`` or the rule is
    absent, ``words`` saying which, the game's default then taken by the
    caller. A file that does not read, a ``data`` that is no compound or a
    rule of another type raises ``NBTError`` naming the cause and ``what``
    the rule decides: a damaged world is never taken for the default."""
    path = os.path.join(root, *_GAME_RULES)
    shown = "/".join(_GAME_RULES)
    if not os.path.exists(path):
        return None, f"no {shown}"
    try:
        loaded = NBT.load(path)
    except Exception as exc:
        # Whatever the reader raises on a damaged file is a file that does
        # not read, never a traceback past the writer.
        raise NBTError(f"{shown} does not read, so the world's {rule}, "
                       f"which decides {what}, cannot be said: "
                       f"{type(exc).__name__}: {exc}") from exc
    rules = loaded.root.get("data") if isinstance(loaded.root,
                                                  TagCompound) else None
    if rules is None:
        return None, f"{shown} keeps no data"
    if not isinstance(rules, TagCompound):
        raise NBTError(f"{shown}'s data is no compound, so the world's "
                       f"{rule}, which decides {what}, cannot be said")
    value = rules.get(rule)
    if value is None:
        return None, f"{shown} keeps no such rule"
    if not isinstance(value, kind):
        noun = "int" if kind is TagInt else "byte"
        raise NBTError(f"{shown}'s {rule} is {to_snbt(value)}, no {noun}, "
                       f"so {what} cannot be said")
    return int(value), None


def _herd_rules(root, *, cramming: bool, griefing: bool) -> tuple:
    """``(refusals, said)`` for :meth:`MachineMixin.machine`'s check 4 over
    a circuit that pens cows (``cramming``) or lays turf (``griefing``):
    the world's ``max_entity_cramming``, an int, and ``mob_griefing``, a
    byte, each read by :func:`_game_rule` -- absent, the game's default
    (24, on) is taken -- and each read named in ``said`` for
    ``MachineResult.unjudged``. Cramming at 0 or below, which no mob is
    ever crammed under (``LivingEntity.pushEntities`` asks it above 0),
    and griefing off, under which a sheep's bite never turns its turf to
    dirt (``EatBlockGoal`` skips the block write alone), are each one
    refusal. A file or a rule that does not read raises ``NBTError``."""
    refusals, said = [], []
    shown = "/".join(_GAME_RULES)
    if cramming:
        value, absent = _game_rule(root, _CRAMMING, TagInt,
                                   "whether its pen culls a herd")
        if absent is not None:
            said.append(f"the world's {_CRAMMING}: {absent}, so the game's "
                        f"default, {_CRAMMING_DEFAULT}, is taken -- its pen "
                        f"culls where more than {_CRAMMING_DEFAULT} mobs "
                        f"meet, at random (LivingEntity.pushEntities), which "
                        f"nothing here runs")
        elif value <= 0:
            refusals.append(f"the world's {_CRAMMING} is {value}, so no mob "
                            f"is ever crammed (LivingEntity.pushEntities asks "
                            f"it above 0) and its pen culls nothing")
        else:
            said.append(f"the world's {_CRAMMING} is {value}, read from "
                        f"{shown} -- its pen culls where more than {value} "
                        f"mobs meet, at random (LivingEntity.pushEntities), "
                        f"which nothing here runs")
    if griefing:
        value, absent = _game_rule(root, _GRIEFING, TagByte,
                                   "whether a sheep's bite turns its turf "
                                   "to dirt")
        if absent is not None:
            said.append(f"the world's {_GRIEFING}: {absent}, so the game's "
                        f"default, on, is taken -- a sheep's bite turns its "
                        f"turf to dirt (EatBlockGoal), which nothing here "
                        f"runs")
        elif value == 0:
            refusals.append(f"the world's {_GRIEFING} is off, so a sheep's "
                            f"bite never turns its turf to dirt (EatBlockGoal "
                            f"skips the block write, and the sheep still eats "
                            f"and regrows its wool): its observer never fires "
                            f"and nothing is shorn")
        else:
            said.append(f"the world's {_GRIEFING} is on, read from {shown} "
                        f"-- a sheep's bite turns its turf to dirt "
                        f"(EatBlockGoal), which nothing here runs")
    return refusals, said


#: The game rules a circuit that needs a spawner or catches monsters asks
#: of the world, joined from their words as :data:`_TNT_EXPLODES` is, each
#: stored as a byte: whether a spawner tries at all, whether mobs, and
#: monsters among them, spawn of themselves, and whether a dead mob gives
#: anything.
_SPAWNERS_WORK = "{}:{}".format("minecraft", "spawner_blocks_work")
_SPAWN_MOBS = "{}:{}".format("minecraft", "spawn_mobs")
_SPAWN_MONSTERS = "{}:{}".format("minecraft", "spawn_monsters")
_MOB_DROPS = "{}:{}".format("minecraft", "mob_drops")

#: Each of those as ``(rule, what it decides, what is lost with it off,
#: where the game reads it)``, on by default (javap 26.4.1): the spawner's,
#: for a circuit that needs one; the two natural spawning asks, for one that
#: catches monsters and needs none; and the drops', for either.
_SPAWNER_RULES = (
    (_SPAWNERS_WORK, "whether its spawner tries at all",
     "its spawner brings nothing", "BaseSpawner.serverTick"),)
_NATURAL_RULES = (
    (_SPAWN_MOBS, "whether any mob spawns of itself",
     "no monster comes to it", "ServerLevel.isSpawningMonsters"),
    (_SPAWN_MONSTERS, "whether a monster spawns of itself",
     "no monster comes to it", "ServerLevel.isSpawningMonsters"))
_DROP_RULES = (
    (_MOB_DROPS, "whether a mob that dies gives anything",
     "what dies in it gives no item and no experience",
     "LivingEntity.shouldDropLoot, dropExperience"),)

#: What a circuit holding a portal asks besides (javap 26.4.1): whether what
#: comes out of it goes after a turtle egg, a byte; and how many cells of a
#: section tick at random each game tick, an int, 3 where the world keeps
#: none and never below 0 (``GameRules``).
_PORTAL_RULES = (
    (_GRIEFING, "whether a piglin goes after a turtle egg",
     "no piglin goes after a turtle egg, and none is drawn off its portal",
     "RemoveBlockGoal.canUse"),)
_TICK_SPEED = "{}:{}".format("minecraft", "random_tick_speed")
_TICK_SPEED_DEFAULT = 3

#: The cells of a section, among which its random ticks fall, and the die a
#: portal's cell rolls at each: under the difficulty's own number, it makes
#: a piglin (``NetherPortalBlock.randomTick``, javap 26.4.1).
_SECTION_CELLS = 4096
_PORTAL_DIE = 2000
_DIFFICULTY_IDS = {"easy": 1, "normal": 2, "hard": 3}

#: The difficulty that takes every monster out of the world
#: (``Mob.checkDespawn``) and lets a spawner bring none
#: (``BaseSpawner.serverTick``, javap 26.4.1).
_PEACEFUL = "peaceful"


def _cramming_said(root, shown: str) -> str:
    """What the world's ``max_entity_cramming`` does to the mobs that wait
    in a farm, for ``MachineResult.unjudged``: said and never refused."""
    value, absent = _game_rule(root, _CRAMMING, TagInt,
                               "how many mobs may wait in one cell")
    if value is not None and value <= 0:
        return (f"the world's {_CRAMMING} is {value}, read from {shown} "
                f"-- so no mob is ever crammed "
                f"(LivingEntity.pushEntities asks it above 0), and what "
                f"waits in its catches is never thinned")
    opening = (f"the world's {_CRAMMING}: {absent}, so the game's "
               f"default, {_CRAMMING_DEFAULT}, is taken" if value is None
               else f"the world's {_CRAMMING} is {value}, read from {shown}")
    most = _CRAMMING_DEFAULT if value is None else value
    return (f"{opening} -- where more than {most} mobs meet some die "
            f"of it, at random (LivingEntity.pushEntities), and give "
            f"no experience, which nothing here runs")


def _spawn_rules(save, *, spawners: bool, catches: bool,
                 summons: bool = False, portal: int = 0) -> tuple:
    """``(refusals, said)`` for :meth:`MachineMixin.machine`'s check 4 over
    a circuit that needs a spawner (``spawners``), catches the monsters the
    dark brings (``catches``, :func:`_dark_caught`), has villagers that
    summon golems (``summons``) or holds ``portal`` cells of a lit portal,
    read as :func:`_herd_rules` reads its two; both empty for a circuit that
    does none, whose world's rules are not read.

    With a spawner, the world's ``spawner_blocks_work``; with a portal, or
    catches and no spawner, ``spawn_mobs`` and ``spawn_monsters``; with a
    portal, ``mob_griefing``; with any, ``mob_drops`` -- each a byte, off one
    refusal, absent the game's default, on. Then ``max_entity_cramming``, an
    int, for all but summons alone, said and never refused, since what it
    decides is how many wait and not whether any comes; the difficulty as
    ``level.dat`` has it, for any, peaceful one refusal; and, with a portal,
    ``random_tick_speed``, an int, refused at 0 or below, where no cell of it
    ticks, and otherwise said with the piglins it gives at that difficulty,
    by arithmetic.
    Each read is named in ``said`` for ``MachineResult.unjudged``. A file, a
    rule or a difficulty that does not read raises ``NBTError``, and so does
    a ``level.dat`` that holds no difficulty, for which no default is taken.
    The game's ``fall_damage`` rule is about players alone (``Player``), so
    it is not read."""
    refusals: list = []
    said: list = []
    if not (spawners or catches or summons or portal):
        return refusals, said
    shown = "/".join(_GAME_RULES)
    rules = _SPAWNER_RULES if spawners else ()
    if portal or (catches and not spawners):
        rules += _NATURAL_RULES
    if portal:
        rules += _PORTAL_RULES
    rules += _DROP_RULES
    for rule, decides, lost, where in rules:
        value, absent = _game_rule(save.path, rule, TagByte, decides)
        if absent is not None:
            said.append(f"the world's {rule}: {absent}, so the game's "
                        f"default, on, is taken -- with it off {lost} "
                        f"({where}), and nothing here runs either")
        elif value == 0:
            refusals.append(f"the world's {rule} is off, so {lost} "
                            f"({where})")
        else:
            said.append(f"the world's {rule} is on, read from {shown} -- "
                        f"with it off {lost} ({where}), and nothing here "
                        f"runs either")
    if spawners or catches or portal:
        said.append(_cramming_said(save.path, shown))
    difficulty = save.difficulty()
    if difficulty == _PEACEFUL:
        lost = ""
        if spawners or catches:
            lost += " and a spawner brings none (BaseSpawner.serverTick)"
        if summons:
            lost += (", so what its villagers fear is taken away and they "
                     "summon no golem (VillagerPanicTrigger)")
        if portal:
            lost += (", and a portal makes no piglin "
                     "(NetherPortalBlock.randomTick)")
        refusals.append(f"the world's difficulty is peaceful, under which no "
                        f"monster stays (Mob.checkDespawn){lost}")
    else:
        said.append(f"the world's difficulty is {difficulty}, read from "
                    f"level.dat -- peaceful takes every monster out of the "
                    f"world (Mob.checkDespawn), and what this one does to "
                    f"its monsters nothing here runs")
    if portal:
        value, absent = _game_rule(save.path, _TICK_SPEED, TagInt,
                                   "how often a cell of its portal ticks")
        if value is not None and value <= 0:
            refusals.append(f"the world's {_TICK_SPEED} is {value}, so no "
                            f"cell of its portal ever ticks and it makes no "
                            f"piglin (NetherPortalBlock.randomTick)")
        else:
            speed = _TICK_SPEED_DEFAULT if value is None else value
            line = (f"the world's {_TICK_SPEED}: {absent}, so the game's "
                    f"default, {speed}, is taken" if value is None
                    else f"the world's {_TICK_SPEED} is {speed}, read from "
                         f"{shown}")
            if difficulty in _DIFFICULTY_IDS:
                every = max(1, round(
                    _SECTION_CELLS * _PORTAL_DIE
                    / (portal * speed * _DIFFICULTY_IDS[difficulty])))
                line += (f" -- its {portal} portal cells then make about one "
                         f"piglin every {every:,} ticks at {difficulty}, "
                         f"with a player near enough for spawning "
                         f"(NetherPortalBlock.randomTick): arithmetic, which "
                         f"nothing here runs")
            said.append(line)
    return refusals, said


def _item_count(tag) -> int:
    """How many items a stored container -- a block entity's or an
    entity's compound -- holds in its ``Items``: each stack's ``count``
    (``Count`` before 1.20.5), 1 where a stack names none, as the game
    reads one."""
    items = tag.get("Items") if hasattr(tag, "get") else None
    total = 0
    for entry in items or ():
        count = entry.get("count", entry.get("Count", 1)) if hasattr(
            entry, "get") else 0
        total += int(count)
    return total


#: The six cells beside a cell, as offsets.
_SIDES = ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1),
          (0, 0, 1))


def _reach_of(lights) -> tuple:
    """Every offset from a charge at which a fire or a lava, setting fire at
    the ``lights`` offsets from itself, lights a cell beside the charge --
    the charge's own cell left out -- in ``(y, z, x)`` order."""
    found = {(sx - dx, sy - dy, sz - dz) for sx, sy, sz in _SIDES
             for dx, dy, dz in lights}
    found.discard((0, 0, 0))
    return tuple(sorted(found,
                        key=lambda cell: (cell[1], cell[2], cell[0])))


#: Where a fire, as an offset from a charge, primes it (javap, 26.4):
#: beside it, where ``FireBlock.tick`` calls ``checkBurnOut`` of each of
#: its six neighbors and that calls ``TntBlock.prime``; or where the same
#: tick can light a cell beside it -- x and z -1 to 1 and y -1 to 4 from
#: the fire -- which the charge's own ignite odds make likely, and a fire so
#: lit primes the charge at its own tick.
_FIRE_REACH = _reach_of(
    [(0, 0, 0)] + [(dx, dy, dz) for dx in (-1, 0, 1) for dy in range(-1, 5)
                   for dz in (-1, 0, 1) if (dx, dy, dz) != (0, 0, 0)])

#: Where a lava, as an offset from a charge, can light a fire beside it at
#: its random tick (``LavaFluid.randomTick``, javap 26.4): a walk of 1 or 2
#: steps (``nextInt(3)``), each a cell up and -1 to 1 along x and z,
#: lighting the first air it meets that has a flammable neighbor -- the
#: charge is one -- or, where ``nextInt(3)`` gives 0, three tries at a cell
#: over a flammable block -1 to 1 along x and z at its own level, which the
#: walk's first step covers. Read here as a walk of up to 3, stricter than
#: the game, so a lava from 0 to 4 under a charge and up to 4 across it is
#: within reach; nor is the walk stopping at what blocks it read.
_LAVA_REACH = _reach_of(
    [(dx, k, dz) for k in (1, 2, 3) for dx in range(-k, k + 1)
     for dz in range(-k, k + 1)])

#: What a machine result names as not judged, whatever its proof and never
#: a fault, where it holds a charge: what primes one but a signal, beyond
#: what :func:`_burn_faults` reads.
_BURN_ASPECT = ("what primes a charge but a signal, beyond fire and lava "
                "within their reach of a cell beside it: an explosion, a "
                "burning projectile, and fire that spreads into that reach "
                "from farther off, which nothing here follows")


def _is_fire(state) -> bool:
    """Whether ``state`` is a fire that burns its neighbors: ``FireBlock``,
    never soul fire, whose class declares no tick (javap, 26.4)."""
    return "FireBlock" in classes_of(state.name)


def _is_lava(state) -> bool:
    """Whether ``state`` holds lava: fluid, and no water."""
    return (holds_fluid(state.name, state.properties)
            and not holds_water(state.name, state.properties))


def _charge_cells(placed) -> dict:
    """``{world cell: where}``: every cell a charge of ``placed`` stands in,
    at rest and in every pose of every flight it declares, ``k`` 0 to the
    flight's cycles (a spent charge in none after it is spent), each with
    the words that say which pose, the first found -- rest before any
    flight -- in ``(y, z, x)`` order."""
    found: dict = {}

    def add(cells, where):
        for cell in sorted(cells, key=_yzx):
            if cell not in found and "TntBlock" in classes_of(
                    cells[cell].name):
                found[cell] = where

    add(placed.world_cells(), "at rest")
    for flight in placed.flights:
        for k in range(flight.cycles + 1):
            add(placed.world_flight_pose(flight.name, k),
                f"{k} cycle{'' if k == 1 else 's'} along flight "
                f"{flight.name!r}")
    return dict(sorted(found.items(), key=lambda item: _yzx(item[0])))


def _burn_faults(view, charges) -> list:
    """What primes a charge but a signal, read over ``view`` -- the world
    with the plan laid, or as it stands -- for each cell of ``charges``
    (:func:`_charge_cells`): fire within :data:`_FIRE_REACH` of it, or lava
    within :data:`_LAVA_REACH`, one fault a charge naming the first such
    cell found in ``(y, z, x)`` order, or the first cell that cannot be
    read there, since a cell not read may hold either. The rest rule a TNT
    is judged by (``redstone.CHARGE_RESTS``) reads a signal alone, so a
    charge beside fire reads at rest there: this is the writer's half of
    its surroundings. Stricter than the game, which may take a while to
    light a fire and reads its game rules on spreading one."""
    faults = []
    for charge, where in charges.items():
        x, y, z = charge
        reach = {}
        for offsets, kind in ((_FIRE_REACH, "fire"), (_LAVA_REACH, "lava")):
            for dx, dy, dz in offsets:
                reach.setdefault((x + dx, y + dy, z + dz), set()).add(kind)
        found = None
        for cell in sorted(reach, key=_yzx):
            state = view.state(cell)
            if state is None:
                found = (f"a charge stands at {charge} ({where}), and nothing "
                         f"could be read at {cell}, where fire or lava would "
                         f"prime it: {view.why(cell)}")
            elif ("fire" in reach[cell] and _is_fire(state)) or (
                    "lava" in reach[cell] and _is_lava(state)):
                source = ("fire beside it burns it at its tick, and fire "
                          "lights a cell beside it from -1 to 1 across and "
                          "-4 to 1 under it (FireBlock.tick and "
                          "checkBurnOut)" if _is_fire(state) else
                          "lava within the reach its random tick lights a "
                          "fire from, up to 4 under it and 4 across, lights "
                          "a fire beside it (LavaFluid.randomTick, a walk "
                          "of 1 or 2 steps read as up to 3)")
                found = (f"a charge stands at {charge} ({where}), and "
                         f"{state} at {cell} would prime it with no signal: "
                         f"{source}, javap 26.4 -- a static rule, never run")
            if found is not None:
                break
        if found is not None:
            faults.append(found)
    return faults


#: What a machine result's ``checks made:`` line says of
#: :func:`_corridor_faults`.
_CORRIDOR_CHECK = "signal sources beside its flights"


def _charge_flown(placed) -> bool:
    """Whether a flight of the placed circuit ``placed`` carries a charge
    (:meth:`~.parts.Part.tnt`): the circuits whose flights the writer's
    own corridor check (:func:`_corridor_faults`) and check 13's charge
    half (:func:`_charge_flights`) are asked of."""
    planned = placed.world_cells()
    return any("TntBlock" in classes_of(planned[cell].name)
               for flight in placed.world_flights()
               for cell in flight.carries if cell in planned)


def _corridor_faults(view, placed) -> list:
    """The writer's own source check over the corridor of a placed circuit
    whose flights carry a charge, read over ``view`` -- the world with the
    plan laid -- at check 5: every cell within two blocks
    (``standing._NEAR``) of a block of its engine, or of the cell over a
    piston of it, in every pose of every flight it declares, ``k`` 1 to
    the flight's cycles -- the blocks its chain carries, each moved by the
    steps of its chain so far, a charge it has spent in none -- that the
    machine lays no block in at rest or in that pose
    (``world_flight_pose``), holds no signal source of the world's
    (``mechanics(...).source``), and a cell that cannot be read is a fault
    too, since it may hold one. One fault a cell, in ``(y, z, x)`` order,
    each naming the first pose and engine cell it is found beside.

    A signal reaches a piston of the engine -- or primes its charge, or
    strongly powers a slime block that does -- only from a source beside
    the cell, or one conductor away: within two blocks, as the
    surroundings rule (check 12) reads round the machine at rest. That
    rule reads the rest alone; this reads every cell the engine and its
    charge pass, and it is not the motion model's signal check
    (``motion.flight_signals``, check 13), which is asked as well and
    whose finding nothing is never taken as proof that nothing reaches
    the engine: it asks only the cells a replayed travel names, and of a
    flight that never starts, none. Stricter than the game, which a
    source switched off, or one that only reaches a conductor beside the
    corridor, may leave unpowered; and a static rule, never run."""
    planned = placed.world_cells()
    flights = placed.world_flights()
    named = {flight.name: flight for flight in flights}
    found: dict = {}
    for flight in flights:
        carries, shift, spent = _flight_start(named, flight)
        for k in range(1, flight.cycles + 1):
            pose = placed.world_flight_pose(flight.name, k)
            gone = spent | (frozenset(flight.spends) if k == flight.cycles
                            else frozenset())
            moved = tuple(a + k * b for a, b in zip(shift, flight.step))
            engine = {(c[0] + moved[0], c[1] + moved[1], c[2] + moved[2])
                      for c in carries if c not in gone}
            where = (f"{_count(k, 'cycle', 'cycles')} along flight "
                     f"{flight.name!r}")
            centers = {}
            for cell in engine:
                state = pose.get(cell)
                if state is None:
                    continue
                centers[cell] = f"its {state.name} at {cell}"
                if _PISTON in classes_of(state.name):
                    over = (cell[0], cell[1] + 1, cell[2])
                    centers.setdefault(
                        over, f"{over}, over its piston at {cell}, where a "
                              f"signal powers that piston too")
            for center in sorted(centers, key=_yzx):
                for dx, dy, dz in _WITHIN_TWO:
                    cell = (center[0] + dx, center[1] + dy, center[2] + dz)
                    if cell in planned or cell in pose or cell in found:
                        continue
                    found[cell] = (where, centers[center])
    faults = []
    for cell in sorted(found, key=_yzx):
        where, beside = found[cell]
        state = view.state(cell)
        if state is None:
            faults.append(f"nothing could be read at {cell}, within two "
                          f"blocks of {beside} {where}, where a signal "
                          f"source of the world's would reach its engine or "
                          f"its charge: {view.why(cell)}")
        elif mechanics(state.name, state.properties).source:
            faults.append(f"{state} at {cell}, a signal source the machine "
                          f"does not own, stands within two blocks of "
                          f"{beside} {where}: a signal of the world's there "
                          f"powers its engine or primes its charge where its "
                          f"rule does not -- the writer's own check over the "
                          f"corridor, a static rule, never run")
    return faults


def _charge_flights(placed, view):
    """Each flight chain of the placed circuit ``placed`` replayed by the
    motion model over ``view`` -- the world with the plan laid, brought
    back to rest from the pose its engine stands in as check 13 brings it
    (``standing._laid_at_rest``) -- as ``[(flight, begin, flown), ...]``
    in the order its chains run, ``begin`` the view the flight starts from
    and ``flown`` what ``motion.flight`` gave, with a limit of one cycle
    more than it declares, as ``motion_check`` asks it. A flight started
    after one that did not fly its cycles whole is left out, since
    ``motion_check`` names it. None where the engine is moving, which
    ``motion_check`` names as not judged."""
    pose = flight_poses(placed, view)
    if _flight_kind(pose) == "moving":
        return None
    start = _laid_at_rest(placed, view, pose)
    ends: dict = {}
    flown_all = []
    for flight in placed.world_flights():
        begin = start if flight.after is None else ends.get(flight.after)
        if begin is None:
            ends[flight.name] = None
            continue
        travels = [_motion.Travel(cell, *_TRAVELS[kind])
                   for cell, kind in flight.cycle]
        flown = _motion.flight(begin, travels, flight.step,
                               limit=flight.cycles + 1)
        flown_all.append((flight, begin, flown))
        whole = not flown.torn and flown.cycles == flight.cycles
        ends[flight.name] = flown.view if whole else None
    return flown_all


def _primed_faults(placed, flown_all) -> list:
    """Check 13's hold of the charges the motion model primes to what the
    flights declare spent (``Flight.spends``): each flight of
    ``flown_all`` (:func:`_charge_flights`) must prime exactly the charges
    it spends, each in the cell it is spent at (``circuit._spent_at``), in
    its last cycle, and nothing else at any cycle. A charge primed
    anywhere else, or earlier, is a fault; one it declares and the model
    does not prime is a fault where the flight flew its cycles whole --
    otherwise ``motion_check`` says why it did not. Each whatever the
    proof."""
    found = {flight.name: flight for flight in placed.world_flights()}
    faults = []
    for flight, _, flown in flown_all:
        label = f"flight {flight.name!r}"
        want = {(flight.cycles, cell) for cell in _spent_at(found, flight)}
        got = {(cycle, cell) for cycle, _, cell in flown.primed}
        for cycle, cell in sorted(got - want):
            declared = (f"its rule spends a charge only at "
                        f"{_listed([str(c) for _, c in sorted(want)])} in "
                        f"its last cycle, {flight.cycles}" if want else
                        "its rule spends no charge")
            faults.append(f"{label}: the motion model primes the charge it "
                          f"sets down at {cell} in cycle {cycle}, where "
                          f"{declared}: a signal reaches the charge where "
                          f"its rule does not prime it")
        whole = not flown.torn and flown.cycles >= flight.cycles
        if whole:
            for cycle, cell in sorted(want - got):
                faults.append(f"{label} spends the charge it sets down at "
                              f"{cell} in its last cycle, {cycle}, and the "
                              f"motion model primes nothing there: no "
                              f"signal reaches that cell, so its fuse does "
                              f"not prime the charge and the engine carries "
                              f"it on")
    return faults


def _flight_signal_faults(flown_all) -> list:
    """Check 13's signal half for each flight of ``flown_all``
    (:func:`_charge_flights`): ``motion.flight_signals`` over the view it
    starts from, each cell it finds a fault -- a signal of the world's
    reaching a piston of the engine or the cell over it, directly or
    through the engine's own slime or honey from a source under or beside
    it, or a cell where whether one does cannot be said. Its finding
    nothing is no proof that no signal of the world's reaches the engine
    -- it asks only the pistons a replayed travel names, at the poses a
    travel left, and a flight of no replayed travels it answers ``{}`` --
    so a flight none of whose travels moves anything, which it asks of no
    pose, is never taken as clean: it is a fault here, stricter than not
    judged, since a charged engine that never starts carries its charge
    nowhere its rule says; and the writer's own check over the corridor
    (:func:`_corridor_faults`, at check 5) is asked beside it. Each
    whatever the proof."""
    faults = []
    for flight, begin, flown in flown_all:
        label = f"flight {flight.name!r}"
        if not any(isinstance(done.result, _motion.PushSet)
                   for done in flown.replayed):
            faults.append(f"{label} never starts: no travel of it moves, so "
                          f"whether a signal of the world's reaches its "
                          f"engine is asked of no pose of it -- the motion "
                          f"model's signal check finding nothing there is "
                          f"no proof")
            continue
        for cell, words in _motion.flight_signals(begin, flown).items():
            faults.append(f"{label}: {words}")
    return faults


def _chunk_borders(cells) -> list:
    """``[(axis, at), ...]``: every chunk border, ``x=16k`` and then
    ``z=16k`` in order, that the box of ``cells`` (world cells) crosses --
    a border between two of its columns. Empty for a box in one chunk."""
    found = []
    for axis, index in (("x", 0), ("z", 2)):
        low = min(cell[index] for cell in cells)
        high = max(cell[index] for cell in cells)
        found += [(axis, chunk * 16)
                  for chunk in range((low >> 4) + 1, (high >> 4) + 1)]
    return found


def _railed(cells: dict, cell) -> bool:
    """Whether the entity a placed circuit stands in the world cell
    ``cell`` stands on a rail there, ``cells`` its ``world_cells()``: a
    circuit stands an entity in a cell holding a block of its own only
    where the entity is a minecart and the block one of its rails
    (``circuit._occupants``), so exactly where ``cell`` is one of
    ``cells`` -- the test :meth:`~.circuit.Circuit.to_schematic` renders
    by, so the writer stands a cart on a rail 0.0625 over its cell's floor
    and not on the ground (``Occupant.nbt(..., on_rail=True)``), as the
    game leaves one, and as a schematic of the circuit has it."""
    return cell in cells


def _yzx(cell) -> tuple:
    return (cell[1], cell[2], cell[0])


def _chunk_of(cell) -> tuple:
    return (cell[0] >> 4, cell[2] >> 4)


def _first(faults, noun: str = "faults") -> str:
    """The one fault, or how many there are and the first."""
    if len(faults) == 1:
        return str(faults[0])
    return f"{len(faults)} {noun}, first: {faults[0]}"


def _where(found) -> str:
    """``[(name, cell), ...]`` in words: the first, and how many more."""
    (name, cell), more = found[0], len(found) - 1
    return f"the {name} at {cell}" + (f" (and {more} more)" if more else "")


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _listed(words) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"


def _tile_kind(tile) -> str:
    """A stored block entity's ``id``, with the game's namespace where it
    names none."""
    found = str(tile.get("id", ""))
    return found if ":" in found or not found else f"minecraft:{found}"


def _carried(contents: dict, versions: dict) -> tuple:
    """``((chunk, version, ((kind, carried), ...)), ...)``, in chunk order:
    each chunk the machine's block entities stand in (``contents``, ``{cell:
    Contents}``, whether the write stores them or finds them standing) at
    another DataVersion than the game whose verdicts the lookup reads
    (``proven.DATA_VERSION``, read now) -- a chunk step 7 of the lookup
    takes for one nothing has shown the game's own fixer turns into the
    case the game was given -- its DataVersion (``versions``, by chunk),
    and each kind of block entity standing there, sorted, with whether the
    newest game's own chunk fixer turned every case of that kind read at
    that DataVersion into its own (``contents_facts.carried``). That is
    what the fixer does with what a block entity holds, and says nothing
    of the chunk's blocks, so it leaves the proof as it is."""
    data_version = proven.DATA_VERSION
    found: dict = {}
    for cell, value in contents.items():
        chunk = _chunk_of(cell)
        version = versions[chunk]
        if version != data_version:
            found.setdefault((chunk, version), set()).add(value.kind)
    return tuple(
        (chunk, version, tuple((kind, contents_facts.carried(kind, version))
                               for kind in sorted(kinds)))
        for (chunk, version), kinds in sorted(found.items()))


def _carried_words(chunk, version: int, kinds) -> str:
    """One line of :meth:`MachineResult.describe` for an entry of
    :func:`_carried`: which kinds of block entity standing in ``chunk`` the
    newest game's own chunk fixer turned every case of, read at the chunk's
    DataVersion, into its own, that nothing here shows it turning the rest
    -- a kind not every case of which it turned, or one no case was read
    of at that DataVersion -- and that this says nothing of the chunk's
    blocks."""
    newest = dict(contents_facts.GAMES).get(contents_facts.NEWEST)
    fixer = (f"the {newest} game's own chunk fixer" if newest
             else "the newest game's own chunk fixer")
    turned = [kind for kind, carried in kinds if carried]
    unshown = [kind for kind, carried in kinds if not carried]
    if turned:
        said = (f"{fixer} turned every case of {_listed(turned)} read at "
                f"that version into its own")
        if unshown:
            said += f", and nothing here shows it turns {_listed(unshown)}"
    else:
        said = (f"nothing here shows {fixer} turns {_listed(unshown)} stored "
                f"at that version into its own")
    return (f"the machine's block entities in chunk {chunk}, at DataVersion "
            f"{version}: {said} (contents_facts.carried); that says nothing "
            f"of the chunk's blocks, so it leaves the proof as it is")


def _world_streams(placed) -> dict:
    """``{world cell: (unit, captured cell)}``: each stream part of the
    placed circuit ``placed`` (:meth:`~.parts.Part.stream`) at the world
    cell its frame lays it in, with the capture its intent names. Every
    other cell -- a flow kept as found, read off a schematic whose intent
    names no stream there or read with ``intent=False``, among them -- is
    no entry, and check 2 refuses its flow as it always did."""
    return {placed.world_cell(part.at): (part.intent["unit"],
                                         part.intent["cell"])
            for part in placed.parts if part.kind == "stream"}


#: The run that settles the captured table, said where check 2 finds a
#: stream the table no longer gives as it was laid: the parts' own words.
_CAPTURES_RUN = _PARTS_CAPTURES_RUN


def _stream_unlaid(state, unit: str, spot) -> str | None:
    """Why the writer does not write ``state`` in a stream part's cell, in
    words, or None where it may (:meth:`MachineMixin.machine`'s check 2):
    the captured table (:mod:`.captured`) is looked up again for the
    part's ``unit`` and captured cell ``spot`` -- as it stands now, never
    as it stood when the part was made -- and ``state`` is written only
    where it is that table's state for them, read as
    :meth:`~.parts.Part.stream` reads it. A unit or a cell the table no
    longer holds, a captured text that does not read, and a state that is
    not the captured one are refused, the first three naming the run that
    settles the table. :func:`~.._common._fluid_unlaid` is asked of no
    stream cell, and of every other cell as before."""
    found = captured.UNITS.get(unit)
    if found is None:
        return (f"{state} is a stream of captured unit {unit[:12]}, which "
                f"the captured table no longer holds, and {_CAPTURES_RUN} "
                f"settles it")
    if not (isinstance(found, tuple) and len(found) == 4
            and isinstance(found[3], dict)):
        return (f"{state} is a stream of captured unit {unit[:12]}, whose "
                f"entry in the captured table is damaged -- not the "
                f"(rule, step, counts, cells) the table writes -- and "
                f"{_CAPTURES_RUN} settles it again")
    text = found[3].get(spot)
    if not isinstance(text, str):
        return (f"{state} is a stream at cell {spot} of captured unit "
                f"{unit[:12]}, which the captured table no longer gives as "
                f"a block state, and {_CAPTURES_RUN} settles it")
    try:
        held = check_state(text).canonical()
    except NBTError as error:
        return (f"{state} is a stream at cell {spot} of captured unit "
                f"{unit[:12]}, whose captured text {text!r} does not read "
                f"({error}), and {_CAPTURES_RUN} settles it again")
    if state != held:
        return (f"{state} is a stream at cell {spot} of captured unit "
                f"{unit[:12]}, which the game settled as {held}: flowing "
                f"water is written only as the game settled it")
    return None


class _MachineRecord(NamedTuple):
    """One machine a session wrote, as :meth:`MachineMixin.machine` keeps
    it for ``finish()`` to check again: its name, the placed circuit, the
    world cells it wrote, those it found already standing (and those of
    them it kept with other contents than its rule's), the volume cells it
    cleared, its proof, and the cells its water and the world's may run
    into -- the call's ``spill=`` and the volume it keeps for a flow, which
    the write excused as well -- then the cells whose block entities it
    wrote, and the cells of the entities it wrote and found standing."""

    name: str
    placed: Circuit
    written: frozenset
    already: frozenset
    cleared: frozenset
    proof: object
    spill: frozenset
    contents_written: frozenset = frozenset()
    occupants_written: frozenset = frozenset()
    occupants_already: frozenset = frozenset()


class _Occupied(NamedTuple):
    """What check 9 found standing in a machine's cells, and so what the
    write is: the cells to write with their states, the machine cells
    written, those already holding their block, the volume cells written
    air, what is taken, by block, the block entities written by cell, the
    cells left with other contents than the rule's, the entities written
    and found standing, by cell, and the cells left holding a block entity
    this library does not read at its chunk's DataVersion, then the cells
    left holding what its rule lets grow there (``grows``), the harvest a
    write never takes, how many animals it left standing in its pens
    (``Circuit.pens``), the owner's stock, and how many monsters in its
    catches (``Circuit.catches``) and leavings of theirs in its claim, the
    farm at work."""

    writes: dict
    written: list
    already: list
    cleared: list
    removed: dict
    contents_written: dict
    kept: list
    occupants_written: dict
    occupants_already: list
    unread: list = ()
    grown: list = ()
    livestock: int = 0
    caught: int = 0
    leavings: int = 0


class MachineResult:
    """What :meth:`MachineMixin.machine` did, and what it did not judge.

    ``name`` is the machine's word in every message (the call's ``name=``,
    or the circuit's); ``circuit`` the placed circuit written, ``frame``
    its frame, ``box`` its world box (cells and volume), ``ports`` its
    ports in world terms and ``claim`` every world cell it takes.
    ``written`` counts the machine blocks written, ``already`` the cells
    that held their block and were left as they stand, ``cleared`` the
    volume cells written air, and ``removed`` what ``dig=`` or
    ``overwrite=`` took, by block. ``block_entities`` counts the block
    entities written, ``entities`` the entities written and
    ``entities_already`` those found standing and left, ``kept`` the
    machine blocks standing already whose other contents than their rule's
    were kept, and ``unread`` those standing already, and left, whose
    block entity this library does not read at its chunk's DataVersion --
    what it holds is not known, so it is counted apart from ``kept``, and
    neither is counted among the rule's. ``grown`` counts the cells found
    holding what the rule lets grow there (``Circuit.grows``: a cane over
    its first, a fruit in a stem's sweep, an attached stem in its stem's
    cell, a tree's trunk and leaves), each left as it stands and counted
    nowhere else -- the growth is the circuit's own, as it was handed,
    since none of it travels in a schematic. ``proof`` is the
    :class:`~.proof.Proof` it was written at.
    ``unjudged`` names, as ``"<cell or aspect>: <why>"``, everything the
    static checks read and did not judge -- always at least what a control
    powers beyond the declared nets; for a circuit holding a daylight
    detector, its cell and what the sky and the clock give it; and for a
    clock -- a loop the signal model finds, or a detector -- each chunk
    border the box of its cells crosses. ``reach`` is the walk to its controls
    and back, or None where nothing was walked; ``pasted`` the lower tier's
    result of each paste, in the order written. ``strokes`` is how each
    declared stroke stood at the write, ``((name, pose), ...)`` in name
    order as :attr:`~.standing.MotionCheck.poses` gives it -- ``"rest"``,
    or ``"out"`` for one found out and left as it stands -- and empty for a
    circuit declaring none. ``flights`` is the whole pose a flying
    machine's engine stood in at the write (:func:`~.standing.
    flight_poses`): ``("rest", 0)``, or ``(flight name, k)`` for an engine
    found ``k`` cycles along a flight and left as it stands -- told apart
    by ``k``, 0 only at rest, since a flight may be named ``"rest"`` -- or
    ``("rearmed", 0)`` for an engine found home again with its charge spent
    and laid again at rest, its levers off and its charge hung;
    empty for a circuit declaring no flight. For a flying machine ``unjudged`` names,
    whatever the proof, that observers start each travel and a pulse of 2
    ticks leaves the pushed half, each chunk border the box of its cells
    and flight volume crosses -- opened as a clock's border entry is -- and
    entities and a rider, each a fault below ``run``, ``equivalent`` or
    ``tiled``; and for every circuit each hand port nobody walks to, which
    the walk leaves out. ``carts`` is where each track's cart stood at the
    write, ``((stop, how), ...)`` in track order: ``"written"`` where no
    cart stood on its track and one was written at its rule's stop,
    ``"left at its stop"`` where one rested there and ``"left at its other
    stop"`` where one rested in the other, each found wherever in the stop's
    cell it rests and left as it stands; empty for a circuit with no
    track. ``holding`` is what a container cart on its track and each sink
    of the item net its load is delivered into (:func:`~.standing.
    _delivery_sinks`) held at the write, ``((cell, block or entity id,
    items), ...)``, the carts in track order then the sinks in cell order,
    each left as it stands, its count read as stored -- empty for a
    circuit with neither. ``blast`` is the box 8 round where each charge a
    flight spends blows, ``(low, high)`` world corners, by rule S, a static
    rule never run: each of the nine columns round its fall followed down
    to its first block, or :data:`FUSE_FALL` under the charge where that is
    deeper or the column runs out of the world; None for a circuit that
    spends none. For a circuit holding a stream or a bubble column
    ``unjudged`` names the ride below ``run``, ``equivalent`` and
    ``tiled``, and at every proof each chunk border the box of its water
    cells crosses -- opened as a clock's border entry is -- never a fault;
    what its chest holds is play. ``livestock`` counts the animals found
    standing in its pens (``Circuit.pens``) of the kind each holds, the
    owner's stock, each left as it stands and never held to anything; 0
    for a circuit with none. ``caught`` counts the monsters found standing
    in its catches (``Circuit.catches``) -- the kinds its ``quarry`` names
    where it names some -- one riding another counted with its mount, and
    ``leavings`` the loose items, arrows, orbs of experience and bats found
    in cells of its claim that stood already as its rule has them: a farm at
    work, each left as it stands, and both 0 for a circuit that catches
    nothing. For a circuit that needs a spawner or catches
    monsters ``unjudged`` names the world's rules and difficulty it works
    by, as read, what was read of each spawner, and what its monsters do,
    whatever the proof and never a fault; and so it does the rules and the
    difficulty a circuit whose villagers summon golems, or one holding a
    portal, works by, naming the summoning and the portal's spawns
    themselves below ``run``, ``equivalent`` and ``tiled``, and at any proof
    the summons the world stands over. For a circuit holding lava
    ``unjudged`` names
    what a later hand does to its box, and for one with pens what its
    animals do, and the world's ``max_entity_cramming`` for one penning
    cows and ``mob_griefing`` for one laying turf, as read, whatever the
    proof and never a fault. For a machine with a track ``unjudged`` names
    each chunk border
    the track's rails cross and a cart a player logged out riding, and for
    one with a stall what its villagers offer and what comes for them,
    whatever the proof and never a fault.

    :meth:`describe` says it one fact a line -- for a circuit holding a
    piston, how its strokes stood, after what its blocks hold -- the
    verdict files the session's Builder merged beside the proof line, and
    after them, for
    each chunk the machine's block entities stand in at another DataVersion
    than the game whose verdicts were read, whether the newest game's own
    chunk fixer turned every case of their kinds read at that DataVersion
    into its own (``contents_facts.carried``) -- which says nothing of the
    chunk's blocks, so it leaves the proof as it is. Nothing in it says a
    machine does what its rule says: the proof line says what the game has
    run.
    """

    __slots__ = ("name", "circuit", "frame", "box", "ports", "claim",
                 "written", "already", "cleared", "removed", "proof",
                 "unjudged", "reach", "pasted", "block_entities", "entities",
                 "entities_already", "kept", "unread", "strokes", "grown",
                 "flights", "carts", "blast", "holding", "livestock",
                 "caught", "leavings",
                 "_checks",
                 "_verdict_files", "_carried")

    def __init__(self, name, circuit, *, written=0, already=0, cleared=0,
                 removed=None, proof=None, unjudged=(), reach=None,
                 pasted=(), block_entities=0, entities=0, entities_already=0,
                 kept=0, unread=0, checks=(), verdict_files=(), carried=(),
                 strokes=(), grown=0, flights=(), carts=(), blast=None,
                 holding=(), livestock=0, caught=0, leavings=0):
        self.name = name
        self.circuit = circuit
        self.frame = circuit.frame
        self.box = circuit.box()
        self.ports = circuit.world_ports()
        self.claim = circuit.claim()
        self.written = written
        self.already = already
        self.cleared = cleared
        self.removed = dict(removed or {})
        self.proof = proof
        self.unjudged = tuple(unjudged)
        self.reach = reach
        self.pasted = list(pasted)
        self.block_entities = block_entities
        self.entities = entities
        self.entities_already = entities_already
        self.kept = kept
        self.unread = unread
        self.strokes = tuple(strokes)
        self.grown = grown
        self.flights = tuple(flights)
        self.carts = tuple(carts)
        self.blast = blast
        self.holding = tuple(holding)
        self.livestock = livestock
        self.caught = caught
        self.leavings = leavings
        # The names of the checks made, in the order made, for describe().
        self._checks = tuple(checks)
        # The verdict files the Builder merged into the table the proof
        # was read from, in the order merged: none for the shipped table.
        self._verdict_files = tuple(verdict_files)
        # For each chunk its block entities stand in at another DataVersion
        # than the verdicts' game, whether the newest game's fixer carries
        # their kinds (_carried), for describe().
        self._carried = tuple(carried)

    def __repr__(self) -> str:
        proof = ("no proof" if self.proof is None
                 else f"{self.proof.level}, {self.proof.game}")
        held = (f", {self.block_entities} block entities, {self.entities} "
                f"entities" if self.block_entities or self.entities else "")
        return (f"<MachineResult {self.name!r}: {self.written} written, "
                f"{self.already} already, {self.cleared} cleared{held}; "
                f"{proof}; {len(self.unjudged)} not judged>")

    def describe(self) -> str:
        """The result one fact a line: what was written, left and cleared,
        what was taken, what its blocks hold and what stands in it, how its
        strokes stood where it holds a piston, the proof and the verdict
        files read for it, what the newest game's own chunk fixer does with
        its block entities in each chunk at another DataVersion than the
        verdicts' game, the checks made, and what was not judged, which is
        never nothing."""
        low, high = self.box
        frame = self.frame
        hand = " mirrored" if frame.mirrored else ""
        lines = [f"machine {self.name!r} at {low}..{high}, facing "
                 f"{frame.facing}{hand}: {self.written} written, "
                 f"{self.already} already standing, {self.cleared} cleared"]
        if self.removed:
            taken = ", ".join(f"{count} {name}" for name, count
                              in sorted(self.removed.items()))
            lines.append(f"taken out of its way: {taken}")
        else:
            lines.append("taken out of its way: nothing")
        circuit = self.circuit
        if circuit.block_entities or circuit.occupants:
            lines.append(f"block entities written: {self.block_entities}; "
                         f"entities written: {self.entities} "
                         f"({self.entities_already} already standing)")
        if any(_PISTON in classes_of(state.name)
               for state in circuit.world_cells().values()) and (
                   self.strokes or not circuit.flights):
            said = ", ".join(f"{name} {_POSE_WORDS.get(pose, pose)}"
                             for name, pose in self.strokes)
            lines.append(f"strokes: {said or 'none declared'}")
        if circuit.flights and self.flights:
            pose, k = self.flights
            out = _count(k, "block", "blocks")
            if self.flights == _REARMED:
                lines.append("flights: rearmed -- found home again with its "
                             "charge spent, and laid again at rest, its "
                             "levers off and its charge hung")
            else:
                lines.append("flights: at rest" if k == 0 else
                             f"flights: the engine stands {out} out along "
                             f"{pose!r}, left as it stands")
        lines += [_CART_WORDS[how].format(stop=stop)
                  for stop, how in self.carts]
        lines += [f"holding: the {name} at {cell} holds "
                  f"{_count(count, 'item', 'items')}"
                  for cell, name, count in self.holding]
        if self.blast is not None:
            low, high = self.blast
            bottom, top = low[1] + _BLAST_REACH, high[1] - _BLAST_REACH
            where = (f"at y={bottom}" if bottom == top else
                     f"between y={bottom} and y={top}")
            lines.append(f"blast (S, a static rule, never run): its charge "
                         f"bursts {where}, {FUSE_FALL} under it at most; "
                         f"the box {_BLAST_REACH} round it is {low}..{high}")
        if self.kept:
            blocks = _count(self.kept, "machine block", "machine blocks")
            lines.append(f"kept as they stood: {blocks} holding other "
                         f"contents than its rule's (overwrite=True writes "
                         f"the rule's)")
        if self.unread:
            blocks = _count(self.unread, "machine block", "machine blocks")
            lines.append(f"kept as they stood: {blocks} holding a block "
                         f"entity this library does not read at its chunk's "
                         f"DataVersion, so what it holds is not known")
        if self.grown:
            cells = _count(self.grown, "cell", "cells")
            lines.append(f"grown, left as they stand: {cells} holding what "
                         f"its rule lets grow there")
        if self.livestock:
            kept = (_count(self.livestock, "mob", "mobs")
                    if _keeps_mobs(self.circuit)
                    else _count(self.livestock, "animal", "animals"))
            lines.append(f"livestock, left as they stand: {kept} in its "
                         f"pens")
        if self.caught or self.leavings:
            said = []
            if self.caught:
                said.append((_count(self.caught, "mob", "mobs")
                             if self.circuit.quarry
                             else _count(self.caught, "monster", "monsters"))
                            + " in its catches")
            if self.leavings:
                said.append(_count(self.leavings, "leaving", "leavings")
                            + " -- items, arrows, orbs or bats -- in its "
                              "claim")
            lines.append(f"at work, left as they stand: {_listed(said)}")
        lines.append(f"proof: {self.proof}")
        if self._verdict_files:
            lines.append(f"verdicts: the shipped table and "
                         f"{_listed(self._verdict_files)}")
        lines += [_carried_words(*entry) for entry in self._carried]
        lines.append(f"checks made: {', '.join(self._checks)}")
        lines.append(_PLAY)
        lines.append(f"not judged by the static checks "
                     f"({len(self.unjudged)}):")
        lines += [f"  {entry}" for entry in self.unjudged]
        return "\n".join(lines)


class MachineMixin:
    """:meth:`machine` and what ``finish()`` asks of the machines a session
    wrote (:meth:`_machine_faults`, :meth:`_machines_checked_again`): a base
    of :class:`~heaton_voxel.craft.build.Builder`."""

    def machine(self, placed, *, doorstep=None, walk: bool = True,
                dig: bool = False, overwrite: bool = False, spill=(),
                name: str | None = None, proof: str = "model",
                allow_destruction: bool = False) -> MachineResult:
        """Write the placed circuit ``placed`` at rest, every check over the
        whole of it first, or refuse it and write nothing.

        ``placed`` is a :class:`~.circuit.Circuit` placed in the world -- a
        rule's ``.at(x, y, z)``, or ``circuit.turned(Frame(...))``, whose
        frame's origin is the floor block under the circuit's ``(0, 0,
        0)``. Its every cell is written as the circuit settled it, each
        block that keeps a block entity with the contents its part declares
        (``world_block_entities()``), each item frame and minecart it holds
        standing or hanging in its cell (``world_entities()``), its volume
        kept empty, and nothing else touched.

        **The checks**, in the order they are made. Every refusal before the
        write names every fault of its check, and leaves the save, the
        journal, the claims, the records, the reservations and :attr:`rng`
        as they were:

        0. a session whose worksite was restored: a plain ``NBTError``;
        1. the arguments, before anything is read -- ``placed`` not a
           placed Circuit; a flag not a bool; a ``doorstep`` not three whole
           numbers, or missing while the circuit has a control worked by
           hand and ``walk`` is on; ``spill`` not world cells; ``proof`` not
           one of the five levels; ``name`` not a non-empty string, or one
           a pad or a reservation already has; and a shelled circuit
           (``Circuit.shelled()``, the bench's form of a rule holding a
           charge), whatever the proof -- each an ``NBTError``;
        2. what nothing here writes yet, read off the circuit and the
           generated facts: a rail on no track (a track's rails, the run a
           cart of the machine stands on, are written), a piston's arm or a
           moving piston (no
           part writes either: a machine is written at rest, its pistons
           retracted), a machine that needs something of where it stands
           but the sky and the fall check 5 judges -- one
           :class:`~heaton_voxel.craft.errors.Refused` naming each; a
           machine that destroys what it reaches, an ``NBTError`` without
           ``allow_destruction=True`` and refused from a Builder no
           worksite made, since only a worksite's ``restore()`` takes it
           back; and lava or flowing water among its cells, an
           ``NBTError`` -- but a stream part's flow standing as the
           captured table (:mod:`.captured`), looked up again, gives it for
           the part's unit and cell, which is written, and a lava source a
           ``Part.lava`` lays, walled in by the circuit's own cells on its
           four sides and under it (:func:`~.ecology.unwalled`), whose
           ``("box", cell)`` need check 11 judges;
        3. the proof (:func:`~.proof.proof_of`): the layout looked up by
           its digest, turn, hand and site in the verdict table -- the
           shipped one, with any verdict file the Builder was handed merged
           in (``Builder.verdicts``) -- against ``level.dat``, and a tiled
           layout by its tiling digests, turned and as placed, its count of
           units and what each holds of its item class, in
           ``proven.TILINGS``. Every one of those is asked of the layout
           the game ran (:func:`~.proof.proof_subject`): the circuit
           itself, or, for one a flight of which spends a charge, its
           obsidian shell placed by the same frame, asked with ``shell=``
           -- so the site's hash class and seam are the shell's box, and
           only the chunks it is asked of (check 7) are the machine's own.
           A layout the
           game failed is refused whatever ``proof=`` says; one below
           ``proof=`` is refused, saying why and how to earn it;
        4. a world that runs other rules than the game's test server ran
           its verdicts by, every fault in one refusal: one that enables
           the redstone_experiments pack, whose wire the test server does
           not run; and, for a machine standing a minecart, one that
           enables the minecart_improvements experiment, under which a cart
           moves by other rules (``AbstractMinecart.
           useExperimentalMovement``) -- the server's flags have it off
           (``proven.DISABLED``); and, for a circuit holding a charge, the
           world's ``tnt_explodes`` game rule off, read from
           ``data/minecraft/game_rules.dat`` with the lower tier's NBT
           reader (:func:`_tnt_rule`), since ``TntBlock.prime`` reads it
           first and nothing then primes the charge -- the file or the key
           absent, the game's default, on, is taken and named in
           ``MachineResult.unjudged``, and a file that does not read is
           refused, naming the cause; and, from the same file
           (:func:`_herd_rules`), for a circuit penning cows the world's
           ``max_entity_cramming``, stored as an int, refused at 0 or
           below, under which no mob is crammed, and for one laying turf
           its ``mob_griefing``, stored as a byte, refused off, under which
           a sheep's bite never turns its turf to dirt -- each absent
           taken as the game's default (24, on), each read named in
           ``MachineResult.unjudged``, and a file or a rule that does not
           read refused, naming the cause; and (:func:`_spawn_rules`), for
           a circuit that needs a spawner (``placed.world_spawners()``) the
           world's ``spawner_blocks_work``, for one that catches monsters
           (``placed.world_catches()``) and needs none its ``spawn_mobs``
           and ``spawn_monsters``, and for either its ``mob_drops``, each
           refused off, and ``max_entity_cramming``, which is said and
           never refused -- absent, unreadable and named the same way --
           and the difficulty ``level.dat`` has, named too, refused
           peaceful, and refused where ``level.dat`` holds none or one that
           does not read, no default taken for it; and, in the same way,
           for a circuit whose villagers summon golems
           (``placed.world_summons()``) ``mob_drops`` and the difficulty,
           and for one holding a portal (``Part.portal``) ``spawn_mobs``,
           ``spawn_monsters``, ``mob_drops`` and ``mob_griefing``, each
           refused off, ``max_entity_cramming``, said, the difficulty, and
           ``random_tick_speed``, an int refused at 0 and otherwise said
           with the piglins it gives by arithmetic -- a circuit that names
           what its catches hold (``placed.quarry``) and makes it asking
           nothing of what the dark brings (:func:`_dark_caught`);
        5. every state one the game has, every chunk it reaches -- an
           entity's cell among them -- generated and finished, every height
           inside the world, as ``_commit`` refuses them; the overworld,
           for a circuit whose villagers summon golems and for one holding a
           portal, neither of which works in any other dimension
           (:func:`_dimension_faults`); then, the chunks read, the zone
           round each cell a villager stands in to summon a golem
           (``("golems", cell)``, :func:`_golem_faults`): every floor the
           game's rule finds one over the world with the plan laid one of
           ``placed.world_summons()``, any other a fault naming it whatever
           the proof, and so is a cell that cannot be read, and a world that
           leaves it none of those; one that takes some is named in
           ``unjudged`` with what stands over each; the sky over
           each daylight detector
           (``placed.world_needs()``, :func:`_sky_faults`): the machine
           standing in the overworld -- any other dimension refused as not
           judged -- and every cell over the detector to the world's top
           empty with the plan laid, its own blocks among them, one fault a
           detector naming the first block over it, stricter than the
           game, which lets sky light through glass; the light each
           farmland crop asks (``("light", cell)``, :func:`_light_faults`),
           by the same column scan, in the crop's own words, with no
           not-judged line and no clock made of it; the spawner that must
           already stand in each cell the circuit names
           (``("spawner", cell)``, :func:`~.standing._spawner_faults`), read
           off the world and left byte for byte as it stands -- none there,
           one whose mob cannot be said and one of a kind the circuit does
           not name each a fault, whatever ``overwrite=`` says, and
           ``MachineResult.unjudged`` saying what was read; and the fall under
           each charge a flight spends (``("fall", cell)`` among
           ``placed.world_needs()``, :func:`_fall_faults`), rule S: in the
           nine columns round the cell the 9 cells under its level empty
           with the plan laid, air as the game loads it -- water, a ledge
           or a leaf refused, one fault a fall naming the first cell that
           is not, and ``MachineResult.unjudged`` saying S is a static
           rule, never run; then the blast (:func:`_burst_points`): each
           of the nine columns followed down to its first block, or
           :data:`FUSE_FALL` under the charge where that is deeper or the
           column runs out of the world -- and where that block has no
           collision, water or a torch, on through it to the first that
           has, both bursts in the box -- a cell that cannot be read on the
           way a fault, and ``MachineResult.blast`` the box 8 round the
           highest and the lowest burst, refused (:func:`_blast_faults`)
           where it reaches a region file the worksite's snapshot does not
           hold, meets a protected zone of it, or meets another
           worksite's box (``list_worksites``); and what primes a charge but a signal, which
           the rest rule a TNT is judged by never reads
           (``redstone.CHARGE_RESTS``): for every cell a charge stands in,
           at rest and in every pose of every flight
           (:func:`_charge_cells`), no fire within the reach its tick
           burns or lights a cell beside it from, and no lava within the
           reach its random tick lights one from, with the plan laid
           (:func:`_burn_faults`) -- one fault a charge naming the first
           such cell, or the first that cannot be read, and
           ``MachineResult.unjudged`` naming what else primes one; and,
           where a flight carries a charge, the writer's own source check
           over its corridor (:func:`_corridor_faults`): no signal source
           of the world's, and no cell that cannot be read, within two
           blocks of a block of its engine or the cell over a piston of it
           in any pose of a flight, with the plan laid -- one fault a cell;
        6. versions, every fault in one refusal, in this order: every chunk
           its cells, its volume and its entities stand in, written or not,
           and every entity chunk it writes an entity in, no newer than
           ``level.dat`` -- the lower tier refuses such a paste only when
           its turn comes, after the pastes before it have landed; every
           block entity it writes stored in a chunk at a DataVersion its
           contents were read from the game at
           (``contents_facts.PROBED_VERSIONS``), since nothing here renders
           one for any other; every entity it writes stored in an entity
           chunk -- the one there, or the new one its paste makes at
           ``level.dat``'s DataVersion -- at a DataVersion an entity was
           read from the game's test server at
           (``contents_facts.ENTITY_VERSIONS``), one that records none
           named as such, and entity storage that cannot be read raising
           its ``NBTError``; and every item a block entity or an entity it
           writes holds one the game of that chunk's DataVersion has
           (``Contents.missing``, ``Occupant.missing``). A block entity
           left as it stands, and an entity of the rule's standing already,
           is not written, so the last three clauses do not ask of it, and
           the first asks only of the chunk it stands in;
        7. the proof again, with the DataVersion of each chunk it stands in;
        8. no cell of its claim claimed already: by a flight, an approach,
           or an earlier machine of the session, named;
        9. what stands in its cells. First each declared stroke, by the pose
           it stands in (:func:`~.standing.stroke_poses`): one found moving
           -- a moving piston in its cells -- is refused, since nothing here
           settles a stroke; one found out, its arm out and its blocks
           moved, is left as it stands, every cell of it counted already,
           the cell it keeps clear holding the moved block among them, and
           ``MachineResult.strokes`` says so, the rest check at 12 then
           judging the world's own fixed point (a piston out with its lever
           on stands; one out with nothing powering it would come back).
           A flying machine's engine is read the same way, by the whole
           pose it stands in over its claim (:func:`~.standing.
           flight_poses`): found whole in a pose of a flight -- a lever
           left on and a lamp left lit are the pose still -- every cell its
           rule lays at rest and every cell of its volume the pose fills is
           left as it stands and counted already, and
           ``MachineResult.flights`` says where -- but found home again
           with its charge spent (the ``spent:`` pose, which a sortie
           leaves with both dock levers thrown, read as the pose still), it
           is laid again at rest, every cell of its rule, its levers off
           and its charge hung, and ``MachineResult.flights`` says
           ``rearmed``, since that is the layout the game ran; found
           moving, or in no
           pose with a block of its engine in a cell its rule leaves empty
           at rest, it is refused, naming the first such cell, or the
           first cell failing the pose of a flight its engine stands whole
           in -- a stranger in its corridor. In no pose
           with none of its engine out of place -- a site it has never
           stood on -- it is written at rest, cell by cell.
           Then each cell its rule lets grow (``placed.world_grows()``,
           from the circuit as handed: no growth travels in a schematic)
           holding what grows there -- a cane over its first, a fruit in a
           stem's sweep, an attached stem in its stem's cell, a tree's log
           in its sapling's -- is left as
           it stands, a void in the paste, and counted grown
           (``MachineResult.grown``), asked before ``dig=`` and
           ``overwrite=`` are, which would take the harvest.
           Then each cell: each holds its block already, which is
           left as it stands (a running machine's lamp stays lit), or air;
           ``dig=True`` takes what an earthwork writer takes -- natural
           ground, cover, a tree, an ore -- and ``overwrite=True`` anything
           but water or lava, which no machine is written into. A block
           that keeps a block entity, standing already, is left where its
           block entity holds the rule's contents (``Contents.read`` at its
           chunk's DataVersion); kept and counted where it holds other
           contents, or what this library does not read at that
           DataVersion -- the two counted apart -- the rule's written over
           either with ``overwrite=True``, where check 6 lets it; and
           written, block and block entity, where none is stored or one of
           another type. A cell an item frame or a minecart of it hangs or
           stands in holds no block once it is written: air there is left,
           and what ``dig=`` or ``overwrite=`` takes is written air. Its
           entities, read once over its claim, each in the cell its
           ``Pos`` falls in: one of the rule's id standing in its cell as
           the rule stands it -- an item frame facing its way, hung there by
           its ``block_pos`` -- is left whatever it holds, and where none
           stands the rule's is written; any other entity in a cell of its
           claim -- an item, a mob, a cart of nobody's, a frame hung
           otherwise -- is refused, since nothing here removes an entity.
           A cart on a track is read off the whole track, by the cell its
           ``Pos`` falls in and never where in it: one of its id at rest --
           ``Motion`` zero, no passenger -- in either stop is the cart,
           left as it stands, none written, and ``MachineResult.carts``
           says which stop; one anywhere else on the track, moving or
           carrying a passenger is refused as mid-trip, and two or more on
           one track are refused; none, and the cart is written at its
           rule's stop. A villager in its stall is left whatever its
           profession -- by its entity id alone, so a baby (``Age`` below
           0) is left as the stall's villager too -- an empty stall given
           its villager, two or more villagers there refused as a stall
           holding one, and anything else standing there refused by
           name. An animal standing in a pen (``placed.world_pens()``) of
           the kind it holds, the owner's stock, is left where it stands
           and counted (``MachineResult.livestock``); for a circuit that
           catches monsters and no other, a monster in a catch, or one of
           the kinds ``placed.quarry`` names in its place, is left and
           counted (``MachineResult.caught``), and so is a loose item, an
           arrow, an orb of experience or a bat in any cell of the claim
           that stands already as the rule has it
           (``MachineResult.leavings``) -- one in a cell about to be written
           or cleared refused as every other entity is; a turf's cell
           (``Part.turf``) found dirt, the turf a sheep has bitten, is at
           rest and laid again as grass, without ``dig=``; and a bin's cart
           (``placed.world_bins()``) found at rest is left whatever it
           holds, as every track's cart is. And what would make the game
           drop an item frame of it (``ItemFrame.survives``) is refused: a
           fence, a wall or a shut gate under the frame, the world's or the
           machine's own, whose collision rises into the frame's cell and
           meets it as it stands, or once the next block update beside it
           joins it to what stands there with the plan laid; a painting or
           a frame of the world's hung beside the claim, facing the frame's
           way, whose box reaches the frame's -- a painting's as far as the
           largest the game allows, since its variant's size is not read --
           the game dropping whichever of the two fails first for meeting
           the other
           (``HangingEntity.canCoexist``); and the world border, where the
           frame lies within a block past its walls, which is where the
           game asks an entity of the border's collision, or where a border
           moving once the world loads would pass so
           (``HangingEntity.hasLevelCollision``) -- a border holding a
           figure that is no number, or a center the game's own reading
           refuses (past 29,999,984 either way, or infinite:
           ``WorldBorder.Settings.CODEC``), raising an ``NBTError``;
        10. what the plan would leave that the game will not keep
            (``_audit_plan``);
        11. water the plan would let out (``_contain_plan``), but into the
            cells ``spill=`` names and the volume kept for a flow; and,
            only where the circuit holds a stream or a bubble column, its
            water as the game leaves it at its next update
            (``survey.settled`` over the whole plan, its volume emptied):
            a flow off the level its neighbors give it, a source over soul
            sand or a magma block, a column off its floor, and water whose
            neighborhood cannot be read, one refusal naming each by cell
            and what it becomes. A stream's water run into a cell of the
            machine is check 9's, as any block standing there is. And, only
            where the circuit holds lava (``Part.lava``), the box round each
            source over the whole plan laid, its volume emptied
            (:func:`~.ecology.lava_faults`): every side of it and the cell
            under it closed to lava, no water over, beside or under it, and
            nothing lava lights within its reach, three across and three up
            -- one refusal naming each fault, whatever the proof;
        12. its signals (``standing.signal_check``), each block entity and
            each entity it writes laid as it will be stored: the
            surroundings rule -- two blocks clear of every signal source
            and reader it does not own, and clear of what its play would
            power past a conductor, set off by the sound of a control,
            melt, wake or drop, and of every container and entity of the
            world's its items would reach -- then its rest, every cell of
            the model's families and the
            containers it judges as its next update leaves it, and its
            declared nets, each signal net's sinks reached from its levers
            and each items net's by the hoppers' routes. A cell or a net
            the model cannot judge is named in the result, and is a fault
            unless the game has run the layout (``run``, ``equivalent`` or
            ``tiled``). One refusal names every fault of the check,
            the surroundings first;
        13. motion (:func:`~.standing.motion_check`), over the world with
            the plan laid: each piston's extension and return replayed by
            the motion model from the rule's rest, a stroke found out judged
            from its rest -- a travel the game does not make, one that
            breaks a block, pushes into a cell the machine does not claim
            or moves a block of the world's, and for a declared stroke a
            push set or a pose out or back other than it declares, each a
            fault; and what the model cannot judge -- a piston that declares
            no stroke, two whose cells meet, a travel it cannot follow --
            named in the result, a fault unless the game has run the layout
            (``run``, ``equivalent`` or ``tiled``), as check 12's are. A
            flying machine is judged by its flights instead, each chain
            from rest by ``motion.flight`` -- torn, stopped short, never
            stopped, stopped by a block of the world's, a block pushed that
            it does not carry, a pop, a cell swept outside its claim, a
            cycle that leaves its claim off its declared pose, and a chain
            out and back that does not end at rest, each a fault whatever
            the proof -- and names, as not judged whatever the proof and so
            a fault below ``run``, ``equivalent`` or ``tiled``, what starts
            each travel, each chunk border its flight crosses and entities
            and a rider. Where a flight carries a charge, the motion
            model must prime exactly the charges each flight spends, where
            it spends them, in its last cycle (:func:`_primed_faults`), and
            ``motion.flight_signals`` must find nothing at any pose of it
            (:func:`_flight_signal_faults`) -- its finding nothing never
            taken as proof alone: a flight none of whose travels moves is
            a fault, and the corridor check at 5 is asked beside it -- each
            a fault whatever the proof. One refusal names every fault;
        14. the walk from ``doorstep`` to the cell a player stands on to
            work each control it is worked by hand, and back, with the plan
            laid (``walk=False`` skips it, and says so); a hand port nobody
            walks to (``Port.walked`` false, which has no stand) is left out
            of the walk and of its box and named in the result whatever the
            proof, and ``doorstep`` is asked for only where a hand port is
            walked to;
        15. the write: one paste a chunk at that chunk's DataVersion, its
            box tight to the cells it writes and a structure void in every
            other cell, so nothing else in the box is touched, each block
            entity it writes in that version's form; then one paste an
            entity chunk, in chunk order, a structure void in the cell of
            its first entity carrying each entity it writes there in that
            entity chunk's form, each holding a placeholder ``UUID`` that
            the paste replaces with a fresh one; all written by one
            ``_commit`` -- whose last check, a worksite's guard, may still
            refuse it whole.

        Then, written: the record kept and the claim taken under the
        machine's name, every cell, every block entity and entity it wrote
        and its signals read back -- a cell that does not stand as planned
        there is a fault in this writer, never a judgment of the machine --
        its motion check, over the world as written, among what is read
        back, and its signals check 12's own where everything it wrote
        reads back as planned, since the world with the plan laid is then
        the world as written (:meth:`_machine_faults`' ``signals``) --
        so it raises an ``NBTError`` saying not to save, and ``finish()``
        lists the same faults -- and, with ``name``, a reservation over its
        columns, which :meth:`road`, :meth:`railway` and :meth:`approach`
        keep out of. No other writer reads a machine's claim yet:
        ``finish()`` checks every machine the session wrote again, and
        lists what a later write did to one.

        ``doorstep`` is ``(x, y, z)``, the block a player stands on to come
        to the controls. ``spill`` is world cells the machine's own water
        may run into, and water or lava beside it may run into when play
        updates it; the volume it keeps for a flow is excused the same
        way, at check 11, at 12, and whenever ``finish()`` checks it
        again. ``proof`` is the least proof level accepted, one of
        ``PROOF_LEVELS``: the default, ``"model"``, accepts anything but
        ``"static"``, which says nothing has run the layout and must be
        asked for. Returns a :class:`MachineResult`; draws nothing from
        :attr:`rng`.
        """
        self._alive()
        # 1. The arguments, before anything is read.
        if not isinstance(placed, Circuit):
            raise NBTError(f"machine takes a placed Circuit -- a rule's "
                           f".at(x, y, z) or circuit.turned(Frame(...)) gives "
                           f"one, not {type(placed).__name__}")
        if name is not None and (not isinstance(name, str) or not name):
            raise NBTError(f"a machine's name= is a non-empty string, or None "
                           f"for the circuit's own, not {name!r}")
        label = name or placed.name
        what = f"machine {label!r}"
        if placed.shell:
            # The bench's form of a rule holding a charge (Circuit.shelled):
            # what the game runs, never what stands in a world, whatever
            # the proof -- so no shell is ever shelled twice.
            raise NBTError(f"{what} is shelled: Circuit.shelled() is the "
                           f"bench's form of a rule holding a charge, in a "
                           f"hollow box of obsidian, which the game runs and "
                           f"no Builder writes -- write the rule's own "
                           f"circuit")
        if placed.frame is None:
            raise NBTError(f"{what} is not placed: put it on a floor with "
                           f".at(x, y, z) or .turned(Frame((x, y, z), "
                           f"facing)), y the floor block under its (0, 0, 0)")
        for flag, value in (("walk", walk), ("dig", dig),
                            ("overwrite", overwrite),
                            ("allow_destruction", allow_destruction)):
            _flag(value, flag)
        if doorstep is not None:
            doorstep = _cell(doorstep, "the doorstep")
        spill = frozenset(_spill(spill, "spill="))
        if not isinstance(proof, str) or proof not in PROOF_LEVELS:
            raise NBTError(f"proof= is the least proof level a machine is "
                           f"written at, one of {', '.join(PROOF_LEVELS)} -- "
                           f"strongest first -- not {proof!r}")
        if name is not None and (name in self._pads or name in self._reserved):
            kind = "pad" if name in self._pads else "reservation"
            raise NBTError(f"{name!r} is already a {kind}; give the machine a "
                           f"name of its own")
        # A hand port nobody walks to (``walked=False``) has no stand: the
        # walk leaves it out, and the result names it (check 14).
        ports = [port for port in placed.world_ports().values()
                 if port.kind == HAND]
        hands = [port for port in ports if port.walked]
        unwalked = [port for port in ports if not port.walked]
        if walk and hands and doorstep is None:
            controls = (f"{len(hands)} controls" if len(hands) > 1
                        else "a control")
            raise NBTError(
                f"{what} has {controls} a player uses by hand (port "
                f"{hands[0].name!r}, stood at {hands[0].stand}): name the "
                f"doorstep= a player comes from -- the block their feet are "
                f"on -- or pass walk=False")
        checks = ["arguments"]

        # 2. What nothing here writes yet.
        cells = placed.world_cells()
        volume = placed.world_volume()
        expects = placed.world_expects()
        contents = placed.world_block_entities()
        occupants = placed.world_entities()
        self._deferred(placed, cells, what, allow_destruction)
        checks.append("what it holds")

        # 3. The proof from the layout, against level.dat. Its subject is
        # the layout the game ran (proof.proof_subject): the circuit itself,
        # or, where a flight of it spends a charge, its obsidian shell
        # placed by the same frame -- every argument taken from the
        # subject, so the site's class and seam are the shell's box, and
        # only the chunks it is asked of are the machine's own.
        subject, shelled = proof_subject(placed)
        low, high = subject.box(volume=False)
        size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
        world_version = self._world_version()
        frame = placed.frame
        table = self._verdicts

        # A tiled layout's three, together or none: proof_of refuses one
        # or two of them given alone.
        tiling = {}
        if subject.tiles is not None:
            tiling = dict(tiling=subject.tiling_digest(),
                          placed_tiling=subject.placed_tiling_digest(),
                          tiles=(subject.tiles.count,
                                 unit_fillings(subject)))

        def looked_up(chunk_versions=None):
            return proof_of(subject.layout_digest(), facing=frame.facing,
                            mirrored=frame.mirrored,
                            placed=subject.placed_digest(), reference=low,
                            size=size, world_version=world_version,
                            chunk_versions=chunk_versions, verdicts=table,
                            class_digest=subject.class_digest(),
                            placed_class=subject.placed_class_digest(),
                            shell=shelled, **tiling)

        found = looked_up()
        self._proof_refused(found, proof, what, table)
        checks.append("proof")

        # 4. The world runs by the rules the verdicts were given under.
        flags = read_flags(self.save)
        features = []
        if flags.experimental:
            features.append("the world enables the redstone_experiments "
                            "pack, whose wire the game's test server does "
                            "not run and nothing here models")
        if (_CART_EXPERIMENT in flags.experiments
                and any(occupant.kind in _CARTS
                        for occupant in occupants.values())):
            features.append(_CART_RULES)
        # A charge: the world's tnt_explodes, which TntBlock.prime reads
        # first -- off, nothing primes it and the engine carries it home.
        ruled = []
        if any("TntBlock" in classes_of(state.name)
               for state in cells.values()):
            try:
                tnt_on, said = _tnt_rule(self.save.path)
            except NBTError as exc:
                raise Refused(f"{what} cannot be written: {exc}. Nothing was "
                              f"written", faults=[str(exc)]) from exc
            if tnt_on is False:
                features.append(
                    f"the world's {_TNT_EXPLODES} is off, so nothing primes "
                    f"the charge it holds: TntBlock.prime reads it first "
                    f"(javap 26.4), and its engine would carry the charge "
                    f"to its far dock and home -- its twin's behavior, not "
                    f"its rule's")
            elif said is not None:
                ruled.append(said)
        # A herd: the world's max_entity_cramming for a pen of cows, and its
        # mob_griefing for turf a sheep bites (group 14's facts 8 and 9).
        cows = _COW in placed.pens.values()
        turfed = any(part.kind == "turf" for part in placed.parts)
        if cows or turfed:
            try:
                refusals, said = _herd_rules(self.save.path, cramming=cows,
                                             griefing=turfed)
            except NBTError as exc:
                raise Refused(f"{what} cannot be written: {exc}. Nothing was "
                              f"written", faults=[str(exc)]) from exc
            features += refusals
            ruled += said
        # A mob farm: whether what it works by comes at all, and leaves
        # anything (group 16's facts 1, 5 and 7, and group 17's 7 to 9).
        spawning = placed.world_spawners()
        try:
            refusals, said = _spawn_rules(self.save, spawners=bool(spawning),
                                          catches=_dark_caught(placed),
                                          summons=bool(placed.summons),
                                          portal=_portal_cells(placed))
        except NBTError as exc:
            raise Refused(f"{what} cannot be written: {exc}. Nothing was "
                          f"written", faults=[str(exc)]) from exc
        features += refusals
        ruled += said
        if features:
            raise Refused(f"{what} cannot be written: {_first(features)}. "
                          f"Nothing was written", faults=features)
        checks.append("world features")

        # 5. States, chunks and heights: an entity's cell, where no block
        # is written, as much as any.
        ops = [("set", cell, cells[cell]) for cell in sorted(cells, key=_yzx)]
        ops += [("set", cell, _AIR) for cell in sorted(volume, key=_yzx)]
        self._vet_plan(ops, what=what)
        reached = sorted(set(expects) | set(occupants), key=_yzx)
        if reached:
            self._reach([("set", cell, None) for cell in reached], what=what)
        # The dimension its villagers or its portal work in, the overworld.
        faults = _dimension_faults(
            placed, self.save.dimension(self.dimension).name)
        if faults:
            raise Refused(f"{what} cannot be written where it stands: "
                          f"{_first(faults)}. Nothing was written",
                          faults=faults)
        # Every floor a villager of it may summon a golem onto, its own and
        # the world's, with the plan laid.
        summoning = any(_golem_need(need) for need in placed.world_needs())
        lost_floors: list = []
        if summoning:
            faults, lost_floors = _golem_faults(
                PlanView.over(self.save, overlay={
                    **{cell: _AIR for cell in volume}, **cells},
                    dimension=self.dimension), placed)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # The sky over each daylight detector, with the chunks read and the
        # plan laid: its own cells, and air in the volume it keeps clear.
        sky = tuple(need for need in placed.world_needs() if _sky_need(need))
        if sky:
            laid = {**{cell: _AIR for cell in volume}, **cells}
            dim_name = self.save.dimension(self.dimension).name
            faults = _sky_faults(
                PlanView.over(self.save, overlay=laid,
                              dimension=self.dimension), sky, dim_name)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # The light each farmland crop asks, by open sky over it, read as
        # the sky over a detector is: no not-judged line and no clock.
        lit = tuple(need for need in placed.world_needs()
                    if _light_need(need))
        if lit:
            laid = {**{cell: _AIR for cell in volume}, **cells}
            dim_name = self.save.dimension(self.dimension).name
            faults = _light_faults(
                PlanView.over(self.save, overlay=laid,
                              dimension=self.dimension), lit, dim_name)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # The spawner that must already stand in each cell its rule names:
        # the world's, read off the world alone and written by nothing here.
        if spawning:
            faults = _spawner_faults(placed, self.save, self.dimension)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # The fall under each charge a flight spends, rule S, with the plan
        # laid as the sky is read.
        falls = tuple(need for need in placed.world_needs()
                      if _fall_need(need))
        if falls:
            laid = {**{cell: _AIR for cell in volume}, **cells}
            fallen = PlanView.over(self.save, overlay=laid,
                                   dimension=self.dimension)
            faults = _fall_faults(fallen, falls)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # The blast, said and bounded (rule S): each of the nine columns
        # round each fall followed down to its first block, or FUSE_FALL
        # under the charge, and the box 8 round the bursts kept inside the
        # worksite's snapshot, out of its zones and out of every other
        # worksite's box.
        blast = None
        if falls:
            points, faults = _burst_points(fallen, falls)
            blast = _blast_box(points) if not faults else None
            guard = self.guard
            if blast is not None and guard is not None:
                # The files the guard's own snapshot holds, as its own write
                # admission reads them, and every other worksite of the
                # world by its directory, never its name: a worksite opened
                # with directory= elsewhere is listed nowhere, and a
                # namesake under <world>/worksites is somebody else's.
                guard.live()
                world = guard.site.world
                region_dir = os.path.relpath(
                    self.save.dimension(self.dimension).region_dir,
                    world).replace(os.sep, "/")
                faults = _blast_faults(
                    blast, site=guard.name, region_dir=region_dir,
                    paths=tuple(guard.site._manifest.get("files") or ()),
                    zones=guard.zones_meeting(*blast),
                    others=_other_worksites(world, guard.site.directory),
                    dimension=guard.dimension)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # What primes a charge but a signal -- fire and lava within their
        # reach of a cell beside it, at rest and in every pose of a flight
        # -- with the plan laid as the fall is read: the rest rule a TNT is
        # judged by reads a signal alone (redstone.CHARGE_RESTS).
        charges = _charge_cells(placed)
        if charges:
            laid = {**{cell: _AIR for cell in volume}, **cells}
            faults = _burn_faults(
                PlanView.over(self.save, overlay=laid,
                              dimension=self.dimension), charges)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        # The writer's own source check over the corridor of a flight
        # carrying a charge, with the plan laid as the fire is read: no
        # signal source of the world's within two blocks of the engine at
        # any pose, which check 13's motion.flight_signals is never taken
        # to have proven alone.
        corridor = _charge_flown(placed) if placed.flights else False
        if corridor:
            laid = {**{cell: _AIR for cell in volume}, **cells}
            faults = _corridor_faults(
                PlanView.over(self.save, overlay=laid,
                              dimension=self.dimension), placed)
            if faults:
                raise Refused(f"{what} cannot be written where it stands: "
                              f"{_first(faults)}. Nothing was written",
                              faults=faults)
        checks.append("states, chunks and heights")
        if summoning:
            checks.append(_ZONE_CHECK)
        if sky:
            checks.append("the sky")
        if spawning:
            checks.append("the spawner")
        if falls:
            checks.append("the fall")
        if blast is not None:
            checks.append("the blast")
        if charges:
            checks.append("fire and lava")
        if corridor:
            checks.append(_CORRIDOR_CHECK)

        # 6. Versions: no chunk its cells, volume and entities stand in,
        # written or not, nor entity chunk it writes an entity in, newer
        # than level.dat; every block entity it writes in a chunk whose
        # game's contents were read and every entity in an entity chunk
        # whose game's entities were, each holding nothing that game lacks.
        # What stands in its claim is read here, once, and handed to check
        # 9: an entity of the rule's standing already is not written, so
        # its entity chunk is not asked.
        dim = self.save.dimension(self.dimension)
        versions = {chunk: dim.blocks(*chunk).data_version
                    for chunk in sorted({_chunk_of(cell) for cell
                                         in [*cells, *volume, *occupants]})}
        stood = self._stood_contents(cells, contents) if contents else {}
        view = PlanView.over(self.save, dimension=self.dimension)
        beings = _beings(view, placed)
        tracked = _track_carts(placed, beings)
        presence = _presence(occupants, beings, tracked)
        bound = {cell: occupant for cell, occupant in occupants.items()
                 if presence[cell] != "already"}
        entity_chunks = self._entity_chunks(bound, world_version)
        self._versions_refused(cells, contents, stood, versions,
                               world_version, what, overwrite=overwrite,
                               occupants=bound, entity_chunks=entity_chunks)
        checks.append("chunk versions")

        # 7. The proof again, with the chunks it stands in.
        found = looked_up(versions)
        self._proof_refused(found, proof, what, table)

        # 8. Claims.
        claim = placed.claim()
        claimed = []
        for cell in sorted(claim):
            if cell in self._machined:
                claimed.append(f"{cell} is claimed by machine "
                               f"{self._machined[cell]!r}, which this "
                               f"session wrote")
            elif cell in self._claimed:
                claimed.append(f"{cell} is claimed by {self._claimant(cell)} "
                               f"this session built")
        if claimed:
            raise Refused(f"{what} would stand where another writer of this "
                          f"session claims: {_first(claimed, 'cells')}. Move "
                          f"it. Nothing was written", faults=claimed)
        checks.append("claims")

        # 9. What stands in its cells: each declared stroke by its pose
        # first, one found moving refused and one found out left whole.
        left, flown = self._posed(placed, view, what)
        occupied = self._occupancy(cells, volume, expects, contents, stood,
                                   what, dig=dig, overwrite=overwrite,
                                   occupants=occupants, presence=presence,
                                   beings=beings, view=view, left=left,
                                   grows=placed.world_grows(),
                                   tracked=tracked,
                                   rearm=flown == _REARMED,
                                   turfs=_turfs(placed),
                                   penned=_penned_beings(placed, beings),
                                   placed=placed)
        writes = occupied.writes
        checks.append("occupancy")
        write_ops = [("set", cell, writes[cell])
                     for cell in sorted(writes, key=_yzx)]

        # The cells water may run into: spill= and the volume the machine
        # keeps for a flow -- one set, so steps 11, 12 and 16 and finish()
        # excuse the same water.
        excused = spill | {cell for cell, kind in volume.items()
                           if kind == "flow"}

        # 10. Footing and attachment, and 11. the water.
        if write_ops:
            self._audit_plan(write_ops, what=what)
            self._contain_plan(write_ops, what=what, spill=sorted(excused),
                               sealing=False, spilling="spill=")
            checks += ["footing", "water"]
        # 11, besides, only for a plan holding a stream or a bubble column:
        # its water as the game leaves it at its next update, over the
        # whole plan with its volume emptied -- written or standing already
        # -- so a rerun is held to it as the first write is.
        if any(part.kind in _SETTLED_KINDS for part in placed.parts):
            self._settled_refused({**{cell: _AIR for cell in volume},
                                   **cells}, what)
            checks.append("water at rest")
        # 11, besides, only for a plan holding lava (Part.lava): its box,
        # over the whole plan laid with its volume emptied -- closed, dry,
        # and nothing within its reach for fire to take -- whatever the
        # proof. A cell check 9 left as it stands, holding what its rule
        # lets grow there, is read as the world holds it, not as the plan's
        # air or block, since nothing is written there.
        boxes = [cell for need, cell in placed.world_needs()
                 if _box_need((need, cell))]
        if boxes:
            standing = set(occupied.grown)
            boxed = {**{cell: _AIR for cell in volume}, **cells}
            self._lava_box_refused({cell: state
                                    for cell, state in boxed.items()
                                    if cell not in standing}, boxes, what)
            checks.append(_BOX_CHECK)

        # 12. Signals over the world with the plan laid: each block entity
        # it writes as its chunk will store it, and each entity as its entity
        # chunk will.
        rendered = {cell: value.nbt(versions[_chunk_of(cell)])
                    for cell, value in occupied.contents_written.items()}
        planned = [occupant.nbt(entity_chunks[_chunk_of(cell)][0], cell=cell,
                                on_rail=_railed(cells, cell))
                   for cell, occupant
                   in sorted(occupied.occupants_written.items(),
                             key=lambda item: _yzx(item[0]))]
        check = signal_check(placed, self.save, overlay=writes or None,
                             block_entities=rendered or None,
                             entities=planned, dimension=self.dimension,
                             spill=excused)
        unjudged = self._signal_refused(check, found, what,
                                        stocked=occupied.livestock)
        checks += list(check.judged)

        # 13. Motion over the world with the plan laid, as 12 reads it.
        moves = motion_check(placed, self.save, overlay=writes or None,
                             block_entities=rendered or None,
                             entities=planned, dimension=self.dimension)
        # What a flying machine is not judged by, always said, and a fault
        # below run, equivalent or tiled as 13's own entries are.
        flying = self._flight_aspects(placed, cells)
        if flying:
            moves = moves._replace(unjudged=moves.unjudged + tuple(flying))
        # A flight carrying a charge: the charges the motion model primes
        # held to what the flights declare spent, and its signal check at
        # every pose -- neither taken as proof alone, beside the corridor
        # check at 5 -- each a fault whatever the proof.
        if corridor:
            flown_all = _charge_flights(placed, PlanView.over(
                self.save, overlay=writes or None,
                block_entities=rendered or None, entities=planned,
                dimension=self.dimension))
            if flown_all is not None:
                moves = moves._replace(faults=moves.faults + tuple(
                    _primed_faults(placed, flown_all)
                    + _flight_signal_faults(flown_all)))
        unjudged += self._motion_refused(moves, found, what)
        checks += list(moves.judged)

        # What a clock is not judged by, read with the plan laid as 12 and
        # 13 read it: where it stands against the chunk borders.
        clocked = self._clock_aspects(placed, cells, overlay=writes or None,
                                      block_entities=rendered or None,
                                      entities=planned)

        # 14. The walk, to the hand ports a player walks to; one nobody
        # walks to is named whatever the proof.
        reach = None
        if not walk:
            unjudged.append("the walk to its controls: walk=False")
        elif hands:
            reach = self._machine_walk(placed, hands, doorstep, writes, what)
            checks.append("walk")
        unjudged += [f"the walk to port {port.name!r} at {port.cell}: its "
                     f"rule gives it no stand" for port in unwalked]

        # 15. The write: its blocks a paste a chunk, then its entities a
        # paste an entity chunk, in one commit.
        pastes = []
        if writes:
            pastes += self._machine_pastes(writes, versions,
                                           occupied.contents_written, what)
        if occupied.occupants_written:
            pastes += self._entity_pastes(placed, occupied.occupants_written,
                                          entity_chunks, what)
        for paste in pastes:
            self._stamp_versions(paste, what=what)
        pasted = (self._commit([("paste", paste) for paste in pastes],
                               what=what) if pastes else [])

        # 16. Written: the record and the claim kept, then read back.
        record = _MachineRecord(
            label, placed, frozenset(occupied.written),
            frozenset(occupied.already), frozenset(occupied.cleared), found,
            excused, frozenset(occupied.contents_written),
            frozenset(occupied.occupants_written),
            frozenset(occupied.occupants_already))
        for cell in claim:
            self._machined[cell] = label
        self._machines.append(record)
        faults, _, _ = self._machine_faults(record, exact=True,
                                            signals=check)
        if faults:
            raise NBTError(
                f"{what} was written but does not stand as planned -- "
                f"{_first(faults)}. The plan and the world disagree, which is "
                f"a bug here: do not save; finish() lists the faults, and "
                f"finish(strict=True) refuses")
        checks.append("written as planned")
        if name is not None:
            xs = [cell[0] for cell in claim]
            zs = [cell[2] for cell in claim]
            self.reserve(min(xs), min(zs), max(xs), max(zs), name=name)
        unjudged.append(_ASPECT)
        if any(kind in classes_of(state.name) for state in cells.values()
               for kind in _MOVES_ITEMS):
            unjudged.append(_ITEMS_ASPECT)
        if any(_PISTON in classes_of(state.name) for state in cells.values()):
            unjudged.append(_MOTION_ASPECT)
        if occupants:
            unjudged.append(_ENTITIES_ASPECT)
        if sky:
            unjudged.append(_SKY_ASPECT)
        if falls:
            unjudged.append(_FALL_ASPECT)
        unjudged += ruled
        if charges:
            unjudged.append(_BURN_ASPECT)
        unjudged += clocked
        unjudged += _track_aspects(placed)
        unjudged += _water_aspects(placed, found)
        unjudged += _flood_aspects(placed, found)
        if boxes:
            unjudged.append(_LAVA_ASPECT)
        if placed.pens:
            unjudged.append(_KEPT_ASPECT if _keeps_mobs(placed)
                            else _PENS_ASPECT)
        unjudged += lost_floors
        if found.level not in _TRUSTED:
            if placed.summons:
                unjudged.append(_SUMMONS_ASPECT)
            if _portal_cells(placed):
                unjudged.append(_PORTAL_ASPECT)
        for cell in spawning:
            read = spawner_at(self.save, cell, dimension=self.dimension)
            unjudged.append(_SPAWNER_ASPECT.format(
                cell=cell, whose=_anothers(read.mob), range=read.range))
        if placed.quarry:
            unjudged.append(_QUARRY_ASPECT.format(kinds=_listed(
                kind.partition(":")[2].replace("_", " ")
                for kind in placed.quarry)))
        elif placed.catches:
            unjudged.append(_CATCH_ASPECT)
        return MachineResult(
            label, placed, written=len(occupied.written),
            already=len(occupied.already), cleared=len(occupied.cleared),
            removed=occupied.removed, proof=found, unjudged=unjudged,
            reach=reach, pasted=pasted,
            block_entities=len(occupied.contents_written),
            entities=len(occupied.occupants_written),
            entities_already=len(occupied.occupants_already),
            kept=len(occupied.kept), unread=len(occupied.unread),
            checks=checks, verdict_files=self._verdict_files,
            carried=_carried(contents, versions), strokes=moves.poses,
            grown=len(occupied.grown), flights=flown,
            carts=_carts_said(tracked), blast=blast,
            holding=self._holding(placed, tracked),
            livestock=occupied.livestock, caught=occupied.caught,
            leavings=occupied.leavings)

    # -- the checks -----------------------------------------------------------

    def _holding(self, placed, tracked) -> tuple:
        """:attr:`MachineResult.holding`: what each container cart on a
        track of ``placed`` holds -- the one check 9 found resting in a
        stop (``tracked``, :func:`~.standing._track_carts`), read as
        stored, or the one written, its rule's load -- then what each sink
        of the item net its load is delivered into
        (:func:`~.standing._delivery_sinks`) holds as the save now stores
        it, each left as it stands and counted, never compared. A plain
        cart, which holds nothing, is not counted."""
        said = []
        for found in tracked:
            occupant = found.occupant
            if occupant.slots is None:
                continue
            if found.pose == "none":
                said.append((found.track.cart, occupant.kind,
                             sum(stack.count for _, stack in occupant.items)))
            elif len(found.carts) == 1:
                being = found.carts[0]
                said.append((being.cell, occupant.kind,
                             _item_count(being.tag)))
        sinks = _delivery_sinks(placed)
        if sinks:
            cells = placed.world_cells()
            view = PlanView.over(self.save, dimension=self.dimension)
            for cell in sorted(sinks, key=_yzx):
                tile = view.block_entity(cell)
                said.append((cell, cells[cell].name if cell in cells
                             else "container",
                             0 if tile is None else _item_count(tile)))
        return tuple(said)

    def _deferred(self, placed, cells: dict, what: str,
                  allow_destruction: bool) -> None:
        """Refuse what nothing here writes yet (:meth:`machine`'s check 2),
        read off the circuit and the generated facts alone: a destructive
        machine without ``allow_destruction=True`` and lava or flowing
        water, each an ``NBTError`` -- but flowing water in a stream part's
        cell standing as the captured table gives it, looked up again for
        the part's unit and captured cell (:func:`_stream_unlaid`), which
        is written, and a lava source in a cell its ``("box", cell)`` need
        names, the one a ``Part.lava`` lays, walled in by the circuit's own
        cells on its four sides and under it, each one lava cannot enter
        (:func:`~.ecology.unwalled`), which is written once check 11 has
        judged its box over the plan laid (:func:`~.ecology.lava_faults`)
        -- a ``Part.lava`` the circuit leaves open, as one read off a world
        or a schematic may be, and every other lava, the world's or a plain
        block's, refused as before; then one
        :class:`~heaton_voxel.craft.errors.Refused` naming a destructive
        machine from a Builder no worksite made, a rail on no track -- the
        run of rails a cart of the machine stands on (``world_tracks()``),
        whose rails are written -- a piston's arm or a
        moving piston -- no part writes either, and a machine is written at
        rest, its pistons retracted, so this is a guard -- and what it needs
        of where it stands, but the sky over a daylight detector, the light
        a farmland crop asks, the fall under a charge a flight spends and a
        spawner that must already stand there and the floors a villager's
        golem may be put on, which check 5 judges
        (:func:`_sky_faults`, :func:`_light_faults`, :func:`_fall_faults`,
        :func:`~.standing._spawner_faults`, :func:`_golem_faults`), and the
        box round a lava source, which check 11 judges
        (:func:`~.ecology.lava_faults`). A piston is written, and its
        strokes judged at check 13. A block that keeps a block entity is
        written with it -- every one a circuit holds carries its part's
        contents (``world_block_entities()``) -- and an item frame or a
        minecart with the entity pastes (``world_entities()``)."""
        order = sorted(cells, key=_yzx)
        blasts = [(cells[cell].name, cell) for cell in order
                  if "TntBlock" in classes_of(cells[cell].name)]
        destructive = bool(blasts) or bool(placed.destructive)
        if destructive and not allow_destruction:
            named = _where(blasts) if blasts else "its rule says it does"
            raise NBTError(
                f"{what} would destroy what it reaches -- {named} -- so it "
                f"is written only with allow_destruction=True, from a "
                f"worksite's site.builder(), whose restore() can take it back")
        streams = _world_streams(placed)
        # Each lava source a Part.lava of the circuit lays, by its box need:
        # passed here and judged at check 11 (ecology.lava_faults). Any
        # other lava is refused as before.
        boxed = {cell for need, cell in placed.world_needs()
                 if _box_need((need, cell))}
        for cell in order:
            if (cell in boxed
                    and cells[cell].canonical() == _LAVA_SOURCE):
                open_sides = unwalled(cells, cell)
                if not open_sides:
                    continue
                side, near, state = open_sides[0]
                where = "under it" if side == "under" else f"its {side} side"
                held = ("holds no cell of the machine" if state is None
                        else f"holds {state}, which lava runs into")
                raise NBTError(
                    f"{what} cannot be written: {_fluid_unlaid(cells[cell])}"
                    f" -- but for a Part.lava walled in by the machine's own "
                    f"cells on its four sides and under it, and {near}, "
                    f"{where} of the lava at {cell}, {held}")
            told = streams.get(cell)
            why = (_fluid_unlaid(cells[cell]) if told is None
                   else _stream_unlaid(cells[cell], *told))
            if why is not None:
                raise NBTError(f"{what} cannot be written: {why}")
        faults = []
        if destructive and self.guard is None:
            faults.append("a destructive machine is built only from a "
                          "worksite's site.builder(), so restore() can take "
                          "it back")
        tracked = {cell for track in placed.world_tracks()
                   for cell in track.rails}
        rails = [(cells[cell].name, cell) for cell in order
                 if "BaseRailBlock" in classes_of(cells[cell].name)
                 and cell not in tracked]
        if rails:
            faults.append(f"it holds a rail -- {_where(rails)} -- and rails "
                          f"and what a cart does on them are not judged yet "
                          f"but on a track, the run of rails a cart of the "
                          f"machine stands on")
        arms = [(cells[cell].name, cell) for cell in order
                if _MOVERS[0] in classes_of(cells[cell].name)]
        if arms:
            faults.append(f"it holds a piston's arm -- {_where(arms)} -- and "
                          f"a machine is written at rest, its pistons "
                          f"retracted")
        moving = [(cells[cell].name, cell) for cell in order
                  if _MOVERS[1] in classes_of(cells[cell].name)]
        if moving:
            faults.append(f"it holds a moving piston -- {_where(moving)} -- "
                          f"a travel in progress, and a machine is written at "
                          f"rest, its pistons retracted")
        # The sky over a daylight detector (_sky_faults), the light a
        # farmland crop asks (_light_faults) and the fall under a charge a
        # flight spends (_fall_faults, rule S) are judged at check 5, with
        # the chunks read, a spawner that must stand somewhere
        # (_spawner_faults) and the floors a golem may be summoned onto
        # (_golem_faults) with them, and a lava source's box
        # (ecology.lava_faults) at check 11, over the whole plan; any other
        # need is not judged yet.
        needs = tuple(need for need in placed.needs
                      if not _sky_need(need) and not _light_need(need)
                      and not _fall_need(need) and not _box_need(need)
                      and not _spawner_need(need)
                      and not _golem_need(need))
        if needs:
            faults.append(f"it needs {', '.join(str(need) for need in needs)} "
                          f"where it stands, which nothing here judges yet")
        if faults:
            raise Refused(f"{what} cannot be written yet: {_first(faults)}. "
                          f"Nothing was written", faults=faults)

    def _settled_refused(self, laid: dict, what: str) -> None:
        """Refuse what :meth:`machine`'s check 11 finds of a plan holding a
        stream or a bubble column: every cell of its water the game would
        change at its next update (``survey.settled`` over ``laid``, the
        plan's cells with its volume emptied), one
        :class:`~heaton_voxel.craft.errors.Refused` naming each by cell and
        what the game makes of it -- a flow off the level its neighbors
        give it, a source over soul sand or a magma block, a column off its
        floor -- or that nothing can be said of it, its neighborhood not
        there to read -- and, since ``settled`` judges none of the world's
        own water, the world's water directly over a cell the plan lays as
        a bubble column, soul sand or a magma block
        (:meth:`_world_water_over`). Nothing is written."""
        found_at = []
        for found in settled(self.save, laid, dimension=self.dimension):
            if found.becomes is None:
                found_at.append((found.cell, f"{found.cell}: {found.block} "
                                             f"-- {found.reason}"))
            else:
                found_at.append((found.cell, f"{found.cell}: {found.block} "
                                             f"becomes {found.becomes} -- "
                                             f"{found.reason}"))
        found_at += self._world_water_over(laid)
        faults = [fault for _, fault in sorted(found_at)]
        if faults:
            raise Refused(f"{what} cannot be written: its water would not "
                          f"stand as laid, and water is written only as the "
                          f"game leaves it -- {_first(faults, 'cells')}. "
                          f"Nothing was written", faults=faults)

    def _lava_box_refused(self, laid: dict, boxes, what: str) -> None:
        """Refuse what :meth:`machine`'s check 11 finds of the box round
        each lava source of a plan (``boxes``, the world cells of its
        ``("box", cell)`` needs): :func:`~.ecology.lava_faults` over the
        plan ``laid`` -- its cells, its volume emptied -- over the world,
        one :class:`~heaton_voxel.craft.errors.Refused` naming each fault,
        whatever the proof, since what lava does is no signal a verdict
        reads. Nothing is written."""
        view = PlanView.over(self.save, overlay=laid,
                             dimension=self.dimension)
        faults = lava_faults(view, boxes)
        if faults:
            raise Refused(f"{what} cannot be written: its lava would not "
                          f"stay in its box -- {_first(faults)}. Nothing "
                          f"was written", faults=faults)

    def _world_water_over(self, laid: dict) -> list:
        """``[(cell, fault)]`` for the world's water the game would change
        over the plan ``laid`` (:meth:`_settled_refused`): for each cell
        the plan lays as a bubble column or a block of either bubble tag,
        the cell directly over it where the plan does not lay it, read as
        the game loads it -- a water source there the game turns into the
        column the plan's cell gives (``LiquidBlock.
        tryScheduleBubbleBlockColumn``, ``BubbleColumnBlock.
        getColumnState``; javap, 26.4), a column of the other drag into
        that column (``canSurvive``), and a cell that could not be read
        never at rest. ``survey.settled`` asks none of this: it judges the
        plan's own water alone, and says a writer laying one under standing
        water refuses it itself. Reads only."""
        view = PlanView.over(self.save, overlay=laid,
                             dimension=self.dimension)
        found = []
        for cell in sorted(laid):
            gives = _column_over(view.state(cell))
            above = (cell[0], cell[1] + 1, cell[2])
            if gives is None or above in laid:
                continue
            there = view.state(above)
            if there is None:
                found.append((above, f"{above}: nothing can be said of the "
                                     f"world's cell over the "
                                     f"{laid[cell]} the plan lays at {cell} "
                                     f"-- {view.why(above)}"))
                continue
            source = (there.name == "minecraft:water"
                      and there.properties.get("level") == "0")
            column = there.name == gives.name
            if (source or column) and there != gives:
                found.append((above, (
                    f"{above}: {there} becomes {gives} -- the world's "
                    f"{'water source' if source else 'bubble column'} over "
                    f"the {laid[cell]} the plan lays at {cell}, which the "
                    f"game turns into {gives} at its next block update "
                    f"(LiquidBlock.tryScheduleBubbleBlockColumn, "
                    f"BubbleColumnBlock.getColumnState)")))
        return found

    def _clock_aspects(self, placed, cells: dict, *, overlay=None,
                       block_entities=None, entities=()) -> list:
        """What :meth:`machine` names as not judged of a clock: one entry
        (:data:`_BORDER_ASPECT`) for each chunk border the box of its cells
        crosses (:func:`_chunk_borders`), where the machine is a clock --
        the signal model finds a loop among its cells
        (``redstone.settle(view, cells).loops``, "a clock or a latch" in
        the model's own words), read over the world with the plan laid
        (``overlay``, ``block_entities`` and ``entities``, as the signal
        check reads it), or it holds a daylight detector. None for a
        machine in one chunk, or no clock. Reads only."""
        borders = _chunk_borders(cells)
        if not borders or placed.flights:
            return []
        if not any(_sky_need(need) for need in placed.world_needs()):
            view = PlanView.over(self.save, overlay=overlay,
                                 block_entities=block_entities,
                                 entities=entities, dimension=self.dimension)
            if not settle(view, sorted(cells)).loops:
                return []
        return [_BORDER_ASPECT.format(axis=axis, at=at)
                for axis, at in borders]

    @staticmethod
    def _flight_aspects(placed, cells: dict) -> list:
        """What :meth:`machine` always names as not judged of a flying
        machine -- a circuit declaring flights -- whatever its proof, and a
        fault below ``run``, ``equivalent`` or ``tiled`` as check 13's own
        entries are: that observers start each travel and that a pulse of
        2 ticks leaves the pushed half (:data:`_FLIGHT_ASPECT`), each chunk
        border the box of its cells and its flight volume crosses
        (:data:`_FLIGHT_BORDER_ASPECT`, opened as a clock's border entry is,
        so ``examples/lamp_switch.crossings`` reads it), and entities and a
        rider (:data:`_RIDER_ASPECT`). Empty for a circuit declaring no
        flight. Reads only the circuit."""
        if not placed.flights:
            return []
        flying = [cell for cell, kind in placed.world_volume().items()
                  if kind == "flight"]
        return ([_FLIGHT_ASPECT]
                + [_FLIGHT_BORDER_ASPECT.format(axis=axis, at=at)
                   for axis, at in _chunk_borders([*cells, *flying])]
                + [_RIDER_ASPECT])

    #: Refuse a proof (:meth:`machine`'s checks 3 and 7): a layout the game
    #: failed whatever the level asked says, and one below it, each saying
    #: what to do by the proof's reason -- :func:`~.proof.refuse_proof`, the
    #: one home of those words, called as ``_proof_refused(found, level,
    #: what, table)``.
    _proof_refused = staticmethod(refuse_proof)

    def _stood_contents(self, cells: dict, contents: dict) -> dict:
        """What each block-entity cell of the machine holds already where
        its block stands as the rule lays it (``_same_standing`` with
        ``standing.played``), by :meth:`machine`'s check 9:
        ``{cell: "already" | "kept" | "unread" | "write"}`` --
        ``"already"`` where a block entity of its type is stored there
        holding the rule's contents, read by ``Contents.read`` at the
        DataVersion of the chunk it is stored in; ``"kept"`` where it holds
        other contents, read that way; ``"unread"`` where this library does
        not read what it holds at that DataVersion -- ``Contents.read``
        gives it back raw, as it does for every block entity of a chunk at
        a version no contents case was read at, or refuses it -- so whether
        it holds the rule's contents is not known; ``"write"`` where none
        is stored or one of another type, which the write replaces. A cell
        whose block does not stand is not in it. Read once, at check 6,
        which asks which block entities will be written, and handed to
        check 9, so both judge one reading."""
        view = PlanView.over(self.save, dimension=self.dimension)
        found: dict = {}
        for cell in sorted(contents, key=_yzx):
            want = cells[cell]
            if not _same_standing(self._read(cell), want, played(want.name)):
                continue
            keeps = block_entity_of(want.name)
            tile = view.block_entity(cell)
            if keeps is None or tile is None or _tile_kind(tile) != keeps[0]:
                found[cell] = "write"
                continue
            try:
                stored = Contents.read(tile, view.chunk_version(cell))
            except (NBTError, TypeError):
                stored = None
            if stored is None or stored.raw:
                found[cell] = "unread"
            else:
                found[cell] = ("already" if stored == contents[cell]
                               else "kept")
        return found

    @staticmethod
    def _versions_refused(cells: dict, contents: dict, stood: dict,
                          versions: dict, world_version, what: str, *,
                          overwrite: bool, occupants=None,
                          entity_chunks=None) -> None:
        """Refuse what :meth:`machine`'s check 6 finds, every fault in one
        :class:`~heaton_voxel.craft.errors.Refused`, in this order: each
        chunk ``versions`` holds -- every chunk the machine's cells, volume
        and entities stand in, written or not -- newer than ``level.dat``,
        then each entity chunk it writes an entity in newer too; each block
        entity it writes (``stood`` says which stand already and are left:
        those holding the rule's contents, and without ``overwrite`` those
        it holds other contents in or does not read) stored in a chunk at a
        DataVersion no contents case was read from the game at; each entity
        it writes (``occupants``, ``{cell: Occupant}``: none of the rule's
        standing already) stored in an entity chunk at a DataVersion no
        entity was read from the game's test server at, or one that records
        none -- the entity chunk there, or the new one its paste makes, as
        ``entity_chunks`` (:meth:`_entity_chunks`) says; and each item such
        a block entity, then such an entity, holds that the game of its
        chunk's DataVersion lacks, in the item checks' words
        (``Contents.missing``, ``Occupant.missing``). None suggests loading
        a chunk in the game, which converts it one way."""
        occupants = occupants or {}
        entity_chunks = entity_chunks or {}
        faults = []
        if world_version is not None:
            faults += [f"chunk {chunk} is at DataVersion {stamped}, newer "
                       f"than the world's level.dat ({world_version}), and a "
                       f"paste into it would be refused after the pastes "
                       f"before it had landed"
                       for chunk, stamped in versions.items()
                       if stamped is not None and stamped > world_version]
            faults += [f"the entity chunk {chunk} is at DataVersion "
                       f"{stamped}, newer than the world's level.dat "
                       f"({world_version}), and a paste into it would be "
                       f"refused after the pastes before it had landed"
                       for chunk, (stamped, _) in sorted(entity_chunks.items())
                       if stamped is not None and stamped > world_version]
        newer = len(faults)
        lacking = []
        for cell in sorted(contents, key=_yzx):
            standing = stood.get(cell)
            if standing == "already" or (standing in ("kept", "unread")
                                         and not overwrite):
                continue
            chunk = _chunk_of(cell)
            version = versions[chunk]
            value = contents[cell]
            block = cells[cell].name
            unread = version_fault(version, noun(value.kind))
            if unread is not None:
                stamped = (f"at DataVersion {version}" if version is not None
                           else "which records no DataVersion")
                faults.append(f"the {block} at {cell} would be stored in "
                              f"chunk {chunk}, {stamped}, and {unread}")
                continue
            lacking += [f"the {block} at {cell} in chunk {chunk}: {fault}"
                        for fault in value.missing(version)]
        held = []
        for cell in sorted(occupants, key=_yzx):
            occupant = occupants[cell]
            chunk = _chunk_of(cell)
            version, where = entity_chunks[chunk]
            unread = entity_version_fault(version, noun(occupant.kind))
            if unread is not None:
                faults.append(f"the {occupant.kind} at {cell} would be stored "
                              f"in {where}, and {unread}")
                continue
            held += [f"the {occupant.kind} at {cell} in the entity chunk "
                     f"{chunk}: {fault}"
                     for fault in occupant.missing(version)]
        faults += lacking + held
        if faults:
            kind = "chunks" if len(faults) == newer else "faults"
            raise Refused(f"{what} cannot be written: {_first(faults, kind)}. "
                          f"Nothing was written", faults=faults)

    def _occupancy(self, cells: dict, volume: dict, expects: dict,
                   contents: dict, stood: dict, what: str, *, dig: bool,
                   overwrite: bool, occupants=None, presence=None,
                   beings=None, view=None, left=frozenset(),
                   grows=None, tracked=(), rearm=False, turfs=frozenset(),
                   penned=frozenset(), placed=None) -> _Occupied:
        """What stands in the machine's cells (:meth:`machine`'s check 9),
        as an :class:`_Occupied`, or one refusal naming every cell taken.

        A cell holding its block already is left as it stands -- but a
        block that keeps a block entity by what ``stood`` read of it: left
        where it holds the rule's contents; kept and counted where it holds
        other contents, or holds what this library does not read at its
        chunk's DataVersion -- each counted apart -- or written over them,
        contents taken, with ``overwrite=True``; and written, block and
        block entity, where none is stored or one of another type, nothing
        taken. Any other cell is written where it is empty, or holds what
        ``dig=True`` or ``overwrite=True`` takes, and refused otherwise;
        water and lava never are written over.

        A cell an entity of the machine stands or hangs in
        (``occupants``, ``{cell: Occupant}``) holds no block once written:
        air there is left, what ``dig=True`` or ``overwrite=True`` takes is
        written air and counted cleared, and water, lava and anything else
        are refused. An item frame or a painting the game would drop is
        refused: one whose cell a fence, wall or shut gate under it rises
        into and meets, as it stands or as the next block update beside it
        leaves it, read through ``view`` with the writes laid over it
        (:func:`_frames_met`); a painting whose block behind it is neither
        solid nor a repeater or a comparator, read the same way
        (:func:`_unhung`); one a painting or a frame of the world's hung
        beside the claim would meet, the game dropping whichever fails
        first (:func:`_crowded`); and one the world border's collision would
        meet, where it stands or where it moves (:meth:`_border_met`). What
        stands in the claim (``beings``,
        :func:`~.standing._beings`) was read at check 6, and ``presence``
        (:func:`_presence`) says of each entity's cell what it found: an
        entity of the rule's standing as the rule stands it is left
        whatever it holds, and where none of its id stands it is written;
        every other entity in the claim is refused, naming where it stands,
        since nothing here removes an entity.

        A cell of ``left`` -- the cells of a declared stroke found out
        (:meth:`_posed`) -- is left as it stands and counted already, a
        cell the machine keeps clear among them, holding the block the
        stroke moved there.

        A cell of ``grows`` (``{world cell: (block id, ...)}``, the placed
        circuit's own ``world_grows()``, as it was handed: none of it
        travels in a schematic) holding one of its blocks -- a volume cell
        a plant has grown into, or a part's cell holding another block its
        rule lets stand there, a stem's attached stem, a log in its
        sapling's -- is left as it stands and counted grown, asked before
        ``dig=`` and ``overwrite=`` are: cane, a pumpkin, a melon and a tree
        are what ``dig=True`` takes, and a second write would take the
        harvest. A sapling's cell found empty is planted again, as a
        crop's is.

        A cart on a track (``tracked``, :func:`~.standing._track_carts`)
        stands in its rail's cell, which the block loop writes. It is read
        off the whole track: one cart of its id at rest -- ``Motion`` zero,
        no passenger -- in either stop, wherever in the stop's cell, is the
        cart, left as it stands and none written (``presence`` says
        ``"already"``), and never a stranger; one anywhere else on the
        track, moving, or carrying a passenger is refused as mid-trip, and
        two or more as a track holding one cart, each in words of its own
        and never as a stranger; none on the track, and the cart is
        written at its rule's stop. Two or more villagers in a stall are
        refused as a stall holding one (:func:`_stall_crowded`), never as
        strangers; one there is left, by its entity id alone.

        With ``rearm`` -- a flying machine's engine :meth:`_posed` found home
        again with its charge spent -- a cell holding its block as the game
        has played it (a lever left on: a sortie leaves both dock levers
        thrown) and keeping no block entity is written as its rule lays it,
        so the engine is laid again at rest, its levers off; the spent
        charge's cell, empty, is written as any empty cell is.

        A cell of ``turfs`` (:func:`~.standing._turfs`) found dirt, the turf
        a sheep has bitten (``parts._turf_rests``), is at rest and laid
        again as grass, as a crop's cell found empty is planted again,
        without ``dig=``. An entity of ``penned`` -- the ``id`` of each
        animal standing in a pen of the kind it holds
        (:func:`~.standing._penned_beings`), the owner's stock -- is left
        where it stands and counted (``_Occupied.livestock``), never
        refused.

        Where ``placed``, the circuit these cells are of, catches monsters
        (``world_catches()``), a monster standing in a catch -- one of its
        ``quarry``, where it names what its catches hold -- is left and
        counted (``_Occupied.caught``), and so is a loose item, an arrow, an
        orb of experience or a bat in any cell of the claim that stands
        already as the rule has it (``_Occupied.leavings``,
        :func:`~.standing._at_work`): a farm that has been worked is laid
        over itself. A monster in any other cell, and any of those in a cell
        this call writes, clears or stands an entity in, is refused as for
        every other circuit, since it may be something somebody dropped."""
        grows = grows or {}
        writes: dict = {}
        written, already, cleared, kept, unread = [], [], [], [], []
        grown: list = []
        removed: dict = {}
        contents_written: dict = {}
        faults = []

        def taken(found) -> None:
            if not _empty(found):
                removed[found.name] = removed.get(found.name, 0) + 1

        def wet(cell, found) -> str:
            if holds_water(found.name, found.properties):
                return (f"{cell} holds {found}, and a machine is not written "
                        f"into water: drain it first with grade(drain=True)")
            return (f"{cell} holds {found}, and a machine is not written "
                    f"into lava")

        for cell in sorted(cells):
            if cell in left:
                already.append(cell)
                continue
            want = cells[cell]
            found = self._read(cell)
            holds = contents.get(cell)
            if (rearm and holds is None and not _same_standing(found, want)
                    and _same_standing(found, want, played(want.name))):
                # Laid again at rest (rearm): its block as the game has
                # played it -- a lever left on, a lamp left lit -- is
                # written as its rule lays it.
                writes[cell] = want
                written.append(cell)
                continue
            if _same_standing(found, want, played(want.name)):
                standing = "already" if holds is None else stood.get(cell,
                                                                     "write")
                if standing == "already":
                    already.append(cell)
                    continue
                if standing in ("kept", "unread"):
                    if not overwrite:
                        already.append(cell)
                        (kept if standing == "kept" else unread).append(cell)
                        continue
                    taken(found)
                writes[cell] = want
                written.append(cell)
                contents_written[cell] = holds
            elif found.name in grows.get(cell, ()):
                grown.append(cell)
            elif (cell in turfs and found.name == _BITTEN
                  and _turf_rests(found)):
                # Turf a sheep has bitten: at rest, and laid again as grass.
                writes[cell] = want
                written.append(cell)
            elif holds_fluid(found.name, found.properties):
                faults.append(wet(cell, found))
            elif (_empty(found) or (dig and _takes(found)) or overwrite):
                taken(found)
                writes[cell] = want
                written.append(cell)
                if holds is not None:
                    contents_written[cell] = holds
            else:
                advice = ("pass dig=True to set it into the ground"
                          if _takes(found) else
                          "pass overwrite=True to write over it")
                faults.append(f"{cell} holds {found}, where the machine needs "
                              f"{want}: {advice}")
        for cell in sorted(volume):
            if cell in left:
                already.append(cell)
                continue
            found = self._read(cell)
            if _empty(found):
                continue
            if found.name in grows.get(cell, ()):
                grown.append(cell)
            elif holds_fluid(found.name, found.properties):
                faults.append(wet(cell, found))
            elif (dig and _takes(found)) or overwrite:
                taken(found)
                writes[cell] = _AIR
                cleared.append(cell)
            else:
                faults.append(f"{cell} holds {found}, in the space the "
                              f"machine keeps clear ({volume[cell]})")
        for cell in sorted(expects):
            found = self._read(cell)
            if not _state_matches(found, expects[cell]):
                faults.append(f"{cell} holds {found}, where the machine "
                              f"expects {expects[cell]}")
        occupants = occupants or {}
        presence = presence or {}
        for cell in sorted(occupants):
            if cell in cells:
                # A cart on its rail: the block loop wrote the rail.
                continue
            occupant = occupants[cell]
            found = self._read(cell)
            if _empty(found):
                continue
            if holds_fluid(found.name, found.properties):
                faults.append(wet(cell, found))
            elif (dig and _takes(found)) or overwrite:
                taken(found)
                writes[cell] = _AIR
                cleared.append(cell)
            else:
                advice = ("pass dig=True to take it"
                          if _takes(found) else
                          "pass overwrite=True to take it")
                faults.append(f"{cell} holds {found}, where the machine's "
                              f"{_entity_word(occupant)} {_rests(occupant)}: "
                              f"{advice}")
        claim = set(cells) | set(volume) | set(occupants)
        if view is not None:
            laid = view.with_cells(writes) if writes else view
            faults += [f"{fault} -- move it, or move the machine"
                       for fault in _frames_met(occupants, laid)]
            faults += [f"{fault} -- move it, or move the machine"
                       for fault in _unhung(occupants, laid)]
            faults += _crowded(occupants, claim, view)
        faults += self._border_met(occupants)
        carted: set = set()
        for track_cart in tracked:
            carted.update(id(being) for being in track_cart.carts)
            faults += _track_faults(track_cart)
        for cell in sorted(occupants):
            occupant = occupants[cell]
            if (occupant.villager_type is None
                    or presence.get(cell) != "taken"):
                continue
            crowd = [being for being in (beings or {}).get(cell, ())
                     if being.ident == occupant.kind]
            if len(crowd) < 2:
                continue
            carted.update(id(being) for being in crowd)
            faults.append(_stall_crowded(cell, crowd))
        caught = left_lying = frozenset()
        if placed is not None and view is not None and beings:
            changed = set(writes)
            changed.update(cell for cell in occupants
                           if presence.get(cell, "write") == "write")
            caught, left_lying = _worked_beings(placed, beings, view, changed)
        livestock = 0
        for cell in sorted(beings or {}):
            occupant = occupants.get(cell)
            for being in beings[cell]:
                if id(being) in carted:
                    continue
                if id(being) in penned:
                    # The owner's stock in its pen: left, and counted.
                    livestock += 1
                    continue
                if id(being) in caught or id(being) in left_lying:
                    # The farm at work: left, and counted below.
                    continue
                if (occupant is not None and presence.get(cell) == "already"
                        and being.ident == occupant.kind):
                    continue
                puts = (f", where the machine puts its {occupant.describe()}"
                        if occupant is not None else "")
                faults.append(f"{_called(being.ident)} stands at "
                              f"{_at(*being.where)}, in the machine's claim"
                              f"{puts}: nothing here removes an entity, and "
                              f"what it would do to the machine is not judged "
                              f"-- move it, or move the machine")
        if faults:
            taken_cells = _first(faults, "cells are taken")
            raise Refused(f"{what} cannot be written: {taken_cells}. Nothing "
                          f"was written", faults=faults)
        written_entities = {cell: occupants[cell]
                            for cell in sorted(occupants, key=_yzx)
                            if presence.get(cell, "write") == "write"}
        already_entities = [cell for cell in sorted(occupants)
                            if presence.get(cell) == "already"]
        return _Occupied(writes, written, already, cleared, removed,
                         contents_written, kept, written_entities,
                         already_entities, unread, sorted(grown), livestock,
                         len(caught), len(left_lying))

    def _border_met(self, occupants: dict) -> list:
        """:func:`_bordered` over ``occupants`` (``{cell: Occupant}``) and
        the world border of the dimension this Builder writes, as the lower
        tier reads it (``save.world_border``: the dimension's own file, what
        ``level.dat`` keeps of one in an older save, and the game's default
        border where neither holds one), read only where one of them hangs,
        an item frame or a painting. A figure of the border the judgment
        needs that is no number -- its center, its size, and where it moves the size it
        moves to -- is an ``NBTError`` naming it, since where its walls
        stand cannot be said; so is a center the game's own reading refuses,
        one past ``_plan.BORDER_CENTER_REACH`` either way or infinite, since
        the game stands no border of a file holding one: it stands its
        default border instead, and a file the game would set aside for
        another border is refused here, never read as that other border;
        and so is a border the lower tier cannot read. The figures are
        asked in the order the game's codec reads them, and the first that
        fails is named."""
        hanging = [occupant for occupant in occupants.values()
                   if occupant.hangs]
        if not hanging:
            return []
        hung = " or ".join(sorted({_dropped(occupant)
                                   for occupant in hanging}))
        name = self.save.dimension(self.dimension).name
        border = self.save.world_border(name)
        centers = {"center_x": border.center_x, "center_z": border.center_z}
        figures = dict(centers, size=border.size)
        if border.lerp_time > 0:
            figures["lerp_target"] = border.lerp_target
        reach = BORDER_CENTER_REACH
        for figure, value in figures.items():
            if math.isnan(value):
                raise NBTError(
                    f"the world border of {name} holds {figure} {value}, "
                    f"which is no number, so where its walls stand -- and "
                    f"whether its collision meets {hung} of the machine -- "
                    f"cannot be said")
            if figure in centers and not -reach <= value <= reach:
                raise NBTError(
                    f"the world border of {name} holds {figure} {value}, "
                    f"which the game's own reading refuses -- it reads a "
                    f"center only from -{reach} to {reach} "
                    f"(WorldBorder.Settings.CODEC) -- so the game does not "
                    f"stand this border, and whether a border's collision "
                    f"meets {hung} of the machine cannot be said from it")
        return _bordered(occupants, border)

    @staticmethod
    def _signal_refused(check, found, what: str, stocked: int = 0) -> list:
        """Refuse what the signal check found (:meth:`machine`'s check 12),
        every fault of it in one refusal: the surroundings rule's, then the
        model's -- a cell its next update would change, a declared sink not
        reached, items let out of the machine or taken into it -- and every
        entry the model did not judge, a fault unless the game has run the
        layout. The message is the surroundings rule's where it found
        anything, naming the wiring's faults after it, and the wiring's
        otherwise. The surroundings rule's faults are strings and the
        model's are not, so a fault's type says which it is: a piston of
        the machine's held back at rest, the rest check's
        (``standing._JammedFault``), is counted with the wiring, never as
        a thing beside the machine. ``stocked`` counts the animals check
        9 left standing in the machine's pens (``_Occupied.livestock``):
        where they are many enough to stand among what the model reads and
        the proof is below the game's, the refusal says that a pen laid
        again over its stock is written on the game's verdict alone, never
        at ``proof="static"`` -- the cramming pen's cows stand over its
        hopper, which the item routes read as a container entity they
        cannot judge. Returns the entries not judged, for the result."""

        def wiring(fault) -> bool:
            return not isinstance(fault, str)

        around = [fault for fault in check.faults if not wiring(fault)]
        wired = [fault for fault in check.faults if wiring(fault)]
        stock = ""
        if found.level not in _TRUSTED:
            wired += [f"not judged, and the game has not run this layout: "
                      f"{entry}" for entry in check.unjudged]
            if stocked and check.unjudged:
                animals = _count(stocked, "animal", "animals")
                stock = (f" Its pens hold {animals}, and what an animal "
                         f"stands over or among the static check does not "
                         f"judge, so a pen laid again over its stock is "
                         f"written on the game's verdict alone -- at the "
                         f"default proof=, never proof='static'.")
        if around:
            things = ("a thing beside it is" if len(around) == 1
                      else f"{len(around)} things beside it are")
            besides = (f" It would not be wired as its rule says either -- "
                       f"{_first(wired)}." if wired else "")
            raise Refused(
                f"{what} would stand where {things} not its own to change, "
                f"first: {around[0]}; what goes between a machine and the "
                f"world is not judged yet, so a machine is written two blocks "
                f"clear of any signal source or reader it does not own, and "
                f"clear of what its play would power past a conductor, set "
                f"off, melt, wake or drop -- move it, or move them.{besides}"
                f"{stock} Nothing was written", faults=around + wired)
        if wired:
            raise Refused(f"{what} would not be wired as its rule says -- "
                          f"{_first(wired)}.{stock} Nothing was written",
                          faults=wired)
        return list(check.unjudged)

    @staticmethod
    def _posed(placed, view, what: str) -> tuple:
        """``(left, flown)``: each declared stroke of ``placed`` by the
        pose it stands in over ``view``, the world as it stands, and its
        engine by the whole pose it stands in where it declares flights
        (:meth:`machine`'s check 9, before its cells).

        A stroke found moving -- a moving piston in its cells, a travel in
        progress -- is refused, every one so found in one
        :class:`~heaton_voxel.craft.errors.Refused`, since nothing here
        settles a stroke; the cells of each found out are returned in
        ``left``, to be left as they stand. A stroke at rest, or in neither
        pose, is judged cell by cell, as is a piston declaring none.

        A flying machine's engine (:func:`~.standing.flight_poses`) found
        moving is refused the same way, and so is one found in no pose
        where a block of its engine -- an id one of its flights from rest
        carries -- stands in a cell of its claim that its rule leaves empty
        at rest, where a pose of a flight puts it, with another block of the
        engine moved where that pose puts it (:func:`_astray`), named with
        the first such cell, or, where the engine stands whole in a pose of
        a flight, with the first cell that pose fails
        (:func:`_nearest_pose`): half an engine is no machine to
        write round. A block of an engine's kind alone in its claim is
        somebody else's, and is met as any block in its way. Found whole in a pose of a flight, every
        cell its rule lays at rest and every cell of its volume that pose
        fills is in ``left``. Found home again with its charge spent (the
        ``spent:`` pose, :func:`~.standing._spent_rest`, its dock levers
        expected thrown, since a sortie leaves both on, and read as the pose
        still), it is laid again
        at rest rather than left: nothing of it is in ``left``, and
        ``flown`` is :data:`_REARMED`, which :meth:`_occupancy` reads to
        write every cell of the rule as the rule lays it, its levers off.
        ``flown`` is the pose, ``("rest", 0)``, :data:`_REARMED` or
        ``(flight name, k)`` -- ``("rest", 0)`` too for a site in no pose
        with none of its engine astray, which is written at rest -- and
        ``()`` for a circuit declaring no flight."""
        left: set = set()
        moving = []
        flown: tuple = ()
        if placed.strokes:
            for name, (pose, at) in stroke_poses(placed, view).items():
                if pose == "moving":
                    moving.append(f"stroke {name!r} is mid-stroke -- a "
                                  f"moving piston at {at} -- and nothing "
                                  f"here settles a stroke: it is written "
                                  f"once its pistons have come to rest")
                elif pose == "out":
                    left.update(placed.world_stroke_cells(name))
        if placed.flights:
            pose, at = flight_poses(placed, view)
            kind = _flight_kind((pose, at))
            astray = (_astray(placed, view) if kind == "neither" else None)
            if kind == "moving":
                moving.append(f"its engine is mid-flight -- a moving piston "
                              f"at {at} -- and nothing here settles a "
                              f"flight: it is written once its pistons have "
                              f"come to rest")
            elif astray is not None:
                moving.append(f"its engine stands in no pose of its rule's "
                              f"-- {_nearest_pose(placed, view, astray)} -- "
                              f"and nothing here settles a flight: it is "
                              f"written at rest, or left whole in a pose")
            elif kind != "flight":
                flown = ("rest", 0)
            elif _spent_rest(placed, (pose, at)):
                # Home again with its charge spent: laid again at rest,
                # every cell of the rule -- its levers off and its charge
                # hung -- which is the layout the game ran.
                flown = _REARMED
            else:
                flown = (pose, at)
                volume = placed.world_volume()
                left.update(placed.world_cells())
                left.update(cell for cell in placed.world_flight_pose(pose,
                                                                      at)
                            if cell in volume)
        if moving:
            raise Refused(f"{what} cannot be written: {_first(moving)}. "
                          f"Nothing was written", faults=moving)
        return frozenset(left), flown

    @staticmethod
    def _motion_refused(moves, found, what: str) -> list:
        """Refuse what the motion check found (:meth:`machine`'s check 13),
        every fault of it in one refusal -- a travel the game does not make,
        one that breaks a block or pushes into a cell the machine does not
        claim, a block of the world's moved, a stroke that does not do what
        it declares -- and every entry the model did not judge, a fault
        unless the game has run the layout, as check 12's are. Returns the
        entries not judged, for the result."""
        faults = list(moves.faults)
        unread = []
        if found.level not in _TRUSTED:
            unread = [f"not judged, and the game has not run this layout: "
                      f"{entry}" for entry in moves.unjudged]
        if faults:
            raise Refused(f"{what} cannot be written: its pistons would not "
                          f"move as its rule says -- "
                          f"{_first(faults + unread)}. Nothing was written",
                          faults=faults + unread)
        if unread:
            raise Refused(f"{what} cannot be written: what its pistons would "
                          f"move is not all judged -- {_first(unread)}. "
                          f"Nothing was written", faults=unread)
        return list(moves.unjudged)

    def _machine_walk(self, placed, hands, doorstep, writes: dict, what: str):
        """The walk from ``doorstep`` to every hand port's stand and back,
        with the plan laid (:meth:`machine`'s check 14), or a refusal
        naming every control nobody can come to and leave. ``hands`` are
        the walked hand ports alone: one with ``walked=False`` has no
        stand, and is neither walked to nor in the walk's box. Returns the
        walk."""
        space = StepSpace(self.save, overlay=writes or None,
                          dimension=self.dimension)
        if space.stand_top(*doorstep) is None:
            if StepSpace(self.save, dimension=self.dimension
                         ).stand_top(*doorstep) is None:
                raise NBTError(f"there is nothing to stand on at {doorstep}, "
                               f"or no room above it -- give the block your "
                               f"feet are on, not the air you are in")
            fault = (f"the doorstep {doorstep} would be covered by the "
                     f"machine: nobody could stand there to come to its "
                     f"controls")
            raise Refused(f"{what} cannot be written: {fault}. Nothing was "
                          f"written", faults=[fault])
        corner1, corner2 = placed.box()
        hands = [port for port in hands if port.walked]
        points = [corner1, corner2, doorstep] + [port.stand for port in hands]
        low = (min(p[0] for p in points) - 2, min(p[1] for p in points) - 1,
               min(p[2] for p in points) - 2)
        high = (max(p[0] for p in points) + 2,
                max(p[1] for p in points) + HEAD_ROOM,
                max(p[2] for p in points) + 2)
        walked = reachable(space, doorstep, low, high)
        faults = []
        for port in hands:
            if port.stand not in walked.reached:
                faults.append(f"nobody can get from the doorstep {doorstep} "
                              f"to {port.stand}, where a player stands to "
                              f"work port {port.name!r}")
            elif port.stand in walked.stranded:
                faults.append(f"{port.stand}, where a player stands to work "
                              f"port {port.name!r}, is one-way: you get there "
                              f"and not back")
        if faults:
            raise Refused(f"{what} cannot be written: a player cannot come "
                          f"to its controls from the doorstep and go back -- "
                          f"{_first(faults)}. Nothing was written",
                          faults=faults)
        return walked

    def _machine_pastes(self, writes: dict, versions: dict, contents: dict,
                        what: str) -> list:
        """The write (:meth:`machine`'s check 15): one paste a chunk, in
        chunk order, each at its chunk's DataVersion, its box tight to the
        cells written there and a structure void in every other cell, its
        cells set in ``(y, z, x)`` order, each cell of ``contents`` given
        its block entity rendered at that version (``Contents.nbt``) --
        then held to the plan, every cell the pastes write being one the
        plan writes, with its state, and no other; every block entity they
        hold being one the plan writes, at its cell, rendered at its
        chunk's version, and every written block that keeps one holding
        one; or an ``NBTError``: a bug here, before any write."""
        by_chunk: dict = {}
        for cell, state in writes.items():
            by_chunk.setdefault(_chunk_of(cell), {})[cell] = state
        pastes = []
        for chunk in sorted(by_chunk):
            part = by_chunk[chunk]
            low = tuple(min(cell[i] for cell in part) for i in range(3))
            high = tuple(max(cell[i] for cell in part) for i in range(3))
            made = Schematic.new(*(top - bottom + 1
                                   for bottom, top in zip(low, high)),
                                 versions[chunk], fill=STRUCTURE_VOID)
            for cell in sorted(part, key=_yzx):
                local = (cell[0] - low[0], cell[1] - low[1], cell[2] - low[2])
                made.set_block(*local, part[cell])
                held = contents.get(cell)
                if held is not None:
                    made.set_block_entity(*local, held.nbt(versions[chunk]))
            pastes.append(self._paste_of(made, low, paste_air=True,
                                         entities=False))
        held: dict = {}
        tiles: dict = {}
        count = 0
        for paste in pastes:
            made = paste.schematic
            width, height, length = made.size
            palette = made.palette
            slots = made.indices()
            x0, y0, z0 = paste.corner
            for y in range(height):
                for z in range(length):
                    for x in range(width):
                        state = palette[slots[(y * length + z) * width + x]]
                        if state.name == STRUCTURE_VOID:
                            continue
                        count += 1
                        held[(x0 + x, y0 + y, z0 + z)] = state
            for (x, y, z), tag in made.block_entities.items():
                tiles[(x0 + x, y0 + y, z0 + z)] = (tag, made.data_version)
        astray = sorted(cell for cell in set(held) | set(writes)
                        if held.get(cell) != writes.get(cell))
        if count != len(writes) or astray:
            where = (f"first at {astray[0]}, where they hold "
                     f"{held.get(astray[0])} and the plan "
                     f"{writes.get(astray[0])}" if astray else
                     "a cell in two of them")
            raise NBTError(f"{what}: its pastes write {count} cells and its "
                           f"plan {len(writes)}, {where} -- a bug here; "
                           f"nothing was written")
        keeping = {cell for cell, state in writes.items()
                   if block_entity_of(state.name) is not None}
        stray = []
        for cell in sorted(set(tiles) | set(contents) | keeping):
            value = contents.get(cell)
            keeps = block_entity_of(writes[cell].name) if cell in writes \
                else None
            if (value is None or cell not in tiles or keeps is None
                    or keeps[0] != value.kind):
                stray.append(cell)
                continue
            tag, version = tiles[cell]
            if (version != versions[_chunk_of(cell)]
                    or to_snbt(tag) != to_snbt(value.nbt(version))):
                stray.append(cell)
        if stray:
            raise NBTError(f"{what}: its pastes hold the block entity at "
                           f"{stray[0]} otherwise than its plan writes it -- "
                           f"a bug here; nothing was written")
        return pastes

    def _entity_chunks(self, bound: dict, world_version) -> dict:
        """``{chunk: (DataVersion, where)}``: for each chunk an entity of
        ``bound`` (``{cell: Occupant}``, the entities the write stands)
        stands in, the DataVersion its entity is stored at and, in check
        6's words, where -- the entity chunk there, at the DataVersion it
        records (None where it records none), or a new entity chunk, which
        the paste makes at ``level.dat``'s (``schem/copy.py``). Entity
        storage that exists and cannot be read raises its ``NBTError``:
        what is stored there is not known."""
        dim = self.save.dimension(self.dimension)
        found: dict = {}
        for chunk in sorted({_chunk_of(cell) for cell in bound}):
            storage = dim.entity_chunk(*chunk)
            if storage is None:
                stamped = (f"at the world's DataVersion {world_version}"
                           if world_version is not None else
                           "which the world's level.dat gives no DataVersion")
                found[chunk] = (world_version,
                                f"a new entity chunk {chunk}, {stamped}")
                continue
            if storage.data is None:
                raise NBTError(f"entity storage for chunk {chunk} exists but "
                               f"cannot be read: {storage.parse_error}")
            stamp = storage.data.get("DataVersion")
            version = (int(stamp) if isinstance(stamp, int)
                       and not isinstance(stamp, bool) else None)
            stamped = (f"at DataVersion {version}" if version is not None
                       else "which records no DataVersion")
            found[chunk] = (version, f"the entity chunk {chunk}, {stamped}")
        return found

    def _entity_pastes(self, placed, written: dict, entity_chunks: dict,
                       what: str) -> list:
        """The entities of the write (:meth:`machine`'s check 15), after its
        blocks: one paste an entity chunk, in chunk order, each a structure
        void in the cell of its first entity in ``(y, z, x)`` order -- the
        one cell of the claim a worksite admits as its block write, and
        nothing between two entities -- stamped with the DataVersion the
        entity chunk there is at, or a new one is made at
        (``entity_chunks``), and carrying each entity of ``written``
        (``{cell: Occupant}``) standing in that chunk, in ``(y, z, x)``
        order, rendered at that version at its cell less the paste's corner
        (``Occupant.nbt``) -- a minecart in a cell holding one of the
        circuit's rails as on that rail (:func:`_railed`) -- and holding
        the placeholder ``UUID`` its
        circuit's schematic gives it: its place among the machine's
        entities in that order, counted from 1, so no two share one and the
        paste mints each a fresh identity. Then held to the plan, every
        entity the pastes carry landing in a cell the plan stands one in,
        each once; or an ``NBTError``: a bug here, before any write."""
        places = {cell: k for k, cell
                  in enumerate(sorted(placed.world_entities(), key=_yzx), 1)}
        cells = placed.world_cells()
        by_chunk: dict = {}
        for cell in sorted(written, key=_yzx):
            by_chunk.setdefault(_chunk_of(cell), []).append(cell)
        pastes = []
        for chunk in sorted(by_chunk):
            here = by_chunk[chunk]
            corner = here[0]
            version = entity_chunks[chunk][0]
            made = Schematic.new(1, 1, 1, version, fill=STRUCTURE_VOID)
            for cell in here:
                local = (cell[0] - corner[0], cell[1] - corner[1],
                         cell[2] - corner[2])
                made.entities.append(written[cell].nbt(
                    version, cell=local, uuid=(*_PLACEHOLDER, places[cell]),
                    on_rail=_railed(cells, cell)))
            pastes.append(self._paste_of(made, corner, paste_air=True,
                                         entities=True))
        landed = sorted(cell for paste in pastes
                        for cell in paste.entity_cells)
        if landed != sorted(written):
            astray = sorted(set(landed) ^ set(written)) or landed
            raise NBTError(f"{what}: its entity pastes stand an entity at "
                           f"{astray[0]} otherwise than its plan writes them "
                           f"-- a bug here; nothing was written")
        return pastes

    # -- what finish() asks ---------------------------------------------------

    def _machine_faults(self, record: _MachineRecord, *, exact: bool,
                        signals=None):
        """Every way the machine ``record`` holds does not stand as it was
        written, over the world as it stands, what of it was not judged,
        and how it stands away from rest: ``(faults, unjudged,
        not_at_rest)``, each a list of strings.

        Each declared stroke is read by its pose first
        (:func:`~.standing.stroke_poses`). One found out, its arm out and
        its blocks moved, is one ``not_at_rest`` entry, ``"stroke '<name>'
        stands with its arm out"``; one found moving is one too, ``"stroke
        '<name>' is mid-stroke, a moving piston at <cell>"``, its blocks
        held conserved as ``verify`` holds them (over its cells, exactly
        its base, at most its arm and the blocks it moves, standing or
        carried), a fault where they are not. The cells of either are not
        compared with the rest, nor held empty where the machine keeps them
        clear; and a machine found so is in play, so every other cell it
        wrote is held as it may stand in play, as ``verify`` holds a
        machine in play (``_same_standing`` with ``standing.played``) --
        its lever thrown, its dust powered -- but with ``exact``, the
        read-back right after the write, which holds what it wrote exactly
        whatever the pose. What the signal check says of the cells of a
        stroke found moving -- a rest fault or a net's finding at one, an
        entry not judged opened by one -- is left out (:func:`_off_travel`):
        it reads a travel the game finishes within two ticks, which the
        stroke's ``not_at_rest`` entry names. Away from rest is never a
        fault.

        A cell its rule lets grow (``placed.world_grows()``, the record's
        circuit as it was handed to the write, never one read back, since
        none of it travels in a schematic) holding what grows there -- a
        volume cell a plant has grown into, or a part's cell holding a
        block its rule lets stand there and not its own as it may stand in
        play -- is one ``not_at_rest`` entry,
        ``"grown: <cell> holds <block>"``, in cell order after the strokes,
        and is neither compared nor held empty; a machine found grown is in
        play, as one found with a stroke out is, and its other cells are
        held so. A crop's cell (``Part.crop``) found empty, the row after a
        harvest, is at rest, as ``Circuit.verify`` and ``stroke_poses``
        read it, and is said the way ``verify(at_rest=True)`` says it: one
        ``not_at_rest`` entry, ``"cut: <cell> is empty, where its rule
        plants <plant>"``, in cell order among the grown, the cell neither
        compared nor asked for; a sapling's cell (``Part.sapling``) found
        empty, its tree felled, is said the same way, and holding its
        tree's log is grown. A turf's cell (``Part.turf``) found dirt,
        the turf a sheep has bitten (``parts._turf_rests``), is at rest the
        same way: one ``not_at_rest`` entry, ``"bitten: <cell> is dirt,
        where its rule lays grass"``, among the grown. An animal standing
        in a pen (``Circuit.pens``) of the kind it holds is the owner's
        stock, never a stranger and never held to anything; a bin's cart
        (``Circuit.bins``) holds play, compared only with ``exact``. The
        box round each lava source is asked again (:func:`~.ecology.
        lava_faults`), each of its faults a fault of the machine, and so is
        each spawner its rule needs (:func:`~.standing._spawner_faults`): one
        gone, or of another kind; and the zone round its villagers is asked
        again (:func:`_golem_faults`), a floor somebody has laid in it since
        a fault, and so the last of its own covered over, while one covered
        and others left is returned as not judged, whatever the proof. A
        monster in a catch (``Circuit.catches``),
        and what a worked farm leaves in a cell that stands as the rule has
        it, is the farm at work, never a stranger
        (:func:`~.standing._worked_beings`).

        A cart on a track is read off the whole track, by the cell its
        ``Pos`` falls in and never where in that cell: at rest -- ``Motion``
        zero, no passenger -- in its rule's stop it is at rest; at rest in
        its other stop, one ``not_at_rest`` entry, ``"cart: at <cell>, its
        other stop"``; anywhere else on the track, moving or carrying a
        passenger, one too, ``"cart: at (x, y, z), mid-trip -- <how>"``;
        none of these a fault, and a cart the machine wrote held, wherever
        on the track it stands, to what it wrote. No cart on the track, or
        more than one, is a fault, and so is a stall holding no villager,
        ``"stall: <cell> holds no villager"``, or more than one, ``"stall:
        <cell> holds <n> villagers, where the rule has one"``.

        A flying machine's engine is read by the whole pose it stands in
        (:func:`~.standing.flight_poses`): in a pose of a flight, away from
        its rest dock, one ``not_at_rest`` entry, ``"flight '<name>': the
        engine stands <k> blocks out along '<name>'"``; moving, one too,
        ``"its engine is mid-flight, a moving piston at <cell>"``, and what
        the signal check says of its claim's cells left out as for a stroke
        found moving. Either way its cells and volume are not compared with
        the rest, and the machine is in play. In no pose, its cells are
        compared with the rest. Home again with its charge spent -- the
        last pose of the last flight of a chain, the rest less the charges
        it spends (:func:`~.standing._spent_rest`) -- it is at rest but for
        them, as a row after a harvest is: one ``not_at_rest`` entry for
        each, ``"spent: <cell> is empty, where its rule hangs its
        charge"``, in cell order among the grown, in place of the engine
        standing out along its last flight; the charge's cell neither
        compared nor asked for, every other cell compared with the rest as
        a machine in play (``_same_standing`` with ``standing.played``),
        so the dock levers a sortie leaves thrown are expected and no
        fault, and no line of their own, where ``verify(at_rest=True)``
        names each.

        Written cells are held to the states written -- exactly, with
        ``exact`` (right after the write, which nothing has touched), and
        otherwise but for what a block update derives (``_same_crown``);
        cells that stood already, as they may stand in play
        (``_same_standing`` with ``standing.played``); every cell whose
        block keeps a block entity to holding one of its type, and each
        block entity the machine wrote to its contents -- with ``exact``
        its stored text, less the position a paste supplies, equal to its
        rendering at its chunk's DataVersion, and otherwise
        ``Contents.read`` of it equal to the rule's value, but for a sink
        of the item net that starts at the hopper under a stop of one of
        its tracks (:func:`~.standing._delivery_sinks`), whose contents,
        once the write is behind it, are play -- a cart may have brought it
        any part of its load -- and are compared only with ``exact``; the
        volume
        empty; the expects as expected; every cell an entity of it stands
        or hangs in holding no block, and exactly one entity of the rule's
        id standing there -- an item frame facing its way, hung there by its
        ``block_pos`` -- each the machine wrote holding what it wrote: with
        ``exact`` its stored compound, less the ``UUID`` a paste mints, its
        rendering at the DataVersion of the entity chunk storing it, and
        otherwise ``Occupant.read`` of it equal to the rule's occupant, a
        frame's ``Rotation`` and a cart's play state read as the game
        rewrites them; nothing the game would drop an item frame or a
        painting of it for: no block under it rising into its cell to meet
        it, as it stands or as the next block update beside it leaves it
        (:func:`_frames_met`), a painting's block behind it solid or a
        repeater or a comparator (:func:`_unhung`), no painting or frame of
        the world's hung
        beside the claim meeting it, the game dropping whichever fails first
        (:func:`_crowded`), and no world border whose collision meets it
        (:meth:`_border_met`); the sky over each daylight detector, the
        light each farmland crop asks and the fall under each charge a
        flight spends, and fire and lava within reach of every cell a
        charge stands in, as :meth:`machine`'s check 5 asks them
        (:func:`_sky_faults`, :func:`_light_faults`, :func:`_fall_faults`,
        :func:`_burn_faults`); no entity
        standing in its claim that its rule does not hold; its signals by
        ``standing.signal_check`` with the cells the write excused (the
        record's ``spill``: the call's ``spill=`` and the volume kept for a
        flow); and its motion by
        ``standing.motion_check`` over the world as it stands, a stroke
        found out judged from its rest, so a block stood since in a sweep,
        or an immovable one in a push line, is a fault of the machine. What
        a block entity standing already holds is not asked, nor an entity
        standing already: each was left as it stood. An entry the signal
        or the motion check did not judge is a fault where the record's
        proof is below ``tiled``, and is returned as not judged
        otherwise -- never dropped, but for the motion check's word that a
        stroke found moving is not judged, which its ``not_at_rest`` entry
        says. Reads only; entity storage that cannot be read, in the
        claim's box or round its frames, raises its ``NBTError``, as does a
        world border that cannot be read, holds a figure that is no number
        or holds a center the game's own reading refuses, round a machine
        with a frame.

        ``signals`` is a ``SignalCheck`` already made over the world with
        this record's write laid on it -- :meth:`machine`'s check 12, made
        over its plan as an overlay with the same ``spill`` -- which the
        read-back right after the write takes in place of a second
        ``signal_check`` over the world, the slowest part of a write: only
        where nothing before it found a fault and no cell the record wrote,
        cleared or wrote a block entity or an entity in was passed over as
        in a pose or grown, since every such cell then reads back as the
        plan laid it, and every other cell is the world's both times. Where
        either fails, the world is asked again. None, as ``finish()``
        passes it, always asks."""
        placed = record.placed
        faults = []
        cells = placed.world_cells()
        contents = placed.world_block_entities()
        sinks = _delivery_sinks(placed)
        view = PlanView.over(self.save, dimension=self.dimension)
        not_at_rest = []
        posed: set = set()
        moving = []
        poses = stroke_poses(placed, view) if placed.strokes else {}
        for stroke in placed.world_strokes():
            pose, at = poses[stroke.name]
            if pose == "out":
                not_at_rest.append(f"stroke {stroke.name!r} stands with its "
                                   f"arm out")
            elif pose == "moving":
                not_at_rest.append(f"stroke {stroke.name!r} is mid-stroke, a "
                                   f"moving piston at {at}")
                faults += _conserved(placed, stroke, view)
                moving.append(stroke.name)
            else:
                continue
            posed.update(placed.world_stroke_cells(stroke.name))
        # A flying machine by the whole pose its engine stands in: away
        # from rest in a pose of a flight, or moving, never a fault, and its
        # cells and volume not compared with the rest.
        flying = False
        spent: tuple = ()
        if placed.flights:
            pose, at = flight_poses(placed, view)
            kind = _flight_kind((pose, at))
            if kind == "flight":
                # Home again with its charge spent: at rest but for the
                # charge, its other cells compared as at rest and the
                # charge's said in their place, as a cut crop's are.
                spent = _spent_rest(placed, (pose, at))
            if kind == "moving":
                not_at_rest.append(f"its engine is mid-flight, a moving "
                                   f"piston at {at}")
                flying = True
            elif kind == "flight" and not spent:
                out = _count(at, "block", "blocks")
                not_at_rest.append(f"flight {pose!r}: the engine stands "
                                   f"{out} out along {pose!r}")
            if kind == "moving" or (kind == "flight" and not spent):
                posed.update(cells)
                posed.update(placed.world_volume())
        grown: set = set(spent)
        said = [(cell, f"spent: {cell} is empty, where its rule hangs its "
                       f"charge") for cell in spent]
        crops = _crops(placed)
        for cell, ids in placed.world_grows().items():
            if cell in posed:
                continue
            found = self._peek(cell)
            if found is not None and cell in crops and _empty(found):
                # A crop's cell after a harvest, or a sapling's after its
                # tree is felled: at rest, and its plant neither compared
                # nor asked for.
                grown.add(cell)
                said.append((cell, _cut_line(cell, crops[cell])))
                continue
            if (found is None or found.name not in ids
                    or (cell in cells and _same_standing(
                        found, cells[cell], played(cells[cell].name)))):
                continue
            grown.add(cell)
            said.append((cell, f"grown: {cell} holds {found}"))
        for cell in sorted(_turfs(placed)):
            if cell in posed:
                continue
            found = self._peek(cell)
            if (found is not None and found.name == _BITTEN
                    and _turf_rests(found)):
                # Turf a sheep has bitten: at rest, and neither compared
                # nor asked for, as a crop's cell after a harvest is.
                grown.add(cell)
                said.append((cell, _bitten_line(cell)))
        not_at_rest += [line for _, line in sorted(said)]
        in_play = bool(posed or grown)
        for cell in sorted(cells):
            if cell in posed or cell in grown:
                continue
            want = cells[cell]
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, where the "
                              f"machine has {want}")
                continue
            if cell in record.written and (exact or not in_play):
                same = (found.canonical() == want.canonical() if exact
                        else _same_crown(found, want))
            else:
                same = _same_standing(found, want, played(want.name))
            if not same:
                faults.append(f"{cell} holds {found}, where the machine has "
                              f"{want}")
                continue
            keeps = block_entity_of(want.name)
            if keeps is None:
                continue
            tile = view.block_entity(cell)
            if tile is None or _tile_kind(tile) != keeps[0]:
                faults.append(f"{cell}: {found} holds no {keeps[0]} block "
                              f"entity, which the machine keeps there")
            elif (cell in record.contents_written and cell in contents
                    and (exact or cell not in sinks)):
                # What a delivery net's sinks hold is play once the write
                # is behind it: a cart may have brought them any part of
                # its load.
                faults += _contents_written(cell, want, tile, contents[cell],
                                            view.chunk_version(cell),
                                            exact=exact)
        for cell in sorted(set(record.cleared) | set(placed.world_volume())):
            if cell in posed or cell in grown:
                continue
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, in the space "
                              f"the machine keeps clear")
            elif not _empty(found):
                faults.append(f"{cell} holds {found}, in the space the "
                              f"machine keeps clear")
        for cell, want in sorted(placed.world_expects().items()):
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, where the "
                              f"machine expects {want}")
            elif not _state_matches(found, want):
                faults.append(f"{cell} holds {found}, where the machine "
                              f"expects {want}")
        needs = placed.world_needs()
        if any(_sky_need(need) for need in needs):
            faults += _sky_faults(
                view, needs, self.save.dimension(self.dimension).name)
        if any(_light_need(need) for need in needs):
            faults += _light_faults(
                view, needs, self.save.dimension(self.dimension).name)
        faults += _fall_faults(view, needs)
        faults += _burn_faults(view, _charge_cells(placed))
        faults += lava_faults(view, [cell for need, cell in needs
                                     if _box_need((need, cell))])
        faults += _spawner_faults(placed, self.save, self.dimension)
        found, lost_floors = _golem_faults(view, placed)
        faults += found
        occupants = placed.world_entities()
        for cell in sorted(occupants):
            if cell in cells:
                # A cart on its rail, whose cell holds the rail, held above.
                continue
            occupant = occupants[cell]
            stands = (f"the machine's {_entity_word(occupant)} "
                      f"{_rests(occupant)}")
            found = self._peek(cell)
            if found is None:
                faults.append(f"{cell}: nothing to read there, where "
                              f"{stands}")
            elif not _empty(found):
                faults.append(f"{cell} holds {found}, where {stands}")
        faults += _frames_met(occupants, view)
        faults += _unhung(occupants, view)
        faults += _crowded(occupants, placed.claim(), view)
        faults += self._border_met(occupants)
        held = dict.fromkeys(record.occupants_written,
                             "exact" if exact else "typed")
        away: list = []
        beings = _beings(view, placed)
        caught, left = _worked_beings(placed, beings, view)
        faults += _occupants_said(placed, beings, self.save,
                                  self.dimension, held=held, strangers=True,
                                  rule="the machine", away=away,
                                  worked=caught | left)
        not_at_rest += away
        notes = []
        touched = (record.written | record.cleared | record.contents_written
                   | record.occupants_written)
        try:
            if (signals is not None and not faults
                    and not touched & (posed | grown)):
                check = signals
            else:
                check = signal_check(placed, self.save,
                                     dimension=self.dimension,
                                     spill=record.spill)
        except Refused as refused:
            faults.append(f"its signals cannot be judged: {refused}")
            return faults, lost_floors, not_at_rest
        travel = frozenset([cell for name in moving
                            for cell in placed.world_stroke_cells(name)]
                           + (sorted(placed.claim()) if flying else []))
        said_faults, said_notes = _off_travel(check, travel, placed)
        faults += said_faults
        notes += said_notes
        moves = motion_check(placed, self.save, dimension=self.dimension)
        faults += list(moves.faults)
        said = tuple(f"stroke {name!r}: mid-stroke, a moving piston at "
                     for name in moving)
        if flying:
            said += ("its flights: mid-flight, a moving piston at ",)
        notes += [entry for entry in moves.unjudged
                  if not (said and entry.startswith(said))]
        if record.proof.level in _TRUSTED:
            return faults, lost_floors + notes, not_at_rest
        faults += [f"not judged, and the game has not run this layout: "
                   f"{entry}" for entry in notes]
        return faults, lost_floors, not_at_rest

    @staticmethod
    def _machines_refused(machines, strict: bool) -> None:
        """With ``strict``, refuse the machine faults ``finish()`` found
        (:meth:`_machines_checked_again`): the build is in memory and
        unsaved, and the caller fixes them or finishes without it."""
        if strict and machines:
            body = (f"{len(machines)} machine faults, first: {machines[0]}"
                    if len(machines) > 1 else
                    f"a machine fault: {machines[0]}")
            raise Refused(f"{body}. The build is in memory and unsaved; fix "
                          f"them, or finish without strict=True to save it "
                          f"as it is", faults=machines)

    def _machines_checked_again(self):
        """``finish()``'s machine pass: every machine this session wrote,
        in the order written, checked again over the world as it now
        stands (:meth:`_machine_faults`). Returns ``(faults, unjudged,
        not_at_rest)``, each entry opened ``machine '<name>': ``, an
        unjudged one ``machine '<name>': not judged: `` and one away from
        rest ``machine '<name>': not at rest: ``."""
        machines, unjudged, not_at_rest = [], [], []
        for record in self._machines:
            faults, notes, away = self._machine_faults(record, exact=False)
            machines += [f"machine {record.name!r}: {fault}"
                         for fault in faults]
            unjudged += [f"machine {record.name!r}: not judged: {note}"
                         for note in notes]
            not_at_rest += [f"machine {record.name!r}: not at rest: {entry}"
                            for entry in away]
        return machines, unjudged, not_at_rest


def _off_travel(check, travel: frozenset, placed) -> tuple:
    """``(faults, unjudged)``: what the signal check ``check`` found, as
    ``_machine_faults`` reports it, less what it says of the cells of
    ``travel`` -- the cells of every stroke of ``placed`` found moving. A
    rest fault, a held-back piston or a net's finding at one of them goes
    (each a type with its ``cell``; the surroundings rule's strings stay
    whole), and so does an entry not judged opened by one, as the signal
    check words them (``"<cell>: ..."``, ``"<cell> <block>: ..."``, and a
    net's ``"net <name>: <cell>: ..."``): a moving piston's rest, and what
    reaches it, read a travel the game finishes within two ticks, which the
    stroke's ``not_at_rest`` entry names. With ``travel`` empty, everything
    the check found."""
    if not travel:
        return [str(fault) for fault in check.faults], list(check.unjudged)
    faults = [str(fault) for fault in check.faults
              if isinstance(fault, str)
              or getattr(fault, "cell", None) not in travel]
    opened = tuple(f"{cell}{end}" for cell in sorted(travel)
                   for end in (": ", " "))
    opened += tuple(f"net {net.name}: {cell}: "
                    for net in placed.world_nets() for cell in sorted(travel))
    return faults, [entry for entry in check.unjudged
                    if not entry.startswith(opened)]


def _settled(view, cell):
    """The block at ``cell`` as the lower tier's connection rule settles it
    over the cells round it (:data:`_NEAR`), each read through ``view`` as
    the game loads it: what a block update beside it derives -- a fence's
    or a wall's arms, a gate's ``in_wall`` -- and what ``finish()``'s
    connect pass writes, by the rule a circuit settles its own cells by
    (``circuit._shapes``: ``connect_blocks``' order, again until a pass
    changes nothing). A cell nothing can be read at is left out, which the
    rule reads as nothing to join, as it reads an unloaded neighbor. None
    where nothing can be read at ``cell`` itself."""
    near = {}
    for dx, dy, dz in _NEAR:
        at = (cell[0] + dx, cell[1] + dy, cell[2] + dz)
        state = view.state(at)
        if state is not None:
            near[at] = state
    if cell not in near:
        return None
    return _shapes(near)[cell]


def _dropped(occupant) -> str:
    """What the game drops, in a complaint: ``a painting`` for a painting,
    ``an item frame`` for a frame of either kind, as the game's
    ``ItemFrame.survives`` names neither apart."""
    if occupant.kind in _PAINTINGS:
        return "a painting"
    return "an item frame"


def _frames_met(occupants: dict, view) -> list:
    """The faults, in cell order, of each item frame or painting of
    ``occupants`` (``{cell: Occupant}``) whose cell under it holds a block
    that rises half a block into its cell and meets it where it lies -- a
    painting one block square, whose box (``Painting.calculateBoundingBox``)
    is a sixteenth deep against the side it hangs on and the whole face of
    its cell across it, and which ``HangingEntity.survives`` asks the same
    of (``getPopBox`` is the box itself, javap 26.3), where a frame's is
    three quarters of a block across -- that is, for either:
    a fence or a wall with an arm toward the side the frame hangs on, or a
    fence gate shut across it (``circuit._meets_frame``), read through
    ``view`` -- the plan laid over the world -- as the game loads it.
    ``ItemFrame.survives`` asks first ``hasLevelCollision`` of the frame's
    pop box -- whether any block's collision meets it there, or the world
    border's, which is :func:`_bordered`'s to judge -- and the game drops a
    frame one does (javap 26.3); what it asks last, ``canCoexist(true)``,
    whether another hanging entity facing the frame's way meets that box,
    is :func:`_crowded`'s to judge, both ways.

    The block is judged twice: as it stands, which it does until a block
    update beside it; and as that update leaves it (:func:`_settled`) --
    a fence's or a wall's arms are what its neighbors decide, so one the
    machine writes beside it, or one of the world's beside a machine fence,
    gives it an arm the game adds at the next update there and
    ``finish()``'s connect pass writes. The cell is the world's or the
    machine's alike: a circuit settles its own fences over itself alone,
    and the world beside one may join it. A frame lying on the floor of its
    cell stands on the machine's own block, which the circuit holds to the
    rule, and one under a ceiling lies at the top of its cell, which none
    of them reaches. A stair beside the block whose corner shape no update
    has settled yet can leave one connect pass's reading between the two,
    the block read before the stair is; ``finish()`` checks every machine
    again after its connect pass, and lists that."""
    faults = []
    for cell in sorted(occupants):
        occupant = occupants[cell]
        if not occupant.hangs:
            continue
        under = (cell[0], cell[1] - 1, cell[2])
        state = view.state(under)
        if state is None:
            continue
        meets = (f"whose collision rises half a block into {cell} and meets "
                 f"the machine's {_entity_word(occupant)} hung there: the "
                 f"game drops {_dropped(occupant)} a block's collision meets")
        if _meets_frame(state, occupant.on):
            faults.append(f"{under} holds {state}, {meets}")
            continue
        if not _derived(state.name):
            continue
        settled = _settled(view, under)
        if settled is not None and _meets_frame(settled, occupant.on):
            faults.append(f"{under} holds {state}, which the next block "
                          f"update beside it -- finish()'s connect pass "
                          f"makes one -- turns to {settled}, {meets}")
    return faults


def _unhung(occupants: dict, view) -> list:
    """The faults, in cell order, of each painting of ``occupants``
    (``{cell: Occupant}``) whose block behind it -- the cell one step
    toward the side it hangs on, read through ``view``, the plan laid over
    the world, as the game loads it -- does not bear it. A painting one
    block square is borne by its one support cell: ``HangingEntity.survives``
    asks every block of ``calculateSupportBox`` -- the painting's box moved
    half a block toward that side and drawn in by 1.0E-7, which for a
    painting one block square is that one cell -- to be ``isSolid`` or a
    diode, a repeater or a comparator (``isSupportingBlock``, javap 26.3),
    as ``circuit._holds_frame`` reads either. A support cell with nothing to
    read is a fault too, since could not read is never borne.

    Its own cell, which the box lies in, holds no block whose collision
    meets the box: every cell an entity of a machine stands or hangs in
    holds one of the game's airs, which the writer and ``verify`` each ask
    of it apart, and what rises into it from below is
    :func:`_frames_met`'s."""
    faults = []
    for cell in sorted(occupants):
        occupant = occupants[cell]
        if occupant.kind not in _PAINTINGS:
            continue
        step = _TOWARD[occupant.on]
        behind = tuple(a + b for a, b in zip(cell, step))
        state = view.state(behind)
        hangs = (f"the machine's {_entity_word(occupant)} hung in {cell} "
                 f"hangs on it")
        if state is None:
            faults.append(f"{behind}: nothing to read there, where {hangs}: "
                          f"the game drops a painting whose block behind it "
                          f"is not solid, a repeater or a comparator "
                          f"(HangingEntity.survives)")
        elif not _holds_frame(state, occupant.on):
            faults.append(f"{behind} holds {state}, and {hangs}: the game "
                          f"drops a painting whose block behind it is not "
                          f"solid, a repeater or a comparator "
                          f"(HangingEntity.survives)")
    return faults


def _hangs_by(tag, stands) -> tuple:
    """The cell a stored hanging entity hangs by once the game loads it:
    the cell its ``block_pos`` names, where that lies within
    :data:`_BLOCK_POS_REACH` blocks of ``stands`` -- the cell its ``Pos``
    falls in -- and ``stands`` otherwise
    (``BlockAttachedEntity.readAdditionalSaveData``, javap 26.3)."""
    named = _hung_in(tag)
    if named is not None and sum((a - b) ** 2 for a, b in zip(named, stands)) \
            < _BLOCK_POS_REACH ** 2:
        return named
    return stands


def _one_square(ident: str, tag) -> bool:
    """Whether a stored hanging entity is a painting one block square: one
    whose ``variant`` names one of
    :data:`~heaton_voxel.craft.contents.PAINTING_VARIANTS`, the game's
    1x1 variants, whose box covers the cell it hangs by and no other
    (``Painting.calculateBoundingBox``, javap 26.3). A variant stored
    inline, one of another size, or none, is not known to be one, and
    :func:`_crowded` gives it the whole :data:`_PAINTING_SPAN`."""
    if ident not in _PAINTINGS:
        return False
    found = tag.get("variant") if hasattr(tag, "get") else None
    return isinstance(found, str) and str(found) in PAINTING_VARIANTS


def _hanging_faces(ident: str, tag) -> str:
    """The way a stored painting or item frame faces, as the game reads
    it: a painting by its ``facing`` byte, south where it holds none, and a
    frame by its ``Facing`` byte, down where it holds none, each value
    wrapped as ``Direction.from2DDataValue`` and ``from3DDataValue`` wrap
    one (javap 26.3)."""
    if ident in _PAINTINGS:
        found = tag.get("facing") if hasattr(tag, "get") else None
        if isinstance(found, int) and not isinstance(found, bool):
            return _FACING_2D[abs(int(found)) % len(_FACING_2D)]
        return "south"
    found = tag.get("Facing") if hasattr(tag, "get") else None
    if isinstance(found, int) and not isinstance(found, bool):
        return FACINGS[abs(int(found)) % len(FACINGS)]
    return "down"


def _crowded(occupants: dict, claim, view) -> list:
    """The faults, frame by frame in cell order, of each hanging entity of
    the world's that an item frame of ``occupants`` (``{cell: Occupant}``)
    would meet, judged both ways (javap 26.3). ``ItemFrame.survives`` asks,
    last, ``canCoexist(true)`` -- that no other hanging entity facing the
    frame's way has a box reaching into the frame's pop box
    (``HangingEntity.canCoexist``, ``Level.hasEntities``) -- and the game
    drops the frame where one does. The world's entity asks it back of the
    frame's own box: a frame of the world's by its own
    ``canCoexist(true)``, unless it is fixed, which ``ItemFrame.survives``
    keeps anywhere; and a painting by ``HangingEntity.survives``, which
    ``Painting`` does not override, and which ends in ``canCoexist(false)``
    over its pop box, its whole box (``HangingEntity.getPopBox``),
    counting any other painting and any hanging entity facing its way --
    the machine's frame among them. Each asks on a count of its own ticks,
    which no save holds, and one that fails is discarded there and then,
    so the other's next ask no longer finds it (``BlockAttachedEntity.tick``,
    ``Entity.setRemoved``): where the two meet the game drops whichever
    fails first, the world's entity or the machine's frame. Either way
    something is lost, so a frame that would meet one is refused as a frame
    that would fall is: refuse rather than damage, both ways. The same
    cells answer both: a frame's boxes -- its pop box, and the box it
    is given, a whole block square round a map rather than three quarters
    (``ItemFrame.createBoundingBox``) -- lie inside its own cell, a
    sixteenth deep against the side it hangs on, and a painting's box
    covers whole cells of the face it hangs on, a sixteenth deep against
    it (``Painting.calculateBoundingBox``), so a frame and a painting
    facing one way meet, either way, where the painting covers the frame's
    cell, and two frames facing one way where they hang in one cell
    (``AABB.intersects`` is strict); facing other ways, neither counts the
    other -- but for a painting of the machine's, below.

    One standing in the machine's ``claim``, by the cell its ``Pos`` falls
    in, is what stands in its cells, judged there; the world's beside it
    are read here, through ``view``, where their ``Pos`` falls within
    :data:`_HANGING_REACH` of the claim -- each a painting, an item frame
    or a glow item frame (the game's ``HangingEntity`` classes are
    ``Painting`` and ``ItemFrame``, ``GlowItemFrame`` among it, javap
    26.3), hung where the game hangs it (:func:`_hangs_by`) and facing as
    it reads it (:func:`_hanging_faces`). A painting's box is as large as
    its variant, which nothing here sizes past one block square: one facing the frame's way
    against the face the frame hangs on meets it where it hangs by the
    frame's own cell, and may reach it from as far as
    :data:`_PAINTING_SPAN` -- refused too, since what it does there is not
    known -- but for one stored showing a variant of
    :data:`~heaton_voxel.craft.contents.PAINTING_VARIANTS`, one block
    square, whose box covers its own cell alone (:func:`_one_square`).
    Entity storage that cannot be read raises its ``NBTError``.

    A painting of the machine's, one block square, asks the same
    ``canCoexist(false)`` over its own box, which counts any other painting
    whichever way it faces, and any hanging entity facing its way (javap
    26.3). So a frame of the world's meets it as it meets a frame of the
    machine's, facing its way and hung in its cell; and a painting of the
    world's meets it facing its way as above, or facing across it -- a
    quarter turn from it -- where that painting's box, a sixteenth deep
    against a side of the machine's cell, covers that cell, the corner of
    the two boxes overlapping: hung by the machine's cell, or by a cell
    beside it in that side's plane within :data:`_PAINTING_SPAN`, refused
    too for a variant nothing here sizes, since it may reach the cell; one
    block square, hung by a cell beside it, only touches the cell. One
    facing it, against the other side of the cell, only touches its box,
    and ``AABB.intersects`` is strict."""
    frames = sorted(cell for cell, occupant in occupants.items()
                    if occupant.hangs)
    if not frames:
        return []
    low = tuple(min(cell[i] for cell in claim) - _HANGING_REACH
                for i in range(3))
    high = tuple(max(cell[i] for cell in claim) + _HANGING_REACH
                 for i in range(3))
    hanging = []
    for ident, x, y, z, tag in view.entities(low, high):
        if ident not in _PAINTINGS and ident not in _FRAMES:
            continue
        stands = (math.floor(x), math.floor(y), math.floor(z))
        if stands in claim:
            continue
        hanging.append((ident, (x, y, z), _hangs_by(tag, stands),
                        _hanging_faces(ident, tag), _one_square(ident, tag)))
    faults = []
    for cell in frames:
        occupant = occupants[cell]
        facing = occupant.facing
        painting = occupant.kind in _PAINTINGS
        puts = f"where the machine puts its {occupant.describe()}"
        for ident, where, anchor, faces, square in hanging:
            if ident not in _PAINTINGS:
                if faces != facing or anchor != cell:
                    continue
                over = f"hung in {cell}, {puts}"
                if painting:
                    drops = ("where the two meet the game drops whichever "
                             "asks first, the item frame or the machine's "
                             "painting, each for another hanging entity "
                             "facing its way (ItemFrame.survives, "
                             "HangingEntity.survives)")
                else:
                    drops = ("the game drops an item frame another hanging "
                             "entity facing its way meets "
                             "(ItemFrame.survives)")
            else:
                if faces != facing and not (painting
                                            and faces != OPPOSITE[facing]):
                    continue
                axis = 0 if faces in ("east", "west") else 2
                if anchor[axis] != cell[axis]:
                    continue
                across = sum((c - a) * step for c, a, step
                             in zip(cell, anchor, _CCW_STEP[faces]))
                up = cell[1] - anchor[1]
                low_span, high_span = _PAINTING_SPAN
                if faces != facing:
                    face = (f"against the {OPPOSITE[faces]} side of "
                            f"{cell}, a quarter turn from the face the "
                            f"machine's {_entity_word(occupant)} there hangs "
                            f"on")
                else:
                    face = (f"against the face the machine's "
                            f"{_entity_word(occupant)} in {cell} hangs on")
                if across == 0 and up == 0:
                    over = (f"hung by {cell}, {puts}" if faces == facing
                            else f"hung by {cell} {face}, {puts}")
                elif (not square and low_span <= across <= high_span
                      and low_span <= up <= high_span):
                    over = (f"hung by {anchor} {face}, and may reach over "
                            f"it -- a painting is as large as its variant, "
                            f"up to 16 blocks a side, which nothing here "
                            f"reads")
                else:
                    continue
                if painting:
                    drops = ("where the two meet the game drops whichever "
                             "asks first, each painting for another "
                             "painting meeting it (HangingEntity.survives)")
                else:
                    drops = (f"where the two meet the game drops whichever "
                             f"asks first, the painting or the machine's "
                             f"{_entity_word(occupant)}, each for another "
                             f"hanging entity facing its way "
                             f"(HangingEntity.survives, ItemFrame.survives)")
            faults.append(f"{_called(ident)} hangs at {_at(*where)}, facing "
                          f"{faces}, {over}: {drops}, and nothing here "
                          f"removes an entity -- move it, or move the "
                          f"machine")
    return faults


def _bordered(occupants: dict, border) -> list:
    """The faults, in cell order, of each item frame of ``occupants``
    (``{cell: Occupant}``) that the world border ``border`` would meet --
    the lower tier's ``WorldBorder`` of the dimension the machine stands
    in, no figure of it NaN and its center one the game reads, as
    :meth:`MachineMixin._border_met` holds it (a NaN figure, or an infinite
    center under an infinite size, would stand a wall at NaN, which no
    whole block holds). ``ItemFrame.survives`` asks first
    ``hasLevelCollision`` of the frame's pop box, which is whether a
    block's collision meets it (:func:`_frames_met`) or the border's
    (``Level.noBorderCollision``), and the game drops a frame either one
    meets (javap 26.3).

    The border's collision is everything past the whole blocks its walls
    stand in (``_plan.border_walls``, the one home of where they stand),
    each low wall floored and each high one ceiled
    (``StaticBorderExtent.updateBox``), and the game asks it of an entity
    near the walls alone: one whose position is within a margin past them
    -- the wider of the box's sides along x and z, or a block, whichever is
    more -- and nearer the nearest wall than twice that
    (``WorldBorder.isInsideCloseToBorder``, ``isWithinBounds``,
    ``getDistanceToBorder``). A frame's pop box lies in its own cell, its
    margin is a block, and its position is the box's center
    (:data:`_POP_BACK`), so the border meets a frame whose cell is past
    those whole blocks while its position is within a block past the
    walls. A frame further out is never asked, and the game keeps it as
    far as the border goes; and a wall running through a frame's own block
    meets nothing, its collision being whole blocks.

    A border standing still is judged where it stands. One stored moving
    -- a lerp time above 0, toward another size -- runs from its stored
    size to that target once the world loads
    (``WorldBorder.applyInitialSettings``, ``MovingBorderExtent``), its
    walls passing through every place between, and at some size on the
    way it meets a frame just where the frame is past the walls at the
    smaller of the two sizes and within a block past them at the larger: a
    larger border holds more, so being past it holds of a frame up to some
    size and being within a block past it from some size on, and on each
    side the second begins a little short of where the first ends -- a
    frame comes within a block of a wall before the wall's whole block
    comes over its cell. Whether the game asks the frame while the two
    meet is a matter of timing, so a frame the moving border would meet is
    refused. A machine's frame is never fixed -- a part refuses one --
    which the game would keep anywhere.

    A painting of the machine's, one block square, is judged the same way
    over its own box, which is its pop box (``HangingEntity.getPopBox``):
    centered as a frame's is, a sixteenth deep, and a whole block across
    (:data:`_PAINTING_WIDTH`, ``Painting.calculateBoundingBox``, javap
    26.3), so its margin is a block as a frame's is. The width is the
    game's, and changes no answer: a frame's box and a painting's lie
    within the one cell across and both edges are judged against whole
    blocks, so either is past a wall just where its cell is, and the
    margin is a block for both."""
    frames = sorted(cell for cell, occupant in occupants.items()
                    if occupant.hangs)
    if not frames:
        return []
    moving = border.lerp_time > 0 and border.lerp_target != border.size
    sizes = (border.size, border.lerp_target) if moving else (border.size,)

    def walls(size: float) -> tuple:
        return border_walls(border.center_x, border.center_z, size)

    small = walls(min(sizes))
    large = walls(max(sizes))
    if moving:
        stands = (f"the world border moves from "
                  f"{_walls_said(walls(border.size))} to "
                  f"{_walls_said(walls(border.lerp_target))} once the world "
                  f"loads, and at some size on the way")
        then = (" if it asks while the border passes, which nothing here can "
                "say -- move the machine clear of where the border moves")
    else:
        stands = f"the world border stands at {_walls_said(small)}, and"
        then = " -- move the machine inside the border"
    faults = []
    for cell in frames:
        occupant = occupants[cell]
        step = _TOWARD[occupant.facing]
        center = tuple(axis + 0.5 + toward * -_POP_BACK
                       for axis, toward in zip(cell, step))
        width = (_PAINTING_WIDTH if occupant.kind in _PAINTINGS
                 else _POP_WIDTH)
        span = tuple(_POP_DEPTH if toward else width for toward in step)
        low = tuple(mid - side / 2 for mid, side in zip(center, span))
        high = tuple(mid + side / 2 for mid, side in zip(center, span))
        x, z = center[0], center[2]
        margin = max(abs(high[0] - low[0]), abs(high[2] - low[2]), 1.0)
        x0, x1, z0, z1 = small
        past = (low[0] < math.floor(x0) or high[0] > math.ceil(x1)
                or low[2] < math.floor(z0) or high[2] > math.ceil(z1))
        near = min(x - x0, x1 - x, z - z0, z1 - z) < margin * 2
        x0, x1, z0, z1 = large
        asked = (x0 - margin <= x < x1 + margin
                 and z0 - margin <= z < z1 + margin)
        if past and near and asked:
            faults.append(f"{stands} the machine's {_entity_word(occupant)} "
                          f"hung in {cell} lies within a block past it, "
                          f"where the game asks an entity of the border's "
                          f"collision (WorldBorder.isInsideCloseToBorder): "
                          f"the game drops {_dropped(occupant)} that "
                          f"collision meets (HangingEntity.hasLevelCollision)"
                          f"{then}")
    return faults


def _presence(occupants: dict, beings: dict, tracked=()) -> dict:
    """``{cell: "already" | "write" | "taken"}``: what :meth:`MachineMixin.
    machine`'s check 6 finds in the cell of each entity of the machine
    (``occupants``, ``{cell: Occupant}``) among what stands in its claim
    (``beings``, :func:`~.standing._beings`) -- ``"already"`` where exactly
    one entity of its id stands there as the rule stands it, an item frame
    facing its way and hung there by its ``block_pos``, whatever it holds;
    ``"write"`` where none of its id stands there; and ``"taken"``
    otherwise, which check 9 refuses, since nothing here removes an
    entity.

    A track's cart (``tracked``, :func:`~.standing._track_carts`) is read
    off its whole track and never its rule's cell alone: ``"already"`` where
    one cart of its id rests in either stop, wherever in the stop's cell,
    ``"write"`` where none stands on the track, and ``"taken"`` otherwise
    -- one mid-trip, moving or carrying a passenger, or more than one --
    which check 9 refuses in words of its own."""
    found: dict = {}
    for track_cart in tracked:
        found[track_cart.track.cart] = (
            "already" if track_cart.pose in ("home", "other")
            else "write" if track_cart.pose == "none" else "taken")
    for cell, occupant in occupants.items():
        if cell in found:
            continue
        mine = [being for being in beings.get(cell, ())
                if being.ident == occupant.kind]
        if not mine:
            found[cell] = "write"
        elif len(mine) == 1 and _as_ruled(mine[0], occupant):
            found[cell] = "already"
        else:
            found[cell] = "taken"
    return found


#: How :meth:`MachineResult.describe` says where a track's cart stood at
#: the write, by its ``carts`` word.
_CART_WORDS = {
    "written": "cart: written at {stop}, its stop",
    "left at its stop": "cart: found at rest at {stop}, its stop, and left "
                        "as it stands",
    "left at its other stop": "cart: found at rest at {stop}, its other "
                              "stop, and left as it stands",
}


def _carts_said(tracked) -> tuple:
    """:attr:`MachineResult.carts` off check 9's reading of each track
    (``tracked``, :func:`~.standing._track_carts`), which refused every
    pose but these three."""
    said = []
    for track_cart in tracked:
        if track_cart.pose == "none":
            said.append((track_cart.track.cart, "written"))
        elif track_cart.pose == "home":
            said.append((track_cart.track.cart, "left at its stop"))
        else:
            said.append((track_cart.carts[0].cell, "left at its other stop"))
    return tuple(said)


def _water_aspects(placed, found) -> list:
    """What :meth:`MachineMixin.machine` names as not judged of the placed
    circuit's water, for a circuit holding a stream or a bubble column
    alone, never a fault: below ``run``, ``equivalent`` and ``tiled`` --
    ``found`` is the :class:`~.proof.Proof` it was written at -- the ride
    (:data:`_RIDE_ASPECT`); at every proof, each chunk border the box of
    its ride crosses -- its water cells and the cell over each hopper an
    items net starts from, where the ride ends whether or not that cell
    holds water (a bubble lift's is a dry cell over its hopper) -- once a
    border and in order, ``x`` before ``z`` (:data:`_WATER_BORDER_ASPECT`).
    Where the ride is a body's -- an ``entity_in`` port or catches and no
    items net, or a quarry named (``Circuit.quarry``) whatever its nets --
    both say what rides instead of an item
    (:data:`_BODY_RIDE_ASPECT`, :data:`_BODY_BORDER_ASPECT`). Empty for any
    other circuit. Reads only the circuit."""
    if not any(part.kind in _SETTLED_KINDS for part in placed.parts):
        return []
    body = bool(placed.quarry) or (
        (bool(placed.catches)
         or any(port.kind == "entity_in" for port in placed.ports.values()))
        and not any(net.kind == "items" for net in placed.nets))
    ride_words = _BODY_RIDE_ASPECT if body else _RIDE_ASPECT
    border_words = _BODY_BORDER_ASPECT if body else _WATER_BORDER_ASPECT
    said = [] if found.level in _TRUSTED else [ride_words]
    ride = [placed.world_cell(part.at) for part in placed.parts
            if part.kind in _WATER_KINDS]
    hoppers = {part.at for part in placed.parts if part.kind == "hopper"}
    ride += [placed.world_cell((x, y + 1, z)) for net in placed.nets
             if net.kind == "items" for x, y, z in net.sources
             if (x, y, z) in hoppers]
    return said + [border_words.format(axis=axis, at=at)
                   for axis, at in _chunk_borders(ride)]


def _flood_aspects(placed, found) -> list:
    """What :meth:`MachineMixin.machine` names as not judged of the water
    the placed circuit's dispensers lay, never a fault: the flood
    (:data:`_FLOOD_ASPECT`), once, for a circuit with a dispenser holding
    a water bucket, below ``run``, ``equivalent`` and ``tiled`` --
    ``found`` is the :class:`~.proof.Proof` it was written at -- where the
    game has run the layout and its scenario's flood is the proof. Empty
    for any other circuit. Reads only the circuit."""
    if found.level in _TRUSTED:
        return []
    for part in placed.parts:
        if (part.kind == "dispenser" and part.contents is not None
                and any(stack.item == WATER_BUCKET
                        for _, stack in part.contents.items)):
            return [_FLOOD_ASPECT]
    return []


def _track_aspects(placed) -> list:
    """What :meth:`MachineMixin.machine` names as not judged of the placed
    circuit's tracks and stalls, whatever its proof and never a fault: each
    chunk border the rails of one of its tracks cross, once a border and
    in order, ``x`` before ``z`` (:data:`_TRACK_BORDER_ASPECT`), and a
    cart a player logged out riding (:data:`_LOGGED_OUT_ASPECT`), for a
    machine with a track that is no bin -- a bin's hopper cart
    (``placed.world_bins()``) is ridden by nobody; what its
    villagers offer and what comes for them (:data:`_OFFERS_ASPECT`,
    :data:`_COMERS_ASPECT`), for one with a stall. Reads only the
    circuit."""
    found = []
    tracks = placed.world_tracks()
    if tracks:
        borders = sorted({border for track in tracks
                          for border in _chunk_borders(track.rails)})
        found += [_TRACK_BORDER_ASPECT.format(axis=axis, at=at)
                  for axis, at in borders]
        bins = set(placed.world_bins())
        if any(track.cart not in bins for track in tracks):
            found.append(_LOGGED_OUT_ASPECT)
    if placed.world_stalls():
        found += [_OFFERS_ASPECT, _COMERS_ASPECT]
    return found


def _track_faults(track_cart) -> list:
    """What :meth:`MachineMixin.machine`'s check 9 refuses of a track's cart
    (a :class:`~.standing._TrackCart`): one cart of its id mid-trip --
    between its stops, moving, or carrying a passenger -- and two or more
    on one track; nothing for one at rest in either stop, or none, which
    the write leaves or writes."""
    track = track_cart.track
    if track_cart.pose in _TRIP_WORDS:
        (being,) = track_cart.carts
        stops = ("its stop" if len(track.stops) == 1 else "one of its stops")
        return [f"{_called(being.ident)} stands at {_at(*being.where)} on "
                f"the machine's track, mid-trip -- "
                f"{_TRIP_WORDS[track_cart.pose]}: its cart is left only at "
                f"rest in {stops}, {_stops_words(track)}, and nothing here "
                f"removes an entity or judges a trip -- let it come to rest "
                f"there, or move the machine"]
    if track_cart.pose == "many":
        where = ", ".join(_at(*being.where) for being in track_cart.carts)
        run = _track_words(track)[len("its "):]
        return [f"{len(track_cart.carts)} carts stand on the machine's "
                f"{run}, at {where}: a track holds one cart, and nothing "
                f"here removes an entity -- take all but one away, or move "
                f"the machine"]
    return []


def _stall_crowded(cell, crowd) -> str:
    """What :meth:`MachineMixin.machine`'s check 9 refuses of a stall at
    ``cell`` holding more than one villager (``crowd``, each a
    :class:`~.standing._Being`): a stall holds one, in words of its own
    and never as a stranger in the claim."""
    where = ", ".join(_at(*being.where) for being in crowd)
    return (f"{len(crowd)} villagers stand in the machine's stall at {cell}, "
            f"at {where}: a stall holds one villager, and nothing here "
            f"removes an entity -- take all but one away, or move the "
            f"machine")


def _contents_written(cell, want, tile, value, version, *,
                      exact: bool) -> list:
    """The faults, if any, of the block entity ``tile`` stored at ``cell``
    -- under ``want``, of its type -- that the machine wrote holding
    ``value``, its chunk at ``version``: with ``exact``, its stored text,
    less the position a paste supplies, against ``value`` rendered at that
    version, as the write left it; otherwise ``Contents.read`` of it
    against ``value``, as play may leave it but for what it holds."""
    if exact:
        stored = TagCompound((key, held) for key, held in tile.items()
                             if key not in _POSITION)
        try:
            rendered = value.nbt(version)
        except (NBTError, TypeError) as error:
            return [f"{cell}: its {want.name} holds what nothing here renders "
                    f"at DataVersion {version}: {error}"]
        if to_snbt(stored) == to_snbt(rendered):
            return []
        return [f"{cell}: its {want.name} holds {to_snbt(stored)}, where the "
                f"machine wrote {to_snbt(rendered)}"]
    try:
        found = Contents.read(tile, version)
    except (NBTError, TypeError) as error:
        return [f"{cell}: its block entity holds what this library does not "
                f"read at DataVersion {version}: {error}"]
    if found == value:
        return []
    return [f"{cell}: its {want.name} holds {found.describe()}, where the "
            f"machine has {value.describe()}"]
