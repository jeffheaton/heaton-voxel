"""The static signal model: what the game's own redstone code says of a plan
laid over a world, worked out without running the game.

Fifteen families are modeled, each by its block's own class
(:data:`FAMILIES`): dust (``RedstoneWireBlock``), the repeater, the
standing and the wall redstone torch, the redstone lamp, the lever, the
comparator, the hopper, the dispenser and the dropper (whose own class is a
family's, shadowing the dispenser's it extends), the piston and the sticky
piston (``PistonBaseBlock``), the trapdoor (``TrapDoorBlock``: the iron
trapdoor, the wooden ones and the four waxed copper ones; the four copper
trapdoors that are not waxed, each stage of which but the oxidized one
weathers on a random tick, have ``WeatheringCopperTrapDoorBlock`` for their
own class and stay unjudged, as the copper chests do), the note block
(``NoteBlock``), the powered rail and the activator rail
(``PoweredRailBlock``: ``powered`` is a neighbor signal or a chain of
powered rails of its own block in line, :func:`rail_chain`) and the plain
rail (``RailBlock``); the detector rail is not judged: its power is the
carts on it, and no rule here builds one yet. Five containers are
judged at rest beside them, each by its own class too, in a table of their
own (:data:`CONTAINER_RESTS`: the chest, the barrel, the furnace, the
smoker and the blast furnace), so no block whose classes hold
``ChestBlock`` without being a chest -- the trapped chest, the copper
chests -- is ever taken for one; and so are a piston's arm and a moving
piston, which read no signal, in a third table (:data:`ARM_RESTS`), and the
observer and the daylight detector, which read none either, in a fourth
(:data:`SENSOR_RESTS`): an observer at rest whatever its neighbors, but for
one stored powered, which nothing clears once written into a chunk, and a
detector whose power is the sky's and the clock's, which the model takes as
the world's and names, never judges; and the TNT, which reads a signal and
is no family, in a table of its own (:data:`CHARGE_RESTS`): at rest where
no neighbor signal reaches it, and primed where one does, its next update
taking the block away for an entity nothing here follows -- a signal being
all it reads, so fire beside it, an explosion or a burning projectile,
which prime it too, are no part of its rest. Every other
block takes part only as
the generated facts record it
(:func:`~heaton_voxel.craft.block_facts.mechanics` and
:func:`~heaton_voxel.craft.block_facts.facts`): the signal it gives each
way, weak and strong, whether it conducts, whether dust joins it, and what
dust stands on and climbs.

**Local power** is the game's ``SignalGetter``, an interface of default
methods that ``Level`` and ``ServerLevel`` override none of, ported line
by line: :func:`emission` (a block state's ``getSignal``), :func:`strong`
(``getDirectSignal``), :func:`signal` (``SignalGetter.getSignal``: a
conductor hands on the strongest strong power reaching it),
:func:`strong_into` (``getDirectSignalTo``), :func:`power_into`
(``getBestNeighborSignal``, or with ``for_wire=True`` the wire's own
``getBlockSignal``, which asks it with every dust silenced),
:func:`powered` (``hasNeighborSignal``, also named
:func:`has_neighbor_signal`) and :func:`control_input`
(``getControlInputSignal``, what a diode takes from beside it).

**The wire** is ``RedstoneWireBlock`` and its default evaluator:
:func:`wire_side` and :func:`wire_sides` (``getConnectingSide`` and
``getConnectionState``: which ways dust points, which decides what it
powers), :func:`incoming_wire` and :func:`wire_target`
(``getIncomingWireSignal`` and ``calculateTargetStrength``: the power one
neighbor update gives it) and :func:`settle_wires`, the one power every
dust of a region comes to, whatever order the game updates it in.

**The other families' inputs** are their blocks' own methods:
:func:`diode_input`, :func:`alternate`, :func:`locked` and
:func:`prioritized` (a diode's input, side input, lock and tick priority,
``DiodeBlock``, ``RepeaterBlock`` and ``ComparatorBlock``), :func:`torch_fed`
(what the block a torch stands or hangs on gives it) and :func:`survives`
(``canSurvive``, by the generated footing). A lamp is lit by
:func:`powered`, a hopper locked by it, a trapdoor opened by it -- its
``open`` and ``powered`` set to it wherever its ``powered`` is not, so one a
hand opened rests open while nothing powers it -- a note block's
``powered`` set to it, sounding its note where the signal rises and the
cell over it is air or its instrument a head's, its
``instrument`` the one the blocks above and below give it (a head over it,
else the block under it), and a dispenser or a dropper fired by it at its
own cell or the cell above it; a lever reads nothing.

**The container arithmetic** is the game's own, with no world in it:
:func:`container_strength` is what a comparator reads of a container
(``AbstractContainerMenu.getRedstoneSignalFromContainer``: each filled
slot's count over its stack's size, summed in slot order, over the
container's slots, stepped by ``Mth.lerpDiscrete``), every operation
rounded to float32 as the game's ``float`` is -- exact arithmetic is not
the game's, and reads a level higher wherever float32 lands just under a
step -- and :func:`least_count` is the fewest items of one kind, filled
slot by slot, that read a level.

**Analog signals** are what a comparator reads of the block behind it
(:func:`analog_signal`, ``getAnalogOutputSignal``): the generated number
where the state alone says, and otherwise the block's rule
(:data:`ANALOG_RULES`): the container formula over what its block entity
holds as the game loads it (the view's ``stored_items``), a chest's
pairing and its blocked test, a copper bulb's light. A block entity the
plan does not carry is the fresh one the game makes the first time
anything asks for it, empty; one the model cannot read is an
:class:`Unknown`, never a guess.

**The comparator** is its block's own methods: :func:`comparator_output`
(``calculateOutputSignal``), :func:`turns_on` (``shouldTurnOn``),
:func:`stored_output` (``getOutputSignal``, its block entity's
``OutputSignal``, which is also what a powered comparator gives),
:func:`comparator_tick` (``refreshOutputState``) and
:func:`comparator_reads` (the cells its input reads past its rear
signal). **Entities are never guessed**: wherever the game asks the level
for entities -- an item frame past a comparator's conductor, a cat
sitting on a chest, a cart a hopper would use or an item it would pick
up -- an entity standing within a block there makes the answer an
:class:`Unknown`.

**One update, and rest**: a machine is at rest when no block changes
without a stimulus. :func:`next_update` is what one round of updates
does to a cell of the fifteen families, the five containers, the arm, the
moving piston, the observer, the daylight detector or the TNT -- a shape
update from each side (``updateShape``) and a
neighbor update (``handleNeighborChanged``) -- as an :class:`Update`, the
state it comes to included, the block entity where the update changes it,
and what a report must say of the cell beyond it (:attr:`Update.note`);
:func:`rest_state` judges every cell of a plan by it into a
:class:`RestReport`: a :class:`RestFault` for each cell that would
change, or that no update changes and the game would never leave so (a
piston extended with no arm before it, ``"headless"``; a moving piston,
``"moving"``; an observer stored powered, ``"stuck"``; a TNT a signal
reaches, ``"primed"``), a :class:`Jammed`
for each powered piston held back by what
stands before it -- at rest by the game, and named, never passed over --
and an :class:`Unjudged` for each cell no rule here judges
(:func:`considered`: every other source, reader or analog block) and for
each daylight detector, whose power is the world's, never a
yes or no. A piston's neighbor update sends a block event
(``("event", n, facing)``, ``checkIfExtend``), which is a change; an
unpowered observer's shape update from the side it watches schedules its
pulse (:attr:`Update.watch`), which only a change of that cell sends, a
stimulus. :func:`ticker` says which of their block entities tick by
themselves (the one exception to rest: a hopper moves items, and nothing
here follows what it moves; a detector re-reads the sky every 20 game
ticks where its dimension has one).

**The power view** (:func:`power_level`) prints the one number a cell
shows: dust its power, a source the most it gives, a reader what reaches
it, a conductor the strong power it hands on. :func:`output_sides` is
where a block could give a signal at all.

**Steady state and nets.** :func:`settle` brings the families among some
cells to rest, some cells held at a state (a lever thrown), round by round
-- a comparator's output carried from round to round as its block entity
would hold it (:attr:`Settled.outputs`) -- and names an :class:`Unknown`
wherever no rest can be named: a loop through a torch, a repeater or a
comparator it disturbs, a lock that moves while it settles, a comparator
reading a container whose contents a hopper moves or a dispenser's firing
stirs -- a hopper beside a cell not read or an entity counted as moving its
own -- a cell that would break, a circuit still changing after its rounds,
whatever reads an observer whose watched cell settles otherwise than it
stands at rest, which fires: a pulse is play, which nothing here follows,
and whatever stands on, hangs on or joins a trapdoor the settling opens or
shuts, or joins what stands or hangs on one, read again with it moved and
unknown where it reads otherwise. :func:`rest_states` is the states a
machine is written in, :func:`rest_outputs` the outputs from 0 to 15 its
comparators are written with, or a refusal. :func:`reach` settles a circuit
again with each :class:`Driver` of each :class:`Trial` thrown, and compares
every load's reading -- a lamp lit, a hopper locked, a dispenser triggered,
a comparator powered, a trapdoor open: :func:`unreached`, in the writer's
form, gives a :class:`Finding` for each declared load no lever reaches and
for whatever it could not try. A daylight detector is a source it tries
too, at its other reading (:func:`other_reading`): power 1, the weakest
night, where it is written at 0, and 0 otherwise.

**Item routes.** :func:`item_container` is the container a hopper finds
at a cell (``HopperBlockEntity.getContainerAt``): a block's, a double
chest's two halves as one, a composter's, or none, an entity where the
game looks for a container entity unknown. :func:`item_routes` reads a
circuit's hoppers at rest -- an enabled one pushes into the container it
faces and pulls from the one above it -- and follows a declared item
net's items from its sources: a sink none of them reach is
``"unreached"``, items pushed out of the machine ``"escape"``, items
pulled into the net from outside it ``"join"``, a container the items
reach and cannot leave toward a sink ``"strands"`` them, and a route
through a container whose slots take items by side (a furnace, a shulker
box, a composter) or past an entity is named, not judged;
:func:`unreached_items` is its writer's form.

**The piston's ports.** :func:`quasi_powered` is
``PistonBaseBlock.getNeighborSignal``, what powers a piston, its reach past
its own cell included; a piston at rest is extended only where it is
powered, and a powered one is retracted at rest only where its structure
does not resolve (it is jammed). ``isPushable`` and ``PistonStructureResolver`` are
ported here line for line as private functions, ``_pushable`` and
``_structure`` (the resolver itself the class ``_Resolver``, its
``reorderListAtCollision`` a method of its own), because the piston's own
rest rule asks the resolver before it extends and this module stands below
:mod:`~heaton_voxel.craft.motion`, which gives them their public names
(``motion.pushable``, ``motion.structure``) and owns everything built on
them. :data:`PISTONS`, :data:`ARM` and :data:`MOVING` are the ids they
name.

Conventions:

* A cell is ``(x, y, z)``; a side is one of :data:`SIDES`, the game's
  ``Direction.values()`` order. A malformed cell or side is an
  ``NBTError`` naming it.
* A signal function names the emitter's cell and ``toward``, the side of
  it the receiver is on: ``signal(view, lamp, "east")`` is what the block
  at ``lamp`` gives the cell east of it. The game names the receiver's
  view instead -- ``SignalGetter.getSignal(pos, direction)`` is the block
  at ``pos`` as the cell at ``pos.relative(direction.getOpposite())`` sees
  it -- so the game's direction is ``OPPOSITE[toward]``, everywhere.
* A value is an ``int`` 0..15 -- or more, for what a comparator reads of
  a container whose stacks hold more than their size, and what it computes
  from that -- a ``bool``, a ``BlockState`` or an :class:`Unknown`.
  Nothing returns ``None`` for a cell it could not read:
  where the game would read something the model cannot -- a chunk not
  generated, a signal that reads a block entity -- the answer is an
  :class:`Unknown` saying why, which refuses to be a number. Each function
  reads cells where, and in the order, the ported method reads them, so an
  :class:`Unknown` stands only where the game would have read something,
  and a known answer that dominates it (a known 15 in a maximum, a known
  signal in "is anything powering it") is given as known.
* States are read through the view, which reads them as the game loads
  them (:func:`~heaton_voxel.craft._plan.loads_as`): complete, a retired
  name the block it became, an id the game lacks air. The game's identity
  tests (``is(Blocks.REDSTONE_WIRE)``, ``is(Blocks.REDSTONE_BLOCK)``) are
  made by exact id, as the game makes them.
* A view is a :class:`~heaton_voxel.craft._plan.PlanView`: the signal
  functions read its ``state``, ``why`` and ``experimental``, the
  comparator, the containers and the item routes its ``block_entity``,
  ``block_entity_why``, ``stored_items`` and ``entities``,
  :func:`rest_state` its ``cells`` where none are given, and
  :func:`settle` lays cells over it with ``with_cells``. A view that keeps
  a ``seen`` list is told every place the model asks it for entities, as
  ``(kind, cell)``: the game's class asked for and the low corner of the
  box asked about. Every public function refuses a view whose world runs
  the experimental redstone (:class:`~heaton_voxel.craft.errors.Refused`):
  its dust follows another evaluator, which nothing here ports.
* Nothing writes, schedules or ticks; every sweep over cells runs in
  sorted cell order, so an answer never depends on the order of a set.
* A report says what it read and what it did not judge, and ends saying
  that nothing here has run it (D7): only a verdict of the game's says a
  machine ran.

Not promised: tick timing and pulse widths; the order updates spread in
(the default evaluator walks a ``HashSet``); torch burnout; inputs an
entity drives, and any entity a block's rule asks the level for -- an
item frame, a cat on a chest, a minecart a hopper would use, an item it
would pick up; random
ticks; block events; the experimental evaluator; what a hopper moves, a
dispenser or a dropper fires and a furnace burns, which their block
entities do over time -- how many items, in what order, how fast, and
whether a container is full; a route into or out of a container whose
slots take items by side; a double or a waterlogged chest's rest; a block
entity of another type than its block holds; anything in a chunk not
read; what a piston's travel moves, which :mod:`~heaton_voxel.craft.motion`
answers; what a daylight detector will read, and an observer's pulse and
anything else timed; any block but the fifteen families, the five containers,
the arm, the moving piston, the observer and the daylight detector, which a
later phase names rather than judges quietly; a trapdoor's sound and the
game event it sends as it opens or shuts, which a sculk sensor hears, and
what the game does to a block standing on, hanging on or joining a trapdoor
that moves as a circuit settles, which :func:`settle` names as unknown; a
note block's note, its sound and the game event it sends as it sounds,
which a sculk sensor hears, and the pitch a hand tunes it to.
"""

from __future__ import annotations

import itertools
import math
import struct
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from ..blocks import AIR_BLOCKS, BlockState
from ..nbt import NBTError, TagByte, TagCompound, TagInt, TagLong, TagShort
from ._plan import _cell, _game_id, loads_as
from .block_facts import (
    FACES,
    MAX_PUSH_DEPTH,
    SIGNAL_MAX,
    WIRE_SIDES,
    WORLD,
    Facts,
    Mechanics,
    analog_of,
    block_entity_of,
    classes_of,
    facts,
    family_of,
    footing,
    instrument_of,
    mechanics,
    works_above_note_block,
)
from .block_registry import BLOCK_IDS, properties_of
from .errors import Refused

if TYPE_CHECKING:  # pragma: no cover
    from ._plan import PlanView

__all__ = [
    "Unknown",
    "known",
    "SIDES",
    "STEP",
    "OPPOSITE",
    "HORIZONTAL",
    "CLOCKWISE",
    "FAMILIES",
    "CONTAINER_RESTS",
    "ANALOG_RULES",
    "ROUTED_CONTAINERS",
    "WIRE",
    "container_strength",
    "least_count",
    "analog_signal",
    "emission",
    "strong",
    "signal",
    "strong_into",
    "power_into",
    "powered",
    "control_input",
    "wire_side",
    "wire_sides",
    "incoming_wire",
    "wire_target",
    "settle_wires",
    "alternate",
    "locked",
    "diode_input",
    "prioritized",
    "torch_fed",
    "survives",
    "comparator_output",
    "turns_on",
    "stored_output",
    "comparator_tick",
    "comparator_reads",
    "ticker",
    "Update",
    "Unjudged",
    "next_update",
    "RestFault",
    "RestReport",
    "rest_state",
    "considered",
    "power_level",
    "output_sides",
    "Settled",
    "settle",
    "rest_states",
    "rest_outputs",
    "Driver",
    "Trial",
    "Reach",
    "Finding",
    "ReachReport",
    "worked",
    "other_reading",
    "other_pages",
    "reach",
    "unreached",
    "ItemContainer",
    "item_container",
    "ItemRoute",
    "RouteReport",
    "item_routes",
    "unreached_items",
    "quasi_powered",
    "PISTONS",
    "ARM",
    "MOVING",
    "ARM_RESTS",
    "SENSOR_RESTS",
    "LECTERN_RESTS",
    "BULB_RESTS",
    "CHARGE_RESTS",
    "Jammed",
    "rail_chain",
    "has_neighbor_signal",
]


# --------------------------------------------------------------------------
# The compass and the families
# --------------------------------------------------------------------------

#: The six sides of a cell, in the game's ``Direction.values()`` order:
#: :data:`~heaton_voxel.craft.block_facts.FACES` itself.
SIDES: tuple[str, ...] = FACES

#: The unit step to the neighbor on each side: north is ``-z``, east ``+x``.
STEP = MappingProxyType({
    "down": (0, -1, 0), "up": (0, 1, 0),
    "north": (0, 0, -1), "south": (0, 0, 1),
    "west": (-1, 0, 0), "east": (1, 0, 0),
})

#: Each side's opposite (``Direction.getOpposite``).
OPPOSITE = MappingProxyType({
    "down": "up", "up": "down",
    "north": "south", "south": "north",
    "west": "east", "east": "west",
})

#: The four sides a dust has, in ``WIRE_SIDES``' order without its climb.
HORIZONTAL: tuple[str, ...] = tuple(side for side in WIRE_SIDES if side is not None)

#: The next horizontal side clockwise seen from above
#: (``Direction.getClockWise``): north, east, south, west, and round.
CLOCKWISE = MappingProxyType({
    "north": "east", "south": "west", "west": "north", "east": "south",
})

#: The fifteen families, by their block's own class (``classes_of(name)[0]``):
#: in 26.3 each of the first ten classes makes exactly one block --
#: ``redstone_wire``, ``repeater``, ``redstone_torch``,
#: ``redstone_wall_torch``, ``redstone_lamp``, ``lever``, ``comparator``,
#: ``hopper``, ``dispenser`` and ``dropper`` -- ``PistonBaseBlock``
#: makes two, the piston and the sticky piston, which one rule judges (its
#: ``isSticky`` field changes only what a retraction pulls, javap, 26.3),
#: and ``TrapDoorBlock`` the iron trapdoor, the wooden ones and the four
#: waxed copper ones, which one rule judges (``neighborChanged`` 0-129 and
#: ``updateShape`` 0-51, javap, 26.3; the block set type changes only
#: whether a hand opens one). Only the wall torch, the dropper and the four
#: copper trapdoors that are not waxed hold one among their classes without it
#: being their own: the wall torch's own class extends the torch's, and the
#: dropper's the dispenser's, overriding none of its rest methods (javap,
#: 26.3), so each is judged by its own class and the dropper by the
#: dispenser's rule; ``WeatheringCopperTrapDoorBlock``, the own class of
#: the trapdoors that are not waxed (each stage but the oxidized one
#: weathers on a random tick), is no family, so they stay unjudged, as the
#: copper chests do beside the chest. ``NoteBlock`` makes the
#: note block alone (``neighborChanged``, ``updateShape`` and
#: ``setInstrument``, javap, 26.4). ``PoweredRailBlock`` makes two, the
#: powered rail and the activator rail, which one rule judges
#: (``updateState`` and ``findPoweredRailSignal``, javap, 26.4: the chain
#: reads rails of the block it starts from alone, so neither carries the
#: other's power), and ``RailBlock`` the plain rail; the detector rail's
#: own class, ``DetectorRailBlock``, is no family, so it stays unjudged:
#: its power is the carts on it, which nothing here follows, and no rule
#: here builds one yet. The piston's arm and a moving piston read no signal
#: and are no family (:data:`ARM_RESTS`); the TNT reads one and is no family
#: either, judged at rest in a table of its own (:data:`CHARGE_RESTS`), so
#: that these fifteen stand as every pin of them holds them.
FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp",
    "LeverBlock": "lever",
    "ComparatorBlock": "comparator",
    "HopperBlock": "hopper",
    "DispenserBlock": "dispenser",
    "DropperBlock": "dropper",
    "PistonBaseBlock": "piston",
    "TrapDoorBlock": "trapdoor",
    "NoteBlock": "note",
    "PoweredRailBlock": "powered rail",
    "RailBlock": "rail",
})

#: The containers judged at rest beside the families, by their block's own
#: class, in a table of their own and never in :data:`FAMILIES`: the trapped
#: chest and the eight copper chests hold ``ChestBlock`` among their classes
#: without it being their own, and each of them stays unjudged, naming its
#: phase, rather than being judged as a chest. Their rules read off what
#: each declares (javap, 26.3): ``ChestBlock.updateShape`` pairs a single
#: chest with a half beside it that points back at it, and ``ChestBlock``
#: declares no ``neighborChanged``; ``BarrelBlock`` and
#: ``AbstractFurnaceBlock`` declare neither, so only a scheduled tick or a
#: block entity's ticker changes one -- the barrel's tick only rechecks its
#: lid once a player opened it, and a furnace's ticker burns only what it
#: is lit by, or holds fuel and input for.
CONTAINER_RESTS = MappingProxyType({
    "ChestBlock": "chest",
    "BarrelBlock": "barrel",
    "FurnaceBlock": "furnace",
    "SmokerBlock": "smoker",
    "BlastFurnaceBlock": "blast furnace",
})

#: The piston's arm and a moving piston, judged at rest by their block's
#: own class, in a table of their own and never in :data:`FAMILIES`:
#: neither reads a signal (``block_facts.family_of`` is None for both), so
#: nothing that reads the families as the signal families sees them.
#: ``PistonHeadBlock`` breaks at a shape update from its base's side
#: unless that base fits it or is a moving piston facing its way
#: (``updateShape`` 0-49, ``canSurvive`` 0-69, javap, 26.3);
#: ``MovingPistonBlock`` declares no ``updateShape`` and no
#: ``neighborChanged``, and is a travel in progress, never a machine at
#: rest.
ARM_RESTS = MappingProxyType({
    "PistonHeadBlock": "piston arm",
    "MovingPistonBlock": "moving piston",
})

#: The observer and the daylight detector, judged at rest by their block's
#: own class, in a table of their own and never in :data:`FAMILIES`, for the
#: arm's reason: neither reads a signal (``block_facts.family_of`` is None
#: for both), so nothing that reads the families as the signal families
#: sees them. ``ObserverBlock`` declares no ``neighborChanged``, and its
#: ``updateShape`` (0-53) only schedules its pulse, from the side it faces
#: and while it is unpowered with no tick scheduled; a ``powered`` stored
#: with no tick is cleared by nothing once it stands (``onPlace`` 0-84
#: clears it only as the block is placed, which a chunk loaded is not).
#: ``DaylightDetectorBlock`` declares no ``updateShape`` and no
#: ``neighborChanged``: its block entity's ticker
#: sets its ``power`` from the sky light and the clock every 20 game ticks
#: (``tickEntity`` 0-19, ``updateSignalStrength`` 0-147), which is the
#: world's (javap, 26.3).
SENSOR_RESTS = MappingProxyType({
    "ObserverBlock": "observer",
    "DaylightDetectorBlock": "daylight detector",
})

#: The lectern, judged at rest by its block's own class, in a table of its
#: own and never in :data:`FAMILIES`: it reads no signal
#: (``block_facts.family_of`` is None), and gives one only while a page
#: turns. ``LecternBlock`` declares no ``updateShape`` and no
#: ``neighborChanged`` (javap, 26.3), so no update changes it; a page
#: turned powers it and schedules a tick 2 on (``signalPageChange``,
#: ``changePowered``), and that tick (``tick`` 0-14) is what clears
#: ``powered``. Stored powered with no tick scheduled, as a write into a
#: chunk leaves it, nothing ever clears it: a fault no update makes
#: (``"stuck"``), as an observer stored powered is. What a comparator
#: reads of it is :data:`ANALOG_RULES`' ``"lectern"``.
LECTERN_RESTS = MappingProxyType({
    "LecternBlock": "lectern",
})

#: The copper bulb, judged at rest by its block's own class, in a table of
#: its own and never in :data:`FAMILIES` (``block_facts.family_of`` names
#: none for it): ``CopperBulbBlock``, the own class of the four waxed
#: bulbs. ``CopperBulbBlock`` declares no ``updateShape``; its
#: ``neighborChanged`` (and ``onPlace``) run ``checkAndFlip`` on a server
#: level, which does nothing where ``hasNeighborSignal`` is its
#: ``powered``, and otherwise, where the signal rises, cycles ``lit`` --
#: a flip, play -- and sets ``powered`` to the signal (javap, 26.3). So a
#: bulb is at rest where its ``powered`` is what reaches it, whatever its
#: ``lit`` says. The four that are not waxed have
#: ``WeatheringCopperBulbBlock`` for their own class (each stage but the
#: oxidized one weathers on a random tick), which is no rest here, so they
#: stay unjudged at rest, as the copper trapdoors that are not waxed do;
#: a settle follows every bulb's signal alike (:func:`_settle_kind`).
BULB_RESTS = MappingProxyType({
    "CopperBulbBlock": "bulb",
})

#: The TNT, judged at rest by its block's own class, in a table of its own
#: and never in :data:`FAMILIES`, so that the fifteen stand as they are
#: pinned: ``TntBlock``, the own class of ``minecraft:tnt`` alone. It reads
#: a signal (``block_facts.family_of`` names it) and gives none. Its
#: ``onPlace`` (0-36) and ``neighborChanged`` (0-23) each ask
#: ``hasNeighborSignal`` of its cell and, where that is true and ``prime``
#: answers true -- which it does where the world's game rule
#: ``tnt_explodes`` is on, as by default -- remove the block, a primed
#: entity in its place; it declares no ``updateShape`` (javap, 26.4). So it
#: is at rest where no neighbor signal reaches its cell, and where one does
#: its next update takes it away, a fault no rest has (``"primed"``). The
#: entity ``prime`` makes, its fall and its blast, are play, which nothing
#: here follows; the world's ``tnt_explodes`` is the writer's to read.
#: Nor is a signal all that primes one: fire beside it does, at its burn
#: check (``FireBlock.checkBurnOut`` 99-119 calls ``TntBlock.prime``, and
#: the TNT is flammable; lava sets fire beside it in turn), as do an
#: explosion (``wasExploded``) and a burning projectile
#: (``onProjectileHit``), javap 26.4. None of them is a signal, and this
#: rule reads none of them: what stands beside a charge is the writer's
#: surroundings check, never this table's.
CHARGE_RESTS = MappingProxyType({
    "TntBlock": "tnt",
})

#: What a comparator reads of a block whose analog signal reads the world,
#: by a class found anywhere in its block's chain (javap, 26.3, each
#: ``getAnalogOutputSignal``): ``"container"`` where it is
#: ``getRedstoneSignalFromBlockEntity`` of the block entity at the cell, the
#: container formula (``HopperBlock``, ``DispenserBlock``, ``BarrelBlock``,
#: ``ShulkerBoxBlock``, ``AbstractFurnaceBlock``, ``BrewingStandBlock``, each
#: 0-8); ``"chest"``, the formula over what ``ChestBlock.getContainer``
#: combines (0-11), which the trapped chest and the copper chests inherit,
#: overriding neither it nor ``combine``; ``"bulb"``, 15 where the copper
#: bulb at its own cell is lit (``CopperBulbBlock`` 0-26); and
#: ``"lectern"``, where the state says ``has_book`` (``LecternBlock`` 0-23:
#: 0 without it), ``LecternBlockEntity.getRedstoneSignal`` of the block
#: entity at the cell -- 14 with no book, and otherwise ``floor(14 f) + 1``
#: in float32, ``f`` the page over the pages less one, or 1 for a book of
#: one page or none (:func:`_lectern_reading`). The decorated pot
#: reads the plain formula too, but keeps its stack under ``item``, not
#: ``Items``, so it is among the blocks with no rule here
#: (:data:`_ANALOG_UNRULED`).
ANALOG_RULES = MappingProxyType({
    "HopperBlock": "container",
    "DispenserBlock": "container",
    "BarrelBlock": "container",
    "ShulkerBoxBlock": "container",
    "AbstractFurnaceBlock": "container",
    "BrewingStandBlock": "container",
    "ChestBlock": "chest",
    "CopperBulbBlock": "bulb",
    "LecternBlock": "lectern",
})

#: The classes whose analog signal reads the world and no rule here
#: follows, each with the phase that brings one (the phase
#: :func:`_phase_of` names for its blocks, which ``tests/test_redstone.py``
#: holds equal): a chiseled bookshelf's slots, a
#: crafter's, a jukebox's disc, a decorated pot's stack, a shelf's, a
#: sculk sensor's last vibration, a command block's success count, a
#: detector rail's cart and a creaking heart's state. A game update that
#: gives another block an analog signal that reads the world fails
#: ``tests/test_redstone.py`` by name until it is ruled or named here.
_ANALOG_UNRULED = MappingProxyType({
    "ChiseledBookShelfBlock": 4,
    "CommandBlock": 4,
    "CrafterBlock": 4,
    "CreakingHeartBlock": 4,
    "DecoratedPotBlock": 4,
    "DetectorRailBlock": 4,
    "JukeboxBlock": 4,
    "SculkSensorBlock": 4,
    "ShelfBlock": 4,
})

#: The containers a hopper's route runs through with no slot rule, by a
#: class found anywhere in the block's chain: every slot of each takes any
#: item from any side and gives any to any side, none of them being a
#: ``WorldlyContainer``. A furnace's slots are sided, and a route into or
#: out of one is not judged.
ROUTED_CONTAINERS = ("HopperBlock", "ChestBlock", "BarrelBlock", "DispenserBlock")

#: Dust, by the id the game's identity test names (``Blocks.REDSTONE_WIRE``).
WIRE = "minecraft:redstone_wire"

#: The block a diode's side input reads as 15 whatever faces it
#: (``getControlInputSignal``'s ``Blocks.REDSTONE_BLOCK``).
_REDSTONE_BLOCK = "minecraft:redstone_block"

#: For each side a receiver stands on, where the game's direction
#: (``OPPOSITE[toward]``) sits in a signal record.
_ASKED = MappingProxyType({side: FACES.index(OPPOSITE[side]) for side in SIDES})
#: Each side with its step and its opposite, in ``SIDES`` order.
_AROUND = tuple((side, STEP[side], OPPOSITE[side]) for side in SIDES)
#: Where ``Mechanics.connects`` answers for dust on a side, and for dust a
#: step up or down (the climb check, ``shouldConnectTo(getter, pos)``).
_JOINS = MappingProxyType({side: WIRE_SIDES.index(side) for side in HORIZONTAL})
_CLIMB = WIRE_SIDES.index(None)


# --------------------------------------------------------------------------
# A value the model cannot give
# --------------------------------------------------------------------------


class Unknown:
    """A value the model cannot give: never a number, never read as 0.

    Where the game would read something the model cannot -- a cell in a
    chunk nobody generated, a trapped chest's signal, which reads its
    block entity, an entity where the game looks for an item frame -- the
    answer is one of these, saying why (a comparator's block entity is
    read, and is one of these only for an output outside 0 to 15, a block
    entity of another type or one not read). It knows only the bounds the
    value lies within, ``low`` and ``high`` (``0 <= low < high <= 15``; a
    yes or no is ``0..1``, and a point would be a known value, so the two
    are never equal), the reasons in plain words, and the cells it came
    from. A signal is read as 15 wherever it reaches 15 or more, but what
    a comparator reads of a container can pass 15 (stacks held past their
    size), so where a comparator's rule reads an unknown reading, a
    ``high`` of 15 stands for 15 or more (:func:`_span`).

    It refuses to be read as a number: ``bool()``, ``int()``, ``float()``,
    an index, ``<``, ``<=``, ``>``, ``>=``, ``+`` and ``-`` raise
    ``TypeError`` -- ask :func:`known` first. Two are equal when all four
    fields are, and an :class:`Unknown` never equals an ``int`` or a
    ``bool``. It is a value: it cannot be changed once made.
    """

    __slots__ = ("reasons", "cells", "low", "high")

    reasons: tuple[str, ...]
    cells: tuple[tuple[int, int, int], ...]
    low: int
    high: int

    def __init__(self, reason, *, cells=(), low: int = 0,
                 high: int = SIGNAL_MAX):
        """``reason`` is one reason or several; ``cells`` where the
        unknown came from. ``ValueError`` unless ``0 <= low < high <= 15``
        and at least one reason is given; a reason that is no text is a
        ``TypeError``, and a malformed cell an ``NBTError``."""
        reasons = (reason,) if isinstance(reason, str) else tuple(reason)
        for each in reasons:
            if not isinstance(each, str):
                raise TypeError(f"a reason is text, not {each!r}")
        reasons = tuple(sorted({each for each in reasons if each}))
        if not reasons:
            raise ValueError("an Unknown says why it is one: give a reason")
        if (type(low) is not int or type(high) is not int
                or not 0 <= low < high <= SIGNAL_MAX):
            raise ValueError(
                f"an Unknown lies between two bounds, 0 <= low < high <= "
                f"{SIGNAL_MAX}, not {low!r}..{high!r}: a point is a known "
                f"value")
        put = object.__setattr__
        put(self, "reasons", reasons)
        put(self, "cells", tuple(sorted({_cell(cell) for cell in cells})))
        put(self, "low", low)
        put(self, "high", high)

    @property
    def reason(self) -> str:
        """Every reason, joined by ``"; "``."""
        return "; ".join(self.reasons)

    def _refuse(self, *_):
        raise TypeError(f"an Unknown is not a number ({self.reason}): ask "
                        f"redstone.known() first")

    __bool__ = __int__ = __index__ = __float__ = _refuse
    __lt__ = __le__ = __gt__ = __ge__ = _refuse
    __add__ = __radd__ = __sub__ = __rsub__ = _refuse

    def __setattr__(self, name, value):
        raise AttributeError("an Unknown is a value: make another one")

    def __delattr__(self, name):
        raise AttributeError("an Unknown is a value: make another one")

    def __eq__(self, other) -> bool:
        if not isinstance(other, Unknown):
            return False
        return ((self.reasons, self.cells, self.low, self.high)
                == (other.reasons, other.cells, other.low, other.high))

    def __ne__(self, other) -> bool:
        return not self == other

    def __hash__(self) -> int:
        return hash((Unknown, self.reasons, self.cells, self.low, self.high))

    def __reduce__(self):
        return (_unknown, (self.reasons, self.cells, self.low, self.high))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __repr__(self) -> str:
        more = len(self.reasons) - 1
        tail = f" (+{more} more)" if more else ""
        return f"Unknown({self.low}..{self.high}: {self.reasons[0]}{tail})"


def _unknown(reasons, cells, low, high) -> Unknown:
    """An :class:`Unknown` made again from its fields, for pickling."""
    return Unknown(reasons, cells=cells, low=low, high=high)


def known(value) -> bool:
    """Whether ``value`` is known: anything but an :class:`Unknown`."""
    return not isinstance(value, Unknown)


def _merged(unknowns, low: int, high: int) -> Unknown:
    """One :class:`Unknown` between ``low`` and ``high`` holding every
    reason and cell of ``unknowns``."""
    reasons: set[str] = set()
    cells: set = set()
    for each in unknowns:
        reasons.update(each.reasons)
        cells.update(each.cells)
    return Unknown(tuple(reasons), cells=tuple(cells), low=low, high=high)


def _top(*values):
    """The largest of ``values``, the game's ``Math.max``, unknowns kept.

    A known 15 is 15, whatever else is unknown. Otherwise the answer lies
    between the largest of the known values and the lows, and the largest
    of the known values and the highs; a point there is known, and an
    unknown that cannot reach the low bound adds nothing to the reasons.
    """
    best = 0
    unsure = None
    for value in values:
        if isinstance(value, Unknown):
            if unsure is None:
                unsure = [value]
            else:
                unsure.append(value)
        elif value > best:
            best = value
    if unsure is None or best >= SIGNAL_MAX:
        return best
    low = max(best, max(each.low for each in unsure))
    high = max(best, max(each.high for each in unsure))
    if low == high:
        return low
    return _merged([each for each in unsure if each.high > low], low, high)


def _minus_one(value):
    """``max(0, value - 1)``, the power one step of dust loses."""
    if not isinstance(value, Unknown):
        return value - 1 if value > 0 else 0
    low, high = max(0, value.low - 1), max(0, value.high - 1)
    if low == high:
        return low
    return Unknown(value.reasons, cells=value.cells, low=low, high=high)


def _positive(value):
    """Whether ``value > 0``: known where the bounds decide it."""
    if not isinstance(value, Unknown):
        return value > 0
    if value.low > 0:
        return True
    if value.high == 0:
        return False
    return Unknown(value.reasons, cells=value.cells, low=0, high=1)


def _any_positive(values):
    """Whether any of ``values`` is above 0: ``True`` as soon as one is
    known to be, else an unknown yes or no where one might be, else
    ``False``. Read lazily, so a generator stops at the first known yes,
    as the game's ``hasNeighborSignal`` stops reading there."""
    unsure = []
    for value in values:
        decided = _positive(value)
        if decided is True:
            return True
        if isinstance(decided, Unknown):
            unsure.append(decided)
    if unsure:
        return _merged(unsure, 0, 1)
    return False


def _not(value):
    """``not value`` for a yes or no; an unknown one stays as unknown."""
    if isinstance(value, Unknown):
        return value
    return not value


def _maybe(condition: Unknown, value):
    """``value`` where an undecided ``condition`` holds, else 0: what a
    read the game makes only on that condition can give."""
    if not isinstance(value, Unknown):
        if value == 0:
            return 0
        return Unknown(condition.reasons, cells=condition.cells, low=0,
                       high=value)
    return _merged((condition, value), 0, value.high)


def _span(value) -> tuple:
    """``(low, high)`` of a reading a comparator's rule compares: a known
    number twice, an :class:`Unknown`'s bounds -- its ``high`` of 15
    standing for any reading of 15 or more, since what a comparator reads
    of a container can pass 15 and an :class:`Unknown` cannot say how
    far."""
    if isinstance(value, Unknown):
        return value.low, (math.inf if value.high >= SIGNAL_MAX else value.high)
    return value, value


def _greater(a, b):
    """``a > b``: ``True`` or ``False`` where the bounds of the two
    (:func:`_span`) decide it, else an :class:`Unknown` yes or no."""
    a_low, a_high = _span(a)
    b_low, b_high = _span(b)
    if a_low > b_high:
        return True
    if a_high <= b_low:
        return False
    return _merged([v for v in (a, b) if isinstance(v, Unknown)], 0, 1)


def _same(a, b):
    """``a == b``: ``True`` or ``False`` where it is decided, else an
    :class:`Unknown` yes or no. An :class:`Unknown` is no one value, so it
    is never surely equal to anything."""
    if not isinstance(a, Unknown) and not isinstance(b, Unknown):
        return a == b
    a_low, a_high = _span(a)
    b_low, b_high = _span(b)
    if a_high < b_low or b_high < a_low:
        return False
    return _merged([v for v in (a, b) if isinstance(v, Unknown)], 0, 1)


def _one_of(values, conditions=()):
    """What a rule gives where one of ``values`` is its answer and the
    undecided ``conditions`` choose which: the one value where they are
    all one known value, else an :class:`Unknown` spanning them all
    (:func:`_span`, a reading past 15 kept as 15 or more), holding every
    reason among them and the conditions."""
    values = list(values)
    if (not any(isinstance(v, Unknown) for v in values)
            and len(set(values)) == 1):
        return values[0]
    low = min(_span(v)[0] for v in values)
    high = max(_span(v)[1] for v in values)
    high = SIGNAL_MAX if high >= SIGNAL_MAX else int(high)
    low = int(min(low, high - 1))
    return _merged([v for v in values + list(conditions) if isinstance(v, Unknown)],
                   low, high)


# --------------------------------------------------------------------------
# The generated facts, read once a state
# --------------------------------------------------------------------------

_MECHANICS: dict[BlockState, Mechanics] = {}
_FACTS: dict[BlockState, Facts] = {}
_PROPERTIES: dict[BlockState, dict] = {}
_POWER: dict[BlockState, int] = {}
_DIODE: dict[str, bool] = {}


def _mechanics(state: BlockState) -> Mechanics:
    """How ``state`` takes part in a machine, from the generated table."""
    found = _MECHANICS.get(state)
    if found is None:
        found = _MECHANICS[state] = mechanics(state.name, state.properties)
    return found


def _facts(state: BlockState) -> Facts:
    """How ``state`` holds and conducts, from the generated table."""
    found = _FACTS.get(state)
    if found is None:
        found = _FACTS[state] = facts(state.name, state.properties)
    return found


def _properties(state: BlockState) -> dict:
    """``state``'s properties, kept: never to be changed by a reader."""
    found = _PROPERTIES.get(state)
    if found is None:
        found = _PROPERTIES[state] = state.properties
    return found


def _power(state: BlockState) -> int:
    """A dust's stored ``power``."""
    found = _POWER.get(state)
    if found is None:
        found = _POWER[state] = int(_properties(state).get("power", "0"))
    return found


def _dust_power(view, cell, state: BlockState):
    """The power the game reads of the block ``state`` at ``cell`` where it
    reads a dust's power by identity: ``RedstoneWireEvaluator
    .getWireSignal``, a diode's input, a comparator's side. The dust's
    power, and 0 for any other block; unknown for dust whose power a
    settle could not say."""
    if state.name != WIRE:
        return 0
    if view.__class__ is _Unsure:
        unsure = view.unsure.get(cell)
        if unsure is not None:
            return unsure
    return _power(state)


def _is_diode(state: BlockState) -> bool:
    """``DiodeBlock.isDiode``: the block is a ``DiodeBlock`` (a repeater or
    a comparator), by its classes."""
    found = _DIODE.get(state.name)
    if found is None:
        found = _DIODE[state.name] = "DiodeBlock" in classes_of(state.name)
    return found


def _is_dot(state: BlockState) -> bool:
    """``RedstoneWireBlock.isDot``: none of a dust's four sides joined."""
    props = _properties(state)
    return all(props.get(side, "none") == "none" for side in HORIZONTAL)


#: Every dust state the wire rule has built, by its sides and power.
_DUST: dict[tuple, BlockState] = {}


def _dust(north: str, south: str, west: str, east: str, power: str) -> BlockState:
    """The dust state with these sides and this power, complete, its
    properties in name order."""
    key = (north, south, west, east, power)
    found = _DUST.get(key)
    if found is None:
        found = _DUST[key] = BlockState(WIRE, {
            "east": east, "north": north, "power": power, "south": south,
            "west": west})
    return found


def _noun(name: str) -> str:
    """A block id as words, with its article: ``a trapped chest``."""
    words = (name.partition(":")[2] or name).replace("_", " ")
    return ("an " if words[:1] in ("a", "e", "i", "o", "u") else "a ") + words


def _an(text: str) -> str:
    """``text`` with its article, as it is spelled: ``a minecraft:hopper``,
    the words :func:`~heaton_voxel.craft._plan.stored_items` names a block
    entity of another type in."""
    return f"{'an' if text[:1].lower() in 'aeiou' else 'a'} {text}"


def _tag_kind(value) -> str:
    """What a stored tag is, for words that name it: ``a TAG_Byte``."""
    return _an(getattr(value, "tag_name", None) or type(value).__name__)


# --------------------------------------------------------------------------
# What a call is given
# --------------------------------------------------------------------------

_EXPERIMENTAL = (
    "this world runs the experimental redstone (level.dat enables "
    "redstone_experiments): its dust settles by other rules, which this "
    "model does not follow, so nothing here was judged")


def _refuse_experimental(view) -> None:
    """Refuse a view of a world whose redstone this model does not port."""
    if view.experimental:
        raise Refused(_EXPERIMENTAL)


def _side(side) -> str:
    """``side`` if it is one of :data:`SIDES`, else a refusal naming it."""
    if isinstance(side, str) and side in STEP:
        return side
    raise NBTError(f"{side!r} is not a side: a side is one of "
                   f"{', '.join(SIDES)}")


def _horizontal(side) -> str:
    """``side`` if it is one of the four a dust has, else a refusal."""
    if isinstance(side, str) and side in _JOINS:
        return side
    raise NBTError(f"{side!r} is not a side a dust has: those are "
                   f"{', '.join(HORIZONTAL)}")


def _unread(view, cell, high: int = SIGNAL_MAX) -> Unknown:
    """What a cell the view could not read gives: anything up to ``high``,
    for the reason the view gives."""
    return Unknown(view.why(cell) or f"{cell} was not read", cells=(cell,),
                   high=high)


def _dust_at(view, cell):
    """The dust state at ``cell``, an :class:`Unknown` where it was not
    read, or a refusal naming what stands there instead."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if state.name != WIRE:
        raise NBTError(f"{cell} holds {state}, not redstone dust: the wire's "
                       f"rule is asked of dust alone")
    return state


# --------------------------------------------------------------------------
# The container arithmetic: what a comparator reads of a container
# --------------------------------------------------------------------------

#: The most items a stack holds: the stack codec's ``count`` and the
#: ``max_stack_size`` component are each ``intRange(1, 99)`` (javap, 26.3).
#: The game divides a slot's count by ``Container.getMaxStackSize(stack)``,
#: the lesser of the stack's size and the container's own cap, which is 99
#: unless the container overrides it. The jukebox, the lectern, the
#: chiseled bookshelf and the composter cap theirs at 1, and a comparator
#: reads each of them some other way; no container whose reading is this
#: formula overrides it (javap, 26.3) -- the chests, a double chest's
#: ``CompoundContainer`` asking its first half, the barrel, the shulker
#: boxes, the hopper, the dispenser and the dropper, the furnaces, the
#: brewing stand, the decorated pot and the container minecarts -- so each
#: of their slots is read against its stack's own size alone.
_STACK_MOST = 99

#: The most slots a container has: its size is the game's ``int``.
_SLOTS_MOST = 2 ** 31 - 1

#: Where float32 stops counting whole numbers: one more full stack's 1.0
#: added to ``2 ** 24`` rounds back to ``2 ** 24`` (ties to even), so the
#: game's sum of full stacks stands there however many follow.
_SUM_STANDS = 2 ** 24

#: A float32, as the game's ``float`` holds one.
_FLOAT32 = struct.Struct("<f")


def _f32(value: float) -> float:
    """``value`` rounded to the nearest float32, ties to even. One of the
    game's ``float`` operations on two float32 values, worked in double and
    rounded once by this, is exactly the game's: a double's 53 bits are at
    least ``2 * 24 + 2``, so the second rounding never moves the first."""
    return _FLOAT32.unpack(_FLOAT32.pack(value))[0]


def _comparator_level(level) -> int:
    """``level`` if a comparator reads it, else a refusal naming it."""
    if type(level) is not int or not 0 <= level <= SIGNAL_MAX:
        raise NBTError(f"a comparator reads 0..{SIGNAL_MAX}, not {level!r}")
    return level


def _slots(slots) -> int:
    """``slots`` if it is a container's size, else a refusal naming it."""
    if type(slots) is not int or slots < 1:
        raise NBTError(f"a container has at least one slot, not {slots!r}")
    if slots > _SLOTS_MOST:
        raise NBTError(f"a container's size is the game's int, at most "
                       f"{_SLOTS_MOST} slots, not {slots!r}")
    return slots


def _stack_size(size) -> int:
    """``size`` if it is a stack's size, else a refusal naming it."""
    if type(size) is not int or not 1 <= size <= _STACK_MOST:
        raise NBTError(f"a stack holds 1 to {_STACK_MOST} items, not {size!r}")
    return size


def _share(count: int, size: int) -> float:
    """One filled slot's part of the sum, ``(float) count / (float)
    getMaxStackSize(stack)``, in float32: both are whole numbers float32
    holds exactly, so the one rounding is the game's ``fdiv``."""
    return _f32(count / size)


def _strength(total: float, slots: int) -> int:
    """The rest of ``getRedstoneSignalFromContainer`` once its slots are
    summed: ``total / (float) slots``, then ``Mth.lerpDiscrete(total, 0,
    15)``, which is ``Mth.floor(total * 14.0f)`` and one more for anything
    held (javap, 26.3), each operation float32."""
    total = _f32(total / _f32(float(slots)))
    return math.floor(_f32(total * 14.0)) + (1 if total > 0.0 else 0)


def container_strength(stacks, slots) -> int:
    """What a comparator reads of a container of ``slots`` slots holding
    ``stacks``: ``AbstractContainerMenu.getRedstoneSignalFromContainer``
    (javap, 26.3), the game's own arithmetic -- 0 for an empty container,
    15 for a full one, and every level between by how full its slots are.

    ``stacks`` is the container's filled slots in slot order, each a
    ``(count, size)`` pair: ``size`` the stack's own size, its item's or
    its ``max_stack_size`` component's, 1 to 99. The game sums ``(float)
    count / (float) size`` over the slots in order, divides by ``(float)
    slots`` and steps the result with ``Mth.lerpDiscrete``, every
    operation in float32, and so does this. The order is the game's
    because float32 rounds at every step: a double chest's halves summed
    the other way can read another level, and exact arithmetic, which is
    not the game's, reads a level higher wherever float32 lands just under
    a step. A double chest is one container of both halves' slots, summed
    first half first (``CompoundContainer.getItem``), its first the
    ``RIGHT`` half (``ChestBlock.getBlockType``), so its stacks are given
    that half's and then the other's. A count over its stack's size
    counts for what it holds (64 in a stack of 16 adds 4.0, and a
    container of such stacks reads past 15); a count of 0 or less is an
    empty slot and adds nothing (``ItemStack.isEmpty``).

    Refused (``NBTError``): ``slots`` no whole number from 1 to the game's
    int; ``stacks`` no iterable of ``(count, size)`` pairs; more stacks
    than slots; a count that is no whole number, or one over 99, which no
    stack the game loads or holds carries; a size that is no whole number
    from 1 to 99."""
    slots = _slots(slots)
    try:
        given = iter(stacks)
    except TypeError:
        raise NBTError(f"the stacks are (count, size) pairs in slot order, "
                       f"not {stacks!r}") from None
    total = 0.0
    for held, stack in enumerate(given, 1):
        if held > slots:
            raise NBTError(f"more than {slots} stacks for {slots} slots: a "
                           f"slot holds one stack")
        if not isinstance(stack, (tuple, list)) or len(stack) != 2:
            raise NBTError(f"a stack is a (count, size) pair, not {stack!r}")
        count, size = stack
        if type(count) is not int:
            raise NBTError(f"a stack's count is a whole number of items, not "
                           f"{count!r}")
        if count > _STACK_MOST:
            raise NBTError(f"a stack holds 1 to {_STACK_MOST} items, not "
                           f"{count!r}")
        size = _stack_size(size)
        if count > 0:
            total = _f32(total + _share(count, size))
    return _strength(total, slots)


def _filled(count: int, slots: int, stack: int) -> int:
    """:func:`container_strength` of ``count`` items of one kind filled slot
    by slot, ``stack`` to a slot -- ``[(stack, stack)] * full + [(left,
    stack)]`` -- worked without listing the full slots: each adds exactly
    1.0, and float32's sum of ``full`` of them is ``full`` until
    :data:`_SUM_STANDS`, where it stands. ``tests/test_redstone.py`` holds
    it to :func:`container_strength` over the fill itself."""
    full, left = divmod(count, stack)
    total = float(min(full, _SUM_STANDS))
    if left:
        total = _f32(total + _share(left, stack))
    return _strength(total, slots)


def _fewest(level: int, slots: int, stack: int):
    """The least count whose slot-by-slot fill reads ``level`` or more, or
    None where a full container reads less. A binary search: a reading
    never falls as items are added, since an item only raises one slot's
    share, and float32's rounding, like the floor after it, never reverses
    an order."""
    low, high = 0, slots * stack
    if _filled(high, slots, stack) < level:
        return None
    while low < high:
        middle = (low + high) // 2
        if _filled(middle, slots, stack) >= level:
            high = middle
        else:
            low = middle + 1
    return low


def least_count(level, *, slots, stack=64) -> int:
    """The fewest items of one kind a container of ``slots`` slots holds,
    filled slot by slot with ``stack`` to a slot (the item's stack size),
    for a comparator to read ``level`` of it: the least count whose
    :func:`container_strength` is ``level``, and 0 for level 0. A hopper of
    64-stacks reads 2 at 23 items, 3 at 46, 4 at 69 and 15 at 320.

    Refused (``NBTError``), in this order: a level outside 0..15; ``slots``
    no container's size; ``stack`` outside 1..99; and a level no count
    reads, naming the levels every count does. Where a container holds 14
    items or fewer in all, its first item alone reads 2 or more and each
    item moves the reading a level or more, so a hopper of unstackable
    items reads only 0, 3, 6, 9, 12 and 15."""
    level = _comparator_level(level)
    slots = _slots(slots)
    stack = _stack_size(stack)
    if level == 0:
        return 0
    found = _fewest(level, slots, stack)
    if found is not None and _filled(found, slots, stack) == level:
        return found
    readings = sorted({_filled(count, slots, stack) for count in (
        _fewest(each, slots, stack) for each in range(SIGNAL_MAX + 1))
        if count is not None})
    raise NBTError(f"{slots} slots of {stack}-stacks never read {level}: "
                   f"they read {_listed(str(each) for each in readings)}")


# --------------------------------------------------------------------------
# Local power: SignalGetter's defaults
# --------------------------------------------------------------------------


def _world_signal(state: BlockState, cell) -> Unknown:
    """What a block whose signal reads the world gives: unknown, naming it
    (a trapped chest, a jukebox, a test block in 26.3; a comparator's is
    read from its block entity, :func:`_stored_output`) and the phase that
    brings a rule for it (:func:`_phase_of`), the one a rest report names
    it with."""
    what = ("its block entity" if _mechanics(state).block_entity
            else "the world")
    return Unknown(f"{_noun(state.name)} reads {what} for its signal; no "
                   f"rule for it before phase {_phase_of(state)}", cells=(cell,))


def _emitted(view, cell, state: BlockState, toward: str, direct: bool,
             for_wire: bool):
    """What the block ``state`` at ``cell`` gives the cell on its
    ``toward`` side, weak or, ``direct``, strong (``getDirectSignal``): the
    generated record, but dust by the wire's own rule, a comparator's one
    entry that reads the world by its block entity, and any other record
    that read the world unknown. A cell whose play properties a settle
    could not say gives anything toward a side it could give toward."""
    if view.__class__ is _Unsure:
        unsure = view.unsure.get(cell)
        if unsure is not None:
            return _unsure_gives(view, cell, state, toward, direct, for_wire, unsure)
    if state.name == WIRE:
        return _dust_gives(view, cell, state, toward, for_wire)
    record = _mechanics(state)
    value = (record.strong if direct else record.weak)[_ASKED[toward]]
    if value == WORLD:
        if _family(state) == "comparator":
            # DiodeBlock.getSignal (0-23) and ownSignal (0-27): a powered
            # comparator gives what its block entity stores toward the side
            # it faces away from, weak and strong alike (getDirectSignal is
            # its getSignal, 0-8), and its record holds that one entry as
            # read from the world.
            return _stored_output(view, cell, state)
        return _world_signal(state, cell)
    return value


def _emit(view, cell, toward: str, direct: bool, for_wire: bool):
    """:func:`_emitted` for whatever stands at ``cell``."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    return _emitted(view, cell, state, toward, direct, for_wire)


def _signal(view, cell, toward: str, for_wire: bool):
    """``SignalGetter.getSignal`` (0-41): what the block gives, and for a
    conductor the larger of that and the strong power reaching it."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    given = _emitted(view, cell, state, toward, False, for_wire)
    if not _facts(state).conductor:
        return given
    if not isinstance(given, Unknown) and given >= SIGNAL_MAX:
        return given
    return _top(given, _strong_into(view, cell, for_wire))


def _strong_into(view, cell, for_wire: bool):
    """``SignalGetter.getDirectSignalTo`` (0-159): the strongest strong
    signal any of the six neighbors gives ``cell``, below, above, north,
    south, west, east, stopping at a known 15 as the game does."""
    x, y, z = cell
    best = 0
    unsure = None
    for _side_, (dx, dy, dz), back in _AROUND:
        value = _emit(view, (x + dx, y + dy, z + dz), back, True, for_wire)
        if isinstance(value, Unknown):
            unsure = [value] if unsure is None else unsure + [value]
        elif value >= SIGNAL_MAX:
            return value
        elif value > best:
            best = value
    return best if unsure is None else _top(best, *unsure)


def _power_into(view, cell, for_wire: bool):
    """``SignalGetter.getBestNeighborSignal`` (0-68): the strongest signal
    any of the six neighbors gives ``cell``, stopping at a known 15 -- and
    answering 15 there whatever it read (``bipush 15``, 49-51), so a signal
    of more than 15, a comparator's from an over-full container, reaches
    what reads this as 15."""
    x, y, z = cell
    best = 0
    unsure = None
    for _side_, (dx, dy, dz), back in _AROUND:
        value = _signal(view, (x + dx, y + dy, z + dz), back, for_wire)
        if isinstance(value, Unknown):
            unsure = [value] if unsure is None else unsure + [value]
        elif value >= SIGNAL_MAX:
            return SIGNAL_MAX
        elif value > best:
            best = value
    return best if unsure is None else _top(best, *unsure)


def _powered(view, cell):
    """``SignalGetter.hasNeighborSignal`` (0-111): whether any neighbor
    gives ``cell`` a signal, stopping at the first that is known to."""
    x, y, z = cell
    return _any_positive(_signal(view, (x + dx, y + dy, z + dz), back, False)
                         for _side_, (dx, dy, dz), back in _AROUND)


def _control_input(view, cell, toward: str, diodes_only: bool):
    """``SignalGetter.getControlInputSignal`` (0-92)."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if diodes_only:
        if _is_diode(state):
            return _emitted(view, cell, state, toward, True, False)
        return 0
    if state.name == _REDSTONE_BLOCK:
        return SIGNAL_MAX
    if state.name == WIRE:
        return _dust_power(view, cell, state)
    if _mechanics(state).source:
        return _emitted(view, cell, state, toward, True, False)
    return 0


def emission(view: PlanView, cell, toward: str, *, for_wire: bool = False):
    """The weak signal the block at ``cell`` gives the cell on its
    ``toward`` side, before any conducting: the game's
    ``BlockState.getSignal(level, cell, OPPOSITE[toward])``.

    Every block but dust gives its generated record
    (:func:`~heaton_voxel.craft.block_facts.mechanics`). A powered
    comparator, whose record reads the world toward the side it faces
    away from, gives there what its block entity stores
    (:func:`stored_output`), an :class:`Unknown` only for a value outside
    0 to 15, a block entity of another type or one not read; any other
    block whose record read the world -- a trapped chest, a jukebox, a
    test block -- is an :class:`Unknown` naming it. Dust gives its power
    to the block under it, nothing to the cell above, and sideways only
    where the wire's rule (:func:`wire_sides`) points it.
    ``for_wire=True`` asks as ``RedstoneWireBlock.getBlockSignal`` does,
    with the wire's ``shouldSignal`` down: every dust gives 0. An
    :class:`Unknown` where the cell, or what the answer reads, was not
    read.
    """
    _refuse_experimental(view)
    return _emit(view, _cell(cell), _side(toward), False, bool(for_wire))


def strong(view: PlanView, cell, toward: str, *, for_wire: bool = False):
    """The strong signal the block at ``cell`` gives the cell on its
    ``toward`` side -- what powers a conductor through, so that it powers
    its own neighbors: the game's ``BlockState.getDirectSignal``, which is
    ``SignalGetter.getDirectSignal``. Dust gives as strongly as weakly
    (``getDirectSignal`` is its ``getSignal`` with the guard up), and
    nothing with ``for_wire=True``."""
    _refuse_experimental(view)
    return _emit(view, _cell(cell), _side(toward), True, bool(for_wire))


def signal(view: PlanView, cell, toward: str, *, for_wire: bool = False):
    """What the cell on ``cell``'s ``toward`` side receives from it:
    ``SignalGetter.getSignal(cell, OPPOSITE[toward])``. The block's own
    :func:`emission`, and for a conductor the larger of that and
    :func:`strong_into` -- so a block a lever hangs on powers what stands
    beside it, and weak power never goes through a block."""
    _refuse_experimental(view)
    return _signal(view, _cell(cell), _side(toward), bool(for_wire))


def strong_into(view: PlanView, cell, *, for_wire: bool = False):
    """The strongest strong signal any of the six neighbors gives ``cell``:
    ``SignalGetter.getDirectSignalTo``, read below, above, north, south,
    west and east, stopping at 15. What a conductor hands on."""
    _refuse_experimental(view)
    return _strong_into(view, _cell(cell), bool(for_wire))


def power_into(view: PlanView, cell, *, for_wire: bool = False):
    """The strongest signal reaching ``cell`` from its six neighbors:
    ``SignalGetter.getBestNeighborSignal``. With ``for_wire=True`` it is
    ``RedstoneWireBlock.getBlockSignal(level, cell)``, the same question
    asked with every dust silenced, which is the power a dust takes from
    the blocks round it rather than from other dust."""
    _refuse_experimental(view)
    return _power_into(view, _cell(cell), bool(for_wire))


def powered(view: PlanView, cell):
    """Whether any neighbor gives ``cell`` a signal:
    ``SignalGetter.hasNeighborSignal``, what a lamp is lit by. ``True``,
    ``False``, or an :class:`Unknown` yes or no where a neighbor that might
    give one was not read and none is known to give one."""
    _refuse_experimental(view)
    return _powered(view, _cell(cell))


def has_neighbor_signal(view: PlanView, cell):
    """``SignalGetter.hasNeighborSignal`` under its own name: whether any
    neighbor gives ``cell`` a signal, the one question a TNT's ``onPlace``
    and ``neighborChanged`` ask before ``prime`` (javap, 26.4), and the one
    a powered rail's ``updateState`` asks first. The same port as
    :func:`powered`: ``True``, ``False``, or an :class:`Unknown` yes or no
    where a neighbor that might give one was not read and none is known to
    give one."""
    _refuse_experimental(view)
    return _powered(view, _cell(cell))


def control_input(view: PlanView, cell, toward: str, *, diodes_only: bool):
    """What a diode on ``cell``'s ``toward`` side takes from it as a side
    input: ``SignalGetter.getControlInputSignal(cell, OPPOSITE[toward],
    diodes_only)``. With ``diodes_only`` (a repeater's), a repeater's or a
    comparator's strong signal and nothing from any other block; without
    (a comparator's), 15 from a block of redstone, a dust's stored power,
    and a signal source's strong signal."""
    _refuse_experimental(view)
    return _control_input(view, _cell(cell), _side(toward), bool(diodes_only))


# --------------------------------------------------------------------------
# The wire: RedstoneWireBlock and its default evaluator
# --------------------------------------------------------------------------


def _connecting(view, cell, side: str, above_open: bool):
    """``RedstoneWireBlock.getConnectingSide(getter, pos, direction,
    aboveOpen)`` (0-134): ``"up"``, ``"side"`` or ``"none"``.

    Where the cell over the dust is open, dust climbs a block it can stand
    on, or a trapdoor, to dust on top of it -- ``"up"`` where the block's
    face toward the dust is whole, ``"side"`` where it is not. Otherwise
    it joins a block that takes it on that side, and dust a step down past
    a block that does not conduct. The cell over the side is read only
    where the side can be climbed, the cell under it only where the side
    neither joins nor conducts, as the game reads them."""
    x, y, z = cell
    dx, _dy, dz = STEP[side]
    beside_cell = (x + dx, y, z + dz)
    beside = view.state(beside_cell)
    if beside is None:
        return _unread(view, beside_cell)
    record = _mechanics(beside)
    if above_open and record.dust:
        over_cell = (x + dx, y + 1, z + dz)
        over = view.state(over_cell)
        if over is None:
            return _unread(view, over_cell)
        if _mechanics(over).connects[_CLIMB]:
            return "up" if _facts(beside).holds(OPPOSITE[side]) else "side"
    if record.connects[_JOINS[side]]:
        return "side"
    if not _facts(beside).conductor:
        under_cell = (x + dx, y - 1, z + dz)
        under = view.state(under_cell)
        if under is None:
            return _unread(view, under_cell)
        if _mechanics(under).connects[_CLIMB]:
            return "side"
    return "none"


def _side_of(view, cell, side: str, above, above_cell):
    """:func:`_connecting` with the cell over the dust as it was read:
    open unless it conducts. Where it was not read, the side is known only
    if both readings of it give one answer."""
    if above is not None:
        return _connecting(view, cell, side, not _facts(above).conductor)
    open_ = _connecting(view, cell, side, True)
    shut = _connecting(view, cell, side, False)
    if not isinstance(open_, Unknown) and open_ == shut:
        return open_
    return _merged([_unread(view, above_cell)]
                   + [each for each in (open_, shut) if isinstance(each, Unknown)],
                   0, SIGNAL_MAX)


def _fresh(view, cell):
    """``RedstoneWireBlock.getMissingConnections`` (0-120) over a dot: the
    four sides of the dust at ``cell`` worked out afresh, ``{side: "none" |
    "side" | "up"}``, reading the cell over the dust once for whether it is
    open; an :class:`Unknown` where a side cannot be said."""
    x, y, z = cell
    above_cell = (x, y + 1, z)
    above = view.state(above_cell)
    fresh = {side: _side_of(view, cell, side, above, above_cell)
             for side in HORIZONTAL}
    unsure = [each for each in fresh.values() if isinstance(each, Unknown)]
    if unsure:
        return _merged(unsure, 0, SIGNAL_MAX)
    return fresh


def _extended(fresh: dict, was_dot: bool, power: str) -> BlockState:
    """The rest of ``getConnectionState`` (0-241) over the sides ``fresh``
    worked out: a stored dot with nothing joining stays a dot; anything
    else with nothing joining is a cross; one join makes a line through
    the dust; two or more leave the joined sides alone. Read from the
    sides as they were found, before any is changed, as the game reads
    them."""
    north, south = fresh["north"] != "none", fresh["south"] != "none"
    west, east = fresh["west"] != "none", fresh["east"] != "none"
    if was_dot and not (north or south or west or east):
        return _dust("none", "none", "none", "none", power)
    sides = dict(fresh)
    no_north_south = not north and not south
    no_east_west = not east and not west
    if not west and no_north_south:
        sides["west"] = "side"
    if not east and no_north_south:
        sides["east"] = "side"
    if not north and no_east_west:
        sides["north"] = "side"
    if not south and no_east_west:
        sides["south"] = "side"
    return _dust(sides["north"], sides["south"], sides["west"], sides["east"],
                 power)


def _shaped(view, cell, stored: BlockState):
    """``RedstoneWireBlock.getConnectionState(getter, stored, pos)``
    (0-241), over ``getMissingConnections`` (0-120): the dust with every
    side worked out afresh and its power as stored.

    A stored dot with nothing joining stays a dot; anything else with
    nothing joining is a cross; one join makes a line through the dust;
    two or more leave the joined sides alone. An :class:`Unknown` where a
    side cannot be said."""
    fresh = _fresh(view, cell)
    if isinstance(fresh, Unknown):
        return fresh
    return _extended(fresh, _is_dot(stored), _properties(stored).get("power", "0"))


def _dust_gives(view, cell, stored: BlockState, toward: str, for_wire: bool):
    """What dust gives, weak or strong alike (``getSignal`` 0-80,
    ``getDirectSignal`` 0-17): nothing with the guard down or to the cell
    above, its power to the block under it, and sideways its power only
    toward a side its shape (:func:`_shaped`, which reads the world)
    points at -- so a stored dot with nothing joining gives nothing
    sideways."""
    if for_wire or toward == "up":
        return 0
    power = _power(stored)
    if power == 0:
        return 0
    if toward == "down":
        return power
    shape = _shaped(view, cell, stored)
    if isinstance(shape, Unknown):
        return Unknown(shape.reasons, cells=shape.cells, low=0, high=power)
    return power if _properties(shape)[toward] != "none" else 0


def _reads(view, cell):
    """What ``RedstoneWireEvaluator.getIncomingWireSignal`` (0-165) reads
    at the dust at ``cell``, in its order, as ``(at, extra)`` pairs: the
    dust power at ``at`` (``extra`` None); the dust power at ``at`` where
    the undecided ``extra`` holds; or, with ``at`` None, a value already
    worked out (a side nothing could be read at).

    For each side: the power of dust beside it; then past a conductor the
    dust on top of it, unless the cell over this dust conducts too (read
    for each side, as the game reads it); past anything else the dust a
    step down."""
    x, y, z = cell
    above_cell = (x, y + 1, z)
    found = []
    for side in HORIZONTAL:
        dx, _dy, dz = STEP[side]
        beside_cell = (x + dx, y, z + dz)
        beside = view.state(beside_cell)
        if beside is None:
            found.append((None, _unread(view, beside_cell)))
            continue
        found.append((beside_cell, None))
        if _facts(beside).conductor:
            above = view.state(above_cell)
            if above is None:
                found.append(((x + dx, y + 1, z + dz),
                              _unread(view, above_cell, high=1)))
            elif not _facts(above).conductor:
                found.append(((x + dx, y + 1, z + dz), None))
        else:
            found.append(((x + dx, y - 1, z + dz), None))
    return found


def _wire_power_at(view, cell):
    """The dust power at ``cell`` (``getWireSignal``), unknown where it was
    not read."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    return _dust_power(view, cell, state)


def _incoming(view, cell):
    """:func:`incoming_wire` with its arguments checked."""
    values = []
    for at, extra in _reads(view, cell):
        if at is None:
            values.append(extra)
        elif extra is None:
            values.append(_wire_power_at(view, at))
        else:
            values.append(_maybe(extra, _wire_power_at(view, at)))
    return _minus_one(_top(*values))


def _target(view, cell):
    """:func:`wire_target` with its arguments checked."""
    given = _power_into(view, cell, True)
    if not isinstance(given, Unknown) and given >= SIGNAL_MAX:
        return given
    return _top(given, _incoming(view, cell))


def wire_side(view: PlanView, cell, side: str):
    """Which way the dust at ``cell`` meets its ``side``: ``"none"``,
    ``"side"`` or ``"up"`` (climbing a block to dust on top of it), as
    ``RedstoneWireBlock.getConnectingSide(getter, cell, side)`` decides
    it, reading the cell over the dust for whether it is open. An
    :class:`Unknown` where what it reads was not read. ``NBTError`` for a
    cell that holds no dust, or a side a dust does not have."""
    _refuse_experimental(view)
    cell, side = _cell(cell), _horizontal(side)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    x, y, z = cell
    above_cell = (x, y + 1, z)
    return _side_of(view, cell, side, view.state(above_cell), above_cell)


def wire_sides(view: PlanView, cell):
    """The dust at ``cell`` with its four sides as an update from above
    would leave them, and its power as stored: the game's
    ``getConnectionState`` over the dust's stored state.

    It reads one thing of the dust itself, whether it is stored as a dot
    (all four sides ``none``). A stored dot with nothing joining stays a
    dot; anything else with nothing joining is a cross; one join makes a
    line through the dust; two or more leave the joined sides. Power
    plays no part. The state comes back complete, its properties in name
    order; an :class:`Unknown` where a side cannot be said. ``NBTError``
    for a cell that holds no dust."""
    _refuse_experimental(view)
    cell = _cell(cell)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    return _shaped(view, cell, stored)


def incoming_wire(view: PlanView, cell):
    """The power the dust at ``cell`` takes from other dust:
    ``RedstoneWireEvaluator.getIncomingWireSignal``, one less than the most
    any dust it reads holds, and never below 0. It reads dust beside it,
    dust on top of a conductor beside it unless the cell over it conducts
    too, and dust a step down past anything else -- so dust climbs onto
    glass and takes nothing back down off it. Its sides play no part.
    ``NBTError`` for a cell that holds no dust."""
    _refuse_experimental(view)
    cell = _cell(cell)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    return _incoming(view, cell)


def wire_target(view: PlanView, cell):
    """The power the dust at ``cell`` comes to at its next neighbor update:
    ``DefaultRedstoneWireEvaluator.calculateTargetStrength``, 15 where the
    blocks round it give 15 (``getBlockSignal``), else the larger of what
    they give and :func:`incoming_wire`. ``NBTError`` for a cell that holds
    no dust."""
    _refuse_experimental(view)
    cell = _cell(cell)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    return _target(view, cell)


def _spread(start: dict, feeds: dict) -> dict:
    """Dust power from ``start`` until nothing rises: each dust at ``p``
    offers ``p - 1`` to every dust ``feeds`` says reads it, highest first,
    so every cell is handed on once, at the power it ends at."""
    power = dict(start)
    waiting: list[set] = [set() for _ in range(SIGNAL_MAX + 1)]
    for cell, value in power.items():
        waiting[value].add(cell)
    for value in range(SIGNAL_MAX, 0, -1):
        for cell in sorted(waiting[value]):
            if power[cell] != value:
                continue
            for reader in feeds.get(cell, ()):
                if power[reader] < value - 1:
                    power[reader] = value - 1
                    waiting[value - 1].add(reader)
    return power


def _low(value) -> int:
    return value.low if isinstance(value, Unknown) else value


def _high(value) -> int:
    return value.high if isinstance(value, Unknown) else value


def settle_wires(view: PlanView, cells) -> dict:
    """The power every dust among ``cells`` comes to, every other cell held
    as the view holds it: ``{cell: int or Unknown}`` for each dust cell, in
    sorted cell order.

    It is the one fixed point of the game's rule, ``power(w) = max(B(w),
    most power among the dust w reads - 1)`` with ``B(w)`` the power the
    blocks round ``w`` give it (``getBlockSignal``, every dust silenced):
    two fixed points cannot differ, since where the first is highest above
    the second it is above ``B`` and so one below a dust it reads that is
    higher still. The game's evaluator stops when every dust is at its
    target (:func:`wire_target`), so it comes here whatever order it
    updates in. Dust not among ``cells`` keeps its stored power and is
    read at it.

    Where something it reads was not read, the dust it reaches is worked
    out twice, every unknown at its low and then at its high; where the
    two agree the power is known, and elsewhere it is an
    :class:`Unknown` between them, naming what it reaches back to. A cell
    of ``cells`` that could not be read is an :class:`Unknown` saying why;
    one that holds anything but dust is left out.
    """
    _refuse_experimental(view)
    asked = sorted({_cell(cell) for cell in cells})
    region: dict = {}
    answers: dict = {}
    for cell in asked:
        state = view.state(cell)
        if state is None:
            answers[cell] = _unread(view, cell)
        elif state.name == WIRE:
            region[cell] = state

    # What each dust takes from outside the region, at its low and its
    # high; whom it reads inside the region, surely or maybe; and the
    # unknowns that decided any of it, by the dust they fall on.
    low_start: dict = {}
    high_start: dict = {}
    sure_feeds: dict = {}
    every_feed: dict = {}
    unknowns: dict = {}
    for cell in region:
        given = _power_into(view, cell, True)
        found = [given] if isinstance(given, Unknown) else []
        low, high = _low(given), _high(given)
        for at, extra in _reads(view, cell):
            if at is not None and at in region:
                every_feed.setdefault(at, []).append(cell)
                if extra is None:
                    sure_feeds.setdefault(at, []).append(cell)
                else:
                    found.append(extra)
                continue
            if at is None:
                value = extra
            elif extra is None:
                value = _wire_power_at(view, at)
            else:
                value = _maybe(extra, _wire_power_at(view, at))
            if isinstance(value, Unknown):
                found.append(value)
            low = max(low, _low(value) - 1)
            high = max(high, _high(value) - 1)
        low_start[cell], high_start[cell] = low, high
        if found:
            unknowns[cell] = found

    lows = _spread(low_start, sure_feeds)
    highs = _spread(high_start, every_feed)
    undecided = [cell for cell in region if lows[cell] != highs[cell]]
    reached: dict = {}
    if undecided:
        # The unknowns each undecided dust reaches back to: every dust an
        # unknown falls on, and every dust that reads one of those, on.
        for origin in sorted(unknowns):
            seen = {origin}
            queue = [origin]
            while queue:
                current = queue.pop()
                reached.setdefault(current, []).extend(unknowns[origin])
                for reader in every_feed.get(current, ()):
                    if reader not in seen:
                        seen.add(reader)
                        queue.append(reader)
    for cell in region:
        if lows[cell] == highs[cell]:
            answers[cell] = lows[cell]
        else:
            answers[cell] = _merged(reached[cell], lows[cell], highs[cell])
    return {cell: answers[cell] for cell in asked if cell in answers}


# --------------------------------------------------------------------------
# The other families' inputs
# --------------------------------------------------------------------------

#: The axis each side lies on, for a repeater's shape update.
_AXIS = MappingProxyType({"down": "y", "up": "y", "north": "z", "south": "z",
                          "west": "x", "east": "x"})

#: Each family's word for itself in a message, by its block's id.
_NOUNS = MappingProxyType({WIRE: "dust"})

_FAMILY: dict[str, str | None] = {}
_FOOTING: dict[BlockState, object] = {}


def _family(state: BlockState) -> str | None:
    """The family of ``state``'s block, by its own class: one of
    :data:`FAMILIES`' words, or None."""
    name = state.name
    if name not in _FAMILY:
        chain = classes_of(name)
        _FAMILY[name] = FAMILIES.get(chain[0]) if chain else None
    return _FAMILY[name]


_REST_KIND: dict[str, str | None] = {}


def _rest_kind(state: BlockState) -> str | None:
    """The container ``state``'s block is judged as at rest, by its own
    class: one of :data:`CONTAINER_RESTS`' words, or None -- a trapped
    chest's own class is not the chest's, though its chain holds it."""
    name = state.name
    if name not in _REST_KIND:
        chain = classes_of(name)
        _REST_KIND[name] = CONTAINER_RESTS.get(chain[0]) if chain else None
    return _REST_KIND[name]


_ARM_REST: dict[str, str | None] = {}


def _arm_rest(state: BlockState) -> str | None:
    """The word :data:`ARM_RESTS` judges ``state``'s block by, by its own
    class: ``"piston arm"``, ``"moving piston"``, or None."""
    name = state.name
    if name not in _ARM_REST:
        chain = classes_of(name)
        _ARM_REST[name] = ARM_RESTS.get(chain[0]) if chain else None
    return _ARM_REST[name]


_SENSOR_REST: dict[str, str | None] = {}


def _sensor_rest(state: BlockState) -> str | None:
    """The word :data:`SENSOR_RESTS` judges ``state``'s block by, by its own
    class: ``"observer"``, ``"daylight detector"``, or None."""
    name = state.name
    if name not in _SENSOR_REST:
        chain = classes_of(name)
        _SENSOR_REST[name] = SENSOR_RESTS.get(chain[0]) if chain else None
    return _SENSOR_REST[name]


_LECTERN_REST: dict[str, str | None] = {}


def _lectern_rest(state: BlockState) -> str | None:
    """The word :data:`LECTERN_RESTS` judges ``state``'s block by, by its
    own class: ``"lectern"``, or None."""
    name = state.name
    if name not in _LECTERN_REST:
        chain = classes_of(name)
        _LECTERN_REST[name] = LECTERN_RESTS.get(chain[0]) if chain else None
    return _LECTERN_REST[name]


_BULB_REST: dict[str, str | None] = {}


def _bulb_rest(state: BlockState) -> str | None:
    """The word :data:`BULB_RESTS` judges ``state``'s block by, by its own
    class: ``"bulb"`` for a waxed copper bulb, or None -- one that is not
    waxed has its weathering class for its own."""
    name = state.name
    if name not in _BULB_REST:
        chain = classes_of(name)
        _BULB_REST[name] = BULB_RESTS.get(chain[0]) if chain else None
    return _BULB_REST[name]


_CHARGE_REST: dict[str, str | None] = {}


def _charge_rest(state: BlockState) -> str | None:
    """The word :data:`CHARGE_RESTS` judges ``state``'s block by, by its
    own class: ``"tnt"``, or None."""
    name = state.name
    if name not in _CHARGE_REST:
        chain = classes_of(name)
        _CHARGE_REST[name] = CHARGE_RESTS.get(chain[0]) if chain else None
    return _CHARGE_REST[name]


def _settle_kind(state: BlockState) -> str | None:
    """The rule a settle follows ``state``'s block by: its family's word,
    or ``"bulb"`` for any copper bulb, waxed or not. One that is not waxed
    has no rest rule (:func:`_bulb_rest`), since a random tick weathers it,
    but it flips as a waxed one does: ``WeatheringCopperBulbBlock`` takes
    ``neighborChanged`` and ``checkAndFlip`` from ``CopperBulbBlock``
    (javap, 26.3), and weathering moves neither its ``lit`` nor what a
    comparator reads of it. So a settle follows its signal as it follows a
    waxed one's -- a rising signal a sticky :class:`Unknown` naming it --
    rather than read its light as a constant."""
    family = _family(state) or _bulb_rest(state)
    if family is None and _analog_rule(state) == "bulb":
        return "bulb"
    return family


def _kind_of(state: BlockState) -> str | None:
    """The rule ``state``'s block is judged by: its family's word, else
    the word of the container it is judged as at rest, else the arm's or
    the moving piston's, else the observer's or the daylight detector's,
    else the lectern's or the waxed copper bulb's, else the TNT's, or None.
    No word is in two tables."""
    return (_family(state) or _rest_kind(state) or _arm_rest(state)
            or _sensor_rest(state) or _lectern_rest(state) or _bulb_rest(state)
            or _charge_rest(state))


def _footing_of(state: BlockState):
    """The generated footing of ``state`` (``block_facts.footing``)."""
    found = _FOOTING.get(state)
    if found is None:
        found = _FOOTING[state] = footing(state.name, _properties(state))
    return found


def _named_block(state: BlockState) -> str:
    """A block in a message, with its article: ``dust``, ``a repeater``."""
    return _NOUNS.get(state.name) or _noun(state.name)


def _text(value: bool) -> str:
    """A yes or no as a block property spells it."""
    return "true" if value else "false"


def _at(cell, side: str):
    """The cell on ``cell``'s ``side``."""
    dx, dy, dz = STEP[side]
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz)


def _holds(neighbor: BlockState, side: str, kind: str) -> bool:
    """Whether ``neighbor``, on a block's ``side``, holds it up by
    ``kind``, asked of the face it shows the block: the four kinds the
    families' footings name. ``dust`` is what dust stands on, a
    sturdy top or a hopper (``Mechanics.dust`` bit 1); ``rigid`` a rigid
    top; ``center`` a face sturdy at its middle (``SupportType.CENTER``);
    ``full`` a face sturdy all over (``SupportType.FULL``). Any other kind,
    or a top asked of another face, is refused by name."""
    face = OPPOSITE[side]
    if kind in ("dust", "rigid") and face != "up":
        raise NBTError(f"a {kind} footing is asked of the top of the block "
                       f"under it, not of its {face} face")
    if kind == "dust":
        return bool(_mechanics(neighbor).dust & 1)
    if kind == "rigid":
        return _mechanics(neighbor).rigid
    if kind == "center":
        return _facts(neighbor).holds(face, center=True)
    if kind == "full":
        return _facts(neighbor).holds(face)
    raise NBTError(f"no footing rule read here for {kind!r}: the families "
                   f"stand by dust, rigid, center and full alone")


def _rule_of(cell, state: BlockState) -> tuple:
    """``state``'s footing as ``((side, kind), ...)``; refused where no
    rule here reads it."""
    rule = _footing_of(state)
    if isinstance(rule, str):
        raise NBTError(f"{cell} holds {state}, whose footing no rule here "
                       f"reads: {rule}")
    return rule


def _survives(view, cell, state: BlockState):
    """``BlockState.canSurvive``, by the generated footing: ``True`` where
    it stands anywhere or a side it names holds it, ``False`` where none
    does, and an :class:`Unknown` yes or no where a side that might hold
    it was not read and none known does. A rail of the two families stays
    where :func:`_rail_removed` would not take it at its next neighbor
    update, the rule its own update follows; :func:`survives` asks the
    game's ``canSurvive`` of it."""
    if _family(state) in _RAILS:
        return _not(_rail_removed(view, cell, state))
    rule = _rule_of(cell, state)
    if not rule:
        return True
    unsure = []
    for side, kind in rule:
        at = _at(cell, side)
        neighbor = view.state(at)
        if neighbor is None:
            unsure.append(_unread(view, at, high=1))
        elif _holds(neighbor, side, kind):
            return True
    if unsure:
        return _merged(unsure, 0, 1)
    return False


def _support(cell, state: BlockState):
    """The sides whose shape update asks whether ``state`` survives: those
    its footing names."""
    return tuple(side for side, _kind in _rule_of(cell, state))


def _alternate(view, cell, state: BlockState):
    """``DiodeBlock.getAlternateSignal`` (0-67): the stronger of what the
    blocks on the diode's two sides give it, clockwise from its facing
    first -- a repeater's from a diode alone (``RepeaterBlock
    .sideInputDiodesOnly`` is true), a comparator's from a block of
    redstone, dust and any signal source as well (``DiodeBlock``'s is
    false)."""
    facing = _properties(state)["facing"]
    clockwise = CLOCKWISE[facing]
    diodes_only = _family(state) == "repeater"
    return _top(*(_control_input(view, _at(cell, side), OPPOSITE[side], diodes_only)
                  for side in (clockwise, OPPOSITE[clockwise])))


def _diode_input(view, cell, state: BlockState):
    """``DiodeBlock.getInputSignal`` (0-82): the signal the block at the
    diode's facing gives it, and below 15 the larger of that and the power
    of dust standing there. A repeater's whole input; where a comparator's
    starts (:func:`_comparator_input`)."""
    facing = _properties(state)["facing"]
    at = _at(cell, facing)
    given = _signal(view, at, OPPOSITE[facing], False)
    if not isinstance(given, Unknown) and given >= SIGNAL_MAX:
        return given
    there = view.state(at)
    if there is None:
        return _top(given, _unread(view, at))
    return _top(given, _dust_power(view, at, there))


def _prioritized(view, cell, state: BlockState):
    """``DiodeBlock.shouldPrioritize`` (0-55): whether the block in front of
    the diode, on the side it gives out of, is a diode facing any other
    way than that side."""
    ahead = OPPOSITE[_properties(state)["facing"]]
    at = _at(cell, ahead)
    front = view.state(at)
    if front is None:
        return _unread(view, at, high=1)
    return _is_diode(front) and _properties(front).get("facing") != ahead


def _torch_fed(view, cell, state: BlockState):
    """``RedstoneTorchBlock.hasNeighborSignal`` (0-11), or the wall torch's
    override (0-27): whether the block it stands on, or hangs on, gives it
    a signal."""
    if _family(state) == "torch":
        return _positive(_signal(view, _at(cell, "down"), "up", False))
    facing = _properties(state)["facing"]
    return _positive(_signal(view, _at(cell, OPPOSITE[facing]), facing, False))


def _of_family(view, cell, families: tuple, what: str):
    """The state at ``cell`` if its family -- or the container rule it is
    judged by (:data:`CONTAINER_RESTS`) -- is among ``families``, an
    :class:`Unknown` where it was not read, or a refusal naming what
    stands there."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if _kind_of(state) not in families:
        raise NBTError(f"{cell} holds {state}, not {what}: this rule is asked "
                       f"of {what} alone")
    return state


_REPEATER = ("repeater",)
_DIODES = ("repeater", "comparator")
_COMPARATOR = ("comparator",)
_TORCHES = ("torch", "wall torch")
_FAMILY_WORDS = tuple(FAMILIES.values())

#: The diodes, in a refusal's words.
_DIODE_WORDS = "a repeater or a comparator"


def alternate(view: PlanView, cell):
    """The side input of the repeater or the comparator at ``cell``, as
    ``DiodeBlock.getAlternateSignal`` reads it: the stronger of what the
    blocks on its two sides give it -- a repeater takes one from a
    repeater or a comparator alone, a comparator from dust, a block of
    redstone and any signal source as well. ``NBTError`` for a cell that
    holds neither."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _DIODES, _DIODE_WORDS)
    if isinstance(state, Unknown):
        return state
    return _alternate(view, cell, state)


def locked(view: PlanView, cell):
    """Whether the repeater or the comparator at ``cell`` is locked, as the
    game works it out from the world, whatever a stored ``locked`` says: a
    repeater's side input above 0 (``RepeaterBlock.isLocked``), and never a
    comparator (``DiodeBlock.isLocked`` 0-1, which it does not override).
    ``NBTError`` for a cell that holds neither."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _DIODES, _DIODE_WORDS)
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    if _family(state) == "comparator":
        return False
    return _positive(_alternate(view, cell, state))


def diode_input(view: PlanView, cell):
    """The input of the repeater or the comparator at ``cell``, from the
    block at its ``facing`` (a diode's facing is its input side): the
    repeater's ``DiodeBlock.getInputSignal``, and the comparator's own
    override, which reads what a comparator reads of the block behind it
    or of the block past a conductor there (:func:`analog_signal`).
    ``NBTError`` for a cell that holds neither."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _DIODES, _DIODE_WORDS)
    if isinstance(state, Unknown):
        return state
    if _family(state) == "comparator":
        return _comparator_input(view, cell, state)
    return _diode_input(view, cell, state)


def prioritized(view: PlanView, cell):
    """Whether the repeater or the comparator at ``cell`` schedules its
    tick ahead of the others (``DiodeBlock.shouldPrioritize``): the block
    it gives into is a diode that does not face back at it. ``NBTError``
    for a cell that holds neither."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _DIODES, _DIODE_WORDS)
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _prioritized(view, cell, state)


def torch_fed(view: PlanView, cell):
    """Whether the block the redstone torch at ``cell`` stands on, or hangs
    on, gives it a signal: ``RedstoneTorchBlock.hasNeighborSignal``, the
    wall torch's override for one on a wall. A torch that is fed goes
    dark. ``NBTError`` for a cell that holds no redstone torch."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _TORCHES, "a redstone torch")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _torch_fed(view, cell, state)


#: What :func:`survives` is asked of: the fifteen families, the arm, the
#: observer and the daylight detector.
_SURVIVING = _FAMILY_WORDS + ("piston arm", "observer", "daylight detector")


def survives(view: PlanView, cell):
    """Whether the block at ``cell`` stays where it stands
    (``BlockState.canSurvive``), by its generated footing
    (:func:`~heaton_voxel.craft.block_facts.footing`): dust on a sturdy top
    or a hopper, a repeater or a comparator on a rigid top, a torch on a
    top sturdy at its middle, a wall torch or a lever on a whole sturdy
    face, a lamp, a hopper, a dispenser, a dropper, a piston, a trapdoor,
    a note block, an observer and a daylight detector anywhere (none of the
    last four, nor a class between it and ``BlockBehaviour``, overrides
    ``canSurvive``: javap, 26.3 and 26.4; and each one's generated footing
    is ``()`` in every state);
    and a piston's arm by ``PistonHeadBlock.canSurvive`` (javap, 26.3,
    0-69), whose footing the generated facts leave unmodeled: behind it, a
    piston of its type, extended and facing its way, or a moving piston
    facing its way. ``NBTError`` for a block that is none of the fifteen
    families, no arm, no observer and no daylight detector."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _SURVIVING,
                       "dust, a repeater, a redstone torch, a lamp, a lever, a "
                       "comparator, a hopper, a dispenser, a dropper, a piston, "
                       "a trapdoor, a note block, a powered or an activator "
                       "rail, a rail, a piston arm, an observer or a daylight "
                       "detector")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    if _arm_rest(state) == "piston arm":
        return _arm_held(view, cell, state)
    if _family(state) in _RAILS:
        return _rail_survives(view, cell, state)
    return _survives(view, cell, state)


# --------------------------------------------------------------------------
# What a comparator reads, and the entities the game looks for
# --------------------------------------------------------------------------

#: What the game looks for where a block's rule asks the level for
#: entities, by the class it asks for (its simple name; ``Entity`` where it
#: asks for any): an item frame past a comparator's conductor
#: (``ComparatorBlock.getItemFrame``), a sitting cat on a chest
#: (``ChestBlock.isCatSittingOnChest``) and a container entity a hopper
#: would use (``HopperBlockEntity.getEntityContainer``).
_LOOKED_FOR = MappingProxyType({
    "ItemFrame": "an item frame",
    "Cat": "a sitting cat",
    "Entity": "a container entity",
})


def _entities_near(view, kind: str, cell):
    """Where the game asks the level for entities of ``kind`` in the box of
    ``cell`` (``getEntitiesOfClass``, or ``getEntities`` for any): None
    where no entity stands within a block of ``cell``, else an
    :class:`Unknown` saying so, since what it is -- and whether the game's
    own test would take it -- is not judged. An entity's box reaches a
    cell only from within a block of it, so no frame, cat or cart is
    missed; any other entity there is an unknown that need not have been.
    Entity storage that cannot be read is an :class:`Unknown` saying why.
    ``(kind, cell)`` is told to the view first, where it keeps a ``seen``
    list: the class the game asks for, and the low corner of the box."""
    seen = getattr(view, "seen", None)
    if seen is not None:
        seen.append((kind, cell))
    x, y, z = cell
    try:
        found = view.entities((x - 1, y - 1, z - 1), (x + 1, y + 1, z + 1))
    except NBTError as caught:
        return Unknown(str(caught), cells=(cell,))
    if not found:
        return None
    return Unknown(f"an entity stands within a block of {cell}, where the game "
                   f"looks for {_LOOKED_FOR[kind]}: what it is is not judged "
                   f"before phase 4", cells=(cell,))


def _foreign(cell, state: BlockState, tile):
    """An :class:`Unknown` where the block entity stored at ``cell`` is not
    of the type ``state``'s block holds (``block_entity_of``) -- in the
    words :func:`~heaton_voxel.craft._plan.stored_items` names one by --
    and None where it is."""
    holds = block_entity_of(state.name)
    kind = holds[0] if holds is not None else "no block entity"
    stored = tile.get("id")
    if isinstance(stored, str) and _game_id(str(stored)) == kind:
        return None
    what = (f"is {_an(_game_id(str(stored)))}" if isinstance(stored, str)
            else "has no id")
    return Unknown(f"the block entity at {cell} {what}, and {_an(state.name)} "
                   f"holds {_an(kind)}: what the game makes of that is not "
                   f"judged before phase 4", cells=(cell,))


def _stored_output(view, cell, state: BlockState):
    """``ComparatorBlock.getOutputSignal`` (javap, 26.3, 0-31) of the
    comparator ``state`` at ``cell``: its block entity's ``OutputSignal``,
    which ``ComparatorBlockEntity.loadAdditional`` (0-18) reads with
    ``getIntOr`` -- 0 where it is left out -- and never clamps; 0 where no
    block entity is stored, since the game makes a fresh one the first
    time anything asks the level for it, at 0. An :class:`Unknown` for a
    value that is no int from 0 to 15, for a block entity of another type,
    and where the view says what it answers is not read (its
    ``block_entity_why``: what stands under a plan where the world's chunk
    is not read), which is not taken for none -- in its words. Through a
    settle's view (:class:`_Unsure`), the output the settle has brought
    the comparator to so far, before anything stored."""
    if view.__class__ is _Unsure:
        carried = view.outputs.get(cell)
        if carried is not None:
            return carried
    tile = view.block_entity(cell)
    if tile is None:
        why = view.block_entity_why(cell)
        if why is not None:
            return Unknown(why, cells=(cell,))
        return 0
    foreign = _foreign(cell, state, tile)
    if foreign is not None:
        return foreign
    stored = tile.get("OutputSignal")
    if stored is None:
        return 0
    if isinstance(stored, TagInt):
        if 0 <= stored <= SIGNAL_MAX:
            return int(stored)
        return Unknown(f"the comparator at {cell} stores OutputSignal "
                       f"{int(stored)}, outside 0 to 15: what reads it is not "
                       f"judged", cells=(cell,))
    return Unknown(f"the comparator at {cell} stores OutputSignal as "
                   f"{_tag_kind(stored)}, not a TAG_Int: what reads it is not "
                   f"judged", cells=(cell,))


_ANALOG_NUMBER: dict[BlockState, object] = {}
_ANALOG_RULE: dict[str, str | None] = {}


def _analog_number(state: BlockState):
    """``block_facts.analog_of`` for ``state``: a number, ``WORLD``, or
    None."""
    if state not in _ANALOG_NUMBER:
        _ANALOG_NUMBER[state] = analog_of(state.name, _properties(state))
    return _ANALOG_NUMBER[state]


def _analog_rule(state: BlockState) -> str | None:
    """The rule of :data:`ANALOG_RULES` for ``state``'s block, by the first
    of its classes the table holds, or None."""
    name = state.name
    if name not in _ANALOG_RULE:
        _ANALOG_RULE[name] = next((ANALOG_RULES[simple] for simple in classes_of(name)
                                   if simple in ANALOG_RULES), None)
    return _ANALOG_RULE[name]


def _container_reading(view, cell):
    """``AbstractContainerMenu.getRedstoneSignalFromBlockEntity`` (javap,
    26.3, 0-18) of the container at ``cell``: the container formula
    (:func:`container_strength`) over what it holds as the game loads it
    (the view's ``stored_items``), and an :class:`Unknown` saying why
    where that cannot be said."""
    held = view.stored_items(cell)
    if held is None:
        return Unknown(f"{cell} holds no container a comparator reads",
                       cells=(cell,))
    if held.unread:
        return Unknown(held.unread, cells=(cell,))
    return container_strength([(stack.count, stack.size) for stack in held.stacks],
                              held.slots)


def _chest_connected(props) -> str:
    """``ChestBlock.getConnectedDirection`` (javap, 26.3, 0-35): the side
    a chest's other half stands on, clockwise from its facing for a left
    half and counterclockwise otherwise."""
    clockwise = CLOCKWISE[props["facing"]]
    return clockwise if props["type"] == "left" else OPPOSITE[clockwise]


#: Each half of a double chest's other half (``ChestType.getOpposite``).
_OTHER_HALF = MappingProxyType({"left": "right", "right": "left"})


def _chest_blocked(view, cell):
    """``ChestBlock.isChestBlockedAt`` (javap, 26.3, 0-21) of the chest at
    ``cell``: the block above it conducts (``isBlockedChestByBlock``
    0-17), or a cat sits in the cell above it (``isCatSittingOnChest``
    0-105), which is asked only where the block above does not conduct,
    as the game's ``||`` asks it. ``True``, ``False``, or an
    :class:`Unknown` yes or no."""
    above_cell = _at(cell, "up")
    above = view.state(above_cell)
    if above is None:
        return _unread(view, above_cell, high=1)
    if _facts(above).conductor:
        return True
    cat = _entities_near(view, "Cat", above_cell)
    if cat is None:
        return False
    return Unknown(cat.reasons, cells=cat.cells, high=1)


def _unless_blocked(blocked, reading):
    """What a chest reads, ``reading`` where it is not blocked and 0 where
    it is."""
    if blocked is True:
        return 0
    if blocked is False:
        return reading
    return _one_of((0, reading), (blocked,))


def _double_reading(view, first, second):
    """The container formula over a double chest, the half at ``first``
    first: ``CompoundContainer.getItem`` (javap, 26.3, 0-44) reads the
    first half's slots, then the second's, and the formula sums in slot
    order, which float32 can tell apart."""
    one, two = view.stored_items(first), view.stored_items(second)
    unread = one.unread + two.unread
    if unread:
        return Unknown(unread, cells=(first, second))
    stacks = [(stack.count, stack.size) for stack in one.stacks + two.stacks]
    return container_strength(stacks, one.slots + two.slots)


def _chest_reading(view, cell, state: BlockState):
    """What a comparator reads of a chest of any kind (javap, 26.3:
    ``ChestBlock.getAnalogOutputSignal`` 0-11, over ``getContainer(...,
    false)`` and ``combine`` 0-55 with ``isChestBlockedAt`` as its blocked
    test, then ``DoubleBlockCombiner.combineWithNeigbour`` 0-268, the
    game's spelling). A blocked chest reads 0 whatever block entity is
    stored there: the combiner first asks for the chest's own (0-8, by
    ``BlockEntityType.getBlockEntity``, which gives none for one of
    another type), and none reads 0 as a blocked chest does (10-40), so
    the blocked test is made first -- the block above read, and a cat
    asked for only where it does not conduct. Then a block entity of
    another type at the chest is an :class:`Unknown`, and none stored is
    the fresh one the game makes, so the combining goes on; a single one
    reads itself; a half reads both halves, its ``RIGHT`` half first
    (``getBlockType`` 0-36: ``RIGHT`` is ``FIRST``), where the cell its
    connected side points at holds the same block, a half of the other
    kind facing the same way and not itself blocked (which reads 0, its
    block entity unread, 184-203), and otherwise itself alone. The
    partner's block entity is read as the chest's own is."""
    blocked = _chest_blocked(view, cell)
    if blocked is True:
        return 0
    tile = view.block_entity(cell)
    if tile is not None:
        foreign = _foreign(cell, state, tile)
        if foreign is not None:
            return _unless_blocked(blocked, foreign)
    props = _properties(state)
    if props["type"] == "single":
        return _unless_blocked(blocked, _container_reading(view, cell))
    partner_cell = _at(cell, _chest_connected(props))
    partner = view.state(partner_cell)
    if partner is None:
        return _unless_blocked(blocked, _unread(view, partner_cell))
    other = _properties(partner)
    if (partner.name != state.name or other.get("type") in ("single", props["type"])
            or other.get("facing") != props["facing"]):
        return _unless_blocked(blocked, _container_reading(view, cell))
    partner_blocked = _chest_blocked(view, partner_cell)
    if partner_blocked is True:
        return _unless_blocked(blocked, 0)
    found = view.block_entity(partner_cell)
    if found is not None:
        foreign = _foreign(partner_cell, partner, found)
        if foreign is not None:
            return _unless_blocked(blocked, foreign)
    first, second = ((cell, partner_cell) if props["type"] == "right"
                     else (partner_cell, cell))
    return _unless_blocked(blocked, _unless_blocked(
        partner_blocked, _double_reading(view, first, second)))


def _analog(view, cell, state: BlockState, toward: str):
    """:func:`analog_signal` for the analog block ``state`` at ``cell``,
    asked from its ``toward`` side (which none of the rules here reads)."""
    number = _analog_number(state)
    if number is not None and number != WORLD:
        return number
    rule = _analog_rule(state)
    if rule == "container":
        return _container_reading(view, cell)
    if rule == "chest":
        return _chest_reading(view, cell, state)
    if rule == "bulb":
        if view.__class__ is _Unsure and cell in view.unsure:
            # A bulb the settle flipped, or may have: its light is play.
            flipped = view.unsure[cell]
            return Unknown(flipped.reasons, cells=flipped.cells)
        return SIGNAL_MAX if _properties(state).get("lit") == "true" else 0
    if rule == "lectern":
        return _lectern_reading(view, cell, state)
    what = ("its block entity" if _mechanics(state).block_entity
            else "the world")
    return Unknown(f"{_noun(state.name)} reads {what} for what a comparator "
                   f"reads of it; no rule for it before phase {_phase_of(state)}",
                   cells=(cell,))


#: The most pages a writable book holds: ``WritableBookContent``'s pages
#: codec is ``sizeLimitedListOf(100)`` (``MAX_PAGES``, javap, 26.3), while
#: ``WrittenBookContent.pagesCodec`` is a plain ``listOf()`` with no limit.
#: Past it the codec's error carries the first 100 as its partial value,
#: which the load keeps (``TagValueInput.read`` hands back
#: ``partialValue``): the game read a writable book of 101 pages and one of
#: 115 as 100 (lectern_analog, a development run of 2026-12-03).
_WRITABLE_PAGES = 100

#: The longest page a writable book holds, in UTF-16 units: its page codec
#: is ``Codec.string(0, 1024)`` (``PAGE_EDIT_LENGTH``, javap, 26.3) inside
#: ``Filterable``. A page whose ``raw`` text runs past it is left out of
#: the partial list the load keeps, and one whose ``filtered`` text does
#: keeps its page without it: the game read a writable book of three pages,
#: its first 1,025 units long, as two, and with that length its first
#: page's ``filtered`` text alone, as three (the same run).
_WRITABLE_PAGE_MOST = 1024

#: The longest title a written book holds, in UTF-16 units: its title codec
#: is ``Codec.string(0, 32)`` inside ``Filterable`` (``TITLE_MAX_LENGTH``,
#: javap, 26.3). A ``raw`` title past it fails the content's record with no
#: partial, so the stack loads with no content and the lectern holds no
#: book: the game read one titled 33 units and one titled 40 as none (the
#: same run, and the checker's of that day); a ``filtered`` title past it
#: is dropped, and the book read as it is. Its ``generation`` is
#: ``ExtraCodecs.intRange(0, 3)`` (``MAX_GENERATION``), whose error carries
#: the value as its partial, so the book is read whatever it holds: the game
#: read books of generation 4 and 7 page for page.
_TITLE_MOST = 32

#: The longest written page this reader reads, in UTF-16 units. A written
#: page is a text component whose codec is
#: ``ComponentSerialization.flatRestrictedCodec(32767)``: it refuses a page
#: whose JSON runs past 32767 characters (``GsonHelper.encodesLongerThan``),
#: and what a plain text's JSON comes to depends on its escapes, and what
#: the load keeps of a page refused so no run has shown. A page of 1024
#: units is under that bound however it escapes (six characters a unit at
#: most), so this reader reads no longer one, the length the writable
#: codec takes: a conservative choice of this reader's, not the codec's
#: bound.
_WRITTEN_PAGE_READ = 1024

#: Each book a lectern holds, by its item id: the data component that
#: holds its pages, and the keys that component carries -- those it must
#: and those it may (``WrittenBookContent.CODEC``: ``title`` and ``author``,
#: then ``generation``, ``pages`` and ``resolved`` defaulted;
#: ``WritableBookContent.CODEC``: ``pages`` defaulted).
_BOOKS = MappingProxyType({
    "minecraft:written_book": ("minecraft:written_book_content",
                               frozenset({"title", "author"}),
                               frozenset({"generation", "pages", "resolved"})),
    "minecraft:writable_book": ("minecraft:writable_book_content",
                                frozenset(), frozenset({"pages"})),
})

#: What :func:`_book_pages` answers of a book whose codec refuses it with
#: no partial value, which ``loadAdditional`` -- ``ValueInput.read`` handing
#: back the codec's partial, ``orElse(ItemStack.EMPTY)`` -- loads with no
#: book content: no pages, and no book (``hasBook`` false).
_REFUSED = (0, False)


def _units(text: str) -> int:
    """The length of ``text`` as Java counts a ``String``: UTF-16 units."""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _filterable(value, text) -> bool:
    """Whether ``value`` is a ``Filterable`` as its codec reads it: a bare
    ``text`` value, or ``{raw: text}`` with a ``filtered`` text beside it
    or not; ``text`` tells a text apart."""
    if text(value):
        return True
    if not isinstance(value, dict) or "raw" not in value:
        return False
    return (set(value) <= {"raw", "filtered"}
            and all(text(each) for each in value.values()))


def _raw(value) -> str:
    """The ``raw`` text of a ``Filterable`` :func:`_filterable` has read:
    the bare text, or its ``raw``."""
    return value if isinstance(value, str) else value["raw"]


def _book_pages(book):
    """The pages of the stack a lectern's ``Book`` holds as the game counts
    them once it has loaded it (``LecternBlockEntity.getPageCount``), and
    whether it is a book (``hasBook``), as ``(pages, True)`` -- a writable
    book cut to its first :data:`_WRITABLE_PAGES` and without a page whose
    ``raw`` text runs past :data:`_WRITABLE_PAGE_MOST`, as its codec's
    partial value leaves it; :data:`_REFUSED` where a written book's ``raw``
    title runs past :data:`_TITLE_MOST`, which the game loads as no book;
    or a reason, where the stack is one this model does not read -- a
    written page past :data:`_WRITTEN_PAGE_READ`, a writable book both past
    its pages and holding a page past its length, whose partial no run has
    shown, or a part this reader does not know, which the model does not
    guess at."""
    if not isinstance(book, dict):
        return f"its Book is {type(book).__name__}, not a stack"
    known = {"id", "count", "components"}
    if not set(book) <= known:
        return (f"its Book carries {', '.join(sorted(set(book) - known))}, "
                f"which this reader does not know")
    item = book.get("id")
    if not isinstance(item, str) or _game_id(str(item)) not in _BOOKS:
        return (f"its Book is {item!r}, which is no written or writable book "
                f"this reader knows")
    # The stack codec reads a missing count as 1 and any whole-number tag
    # by its value; a count of anything else is not read here.
    if "count" in book:
        count = book["count"]
        if type(count) not in _WHOLE_TAGS or count != 1:
            return (f"its Book's count is {type(count).__name__} {count!r}, "
                    f"where a lectern holds a whole-number tag of 1")
    component, must, may = _BOOKS[_game_id(str(item))]
    components = book.get("components", {})
    if not isinstance(components, dict) or set(components) != {component}:
        return (f"its Book's components are not {component} alone, which is "
                f"all this reader reads")
    content = components[component]
    if not isinstance(content, dict):
        return f"its Book's {component} is no compound"
    if not must <= set(content) <= must | may:
        return (f"its Book's {component} is not the codec's shape this "
                f"reader knows")
    if "author" in must and not isinstance(content["author"], str):
        return "its Book's author is no text"
    if "title" in must and not _filterable(content["title"],
                                           lambda v: isinstance(v, str)):
        return "its Book's title is no text"
    for key, kind in (("generation", TagInt), ("resolved", TagByte)):
        if key in content and type(content[key]) is not kind:
            return f"its Book's {key} is {content[key]!r}"
    pages = content.get("pages", [])
    if not isinstance(pages, list):
        return "its Book's pages are no list"
    # A written book's page is a text component; this reader takes the
    # plain text form alone, which every book a writer here makes uses.
    if not all(_filterable(page, lambda v: isinstance(v, str)) for page in pages):
        return "a page of its Book is not plain text, which this reader reads"
    if "title" in must:
        if _units(_raw(content["title"])) > _TITLE_MOST:
            return _REFUSED
        longest = max((_units(text) for page in pages
                       for text in ((page,) if isinstance(page, str)
                                    else page.values())), default=0)
        if longest > _WRITTEN_PAGE_READ:
            return (f"a page of its Book runs to {longest} units, past the "
                    f"{_WRITTEN_PAGE_READ} this reader reads of a written book")
        return (len(pages), True)
    kept = [page for page in pages if _units(_raw(page)) <= _WRITABLE_PAGE_MOST]
    if len(pages) > _WRITABLE_PAGES and len(kept) < len(pages):
        return (f"its Book holds {len(pages)} pages, past the {_WRITABLE_PAGES} "
                f"the writable codec takes, and a page past the "
                f"{_WRITABLE_PAGE_MOST} units it takes, and what the game "
                f"keeps of both is not judged")
    return (min(len(kept), _WRITABLE_PAGES), True)


def _lectern_reading(view, cell, state: BlockState):
    """``LecternBlockEntity.getRedstoneSignal`` (javap, 26.3) of the lectern
    at ``cell``, which ``LecternBlock.getAnalogOutputSignal`` gives where
    its state says ``has_book`` (0 without it, by the generated number):
    ``f`` the page over the pages less one, or 1 where the book has one
    page or none (``getPageCount``: a written book's content first, then a
    writable one's), then ``Mth.floor(f * 14) + 1`` where it holds a book
    (``hasBook``) and ``+ 0`` where it holds none, every step in float32.
    The block entity is read as ``loadAdditional`` reads it: ``Book`` by
    the stack codec, none where it is left out; ``Page`` with ``getIntOr``,
    0 where it is left out, then clamped to the pages. So a lectern
    whose state says it holds a book and whose block entity holds none --
    or none is stored, the fresh one the game makes -- reads 14, as does one
    whose written book's title its codec refuses (:func:`_book_pages`), which
    it loads as none; a writable book is counted as the codec's partial
    value keeps it. An
    :class:`Unknown`, in its words, where the view says the block entity
    is not read, where it is of another type (:func:`_foreign`), and where
    the book or the page is stored in a form this reader does not read."""
    found = _lectern_open(view, cell, state)
    if isinstance(found, Unknown):
        return found
    page, pages, has_book = found
    return _lectern_signal(page, pages, has_book)


def _lectern_open(view, cell, state: BlockState):
    """The lectern at ``cell`` as ``loadAdditional`` leaves it, for
    :func:`_lectern_reading`: ``(page, pages, has_book)``, the page
    clamped to the pages (``-1`` for a book of none, as ``Mth.clamp``
    leaves it), or the :class:`Unknown` that reading is."""
    why = view.block_entity_why(cell)
    if why is not None:
        return Unknown(why, cells=(cell,))
    tile = view.block_entity(cell)
    pages, has_book = 0, False
    if tile is not None:
        foreign = _foreign(cell, state, tile)
        if foreign is not None:
            return foreign
        if "Book" in tile:
            found = _book_pages(tile["Book"])
            if isinstance(found, str):
                return Unknown(f"the lectern at {cell}: {found}, so what a "
                               f"comparator reads of it is not judged",
                               cells=(cell,))
            pages, has_book = found
        page = tile.get("Page", 0)
        if type(page) is not TagInt and not (page == 0 and "Page" not in tile):
            return Unknown(f"the lectern at {cell} stores Page as "
                           f"{type(page).__name__} {page!r}, which this reader "
                           f"does not read", cells=(cell,))
        page = min(max(int(page), 0), pages - 1)
    else:
        page = 0
    return page, pages, has_book


def _lectern_signal(page: int, pages: int, has_book: bool = True) -> int:
    """``LecternBlockEntity.getRedstoneSignal`` (javap, 26.3) of a lectern
    open at ``page`` of a book of ``pages`` pages, every step in float32
    as the game's ``float`` is; ``has_book`` False for a lectern holding
    none, which reads 14 and never 15."""
    if pages > 1:
        f = _f32(_f32(page) / _f32(pages - 1))
    else:
        f = 1.0
    return math.floor(_f32(f * 14.0)) + (1 if has_book else 0)


#: What an item frame gives a comparator at most: ``rotation % 8 + 1``
#: where it holds an item, 0 where it holds none (``ItemFrame
#: .getAnalogOutput``, javap, 26.3, 0-21).
_FRAME_MOST = 8


def _comparator_input(view, cell, state: BlockState):
    """``ComparatorBlock.getInputSignal`` (javap, 26.3, 0-168): where the
    block behind the comparator has an analog signal, what the comparator
    reads of it (:func:`analog_signal`); otherwise the repeater's input
    (``DiodeBlock.getInputSignal``), and where that is under 15 and the
    block behind conducts, the larger of what a lone item frame facing the
    comparator's way in the cell past it gives (``getItemFrame`` 0-81) and
    what a comparator reads of the block there, wherever either is.

    The repeater's input is worked out only where it is kept, so an
    unknown in it -- a trapped chest's signal -- never reaches an analog
    reading. Any entity standing within a block of the cell past the
    conductor is an unknown frame; where the repeater's input may be 15
    or more and may not, the answer spans both branches."""
    facing = _properties(state)["facing"]
    rear = _at(cell, facing)
    there = view.state(rear)
    if there is None:
        return _unread(view, rear)
    if _mechanics(there).analog:
        return _analog(view, rear, there, OPPOSITE[facing])
    given = _diode_input(view, cell, state)
    if not _facts(there).conductor:
        return given
    below = _greater(SIGNAL_MAX, given)
    if below is False:
        return given
    beyond_cell = _at(rear, facing)
    frame = _entities_near(view, "ItemFrame", beyond_cell)
    beyond = view.state(beyond_cell)
    if beyond is None:
        through = _one_of((given, _unread(view, beyond_cell)),
                          (frame,) if frame is not None else ())
    else:
        analog = (_analog(view, beyond_cell, beyond, OPPOSITE[facing])
                  if _mechanics(beyond).analog else None)
        if frame is None:
            through = given if analog is None else analog
        else:
            framed = Unknown(frame.reasons, cells=frame.cells, low=0,
                             high=_FRAME_MOST)
            options = ((given, framed) if analog is None
                       else (analog, _top(framed, analog)))
            through = _one_of(options, (frame,))
    if below is True:
        return through
    return _one_of((given, through), (below,))


def _less(given, side):
    """``given - side``, a comparator's subtraction, where ``side`` is no
    more than ``given``: known where both are, else an :class:`Unknown`
    spanning what it can be."""
    if not isinstance(given, Unknown) and not isinstance(side, Unknown):
        return given - side
    given_low, given_high = _span(given)
    side_low, side_high = _span(side)
    high = given_high - side_low
    if high <= 0:
        return 0
    high = SIGNAL_MAX if high >= SIGNAL_MAX else int(high)
    low = 0 if side_high == math.inf else max(0, given_low - side_high)
    return _merged([v for v in (given, side) if isinstance(v, Unknown)],
                   min(int(low), high - 1), high)


def _comparator_output(view, cell, state: BlockState):
    """``ComparatorBlock.calculateOutputSignal`` (javap, 26.3, 0-55): 0
    where the input is 0; 0 where the side input passes the input; else
    the input less the side input in subtract mode, the input in compare
    mode. The side input is read only where the input may be other than
    0, as the game reads it."""
    given = _comparator_input(view, cell, state)
    zero = _same(given, 0)
    if zero is True:
        return 0
    side = _alternate(view, cell, state)
    over = _greater(side, given)
    if zero is False and over is True:
        return 0
    kept = (_less(given, side) if _properties(state)["mode"] == "subtract"
            else given)
    if zero is False and over is False:
        return kept
    return _one_of((0, kept), (zero, over))


def _turns_on(view, cell, state: BlockState):
    """``shouldTurnOn``: a repeater's, an input above 0
    (``DiodeBlock.shouldTurnOn`` 0-15); a comparator's own (0-59), false
    for no input, true for an input above its side input, and for an
    input equal to it in compare mode alone. ``True``, ``False``, or an
    :class:`Unknown` yes or no."""
    if _family(state) == "repeater":
        return _positive(_diode_input(view, cell, state))
    given = _comparator_input(view, cell, state)
    zero = _same(given, 0)
    if zero is True:
        return False
    side = _alternate(view, cell, state)
    above = _greater(given, side)
    level = _same(given, side)
    compare = _properties(state)["mode"] == "compare"
    outcomes = []
    if zero is not False:
        outcomes.append(False)
    if zero is not True:
        if above is not False:
            outcomes.append(True)
        if above is not True:
            if level is not False:
                outcomes.append(compare)
            if level is not True:
                outcomes.append(False)
    return _one_of(outcomes, (zero, above, level))


def _comparator_tick(view, cell, state: BlockState):
    """``ComparatorBlock.refreshOutputState`` (javap, 26.3, 0-164), as its
    scheduled tick runs it: ``(state, output)``, the output the block
    entity is left at -- what :func:`comparator_output` gives -- and the
    state, its ``powered`` set to :func:`turns_on` where the output moved
    or the comparator is in compare mode, and left as it is otherwise
    (48-65: so a comparator in subtract mode with equal inputs keeps a
    ``powered`` nothing reads). An :class:`Unknown` where either cannot
    be said."""
    output = _comparator_output(view, cell, state)
    if isinstance(output, Unknown):
        return output
    props = _properties(state)
    if props["mode"] == "compare":
        again = True
    else:
        again = _not(_same(_stored_output(view, cell, state), output))
    if again is False:
        return state, output
    on = _turns_on(view, cell, state)
    if isinstance(on, Unknown):
        return on
    turned = (state if on == (props["powered"] == "true")
              else state.with_properties(powered=_text(on)))
    if again is True or turned == state:
        return turned, output
    return Unknown(again.reasons, cells=again.cells, high=1)


def _analog_cells(view, cell, state: BlockState):
    """The cells past ``cell`` that what a comparator reads of the analog
    block ``state`` there reads: for a chest, the cell above it, and for a
    half, its partner and the cell above that; nothing for any other."""
    if _analog_number(state) not in (None, WORLD) or _analog_rule(state) != "chest":
        return ()
    found = [_at(cell, "up")]
    props = _properties(state)
    if props["type"] != "single":
        partner = _at(cell, _chest_connected(props))
        found += [partner, _at(partner, "up")]
    return tuple(found)


def _comparator_reads(view, cell, state: BlockState):
    """:func:`comparator_reads` for the comparator ``state`` at ``cell``."""
    facing = _properties(state)["facing"]
    rear = _at(cell, facing)
    found = {rear}
    there = view.state(rear)
    if there is None:
        return _unread(view, rear)
    if _mechanics(there).analog:
        found.update(_analog_cells(view, rear, there))
        return tuple(sorted(found))
    if not _facts(there).conductor:
        return tuple(sorted(found))
    if _greater(SIGNAL_MAX, _diode_input(view, cell, state)) is False:
        return tuple(sorted(found))
    beyond_cell = _at(rear, facing)
    found.add(beyond_cell)
    beyond = view.state(beyond_cell)
    if beyond is None:
        return _unread(view, beyond_cell)
    if _mechanics(beyond).analog:
        found.update(_analog_cells(view, beyond_cell, beyond))
    return tuple(sorted(found))


def analog_signal(view: PlanView, cell, toward: str):
    """What a comparator on the ``toward`` side of the block at ``cell``
    reads of it: ``BlockState.getAnalogOutputSignal(level, cell,
    toward)``. The game passes the comparator's facing reversed, which is
    that side, so ``toward`` is the game's own argument here, never its
    opposite (unlike every signal function).

    The generated number where the state alone says
    (:func:`~heaton_voxel.craft.block_facts.analog_of`: a cake's bites, a
    composter's level); otherwise the block's rule (:data:`ANALOG_RULES`):
    a container's formula over what it holds as the game loads it, which
    can pass 15 where its stacks hold more than their size; a chest's, its
    blocked test and its other half included; a copper bulb's light. An
    :class:`Unknown` where what is read cannot be said -- a container's
    contents the view cannot read, an entity where the game looks for a
    sitting cat, a block entity of another type -- and for any other block
    whose reading reads the world, naming the phase that brings a rule
    for it. ``NBTError`` for a block no comparator reads (its
    ``Mechanics.analog`` false), and for a malformed cell or side."""
    _refuse_experimental(view)
    cell, toward = _cell(cell), _side(toward)
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if not _mechanics(state).analog:
        raise NBTError(f"{cell} holds {state}, of which a comparator reads "
                       f"nothing: it has no analog signal")
    return _analog(view, cell, state, toward)


def comparator_output(view: PlanView, cell):
    """The output the comparator at ``cell`` works out from its inputs
    (``ComparatorBlock.calculateOutputSignal``): 0 where its input is 0
    or its side input is greater, and otherwise its input less its side
    input in subtract mode, its input in compare mode. More than 15 where
    its input is (a container whose stacks hold more than their size).
    ``NBTError`` for a cell that holds no comparator."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _COMPARATOR, "a comparator")
    if isinstance(state, Unknown):
        return state
    return _comparator_output(view, cell, state)


def turns_on(view: PlanView, cell):
    """Whether the repeater or the comparator at ``cell`` would be powered
    by its inputs (``shouldTurnOn``): a repeater by any input; a comparator
    by an input above its side input, or equal to it in compare mode.
    ``NBTError`` for a cell that holds neither."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _DIODES, _DIODE_WORDS)
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _turns_on(view, cell, state)


def stored_output(view: PlanView, cell):
    """What the comparator at ``cell`` gives while it is powered: its block
    entity's ``OutputSignal`` (``ComparatorBlock.getOutputSignal``), 0
    where none is stored -- the fresh one the game makes, as where a paste
    clears the world's -- and an :class:`Unknown` for a value that is no
    int from 0 to 15, a block entity of another type, and one the view
    cannot read (``block_entity_why``: the world's, kept under a plan
    written by a set where its chunk is not read), which is not taken for
    none. ``NBTError`` for a cell that holds no comparator."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _COMPARATOR, "a comparator")
    if isinstance(state, Unknown):
        return state
    return _stored_output(view, cell, state)


def comparator_tick(view: PlanView, cell):
    """What the comparator at ``cell`` comes to when its scheduled tick
    runs (``ComparatorBlock.refreshOutputState``): ``(state, output)``,
    its block entity's ``OutputSignal`` set to :func:`comparator_output`,
    and its ``powered`` to :func:`turns_on` where that output moved or it
    is in compare mode -- in subtract mode with its output unmoved, its
    state stays as it is. ``NBTError`` for a cell that holds no
    comparator."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _COMPARATOR, "a comparator")
    if isinstance(state, Unknown):
        return state
    return _comparator_tick(view, cell, state)


def comparator_reads(view: PlanView, cell):
    """The cells, sorted, whose blocks the input of the comparator at
    ``cell`` reads past its rear signal: the cell behind it; the cell past
    that, where the block behind conducts and the conductor's branch can
    be taken; and for a chest read there, the cell above it, and for a
    half, its other half and the cell above that. What the surroundings
    of a machine are held to. An :class:`Unknown` where one of those
    cells cannot be read; ``NBTError`` for a cell that holds no
    comparator."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _COMPARATOR, "a comparator")
    if isinstance(state, Unknown):
        return state
    return _comparator_reads(view, cell, state)


#: Whether the block entity of each block the rest rules judge ticks on a
#: server by itself (javap, 26.3): the hopper's always does
#: (``HopperBlock.getTicker`` 0-23, whatever its ``enabled`` says), and a
#: furnace's, a smoker's and a blast furnace's do on a server
#: (``getTicker`` 2-5, ``AbstractFurnaceBlock.createFurnaceTicker`` 1, an
#: ``instanceof ServerLevel``); a chest's ticks only on a client
#: (``ChestBlock.getTicker`` 0-24), and the comparator, the dispenser, the
#: dropper and the barrel declare no ticker. A daylight detector's ticks
#: only where its dimension type has sky light (``getTicker`` 0-31), which
#: is the dimension's, not the block's, so it is not in this table
#: (:data:`_SKY_LIGHT`). The exception to rest: what a ticking block entity
#: does is not followed here.
_TICKS = MappingProxyType({
    "comparator": False,
    "hopper": True,
    "dispenser": False,
    "dropper": False,
    "chest": False,
    "barrel": False,
    "furnace": True,
    "smoker": True,
    "blast furnace": True,
})


#: Whether each vanilla dimension's type has sky light (``has_skylight``
#: of the game's ``overworld``, ``the_nether`` and ``the_end`` dimension
#: types, read out of the 26.3 and 26.2 jars' ``data/minecraft/
#: dimension_type``): what a daylight detector's ``getTicker`` asks. The
#: nether alone has none, and the end has it. A dimension a data pack adds
#: has a type of its own, which is not read here.
_SKY_LIGHT = MappingProxyType({
    "minecraft:overworld": True,
    "minecraft:the_nether": False,
    "minecraft:the_end": True,
})


def _detector_ticks(view, cell):
    """Whether a daylight detector's block entity at ``cell`` ticks: the
    view's dimension's sky light (:data:`_SKY_LIGHT`), or an
    :class:`Unknown` yes or no naming why it cannot be said."""
    dimension = getattr(view, "dimension", None)
    if dimension is None:
        return Unknown(f"the daylight detector at {cell} ticks only where its "
                       f"dimension has sky light, and this view reads no "
                       f"dimension", cells=(cell,), high=1)
    ticks = _SKY_LIGHT.get(dimension)
    if ticks is None:
        return Unknown(f"the daylight detector at {cell} ticks only where its "
                       f"dimension has sky light, and {dimension} is no "
                       f"vanilla dimension: its dimension type is not read "
                       f"here", cells=(cell,), high=1)
    return ticks


def ticker(view: PlanView, cell):
    """Whether the block entity of the block at ``cell`` ticks on its own
    on a server, which no stimulus decides: a hopper's and a furnace's,
    a smoker's or a blast furnace's do; a comparator's, a dispenser's, a
    dropper's, a chest's and a barrel's do not; a daylight detector's does
    in the overworld and the end and not in the nether (its dimension's sky
    light), and where the view reads no dimension, or one that is not
    vanilla, is an :class:`Unknown` yes or no saying so. ``NBTError`` for
    any other block; an :class:`Unknown` yes or no where the cell was not
    read."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, tuple(_TICKS) + ("daylight detector",),
                       "a comparator, a hopper, a dispenser, a dropper, a "
                       "chest, a barrel, a furnace, a smoker, a blast furnace "
                       "or a daylight detector")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    kind = _kind_of(state)
    if kind == "daylight detector":
        return _detector_ticks(view, cell)
    return _TICKS[kind]


# --------------------------------------------------------------------------
# The piston: quasi power, isPushable and the structure resolver
# --------------------------------------------------------------------------

#: The two pistons, by id: the plain one first, then the sticky one, the
#: order ``PistonHeadBlock.isFittingBase`` reads an arm's ``type`` in.
PISTONS = ("minecraft:piston", "minecraft:sticky_piston")

#: A piston's arm, ``PistonHeadBlock``.
ARM = "minecraft:piston_head"

#: A travel in progress, ``MovingPistonBlock``.
MOVING = "minecraft:moving_piston"

#: The two blocks the resolver drags by, each tested by identity
#: (``PistonStructureResolver.isSticky`` 0-25, javap, 26.3).
_SLIME = "minecraft:slime_block"
_HONEY = "minecraft:honey_block"


def _quasi_signals(view, cell, facing: str):
    """The signals ``PistonBaseBlock.getNeighborSignal`` (javap, 26.3,
    0-141) reads, lazily and in its order: each neighbor of ``cell`` but
    the one it faces (0-57), ``cell`` itself as its own neighbor below
    (``hasSignal(pos, DOWN)``, 58-72), then each neighbor of the cell above
    but the one below it (73-139)."""
    for side in SIDES:
        if side != facing:
            yield _signal(view, _at(cell, side), OPPOSITE[side], False)
    yield _signal(view, cell, "up", False)
    above = _at(cell, "up")
    for side in SIDES:
        if side != "down":
            yield _signal(view, _at(above, side), OPPOSITE[side], False)


def _quasi(view, cell, facing: str):
    """Whether a piston at ``cell`` facing ``facing`` is powered:
    ``getNeighborSignal``, stopping at the first signal known to be above
    0 (``SignalGetter.hasSignal`` is ``getSignal > 0``, 0-16)."""
    return _any_positive(_quasi_signals(view, cell, facing))


def quasi_powered(view: PlanView, cell, facing: str):
    """Whether a piston standing at ``cell`` and facing ``facing`` would be
    powered: the game's private ``PistonBaseBlock.getNeighborSignal``
    (javap, 26.3, 0-141), ported in its order. It reads a signal from each
    neighbor of ``cell`` but the one the piston faces -- a block at the
    piston's face never powers it -- then from ``cell`` itself, as its own
    neighbor below, then from each neighbor of the cell above but ``cell``:
    the cell above is not its own neighbor, so a block two above powers a
    piston and the one straight above it does only as any neighbor does.
    That reach past its own cell is what a player calls quasi-connectivity.

    Asked of any cell, whatever stands there: the game's method reads no
    state of the block at ``cell`` but its signal. ``True``, ``False``, or
    an :class:`Unknown` yes or no where a cell it reads was not read and no
    signal it reads is known to be above 0."""
    _refuse_experimental(view)
    return _quasi(view, _cell(cell), _side(facing))


def _pushable(view, cell, state: BlockState, push: str, allow_destroy: bool,
              facing: str):
    """``PistonBaseBlock.isPushable(state, level, cell, push, allow_destroy,
    facing)`` (javap, 26.3, 0-205), line for line: whether the block
    ``state``, already read at ``cell``, can be moved ``push`` by a piston
    facing ``facing``. ``True``, ``False``, or an :class:`Unknown` yes or
    no where the border is not known, where a settle could not say
    whether a piston here is extended -- the one play property it reads --
    or where the world's heights at ``cell`` are not known.

    The heights are not known over a world whose chunk holding ``cell`` was
    not read, or whose dimension's heights cannot be had (``y_range`` is
    ``None`` and the view reads a save; ``y_range_why`` says which); a plan
    alone with no ``y_range=`` has no floor and no top, and is answered so.
    The heights decide only a ``False`` (outside them, or pushed past the
    floor or the top), so with them not known every ``False`` the rest
    gives stands, and every ``True`` is unknown.

    The switch it takes on the push reaction (``PistonBaseBlock$1``) is
    ``IMMOVEABLE``, ``POPPED`` and ``PUSH``; ``PUSH_PULL`` and
    ``IGNORE_ENTITY`` fall to the block-entity test. A piston is tested by
    identity before its own push reaction, which the game never reads."""
    span = view.y_range(cell)
    blind = None
    if span is None and getattr(view, "save", None) is not None:
        told = getattr(view, "y_range_why", None)
        why = told(cell) if told is not None else None
        blind = (f"the world's floor and top at {cell} are not known: "
                 f"{why or 'the chunk holding it is not read'}")
    found = _pushable_at(view, cell, state, push, allow_destroy, facing, span)
    if blind is None or found is False:
        return found
    if isinstance(found, Unknown):
        return Unknown((*found.reasons, blind), cells=(*found.cells, cell),
                       high=1)
    return Unknown(blind, cells=(cell,), high=1)


def _pushable_at(view, cell, state: BlockState, push: str,
                 allow_destroy: bool, facing: str, span):
    """:func:`_pushable` with the heights at ``cell`` given: ``span`` is
    ``(min_y, max_y)``, or ``None`` for no floor and no top."""
    y = cell[1]
    if span is not None and not span[0] <= y <= span[1]:          # 0-19
        return False
    inside = view.in_border(cell)                                 # 22-34
    if inside is None:
        return Unknown(f"whether {cell} is inside the world border is not "
                       f"known: {view.border_why()}", cells=(cell,), high=1)
    if not inside:
        return False
    if state.name in AIR_BLOCKS:                                  # 35-43
        return True
    if span is not None:
        if push == "down" and y == span[0]:                       # 44-63
            return False
        if push == "up" and y == span[1]:                         # 64-83
            return False
    record = _mechanics(state)
    if state.name in PISTONS:                                     # 84-121
        if view.__class__ is _Unsure and cell in view.unsure:
            return Unknown(f"whether the piston at {cell} is extended is not "
                           f"settled", cells=(cell,), high=1)
        if _properties(state).get("extended") == "true":
            return False
        return not record.block_entity                            # 193-205
    if record.unbreakable:                                        # 122-136
        return False
    if record.push == "IMMOVEABLE":                               # 137-177
        return False
    if record.push == "POPPED":                                   # 178-180
        return allow_destroy
    if record.push == "PUSH":                                     # 181-192
        return push == facing
    return not record.block_entity                                # 193-205


def _sticky(state: BlockState) -> bool:
    """``PistonStructureResolver.isSticky`` (0-25): slime or honey, by
    identity."""
    return state.name == _SLIME or state.name == _HONEY


def _stick(a: BlockState, b: BlockState) -> bool:
    """``canStickToEachOther`` (0-63): honey and slime never hold each
    other; otherwise either being sticky holds the two together."""
    if a.name == _HONEY and b.name == _SLIME:
        return False
    if a.name == _SLIME and b.name == _HONEY:
        return False
    return _sticky(a) or _sticky(b)


def _steps(cell, side: str, n: int):
    """The cell ``n`` steps from ``cell`` toward ``side``
    (``BlockPos.relative(direction, n)``)."""
    dx, dy, dz = STEP[side]
    return (cell[0] + dx * n, cell[1] + dy * n, cell[2] + dz * n)


class _Resolver:
    """``PistonStructureResolver`` (javap, 26.3), ported line for line:
    the blocks a piston at ``piston`` facing ``facing`` moves as it
    extends, or, ``extending`` false, as it retracts with its arm already
    cleared, in the game's own list order, and the blocks it pops.

    :meth:`resolve` answers ``True``, ``False`` or an :class:`Unknown`
    (a cell the game reads that the view could not, read where and in the
    order the game reads it). On ``False`` the lists stand as the game's
    stand when its ``resolve()`` returns false, and :attr:`reason` and
    :attr:`at` say where it stopped: ``"start"`` (the first block cannot
    be pushed and does not pop), ``"blocked"`` (a line meets a block it
    cannot push, or the piston itself) or ``"limit"`` (more than
    :data:`~heaton_voxel.craft.block_facts.MAX_PUSH_DEPTH` blocks).

    :meth:`reorder` is ``reorderListAtCollision`` (0-142), a method of its
    own as the game's is, so that a reader may swap that one method to see
    which cases the reorder changes; nothing here does."""

    def __init__(self, view, piston, facing: str, extending: bool):
        """``<init>`` (0-79): an extension starts one before the piston and
        pushes its way; a retraction starts two before it and pulls back."""
        self.view = view
        self.piston = piston
        self.facing = facing
        self.extending = extending
        self.to_push: list = []
        self.to_destroy: list = []
        self.reason = ""
        self.at = None
        if extending:
            self.push = facing
            self.start = _steps(piston, facing, 1)
        else:
            self.push = OPPOSITE[facing]
            self.start = _steps(piston, facing, 2)

    def fail(self, reason: str, at) -> bool:
        """Where the resolver stopped: the first failure, which every
        caller hands straight back, so it is the only one."""
        if not self.reason:
            self.reason = reason
            self.at = at
        return False

    def read(self, cell):
        """The block at ``cell``, or an :class:`Unknown` yes or no where
        the view could not read it."""
        state = self.view.state(cell)
        if state is None:
            return _unread(self.view, cell, 1)
        return state

    def resolve(self):
        """``resolve()`` (0-166)."""
        view = self.view
        self.to_push.clear()
        self.to_destroy.clear()
        state = self.read(self.start)
        if isinstance(state, Unknown):
            return state
        able = _pushable(view, self.start, state, self.push, False, self.facing)
        if isinstance(able, Unknown):
            return able
        if not able:
            if self.extending and _mechanics(state).push == "POPPED":   # 54-86
                self.to_destroy.append(self.start)
                return True
            return self.fail("start", self.start)
        done = self.line(self.start, self.push)                           # 89-105
        if done is not True:
            return done
        i = 0
        while i < len(self.to_push):                                      # 106-164
            cell = self.to_push[i]
            state = self.read(cell)
            if isinstance(state, Unknown):
                return state
            if _sticky(state):
                done = self.branch(cell)
                if done is not True:
                    return done
            i += 1
        return True

    def line(self, start, direction: str):
        """``addBlockLine(start, direction)`` (0-468): the block at
        ``start``, what sticks behind it, and the line ahead of it."""
        view = self.view
        push, back = self.push, OPPOSITE[self.push]
        state = self.read(start)
        if isinstance(state, Unknown):
            return state
        if state.name in AIR_BLOCKS:                                      # 9-17
            return True
        able = _pushable(view, start, state, push, False, direction)      # 18-37
        if isinstance(able, Unknown):
            return able
        if not able:
            return True
        if start == self.piston:                                          # 38-50
            return True
        if start in self.to_push:                                         # 51-65
            return True
        count = 1
        if count + len(self.to_push) > MAX_PUSH_DEPTH:                    # 66-87
            return self.fail("limit", start)
        while _sticky(state):                                             # 88-201
            cell = _steps(start, back, count)
            previous = state
            state = self.read(cell)
            if isinstance(state, Unknown):
                return state
            if state.name in AIR_BLOCKS or not _stick(previous, state):
                break
            able = _pushable(view, cell, state, push, False, back)
            if isinstance(able, Unknown):
                return able
            if not able or cell == self.piston:
                break
            count += 1
            if count + len(self.to_push) > MAX_PUSH_DEPTH:
                return self.fail("limit", cell)
        added = 0
        for i in range(count - 1, -1, -1):                                # 204-247
            self.to_push.append(_steps(start, back, i))
            added += 1
        i = 1
        while True:                                                       # 250-468
            cell = _steps(start, push, i)
            if cell in self.to_push:                                      # 265-354
                hit = self.to_push.index(cell)
                self.reorder(added, hit)
                for j in range(hit + added + 1):
                    moved = self.to_push[j]
                    found = self.read(moved)
                    if isinstance(found, Unknown):
                        return found
                    if _sticky(found):
                        done = self.branch(moved)
                        if done is not True:
                            return done
                return True
            state = self.read(cell)
            if isinstance(state, Unknown):
                return state
            if state.name in AIR_BLOCKS:                                  # 355-373
                return True
            able = _pushable(view, cell, state, push, True, push)         # 374-409
            if isinstance(able, Unknown):
                return able
            if not able or cell == self.piston:
                return self.fail("blocked", cell)
            if _mechanics(state).push == "POPPED":                        # 410-433
                self.to_destroy.append(cell)
                return True
            if len(self.to_push) >= MAX_PUSH_DEPTH:                       # 434-449
                return self.fail("limit", cell)
            self.to_push.append(cell)                                     # 450-468
            added += 1
            i += 1

    def reorder(self, added: int, hit: int) -> None:
        """``reorderListAtCollision(added, hit)`` (0-142): a line that walks
        into a cell already listed at ``hit`` moves the ``added`` cells it
        has just listed in before that cell."""
        size = len(self.to_push)
        self.to_push[:] = (self.to_push[:hit] + self.to_push[size - added:]
                           + self.to_push[hit:size - added])

    def branch(self, cell):
        """``addBranchingBlocks(cell)`` (0-99): every block stuck to the
        sticky block at ``cell`` off the push's axis, in
        ``Direction.values()`` order, starts a line of its own."""
        state = self.read(cell)
        if isinstance(state, Unknown):
            return state
        for side in SIDES:
            if _AXIS[side] != _AXIS[self.push]:
                beside = _at(cell, side)
                found = self.read(beside)
                if isinstance(found, Unknown):
                    return found
                if _stick(found, state):
                    done = self.line(beside, side)
                    if done is not True:
                        return done
        return True


def _structure(view, piston, facing: str, extending: bool):
    """What ``PistonStructureResolver(level, piston, facing, extending)``
    answers over ``view`` as given, whatever stands at ``piston``:
    ``(resolves, to_push, to_destroy, reason, at)``, the two lists in the
    game's order and standing as the game's stand on failure too,
    ``reason`` ``""`` and ``at`` None where it resolves; or an
    :class:`Unknown` where a cell it reads was not read."""
    resolver = _Resolver(view, piston, facing, extending)
    resolves = resolver.resolve()
    if isinstance(resolves, Unknown):
        return resolves
    return (resolves, tuple(resolver.to_push), tuple(resolver.to_destroy),
            resolver.reason if not resolves else "",
            resolver.at if not resolves else None)


def _unpushable_why(view, cell, state: BlockState, push: str,
                    allow_destroy: bool, facing: str) -> str:
    """Why :func:`_pushable` answers ``False`` for ``state`` at ``cell``,
    in ``isPushable``'s order (javap, 26.3, 0-205): the first test it
    fails. Asked only where it answered ``False``."""
    span = view.y_range(cell)
    y = cell[1]
    if span is not None and not span[0] <= y <= span[1]:
        return "it is outside the world's heights"
    if view.in_border(cell) is False:
        return "it is outside the world border"
    if span is not None and state.name not in AIR_BLOCKS:
        if push == "down" and y == span[0]:
            return "it stands on the world's floor"
        if push == "up" and y == span[1]:
            return "it stands at the world's top"
    record = _mechanics(state)
    if state.name in PISTONS:
        if _properties(state).get("extended") == "true":
            return "an extended piston does not move"
        return "it holds a block entity"
    if record.unbreakable:
        return "nothing breaks it"
    if record.push == "IMMOVEABLE":
        return "it is IMMOVEABLE"
    if record.push == "POPPED":
        return "it pops only where a line ends"
    if record.push == "PUSH":
        return "it is pushed only the way a line runs, never dragged or pulled"
    return "it holds a block entity"


def _blocked_words(view, piston, facing: str, extending: bool, reason: str,
                   at) -> str:
    """Why the structure of the piston at ``piston`` facing ``facing`` does
    not resolve, in words: where :func:`_structure` stopped (``reason``, at
    ``at``) and, where a block stopped it, what ``isPushable`` says of that
    block, asked as the resolver asked it. The one home of these words:
    a jammed piston's note and ``motion``'s refusals read them."""
    if reason == "limit":
        return (f"the piston at {piston} would move more than {MAX_PUSH_DEPTH} "
                f"blocks: the count passes {MAX_PUSH_DEPTH} at {at}")
    push = facing if extending else OPPOSITE[facing]
    if reason == "blocked" and at == piston:
        return f"the line the piston at {piston} pushes meets the piston itself"
    block = view.state(at)
    if reason == "start":
        why = _unpushable_why(view, at, block, push, False, facing)
        return f"the piston at {piston} cannot push {block} at {at}: {why}"
    why = _unpushable_why(view, at, block, push, True, push)
    return f"the line the piston at {piston} pushes meets {block} at {at}: {why}"


# --------------------------------------------------------------------------
# One update, and rest state
# --------------------------------------------------------------------------


class Update(NamedTuple):
    """What one round of updates does to a cell of the fifteen families, the
    five containers, the arm, the moving piston, the observer, the
    daylight detector or the TNT: the game's answer to a shape update from each of its
    six sides (``BlockState.updateShape``, the neighbor on that side as it
    stands) and to one neighbor update (``BlockState.handleNeighborChanged``,
    from a block that is not dust).

    ``shape`` holds ``(side, result)`` for each side, in :data:`SIDES`
    order, whose shape update changes the cell, ``result`` None where it
    leaves air (the block breaks); a side that changes nothing is left
    out. ``neighbor`` is ``()`` where the neighbor update does nothing,
    ``("set", state)``, ``("tick", delay, priority)`` -- the game's
    ``TickPriority`` name -- ``("remove",)``, or a piston's
    ``("event", n, facing)``: the block event ``checkIfExtend`` queues, ``n``
    0 to extend (``TRIGGER_EXTEND``) or 1 to contract
    (``TRIGGER_CONTRACT``), ``facing`` the piston's side; ``more`` the further
    actions the same update takes, in the game's order: a dispenser's
    ``("set", state)`` after the ``("tick", 4, "NORMAL")`` it schedules
    first. ``after`` is the cell once every change is made and a tick
    scheduled has run as the block's ``tick`` would run it, the world
    round it standing as it is; None where it breaks. ``block_entity``
    holds ``(key, value)`` for each key of the cell's block entity the
    update leaves changed, sorted: a comparator's ``OutputSignal``.
    ``note`` is what a report must say of the cell beyond its next update,
    ``(kind, cell, words)``, or ``()``: ``"jammed"`` on an update at rest,
    a powered piston held back by the block at ``cell``; ``"headless"``, a
    piston extended with ``cell`` before it holding no arm of its own;
    ``"moving"``, a moving piston; and ``"stuck"``, an observer stored
    powered, which nothing clears once written into a chunk -- each of the
    last three a fault though no update changes the cell; ``"primed"``, a
    TNT a neighbor signal reaches, whose neighbor update removes it
    (``("remove",)``) and leaves a primed entity nothing here follows; and
    ``"world"``, a daylight detector, whose power is the sky's and the
    clock's, which no update changes and the model takes as the world's:
    named, never a fault and never at rest by a rule here. ``watch`` is
    what a shape update from the side an unpowered observer faces would
    schedule, ``("tick", 2, "NORMAL")`` (``ObserverBlock.startSignal``,
    javap, 26.3), and ``()`` for every
    other cell: that update comes only when the cell it watches changes,
    which is a stimulus, so :attr:`at_rest` does not read it."""

    cell: tuple
    stored: BlockState
    shape: tuple
    neighbor: tuple
    after: BlockState | None
    more: tuple = ()
    block_entity: tuple = ()
    note: tuple = ()
    watch: tuple = ()

    @property
    def at_rest(self) -> bool:
        """Whether nothing changes: no shape update changes the cell, and
        the neighbor update does nothing or schedules one lone tick whose
        run leaves the state and the block entity as they are. A
        comparator in subtract mode with equal inputs, stored powered and
        at its output, schedules such a tick at every neighbor update and
        keeps its ``powered`` (``ComparatorBlock.refreshOutputState``
        48-65, javap, 26.3): a machine standing so changes nothing."""
        if self.shape:
            return False
        if not self.neighbor:
            return True
        return (self.neighbor[0] == "tick" and not self.more
                and self.after == self.stored and not self.block_entity)


class Unjudged(NamedTuple):
    """A cell no rule here judged, and why: ``block`` is its state, or None
    where it could not be read."""

    cell: tuple
    block: BlockState | None
    reason: str

    def __str__(self) -> str:
        if self.block is None:
            return f"{self.cell}: not judged: {self.reason}"
        return f"{self.cell} {self.block}: not judged: {self.reason}"


class Jammed(NamedTuple):
    """A piston powered, retracted and at rest by the game, because its
    structure does not resolve: ``block`` as stored, ``at`` the cell that
    stops it, and in ``reason`` why. ``checkIfExtend`` queues nothing where
    the resolver fails (javap, 26.3, 43-58), and nothing but an update asks
    it again: it extends at its next update once what holds it has gone."""

    cell: tuple
    block: BlockState
    at: tuple
    reason: str

    def __str__(self) -> str:
        return f"{self.cell} {self.block}: {self.reason}"


class RestFault(NamedTuple):
    """A cell the game would change with no stimulus, or one no update
    changes that the game would never leave so: what it is
    (``block``, as stored), whether it ``breaks`` or is ``stale`` -- or
    ``headless``, a piston extended with no arm before it, ``moving``, a
    moving piston, or ``stuck``, an observer stored powered, each with no
    ``props``, ``derived`` the stored state,
    ``by`` ``""`` and ``delay`` 0; or ``primed``, a TNT a neighbor signal
    reaches, with no ``props``, ``derived`` None, ``by`` ``"neighbor"`` and
    ``delay`` 0, since its next neighbor update takes it away -- the
    ``props`` an update would change (sorted; none for a break), the
    state it comes to (``derived``, None where it breaks), the update
    that changes it first (``by``: ``"shape:<side>"`` for the first side
    in :data:`SIDES` order whose shape update changes it, else
    ``"neighbor"``), the delay of the tick that neighbor update schedules
    (0 where it changes the cell at once), in words what would happen,
    and the keys of its block entity the update would change
    (``block_entity``, sorted: a comparator's ``OutputSignal``)."""

    cell: tuple
    block: BlockState
    kind: str
    props: tuple
    derived: BlockState | None
    by: str
    delay: int
    reason: str
    block_entity: tuple = ()

    def __str__(self) -> str:
        return f"{self.cell} {self.block}: {self.reason}"


def _next_dust(view, cell, state: BlockState):
    """:func:`next_update` for dust (``RedstoneWireBlock.updateShape``
    0-169 and ``neighborChanged`` 0-57), or an :class:`Unknown`."""
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    fresh = _fresh(view, cell)
    if isinstance(fresh, Unknown):
        return fresh
    props = _properties(state)
    power = props["power"]
    shaped = _extended(fresh, _is_dot(state), power)
    shape = []
    if not held:
        shape.append(("down", None))
    if shaped != state:
        shape.append(("up", shaped))
    cross = all(props[side] != "none" for side in HORIZONTAL)
    for side in HORIZONTAL:
        joined = fresh[side]
        if (joined != "none") == (props[side] != "none") and not cross:
            result = (state if props[side] == joined
                      else state.with_properties(**{side: joined}))
        else:
            # The game reconnects a cross with this side set, which is
            # never a dot.
            result = _extended(fresh, False, power)
        if result != state:
            shape.append((side, result))
    if not held:
        return Update(cell, state, tuple(shape), ("remove",), None)
    target = _target(view, cell)
    if isinstance(target, Unknown):
        return target
    level = str(target)
    neighbor = () if level == power else ("set", state.with_properties(power=level))
    after = shaped if level == power else shaped.with_properties(power=level)
    return Update(cell, state, tuple(shape), neighbor, after)


def _next_repeater(view, cell, state: BlockState):
    """:func:`next_update` for a repeater (``RepeaterBlock.updateShape``
    0-96, ``DiodeBlock.neighborChanged`` 0-107 and ``checkTickOnNeighbor``
    0-102), or an :class:`Unknown`."""
    props = _properties(state)
    facing = props["facing"]
    was_locked = props["locked"] == "true"
    was_powered = props["powered"] == "true"
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    lock = _positive(_alternate(view, cell, state))
    if isinstance(lock, Unknown):
        return lock
    relocked = state if lock == was_locked else state.with_properties(locked=_text(lock))
    shape = []
    for side in SIDES:
        if side == "down" and not held:
            shape.append(("down", None))
        elif side in ("down", "up") or _AXIS[side] != _AXIS[facing]:
            if relocked != state:
                shape.append((side, relocked))
    if not held:
        return Update(cell, state, tuple(shape), ("remove",), None)
    if lock:
        return Update(cell, state, tuple(shape), (), relocked)
    on = _positive(_diode_input(view, cell, state))
    if isinstance(on, Unknown):
        return on
    if on == was_powered:
        return Update(cell, state, tuple(shape), (), relocked)
    first = _prioritized(view, cell, state)
    if isinstance(first, Unknown):
        return first
    priority = ("EXTREMELY_HIGH" if first else "VERY_HIGH" if was_powered
                else "HIGH")
    return Update(cell, state, tuple(shape),
                  ("tick", 2 * int(props["delay"]), priority),
                  relocked.with_properties(powered=_text(on)))


def _next_torch(view, cell, state: BlockState):
    """:func:`next_update` for a redstone torch, standing or on a wall
    (``BaseTorchBlock.updateShape`` 0-43, ``RedstoneWallTorchBlock
    .updateShape`` 0-33, ``RedstoneTorchBlock.neighborChanged`` 0-44, which
    asks no footing), or an :class:`Unknown`."""
    lit = _properties(state)["lit"] == "true"
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    shape = () if held else tuple((side, None) for side in _support(cell, state))
    fed = _torch_fed(view, cell, state)
    if isinstance(fed, Unknown):
        return fed
    neighbor = ("tick", 2, "NORMAL") if lit == fed else ()
    if not held:
        return Update(cell, state, shape, neighbor, None)
    after = state if lit != fed else state.with_properties(lit=_text(not fed))
    return Update(cell, state, shape, neighbor, after)


def _next_lamp(view, cell, state: BlockState):
    """:func:`next_update` for a redstone lamp (no shape rule of its own;
    ``RedstoneLampBlock.neighborChanged`` 0-65), or an :class:`Unknown`."""
    lit = _properties(state)["lit"] == "true"
    power = _powered(view, cell)
    if isinstance(power, Unknown):
        return power
    if lit == power:
        return Update(cell, state, (), (), state)
    if lit:
        return Update(cell, state, (), ("tick", 4, "NORMAL"),
                      state.with_properties(lit="false"))
    lighter = state.with_properties(lit="true")
    return Update(cell, state, (), ("set", lighter), lighter)


def _next_trapdoor(view, cell, state: BlockState):
    """:func:`next_update` for a trapdoor, or an :class:`Unknown` (javap,
    26.3): ``TrapDoorBlock.updateShape`` (0-51) only schedules the water's
    tick for a waterlogged one, and the class declares no ``canSurvive``,
    so no shape update changes it and it stands anywhere;
    ``neighborChanged`` (0-129) reads ``hasNeighborSignal`` (:func:`powered`)
    and, where that is not its ``powered``, sets ``powered`` to it and
    ``open`` with it -- in the tick of the update, with no tick scheduled,
    a sound and a game event where ``open`` moves. So one whose ``powered``
    is what reaches it rests whatever its ``open`` says: a wooden one a hand
    opened rests open while nothing powers it. A waterlogged one is not
    judged: its updates schedule the water, which nothing here follows."""
    props = _properties(state)
    if props["waterlogged"] == "true":
        return Unknown(f"no rest rule for a waterlogged trapdoor before phase "
                       f"{_phase_of(state)}: its updates schedule the water's "
                       f"tick, which nothing here follows", cells=(cell,))
    signal = _powered(view, cell)
    if isinstance(signal, Unknown):
        return signal
    if (props["powered"] == "true") == signal:
        return Update(cell, state, (), (), state)
    after = state.with_properties(open=_text(signal), powered=_text(signal))
    return Update(cell, state, (), ("set", after), after)


def _note_instrument(view, cell):
    """``NoteBlock.setInstrument`` (javap, 26.4, 0-81): ``(instrument,
    words)`` for the instrument the blocks above and below give the note
    block at ``cell`` -- the block above's where a note block sounds it from
    above (a head, ``worksAboveNoteBlock``), else the block below's, or the
    harp (``DEFAULT_INSTRUMENT``) where that one is sounded only from above
    -- with what gives it in words; or an :class:`Unknown` where a cell it
    reads was not read. The cell above is read first, and the cell below
    only where it gives nothing."""
    above = _at(cell, "up")
    over = view.state(above)
    if over is None:
        return _unread(view, above, high=1)
    if works_above_note_block(over.name):
        return (instrument_of(over.name),
                f"{_the(over)} over it gives it: a note block sounds a head "
                f"from above")
    below = _at(cell, "down")
    under = view.state(below)
    if under is None:
        return _unread(view, below, high=1)
    if works_above_note_block(under.name):
        return ("harp", f"{_the(under)} under it gives its instrument only "
                        f"from above, so it takes the harp")
    return instrument_of(under.name), f"{_the(under)} under it gives it"


# The instruments a note block sounds a head's from above
# (``worksAboveNoteBlock``), derived from the generated facts.
_HEAD_INSTRUMENTS = frozenset(instrument_of(name) for name in BLOCK_IDS
                              if works_above_note_block(name))


def _note_sounds(view, cell, state: BlockState):
    """Whether the note block ``state`` at ``cell`` sounds its note when
    a rising signal reaches it (``NoteBlock.playNote``, javap, 26.4, 0-50:
    its stored instrument a head's, ``worksAboveNoteBlock``, or the block
    above it one of the game's airs, ``isAir``), or None where it would
    read the cell above and that was not read."""
    if _properties(state)["instrument"] in _HEAD_INSTRUMENTS:
        return True
    over = view.state(_at(cell, "up"))
    if over is None:
        return None
    return over.name in AIR_BLOCKS


def _next_note(view, cell, state: BlockState):
    """:func:`next_update` for a note block, or an :class:`Unknown` (javap,
    26.4): ``NoteBlock.updateShape`` (0-49) along y alone sets its
    ``instrument`` to what the blocks above and below give it
    (:func:`_note_instrument`), from below and from above alike, and from
    the four sides changes nothing; the class declares no ``canSurvive``,
    so it stands anywhere. ``neighborChanged`` (0-59) reads
    ``hasNeighborSignal`` (:func:`powered`) and, where that is not its
    ``powered``, sets ``powered`` to it through ``setBlockAndUpdate`` -- in
    the tick of the update, with no tick scheduled -- sounding its note
    first where the signal rises and the cell over it is air or its stored
    instrument a head's (``playNote`` 0-50, :func:`_note_sounds`), which is
    play and is not followed. So
    one whose ``powered`` is what reaches it and whose ``instrument`` is
    what the blocks above and below give rests whatever its ``note``; one
    stored with another instrument is stale at its next shape update from
    above or below."""
    props = _properties(state)
    found = _note_instrument(view, cell)
    if isinstance(found, Unknown):
        return found
    signal = _powered(view, cell)
    if isinstance(signal, Unknown):
        return signal
    tuned = (state if props["instrument"] == found[0]
             else state.with_properties(instrument=found[0]))
    shape = () if tuned == state else (("down", tuned), ("up", tuned))
    if (props["powered"] == "true") == signal:
        return Update(cell, state, shape, (), tuned)
    return Update(cell, state, shape,
                  ("set", state.with_properties(powered=_text(signal))),
                  tuned.with_properties(powered=_text(signal)))


def _next_lever(view, cell, state: BlockState):
    """:func:`next_update` for a lever (``FaceAttachedHorizontalDirectional
    Block.updateShape``; no neighbor rule), or an :class:`Unknown`."""
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    if held:
        return Update(cell, state, (), (), state)
    return Update(cell, state, tuple((side, None) for side in _support(cell, state)),
                  (), None)


def _next_comparator(view, cell, state: BlockState):
    """:func:`next_update` for a comparator, or an :class:`Unknown` (javap,
    26.3): ``ComparatorBlock.updateShape`` (0-44) breaks it from below where
    the block under it has no rigid top (``DiodeBlock.canSurviveOn`` 0-12)
    and leaves it as it is from every other side, ``DiodeBlock`` declaring
    no ``updateShape``; ``DiodeBlock.neighborChanged`` (0-107) removes it
    where it does not stand, and otherwise ``ComparatorBlock
    .checkTickOnNeighbor`` (0-117) schedules a tick of 2 (``getDelay``
    0-1) -- ``HIGH`` where it is prioritized, else ``NORMAL`` -- wherever
    the output it works out is not the output its block entity stores, or
    its ``powered`` is not what its inputs say; and the tick runs
    ``refreshOutputState`` (0-164), which leaves the block entity at the
    output worked out (:func:`comparator_tick`). Through a settle's view,
    one whose input reads a container whose contents move as the circuit
    settles is an :class:`Unknown` naming what moves them
    (:func:`_stirred`)."""
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    if not held:
        return Update(cell, state, (("down", None),), ("remove",), None)
    if view.__class__ is _Unsure and view.moving:
        stirred = _stirred(view, cell, state)
        if stirred is not None:
            return stirred
    output = _comparator_output(view, cell, state)
    if isinstance(output, Unknown):
        return output
    stored = _stored_output(view, cell, state)
    moved = _not(_same(output, stored))
    if moved is True:
        due = True
    else:
        on = _turns_on(view, cell, state)
        turned = _not(_same(on, _properties(state)["powered"] == "true"))
        if turned is True:
            due = True
        elif moved is False and turned is False:
            due = False
        else:
            due = _merged([v for v in (moved, turned) if isinstance(v, Unknown)],
                          0, 1)
    if isinstance(due, Unknown):
        return due
    if not due:
        return Update(cell, state, (), (), state)
    first = _prioritized(view, cell, state)
    if isinstance(first, Unknown):
        return first
    ticked = _comparator_tick(view, cell, state)
    if isinstance(ticked, Unknown):
        return ticked
    after, output = ticked
    kept = _same(output, stored)
    if isinstance(kept, Unknown):
        return kept
    return Update(cell, state, (), ("tick", 2, "HIGH" if first else "NORMAL"),
                  after, (), () if kept else (("OutputSignal", output),))


def _next_hopper(view, cell, state: BlockState):
    """:func:`next_update` for a hopper, or an :class:`Unknown` (javap,
    26.3): no ``updateShape`` of its own and no footing, and
    ``HopperBlock.neighborChanged`` (0-7) runs ``checkPoweredState``
    (0-55), which sets ``enabled`` to whether nothing powers it
    (``hasNeighborSignal``) where it is not that already. What its block
    entity's ticker moves is not judged: the exception to rest."""
    power = _powered(view, cell)
    if isinstance(power, Unknown):
        return power
    if (_properties(state)["enabled"] == "true") != power:
        return Update(cell, state, (), (), state)
    flipped = state.with_properties(enabled=_text(not power))
    return Update(cell, state, (), ("set", flipped), flipped)


def _next_dispenser(view, cell, state: BlockState):
    """:func:`next_update` for a dispenser or a dropper, or an
    :class:`Unknown` (javap, 26.3): no ``updateShape`` and no footing, and
    ``DispenserBlock.neighborChanged`` (0-113), which ``DropperBlock`` does
    not override: powered at its own cell or the cell above it
    (``hasNeighborSignal``, the cell above read only where its own is not
    powered) and not triggered, it schedules a tick of 4 and is set
    triggered; not powered and triggered, it is set untriggered. Its tick
    fires what it holds, which is not followed."""
    power = _powered(view, cell)
    if power is not True:
        above = _powered(view, _at(cell, "up"))
        if above is True:
            power = True
        elif power is False and above is False:
            power = False
        else:
            power = _merged([v for v in (power, above) if isinstance(v, Unknown)],
                            0, 1)
    if isinstance(power, Unknown):
        return power
    triggered = _properties(state)["triggered"] == "true"
    if power and not triggered:
        fired = state.with_properties(triggered="true")
        return Update(cell, state, (), ("tick", 4, "NORMAL"), fired,
                      (("set", fired),))
    if not power and triggered:
        reset = state.with_properties(triggered="false")
        return Update(cell, state, (), ("set", reset), reset)
    return Update(cell, state, (), (), state)


def _next_chest(view, cell, state: BlockState):
    """:func:`next_update` for a chest, or an :class:`Unknown` (javap, 26.3,
    ``ChestBlock.updateShape`` 0-178; ``ChestBlock`` declares no
    ``neighborChanged``). A dry single chest is judged: a shape update
    from a horizontal side pairs it with the chest there only where that
    is a chest of its own block, not single, facing its way, whose
    connected side points back across that side (``getConnectedDirection``
    0-35), the chest becoming the other half; from any other side, or
    beside anything else, it stays as it is. A double chest and a
    waterlogged one are not judged before phase 4."""
    props = _properties(state)
    if props["waterlogged"] == "true":
        return Unknown(f"no rest rule for a waterlogged chest before phase "
                       f"{_phase_of(state)}", cells=(cell,))
    if props["type"] != "single":
        return Unknown(f"no rest rule for a double chest before phase "
                       f"{_phase_of(state)}", cells=(cell,))
    shape = []
    for side in HORIZONTAL:
        at = _at(cell, side)
        neighbor = view.state(at)
        if neighbor is None:
            return _unread(view, at)
        if neighbor.name != state.name:
            continue
        other = _properties(neighbor)
        if (other["type"] == "single" or other["facing"] != props["facing"]
                or _chest_connected(other) != OPPOSITE[side]):
            continue
        shape.append((side, state.with_properties(type=_OTHER_HALF[other["type"]])))
    return Update(cell, state, tuple(shape), (), shape[0][1] if shape else state)


def _next_barrel(view, cell, state: BlockState):
    """:func:`next_update` for a barrel (javap, 26.3): ``BarrelBlock``
    declares neither ``updateShape`` nor ``neighborChanged``, and its
    ``tick`` (0-27), which rechecks its lid, runs only once a player's
    opening it scheduled one, so nothing changes it, open or shut."""
    return Update(cell, state, (), (), state)


#: The keys of a furnace's block entity whose ticker counts them down by
#: itself while they are above 0 (``AbstractFurnaceBlockEntity.serverTick``,
#: javap, 26.3: the lit time 0-37, and the cooking time 411-433 where it
#: neither burns nor cooks). 26.3 stores each as an int and reads it with
#: ``getIntOr`` at 0 (``loadAdditional`` 27-63); 26.2 stores each as a
#: short and reads it with ``getShortOr`` (javap, 26.2, ``saveAdditional``
#: 5-52, ``loadAdditional`` 27-63). Both take whatever number the tag holds
#: (``TagValueInput.getNumericTag``) and narrow it, to 32 bits or to 16.
_FURNACE_TIMES = ("lit_time_remaining", "cooking_time_spent")

#: The whole-number tags a furnace time is taken from: each game reads one
#: as the number it holds, narrowed to its own width (:data:`_FURNACE_TIMES`).
_WHOLE_TAGS = (TagByte, TagShort, TagInt, TagLong)

#: The least furnace time either game reads as itself: from here to 0 a
#: short, an int and a long narrow to the number they hold, where a value
#: past a short's range can narrow to a time above 0.
_LEAST_SHORT = -32768


def _spent(value) -> bool:
    """Whether a furnace time stored as ``value`` leaves its block entity's
    ticker nothing to count down in either game: left out (read as 0), or
    a whole-number tag from -32768 to 0, which 26.2 and 26.3 both read as
    that number (:data:`_FURNACE_TIMES`). Any other value -- above 0, past
    a short's range, a float, text -- is not taken for spent."""
    return value is None or (isinstance(value, _WHOLE_TAGS)
                             and _LEAST_SHORT <= value <= 0)


def _next_furnace(view, cell, state: BlockState):
    """:func:`next_update` for a furnace, a smoker or a blast furnace, or an
    :class:`Unknown`. ``AbstractFurnaceBlock`` declares neither
    ``updateShape`` nor ``neighborChanged``, so only its block entity's
    ticker changes one (javap, 26.3, ``AbstractFurnaceBlockEntity
    .serverTick``): it burns where it is lit or holds both fuel (slot 1)
    and input (slot 0), 102-114, and counts down a lit time or a cooking
    time above 0 by itself. So one stored unlit, its input slot or its fuel
    slot empty as the game loads them (the view's ``stored_items``) and
    each time spent (:func:`_spent`: left out, or a whole number from
    -32768 to 0, whether stored as 26.2's short or 26.3's int), is at
    rest; any other is not judged before phase 4, since what its ticker
    burns is not followed."""
    burns = Unknown(f"what its block entity's ticker burns is not followed "
                    f"before phase {_phase_of(state)}", cells=(cell,))
    if _properties(state)["lit"] == "true":
        return burns
    held = view.stored_items(cell)
    if held is None or held.unread:
        return Unknown(held.unread if held is not None
                       else f"{cell} holds no container", cells=(cell,))
    filled = {stack.slot for stack in held.stacks}
    if 0 in filled and 1 in filled:
        return burns
    tile = view.block_entity(cell)
    for key in _FURNACE_TIMES:
        if not _spent(None if tile is None else tile.get(key)):
            return burns
    return Update(cell, state, (), (), state)


def _fits(head: BlockState, base: BlockState) -> bool:
    """``PistonHeadBlock.isFittingBase`` (javap, 26.3, 0-69): ``base`` is
    the piston of the arm's ``type``, extended and facing the arm's way."""
    want = PISTONS[0] if _properties(head)["type"] == "normal" else PISTONS[1]
    return (base.name == want and _properties(base)["extended"] == "true"
            and _properties(base)["facing"] == _properties(head)["facing"])


def _next_piston(view, cell, state: BlockState):
    """A piston: ``PistonBaseBlock`` declares no ``updateShape``, so a shape
    update changes nothing, and its ``neighborChanged`` (0-14) is
    ``checkIfExtend`` (0-223, javap, 26.3). Powered and retracted, it
    extends where its structure resolves (block event 0) and is jammed
    where it does not, queuing nothing; unpowered and extended, it
    contracts (block event 1), unless the cell two before it holds a moving
    piston facing its way with a block entity, whose travel in progress
    decides whether it lets go of its block (117-207), which is not judged
    here. ``after`` is the state the event leaves once it has run
    (``triggerEvent`` 0-573): extended at once, or retracted once the
    moving piston it leaves sets its base down 2 ticks later. Extended and
    powered, it is at rest, and headless where no arm of its own stands
    before it."""
    props = _properties(state)
    facing, extended = props["facing"], props["extended"] == "true"
    power = _quasi(view, cell, facing)
    if isinstance(power, Unknown):
        return power
    arm = _at(cell, facing)
    if power and not extended:                                    # 22-73
        found = _structure(view, cell, facing, True)
        if isinstance(found, Unknown):
            return found
        resolves, _push, _destroy, reason, at = found
        if resolves:
            return Update(cell, state, (), ("event", 0, facing),
                          state.with_properties(extended="true"))
        words = (f"is powered and stays retracted: "
                 f"{_blocked_words(view, cell, facing, True, reason, at)}")
        return Update(cell, state, (), (), state, note=("jammed", at, words))
    if not power and extended:                                    # 76-220
        two = _at(arm, facing)
        ahead = view.state(two)                                   # 106-112
        if ahead is None:
            return _unread(view, two, 1)
        if (ahead.name == MOVING and _properties(ahead)["facing"] == facing
                and (view.block_entity(two) is not None
                     or view.block_entity_why(two) is not None)):
            return Unknown(f"the piston at {cell} would retract with a moving "
                           f"piston two before it at {two}: whether it lets go "
                           f"of its block reads a travel in progress",
                           cells=(cell, two), high=1)
        return Update(cell, state, (), ("event", 1, facing),
                      state.with_properties(extended="false"))
    if extended:
        head = view.state(arm)
        if head is None:
            return _unread(view, arm, 1)
        if head.name != ARM or not _fits(head, state):
            words = (f"is extended with no arm before it: {arm} holds {head}; no "
                     f"update gives it one, and what its return leaves in that "
                     f"cell is the block's and the piston's to decide")
            return Update(cell, state, (), (), state, note=("headless", arm, words))
    return Update(cell, state, (), (), state)


def _arm_held(view, cell, state: BlockState):
    """``PistonHeadBlock.canSurvive`` (javap, 26.3, 0-69): behind the arm,
    the piston of its type, extended and facing its way, or a moving
    piston facing its way. An :class:`Unknown` yes or no where that cell
    was not read."""
    facing = _properties(state)["facing"]
    behind = _at(cell, OPPOSITE[facing])
    base = view.state(behind)
    if base is None:
        return _unread(view, behind, 1)
    return _fits(state, base) or (base.name == MOVING
                                  and _properties(base)["facing"] == facing)


def _next_observer(view, cell, state: BlockState):
    """An observer (javap, 26.3): ``ObserverBlock`` declares no
    ``neighborChanged``, and its ``updateShape`` (0-53) changes no state --
    from the side it faces, unpowered and with no tick scheduled, it
    schedules its pulse 2 ticks on (``startSignal`` 0-34), which
    :attr:`Update.watch` says and :attr:`Update.at_rest` does not read,
    since that update comes only when the cell it watches changes. Stored
    powered, it gives 15 out of its back with no tick to clear it: its
    ``tick`` (0-75) is what clears ``powered``, and ``onPlace`` (0-84)
    clears it only as the game itself places the block over another block
    with no tick scheduled -- a structure the game places, never a write
    into a chunk, which is what every writer here makes -- so in a chunk
    nothing ever does, and no shape update starts another pulse while it is
    powered. That is a fault no update makes (``"stuck"``), and its words
    say the condition."""
    if _properties(state)["powered"] == "true":
        facing = _properties(state)["facing"]
        words = (f"is stored powered with no tick to clear it: no update turns "
                 f"it off, so, written into a chunk, it gives 15 out of its "
                 f"back toward {OPPOSITE[facing]} for good (only the game's own "
                 f"placing of it over another block clears it, "
                 f"ObserverBlock.onPlace), and starts no pulse while it is "
                 f"powered")
        return Update(cell, state, (), (), state, note=("stuck", cell, words))
    return Update(cell, state, (), (), state, watch=("tick", 2, "NORMAL"))


def _next_detector(view, cell, state: BlockState):
    """A daylight detector (javap, 26.3): ``DaylightDetectorBlock``
    declares no ``updateShape`` and no ``neighborChanged``, so no update
    changes it; its ``power`` is what its block entity's ticker reads of
    the sky light and the clock every 20 game ticks
    (``updateSignalStrength``), which is the world's, so it is named
    (``"world"``) and never judged."""
    words = ("its power is the sky's and the clock's, read again every 20 "
             "game ticks: what it reads is the world's, which no rule here "
             "follows")
    return Update(cell, state, (), (), state, note=("world", cell, words))


def _next_arm(view, cell, state: BlockState):
    """A piston's arm: it asks whether it stands only at a shape update from
    its base's side (``updateShape`` 0-49), and breaks there where it does
    not (:func:`_arm_held`); its ``neighborChanged`` (0-50) removes
    nothing, handing the update to its base."""
    held = _arm_held(view, cell, state)
    if isinstance(held, Unknown):
        return held
    if held:
        return Update(cell, state, (), (), state)
    side = OPPOSITE[_properties(state)["facing"]]
    return Update(cell, state, ((side, None),), (), None)


def _next_moving(view, cell, state: BlockState):
    """A moving piston: ``MovingPistonBlock`` declares no ``updateShape``
    and no ``neighborChanged`` (javap, 26.3), so no update changes it, and
    it is never at rest. Its block entity's ticker sets down what it
    carries (``PistonMovingBlockEntity.tick``); with none stored the game
    makes it none (``newBlockEntity`` 0-1), nothing sets anything down, and
    nothing breaks it. A block entity that could not be read is not
    judged, nor is one of another type (:func:`_foreign`), which the game
    refuses to set (``LevelChunk.setBlockEntity``, javap, 26.3, 47-96)."""
    why = view.block_entity_why(cell)
    if why is not None:
        return Unknown(why, cells=(cell,), high=1)
    tile = view.block_entity(cell)
    if tile is not None:
        foreign = _foreign(cell, state, tile)
        if foreign is not None:
            return foreign
        words = ("is a travel in progress: its block entity sets down what it "
                 "carries within 2 ticks")
    else:
        words = ("is a moving piston with no block entity: the game makes it "
                 "none and never clears it")
    return Update(cell, state, (), (), state, note=("moving", cell, words))


def _next_lectern(view, cell, state: BlockState):
    """A lectern (javap, 26.3): ``LecternBlock`` declares no
    ``updateShape`` and no ``neighborChanged``, so no update changes it.
    A page turned powers it for 2 ticks (``signalPageChange`` sets
    ``powered`` and schedules the tick that clears it, ``tick`` 0-14), so
    stored powered with no tick scheduled -- as a write into a chunk
    leaves it -- nothing ever clears it: a fault no update makes
    (``"stuck"``), as an observer's is."""
    if _properties(state)["powered"] == "true":
        words = ("is stored powered with no tick to clear it: only the tick a "
                 "page turned schedules turns it off, so, written into a "
                 "chunk, it gives 15 for good")
        return Update(cell, state, (), (), state, note=("stuck", cell, words))
    return Update(cell, state, (), (), state)


def _next_bulb(view, cell, state: BlockState):
    """A waxed copper bulb (javap, 26.3): ``CopperBulbBlock`` declares no
    ``updateShape``, and its ``neighborChanged`` runs ``checkAndFlip``,
    which does nothing where ``hasNeighborSignal`` (:func:`powered`) is its
    ``powered``; where the signal rises it cycles ``lit`` -- a flip -- and
    where it falls only clears ``powered``, both in the tick of the update
    with no tick scheduled. So it is at rest where its ``powered`` is what
    reaches it, whatever its ``lit`` says; an :class:`Unknown` where what
    reaches it cannot be said."""
    signal = _powered(view, cell)
    if isinstance(signal, Unknown):
        return signal
    props = _properties(state)
    if (props["powered"] == "true") == signal:
        return Update(cell, state, (), (), state)
    if signal:
        after = state.with_properties(
            powered="true", lit=_text(props["lit"] != "true"))
    else:
        after = state.with_properties(powered="false")
    return Update(cell, state, (), ("set", after), after)


def _next_tnt(view, cell, state: BlockState):
    """A TNT (javap, 26.4): ``TntBlock`` declares no ``updateShape``, and
    its ``neighborChanged`` (0-23) asks ``hasNeighborSignal``
    (:func:`has_neighbor_signal`) and, where it is true and ``prime``
    answers true -- the world's ``tnt_explodes`` on, as by default -- removes
    the block through ``Level.removeBlock``, a primed entity in its place,
    in the tick of the update and with no tick scheduled. So it is at rest
    where no neighbor signal reaches it; where one does its next update
    takes it away (``("remove",)``), a fault named ``"primed"``, the entity
    never followed; and an :class:`Unknown` where what reaches it cannot be
    said. Its ``unstable`` changes only what a player breaking it does.
    A signal is all this reads: fire beside it (``FireBlock.checkBurnOut``,
    javap 26.4), an explosion (``wasExploded``) and a burning projectile
    (``onProjectileHit``) prime a TNT too, and none of them is judged here
    -- a TNT beside fire or lava reads at rest."""
    signal = _powered(view, cell)
    if isinstance(signal, Unknown):
        return signal
    if not signal:
        return Update(cell, state, (), (), state)
    words = ("is primed at its next neighbor update: a neighbor signal reaches "
             "it, so the game takes the block away, a primed TNT in its place "
             "(TntBlock.neighborChanged and prime, where the world's "
             "tnt_explodes is on), which nothing here follows")
    return Update(cell, state, (), ("remove",), None, note=("primed", cell, words))


# --------------------------------------------------------------------------
# The rails
# --------------------------------------------------------------------------

#: The rail families, by their words in :data:`FAMILIES`.
_RAILS = ("powered rail", "rail")

#: The detector rail's own class, which no rule here judges: its power is
#: the carts on it, and no rule here builds one yet.
_DETECTOR_RAIL = "DetectorRailBlock"

#: The two lines a straight rail runs along (``RailShape``), and the shapes
#: that run across each: ``isSameRailWithPower`` (javap, 26.4, 31-98)
#: refuses a rail lying across the line the chain walks.
_ACROSS = MappingProxyType({
    "east_west": ("north_south", "ascending_north", "ascending_south"),
    "north_south": ("east_west", "ascending_east", "ascending_west"),
})

#: ``findPoweredRailSignal``'s step for each straight shape (javap, 26.4,
#: 51-229), ``(forward, back)``, each ``(dx, dy, dz, flat)``: the cell it
#: looks at next, and whether it looks at the cell under that one too (on
#: the flat, and on a slope going down). A slope walks along its line,
#: ``east_west`` or ``north_south``, which is what it tests the next rail
#: against.
_CHAIN_STEPS = MappingProxyType({
    "north_south": (((0, 0, 1, True), (0, 0, -1, True)), "north_south"),
    "east_west": (((-1, 0, 0, True), (1, 0, 0, True)), "east_west"),
    "ascending_east": (((-1, 0, 0, True), (1, 1, 0, False)), "east_west"),
    "ascending_west": (((-1, 1, 0, False), (1, 0, 0, True)), "east_west"),
    "ascending_north": (((0, 0, 1, True), (0, 1, -1, False)), "north_south"),
    "ascending_south": (((0, 1, 1, False), (0, 0, -1, True)), "north_south"),
})

#: How deep the chain reaches: ``findPoweredRailSignal`` answers false at
#: depth 8 or more (javap, 26.4, 0-8), so a rail is carried by one with a
#: neighbor signal at most eight rails along its line.
RAIL_CHAIN_DEPTH = 8

#: The slopes, and the side each climbs to: ``shouldBeRemoved`` (javap,
#: 26.4, 13-129) wants a rigid top there as well as under the rail.
_CLIMBS = MappingProxyType({
    "ascending_east": "east", "ascending_west": "west",
    "ascending_north": "north", "ascending_south": "south",
})


def _is_rail_block(state: BlockState) -> bool:
    """``BaseRailBlock.isRail``: a rail of the game's ``rails`` tag, whose
    block is a ``BaseRailBlock`` -- the four rails, by their classes."""
    return "BaseRailBlock" in classes_of(state.name)


def _chain_step(state: BlockState, cell, forward: bool):
    """Where ``findPoweredRailSignal`` looks next from the rail ``state`` at
    ``cell``: ``(next cell, flat, line)``. A shape the walk does not step
    for (a curve, which no powered rail has) looks at its own cell, as the
    game's ``default`` branch does."""
    shape = _properties(state)["shape"]
    found = _CHAIN_STEPS.get(shape)
    if found is None:
        return cell, True, shape
    steps, line = found
    dx, dy, dz, flat = steps[0 if forward else 1]
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz), flat, line


def _same_rail_with_power(view, origin: BlockState, cell, forward: bool,
                          depth: int, line: str):
    """``PoweredRailBlock.isSameRailWithPower`` (javap, 26.4, 0-141): the
    block at ``cell`` is ``origin``'s own block, does not lie across
    ``line``, and is powered, with a neighbor signal or a chain of its own
    -- a yes, a no, or an unknown yes or no."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell, high=1)
    if state.name != origin.name:
        return False
    if _properties(state)["shape"] in _ACROSS.get(line, ()):
        return False
    stored = _properties(state)["powered"] == "true"
    if view.__class__ is _Unsure and cell in view.unsure:
        stored = Unknown(view.unsure[cell].reasons, cells=view.unsure[cell].cells,
                         high=1)
    if stored is False:
        return False
    carried = _any_positive(each() for each in (
        lambda: _powered(view, cell),
        lambda: _find_rail_signal(view, cell, state, forward, depth + 1)))
    if stored is True or carried is False:
        return carried
    return _merged((stored,) + ((carried,) if isinstance(carried, Unknown) else ()),
                   0, 1)


def _find_rail_signal(view, cell, state: BlockState, forward: bool, depth: int):
    """``PoweredRailBlock.findPoweredRailSignal`` (javap, 26.4, 0-297),
    line by line: false at depth 8 or more; else one step along the
    rail's line, a level up where a slope climbs, and the rail there
    asked :func:`_same_rail_with_power`, and on the flat or going down a
    slope the cell under it asked too where the first is not."""
    if depth >= RAIL_CHAIN_DEPTH:
        return False
    at, flat, line = _chain_step(state, cell, forward)
    looks = [lambda: _same_rail_with_power(view, state, at, forward, depth, line)]
    if flat:
        below = (at[0], at[1] - 1, at[2])
        looks.append(lambda: _same_rail_with_power(view, state, below, forward,
                                                   depth, line))
    return _any_positive(each() for each in looks)


def rail_chain(view: PlanView, cell, forward: bool):
    """``PoweredRailBlock.findPoweredRailSignal`` of the powered or
    activator rail at ``cell``, at depth 0, ``forward`` or back: whether a
    rail of its own block, in line, lying along it and powered, carries it
    a neighbor signal through at most eight such rails -- ``True``,
    ``False``, or an unknown yes or no where a cell it reads was not read.
    Forward is the game's ``true``: south on ``north_south``, west on
    ``east_west``, and on a slope the way the game's switch goes (javap,
    26.4, 51-229). It reads the rails' stored ``powered``, never what it
    would settle to. ``NBTError`` for a cell that holds no powered or
    activator rail."""
    _refuse_experimental(view)
    cell = _cell(cell)
    if not isinstance(forward, bool):
        raise NBTError(f"forward={forward!r}: say True or False")
    state = _of_family(view, cell, ("powered rail",),
                       "a powered rail or an activator rail")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _find_rail_signal(view, cell, state, forward, 0)


def _rail_chain_cells(view, cell, state: BlockState) -> set:
    """Every cell :func:`_find_rail_signal` may read a rail's ``powered``
    at from ``cell``, either way, whatever the rails it meets have stored:
    the rails of ``state``'s block along its line, each lying along it,
    each step and the cell under it where the walk looks there, to its
    depth. What a settle's dependency graph takes from a powered rail."""
    found: set = set()

    def walk(at_cell, at_state, forward: bool, depth: int) -> None:
        if depth >= RAIL_CHAIN_DEPTH:
            return
        at, flat, line = _chain_step(at_state, at_cell, forward)
        for each in ((at, (at[0], at[1] - 1, at[2])) if flat else (at,)):
            other = view.state(each)
            if (other is None or other.name != state.name
                    or _properties(other)["shape"] in _ACROSS.get(line, ())):
                continue
            if each not in found:
                found.add(each)
            walk(each, other, forward, depth + 1)

    for forward in (True, False):
        walk(cell, state, forward, 0)
    found.discard(cell)
    return found


def _rail_removed(view, cell, state: BlockState):
    """``BaseRailBlock.shouldBeRemoved`` (javap, 26.4, 0-129): no rigid top
    under the rail, or on a slope none on the side it climbs to -- a yes,
    a no, or an unknown yes or no where a cell it reads was not read."""
    looks = [_at(cell, "down")]
    climbs = _CLIMBS.get(_properties(state)["shape"])
    if climbs is not None:
        looks.append(_at(cell, climbs))
    unsure = []
    for at in looks:
        under = view.state(at)
        if under is None:
            unsure.append(_unread(view, at, high=1))
        elif not _mechanics(under).rigid:
            return True
    if unsure:
        return _merged(unsure, 0, 1)
    return False


def _rail_survives(view, cell, state: BlockState):
    """``BaseRailBlock.canSurvive`` (javap, 26.4, 0-8): a rigid top under
    it, whatever its shape -- the side a slope climbs to is asked only at
    a neighbor update (:func:`_rail_removed`)."""
    at = _at(cell, "down")
    under = view.state(at)
    if under is None:
        return _unread(view, at, high=1)
    return _mechanics(under).rigid


def _waterlogged_rail(cell, state: BlockState) -> Unknown | None:
    """The :class:`Unknown` a waterlogged rail of either family is, in the
    trapdoor's words: ``BaseRailBlock.updateShape`` (javap, 26.4, 0-29)
    schedules the water's tick, which nothing here follows; else None."""
    if _properties(state).get("waterlogged") != "true":
        return None
    return Unknown(f"no rest rule for a waterlogged "
                   f"{_named_block(state).partition(' ')[2]} before phase "
                   f"{_phase_of(state)}: its updates schedule the water's tick, "
                   f"which nothing here follows", cells=(cell,))


def _next_powered_rail(view, cell, state: BlockState):
    """:func:`next_update` for a powered or an activator rail, or an
    :class:`Unknown` (javap, 26.4): ``BaseRailBlock.updateShape`` changes
    nothing of a dry one, and its ``neighborChanged`` removes it where
    ``shouldBeRemoved`` (:func:`_rail_removed`), else runs
    ``PoweredRailBlock.updateState``: ``powered`` becomes
    ``hasNeighborSignal`` (:func:`powered`) or the chain either way
    (:func:`rail_chain`, forward first), and where that differs it is set
    through ``setBlockAndUpdate`` in the tick of the update, with no tick
    scheduled, then the block under it updated, and on a slope the block
    over it. So one whose ``powered`` is what that reads rests. A
    waterlogged one is not judged: its updates schedule the water."""
    wet = _waterlogged_rail(cell, state)
    if wet is not None:
        return wet
    removed = _rail_removed(view, cell, state)
    if isinstance(removed, Unknown):
        return removed
    if removed:
        return Update(cell, state, (), ("remove",), None)
    carried = _any_positive(each() for each in (
        lambda: _powered(view, cell),
        lambda: _find_rail_signal(view, cell, state, True, 0),
        lambda: _find_rail_signal(view, cell, state, False, 0)))
    if isinstance(carried, Unknown):
        return carried
    if (_properties(state)["powered"] == "true") == carried:
        return Update(cell, state, (), (), state)
    after = state.with_properties(powered=_text(carried))
    return Update(cell, state, (), ("set", after), after)


#: The cells, as offsets, whose block a plain rail's neighbor update may
#: name as the block that changed: every cell within two blocks of it
#: counted along the axes, nearest first, then in offset order. A source
#: names itself to the neighbors of a cell beside it at the farthest
#: (``Level.updateNeighborsAt``; javap, 26.4: ``LeverBlock.updateNeighbours``,
#: ``RedstoneTorchBlock.notifyNeighbors``, ``DefaultRedstoneWireEvaluator``).
_RAIL_SOURCE_REACH = tuple(sorted(
    ((dx, dy, dz) for dx in range(-2, 3) for dy in range(-2, 3)
     for dz in range(-2, 3) if 1 <= abs(dx) + abs(dy) + abs(dz) <= 2),
    key=lambda offset: (sum(map(abs, offset)), offset)))


def _next_rail(view, cell, state: BlockState):
    """:func:`next_update` for a plain rail, or an :class:`Unknown` (javap,
    26.4): ``BaseRailBlock.updateShape`` changes nothing of a dry one, and
    its ``neighborChanged`` removes it where ``shouldBeRemoved``
    (:func:`_rail_removed`), else runs ``RailBlock.updateState``, which
    turns it (``updateDir``) only where the block that changed is a
    signal source and the rail has three potential connections
    (``RailState.countPotentialConnections``: a rail beside it on a side,
    at its level, a level up or a level down). Which way it turns is the
    rail state's whole rule, which no rule here ports. The block that
    changed is the one ``Level.updateNeighborsAt`` names, and a source
    names itself to the neighbors of a cell beside it -- dust of its own
    cell's and each neighbor's (``DefaultRedstoneWireEvaluator``), a torch
    of each cell beside it, a lever or a button of the block it hangs on,
    a diode of the cell it faces -- so of every cell within two blocks of
    it, counted along the axes (:data:`_RAIL_SOURCE_REACH`). So a rail
    with three such rails beside it and a signal source within two
    blocks of it is not judged; any other dry one rests. A waterlogged one
    is not judged: its updates schedule the water."""
    wet = _waterlogged_rail(cell, state)
    if wet is not None:
        return wet
    removed = _rail_removed(view, cell, state)
    if isinstance(removed, Unknown):
        return removed
    if removed:
        return Update(cell, state, (), ("remove",), None)
    rest = Update(cell, state, (), (), state)
    unsure = []
    sources = []
    for dx, dy, dz in _RAIL_SOURCE_REACH:
        at = (cell[0] + dx, cell[1] + dy, cell[2] + dz)
        neighbor = view.state(at)
        if neighbor is None:
            unsure.append(_unread(view, at, high=1))
        elif mechanics(neighbor.name).source:
            sources.append(at)
    if not sources and not unsure:
        return rest
    # Each side: a rail there (1), none (0), or not read (None).
    rails, open_sides, unread = 0, 0, []
    for side in HORIZONTAL:
        beside = _at(cell, side)
        found = 0
        for at in (beside, _at(beside, "up"), _at(beside, "down")):
            neighbor = view.state(at)
            if neighbor is None:
                unread.append(_unread(view, at, high=1))
                found = None
            elif _is_rail_block(neighbor):
                found = 1
                break
        if found == 1:
            rails += 1
        elif found is None:
            open_sides += 1
    if not rails <= 3 <= rails + open_sides:
        return rest
    if open_sides or not sources:
        return _merged(unsure + unread, 0, 1)
    return Unknown(f"{_named_block(state)} with three rails beside it and a "
                   f"signal source within two blocks of it, at {sources[0]}, "
                   f"may turn at its next neighbor update (RailBlock.updateState): "
                   f"which way it turns is the rail's own rule, which nothing "
                   f"here follows",
                   cells=(cell, *sources))


_NEXT = {"dust": _next_dust, "repeater": _next_repeater, "torch": _next_torch,
         "wall torch": _next_torch, "lamp": _next_lamp, "lever": _next_lever,
         "comparator": _next_comparator, "hopper": _next_hopper,
         "dispenser": _next_dispenser, "dropper": _next_dispenser,
         "chest": _next_chest, "barrel": _next_barrel, "furnace": _next_furnace,
         "smoker": _next_furnace, "blast furnace": _next_furnace,
         "piston": _next_piston, "piston arm": _next_arm,
         "moving piston": _next_moving, "observer": _next_observer,
         "daylight detector": _next_detector, "trapdoor": _next_trapdoor,
         "lectern": _next_lectern, "bulb": _next_bulb, "note": _next_note,
         "powered rail": _next_powered_rail, "rail": _next_rail,
         "tnt": _next_tnt}


def _next(view, cell, state: BlockState):
    """:func:`next_update` for a cell of the fifteen families, the five
    containers, the arm, the moving piston, the observer, the daylight
    detector or the TNT: an :class:`Update`, or the :class:`Unknown` an
    answer it needed is."""
    return _NEXT[_kind_of(state)](view, cell, state)


#: The phase that brings each block's rules, by a class of its block,
#: ahead of phase 4, which completes the model and brings every other block
#: this model does not judge -- a trapped chest, a copper chest, a double
#: or a waterlogged chest, a lit furnace, a button among them. None is
#: left ahead of it: phase 3 brought the piston's. Every message that names
#: a phase takes it from here (:func:`_phase_of`), so no report names two
#: phases for one block.
_RULE_PHASES: tuple = ()


def _phase_of(state: BlockState) -> int:
    """The phase that brings the rules for ``state``'s block
    (:data:`_RULE_PHASES`): its rest rule, and for a block whose signal
    reads the world (:func:`_world_signal`), the rule for that signal."""
    chain = set(classes_of(state.name))
    return next((phase for name, phase in _RULE_PHASES if name in chain), 4)


def _no_rest_rule(state: BlockState) -> str:
    """Why a block outside the fifteen families, the five containers, the arm,
    the moving piston, the observer, the daylight detector and the TNT is
    not judged. A detector rail names its reason: its power is the carts on
    it, which a rule here would have to read, and no rule here builds one
    yet (its analog signal names phase 4, as every other unruled reading
    does)."""
    if _DETECTOR_RAIL in classes_of(state.name):
        return (f"no rest rule for {_named_block(state)}: it is powered by the "
                f"carts on it, which nothing here follows, and no rule here "
                f"builds one yet")
    return f"no rest rule for {_named_block(state)} before phase {_phase_of(state)}"


#: The blocks a rest rule here judges, in a refusal's words.
_JUDGED_WORDS = ("dust, a repeater, a redstone torch, a lamp, a lever, a "
                 "comparator, a hopper, a dispenser, a dropper, a chest, a "
                 "barrel, a furnace, a smoker, a blast furnace, a piston, a "
                 "piston arm, a moving piston, an observer, a daylight "
                 "detector, a trapdoor, a lectern, a waxed copper bulb, a "
                 "TNT, a note block, a powered or an activator rail or a rail")


def _no_rule(state: BlockState) -> str:
    """Why :func:`next_update` gives no answer for a block."""
    if _considered(state):
        return _no_rest_rule(state)
    return (f"no rule here says what an update does to {_named_block(state)}: "
            f"only to {_JUDGED_WORDS}")


def next_update(view: PlanView, cell):
    """What the game's next round of updates would do to the cell, with no
    stimulus: one shape update from each of its six sides and one neighbor
    update, as an :class:`Update`.

    Asked of the fifteen families, the five containers, the arm, the moving
    piston, the observer, the daylight detector and the TNT alone. Any other
    block, a cell of them whose rule does not judge it as it stands -- a
    double chest, a lit furnace -- and a cell whose answer reads something
    that could not be read -- a chunk nobody generated, a block entity of
    another type, an entity where the game looks for one -- is an
    :class:`Unjudged` saying why, as is a cell that could not be read."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        return Unjudged(cell, None, view.why(cell) or f"{cell} was not read")
    if _kind_of(state) is None:
        return Unjudged(cell, state, _no_rule(state))
    found = _next(view, cell, state)
    if isinstance(found, Unknown):
        return Unjudged(cell, state, found.reason)
    return found


#: How a footing's kind holds a block up, in a fault's words.
_FOOTING_WORDS = MappingProxyType({
    "dust": "a sturdy top or a hopper",
    "rigid": "a rigid top",
    "center": "a top sturdy at its middle",
    "full": "a whole sturdy face toward it",
})


def _listed(words) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def _sides_words(state: BlockState) -> str:
    """A dust's sides in words: a dot, a cross, or the sides it joins."""
    props = _properties(state)
    joined = [side for side in HORIZONTAL if props[side] != "none"]
    if not joined:
        return "a dot"
    if len(joined) == 4 and all(props[side] == "side" for side in joined):
        return "a cross"
    climbs = [side for side in joined if props[side] == "up"]
    words = "joined " + _listed(joined)
    if climbs:
        words += f", climbing {_listed(climbs)}"
    return words


def _level_words(value) -> str:
    """A signal in a message: a number, or the range an unknown lies in."""
    if isinstance(value, Unknown):
        return f"{value.low} to {value.high}"
    return str(value)


def _because(view, update: Update, changed: tuple) -> str:
    """What ``update`` would do, in the words of the block's rule."""
    stored, after = update.stored, update.after
    if after is None and _family(stored) in _RAILS:
        climbs = _CLIMBS.get(_properties(stored)["shape"])
        more = (f", and one on its {climbs} side, which it climbs to"
                if climbs is not None else "")
        return (f"would break at its next neighbor update: "
                f"{_named_block(stored)} needs a rigid top under it{more}")
    if after is None:
        side = next(side for side, result in update.shape if result is None)
        if _arm_rest(stored) == "piston arm":
            behind = _at(update.cell, side)
            return (f"would break at a shape update from {side}: a piston arm "
                    f"needs its own extended piston behind it, and {behind} "
                    f"holds {view.state(behind)}")
        kind = dict(_rule_of(update.cell, stored))[side]
        return (f"would break at a shape update from {side}: "
                f"{_named_block(stored)} needs {_FOOTING_WORDS[kind]} there")

    def first(prop: str):
        was = _properties(stored)[prop]
        return next((side for side, result in update.shape
                     if result is not None and _properties(result)[prop] != was),
                    None)

    now = _properties(after)
    family = _kind_of(stored) or _settle_kind(stored)
    parts = []
    if family == "dust":
        reshaped = [side for side in HORIZONTAL if side in changed]
        if reshaped:
            by = next(side for side, _result in update.shape)
            parts.append(f"would reshape to {_sides_words(after)} at a shape "
                         f"update from {by}")
        if "power" in changed:
            parts.append(f"would become power {now['power']} at its next "
                         f"neighbor update (it is {_properties(stored)['power']})")
    elif family == "repeater":
        if "locked" in changed:
            lock = now["locked"] == "true"
            parts.append(f"would {'lock' if lock else 'unlock'} at a shape update "
                         f"from {first('locked')}: "
                         f"{'a powered' if lock else 'no powered'} diode beside it")
        if "powered" in changed:
            on = now["powered"] == "true"
            given = _diode_input(view, update.cell, stored)
            parts.append(f"would {'turn on' if on else 'turn off'} "
                         f"{update.neighbor[1]} ticks after its next neighbor "
                         f"update: its input is {_level_words(given)}")
    elif family in _TORCHES:
        lit = now["lit"] == "true"
        where = "stands on" if family == "torch" else "hangs on"
        parts.append(f"would {'light' if lit else 'go dark'} 2 ticks after its "
                     f"next neighbor update: the block it {where} is "
                     f"{'not powered' if lit else 'powered'}")
    elif family == "lamp":
        if now["lit"] == "true":
            parts.append("would light at its next neighbor update")
        else:
            parts.append("would go dark 4 ticks after its next neighbor update: "
                         "nothing powers it")
    elif family == "comparator":
        delay = update.neighbor[1]
        output = dict(update.block_entity).get("OutputSignal")
        if output is not None:
            had = _stored_output(view, update.cell, stored)
            parts.append(f"would set its output to {output} (it stores "
                         f"{_level_words(had)}) {delay} ticks after its next "
                         f"neighbor update")
        if "powered" in changed:
            on = now["powered"] == "true"
            given = _comparator_input(view, update.cell, stored)
            side = _alternate(view, update.cell, stored)
            parts.append(f"would {'turn on' if on else 'turn off'} {delay} ticks "
                         f"after its next neighbor update: its input is "
                         f"{_level_words(given)}, its side {_level_words(side)}, "
                         f"in {now['mode']} mode")
    elif family == "hopper":
        if now["enabled"] == "true":
            parts.append("would unlock at its next neighbor update: nothing "
                         "powers it")
        else:
            parts.append("would lock at its next neighbor update: something "
                         "powers it")
    elif family in ("dispenser", "dropper"):
        if now["triggered"] == "true":
            where = ("" if _powered(view, update.cell) is True
                     else ", at the cell above it")
            parts.append(f"would fire {update.neighbor[1]} ticks after its next "
                         f"neighbor update: it is powered{where}; what it fires "
                         f"is not followed")
        else:
            parts.append("would reset at its next neighbor update: nothing "
                         "powers it or the cell above it")
    elif family == "chest":
        side = update.shape[0][0]
        parts.append(f"would pair with the chest at {_at(update.cell, side)} at "
                     f"its next shape update")
    elif family == "piston":
        if now["extended"] == "true":
            parts.append("would extend at its next neighbor update: it is powered")
        else:
            parts.append("would retract at its next neighbor update: nothing "
                         "powers it")
    elif family == "bulb":
        if "lit" in changed:
            parts.append(f"would {'light' if now['lit'] == 'true' else 'go dark'} "
                         f"at its next neighbor update: something powers it, "
                         f"and a rising signal flips it")
        else:
            parts.append(f"would set powered=false at its next neighbor update, "
                         f"staying {'lit' if now['lit'] == 'true' else 'dark'}: "
                         f"nothing powers it")
    elif family == "trapdoor":
        on = now["powered"] == "true"
        why = "it is powered" if on else "nothing powers it"
        if "open" in changed:
            parts.append(f"would {'open' if on else 'shut'} at its next "
                         f"neighbor update: {why}")
        else:
            parts.append(f"would set powered={now['powered']} at its next "
                         f"neighbor update, staying "
                         f"{'open' if now['open'] == 'true' else 'shut'}: {why}")
    elif family == "powered rail":
        if now["powered"] == "true":
            why = ("something powers it" if _powered(view, update.cell) is True
                   else f"a chain of powered rails of its own block in line "
                        f"carries it a neighbor signal, within "
                        f"{RAIL_CHAIN_DEPTH}")
        else:
            why = (f"nothing powers it, and no chain of powered rails of its "
                   f"own block in line carries it one within {RAIL_CHAIN_DEPTH}")
        parts.append(f"would set powered={now['powered']} at its next neighbor "
                     f"update: {why}")
    elif family == "note":
        if "instrument" in changed:
            gives = _note_instrument(view, update.cell)
            words = gives.reason if isinstance(gives, Unknown) else gives[1]
            parts.append(f"would take the instrument {now['instrument']} at a "
                         f"shape update from {first('instrument')} (it holds "
                         f"{_properties(stored)['instrument']}): {words}")
        if "powered" in changed:
            if now["powered"] == "true":
                sounds = _note_sounds(view, update.cell, stored)
                if sounds:
                    how = "sounding its note"
                elif sounds is None:
                    how = "sounding its note only if the cell over it is air"
                else:
                    how = (f"sounding no note, with "
                           f"{_the(view.state(_at(update.cell, 'up')))} "
                           f"over it")
                parts.append(f"would set powered=true at its next neighbor "
                             f"update, {how}: something powers it; "
                             f"the note is not followed")
            else:
                parts.append("would set powered=false at its next neighbor "
                             "update: nothing powers it")
    return "; ".join(parts)


def _fault(view, update: Update) -> RestFault:
    """The :class:`RestFault` an update that is not at rest makes, or one
    at rest whose note is a fault (``"headless"``, ``"moving"``,
    ``"stuck"``); a TNT's removal is ``"primed"``, by its neighbor update,
    in the words of its note."""
    stored, after = update.stored, update.after
    if update.note[:1] == ("primed",):
        return RestFault(update.cell, stored, "primed", (), None, "neighbor", 0,
                         update.note[2])
    if update.at_rest:
        return RestFault(update.cell, stored, update.note[0], (), stored, "", 0,
                         update.note[2])
    by = f"shape:{update.shape[0][0]}" if update.shape else "neighbor"
    delay = (update.neighbor[1]
             if by == "neighbor" and update.neighbor[:1] == ("tick",) else 0)
    if after is None:
        return RestFault(update.cell, stored, "breaks", (), None, by, delay,
                         _because(view, update, ()))
    was, now = _properties(stored), _properties(after)
    changed = tuple(sorted(key for key in set(was) | set(now)
                           if was.get(key) != now.get(key)))
    return RestFault(update.cell, stored, "stale", changed, after, by, delay,
                     _because(view, update, changed),
                     tuple(sorted(key for key, _value in update.block_entity)))


#: Every block that takes part in a machine by its state, by its state.
_CONSIDERED: dict[BlockState, bool] = {}


def _considered(state: BlockState) -> bool:
    """:func:`considered` for a state already as the game loads it."""
    found = _CONSIDERED.get(state)
    if found is None:
        record = _mechanics(state)
        found = _CONSIDERED[state] = bool(
            record.source or record.analog or family_of(state.name) is not None)
    return found


def considered(state) -> bool:
    """Whether a rest report must name the block ``state``, judged or not:
    a signal source (``Mechanics.source``), a block that reads a signal
    (``family_of`` is not None), or one a comparator reads
    (``Mechanics.analog``). Stone, glass and air are none of them.
    ``state`` is read as the game loads it."""
    return _considered(loads_as(state))


def _cells_of(cells) -> tuple:
    """``cells`` as a sorted tuple of distinct cells, each refused by name
    where it is not one."""
    if isinstance(cells, (str, bytes)):
        raise NBTError(f"{cells!r} is not a collection of cells")
    try:
        each = list(cells)
    except TypeError:
        raise NBTError(f"{cells!r} is not a collection of cells") from None
    return tuple(sorted({_cell(cell) for cell in each}))


#: The order a rest report counts the families and the containers in, and
#: its words for each.
_COUNTED = (("dust", "dust", "dust"), ("repeater", "repeater", "repeaters"),
            ("torch", "torch", "torches"), ("lamp", "lamp", "lamps"),
            ("lever", "lever", "levers"),
            ("comparator", "comparator", "comparators"),
            ("hopper", "hopper", "hoppers"),
            ("dispenser", "dispenser", "dispensers"),
            ("dropper", "dropper", "droppers"), ("chest", "chest", "chests"),
            ("barrel", "barrel", "barrels"), ("furnace", "furnace", "furnaces"),
            ("smoker", "smoker", "smokers"),
            ("blast furnace", "blast furnace", "blast furnaces"),
            ("piston", "piston", "pistons"),
            ("piston arm", "piston arm", "piston arms"),
            ("moving piston", "moving piston", "moving pistons"),
            ("trapdoor", "trapdoor", "trapdoors"),
            ("lectern", "lectern", "lecterns"),
            ("bulb", "copper bulb", "copper bulbs"),
            ("note", "note block", "note blocks"),
            ("powered rail", "powered or activator rail",
             "powered or activator rails"),
            ("rail", "rail", "rails"),
            ("tnt", "TNT", "TNTs"),
            ("observer", "observer", "observers"),
            ("daylight detector", "daylight detector", "daylight detectors"))

#: What a report reading none of them says it read: the words it said
#: before the piston, the arm and the moving piston were counted, kept
#: byte for byte so that every report with no piston reads as it did.
_NONE_COUNTED = ("no dust, repeater, redstone torch, lamp, lever, comparator, "
                 "hopper, dispenser, dropper, chest, barrel, furnace, smoker or "
                 "blast furnace")


def _hoppers_line(hoppers: int) -> str:
    """The exception to rest, where a report read hoppers: their block
    entities tick by themselves (:func:`ticker`), and what they move is not
    judged."""
    if hoppers == 1:
        return "1 hopper moves items on its own; what it moves is not judged."
    return (f"{hoppers} hoppers move items on their own; what they move is "
            f"not judged.")

#: What every static report ends with (D7): it says what it read, never
#: that anything ran.
_D7 = "This says it sits as written. Nothing here has run it."


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _section(title: str, lines) -> list:
    """A report's section: ``N title:`` and its lines, or ``0 title``."""
    lines = list(lines)
    if not lines:
        return [f"0 {title}"]
    return [f"{len(lines)} {title}:"] + [f"  {line}" for line in lines]


class RestReport:
    """What :func:`rest_state` found: ``read`` (the cells it read),
    ``judged`` (the cells of the fifteen families, the five containers, the
    arm, the moving piston, the observer and the TNT whose rule ran and
    judged them), ``faults`` (a :class:`RestFault`
    for each judged cell the game would change with no stimulus, or would
    never leave so: a headless piston, a moving piston, a stuck observer, a
    primed TNT),
    ``intended`` (the
    same, on cells the caller declared not at rest), ``jammed`` (a
    :class:`Jammed` for each powered piston held back, at rest by the game
    whatever the caller declared) and ``unjudged`` (an
    :class:`Unjudged` for each cell no rule here judged: a signal source, a
    reader or an analog block outside them, a daylight detector, whose power
    is the world's, a cell of them its rule does
    not judge as it stands or whose answer reads something that could not
    be read, and a cell that could not be read). Every list is sorted by
    cell. There is no yes or no on it: a caller reads ``faults`` and
    ``unjudged``, and :meth:`text` says both."""

    __slots__ = ("read", "judged", "faults", "intended", "unjudged", "_counts",
                 "jammed")

    def __init__(self, read: int, judged: int, faults: tuple, intended: tuple,
                 unjudged: tuple, counts: dict, jammed: tuple = ()):
        self.read = read
        self.judged = judged
        self.faults = faults
        self.intended = intended
        self.unjudged = unjudged
        self._counts = counts
        self.jammed = tuple(jammed)

    def __eq__(self, other) -> bool:
        if not isinstance(other, RestReport):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name)
                   for name in self.__slots__)

    def __hash__(self) -> int:
        return hash((self.read, self.judged, self.faults, self.intended,
                     self.unjudged, self.jammed))

    def text(self) -> str:
        """The report as lines: what was read, and where it read hoppers
        that what they move is not judged, the exception to rest; what
        would change, what was declared not at rest, the pistons held back
        where there are any, what was not judged, and the sentence every
        static report ends with."""
        counts = self._counts
        found = [_count(counts[family], one, many)
                 for family, one, many in _COUNTED if counts[family]]
        others = counts["others"]
        named = ", ".join(found) if found else _NONE_COUNTED
        first = (f"read {_count(self.read, 'cell', 'cells')}: {named}; "
                 f"{_count(others, 'other', 'others')}")
        if counts["unread"]:
            first += f"; {counts['unread']} more could not be read"
        lines = [first]
        if counts["hopper"]:
            lines.append(_hoppers_line(counts["hopper"]))
        lines += _section("would change", self.faults)
        lines += _section("declared not at rest", self.intended)
        if self.jammed:
            lines += _section("jammed", self.jammed)
        lines += _section("not judged", self.unjudged)
        lines.append(_D7)
        return "\n".join(lines)

    def __repr__(self) -> str:
        jammed = f", {len(self.jammed)} jammed" if self.jammed else ""
        return (f"<RestReport {self.judged} judged, {len(self.faults)} would "
                f"change{jammed}, {len(self.unjudged)} not judged>")


def rest_state(view: PlanView, cells=None, *, intended=()) -> RestReport:
    """Whether the cells sit at rest: every cell of ``cells`` (the view's
    plan where none are given) holding one of the fifteen families, the five
    containers, an arm, a moving piston, an observer or a TNT is judged by
    :func:`next_update`,
    and is at rest where the next round of updates would change nothing
    (no block changes without a stimulus; a hopper's and a furnace's block
    entities tick by themselves, and what they do is not judged). A piston
    extended with no arm before it, and a moving piston, are faults though
    no update changes them, and so is an observer stored powered, which
    nothing clears once written into a chunk, and a TNT a neighbor signal
    reaches, which its next update primes (``"primed"``); a powered piston held back
    by what stands before it is at rest by the game, and is listed under
    :attr:`RestReport.jammed`, whatever ``intended`` says. A fault on a
    cell of ``intended`` -- a cell the caller declares not at rest -- is
    listed under :attr:`RestReport.intended`, never dropped.

    A signal source, a reader or an analog block outside them
    (:func:`considered`: a button, a trapped chest) is listed
    as not judged, with why, and so is a daylight detector, whose power is
    the sky's and the clock's, which the model takes as the world's; as is
    a cell of them its rule does not judge
    as it stands (a double chest, a lit furnace) or whose answer reads
    something that could not be read, and a cell that could not be read.
    Any other block -- stone, glass, air -- is counted as read and nothing
    else."""
    _refuse_experimental(view)
    asked = _cells_of(view.cells if cells is None else cells)
    declared = set(_cells_of(intended))
    counts = dict.fromkeys([family for family, _one, _many in _COUNTED]
                           + ["others", "unread"], 0)
    judged = 0
    faults, held, unjudged, jammed = [], [], [], []
    for cell in asked:
        state = view.state(cell)
        if state is None:
            counts["unread"] += 1
            unjudged.append(Unjudged(cell, None, view.why(cell) or f"{cell} was not read"))
            continue
        family = _kind_of(state)
        if family is None:
            counts["others"] += 1
            if _considered(state):
                unjudged.append(Unjudged(cell, state, _no_rest_rule(state)))
            continue
        counts["torch" if family == "wall torch" else family] += 1
        found = _next(view, cell, state)
        if isinstance(found, Unknown):
            unjudged.append(Unjudged(cell, state, found.reason))
            continue
        if found.note[:1] == ("world",):
            # At rest by every update, its power the world's: named.
            unjudged.append(Unjudged(cell, state, found.note[2]))
            continue
        judged += 1
        if found.at_rest and found.note[:1] == ("jammed",):
            jammed.append(Jammed(cell, state, found.note[1], found.note[2]))
        elif not found.at_rest or found.note:
            (held if cell in declared else faults).append(_fault(view, found))
    read = len(asked) - counts["unread"]
    return RestReport(read, judged, tuple(faults), tuple(held), tuple(unjudged),
                      counts, tuple(jammed))


# --------------------------------------------------------------------------
# For the power view, and for settling
# --------------------------------------------------------------------------

#: The properties that aim a block's signal, which :func:`output_sides`
#: holds as stored, every other property free.
_AIMED = ("facing", "face", "axis", "rotation", "orientation")

_COULD: dict[tuple, tuple] = {}
_READER: dict[str, bool] = {}


def _could_give(state: BlockState, strong: bool) -> tuple:
    """The sides, in :data:`SIDES` order, toward which some state of
    ``state``'s block aimed as ``state`` is gives a signal other than 0,
    weak or ``strong``: every property but the aiming ones free, and a
    signal that reads the world counting as one that could."""
    props = _properties(state)
    takes = properties_of(state.name) or {}
    fixed = tuple((key, props[key]) for key in _AIMED if key in takes and key in props)
    key = (state.name, fixed, strong)
    found = _COULD.get(key)
    if found is None:
        held = dict(fixed)
        free = sorted(name for name in takes if name not in held)
        gives: set = set()
        for combo in itertools.product(*(takes[name] for name in free)):
            record = mechanics(state.name, {**held, **dict(zip(free, combo))})
            signals = record.strong if strong else record.weak
            gives.update(side for side in SIDES if signals[_ASKED[side]] != 0)
        found = _COULD[key] = tuple(side for side in SIDES if side in gives)
    return found


def _output_sides(view, cell, state: BlockState, strong: bool):
    """:func:`output_sides` for the state at ``cell``."""
    if state.name == WIRE:
        shape = _shaped(view, cell, state)
        if isinstance(shape, Unknown):
            return shape
        props = _properties(shape)
        return ("down",) + tuple(side for side in HORIZONTAL if props[side] != "none")
    return _could_give(state, strong)


def _is_reader(state: BlockState) -> bool:
    """Whether a class of ``state``'s block reads a signal
    (``block_facts.family_of``)."""
    name = state.name
    if name not in _READER:
        _READER[name] = family_of(name) is not None
    return _READER[name]


def power_level(view: PlanView, cell, *, derived: bool = False):
    """The one number a power view shows for the cell, the first of these
    that applies:

    * a cell that could not be read: an :class:`Unknown` saying why;
    * any of the game's airs: None, a blank;
    * dust: its stored power, or with ``derived=True`` the power its next
      neighbor update gives it (:func:`wire_target`);
    * a signal source: the most it gives any side (:func:`emission` over
      :data:`SIDES`), so a lit torch shows 15;
    * a block that reads a signal (a lamp, a door, a piston): what
      reaches it, :func:`power_into`;
    * a conductor: the strong power reaching it, :func:`strong_into` --
      what it hands a torch, a repeater or a lamp reading it, since a
      conductor hands on no weak power;
    * anything else: 0.
    """
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if state.name in AIR_BLOCKS:
        return None
    if state.name == WIRE:
        return _target(view, cell) if derived else _dust_power(view, cell, state)
    if _mechanics(state).source:
        return _top(*(_emitted(view, cell, state, side, False, False)
                      for side in SIDES))
    if _is_reader(state):
        return _power_into(view, cell, False)
    if _facts(state).conductor:
        return _strong_into(view, cell, False)
    return 0


def output_sides(view: PlanView, cell, *, strong: bool = False):
    """The sides, in :data:`SIDES` order, toward which the block at
    ``cell`` could give a weak signal other than 0 (``strong=True``: a
    strong one), over every state of its block aimed as it is -- its
    ``facing``, ``face``, ``axis``, ``rotation`` and ``orientation`` held,
    every other property free, a signal that reads the world counting as
    one it could give. Dust gives the block under it and the sides its
    shape points at (:func:`wire_sides`), weak and strong alike. ``()`` for
    a block that gives nothing; an :class:`Unknown` where what it reads
    could not be read."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    return _output_sides(view, cell, state, bool(strong))


# --------------------------------------------------------------------------
# Steady state: where the families settle
# --------------------------------------------------------------------------


class _Unsure:
    """A view in which some cells' play properties are unknown, and some
    comparators' outputs and some containers' contents are as a settle has
    brought them: what :func:`settle` reads through while it works, since
    a view holds states and block entities as written and never an
    :class:`Unknown`.

    ``unsure`` maps a cell to the :class:`Unknown` it is. Such a cell gives
    an unknown signal toward every side its block could give one toward
    (:func:`output_sides`) and nothing elsewhere, and a dust among them has
    an unknown power; its block -- what conducts, what joins dust, what it
    stands on -- is read from its state, which a settle never changes.
    ``outputs`` maps a comparator's cell to the output the settle has
    brought it to (an ``int`` or an :class:`Unknown`), which
    :func:`_stored_output` reads before its block entity, so what it gives
    is carried from round to round. ``moving`` maps a cell whose
    container's contents move as the circuit settles -- a hopper's push or
    pull, a dispenser's or a dropper's firing -- to an :class:`Unknown`
    naming what moves them, which a comparator reading the cell reads as
    unknown (:func:`_stirred`). ``seen`` is the ``seen`` list of the view
    the settle was asked over, where it keeps one, which the views a settle
    lays its cells with (``with_cells``) do not carry: every place the
    model asks for entities while it settles is told to it. Every other
    member is the view's own."""

    __slots__ = ("view", "unsure", "outputs", "moving", "told", "reshaped")

    def __init__(self, view, unsure: dict, outputs=None, moving=None, seen=None,
                 reshaped=frozenset()):
        self.view = view
        self.unsure = unsure
        self.outputs = {} if outputs is None else outputs
        self.moving = {} if moving is None else moving
        self.told = seen
        self.reshaped = reshaped

    @property
    def experimental(self) -> bool:
        return self.view.experimental

    def state(self, cell):
        return self.view.state(cell)

    def why(self, cell):
        return self.view.why(cell)

    def block_entity(self, cell):
        return self.view.block_entity(cell)

    def block_entity_why(self, cell):
        return self.view.block_entity_why(cell)

    def stored_items(self, cell):
        return self.view.stored_items(cell)

    def chunk_version(self, cell):
        return self.view.chunk_version(cell)

    def entities(self, corner1, corner2):
        return self.view.entities(corner1, corner2)

    def y_range(self, cell):
        return self.view.y_range(cell)

    def y_range_why(self, cell):
        told = getattr(self.view, "y_range_why", None)
        return None if told is None else told(cell)

    def in_border(self, cell):
        return self.view.in_border(cell)

    def border_why(self):
        return self.view.border_why()

    @property
    def save(self):
        return getattr(self.view, "save", None)

    @property
    def seen(self):
        """The ``seen`` list the settle was given, else the view's, where
        either keeps one."""
        if self.told is not None:
            return self.told
        return getattr(self.view, "seen", None)


class _Reads:
    """A view that, while ``log`` is a set, adds to it every cell whose
    block is read of it, every other member the view's own: laid under an
    :class:`_Unsure`, it tells a settle which cells one answer read."""

    __slots__ = ("view", "log")

    def __init__(self, view):
        self.view = view
        self.log = None

    def state(self, cell):
        if self.log is not None:
            self.log.add(cell)
        return self.view.state(cell)

    def __getattr__(self, name):
        return getattr(self.view, name)


def _piston_reads(now, cell, state: BlockState, update) -> tuple:
    """``(power, geometry)``: the cells whose blocks the piston ``state``
    at ``cell`` read in ``update``, its update over ``now`` (an
    :class:`_Unsure`) -- for its power, the cells ``getNeighborSignal``
    reads up to the first signal above 0, and for its pose, the cells its
    resolver reads where it is powered and retracted, its arm's cell and
    the one beyond where it contracts, and its arm's cell where it stands
    extended. Read again through a view of its own that tells nobody's
    ``seen`` list, so the settle's asks are told once."""
    reads = _Reads(now.view)
    view = _Unsure(reads, now.unsure, now.outputs, now.moving,
                   reshaped=now.reshaped)
    facing = _properties(state)["facing"]
    arm = _at(cell, facing)
    reads.log = set()
    _quasi(view, cell, facing)
    power = frozenset(reads.log)
    reads.log = set()
    if update.neighbor[:2] == ("event", 0) or update.note[:1] == ("jammed",):
        _structure(view, cell, facing, True)
        geometry = frozenset(reads.log)
    elif update.neighbor[:2] == ("event", 1):
        geometry = frozenset((arm, _at(arm, facing)))
    elif _properties(state)["extended"] == "true":
        geometry = frozenset((arm,))
    else:
        geometry = frozenset()
    reads.log = None
    return power, geometry


def _piston_moves(now, cell, state: BlockState, word: str):
    """``(word, posed, moves)`` for the piston ``state`` at ``cell`` as it
    travels (``word`` ``"extend"`` or ``"retract"``) from ``now``:
    ``posed`` its own cell and its arm's, whose blocks the travel changes
    and which give and carry no signal in any pose (a piston, its arm and
    a moving piston conduct nothing and are no source); ``moves`` the
    cells the blocks it moves leave, come to and are popped in, by its
    resolver -- extending over ``now``, and retracting, a sticky piston's
    over ``now`` with its arm's cell cleared, as the game resolves it --
    empty where it moves none, or None where what it moves cannot be
    said."""
    facing = _properties(state)["facing"]
    arm = _at(cell, facing)
    posed = frozenset((cell, arm))
    if word == "extend":
        found = _structure(now, cell, facing, True)
        push = facing
    elif state.name == PISTONS[1]:
        cleared = _Unsure(now.view.with_cells({arm: BlockState.parse("minecraft:air")}),
                          now.unsure, now.outputs, now.moving,
                          reshaped=now.reshaped)
        found = _structure(cleared, cell, facing, False)
        push = OPPOSITE[facing]
    else:
        return word, posed, frozenset()
    if isinstance(found, Unknown):
        return word, posed, None
    resolves, to_push, to_destroy, _reason, _at_cell = found
    if not resolves:
        return word, posed, frozenset()
    return word, posed, (frozenset(to_push) | frozenset(_at(each, push) for each in to_push)
                         | frozenset(to_destroy))


def _meets(travel, power, geometry) -> bool:
    """Whether a piston that read ``power`` and ``geometry``
    (:func:`_piston_reads`) read a cell the travel ``travel``
    (:func:`_piston_moves`) changes: its pose reads any of them, and its
    power only the cells blocks are moved through, since a piston's cell
    and its arm's give and carry nothing in any pose."""
    _word, posed, moves = travel
    if moves is None:
        return True
    return bool(geometry & (posed | moves) or power & moves)


def _unsure_gives(view, cell, state: BlockState, toward: str, direct: bool,
                  for_wire: bool, unsure: Unknown):
    """What a cell whose play properties are unknown gives the cell on its
    ``toward`` side: anything toward a side it could give toward, nothing
    elsewhere; dust its unknown power where its shape points, and nothing
    up or with the wire's guard down."""
    if state.name == WIRE and (for_wire or toward == "up"):
        return 0
    if cell in view.reshaped:
        # A dust that may reshape as a trapdoor moves could point anywhere.
        sides = ("down",) + HORIZONTAL
    else:
        sides = _output_sides(view, cell, state, direct)
    if isinstance(sides, Unknown):
        return _merged((unsure, sides), 0, SIGNAL_MAX)
    if toward not in sides:
        return 0
    if state.name == WIRE:
        return unsure
    return Unknown(unsure.reasons, cells=unsure.cells)


class Settled(NamedTuple):
    """Where :func:`settle` left a circuit.

    ``states`` is every cell of the families among the cells settled, in
    cell order, at the state it comes to, or an
    :class:`Unknown` saying why no state can be named; ``changed`` the
    cells whose state differs from the view's (an unknown one among them),
    sorted; ``rounds`` how many rounds changed anything; ``loops`` every
    loop through a torch, a repeater or a comparator among the cells, each
    a sorted tuple of its cells; ``outside`` a :class:`RestFault` for each
    cell of the families outside the cells settled, within two of one that
    changed, that the settled cells leave not at rest; ``unjudged`` an
    :class:`Unjudged` for each cell no rule here could settle or judge --
    a source, a reader or an analog block outside the families, held as it
    stands; a container (:data:`CONTAINER_RESTS`) its rest rule does not
    judge, or finds would change, held as it stands too, and so an arm or
    a moving piston its rule cannot judge or finds a fault in; a cell whose
    state is unknown; a dispenser or a dropper that fires as the circuit
    settles, whose firing is not followed; a piston that extends or
    retracts as it settles, whose travel is not followed; a piston held as
    laid, extended and powered with no arm of its own before it; a daylight
    detector, held as it stands, its power the world's; an observer stored
    powered, which nothing clears once written into a chunk; an observer
    that fires as the circuit
    settles, among the cells or outside them; a cell outside,
    near a change, that could not be judged or read. ``outputs`` is
    ``(cell, output)``
    for every comparator among the cells settled, sorted: the
    ``OutputSignal`` its block entity comes to with its state -- more than
    15 where it reads a container whose stacks hold past their size, which
    :func:`rest_outputs` refuses to write -- or the :class:`Unknown` its
    state is."""

    states: dict
    changed: tuple
    rounds: int
    loops: tuple
    outside: tuple
    unjudged: tuple
    outputs: tuple = ()


#: Every offset within two steps of a cell, itself left out.
_NEAR = tuple(sorted((dx, dy, dz) for dx in range(-2, 3) for dy in range(-2, 3)
                     for dz in range(-2, 3) if 0 < abs(dx) + abs(dy) + abs(dz) <= 2))

#: The families a loop must hold one of to be a clock or a latch: dust
#: alone settles to one answer, and a lamp, a hopper, a dispenser and a
#: dropper give nothing, so no loop runs through one.
_TIMED = ("repeater", "torch", "wall torch", "comparator")


def _cells_words(cells) -> str:
    """Some cells in a message: the first eight, and how many more."""
    cells = list(cells)
    shown = ", ".join(str(cell) for cell in cells[:8])
    return shown + (f" and {len(cells) - 8} more" if len(cells) > 8 else "")


def _inputs(view, cell, family: str, nodes, gives) -> set:
    """The cells among ``nodes`` whose play properties the next update of
    the cell can read: through the signal functions, each emitter toward
    a side it could give toward (``gives``), and each strong emitter
    beside a conductor it reads; and the dust whose power it reads by
    identity. A dust's own reads silence every dust, as
    ``getBlockSignal`` does. A comparator reads the block behind it as a
    repeater does, and its two sides as ``getControlInputSignal`` reads
    them -- dust by identity, any source by its strong signal -- while
    what it reads of a container or past a conductor is contents, which
    no play property moves, but for a copper bulb's light, behind it
    or past a conductor there, which is play; a hopper, a trapdoor and a
    note block read their six neighbors, as a lamp does, and a dispenser or a dropper those and the
    six of the cell above it (``DispenserBlock.neighborChanged``); a
    piston each neighbor but the one it faces, then each neighbor of the
    cell above but the piston itself, the cells ``getNeighborSignal`` reads
    (:func:`_quasi_signals`), and every other piston among ``nodes``,
    whose pose its resolver or its arm's cell may read, however far its
    structure reaches."""
    found: set = set()

    def through(at, toward: str, silenced: bool) -> None:
        neighbor = view.state(at)
        if neighbor is None:
            return
        if (at in nodes and not (silenced and neighbor.name == WIRE)
                and toward in gives(at, False)):
            found.add(at)
        if _facts(neighbor).conductor:
            for _side_, (dx, dy, dz), back in _AROUND:
                beside = (at[0] + dx, at[1] + dy, at[2] + dz)
                if beside not in nodes:
                    continue
                other = view.state(beside)
                if other is None or (silenced and other.name == WIRE):
                    continue
                if back in gives(beside, True):
                    found.add(beside)

    if family == "dust":
        for side, _step, back in _AROUND:
            through(_at(cell, side), back, True)
        for at, _extra in _reads(view, cell):
            if at is not None and at in nodes:
                state = view.state(at)
                if state is not None and state.name == WIRE:
                    found.add(at)
    elif family == "repeater":
        facing = _properties(view.state(cell))["facing"]
        at = _at(cell, facing)
        through(at, OPPOSITE[facing], False)
        state = view.state(at)
        if at in nodes and state is not None and state.name == WIRE:
            found.add(at)
        clockwise = CLOCKWISE[facing]
        for side in (clockwise, OPPOSITE[clockwise]):
            beside = _at(cell, side)
            other = view.state(beside)
            if (beside in nodes and other is not None and _is_diode(other)
                    and OPPOSITE[side] in gives(beside, True)):
                found.add(beside)
    elif family == "comparator":
        facing = _properties(view.state(cell))["facing"]
        at = _at(cell, facing)
        through(at, OPPOSITE[facing], False)
        state = view.state(at)
        if at in nodes and state is not None and state.name == WIRE:
            found.add(at)
        # What it reads of a copper bulb is its light, a play
        # property: behind it, or past a conductor there.
        if state is not None and _facts(state).conductor:
            past = _at(at, facing)
            read = (past, view.state(past))
        else:
            read = (at, state)
        if (read[0] in nodes and read[1] is not None
                and _analog_rule(read[1]) == "bulb"):
            found.add(read[0])
        clockwise = CLOCKWISE[facing]
        for side in (clockwise, OPPOSITE[clockwise]):
            beside = _at(cell, side)
            other = view.state(beside)
            if beside in nodes and other is not None and (
                    other.name == WIRE or OPPOSITE[side] in gives(beside, True)):
                found.add(beside)
    elif family == "torch":
        through(_at(cell, "down"), "up", False)
    elif family == "wall torch":
        facing = _properties(view.state(cell))["facing"]
        through(_at(cell, OPPOSITE[facing]), facing, False)
    elif family in ("lamp", "hopper", "trapdoor", "bulb", "note"):
        for side, _step, back in _AROUND:
            through(_at(cell, side), back, False)
    elif family == "powered rail":
        # Its own neighbor signal, and along its chain each rail of its
        # block's powered and each one's neighbor signal.
        for side, _step, back in _AROUND:
            through(_at(cell, side), back, False)
        for rail in sorted(_rail_chain_cells(view, cell, view.state(cell))):
            if rail in nodes:
                found.add(rail)
            for side, _step, back in _AROUND:
                through(_at(rail, side), back, False)
    elif family in ("dispenser", "dropper"):
        above = _at(cell, "up")
        for at in (cell, above):
            for side, _step, back in _AROUND:
                through(_at(at, side), back, False)
    elif family == "piston":
        facing = _properties(view.state(cell))["facing"]
        for side, _step, back in _AROUND:
            if side != facing:
                through(_at(cell, side), back, False)
        above = _at(cell, "up")
        for side, _step, back in _AROUND:
            if side != "down":
                through(_at(above, side), back, False)
        # Its resolver reads every other piston's pose where it reaches it.
        for other in nodes:
            state = view.state(other) if other != cell else None
            if state is not None and state.name in PISTONS:
                found.add(other)
    return found


def _analog_cell(view, cell):
    """The cell whose contents the comparator at ``cell`` reads
    (``ComparatorBlock.getInputSignal``): the block behind it, or past it
    where that block is a conductor; None where that cannot be read."""
    facing = _properties(view.state(cell))["facing"]
    at = _at(cell, facing)
    state = view.state(at)
    if state is None:
        return None
    if _facts(state).conductor:
        return _at(at, facing)
    return at


def _pulse_words(lecterns, cell) -> str:
    """Why a cell reading the signal of a lectern a hand turns is unknown."""
    noun = ("the lectern at " + str(lecterns[0]) if len(lecterns) == 1
            else "the lecterns at " + _cells_words(lecterns))
    return (f"{cell} reads the signal of {noun}, which a page turned powers "
            f"for 2 ticks (signalPageChange): a pulse is play, which nothing "
            f"here follows")


def _feeds(view, region, kinds: dict, held: dict, reshaped=frozenset()) -> dict:
    """``{cell: (reader, ...)}``: for each cell of the region or forced,
    the region cells whose next update can read its play properties --
    the edges of the potential dependency graph, an emitter to a reader,
    where an emitter feeds only toward a side some state of its block
    gives a signal toward, and a dust of ``reshaped``, which may reshape
    as a trapdoor moves, toward every side a dust can."""
    nodes = set(region) | set(held)
    could: dict = {}

    def gives(cell, strong_: bool) -> tuple:
        key = (cell, strong_)
        if key not in could:
            state = view.state(cell)
            sides = () if state is None else _output_sides(view, cell, state, strong_)
            # A dust whose shape cannot be said could point anywhere.
            could[key] = (("down",) + HORIZONTAL if isinstance(sides, Unknown)
                          or cell in reshaped else sides)
        return could[key]

    readers: dict = {}
    for cell in region:
        if cell in held:
            continue
        for source in _inputs(view, cell, kinds[cell], nodes, gives):
            readers.setdefault(source, set()).add(cell)
    return {source: tuple(sorted(found)) for source, found in sorted(readers.items())}


def _loops(region, kinds: dict, feeds: dict) -> tuple:
    """Every loop through a torch or a repeater: a strongly connected set
    of the region's cells (Tarjan's, run without recursion, in cell
    order) of two or more, or one cell that reads itself, holding one."""
    index: dict = {}
    low: dict = {}
    stack: list = []
    on_stack: set = set()
    found = []
    counter = 0
    for root in region:
        if root in index:
            continue
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        work = [(root, iter(feeds.get(root, ())))]
        while work:
            node, children = work[-1]
            descended = False
            for child in children:
                if child not in index:
                    index[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(feeds.get(child, ()))))
                    descended = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            if descended:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                found.append(tuple(sorted(component)))
    loops = []
    for component in found:
        if len(component) == 1 and component[0] not in feeds.get(component[0], ()):
            continue
        if any(kinds[cell] in _TIMED for cell in component):
            loops.append(component)
    return tuple(sorted(loops))


def _downstream(feeds: dict, starts) -> set:
    """Every cell that reads, step by step, any of ``starts``."""
    seen: set = set()
    queue = sorted(starts)
    while queue:
        for reader in feeds.get(queue.pop(), ()):
            if reader not in seen:
                seen.add(reader)
                queue.append(reader)
    return seen


def _loop_unknown(loop) -> Unknown:
    return Unknown(f"a loop through {_cells_words(loop)}: a clock or a latch, "
                   f"whose state depends on timing this model does not follow",
                   cells=loop)


def _travels(laid: BlockState, settled):
    """``"extend"`` or ``"retract"`` where ``laid`` is a piston that
    ``settled``, the state a settle brings it to, holds in the other pose;
    else None, an :class:`Unknown` among them."""
    if (isinstance(settled, Unknown) or _family(laid) != "piston"
            or _family(settled) != "piston"):
        return None
    was = _properties(laid)["extended"] == "true"
    now = _properties(settled)["extended"] == "true"
    if was == now:
        return None
    return "extend" if now else "retract"


def _forced_of(forced, inside) -> dict:
    """``forced`` as ``{cell: state}``, each cell among those settled."""
    if forced is None:
        return {}
    if not hasattr(forced, "items"):
        raise NBTError(f"forced= maps cells to the states they are held at, and "
                       f"is no {type(forced).__name__}")
    held = {}
    for cell, state in forced.items():
        cell = _cell(cell)
        if cell not in inside:
            raise NBTError(f"the forced cell {cell} is not among the cells settled: "
                           f"a cell is held at a state only among them")
        held[cell] = state
    return held


#: The classes of the blocks a hopper finds a container in by the block
#: itself rather than its block entity (``WorldlyContainerHolder``,
#: ``HopperBlockEntity.getBlockContainer`` 0-94): the composter, the one
#: block class of 26.3 that is one (javap, 26.3, a scan of its block
#: classes). A composter's own state is what it holds.
_WORLDLY = ("ComposterBlock",)


def _stir(moving: dict, cell, mover: Unknown) -> None:
    """Add ``mover`` to what ``moving`` says moves the contents at
    ``cell``."""
    had = moving.get(cell)
    moving[cell] = mover if had is None else _merged((had, mover), 0, SIGNAL_MAX)


def _movers(now, view, hoppers, firers, moving: dict, fired: dict,
            found: dict) -> None:
    """Add to ``moving`` every cell whose contents move as the circuit
    stands in ``now``, a settle's view of one round, each with an
    :class:`Unknown` naming what moves them; and to ``fired`` each
    dispenser or dropper that fires, with the words that name it.

    A hopper of ``hoppers`` enabled (``tryMoveItems`` runs only so, javap,
    26.3, 0-89) moves items into the container at its facing
    (``ejectItems``, through ``getAttachedContainer`` 0-12) and out of the
    one above it (``suckInItems`` 0-102, through ``getSourceContainer``
    0-26) -- each the container :func:`item_container` finds there, a
    block's, a composter's or a container entity's -- and with none above
    it and no full block there, picks up the items lying in its reach
    (``suckInItems`` 103-191, ``getItemsAtAndAbove``); its own contents
    move with either (it does so on its own, by its block entity's
    ticker), and one whose state is unknown may move them. Where what it
    finds cannot be said -- a cell not read, a block entity not read or
    of another type, an entity standing within a block, which may be a
    cart or an item it picks up -- it may move items, and its own contents
    are named as moving. ``found`` keeps each cell's
    :func:`item_container` for the settle, since no round changes a block
    or what stands in it. A dispenser or a dropper of ``firers`` fires
    where its ``triggered`` rises against ``view`` -- written untriggered,
    triggered as it settles -- and moves its own contents and whatever
    stands in the cell it faces; one whose state is unknown, written
    untriggered, may. The counts are not read: a hopper with nothing to
    move moves contents all the same, an unknown that need not have been,
    never a reading that is wrong."""
    for cell in hoppers:
        state = now.state(cell)
        unsure = now.unsure.get(cell)
        props = _properties(state)
        if unsure is None and props["enabled"] != "true":
            continue
        verb = "moves" if unsure is None else "may move"
        for side, word in ((props["facing"], "into"), ("up", "out of")):
            other = _at(cell, side)
            there = found.get(other)
            if there is None:
                there = found[other] = _item_container(now, other)
            if isinstance(there, Unknown):
                _stir(moving, cell, Unknown(
                    f"the hopper at {cell} may move items {word} {other} on its "
                    f"own: what it finds there cannot be said "
                    f"({there.reason}), and what a comparator reads of the "
                    f"hopper changes with time, which this model does not "
                    f"follow", cells=(cell, other)))
                continue
            if there.kind == "none":
                continue
            mover = Unknown(f"the hopper at {cell} {verb} items {word} {other} "
                            f"on its own: what a comparator reads there "
                            f"changes with time, which this model does not "
                            f"follow", cells=(cell, other))
            for each in there.cells:
                _stir(moving, each, mover)
            _stir(moving, cell, mover)
    for cell in firers:
        written = view.state(cell)
        if _properties(written)["triggered"] == "true":
            continue
        unsure = now.unsure.get(cell)
        if unsure is None and _properties(now.state(cell))["triggered"] != "true":
            continue
        word = _kind_of(written)
        if unsure is None:
            reason = (f"the {word} at {cell} fires as the circuit settles: what "
                      f"it fires is not followed before M3")
            fired.setdefault(cell, reason)
        else:
            reason = (f"whether the {word} at {cell} fires as the circuit "
                      f"settles cannot be said ({unsure.reason}): what it fires "
                      f"is not followed before M3")
        ahead = _at(cell, _properties(written)["facing"])
        mover = Unknown(reason, cells=(cell, ahead))
        _stir(moving, cell, mover)
        _stir(moving, ahead, mover)


def _any_output(unknown: Unknown) -> Unknown:
    """A comparator's output that cannot be said, for the reasons
    ``unknown`` gives: any reading at all, whatever bounds ``unknown`` was
    given as a yes or no -- a round that compares it with the output it
    works out must never take it for one that differs."""
    return Unknown(unknown.reasons, cells=unknown.cells)


def _stirred(view, cell, state: BlockState):
    """Where the comparator ``state`` at ``cell`` reads, past its rear
    signal (:func:`comparator_reads`), a cell whose contents move as the
    circuit settles -- the settle's view's ``moving`` -- an
    :class:`Unknown` naming what moves them: what it reads there changes
    with time. None where it reads none of them, and where a cell it reads
    cannot be read, which its own update names."""
    reads = _comparator_reads(view, cell, state)
    if isinstance(reads, Unknown):
        return None
    hits = [view.moving[each] for each in reads if each in view.moving]
    if not hits:
        return None
    return _merged(hits + [Unknown(hits[0].reasons, cells=(cell,))], 0, SIGNAL_MAX)


def _trapdoor_moves(laid: BlockState, settled):
    """How the trapdoor ``laid`` moves as a circuit settles to ``settled``:
    ``"opens"``, ``"shuts"``, ``"may open or shut"`` where ``settled`` is an
    :class:`Unknown`, or None where its ``open`` stays as laid."""
    if isinstance(settled, Unknown):
        return "may open or shut"
    was = _properties(laid)["open"] == "true"
    now = _properties(settled)["open"] == "true"
    if was == now:
        return None
    return "opens" if now else "shuts"


def _shaken_by(base, trapdoors, settled: dict, cells, kinds: dict,
               held=()) -> dict:
    """``{cell: Unknown}``: each family cell of ``cells`` (those a settle
    reads, held ones included, but those already found here) that a
    trapdoor among ``trapdoors`` moving as the circuit settles would read
    otherwise.

    :func:`settle` reads each dust's shape (:func:`_shaped`) and each
    cell's footing (:func:`_survives`) once, from the cells as laid in
    ``base``, since no other play property moves either; a trapdoor's
    ``open`` moves both (``block_facts``: a shut top trapdoor has a top
    dust stands on and an open one none, and its faces toward dust that
    climbs it are its panel's). So for each trapdoor whose ``open``
    settles other than as laid, or cannot be said (``settled``), every
    family cell within one cell of it on each axis -- a held one too,
    such as a lever thrown on its top, which the game drops however it is
    held -- is read for its footing again over ``base`` with the trapdoor
    at its other open, and every dust beside it that ``held`` does not
    hold for its shape. A cell that stood and then does not, or may not,
    is gone as the game moves the trapdoor, so every free dust within one
    cell of a gone cell on each axis is read for its shape again too, over
    ``base`` with the trapdoor moved and that cell air: dust joined to a
    lever, a torch or dust that drops reshapes, and so may point at what
    it did not. Where a cell may or may not go, each way is read. One
    whose footing or shape then reads otherwise, or cannot be said, is an
    :class:`Unknown` naming the trapdoor, since what the game does to it
    as the trapdoor moves is play. One that reads the same stays judged,
    and a settle that moves no trapdoor reads nothing again. The
    trapdoor's own conducting, signals and joins are the same open and
    shut in every state, so they are not read again."""
    found: dict = {}
    held = set(held)
    loose = set(cells)
    air = BlockState.parse("minecraft:air")
    for door in sorted(trapdoors):
        laid = base.state(door)
        moves = _trapdoor_moves(laid, settled.get(door, laid))
        if moves is None:
            continue
        flipped = laid.with_properties(
            open=_text(_properties(laid)["open"] != "true"))
        other = base.with_cells({door: flipped})
        x, y, z = door
        settles = (f"the trapdoor at {door}, which {moves} as the circuit "
                   f"settles: what the game does to it then is play, which "
                   f"nothing here follows")
        # The cells that stood as laid and do not, or may not, with the
        # trapdoor moved, and how each held on.
        gone: dict = {}
        maybe: dict = {}
        for cell in _around(door):
            if cell not in kinds:
                continue
            state = base.state(cell)
            how = []
            first = _survives(base, cell, state)
            second = _survives(other, cell, state)
            if isinstance(second, Unknown) or first != second:
                how.append("stands on" if cell == (x, y + 1, z) else "hangs on")
                if first is True:
                    (maybe if isinstance(second, Unknown) else gone)[cell] = how[0]
            if kinds[cell] == "dust" and cell not in held:
                first = _shaped(base, cell, state)
                second = _shaped(other, cell, state)
                if isinstance(second, Unknown) or first != second:
                    how.append("joins")
            if how and cell in loose and cell not in found:
                found[cell] = Unknown(
                    f"{_named_block(state)} at {cell} {' and '.join(how)} "
                    f"{settles}", cells=(cell, door))
        if not gone and not maybe:
            continue
        # Each way the cells that may go can go, the ones that do gone in
        # every one; past four of them, every dust beside one is unknown.
        uncertain = sorted(maybe)
        ways = ([{**{cell: air for cell in gone},
                  **{cell: air for i, cell in enumerate(uncertain)
                     if pick >> i & 1}}
                 for pick in range(1 << len(uncertain))]
                if len(uncertain) <= 4 else None)
        dropped = {**gone, **maybe}
        for cell in sorted({near for each in dropped for near in _around(each)}):
            if (cell in dropped or cell == door or kinds.get(cell) != "dust"
                    or cell in held or cell not in loose or cell in found):
                continue
            state = base.state(cell)
            first = _shaped(base, cell, state)
            joined = sorted(each for each in dropped
                            if all(d <= 1 for d in map(abs, (
                                cell[0] - each[0], cell[1] - each[1],
                                cell[2] - each[2]))))
            if ways is not None and not any(
                    isinstance(second, Unknown) or second != first
                    for second in (_shaped(other.with_cells(way), cell, state)
                                   for way in ways)):
                continue
            each = joined[0]
            found[cell] = Unknown(
                f"{_named_block(state)} at {cell} joins "
                f"{_named_block(base.state(each))} at {each}, which "
                f"{dropped[each]} {settles}", cells=(cell, each, door))
    return found


def _bulb_flips(cell, stored: BlockState, found):
    """The sticky :class:`Unknown` a copper bulb, waxed or not, settling to
    ``found`` (its :func:`next_update`, or the :class:`Unknown` that is)
    becomes, or None where it is followed: a signal rising flips it, and
    one that may rise may, which is play -- its light, what a comparator
    reads of it and all that feeds on that are unknown, naming it, for the
    rest of the settle. A signal falling only clears ``powered``, which is
    followed; one that cannot be said where it stands powered is falling
    or nothing, and stays an unknown that the rounds may yet settle."""
    rising = _properties(stored)["powered"] != "true"
    if isinstance(found, Unknown):
        if not rising:
            return None
        return Unknown(f"the copper bulb at {cell} may be powered as the "
                       f"circuit settles ({found.reason}): a rising signal "
                       f"flips it, and a flip is play, which nothing here "
                       f"follows", cells=(cell, *found.cells))
    if found.after is not None and (_properties(found.after)["lit"]
                                    != _properties(stored)["lit"]):
        return Unknown(f"the copper bulb at {cell} is powered as the circuit "
                       f"settles: a rising signal flips it, and a flip is "
                       f"play, which nothing here follows", cells=(cell,))
    return None


def _around(cell) -> list:
    """The 26 cells within one of ``cell`` on each axis, in cell order."""
    x, y, z = cell
    return sorted((x + dx, y + dy, z + dz) for dx in (-1, 0, 1)
                  for dy in (-1, 0, 1) for dz in (-1, 0, 1)
                  if dx or dy or dz)


def settle(view: PlanView, cells, *, forced=None, rounds: int = 64) -> Settled:
    """Where the families among ``cells`` come to rest, with every
    cell of ``forced`` (``{cell: state}``, each among ``cells``) laid first
    and held there: a lever thrown, say.

    Round after round, all at once: the dust's power by
    :func:`settle_wires`, its shape by :func:`wire_sides`, read once from
    the cells as laid (no play property changes it but a trapdoor's
    ``open``, below); then every other cell to its :class:`Update`'s
    ``after``, read over the dust just settled, and every comparator's
    output to the one its update leaves in its block entity, which the
    next round reads (what a powered comparator gives is that output);
    until a round changes nothing. Cells outside ``cells`` are read and
    never changed, and so is what a block entity holds.

    Where no state can be named, the cell's state is an :class:`Unknown`
    saying why, and what reads it reads an unknown signal: a loop through
    a torch, a repeater or a comparator that the settling disturbs (a cell
    of it changes, or a forced cell's change reaches it), whose state
    depends on timing this model does not follow -- a loop nothing
    disturbs keeps its states; a repeater whose lock moves while it
    settles, since whether its lock or its input moves first depends on
    their delays; a comparator whose input reads a container whose
    contents move as the circuit settles, for the rest of the settle; a
    cell that would break; and, past ``rounds`` rounds still changing,
    every cell that would still change and every cell reading one. A
    comparator's output is unknown wherever its state is.

    Contents move where an enabled hopper among the cells pushes into
    the container it faces or pulls from the container above it -- its
    own contents moving too -- each the container :func:`item_container`
    finds, and where a dispenser or a dropper among them fires, its
    ``triggered`` rising against the view: its own contents and the cell
    it faces. Where what such a hopper finds there cannot be said -- a
    cell not read, an entity standing within a block of it, which may be
    a container cart or an item it picks up -- its own contents may move,
    and a comparator reading the hopper is unknown. Their counts are not
    read, so a hopper with nothing to move counts as moving them: an
    unknown that need not have been, never a reading that is wrong. A
    firing is named in ``unjudged``, since what it fires is not followed.

    A piston settles with the rest, to its update's ``after``, powered as
    ``getNeighborSignal`` reads it: extended where it is powered and its
    structure resolves, retracted where nothing powers it, held where it
    is jammed. Its travel is not followed -- no arm is laid or cleared and
    no block moves -- so a piston that travels is named in ``unjudged``
    when it does, as a firing is, and from then on what reads the cells
    its travel changes cannot be said of the world the settle reads: a
    piston that would travel a second time, or is powered again and held
    back by what its first travel left, is unknown for the rest of the
    settle; and so is any other piston whose update reads a cell a travel
    changes -- its resolver, its arm's cell or the cell beyond it reading
    the piston's cell, its arm's or a cell a block moves through, its
    power a cell a block moves through, since a piston, its arm and a
    moving piston give and carry no signal (:func:`_meets`) -- or, in the
    same round, a cell another piston's travel changes, the order of the
    two being the game's. Past ``rounds``, a piston reads every other
    piston's pose. What else reads a cell a block moves through is read
    as the cell was laid: what a travel moves is ``motion``'s. A piston
    held as laid, extended and powered with no arm of its own before it,
    is named too, since no update gives it one. An arm or a moving piston
    among the cells is held as it stands, and named where its rule cannot
    judge it or finds a fault, as a container is.

    An observer and a daylight detector among the cells are held as they
    stand, and give what their states give: a detector its stored power,
    named in ``unjudged`` since that power is the world's, and an observer
    stored powered 15 out of its back, named since nothing clears it once
    written into a chunk. An
    unpowered observer gives 0 until the cell it faces settles otherwise
    than it stands at rest, when it fires: from then on it gives an unknown
    0..15 out of its back, so whatever reads it cannot be said, and it is
    named, since a pulse is play, which nothing here follows. At rest is
    where that cell settles with nothing forced, which is what a machine
    is written in (:func:`rest_states`): with nothing forced the settling
    is the rest, so only a state that cannot be said or a piston's travel
    through the cell fires it, and a stale cell's settling, dust given its
    sides, say, does not; with a cell forced, a state other than that
    rest, or one that cannot be said, a forced cell's own or a piston's
    travel through it, fires it, in any round. An observer outside the
    cells watching a cell whose settled state is not its rest is named
    the same way, and an observer among the cells watching a cell outside
    them that the settling leaves not at rest, or that could not be read
    or judged near a change, fires as well: the cells are settled again
    with it fired from the start. A cell that changes in some round and
    comes back is not followed outside the cells.

    A trapdoor settles with the rest, ``open`` and ``powered`` to what
    reaches it. Its ``open`` is the one play property that moves what a
    settle otherwise reads once from the cells as laid -- each cell's
    footing and each dust's shape: a shut top trapdoor has a top dust, a
    repeater, a comparator, a torch or a lever stands on, an open one none,
    and its faces toward dust that climbs it are its panel's. So where the
    rounds come to rest with a trapdoor among the cells settled to the
    other ``open`` than it was laid with, or to a state that cannot be
    said, every family cell and every dust within one cell of it on each
    axis is read again with it at its other ``open``, a forced cell's
    footing too, since the game drops a lever thrown on a trapdoor however
    it is held; and a cell that stood and then does not, or may not, is
    gone, so every dust within one cell of it is read again for its shape
    with that cell air. Each that reads otherwise, or cannot be said, is
    unknown from the start, naming the trapdoor -- what the game does to it
    then is play -- and the rounds run again, so all it feeds is unknown
    too, until no more is found; a forced cell among them keeps its state
    and is named, and what it gives is unknown. A cell that reads the same
    stays judged, and a settle that moves no trapdoor reads nothing again.
    An observer watching a trapdoor that moves fires, as it does watching
    any cell, and one watching a forced cell the trapdoor drops.

    A copper bulb settles with the rest, its ``powered`` to what reaches
    it where that falls, and its ``lit`` kept; where it rises, or may, the
    bulb flips, which is play, so it is unknown from then on, named, and
    so is what a comparator reads of it and all that feeds on that. A bulb
    that is not waxed flips the same way and is followed the same way, and
    is named besides, since no rest rule judges it. A lectern among the cells is held as it stands, giving what its
    state gives, and named where it is stored powered, which nothing
    clears once written into a chunk; what a comparator reads of it is its
    book's page (:data:`ANALOG_RULES`). A TNT among the cells is held as it
    stands and named, since a signal that reaches it as the circuit settles
    primes it, which is play.

    A view that keeps a ``seen`` list is told every place a settle asks
    for entities. ``NBTError`` for a forced cell outside ``cells``."""
    return _settle(view, cells, forced=forced, rounds=rounds)


def _settle(view: PlanView, cells, *, forced=None, rounds: int = 64,
            rest=None, fire=None, shaken=None) -> Settled:
    """:func:`settle`, with ``rest`` the states the cells settle to with
    nothing forced (``Settled.states``), where the caller has them --
    settled here where an observer needs them and the caller has not --
    ``fire`` ``{cell: why}`` the observers among the cells to settle
    fired from the start, as an observer watching a cell outside them that
    the settling leaves not at rest is, and ``shaken`` ``{cell: Unknown}``
    the cells unknown from the start because what holds them up or what
    they join is a trapdoor the settling moves, or what they join drops as
    it moves (:func:`_shaken_by`): a held one among them keeps its state,
    and what it gives is unknown."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    held = _forced_of(forced, inside)
    if type(rounds) is not int or rounds < 0:
        raise NBTError(f"rounds={rounds!r}: say how many rounds, a whole number "
                       f"from 0")
    base = view.with_cells(held) if held else view
    # The caller's seen list, which the views laid over it do not carry.
    told = getattr(view, "seen", None)
    unjudged: dict = {}
    region: list = []
    kinds: dict = {}
    # The unpowered observers among the cells, which fire where the cell
    # each faces settles otherwise than it stands at rest.
    watchers: list = []
    for cell in asked:
        state = base.state(cell)
        if state is None:
            unjudged[cell] = Unjudged(cell, None, base.why(cell) or f"{cell} was not read")
            continue
        family = _settle_kind(state)
        if family is not None:
            region.append(cell)
            kinds[cell] = family
            if (family == "bulb" and _bulb_rest(state) is None
                    and cell not in held):
                # Followed as it settles, but never judged at rest.
                unjudged[cell] = Unjudged(cell, state, _no_rest_rule(state))
        elif cell not in held and (_rest_kind(state) is not None
                                   or _arm_rest(state) is not None):
            # A container no play property moves, an arm or a moving
            # piston: held as it stands, and named where its rest rule
            # cannot judge it, finds it would change or finds a fault no
            # update makes -- none of which settling follows.
            found = _next(base, cell, state)
            if isinstance(found, Unknown):
                unjudged[cell] = Unjudged(cell, state, found.reason)
            elif not found.at_rest or found.note[:1] == ("moving",):
                unjudged[cell] = Unjudged(cell, state, (
                    f"{_fault(base, found).reason}, which settling does not "
                    f"follow"))
        elif cell not in held and (_sensor_rest(state) is not None
                                   or _lectern_rest(state) is not None):
            # An observer, a daylight detector or a lectern: held as it
            # stands. A detector's power is the world's, and an observer
            # or a lectern stored powered is a fault nothing clears in a
            # chunk, so each is named; an unpowered observer watches the
            # cell it faces as the rounds go.
            found = _next(base, cell, state)
            if found.note[:1] == ("stuck",):
                unjudged[cell] = Unjudged(cell, state, (
                    f"{found.note[2]}, which settling does not follow"))
            elif found.note:
                unjudged[cell] = Unjudged(cell, state, found.note[2])
            elif found.watch:
                watchers.append(cell)
        elif cell not in held and _charge_rest(state) is not None:
            # A TNT: held as it stands, and named, since what reaches it as
            # the circuit settles primes it, and what it does then is play.
            found = _next(base, cell, state)
            if isinstance(found, Unknown):
                unjudged[cell] = Unjudged(cell, state, found.reason)
            elif found.note[:1] == ("primed",):
                unjudged[cell] = Unjudged(cell, state, (
                    "a neighbor signal reaches it as it stands, so its next "
                    "neighbor update primes it (TntBlock.neighborChanged and "
                    "prime, where the world's tnt_explodes is on), and what it "
                    "does then is play, which settling does not follow"))
            else:
                unjudged[cell] = Unjudged(cell, state, (
                    "a TNT is primed wherever a signal reaches it as the circuit "
                    "settles, and what it does then is play, which settling does "
                    "not follow"))
        elif cell not in held and _considered(state):
            unjudged[cell] = Unjudged(cell, state, _no_rest_rule(state))
    free = [cell for cell in region if cell not in held]
    dust = [cell for cell in free if kinds[cell] == "dust"]
    others = [cell for cell in free if kinds[cell] != "dust"]
    comparators = [cell for cell in free if kinds[cell] == "comparator"]
    hoppers = [cell for cell in region if kinds[cell] == "hopper"]
    firers = [cell for cell in free if kinds[cell] in ("dispenser", "dropper")]
    # What stands on, hangs on or joins a trapdoor an earlier pass found
    # moving: unknown from the start (below), so what it feeds is unknown
    # too; and a dust among them may reshape, so it could point anywhere.
    shaken = dict(shaken or {})
    reshaped = frozenset(cell for cell in shaken if kinds.get(cell) == "dust")
    feeds = _feeds(base, region, kinds, held, reshaped)
    # A lectern a hand turns to another page (:func:`other_pages`): what
    # reads its signal meets the turn's pulse, which is play; what reads
    # its contents, behind a comparator or past a conductor there, reads
    # its new page, an edge of its own.
    turned = ({cell: tile for cell, tile in view.turned.items() if cell in held}
              if isinstance(view, _Turned) else {})
    pulsed = {}
    for cell in sorted(turned):
        for reader in feeds.get(cell, ()):
            pulsed.setdefault(reader, []).append(cell)
        readers = set(feeds.get(cell, ()))
        for comparator in region:
            if (comparator not in held and kinds[comparator] == "comparator"
                    and _analog_cell(base, comparator) == cell):
                readers.add(comparator)
        if readers:
            feeds[cell] = tuple(sorted(readers))
    loops = _loops(region, kinds, feeds)
    # A dust's shape: what joins it, which no play property moves.
    sides: dict = {}
    shapeless: dict = {}
    for cell in dust:
        shape = _shaped(base, cell, base.state(cell))
        if isinstance(shape, Unknown):
            shapeless[cell] = shape
            sides[cell] = base.state(cell)
        else:
            sides[cell] = shape
    sticky: dict = {}
    marked: set = set()
    # Dust settles by settle_wires, which asks nothing of what it stands
    # on: what does not stand breaks, whatever its power.
    for cell in dust:
        state = base.state(cell)
        held_up = _survives(base, cell, state)
        if isinstance(held_up, Unknown):
            sticky[cell] = Unknown(held_up.reasons, cells=held_up.cells)
        elif not held_up:
            broken = Update(cell, state, tuple((side, None) for side in
                                               _support(cell, state)), ("remove",), None)
            sticky[cell] = Unknown(_because(base, broken, ()), cells=(cell,))
    for cell in sorted(shaken):
        had = sticky.get(cell)
        sticky[cell] = (shaken[cell] if had is None
                        else _merged((had, shaken[cell]), 0, SIGNAL_MAX))
    for cell in sorted(pulsed):
        why = Unknown(_pulse_words(pulsed[cell], cell),
                      cells=(*pulsed[cell], cell))
        had = sticky.get(cell)
        sticky[cell] = why if had is None else _merged((had, why), 0, SIGNAL_MAX)

    def stick(loop) -> None:
        marked.add(loop)
        unknown = _loop_unknown(loop)
        for member in loop:
            sticky[member] = unknown

    moved = [cell for cell in held
             if base.state(cell) != view.state(cell) or cell in turned]
    reached = _downstream(feeds, moved)
    for loop in loops:
        if reached.intersection(loop):
            stick(loop)
    # Each observer that fires as the circuit settles, with why: what it
    # gives out of its back is then an unknown 0..15 for the rest of the
    # settle, since a pulse is play, which nothing here follows.
    fired_observers: dict = {}

    def watched(cell):
        return _at(cell, _properties(base.state(cell))["facing"])

    def fires(cell, changes: bool) -> Unknown:
        sees = watched(cell)
        if changes:
            why = (f"the observer at {cell} watches {sees}, which changes as "
                   f"the circuit settles: it fires, and a pulse is play, which "
                   f"nothing here follows")
        else:
            why = (f"the observer at {cell} watches {sees}, whose state as the "
                   f"circuit settles cannot be said: whether it fires cannot "
                   f"be said, and a pulse is play, which nothing here follows")
        fired_observers[cell] = why
        return Unknown(why, cells=(cell, sees))

    # What a watched cell stands in at rest: with a cell forced, what it
    # settles to with nothing forced, settled once and only where it is
    # asked; with nothing forced, the settling is the rest, and no watched
    # cell's own settling fires its observer.
    resting: list = [rest]

    def at_rest(sees):
        if resting[0] is None:
            resting[0] = _settle(view, asked, rounds=rounds).states
        return resting[0].get(sees, view.state(sees))

    def judge(cell, now) -> Unknown | None:
        """The observer at ``cell`` fired, where the cell it watches stands
        in ``now`` against its rest; else None. Only with a cell forced."""
        was = at_rest(watched(cell))
        if isinstance(was, Unknown) or isinstance(now, Unknown):
            return fires(cell, False)
        if now != was:
            return fires(cell, True)
        return None

    fire = dict(fire or {})
    for cell in watchers:
        sees = watched(cell)
        if cell in fire:
            fired_observers[cell] = fire[cell]
            sticky[cell] = Unknown(fire[cell], cells=(cell, sees))
        elif sees in held and sees in shaken:
            sticky[cell] = fires(cell, False)
        elif sees in turned:
            # A page turned powers the lectern for 2 ticks: it changes.
            sticky[cell] = fires(cell, True)
        elif sees in held:
            fired_now = judge(cell, base.state(sees))
            if fired_now is not None:
                sticky[cell] = fired_now
    states = {cell: base.state(cell) for cell in free}
    unsure = dict(sticky)
    # Each comparator's output as its block entity holds it, carried from
    # round to round; and the contents that move, and the firings, as the
    # rounds find them -- neither of which a round takes back.
    outputs = {cell: (_any_output(sticky[cell]) if cell in sticky
                      else _stored_output(base, cell, base.state(cell)))
               for cell in comparators}
    moving: dict = {}
    fired: dict = {}
    containers: dict = {}
    # Each piston that has traveled, by an earlier round: (word, posed,
    # moves), as _piston_moves gives it; no round takes one back.
    traveled: dict = {}

    def evaluate():
        """One round over ``states``, ``unsure`` and ``outputs``, all at
        once: the states, unknowns and outputs it gives, what it finds
        sticks, each piston it moves (``{cell: travel}``), what each piston
        read (``{cell: (power, geometry)}``) and each piston's note."""
        now = _Unsure(base.with_cells(states), unsure, outputs, moving, told,
                      reshaped)
        live = [cell for cell in dust if cell not in sticky]
        powers = settle_wires(now, live) if live else {}
        next_states = dict(states)
        next_unsure = dict(sticky)
        next_outputs = dict(outputs)
        for cell in live:
            power = powers[cell]
            if isinstance(power, Unknown):
                next_unsure[cell] = power
            else:
                level = str(power)
                shape = sides[cell]
                next_states[cell] = (shape if _properties(shape)["power"] == level
                                     else shape.with_properties(power=level))
        now = _Unsure(base.with_cells(next_states),
                      {**{cell: value for cell, value in unsure.items()
                          if kinds.get(cell) != "dust"}, **next_unsure},
                      outputs, moving, told, reshaped)
        fresh: dict = {}
        setting: dict = {}
        read: dict = {}
        notes: dict = {}
        for cell in others:
            comparator = kinds[cell] == "comparator"
            if cell in sticky:
                if comparator:
                    next_outputs[cell] = _any_output(sticky[cell])
                continue
            if comparator and moving:
                stirred = _stirred(now, cell, states[cell])
                if stirred is not None:
                    fresh[cell] = next_unsure[cell] = next_outputs[cell] = stirred
                    continue
            found = _NEXT[kinds[cell]](now, cell, states[cell])
            if kinds[cell] == "bulb":
                flipped = _bulb_flips(cell, states[cell], found)
                if flipped is not None:
                    fresh[cell] = next_unsure[cell] = flipped
                    continue
            if isinstance(found, Unknown):
                next_unsure[cell] = found
                if comparator:
                    next_outputs[cell] = _any_output(found)
                continue
            if found.after is None:
                fresh[cell] = next_unsure[cell] = Unknown(
                    _because(now, found, ()), cells=(cell,))
                if comparator:
                    next_outputs[cell] = _any_output(fresh[cell])
                continue
            if kinds[cell] == "piston":
                notes[cell] = found.note
                power, geometry = read[cell] = _piston_reads(now, cell, states[cell], found)
                met = [other for other in sorted(traveled)
                       if other != cell and _meets(traveled[other], power, geometry)]
                if met:
                    # What it reads, a travel moves, and no travel is
                    # followed: unknown for the rest of the settle.
                    fresh[cell] = next_unsure[cell] = Unknown(
                        f"whether the piston at {cell} moves reads cells the "
                        f"travel of the piston at {met[0]} moves, which is not "
                        f"followed here", cells=(cell, *met))
                    continue
                word = _travels(states[cell], found.after)
                if cell in traveled and (word is not None
                                         or found.note[:1] == ("jammed",)):
                    done = "extended" if traveled[cell][0] == "extend" else "retracted"
                    fresh[cell] = next_unsure[cell] = Unknown(
                        f"the piston at {cell} would {word or 'extend'} as the "
                        f"circuit settles once it has {done}: a second travel "
                        f"reads what the first moved, which is not followed here",
                        cells=(cell,))
                    continue
                if word is not None:
                    setting[cell] = _piston_moves(now, cell, states[cell], word)
            after = _properties(found.after)
            if kinds[cell] == "repeater" and after["locked"] == "true" and cell in unsure:
                # Locked, it holds a powered nobody could say.
                next_unsure[cell] = unsure[cell]
                continue
            if (kinds[cell] == "repeater"
                    and after["locked"] != _properties(base.state(cell))["locked"]):
                fresh[cell] = next_unsure[cell] = Unknown(
                    f"the repeater at {cell} locks or unlocks as the circuit "
                    f"settles: whether its lock or its input moves first depends "
                    f"on their delays, which this model does not follow",
                    cells=(cell,))
                continue
            next_states[cell] = found.after
            if comparator:
                next_outputs[cell] = dict(found.block_entity).get("OutputSignal",
                                                                  outputs[cell])
        return next_states, next_unsure, next_outputs, fresh, setting, read, notes

    applied = 0
    while True:
        _movers(_Unsure(base.with_cells(states), unsure, outputs, moving, told,
                        reshaped),
                view, hoppers, firers, moving, fired, containers)
        next_states, next_unsure, next_outputs, fresh, setting, read, notes = evaluate()
        # Pistons traveling in one round, one reading what another moves:
        # which goes first is the order the game updates them in.
        for cell in sorted(setting):
            met = [other for other in sorted(setting)
                   if other != cell and _meets(setting[other], *read[cell])]
            if met:
                fresh[cell] = next_unsure[cell] = Unknown(
                    f"whether the piston at {cell} moves reads cells the piston at "
                    f"{met[0]} moves in the same round: which moves first is the "
                    f"order the game updates them in, which this model does not "
                    f"follow", cells=(cell, *met))
                next_states[cell] = states[cell]
        # An observer whose watched cell this round leaves otherwise than it
        # stands at rest -- a state, an unknown, or a travel through it --
        # fires, and what it gives is unknown from the next round on.
        newly = set()
        for cell in watchers:
            if cell in sticky:
                continue
            sees = watched(cell)
            moved_through = any(
                moves is None or sees in posed or sees in moves
                for _word, posed, moves in (*setting.values(), *traveled.values()))
            if sees in next_unsure and sees not in held:
                fresh[cell] = next_unsure[cell] = fires(cell, False)
            elif moved_through:
                fresh[cell] = next_unsure[cell] = fires(cell, True)
            elif held and sees in next_states and sees not in held:
                fired_now = judge(cell, next_states[sees])
                if fired_now is None:
                    continue
                fresh[cell] = next_unsure[cell] = fired_now
            else:
                continue
            newly.add(cell)
        sticky.update(fresh)
        shifted = {cell for cell in free
                   if next_states[cell] != states[cell]
                   or next_unsure.get(cell) != unsure.get(cell)
                   or next_outputs.get(cell) != outputs.get(cell)} | newly
        for loop in loops:
            if loop not in marked and shifted.intersection(loop):
                stick(loop)
                for member in loop:
                    next_unsure[member] = sticky[member]
                    if member in next_outputs:
                        next_outputs[member] = _any_output(sticky[member])
                shifted.update(loop)
        if not shifted or applied == rounds:
            break
        states, unsure, outputs = next_states, next_unsure, next_outputs
        # A piston that may have moved, unknown or not, moved what it moves.
        traveled.update(setting)
        applied += 1
    final: dict = {}
    if shifted:
        # Still changing after the last round: every cell that would
        # change again, and every cell reading one.
        stuck = (shifted | _downstream(feeds, shifted)).intersection(free)
        why = Unknown(f"does not settle in {rounds} rounds: a clock, or a chain "
                      f"longer than that", cells=sorted(shifted))
        for cell in stuck:
            unsure[cell] = (why if cell not in unsure
                            else _merged((unsure[cell], why), 0, SIGNAL_MAX))
    # A trapdoor the settling moves, or may: what stands on, hangs on or
    # joins it is read again with it at its other open, and each cell that
    # reads otherwise is settled again unknown from the start.
    more = _shaken_by(base, [cell for cell in free if kinds[cell] == "trapdoor"],
                      {cell: unsure.get(cell, states.get(cell)) for cell in free},
                      [cell for cell in region if cell not in shaken], kinds,
                      held)
    if more:
        return _settle(view, asked, forced=forced, rounds=rounds,
                       rest=resting[0], fire=fire, shaken={**shaken, **more})
    for cell in region:
        if cell in held:
            final[cell] = base.state(cell)
        elif cell in unsure and cell in shapeless:
            final[cell] = _merged((unsure[cell], shapeless[cell]), 0, SIGNAL_MAX)
        elif cell in unsure:
            final[cell] = unsure[cell]
        elif cell in shapeless:
            final[cell] = shapeless[cell]
        else:
            final[cell] = states[cell]
    # The output each comparator's block entity comes to: unknown wherever
    # its state is, and a forced one's as it stands.
    settled_outputs: dict = {}
    for cell in region:
        if kinds[cell] != "comparator":
            continue
        if cell in held:
            settled_outputs[cell] = _stored_output(base, cell, base.state(cell))
        elif isinstance(final[cell], Unknown):
            settled_outputs[cell] = _any_output(final[cell])
        else:
            settled_outputs[cell] = outputs[cell]
    changed = tuple(sorted(
        cell for cell in set(region) | set(held)
        if isinstance(final.get(cell), Unknown)
        or final.get(cell, base.state(cell)) != view.state(cell)))
    for cell in region:
        value = final[cell]
        if isinstance(value, Unknown):
            unjudged.setdefault(cell, Unjudged(cell, base.state(cell), value.reason))
        elif cell in held and cell in shaken:
            # Held at its state, but what it gives is unknown: the game
            # drops it as the trapdoor it stands or hangs on moves.
            unjudged.setdefault(cell, Unjudged(cell, base.state(cell),
                                               shaken[cell].reason))
    for cell in sorted(fired):
        unjudged.setdefault(cell, Unjudged(cell, base.state(cell), fired[cell]))
    for cell in sorted(traveled):
        if not isinstance(final[cell], Unknown):
            unjudged.setdefault(cell, Unjudged(cell, base.state(cell), (
                f"the piston at {cell} would {traveled[cell][0]} as the circuit "
                f"settles: what its travel moves is not followed here")))
    for cell in sorted(notes):
        if (cell not in traveled and notes[cell][:1] == ("headless",)
                and not isinstance(final[cell], Unknown)):
            unjudged.setdefault(cell, Unjudged(cell, base.state(cell), (
                f"{notes[cell][2]}, which settling does not follow")))
    for cell in sorted(fired_observers):
        unjudged.setdefault(cell, Unjudged(cell, base.state(cell),
                                           fired_observers[cell]))
    # What the settled cells leave beside them: a play property nobody can
    # say reads as unknown; a shape nobody can say reads as itself.
    settled_view = _Unsure(base.with_cells(states), {
        cell: value for cell, value in unsure.items()
        if cell in final or cell in fired_observers},
        settled_outputs, moving, told, reshaped)
    outside = []
    # The cells outside that the settling leaves not at rest, or that could
    # not be read or judged: an observer among the cells watching one fires.
    doubtful: set = set()
    near = sorted({(x + dx, y + dy, z + dz) for (x, y, z) in changed
                   for dx, dy, dz in _NEAR} - inside)
    for cell in near:
        state = settled_view.state(cell)
        if state is None:
            doubtful.add(cell)
            unjudged.setdefault(cell, Unjudged(
                cell, None, settled_view.why(cell) or f"{cell} was not read"))
            continue
        if (_sensor_rest(state) == "observer"
                and _properties(state)["powered"] != "true"):
            sees = _at(cell, _properties(state)["facing"])
            if sees not in changed:
                continue
            now = final.get(sees, base.state(sees))
            if isinstance(now, Unknown):
                why = (f"the observer at {cell} watches {sees}, whose state as "
                       f"the circuit settles cannot be said: whether it fires "
                       f"cannot be said, and a pulse is play, which nothing here "
                       f"follows")
            elif not held:
                continue
            else:
                was = at_rest(sees)
                if isinstance(was, Unknown):
                    why = (f"the observer at {cell} watches {sees}, whose state "
                           f"at rest cannot be said: whether it fires cannot be "
                           f"said, and a pulse is play, which nothing here "
                           f"follows")
                elif now != was:
                    why = (f"the observer at {cell} watches {sees}, which changes "
                           f"as the circuit settles: it fires, and a pulse is "
                           f"play, which nothing here follows")
                else:
                    continue
            unjudged.setdefault(cell, Unjudged(cell, state, why))
            continue
        kind = _settle_kind(state)
        if kind is None:
            continue
        found = _NEXT[kind](settled_view, cell, state)
        if isinstance(found, Unknown):
            doubtful.add(cell)
            unjudged.setdefault(cell, Unjudged(cell, state, found.reason))
        elif not found.at_rest:
            doubtful.add(cell)
            outside.append(_fault(settled_view, found))
    # An observer among the cells watching a cell outside them that the
    # settling leaves not at rest fires at that cell's next update: settle
    # again with it fired from the start.
    late: dict = {}
    for cell in watchers:
        sees = watched(cell)
        if cell in fired_observers or sees in inside or sees not in doubtful:
            continue
        if settled_view.state(sees) is None or not any(
                fault.cell == sees for fault in outside):
            late[cell] = (f"the observer at {cell} watches {sees}, outside the "
                          f"cells, which could not be read or judged as the "
                          f"circuit settles: whether it fires cannot be said, "
                          f"and a pulse is play, which nothing here follows")
        else:
            late[cell] = (f"the observer at {cell} watches {sees}, outside the "
                          f"cells, which the circuit leaves not at rest: it fires "
                          f"at that cell's next update, and a pulse is play, "
                          f"which nothing here follows")
    if late:
        return _settle(view, asked, forced=forced, rounds=rounds,
                       rest=resting[0], fire={**fire, **late}, shaken=shaken)
    return Settled(final, changed, applied, loops, tuple(outside),
                   tuple(unjudged[cell] for cell in sorted(unjudged)),
                   tuple(sorted(settled_outputs.items())))


def rest_states(view: PlanView, cells) -> dict:
    """The states a machine is written in, at rest, where no block changes
    without a stimulus: where the families among ``cells`` settle with
    nothing forced, each dust's sides as :func:`wire_sides` gives them,
    ``{cell: BlockState}`` in cell order. Refused
    (:class:`~heaton_voxel.craft.errors.Refused`, every cell an
    :class:`Unjudged` in its ``faults``, in cell order) where any of them
    has no state this model can name; where a piston among them would
    extend or retract at rest: a machine is written at rest, in the pose
    it rests in, and settling moves no block, so the arm and what a travel
    moves are the rule's to lay (``motion.apply``); and where a piston
    among them stands extended and powered with no arm of its own before
    it, which no update gives it (:func:`settle` names it)."""
    _refuse_experimental(view)
    found = settle(view, cells)
    named = {each.cell: each for each in found.unjudged}
    unknown, moved, headless = [], [], []
    for cell, value in found.states.items():
        laid = view.state(cell)
        if isinstance(value, Unknown):
            unknown.append(Unjudged(cell, laid, value.reason))
            continue
        word = _travels(laid, value)
        if word is not None:
            moved.append(Unjudged(cell, laid, (
                f"the piston at {cell} would {word} at rest: a machine is written "
                f"in the pose it rests in, its arm and what it has moved with it")))
        elif _family(value) == "piston" and cell in named:
            # A piston settle holds as laid and still names: headless.
            headless.append(named[cell])
    faults = sorted(unknown + moved + headless, key=lambda each: each.cell)
    if faults:
        kinds = [words for words, those in (
            (("cells", "have no rest this model can name"), unknown),
            (("pistons", "would move at rest"), moved),
            (("pistons", "stand extended with no arm before them"), headless))
            if those]
        if len(kinds) == 1:
            what = " ".join(kinds[0])
        else:
            what = "cells " + " or ".join(
                verb if noun == "cells" else f"are pistons that {verb}"
                for noun, verb in kinds)
        raise Refused(f"a machine is written at rest, and {len(faults)} of these "
                      f"{what}, first: {faults[0]}", faults=faults)
    return dict(found.states)


def rest_outputs(view: PlanView, cells) -> dict:
    """The output each comparator among ``cells`` is written with, at
    rest, where no block changes without a stimulus: the ``OutputSignal``
    its block entity comes to where the circuit settles with nothing
    forced (:attr:`Settled.outputs`), ``{cell: int}`` in cell order --
    :func:`rest_states`' partner for the block entities a rule declares.
    Refused (:class:`~heaton_voxel.craft.errors.Refused`, every such
    comparator an :class:`Unjudged` in its ``faults``) where any of them
    has no output this model can name -- a comparator reading a
    container whose contents move as the circuit settles among them -- or
    settles past 15, reading a container whose stacks hold more than their
    size: written so, its ``OutputSignal`` is one :func:`stored_output`
    does not judge, so it is not written."""
    _refuse_experimental(view)
    found = settle(view, cells)
    faults = []
    for cell, value in found.outputs:
        if isinstance(value, Unknown):
            faults.append(Unjudged(cell, view.state(cell), value.reason))
        elif value > SIGNAL_MAX:
            faults.append(Unjudged(cell, view.state(cell), (
                f"the comparator at {cell} would store OutputSignal {value} at "
                f"rest, outside 0 to 15: what reads it is not judged")))
    if faults:
        raise Refused(f"a machine is written at rest, and {len(faults)} of these "
                      f"comparators have no output this model can name from 0 "
                      f"to 15, first: {faults[0]}", faults=faults)
    return dict(found.outputs)


# --------------------------------------------------------------------------
# What a hand reaches
# --------------------------------------------------------------------------


class _Turned:
    """A view in which some cells hold another block entity than the view
    answers there: ``turned`` maps a cell to the block entity a hand leaves
    it holding (:attr:`Driver.tile`), a lectern turned to another page.
    Every other member is the view's own, and :meth:`with_cells` keeps the
    turned block entities over the cells it lays, as a view's own keeps its
    block entities."""

    __slots__ = ("view", "turned")

    def __init__(self, view, turned: dict):
        self.view = view
        self.turned = turned

    def __getattr__(self, name):
        return getattr(self.view, name)

    def block_entity(self, cell):
        cell = _cell(cell)
        if cell in self.turned:
            return self.turned[cell]
        return self.view.block_entity(cell)

    def block_entity_why(self, cell):
        if _cell(cell) in self.turned:
            return None
        return self.view.block_entity_why(cell)

    def with_cells(self, cells) -> "_Turned":
        return _Turned(self.view.with_cells(cells), self.turned)


class Driver(NamedTuple):
    """A cell a hand works, and the state it leaves it in
    (:func:`worked`); and ``tile``, the block entity it leaves the cell
    holding where what a hand changes is that and not the state -- a
    lectern's page (:func:`other_pages`) -- or None, where the cell keeps
    the block entity the view answers there."""

    cell: tuple
    active: BlockState
    tile: TagCompound | None = None


class Trial(NamedTuple):
    """A net to try: its ``name``, the :class:`Driver` cells a hand works,
    and the ``loads`` each should change."""

    name: str
    drivers: tuple
    loads: tuple


class Reach(NamedTuple):
    """One driver against one load: whether throwing the driver changes
    the load's reading (``reached``), and its reading at rest and with the
    driver thrown -- ``"lit"`` or ``"dark"`` for a lamp or a torch,
    ``"powered"`` or ``"unpowered"`` for dust, a repeater or a comparator,
    ``"locked"`` or ``"unlocked"`` for a hopper, ``"triggered"`` or
    ``"untriggered"`` for a dispenser or a dropper, ``"extended"`` or
    ``"retracted"`` for a piston, ``"open"`` or ``"shut"`` for a trapdoor,
    ``"powered"`` or ``"unpowered"`` for a note block -- each an
    :class:`Unknown` where the settle could not say."""

    net: str
    driver: tuple
    load: tuple
    reached: bool | Unknown
    rest: str | Unknown
    active: str | Unknown


class Finding(NamedTuple):
    """What a check of declared nets found at one cell, with why, by
    ``kind``. Of a signal net (:func:`unreached`): a load no driver of its
    net changes (``"unreached"``), or one, a source or a sink this model
    could not try (``"unjudged"``). Of an item net
    (:func:`unreached_items`): a sink no source's items reach
    (``"unreached"``); a hopper that pushes the net's items into a
    container the machine does not hold (``"escapes"``), or pulls items
    into the net out of one (``"joins"``); a container of the machine the
    net's items reach and can leave neither toward a sink nor out of the
    machine (``"stranded"``); and what could not be judged
    (``"unjudged"``). Every kind but ``"unjudged"`` is a fault."""

    kind: str
    net: str
    cell: tuple
    reason: str

    def __str__(self) -> str:
        return f"net {self.net}: {self.cell}: {self.kind}: {self.reason}"


#: The families a load is read from (:func:`_reading` reads each).
_READABLE = ("dust", "repeater", "torch", "wall torch", "lamp", "comparator",
             "hopper", "dispenser", "dropper", "piston", "trapdoor", "note",
             "powered rail")

#: The loads, in a refusal's words.
_LOAD_WORDS = ("dust, a lamp, a redstone torch, a repeater, a comparator, a "
               "hopper, a dispenser, a dropper, a piston, a trapdoor, a note "
               "block or a powered or an activator rail")


def _the(state: BlockState) -> str:
    """A block in a message, as ``the`` one: ``the lever``, ``the dust``."""
    if state.name == WIRE:
        return "the dust"
    return "the " + (state.name.partition(":")[2] or state.name).replace("_", " ")


def _reading(value):
    """A load's reading, from its settled state or the :class:`Unknown` it
    is."""
    if isinstance(value, Unknown):
        return Unknown(value.reasons, cells=value.cells, high=1)
    props = _properties(value)
    family = _family(value)
    if family == "dust":
        return "powered" if props["power"] != "0" else "unpowered"
    if family in ("repeater", "comparator", "note", "powered rail"):
        return "powered" if props["powered"] == "true" else "unpowered"
    if family == "hopper":
        return "unlocked" if props["enabled"] == "true" else "locked"
    if family in ("dispenser", "dropper"):
        return "triggered" if props["triggered"] == "true" else "untriggered"
    if family == "piston":
        return "extended" if props["extended"] == "true" else "retracted"
    if family == "trapdoor":
        return "open" if props["open"] == "true" else "shut"
    return "lit" if props["lit"] == "true" else "dark"


def _load_value(settled: Settled, view, cell):
    """A load's state in a settle, or why there is none."""
    if cell in settled.states:
        return settled.states[cell]
    return _unread(view, cell, high=1)


def _differs(before, after):
    """Whether two readings differ, unknown where either is."""
    unsure = [each for each in (before, after) if isinstance(each, Unknown)]
    if unsure:
        return _merged(unsure, 0, 1)
    return before != after


def _trials_of(trials) -> list:
    """``trials`` as :class:`Trial` values, sorted by name, every driver a
    :class:`Driver` and every cell refused by name where it is none."""
    if isinstance(trials, (str, bytes)):
        raise NBTError(f"{trials!r} is not a collection of nets to try")
    found = []
    seen = set()
    for trial in list(trials):
        try:
            name, drivers, loads = trial
        except (TypeError, ValueError):
            raise NBTError(f"{trial!r} is not a net to try: give (name, drivers, "
                           f"loads)") from None
        if not isinstance(name, str) or not name:
            raise NBTError(f"a net to try is named, not {name!r}")
        if name in seen:
            raise NBTError(f"two nets to try are named {name!r}")
        seen.add(name)
        made = []
        for driver in drivers:
            tile = None
            try:
                if isinstance(driver, Driver):
                    cell, active, tile = driver
                else:
                    cell, active = driver
            except (TypeError, ValueError):
                raise NBTError(f"net {name}: {driver!r} is not a driver: give "
                               f"(cell, the state a hand leaves it in)") from None
            if tile is not None and not isinstance(tile, TagCompound):
                raise NBTError(f"net {name}: the driver at {cell} leaves its cell "
                               f"holding {type(tile).__name__} {tile!r}, which is "
                               f"no block entity")
            made.append(Driver(_cell(cell), loads_as(active), tile))
        made.sort(key=lambda each: (each.cell, str(each.active)))
        found.append(Trial(name, tuple(made), _cells_of(loads)))
    return sorted(found, key=lambda each: each.name)


class ReachReport:
    """What :func:`reach` found: ``reaches`` (a :class:`Reach` for every
    driver and load of every net, by net, then driver, then load),
    ``findings`` (a :class:`Finding` for every load no driver of its net
    changes, or none can be said to, sorted by net and cell), ``unjudged``
    (an :class:`Unjudged` for every cell its settles could not say,
    sorted by cell) and ``outside`` (a :class:`RestFault` for every cell
    outside the ones settled that throwing a driver would change). It
    says no more than that: :meth:`text` ends saying so."""

    __slots__ = ("reaches", "findings", "unjudged", "outside", "_nets", "_loads")

    def __init__(self, reaches: tuple, findings: tuple, unjudged: tuple,
                 outside: tuple, nets: int, loads: int):
        self.reaches = reaches
        self.findings = findings
        self.unjudged = unjudged
        self.outside = outside
        self._nets = nets
        self._loads = loads

    def __eq__(self, other) -> bool:
        if not isinstance(other, ReachReport):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name)
                   for name in self.__slots__)

    def __hash__(self) -> int:
        return hash((self.reaches, self.findings, self.unjudged, self.outside))

    def text(self) -> str:
        """The report as lines: every driver against every load, what was
        not reached, what was not judged, what outside would change, and
        the sentence every static report ends with."""
        drivers = {(each.net, each.driver) for each in self.reaches}
        lines = [f"{_count(self._nets, 'net', 'nets')}, "
                 f"{_count(len(drivers), 'driver', 'drivers')}, "
                 f"{_count(self._loads, 'load', 'loads')}"]
        for each in self.reaches:
            rest = _reading_words(each.rest)
            active = _reading_words(each.active)
            what = ("changes" if each.reached is True else "stays"
                    if each.reached is False else "cannot be said")
            lines.append(f"  net {each.net}: {each.driver} thrown: {each.load} "
                         f"{rest} at rest, {active} thrown: {what}")
        missed = [each for each in self.findings if each.kind == "unreached"]
        unsure = [each for each in self.findings if each.kind != "unreached"]
        lines += _section("unreached", missed)
        lines += _section("not judged", unsure + list(self.unjudged))
        lines += _section("outside the cells would change", self.outside)
        lines.append(_D7)
        return "\n".join(lines)

    def __repr__(self) -> str:
        missed = sum(1 for each in self.findings if each.kind == "unreached")
        unsure = sum(1 for each in self.findings if each.kind != "unreached")
        return (f"<ReachReport {_count(self._nets, 'net', 'nets')}, "
                f"{_count(self._loads, 'load', 'loads')}, {missed} unreached, "
                f"{unsure} not judged>")


def _reading_words(value) -> str:
    if isinstance(value, Unknown):
        return f"unknown ({value.reason})"
    return value


def worked(state) -> BlockState:
    """The state a hand leaves a driver in: a lever with ``powered``
    flipped. ``NBTError`` for any other block -- a button's press and a
    plate's step are pulses, which no rule here follows."""
    state = loads_as(state)
    if _family(state) != "lever":
        raise NBTError(f"no rule here says what a hand does to "
                       f"{_named_block(state)} in this phase: only to a lever")
    thrown = _properties(state)["powered"] != "true"
    return state.with_properties(powered=_text(thrown))


def other_reading(state) -> BlockState:
    """The state a daylight detector is tried at as a net's source: a
    detector at power 0 at power 1, the weakest night, and at any other
    power at 0 -- the sky and the clock set its power, so no hand works
    it, and power 1 is the least it gives anything once it gives at all.
    A sink reached only at a higher power is unreached by it: a rule
    makes its loads read the detector's least power, or stands them beside
    it. ``NBTError`` for any other block (:func:`worked` is the lever's)."""
    state = loads_as(state)
    if _sensor_rest(state) != "daylight detector":
        raise NBTError(f"no other reading is tried here of {_named_block(state)}: "
                       f"only of a daylight detector")
    lit = _properties(state)["power"] != "0"
    return state.with_properties(power="0" if lit else "1")


def other_pages(view: PlanView, cell) -> tuple:
    """What a lectern at ``cell`` is tried at as a net's source: one
    ``(state, block entity)`` for each reading other than its own that a
    page of its book gives (:func:`analog_signal`'s ``"lectern"``), its
    block entity as stored with ``Page`` that page -- the nearest page
    giving that reading, the one past it on a tie -- in the order of
    those pages' distance from its own. A hand turns a lectern to any page
    it likes, so a sink is reached where some page changes it: a lock's
    lamp is lit at the key page alone, which is no neighbor of most pages.
    The pages of one reading are one trial, since the model reads a page
    only through its reading; a book of two pages or more reads 1 at its
    first page and 15 at its last, so there is always another, and never
    more than 14. The turn's own pulse -- ``powered`` for 2 ticks
    (``signalPageChange``) -- is play, which the settle does not follow: a
    cell that reads the lectern's signal is unjudged in the trial, and what
    reads it through a conductor sees only its reading (fact 3 of the
    lectern's design).

    ``NBTError``, naming why, for any other block; for a lectern whose
    state holds no book (``has_book=false``, read as 0 whatever its block
    entity holds), one holding no book or a book of one page (a reading no
    page turn moves), and one stored powered, which is stuck
    (:data:`LECTERN_RESTS`) and so no source at rest; and where its block
    entity is not read or is in a form this reader does not read."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        raise NBTError(f"no page is turned at {cell}: "
                       f"{view.why(cell) or 'it was not read'}")
    state = loads_as(state)
    if _lectern_rest(state) != "lectern":
        raise NBTError(f"no other page is tried here of {_named_block(state)} "
                       f"at {cell}: only of a lectern")
    props = _properties(state)
    if props["powered"] == "true":
        raise NBTError(f"the lectern at {cell} is stored powered with no tick to "
                       f"clear it, so it is no source at rest, and no page is "
                       f"turned from it here")
    if props["has_book"] != "true":
        raise NBTError(f"the lectern at {cell} holds no book by its state, so it "
                       f"reads 0 at every page, and no page turned moves it")
    found = _lectern_open(view, cell, state)
    if isinstance(found, Unknown):
        raise NBTError(f"no page is turned at {cell}: {found.reason}")
    page, pages, has_book = found
    if not has_book or pages < 2:
        held = ("no book in its block entity" if not has_book
                else f"a book of {_count(pages, 'page', 'pages')}")
        raise NBTError(f"the lectern at {cell} holds {held}, so it reads "
                       f"{_lectern_signal(page, pages, has_book)} whatever its "
                       f"page, and no page turned moves it")
    readings = {_lectern_signal(page, pages)}
    near = sorted((other for other in range(pages) if other != page),
                  key=lambda other: (abs(other - page), other < page))
    stored = view.block_entity(cell)
    found = []
    for other in near:
        reading = _lectern_signal(other, pages)
        if reading in readings:
            continue
        readings.add(reading)
        tile = TagCompound(stored)
        tile["Page"] = TagInt(other)
        found.append((state, tile))
    return tuple(found)


def reach(view: PlanView, cells, trials) -> ReachReport:
    """Whether each net's drivers reach its loads: the circuit among
    ``cells`` settled as it stands (:func:`settle`), and again with each
    driver of each :class:`Trial` held at its ``active`` state -- and,
    where it carries a ``tile``, its cell holding that block entity, as a
    lectern turned to another page does (:func:`other_pages`) -- every
    load's reading compared. A load no driver of its net changes is a
    :class:`Finding` ``"unreached"``, naming the driver tried and the
    reading it kept; a load none is known to change and some cannot be
    said to is ``"unjudged"``, never unreached.

    A load is read as dust, a repeater or a comparator powered or not, a
    lamp or a torch lit or dark, a hopper locked or not, a dispenser or a
    dropper triggered or not, a trapdoor open or shut, a note block powered
    or not, a piston extended or retracted where it settles, its travel not
    followed (:func:`settle`); ``NBTError`` for a
    driver or a load outside ``cells``, and for a load of any other block.
    Exact under the game's
    rules where the circuit holds no loop a driver disturbs; a loop, a
    lock that moves, a comparator reading contents that move, an observer
    whose watched cell a driver changes, and whatever reads them are
    unjudged."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    plan = _trials_of(trials)
    for trial in plan:
        for driver in trial.drivers:
            if driver.cell not in inside:
                raise NBTError(f"net {trial.name}: the driver at {driver.cell} is "
                               f"not among the cells")
        for load in trial.loads:
            if load not in inside:
                raise NBTError(f"net {trial.name}: the load at {load} is not "
                               f"among the cells")
            state = view.state(load)
            if state is not None and _family(state) not in _READABLE:
                raise NBTError(f"net {trial.name}: no reading for "
                               f"{_named_block(state)} at {load} in this phase: "
                               f"a load is {_LOAD_WORDS}")
    rest = settle(view, asked)
    unjudged = {each.cell: each for each in rest.unjudged}
    outside: dict = {}
    reaches = []
    findings = []
    for trial in plan:
        mine: dict = {load: [] for load in trial.loads}
        for driver in trial.drivers:
            # A driver that leaves its cell holding another block entity --
            # a lectern turned to another page -- is settled over a view
            # answering that one there; the rest is the view's own.
            over = (view if driver.tile is None
                    else _Turned(view, {driver.cell: driver.tile}))
            active = _settle(over, asked, forced={driver.cell: driver.active},
                             rest=rest.states)
            for each in active.unjudged:
                unjudged.setdefault(each.cell, each)
            for fault in active.outside:
                outside.setdefault(fault.cell, fault)
            for load in trial.loads:
                before = _reading(_load_value(rest, view, load))
                after = _reading(_load_value(active, view, load))
                found = Reach(trial.name, driver.cell, load,
                              _differs(before, after), before, after)
                reaches.append(found)
                mine[load].append(found)
        for load in trial.loads:
            tried = mine[load]
            if any(each.reached is True for each in tried):
                continue
            noun = _the_load(view, load)
            unsure = [each.reached for each in tried if isinstance(each.reached, Unknown)]
            if not tried:
                findings.append(Finding("unjudged", trial.name, load, (
                    f"the net has no driver to throw, so whether anything "
                    f"reaches {noun} at {load} is not judged")))
            elif unsure:
                findings.append(Finding("unjudged", trial.name, load, (
                    f"whether {_drivers_trying(view, tried)} changes "
                    f"{noun} at {load} cannot be said: "
                    f"{_merged(unsure, 0, 1).reason}")))
            else:
                findings.append(Finding("unreached", trial.name, load, (
                    f"with {_drivers_tried(view, tried)} {noun} at {load} "
                    f"stays {tried[0].rest}, as it is at rest")))
    findings.sort(key=lambda each: (each.net, each.cell, each.kind, each.reason))
    loads = sum(len(trial.loads) for trial in plan)
    return ReachReport(tuple(reaches), tuple(findings),
                       tuple(unjudged[cell] for cell in sorted(unjudged)),
                       tuple(outside[cell] for cell in sorted(outside)),
                       len(plan), loads)


def _the_load(view, cell) -> str:
    state = view.state(cell)
    return "the cell" if state is None else _the(state)


def _drivers_words(view, tried) -> str:
    """The drivers a load was tried against, in a message."""
    drivers = sorted({each.driver for each in tried})
    if len(drivers) == 1:
        state = view.state(drivers[0])
        noun = "the driver" if state is None else _the(state)
        return f"{noun} at {drivers[0]}"
    return f"any one of the {len(drivers)} drivers at {_cells_words(drivers)}"


def _lecterns_among(view, tried) -> int:
    """How many of the drivers a load was tried against are lecterns, each
    tried turned to each page that reads otherwise (:func:`other_pages`)."""
    return sum(1 for cell in {each.driver for each in tried}
               if view.state(cell) is not None
               and _lectern_rest(loads_as(view.state(cell))) == "lectern")


def _mixed_words(view, tried) -> str:
    """How each kind of driver among ``tried`` was tried, in a message's
    parenthesis, where a lectern is among them."""
    kinds = []
    if len({each.driver for each in tried}) > (
            _detectors_among(view, tried) + _lecterns_among(view, tried)):
        kinds.append("a lever thrown")
    if _detectors_among(view, tried):
        kinds.append("a daylight detector read at its other reading")
    kinds.append("a lectern turned to each page that reads otherwise")
    return ", ".join(kinds)


def _detectors_among(view, tried) -> int:
    """How many of the drivers a load was tried against are daylight
    detectors, which no hand throws: each is read at its other reading."""
    return sum(1 for cell in {each.driver for each in tried}
               if view.state(cell) is not None
               and _sensor_rest(view.state(cell)) == "daylight detector")


def _drivers_tried(view, tried) -> str:
    """The drivers a load was tried against, as each was tried: a lever
    thrown, a daylight detector read at its other reading
    (:func:`other_reading`)."""
    words = _drivers_words(view, tried)
    detectors = _detectors_among(view, tried)
    drivers = len({each.driver for each in tried})
    if _lecterns_among(view, tried):
        if drivers == 1:
            return f"{words} turned to each page that reads otherwise"
        return f"{words} ({_mixed_words(view, tried)})"
    if not detectors:
        return f"{words} thrown"
    if drivers == 1:
        return f"{words} read at its other reading"
    return (f"{words} (a lever thrown, a daylight detector read at its other "
            f"reading)")


def _drivers_trying(view, tried) -> str:
    """:func:`_drivers_tried` as the subject of a sentence."""
    words = _drivers_words(view, tried)
    detectors = _detectors_among(view, tried)
    drivers = len({each.driver for each in tried})
    if _lecterns_among(view, tried):
        if drivers == 1:
            return f"turning {words} to each page that reads otherwise"
        return f"{words} ({_mixed_words(view, tried)})"
    if not detectors:
        return f"throwing {words}"
    if drivers == 1:
        return f"reading {words} at its other reading"
    return (f"{words} (a lever thrown, a daylight detector read at its other "
            f"reading)")


def _nets_of(nets) -> list:
    """``nets`` as ``(name, sources, sinks)`` triples of cells."""
    if isinstance(nets, (str, bytes)):
        raise NBTError(f"{nets!r} is not a collection of nets")
    found = []
    seen = set()
    for net in list(nets):
        if isinstance(net, (str, bytes)) or not isinstance(net, (tuple, list)) \
                or len(net) != 3:
            raise NBTError(f"{net!r} is not a net: give (name, sources, sinks), "
                           f"the sources and sinks cells of the world")
        name, sources, sinks = net
        if not isinstance(name, str) or not name:
            raise NBTError(f"a net is named, not {name!r}")
        if name in seen:
            raise NBTError(f"two nets are named {name!r}")
        seen.add(name)
        found.append((name, _cells_of(sources), _cells_of(sinks)))
    return found


def unreached(view: PlanView, nets, *, cells) -> list:
    """The declared nets' loads no source reaches: the writer's form of
    :func:`reach`. ``nets`` is ``(name, sources, sinks)`` triples of world
    cells, each among ``cells``. Each source is thrown as :func:`worked`
    says and the circuit among ``cells`` settled; the result, sorted by
    net and cell, is a :class:`Finding` ``"unreached"`` for each sink no
    source of its net changes, and a :class:`Finding` ``"unjudged"`` for
    each sink whose outcome cannot be said, each source no rule here can
    throw (anything but a lever, a daylight detector and a lectern a page
    of which is turned) or read, and each sink with no reading -- a sink a
    source that could not be thrown might reach is unjudged, never
    unreached. A daylight detector is a source no hand throws, tried at its
    other reading (:func:`other_reading`): power 1 where it is written at
    0, the weakest night. A lectern is tried turned to each page that reads
    otherwise (:func:`other_pages`), one trial a reading, its block entity
    at that page, and a sink any of them changes is reached; one whose page
    no turn moves, or that it cannot read, is a source not tried, named. It
    never raises for what it cannot judge: it names it. ``NBTError`` for a
    source or a sink outside ``cells``."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    declared = _nets_of(nets)
    for name, sources, sinks in declared:
        for cell in sources + sinks:
            if cell not in inside:
                raise NBTError(f"net {name}: {cell} is not among the cells")
    findings = []
    trials = []
    untried: dict = {}
    for name, sources, sinks in declared:
        drivers = []
        for source in sources:
            state = view.state(source)
            if state is None:
                untried.setdefault(name, []).append(source)
                findings.append(Finding("unjudged", name, source, (
                    f"the source could not be read: "
                    f"{view.why(source) or 'it was not read'}")))
            elif _sensor_rest(state) == "daylight detector":
                drivers.append(Driver(source, other_reading(state)))
            elif _lectern_rest(state) == "lectern":
                try:
                    drivers += [Driver(source, *other)
                                for other in other_pages(view, source)]
                except NBTError as caught:
                    untried.setdefault(name, []).append(source)
                    findings.append(Finding("unjudged", name, source, (
                        f"no page of the lectern is tried here: {caught}")))
            elif _family(state) != "lever":
                untried.setdefault(name, []).append(source)
                findings.append(Finding("unjudged", name, source, (
                    f"no rule here says what a hand does to {_named_block(state)} "
                    f"in this phase: only to a lever, and a daylight detector is "
                    f"tried at its other reading and a lectern at each page that "
                    f"reads otherwise")))
            else:
                drivers.append(Driver(source, worked(state)))
        loads = []
        for sink in sinks:
            state = view.state(sink)
            if state is not None and _family(state) not in _READABLE:
                findings.append(Finding("unjudged", name, sink, (
                    f"no reading for {_named_block(state)} in this phase: a sink "
                    f"is read as {_LOAD_WORDS}")))
            else:
                loads.append(sink)
        if drivers:
            trials.append(Trial(name, tuple(drivers), tuple(loads)))
        else:
            for sink in loads:
                findings.append(Finding("unjudged", name, sink, (
                    f"no source of the net could be thrown here, so whether one "
                    f"reaches {_the_load(view, sink)} at {sink} is not judged")))
    for finding in reach(view, asked, trials).findings:
        if finding.kind == "unreached" and finding.net in untried:
            findings.append(Finding("unjudged", finding.net, finding.cell, (
                f"{finding.reason}; but the sources at "
                f"{_cells_words(untried[finding.net])} could not be thrown here, "
                f"and might reach it")))
        else:
            findings.append(finding)
    return sorted(findings, key=lambda each: (each.net, each.cell, each.kind,
                                              each.reason))


# --------------------------------------------------------------------------
# Where items go: the hoppers' routes
# --------------------------------------------------------------------------


class ItemContainer(NamedTuple):
    """The container a hopper finds at a cell (:func:`item_container`):
    ``kind`` ``"block"`` (a block whose block entity is a container),
    ``"double"`` (a chest and its other half, one container),
    ``"worldly"`` (a block that is a container by itself: a composter) or
    ``"none"``; ``cells`` its block cells, a double chest's first half
    first, and none for none; ``block`` the block's id, None for none."""

    kind: str
    cells: tuple
    block: str | None


class ItemRoute(NamedTuple):
    """One source of an item net against one of its sinks, by the hoppers'
    routes at rest (:func:`item_routes`): whether items put into the
    source reach the sink (``reached``: ``True``, ``False`` -- as it is
    where the source or the sink holds no container a route runs through
    -- or an :class:`Unknown` yes or no where a route they could take is
    not judged, or the source or the sink cannot be read), and the
    containers they pass through on the way (``path``, each by its first
    cell, the source and the sink as given), ``()`` where they do not
    reach it."""

    net: str
    source: tuple
    sink: tuple
    reached: bool | Unknown
    path: tuple


#: The containers a route runs through, in a message's words: the blocks
#: whose chains hold a :data:`ROUTED_CONTAINERS` class.
_ROUTED_WORDS = "a hopper, a chest, a barrel, a dispenser or a dropper"

#: Whether a block is one a route runs through, by its id.
_ROUTED: dict[str, bool] = {}


def _routed(found) -> bool:
    """Whether ``found``, an :func:`item_container` answer, is a container
    a route runs through: a block or a double chest whose block's chain
    holds a :data:`ROUTED_CONTAINERS` class, every slot of which takes and
    gives any item from any side."""
    if not isinstance(found, ItemContainer) or found.kind not in ("block", "double"):
        return False
    name = found.block
    routed = _ROUTED.get(name)
    if routed is None:
        routed = _ROUTED[name] = bool(set(classes_of(name)) & set(ROUTED_CONTAINERS))
    return routed


def _tile_kept(view, cell, state: BlockState):
    """An :class:`Unknown` where the block entity at ``cell``, under the
    container block ``state``, is of another type than its block holds or
    is not read (the view's ``block_entity_why``); None where it is its
    own, or where none is stored and the game makes a fresh one."""
    tile = view.block_entity(cell)
    if tile is None:
        why = view.block_entity_why(cell)
        return None if why is None else Unknown(why, cells=(cell,))
    return _foreign(cell, state, tile)


def _chest_container(view, cell, state: BlockState):
    """:func:`item_container` for a chest of any kind (javap, 26.3,
    ``ChestBlock.getContainer(..., true)`` 0-27: ``combine`` with no
    blocked test, over ``DoubleBlockCombiner.combineWithNeigbour``
    0-268): the chest alone where it is single, or where the cell its
    connected side points at holds no half of its own block facing its
    way and of the other kind; with that half, the ``RIGHT`` half first
    (``getBlockType`` 0-36), where it does -- the half's block entity read
    as the chest's own is."""
    props = _properties(state)
    if props["type"] == "single":
        return ItemContainer("block", (cell,), state.name)
    partner_cell = _at(cell, _chest_connected(props))
    partner = view.state(partner_cell)
    if partner is None:
        return _unread(view, partner_cell)
    other = _properties(partner)
    if (partner.name != state.name or other.get("type") in ("single", props["type"])
            or other.get("facing") != props["facing"]):
        return ItemContainer("block", (cell,), state.name)
    kept = _tile_kept(view, partner_cell, partner)
    if kept is not None:
        return kept
    first, second = ((cell, partner_cell) if props["type"] == "right"
                     else (partner_cell, cell))
    return ItemContainer("double", (first, second), state.name)


def _item_container(view, cell):
    """:func:`item_container` with its arguments checked."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    name = state.name
    if any(simple in _WORLDLY for simple in classes_of(name)):
        return ItemContainer("worldly", (cell,), name)
    holds = block_entity_of(name)
    if holds is not None and holds[1] >= 0:
        kept = _tile_kept(view, cell, state)
        if kept is not None:
            return kept
        if "ChestBlock" in classes_of(name):
            return _chest_container(view, cell, state)
        return ItemContainer("block", (cell,), name)
    near = _entities_near(view, "Entity", cell)
    if near is not None:
        return near
    return ItemContainer("none", (), None)


def item_container(view: PlanView, cell):
    """The container a hopper finds at ``cell``, pushing into it or
    pulling out of it: ``HopperBlockEntity.getContainerAt`` (javap, 26.3,
    0-37, over ``getBlockContainer`` 0-94 and ``getEntityContainer``
    0-90), as an :class:`ItemContainer`.

    A composter, the one block that is a ``WorldlyContainerHolder``, is
    ``"worldly"``; a block whose block entity is a container is
    ``"block"`` -- with none stored too, since the level makes a fresh one
    the first time anything asks for it -- and a chest paired with its
    other half by ``ChestBlock.getContainer`` with no blocked test is
    ``"double"``, the two halves one container, the ``RIGHT`` half first.
    Anywhere else the game looks for a container entity in the cell's box
    -- a minecart with a chest or a hopper -- and an entity standing within
    a block of it makes the answer an :class:`Unknown`, since what it is is
    not judged; where none stands it is ``"none"``. A block entity of
    another type than its block holds, one the view cannot read and a cell
    not read are an :class:`Unknown` too. ``NBTError`` for a malformed
    cell."""
    _refuse_experimental(view)
    return _item_container(view, _cell(cell))


#: Why a dropper's pass is never judged, in every finding that names one:
#: a dropper moves an item only on a tick scheduled at a rising signal
#: (``DispenserBlock.neighborChanged`` schedules it 4 on, and
#: ``DispenserBlock.tick`` calls ``dispenseFrom``; javap, 26.4), and a
#: route here follows no signal.
_DROPPER_PASS = ("a dropper passes an item on only when it is fired, and what "
                 "fires it is not followed")


class _Loose(NamedTuple):
    """An edge of the hoppers' routes that is not judged: the hopper or the
    dropper that makes it (``hopper``), the containers items would leave by
    it (``starts``, each by its first cell), why it is not judged, and
    whether a dropper's pass makes it (``dropper``)."""

    hopper: tuple
    starts: tuple
    words: str
    dropper: bool = False


class _Routes:
    """The hoppers' routes among some cells at rest, read once for every
    net: the judged edges between containers, each by its first cell, and
    what is not judged, locked, faces nothing, or leaves or enters the
    machine."""

    __slots__ = ("view", "inside", "found", "forward", "backward", "loose",
                 "locked", "blind", "escapes", "joins")

    def __init__(self, view, asked, inside, rest: Settled):
        self.view = view
        self.inside = inside
        self.found: dict = {}       # cell -> ItemContainer | Unknown
        self.forward: dict = {}     # node -> {node}, the judged edges
        self.backward: dict = {}
        self.loose: list = []       # _Loose
        self.locked: dict = {}      # hopper -> the node it would pull from, or None
        self.blind: dict = {}       # hopper -> the cell it faces, holding no container
        self.escapes: list = []     # (hopper, node not the machine's)
        self.joins: list = []       # (hopper, node not the machine's)
        for cell in asked:
            state = view.state(cell)
            if state is None:
                continue
            family = _family(state)
            if family == "hopper":
                self._hopper(cell, state, rest.states.get(cell))
            elif family == "dropper":
                self._dropper(cell, state)

    def container(self, cell):
        """:func:`item_container` at ``cell``, read once."""
        if cell not in self.found:
            self.found[cell] = _item_container(self.view, cell)
        return self.found[cell]

    def ours(self, node) -> bool:
        """Whether a container, by its first cell, has a cell among the
        machine's: a cell of the machine is its own whatever it holds."""
        found = self.container(node)
        if not isinstance(found, ItemContainer):
            return node in self.inside
        return any(each in self.inside for each in found.cells)

    def _link(self, start, end) -> None:
        self.forward.setdefault(start, set()).add(end)
        self.backward.setdefault(end, set()).add(start)

    def _dropper(self, cell, state: BlockState) -> None:
        """The edge the dropper at ``cell`` makes, never judged: a dropper
        passes what it holds into the container it faces, and drops it into
        the open where it faces none (``DropperBlock.getDispenseMethods``
        gives ``DispenseBehaviorIds.DROPPER``, whose
        ``dispense_behavior/dropper.json`` is ``insert_into_container``,
        then ``drop_item``; ``InsertIntoContainerDispenseBehavior.execute``
        over ``HopperBlockEntity.getContainerAt``; javap, 26.4), but only
        when it is fired, which a route does not follow
        (:data:`_DROPPER_PASS`). So items that reach it may leave by it and
        may not: a sink only it might lead to is unjudged, and it is never
        stranded. A dispenser makes no edge."""
        ahead_cell = _at(cell, _properties(state)["facing"])
        ahead = self.container(ahead_cell)
        if isinstance(ahead, Unknown):
            where = (f"where the dropper at {cell} would pass items cannot be said "
                     f"({ahead.reason})")
        elif ahead.kind == "none":
            where = (f"the dropper at {cell} faces {ahead_cell}, where it finds no "
                     f"container, and would drop items into the open")
        elif not _routed(ahead):
            where = (f"the dropper at {cell} would pass items into "
                     f"{_noun(ahead.block)} at {ahead.cells[0]}, whose slots a route "
                     f"here does not follow before M3")
        elif not self.ours(ahead.cells[0]):
            where = (f"the dropper at {cell} would pass items into "
                     f"{_box_words(self.view, ahead.cells[0])} at {ahead.cells[0]}, "
                     f"which is not among the machine's cells")
        else:
            where = (f"the dropper at {cell} would pass items into "
                     f"{_box_words(self.view, ahead.cells[0])} at {ahead.cells[0]}")
        self.loose.append(_Loose(cell, (cell,), f"{where}, but {_DROPPER_PASS}",
                                 True))

    def _hopper(self, cell, state: BlockState, settled) -> None:
        """The edges the hopper at ``cell`` carries at rest
        (``HopperBlockEntity.tryMoveItems`` 0-89, which runs only while it
        is enabled): into the container at its facing
        (``getAttachedContainer`` 0-12) and out of the one above it
        (``getSourceContainer`` 0-26)."""
        ahead_cell = _at(cell, _properties(state)["facing"])
        above_cell = _at(cell, "up")
        own, ahead, above = (self.container(cell), self.container(ahead_cell),
                             self.container(above_cell))
        pull = above.cells[0] if isinstance(above, ItemContainer) and above.cells else None
        carries = [each for each in (ahead, above)
                   if not isinstance(each, ItemContainer) or each.kind != "none"]
        if isinstance(own, Unknown) or isinstance(settled, Unknown) or settled is None:
            if not carries:
                return
            why = (own.reason if isinstance(own, Unknown)
                   else f"whether the hopper at {cell} is locked at rest cannot be "
                        f"said: {settled.reason}" if isinstance(settled, Unknown)
                   else f"the hopper at {cell} was not settled")
            starts = (cell,) + ((pull,) if pull is not None else ())
            self.loose.append(_Loose(cell, starts, why))
            return
        if _properties(settled)["enabled"] != "true":
            self.locked[cell] = pull
            return
        if isinstance(ahead, Unknown):
            self.loose.append(_Loose(cell, (cell,), (
                f"where the hopper at {cell} pushes items cannot be said: "
                f"{ahead.reason}")))
        elif ahead.kind == "none":
            self.blind[cell] = ahead_cell
        elif not _routed(ahead):
            self.loose.append(_Loose(cell, (cell,), (
                f"the hopper at {cell} pushes items into {_noun(ahead.block)} at "
                f"{ahead.cells[0]}, whose slots a route here does not follow "
                f"before M3")))
        else:
            self._link(cell, ahead.cells[0])
            if not self.ours(ahead.cells[0]):
                self.escapes.append((cell, ahead.cells[0]))
        if isinstance(above, Unknown):
            self.loose.append(_Loose(cell, (), (
                f"what the hopper at {cell} pulls from above it cannot be said: "
                f"{above.reason}")))
        elif above.kind == "none":
            pass
        elif not _routed(above):
            self.loose.append(_Loose(cell, (above.cells[0],), (
                f"the hopper at {cell} pulls items out of {_noun(above.block)} at "
                f"{above.cells[0]} above it, whose slots a route here does not "
                f"follow before M3")))
        else:
            self._link(above.cells[0], cell)
            if not self.ours(above.cells[0]):
                self.joins.append((cell, above.cells[0]))


def _closure(edges: dict, starts) -> set:
    """Every node ``edges`` lead to, step by step, from any of ``starts``,
    the starts among them."""
    seen = set(starts)
    queue = sorted(seen)
    while queue:
        for each in sorted(edges.get(queue.pop(), ())):
            if each not in seen:
                seen.add(each)
                queue.append(each)
    return seen


def _parents(edges: dict, start) -> dict:
    """``{node: the node before it}`` for every node ``edges`` lead to from
    ``start``, breadth first in cell order, so a path read back through it
    is one of the shortest, and always the same one."""
    parents = {start: None}
    queue = [start]
    for current in queue:
        for each in sorted(edges.get(current, ())):
            if each not in parents:
                parents[each] = current
                queue.append(each)
    return parents


def _path(parents: dict, start, end, source, sink) -> tuple:
    """The containers from ``start`` to ``end`` by ``parents``, each by its
    first cell, the source and the sink as given at its two ends."""
    steps = [end]
    while steps[-1] != start:
        steps.append(parents[steps[-1]])
    steps.reverse()
    if len(steps) == 1:
        return (source,) if source == sink else (source, sink)
    return (source,) + tuple(steps[1:-1]) + (sink,)


def _held_words(view, cell, found) -> str:
    """What a source or a sink holds, with its article, in a message."""
    if isinstance(found, ItemContainer) and found.block is not None:
        return _noun(found.block)
    state = view.state(cell)
    return "nothing" if state is None else _noun(state.name)


def _box_words(view, node) -> str:
    """A container in a message, as ``the`` one, by its first cell."""
    state = view.state(node)
    return "the container" if state is None else _the(state)


class RouteReport:
    """What :func:`item_routes` found: ``routes`` (an :class:`ItemRoute`
    for every source against every sink of every net, by net, then source,
    then sink), ``findings`` (a :class:`Finding` for each fault and each
    thing not judged, sorted by net, cell, kind and reason) and
    ``unjudged`` (an :class:`Unjudged` for every cell the settle the
    hoppers are read by could not say, sorted by cell). It says no more
    than that: :meth:`text` ends saying so."""

    __slots__ = ("routes", "findings", "unjudged", "_nets", "_sources", "_sinks")

    def __init__(self, routes: tuple, findings: tuple, unjudged: tuple,
                 nets: int, sources: int, sinks: int):
        self.routes = routes
        self.findings = findings
        self.unjudged = unjudged
        self._nets = nets
        self._sources = sources
        self._sinks = sinks

    def __eq__(self, other) -> bool:
        if not isinstance(other, RouteReport):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name)
                   for name in self.__slots__)

    def __hash__(self) -> int:
        return hash((self.routes, self.findings, self.unjudged))

    def _kinds(self) -> dict:
        found = dict.fromkeys(("unreached", "escapes", "joins", "stranded",
                               "unjudged"), 0)
        for each in self.findings:
            found[each.kind] += 1
        return found

    def text(self) -> str:
        """The report as lines: every route, what was not reached, what
        escapes and joins the machine, what is stranded, what was not
        judged, and the sentence every static report ends with."""
        lines = [f"{_count(self._nets, 'net', 'nets')}, "
                 f"{_count(self._sources, 'source', 'sources')}, "
                 f"{_count(self._sinks, 'sink', 'sinks')}"]
        for each in self.routes:
            if each.reached is True:
                what = "reached through " + ", ".join(str(cell) for cell in each.path)
            elif each.reached is False:
                what = "not reached"
            else:
                what = f"cannot be said ({each.reached.reason})"
            lines.append(f"  net {each.net}: from {each.source} to {each.sink}: {what}")
        for kind in ("unreached", "escapes", "joins", "stranded"):
            lines += _section(kind, [each for each in self.findings if each.kind == kind])
        lines += _section("not judged", [each for each in self.findings
                                         if each.kind == "unjudged"]
                          + list(self.unjudged))
        lines.append(_D7)
        return "\n".join(lines)

    def __repr__(self) -> str:
        kinds = self._kinds()
        return (f"<RouteReport {_count(self._nets, 'net', 'nets')}, "
                f"{_count(len(self.routes), 'route', 'routes')}, "
                f"{kinds['unreached']} unreached, {kinds['escapes']} escapes, "
                f"{kinds['joins']} joins, {kinds['stranded']} stranded, "
                f"{kinds['unjudged'] + len(self.unjudged)} not judged>")


def _net_findings(routes: _Routes, view, name: str, sources, sinks) -> tuple:
    """The routes and findings of one item net over ``routes``: a route for
    every source against every sink -- not reached where either holds no
    container a route runs through, unknown where either cannot be read --
    and the findings, worked out over the routes between containers a
    route runs through."""
    findings: list = []
    starts: dict = {}
    unread: list = []
    # Each end that cannot be read, by the words naming it, and each that
    # holds no container a route runs through: (role, cell).
    unsaid: dict = {}
    closed: set = set()
    for source in sources:
        found = routes.container(source)
        if isinstance(found, Unknown):
            unread.append(source)
            words = f"what the source at {source} holds cannot be said: {found.reason}"
            unsaid[("source", source)] = Unknown(words, cells=(source,), high=1)
            findings.append(Finding("unjudged", name, source, words))
        elif not _routed(found):
            closed.add(("source", source))
            findings.append(Finding("unreached", name, source, (
                f"the source at {source} holds {_held_words(view, source, found)}, "
                f"and a route here runs through {_ROUTED_WORDS} alone")))
        else:
            starts[source] = found.cells[0]
    ends: dict = {}
    for sink in sinks:
        found = routes.container(sink)
        if isinstance(found, Unknown):
            words = f"what the sink at {sink} holds cannot be said: {found.reason}"
            unsaid[("sink", sink)] = Unknown(words, cells=(sink,), high=1)
            findings.append(Finding("unjudged", name, sink, words))
        elif not _routed(found):
            closed.add(("sink", sink))
            findings.append(Finding("unreached", name, sink, (
                f"the sink at {sink} holds {_held_words(view, sink, found)}, and a "
                f"route here runs through {_ROUTED_WORDS} alone")))
        else:
            ends[sink] = found.cells[0]
    goals = set(ends.values())
    # A dropper that is one of the net's own sinks is where its items end:
    # what it passes on once fired is no part of this net.
    loose = [entry for entry in routes.loose
             if not (entry.dropper and entry.hopper in goals)]
    leads = _closure(routes.backward, goals)
    spread = {source: _parents(routes.forward, start) for source, start in starts.items()}
    reached: set = set()
    for parents in spread.values():
        reached.update(parents)
    made = []
    for source in sorted(starts):
        parents = spread[source]
        leaving = [entry for entry in loose if set(entry.starts) & set(parents)]
        for sink in sorted(ends):
            if ends[sink] in parents:
                made.append(ItemRoute(name, source, sink, True, _path(
                    parents, starts[source], ends[sink], source, sink)))
            elif leaving:
                made.append(ItemRoute(name, source, sink, _merged(
                    [Unknown(entry.words, cells=(entry.hopper,)) for entry in leaving],
                    0, 1), ()))
            else:
                made.append(ItemRoute(name, source, sink, False, ()))
    # Every other pair is listed too: not reached where an end holds no
    # container a route runs through, unknown where an end cannot be read.
    listed = list(made)
    for source in sources:
        for sink in sinks:
            if source in starts and sink in ends:
                continue
            if ("source", source) in closed or ("sink", sink) in closed:
                listed.append(ItemRoute(name, source, sink, False, ()))
            else:
                listed.append(ItemRoute(name, source, sink, _merged(
                    [unsaid[end] for end in (("source", source), ("sink", sink))
                     if end in unsaid], 0, 1), ()))
    from_words = _cells_words(sorted(starts))
    for sink in sorted(ends):
        mine = [each for each in made if each.sink == sink]
        if any(each.reached is True for each in mine):
            continue
        noun = _box_words(view, sink)
        unsure = [each.reached for each in mine if isinstance(each.reached, Unknown)]
        if not sources:
            findings.append(Finding("unjudged", name, sink, (
                f"the net has no source, so whether items reach {noun} at {sink} "
                f"is not judged")))
        elif unsure:
            findings.append(Finding("unjudged", name, sink, (
                f"whether items from {from_words} reach {noun} at {sink} cannot "
                f"be said: {_merged(unsure, 0, 1).reason}")))
        elif not starts:
            what = ("unjudged" if unread else "unreached")
            findings.append(Finding(what, name, sink, (
                f"no source of the net holds a container a route here runs "
                f"from, so no items reach {noun} at {sink}")))
        else:
            why = _stopped(routes, reached)
            if unread:
                findings.append(Finding("unjudged", name, sink, (
                    f"items from {from_words} reach {_cells_words(sorted(reached))} "
                    f"and never {noun} at {sink}: {why}; but what the sources at "
                    f"{_cells_words(unread)} hold cannot be said, and might reach "
                    f"it")))
            else:
                findings.append(Finding("unreached", name, sink, (
                    f"items from {from_words} reach {_cells_words(sorted(reached))} "
                    f"and never {noun} at {sink}: {why}")))
    for hopper, node in routes.escapes:
        if hopper in reached:
            findings.append(Finding("escapes", name, hopper, (
                f"the hopper at {hopper} pushes the net's items into "
                f"{_box_words(view, node)} at {node}, which is not among the "
                f"machine's cells: they leave the machine there")))
    on_net = reached | leads
    for hopper, node in routes.joins:
        if hopper in on_net:
            findings.append(Finding("joins", name, hopper, (
                f"the hopper at {hopper} pulls items out of {_box_words(view, node)} "
                f"at {node} above it, which is not among the machine's cells: what "
                f"it holds joins the net there")))
    # A dropper's pass is named only where it can matter to the net: the
    # dropper is one the net's items reach, and no judged edge carries them
    # on from it to a sink, or a source whose items reach it does not reach
    # every sink by one. Where a judged route already carries them, the pass
    # is one more way out, as a second hopper under a chest is, and is not
    # named; and a net with no sink says so of each source instead.
    short = {made_route.source for made_route in made if made_route.reached is not True}

    def matters(entry) -> bool:
        if not entry.dropper:
            return entry.hopper in on_net or bool(set(entry.starts) & reached)
        if not sinks or entry.hopper not in reached:
            return False
        return entry.hopper not in leads or any(
            entry.hopper in spread[source] for source in short)

    named: set = set()
    for entry in loose:
        if matters(entry) and (entry.hopper, entry.words) not in named:
            named.add((entry.hopper, entry.words))
            findings.append(Finding("unjudged", name, entry.hopper, entry.words))
    if not sinks:
        for source in sorted(starts):
            findings.append(Finding("unjudged", name, source, (
                "the net has no sink, so where its items go is not judged")))
        return listed, findings
    for node in sorted(reached - leads):
        if not routes.ours(node):
            continue
        onward = _closure(routes.forward, (node,))
        if any(not routes.ours(each) for each in onward):
            continue
        if any(set(entry.starts) & onward for entry in loose):
            continue
        findings.append(Finding("stranded", name, node, (
            f"the net's items reach {_box_words(view, node)} at {node} and can go "
            f"on from there neither to a sink nor out of the machine")))
    return listed, findings


def _stopped(routes: _Routes, reached: set) -> str:
    """Why items that reach ``reached`` go no further toward a sink: the
    locked hoppers that would carry them on, else the hoppers among them
    that face no container, else that none takes them on."""
    locked = [hopper for hopper in sorted(routes.locked)
              if hopper in reached or routes.locked[hopper] in reached]
    if locked:
        return "; ".join(f"the hopper at {hopper} would carry items on, but "
                         f"something powers it at rest" for hopper in locked)
    blind = [hopper for hopper in sorted(routes.blind) if hopper in reached]
    if blind:
        return "; ".join(f"the hopper at {hopper} faces {routes.blind[hopper]}, "
                         f"where it finds no container" for hopper in blind)
    return "no hopper takes them on from there"


def item_routes(view: PlanView, cells, nets) -> RouteReport:
    """Where the items of each declared item net go: the static check of a
    net of hoppers at rest. ``nets`` is ``(name, sources, sinks)`` triples
    of world cells, each among ``cells``, each a container a route runs
    through (a hopper, a chest, a barrel, a dispenser or a dropper).

    The circuit among ``cells`` is settled as it stands (:func:`settle`),
    which says each hopper's ``enabled`` at rest. An enabled hopper among
    the cells pushes items into the container it faces and pulls them out
    of the container above it (``HopperBlockEntity.tryMoveItems``, javap,
    26.3, 0-89; :func:`item_container` finds each); a locked one moves
    nothing, though items are still pushed into it. Those are the edges of
    the routes, between containers -- a double chest one of them -- and
    items put into a source reach every container an edge leads to, step
    by step. An edge into or out of a container whose slots take items by
    rules a route does not follow (a furnace, a shulker box, a composter),
    or an :class:`Unknown` one -- an entity standing where the game looks
    for a container entity, a hopper whose lock cannot be said -- is not
    judged.

    Each source against each sink is an :class:`ItemRoute`. The findings,
    each a :class:`Finding`: a sink no source's items reach is
    ``"unreached"``, naming the locked hoppers that would carry them on,
    or else the hoppers that face no container, as is a source or a sink
    holding no container a route runs through; a hopper the net's items
    reach that pushes them into a container none of whose cells is among
    ``cells`` ``"escapes"``; a hopper on the net -- one its items reach, or
    one that leads to a sink -- that pulls items out of such a container
    above it ``"joins"``; a container of the machine the items reach and
    can leave neither toward a sink nor out of the machine
    ``"stranded"``; and every edge not judged that touches the net, a sink
    that only such an edge might reach, and a source or a sink that cannot
    be read ``"unjudged"``, never a fault and never dropped.

    A dropper among the cells makes an edge of its own, never judged: into
    the container it faces, inside the cells or out of them, or into the
    open where it faces none, since a dropper passes an item on only when
    it is fired, and what fires it is not followed. So a sink only a
    dropper might lead to is ``"unjudged"``, and the dropper is never
    ``"stranded"``. The pass is named only where it can matter: at a
    dropper the net's items reach, where no judged edge carries them on
    from it to a sink, or where a source whose items reach it falls short
    of a sink. A dropper that is a sink of the net is where its items end,
    and its pass is no part of that net; one a judged route already
    carries on from, toward every sink, is one more way out, as a second
    hopper under a chest is, and is not named. A dispenser makes no edge.

    What a hopper moves, and when, is not followed: counts, order and
    timing are not read, so a full container still takes items here.
    ``NBTError`` for a source or a sink outside ``cells``, and for nets
    that are not ``(name, sources, sinks)`` triples."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    declared = _nets_of(nets)
    for name, sources, sinks in declared:
        for cell in sources + sinks:
            if cell not in inside:
                raise NBTError(f"net {name}: {cell} is not among the cells")
    rest = settle(view, asked)
    routes = _Routes(view, asked, inside, rest)
    made: list = []
    findings: list = []
    for name, sources, sinks in declared:
        found_routes, found = _net_findings(routes, view, name, sources, sinks)
        made += found_routes
        findings += found
    findings.sort(key=lambda each: (each.net, each.cell, each.kind, each.reason))
    made.sort(key=lambda each: (each.net, each.source, each.sink))
    return RouteReport(tuple(made), tuple(findings), rest.unjudged, len(declared),
                       sum(len(sources) for _name, sources, _sinks in declared),
                       sum(len(sinks) for _name, _sources, sinks in declared))


def unreached_items(view: PlanView, nets, *, cells) -> list:
    """The declared item nets' faults, and what could not be judged: the
    writer's form of :func:`item_routes`, its findings, sorted by net,
    cell, kind and reason. ``"unreached"``, ``"escapes"``, ``"joins"`` and
    ``"stranded"`` are faults; ``"unjudged"`` is not, and names what was
    not judged rather than dropping it. ``NBTError`` for a source or a
    sink outside ``cells``, and for malformed nets."""
    _refuse_experimental(view)
    return sorted(item_routes(view, cells, nets).findings,
                  key=lambda each: (each.net, each.cell, each.kind, each.reason))
