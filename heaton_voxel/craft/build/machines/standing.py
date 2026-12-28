"""How a machine stands: the properties play may move, the signal check, and
``verify``.

A machine is written at rest -- no block of it changes without a stimulus
-- and then played: a lever is pulled, the dust powers up, a lamp lights.
So a cell a rule laid is the cell it laid -- by
:func:`~heaton_voxel.craft.build._common._same_standing` -- apart
from the properties a block update derives, a door's ``open`` and
``powered``, and the properties the game changes while the machine runs,
which :func:`played` names: every property a vendored harness trace saw
the game change (``proven.PLAYED``, read when called) and the few named
choices of :data:`_PLAY_CHOICES`, each a property the game changes in play
that no vendored trace has observed yet, and each failing as stale once
one does.

**The signal check** (:func:`signal_check`) is the writer's check 12, run
again by ``finish()`` over every machine a session wrote, in three parts:

1. **the surroundings rule** -- until the signal model is whole (phase 4),
   what passes between a machine and the world is not judged, so a
   machine stands two blocks clear of every signal source and reader it
   does not own, by the generated facts; an observer of the machine
   watches a cell of the machine; and what its play does reaches nothing
   that would answer it:

   * no piston, sticky piston, dispenser or dropper -- which answer power
     at the cell above them as well as their own (``PistonBaseBlock.
     getNeighborSignal``, ``DispenserBlock.neighborChanged``) -- stands
     within two blocks of a world conductor beside one of the machine's
     signal sources, which may carry that part's strong power to it;
   * no ice within ``e - MELT_ICE`` blocks, no frosted ice within ``e -
     MELT_ICE + 4``, and no snow layer within ``e - MELT_SNOW``, of a
     part that lights to block light ``e`` (a lamp's 15): a lamp a lever
     holds lit counts as dark to every other pass of the Builder
     (``light.durable_emission``), and an ice lid over a cave lets the
     cave flood once it melts. Frosted ice melts at less light the older
     it is, down to 8 at its last age, and one that melts ages the frosted
     ice beside it, melting one already at its last age
     (``FrostedIceBlock.tick``): four blocks further in all;
   * nothing standing within two blocks of a part that changes in play
     runs anywhere ``spill=`` does not name -- water, by the water
     model (``survey.contained``), and lava beside a cell it can run
     into, or with water above or beside it, which turns it to obsidian
     or cobblestone at the first update
     (``LiquidBlock.shouldSpreadLiquid``) -- and no block within one of
     one is a block the game would not keep: what ``survey.unsupported``
     faults, and every other block by its generated footing
     (``block_facts.footing``), a footing no rule here reads being a
     fault as much as one nothing holds. A state play changes sends
     updates, and water or lava a script wrote, or sand left over a hole,
     stands only until an update reaches it. Every cell a declared stroke
     touches changes in play, and with each stroke out, a block of the
     world's that stands on what the stroke moves away -- a torch on the
     side of the block a piston pushes on -- is a fault too;
   * no sculk sensor hears a control a player uses -- a lever, a button
     or a pressure plate, each of which sends a vibration when it is used
     -- or a piston of the machine, which sends one from its base as it
     moves, from within its hearing, 8 blocks, or 16 for a calibrated
     one: it answers with a signal of its own, past the two blocks the
     skin reaches;

   * what the machine's items reach: no container the machine does not
     own -- a block whose block entity has slots, or a composter -- stands
     in a cell a machine hopper takes items from (the cell above it) or
     one a machine hopper, dropper or dispenser puts items into (the cell
     it faces), and no entity it does not own stands within a block of
     either, or of the cell under a machine container, where a hopper
     minecart would take items out of it -- but an item lying over a
     block hopper under a full block, which that hopper never takes up;
     and no machine comparator reads a world block by what it holds, nor
     a world item frame (the cell behind it, and through a conductor the
     one behind that). An entity reaches a cell's box only from within a
     block of it, so no cart or item the game would find there is missed:
     a container entity is found whatever block stands in the cell. What
     stands where an ``item_in`` port's face looks, or an ``item_out``
     port's, is the world the port meets: named, never a fault;

   a chunk within reach that is not generated, or not finished, is a
   fault too -- what will stand there is not known -- and so is a block
   id the game does not have within two blocks of the machine, which a
   modded world may load as something else;
2. **rest** -- every cell of the families the model knows (dust, a
   repeater, a torch, a lamp, a lever, a comparator, a hopper, a dropper,
   a dispenser, a piston) and the containers it judges at rest (a chest,
   a barrel, a furnace, a smoker, a blast furnace) as its next update
   leaves it (:func:`~heaton_voxel.craft.redstone.rest_state`), each block
   entity as the plan stores it; and a piston of the machine's held back
   at rest -- powered, and jammed by what stands before it -- is a fault,
   since it extends at its next update once what holds it has gone and no
   rule declares one;
3. **the declared nets** -- each sink of each signal net reached from its
   levers (:func:`~heaton_voxel.craft.redstone.unreached`) -- a piston
   sink beside another piston of the machine's, or one a redstone torch or
   a comparator of it may pulse, named as not judged, since the model's
   settle reads a cell a carried block reaches as laid wherever another
   cell reads it, and counts no delay, so a pulse of unequal paths goes
   unseen -- and each sink
   of each items net reached by the hoppers' routes from its sources, with
   none of its items let out of the machine or taken into it, nor left
   where no route goes on (:func:`~heaton_voxel.craft.redstone.
   unreached_items`).

Whatever it could not judge -- a part outside the families, a sink it
cannot read, a net's least strength, a circuit with something to drive
that declares no net -- it names, and never as a fault: what an unjudged
entry costs is the caller's to say, which is a fault unless the game has
run the layout. A circuit with nothing to drive a net -- no signal source
and no ``power_in`` port -- is not named for declaring none.

**The motion check** (:func:`motion_check`) is the writer's check 13:
each piston of the machine, from the rule's rest, its extension and its
return replayed by the motion model (``motion.replay``, ``motion.check``),
held to the stroke its rule declares -- what it pushes, where it leaves it
and whether it brings it back -- and a piston that declares none named as
not judged. :func:`stroke_poses` says how each declared stroke stands:
at rest, out, moving or neither. A flying machine's engine is judged by
its flights instead (``motion.flight``), each chain from rest, and
:func:`flight_poses` says which whole pose the engine stands in: at rest,
a number of cycles along a flight, moving or in none.

:func:`verify` is ``Circuit.verify``'s body: every reason a placed
circuit does not stand as its rule says, as complaints -- each stroke by
its pose, a flying machine by its engine's whole pose, each of its
entities standing in its cell, one of its id and an item frame facing its
way, and with ``at_rest=True`` each block entity's contents and each
entity's among them, read as this library reads a stored block entity at
its chunk's DataVersion and a stored entity at its entity chunk's, and
every entity in its claim that its rule does not hold. Two ways a machine
stands away from its rest are at rest but for what its work spends, each
one line with ``at_rest=True``: a container cart on its track holding
fewer of what its rule loads and nothing else, ``delivered: the cart at
<cell> holds <n> of the <m> its rule loads``, what the sinks of the item
net it delivers into hold then play (:func:`_delivery_sinks`); and an
engine home again at the last pose of its chain, the rest less the charge
its flight spent, ``spent: <cell> is empty, where its rule hangs its
charge`` (:func:`_spent_rest`). The writer's own check of what it wrote
reads its entities through the same helpers (:func:`_beings`,
:func:`_occupants_said`).

**A machine that catches monsters** (``Circuit.catches``), and no other, is
found at work: a monster standing in a catch -- or one of the kinds its
``quarry`` names, a golem or a piglin -- and what a worked farm leaves
about it are the machine's own, no stranger's, to the surroundings rule, to
``verify`` and to the writer alike (:func:`_at_work`). And a machine that
needs a spawner (``Circuit.spawners``) is held to one standing there of a
kind it names (:func:`_spawner_faults`).

Nothing here writes, and nothing imports ``circuit.py``: a circuit is read
by what it answers, so the circuit module can import this one.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from ....blocks import (AIR_BLOCKS, LEGACY_ENTITY_STORAGE_DATA_VERSION,
                        BlockState)
from ....nbt import NBTError, TagCompound, TagIntArray
from ....snbt import to_snbt
from ... import item_registry
from ... import motion as _motion
from ..._plan import PlanView, loads_as, read_overlay
from ...block_facts import (analog_of, block_entity_of, classes_of, facts,
                            family_of, footing, holds_fluid, holds_water,
                            mechanics)
from ...contents import FACINGS, Contents, Occupant, noun
from ...errors import Refused
from ...light import MELT_ICE, MELT_SNOW
from ...redstone import (FAMILIES, OPPOSITE, SIDES, STEP, Finding, Jammed,
                         considered, rest_state, unreached, unreached_items)
from ...survey import _fragile, contained, unsupported
from .._common import (_empty, _same_crown, _same_standing, _spill,
                       _state_matches)
from . import proven
from .ecology import LEAVINGS, MONSTERS, spawner_at
from .parts import _BITTEN, _planted, _turf_rests

__all__ = ["MotionCheck", "SignalCheck", "flight_poses", "motion_check",
           "played", "signal_check", "stroke_poses", "verify"]

#: (block id, property) -> why: properties the game changes in play that
#: no vendored scenario has changed yet. A test fails an entry once
#: proven.PLAYED lists it (stale), and fails one naming a property its
#: block does not have. A hopper's ``enabled`` and a dropper's
#: ``triggered`` stood here until the vendored traces of the part rigs
#: showed the game changing each after its wake, and proven.PLAYED holds
#: them now. A piston's and a sticky piston's ``extended``
#: (``PistonBaseBlock.triggerEvent``) stood here until the game's runs of
#: the motion rigs and the retractable bridge, vendored on 2026-11-29,
#: showed the game changing each, and proven.PLAYED holds them now. Five
#: more stood here until the game's runs of the core set's first group,
#: vendored on 2026-11-30, showed each after its wake: an observer's
#: ``powered`` (ObserverTap's ``pulse``, family ``sensors``), a daylight
#: detector's ``power`` (NightLights' ``midnight`` and ``night``, family
#: ``lights``, and DaylightClock's ``dusk`` and ``dawn``), a torch's and
#: a wall torch's ``lit`` (SwitchedLights' ``on_off``), and a comparator's
#: ``powered`` (HopperClock's ``run``, family ``clocks``); proven.PLAYED
#: holds them now. A dispenser's ``triggered`` stood here until the game's
#: runs of the eighth group, vendored on 2026-12-11, showed it after its
#: wake (FireworkShow, family ``shows``, every dispenser triggered as the
#: show fires); proven.PLAYED holds it now. A repeater's ``locked``, a
#: furnace's, smoker's and blast furnace's ``lit`` and a barrel's ``open``
#: stand: no vendored trace sees those cells change after its wake.
_PLAY_CHOICES = {
    ("minecraft:repeater", "locked"):
        "a repeater locks while a diode powers its side "
        "(RepeaterBlock.updateShape, isLocked)",
    ("minecraft:furnace", "lit"):
        "a furnace is lit while it burns fuel "
        "(AbstractFurnaceBlockEntity.serverTick)",
    ("minecraft:smoker", "lit"):
        "a smoker is lit while it burns fuel "
        "(AbstractFurnaceBlockEntity.serverTick)",
    ("minecraft:blast_furnace", "lit"):
        "a blast furnace is lit while it burns fuel "
        "(AbstractFurnaceBlockEntity.serverTick)",
    ("minecraft:barrel", "open"):
        "a barrel is open while a player has it open "
        "(BarrelBlockEntity.updateBlockState, from its "
        "ContainerOpenersCounter)",
}


def played(name: str) -> frozenset:
    """The properties of block ``name`` the game changes while a machine
    runs: every one a vendored harness trace saw change (proven.PLAYED)
    and the named choices. Empty for a block none of either names.

    ``proven.PLAYED`` is read now, never bound at import, so a test may
    patch it. A name with no namespace is the game's (``lever`` is
    ``minecraft:lever``); a name that is no text is an ``NBTError``."""
    if not isinstance(name, str) or not name:
        raise NBTError(f"played() takes a block's id, such as "
                       f"'minecraft:lever', not {name!r}")
    block = name if ":" in name else f"minecraft:{name}"
    found = frozenset(proven.PLAYED.get(block, ()))
    return found | frozenset(prop for chosen, prop in _PLAY_CHOICES
                             if chosen == block)


class SignalCheck(NamedTuple):
    """What :func:`signal_check` found."""

    #: The surroundings rule's faults, as strings, then the model's: a
    #: ``RestFault`` for each machine cell its next update would change, a
    #: ``_JammedFault`` for each piston of the machine's held back at rest,
    #: and a ``Finding`` for each declared sink no lever reaches. Only the
    #: surroundings rule's are strings. Never an entry it could not judge.
    faults: tuple
    #: ``"<cell or aspect>: <why>"`` for everything it read and could not
    #: judge.
    unjudged: tuple
    #: The names of what it judged, for a report to say.
    judged: tuple


# --------------------------------------------------------------------------
# Cells, in words and in steps
# --------------------------------------------------------------------------

def _yzx(cell) -> tuple:
    return (cell[1], cell[2], cell[0])


def _plus(cell, step) -> tuple:
    return (cell[0] + step[0], cell[1] + step[1], cell[2] + step[2])


def _apart(a, b) -> int:
    """The taxicab distance between two cells."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def _ball(radius: int) -> tuple:
    """Every step of taxicab length 1 to ``radius``, the nearest first,
    then in ``(y, z, x)`` order."""
    span = range(-radius, radius + 1)
    steps = [(dx, dy, dz) for dx in span for dy in span for dz in span
             if 1 <= abs(dx) + abs(dy) + abs(dz) <= radius]
    return tuple(sorted(steps, key=lambda s: (abs(s[0]) + abs(s[1])
                                              + abs(s[2]), _yzx(s))))


#: The 24 steps to a cell within two blocks: six at one, eighteen at two.
_NEAR = _ball(2)

#: How much further than plain ice frosted ice melts by a part's light.
#: It melts over block light 10 less its age (``FrostedIceBlock.tick``:
#: brightness over 11 less its age and its dampening of 1), so at 8 at
#: its last age, 3, three blocks further from a lamp than ice; and one
#: that melts ages every frosted ice beside it, melting one already at
#: its last age (``slightlyMelt``), one block further still -- but no
#: further, since a frosted ice melted that way passes nothing on, and
#: none past it is lit to 8 (javap 26.3).
_FROST_REACH = 4

#: What a part's light melts, by the class of the block it reaches --
#: frosted ice first, whose classes hold plain ice's too -- each with the
#: light level that melts it (``light.MELT_ICE``, ``light.MELT_SNOW``)
#: and how much further than ``e - level`` from a part lit to ``e`` it
#: reaches.
_MELTS = (("FrostedIceBlock", MELT_ICE, _FROST_REACH),
          ("IceBlock", MELT_ICE, 0),
          ("SnowLayerBlock", MELT_SNOW, 0))

#: The classes of the parts that send a vibration when a player uses them
#: (``GameEvent.BLOCK_ACTIVATE`` and ``BLOCK_DEACTIVATE``, to
#: ``Level.gameEvent``): a lever thrown (``LeverBlock``), a button pressed,
#: and again when it lets go on its own tick (``ButtonBlock``), and a
#: pressure plate pressed and left (``BasePressurePlateBlock.
#: checkPressed``), javap 26.3. Dust, a repeater, a torch, a lamp and an
#: observer send none. A piston sends the same two from its base as it
#: extends and as it retracts (``PistonBaseBlock.triggerEvent``, javap
#: 26.3), which a sensor hears as it hears a lever: not a control a player
#: uses, so a fault says it is heard when it moves (:data:`_MOVES`).
_HEARD = ("LeverBlock", "ButtonBlock", "BasePressurePlateBlock",
          "PistonBaseBlock")

#: The class of the heard parts whose vibration is a stroke, not a use.
_MOVES = "PistonBaseBlock"

#: How far a sculk sensor hears a vibration, by its class -- the calibrated
#: one first, whose classes hold the plain one's too: its block entity's
#: ``getListenerRadius`` (``SculkSensorBlockEntity$VibrationUser`` 8,
#: ``CalibratedSculkSensorBlockEntity$VibrationUser`` 16, javap 26.3),
#: measured block to block as ``EuclideanGameEventListenerRegistry`` does:
#: heard where ``BlockPos.distSqr`` is no more than the radius squared.
_HEARS = (("CalibratedSculkSensorBlock", 16), ("SculkSensorBlock", 8))

#: The farthest any sculk sensor hears: how far round a control a chunk
#: must be there to read.
_HEARING = max(radius for _, radius in _HEARS)

#: What a footing kind asks of the neighbor on the side it names, as a
#: fault says it -- each a test of the face that neighbor shows the block,
#: as ``block_facts.FOOTING_KINDS`` defines it.
_KIND_WORDS = {
    "full": "a sturdy face",
    "center": "a face sturdy at its middle",
    "center_stable": "a stable face sturdy at its middle",
    "rigid": "a rigid top",
    "rigid_or_center": "a top rigid or sturdy at its middle",
    "solid": "a solid block",
    "any": "a block",
    "dust": "a block dust stands on",
}

#: Where a footing's side is, from the block it holds up.
_SIDE_WORDS = {"down": "under it", "up": "over it", "north": "north of it",
               "south": "south of it", "west": "west of it",
               "east": "east of it"}

#: The classes clause 5 reads a machine part by, its own block's: a hopper
#: takes items out of the cell above it and puts them into the one it faces
#: (``HopperBlockEntity.suckInItems``, at ``BlockPos.containing`` of its
#: level position and one up, and ``ejectItems``); a dropper or a dispenser
#: puts them into the one it faces (``DispenserBlock.dispenseFrom``; a
#: dropper's own chain holds ``DispenserBlock``); and a comparator reads the
#: cell behind it, and through a conductor the one behind that
#: (``ComparatorBlock.getInputSignal``), javap 26.3.
_TAKES = "HopperBlock"
_FIRES = "DispenserBlock"
_READS = "ComparatorBlock"

#: The one block that is a container with no block entity: a hopper takes
#: items out of a composter and puts them into it
#: (``HopperBlockEntity.getBlockContainer`` asks for a
#: ``WorldlyContainerHolder`` before a block entity, javap 26.3, as
#: ``redstone.item_container`` reads it).
_WORLDLY = ("ComposterBlock",)

#: The entity that takes items out of the container over its cell, as a
#: hopper does: ``MinecartHopper`` is a ``Hopper`` whose level position is
#: its own, half a block up (``getLevelY``), so it takes from the cell
#: ``suckInItems`` finds there (javap 26.3). Its id is the one the contents
#: values write, read off the value, since an entity's id is spelled only
#: where the item scan allows it.
_HOPPER_CART = Occupant.minecart("hopper").kind

#: The entities a comparator reads behind a conductor
#: (``ComparatorBlock.getItemFrame``, the frames in that cell's box facing
#: the comparator's own way, javap 26.3): an item frame and a glow item
#: frame, their ids read off the values the same way.
_FRAMES = tuple(Occupant.item_frame(on="down", glow=glow).kind
                for glow in (False, True))

#: A painting's id, read off the value the same way: what hangs by a
#: ``facing`` of its own (``Direction.LEGACY_ID_CODEC_2D``: south 0, west
#: 1, north 2, east 3; ``Painting.addAdditionalSaveData``, javap 26.3)
#: where a frame hangs by its ``Facing``.
_PAINTING = Occupant.painting("kebab", on="north").kind

#: The ways a painting faces by its stored ``facing`` byte.
_FACING_2D = ("south", "west", "north", "east")

#: The entity a hopper takes up lying over it: an item lying in the world
#: (``ItemEntity``, which ``HopperBlockEntity.getItemsAtAndAbove`` asks the
#: level for, javap 26.3) -- the only entity a full block over a block
#: hopper hides from it (:func:`_blocks_pickup`). Its id is the generated
#: entity registry's whose path is ``item``, read off the registry, since an
#: entity's id is spelled only where the item scan allows it; a registry
#: holding none leaves this empty, and every entity a fault.
_LYING = frozenset(name for name in item_registry.ids("entity")
                   if name.partition(":")[2] == "item")

#: The port kinds whose face meets the world's items, and what each says
#: of the world it meets.
_ITEM_PORTS = ("item_in", "item_out")


def _hearing(name: str) -> int | None:
    """How far the block ``name`` hears a vibration, if it is a sculk
    sensor (:data:`_HEARS`), else None."""
    classes = classes_of(name)
    for kind, radius in _HEARS:
        if kind in classes:
            return radius
    return None


def _distance2(a, b) -> int:
    """The square of the distance between two cells, as ``BlockPos.
    distSqr`` measures it."""
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2


def _held(neighbor, side: str, kind: str):
    """Whether ``neighbor`` -- the block on a footing's ``side``, as the
    game loads it -- holds the block up by ``kind``, asked of the face it
    shows the block, as ``block_facts.FOOTING_KINDS`` defines each kind;
    or None for a kind no table here answers -- a tag, ``center_stable``,
    which also asks a tag, and a top's kind asked of another face."""
    face = OPPOSITE[side]
    if kind == "full":
        return facts(neighbor.name, neighbor.properties).holds(face)
    if kind == "center":
        return facts(neighbor.name, neighbor.properties).holds(face,
                                                               center=True)
    if kind == "solid":
        return facts(neighbor.name, neighbor.properties).solid
    if kind == "any":
        return not _empty(neighbor)
    if face != "up":
        return None
    found = mechanics(neighbor.name, neighbor.properties)
    if kind == "rigid":
        return found.rigid
    if kind == "dust":
        return bool(found.dust & 1)
    if kind == "rigid_or_center":
        return found.rigid or facts(neighbor.name, neighbor.properties
                                    ).holds("up", center=True)
    return None


def _need(side: str, kind: str) -> str:
    """One side of a footing, as a fault says what it needs there."""
    words = (f"a block tagged {kind[1:]}" if kind.startswith("#")
             else _KIND_WORDS.get(kind, kind))
    return f"{words} {_SIDE_WORDS[side]}"


def _lava_enters(state) -> bool:
    """Whether lava reaches into the cell holding ``state`` as the game
    loads it: a cell any fluid may enter (``Facts.enters``) but a
    container, which takes water alone, and but a lava source, which
    lava meets as itself."""
    if (holds_fluid(state.name, state.properties)
            and not holds_water(state.name, state.properties)
            and state.properties.get("level", "0") == "0"):
        return False
    found = facts(state.name, state.properties)
    return found.enters and not found.container


#: Plain air, as a cell a pose leaves empty reads.
_AIR = BlockState("minecraft:air")


def _blocks(n: int) -> str:
    return f"{n} block" if n == 1 else f"{n} blocks"


def _noun(name: str) -> str:
    """A block in a message, without its namespace: ``lever``, ``dust``."""
    bare = name.split(":", 1)[-1]
    return "dust" if bare == "redstone_wire" else bare.replace("_", " ")


def _nearest(cell, cells) -> tuple:
    """``(machine cell, distance)``: the cell of ``cells`` nearest ``cell``,
    the first in sorted order on a tie."""
    best = min(cells, key=lambda c: (_apart(cell, c), c))
    return best, _apart(cell, best)


def _what_runs(leak) -> str:
    """Where a :class:`~heaton_voxel.craft.survey.Leak`'s water goes, as
    the end of a sentence about the water."""
    if leak.kind == "falls":
        return f"falls into {leak.cell}"
    if leak.kind == "waterlogs":
        return f"waterlogs the {leak.block} at {leak.cell}"
    if leak.kind == "lava":
        return f"meets the lava at {leak.cell}"
    if leak.kind == "ungenerated":
        return (f"runs on to {leak.cell}, in a chunk not there to read: "
                f"{leak.reason}")
    return f"spreads into {leak.cell}"


# --------------------------------------------------------------------------
# The world round a machine
# --------------------------------------------------------------------------

class _Round:
    """The world round one machine, read through one view: each chunk's
    state once, and the faults of the chunks not there to judge."""

    __slots__ = ("view", "save", "dim", "dimension", "laid", "chunks")

    def __init__(self, view, save, dimension, laid):
        self.view = view
        self.save = save
        self.dimension = dimension
        self.dim = save.dimension(dimension)
        #: The overlay as given, before the game's reading of it.
        self.laid = laid
        #: chunk -> None where it reads, else why what stands there is not
        #: known.
        self.chunks: dict = {}

    def known(self, cell) -> bool:
        """Whether ``cell``'s chunk is generated and finished: a chunk that
        is not is remembered, and said once as a fault. A chunk that cannot
        be read raises its ``NBTError``: that is corruption, not absence."""
        chunk = (cell[0] >> 4, cell[2] >> 4)
        if chunk not in self.chunks:
            accessor = self.dim.blocks(*chunk)
            if accessor is None:
                why = "is not generated"
            elif not accessor.finished:
                status = accessor.status
                why = (f"is at {status}, not finished terrain"
                       if status is not None else
                       "records no generation stage, so it is not finished "
                       "terrain")
            else:
                why = None
            self.chunks[chunk] = why
        return self.chunks[chunk] is None

    def state(self, cell):
        """The block at ``cell`` with the plan laid, as the game loads it,
        in a chunk :meth:`known` has passed. A section that cannot be read
        raises, as corruption does."""
        found = self.view.state(cell)
        if found is None:
            raise NBTError(self.view.why(cell) or f"{cell} could not be read")
        return found

    def stranger(self, cell):
        """The block stored at ``cell`` where the game loads it as air but
        it names none of the game's airs -- an id the game does not have --
        or None."""
        stored = self.laid.get(cell)
        if stored is None:
            stored = self.save.get_block(*cell, dimension=self.dimension)
        if stored is None:
            return None
        name = stored.name
        if ":" not in name:
            name = f"minecraft:{name}"
        return None if name in AIR_BLOCKS else stored

    def find(self, chunks, y0: int, y1: int, wanted) -> list:
        """Every cell from ``y0`` to ``y1`` in ``chunks``, each one
        :meth:`known` has passed, whose block ``wanted(state)`` accepts as
        the game loads it with the plan laid, sorted by ``(y, z, x)``: the
        stored palettes read first, so a section holding nothing wanted is
        never unpacked, and the plan's own cells besides."""
        hits: set = set()
        for chunk_x, chunk_z in chunks:
            accessor = self.dim.blocks(chunk_x, chunk_z)
            for section_y in range(y0 >> 4, (y1 >> 4) + 1):
                section = accessor.sections.get(section_y)
                container = section.blocks if section is not None else None
                if container is None:
                    continue
                slots = {slot for slot, state in enumerate(container.palette)
                         if wanted(loads_as(state))}
                if not slots:
                    continue
                for index, slot in enumerate(container.indices()):
                    y = section_y * 16 + (index >> 8)
                    if slot in slots and y0 <= y <= y1:
                        hits.add((chunk_x * 16 + (index & 15), y,
                                  chunk_z * 16 + ((index >> 4) & 15)))
        hits.update(cell for cell in self.laid
                    if (cell[0] >> 4, cell[2] >> 4) in chunks
                    and y0 <= cell[1] <= y1)
        return sorted((cell for cell in hits if wanted(self.state(cell))),
                      key=_yzx)

    def chunk_faults(self) -> list:
        return [f"chunk {chunk} {why}: what stands there, within reach of the "
                f"machine, is not known"
                for chunk, why in sorted(self.chunks.items())
                if why is not None]


def _surroundings(placed, planned: dict, claim, round_: _Round, spill,
                  meets: dict) -> tuple:
    """The surroundings rule over the placed circuit ``placed``, whose
    blocks are ``planned`` (``{world cell: state}``) and whose claim is
    ``claim``: ``(faults, named)``, its faults as strings and what it
    names and does not judge -- ``{cell: words}``, the world an item port
    meets (``meets``, :func:`_ports_met`)."""
    faults: list = []
    flagged: set = set()
    cells = sorted(planned)
    held = set(planned)

    # The skin: every cell within two blocks of a machine block that the
    # machine does not claim holds no signal source or reader of its own.
    skin = sorted({_plus(c, step) for c in cells for step in _NEAR} - claim,
                  key=_yzx)
    for cell in skin:
        if not round_.known(cell):
            continue
        found = round_.state(cell)
        if _empty(found):
            stored = round_.stranger(cell)
            if stored is not None:
                faults.append(f"{stored} at {cell} is an id the game does not "
                              f"have, within two blocks of the machine: what "
                              f"it does beside the machine is not known")
                flagged.add(cell)
            continue
        if (mechanics(found.name, found.properties).source
                or family_of(found.name) is not None):
            near, apart = _nearest(cell, [_plus(cell, step) for step in _NEAR
                                          if _plus(cell, step) in held])
            faults.append(f"{found} at {cell}, a signal source or reader the "
                          f"machine does not own, {_blocks(apart)} from its "
                          f"{_noun(planned[near].name)} at {near}")
            flagged.add(cell)

    # An observer of the machine watches a cell of the machine.
    for cell in cells:
        state = planned[cell]
        if "ObserverBlock" in classes_of(state.name):
            facing = state.canonical().properties.get("facing", "north")
            watched = _plus(cell, STEP[facing])
            if watched not in claim:
                faults.append(f"the observer at {cell} watches {watched}, a "
                              f"cell the machine does not own: whatever "
                              f"changes there sets it off")

    # 1. A world conductor beside one of its signal sources may carry that
    # part's strong power to a piston, a dispenser or a dropper within two
    # blocks of it, which answer power at the cell above them.
    fed: dict = {}
    for cell in cells:
        state = planned[cell]
        if not mechanics(state.name, state.properties).source:
            continue
        for side in SIDES:
            conductor = _plus(cell, STEP[side])
            if conductor in claim or conductor in fed \
                    or not round_.known(conductor):
                continue
            found = round_.state(conductor)
            if facts(found.name, found.properties).conductor:
                fed[conductor] = cell
    for conductor in sorted(fed, key=_yzx):
        part = fed[conductor]
        reach = sorted([conductor]
                       + [_plus(conductor, step) for step in _NEAR],
                       key=_yzx)
        for cell in reach:
            if cell in claim or cell in flagged or not round_.known(cell):
                continue
            found = round_.state(cell)
            classes = classes_of(found.name)
            if "PistonBaseBlock" in classes or "DispenserBlock" in classes:
                faults.append(f"{found} at {cell} answers power at the cell "
                              f"above it, and {conductor} beside the "
                              f"machine's {_noun(planned[part].name)} at "
                              f"{part} may carry that part's strong power "
                              f"there")
                flagged.add(cell)

    # 2. The light a part gives once it is lit melts ice, frosted ice and
    # snow near it.
    for cell in cells:
        state = planned[cell].canonical()
        if "lit" not in state.properties:
            continue
        emission = facts(state.name, {**state.properties,
                                      "lit": "true"}).emission
        reaches = {kind: emission - int(level) + further
                   for kind, level, further in _MELTS}
        radius = max(reaches.values())
        if radius < 1:
            continue
        for step in _ball(radius):
            near = _plus(cell, step)
            if near in claim or not round_.known(near):
                continue
            found = round_.state(near)
            classes = classes_of(found.name)
            kind = next((kind for kind, _, _ in _MELTS if kind in classes),
                        None)
            apart = _apart(cell, near)
            if kind is None or apart > reaches[kind]:
                continue
            why = ("; frosted ice melts at less light the older it is, and "
                   "one that melts ages the frosted ice beside it"
                   if kind == "FrostedIceBlock" else "")
            faults.append(f"{found} at {near} melts once the "
                          f"{_noun(state.name)} at {cell} is lit: block "
                          f"light {emission - apart} there, "
                          f"{_blocks(apart)} off{why}")

    # 3. A part that changes in play updates what stands beside it: water
    # or lava standing within two blocks runs, and a block the game would
    # not keep within one goes. Every cell a declared stroke touches
    # changes in play: its base, its arm's cell, each block it moves and
    # the cell each lands in.
    strokes = placed.world_strokes()
    moving = sorted({cell for cell in cells if considered(planned[cell])}
                    | {cell for stroke in strokes
                       for cell in placed.world_stroke_cells(stroke.name)})
    if moving:
        laid = {}
        for cell in sorted(claim):
            if round_.known(cell):
                laid[cell] = round_.state(cell)
        try:
            standing = contained(round_.save, laid, spill=spill,
                                 dimension=round_.dimension).standing
        except Refused as refused:
            faults.append(f"the water round the machine cannot be followed: "
                          f"{refused}")
            standing = []
        for leak in standing:
            if leak.cell in spill:
                continue
            near, apart = _nearest(leak.source, moving)
            if apart <= 2:
                faults.append(f"an update from {near} in play reaches the "
                              f"water at {leak.source}, which then "
                              f"{_what_runs(leak)}")
        faults += _lava(moving, claim, round_, spill)
        faults += _unkept(moving, claim, round_, laid)
        for stroke in strokes:
            faults += _unkept_out(placed, stroke.name, claim, round_, laid)

    # 4. A control a player uses sends a vibration, and a sculk sensor that
    # hears it answers with a signal of its own.
    faults += _heard(cells, planned, claim, round_, flagged)

    # 5. What the machine's items reach.
    reached, named = _items_reach(placed, planned, round_, meets)
    faults += reached
    return round_.chunk_faults() + faults, named


def _lava(moving, claim, round_: _Round, spill) -> list:
    """Clause 3's lava: every lava cell within two blocks of a cell that
    changes in play -- ``moving`` -- and outside the machine's ``claim``,
    beside a cell it would run into at the first update that reaches it
    (``LiquidBlock.neighborChanged`` schedules lava's tick as it does
    water's, javap 26.3): one below or beside it that lava enters
    (:func:`_lava_enters`), the dust of the machine itself among them, and
    not in ``spill``; or water above or beside it, which turns it to
    obsidian or cobblestone there and then
    (``LiquidBlock.shouldSpreadLiquid``). A fault each, as strings."""
    faults: list = []
    for cell in sorted({_plus(c, step) for c in moving for step in _NEAR}
                       - claim, key=_yzx):
        if not round_.known(cell):
            continue
        found = round_.state(cell)
        if (not holds_fluid(found.name, found.properties)
                or holds_water(found.name, found.properties)):
            continue
        near, _ = _nearest(cell, moving)
        for side in SIDES:
            beside = _plus(cell, STEP[side])
            if beside in spill or not round_.known(beside):
                continue
            other = round_.state(beside)
            if side != "down" and holds_water(other.name, other.properties):
                then = f"meets the water at {beside}"
            elif side != "up" and _lava_enters(other):
                verb = "falls into" if side == "down" else "spreads into"
                then = f"{verb} {beside}"
            else:
                continue
            faults.append(f"an update from {near} in play reaches the lava "
                          f"at {cell}, which then {then}")
    return faults


def _unkept(moving, claim, round_: _Round, laid: dict) -> list:
    """Clause 3's blocks: every block within one of a cell that changes in
    play -- ``moving`` -- and outside the machine's ``claim``, that the
    game would not keep past the shape update that reaches it: what
    ``survey.unsupported`` faults, over the plan ``laid``, but a door or a
    chest nobody opens, which no update changes; and every block it never
    looks at by name -- whose rules it does not have -- by its generated
    footing (``block_facts.footing``): a block no side named holds up,
    and one whose footing names a rule no table here reads, or none, as a
    block whose keeping is not judged. A fault each, as strings, in cell
    order."""
    found_at = _unkept_found(moving, claim, round_, laid)
    return [f"a shape update from {near} in play reaches {cell}: {block} -- "
            f"{why}" for cell in sorted(found_at)
            for near, block, why in found_at[cell]]


def _unkept_out(placed, name: str, claim, round_: _Round, laid: dict) -> list:
    """Clause 3 with stroke ``name`` out: every block of the world's within
    one of the cells the stroke touches that the game keeps with the
    machine at rest -- the plan ``laid`` -- and would not keep with the
    stroke's pose (``world_pose(name)``) laid over its cells, since it
    stands on what the stroke moves away: a torch on the side of the block
    a piston pushes on, which the arm's side does not hold. A fault each,
    as strings, in cell order."""
    cells = placed.world_stroke_cells(name)
    pose = placed.world_pose(name)
    out = dict(laid)
    out.update((cell, pose.get(cell, _AIR)) for cell in cells)
    at_rest = _unkept_found(cells, claim, round_, laid)
    posed = _unkept_found(cells, claim, round_, out)
    faults = []
    for cell in sorted(posed):
        kept = {(block, why) for _, block, why in at_rest.get(cell, ())}
        for _, block, why in posed[cell]:
            if (block, why) not in kept:
                faults.append(f"{block} at {cell} stands on what stroke "
                              f"{name!r} moves away: {why}")
    return list(dict.fromkeys(faults))


def _unkept_found(moving, claim, round_: _Round, laid: dict) -> dict:
    """``{cell: [(moving cell, block, why), ...]}``: what :func:`_unkept`
    finds over the plan ``laid``, each block outside ``claim`` within one
    of a cell of ``moving`` that the game would not keep, the nearest
    moving cell beside it, the block as the plan laid reads it and why."""
    found_at: dict = {}

    def read(cell):
        return laid[cell] if cell in laid else round_.state(cell)

    low = tuple(min(c[i] for c in moving) - 1 for i in range(3))
    high = tuple(max(c[i] for c in moving) + 1 for i in range(3))
    for fault in unsupported(round_.save, low, high, overlay=laid,
                             dimension=round_.dimension):
        if fault.kind in ("sealed door", "one-way door", "blocked chest") \
                or fault.cell in claim:
            continue
        near, apart = _nearest(fault.cell, moving)
        if apart <= 1:
            found_at.setdefault(fault.cell, []).append(
                (near, str(fault.block), fault.reason))
    for cell in sorted({_plus(c, STEP[side]) for c in moving
                        for side in SIDES} - claim):
        if not round_.known(cell):
            continue
        found = round_.state(cell)
        if _empty(found) or _fragile(found.name):
            continue
        why = _not_kept(found, cell, round_, read)
        if why is not None:
            near, _ = _nearest(cell, moving)
            found_at.setdefault(cell, []).append((near, str(found), why))
    return found_at


def _not_kept(found, cell, round_: _Round, read=None) -> str | None:
    """Why the game may not keep ``found`` at ``cell`` past a shape update,
    by its generated footing, for a block ``survey.unsupported`` never
    looks at: None where it stands anywhere, where one side its footing
    names holds it, or where a side stands in a chunk not there to read,
    which that chunk's own fault says. ``read`` reads a neighbor, the
    view's own (``round_.state``) where None."""
    read = round_.state if read is None else read
    rule = footing(found.name, found.properties)
    if rule == ():
        return None
    if isinstance(rule, str):
        return (f"whether the game keeps it there is not modeled: "
                f"{rule.partition(':')[2]}")
    unread = []
    for side, kind in rule:
        support = _plus(cell, STEP[side])
        if not round_.known(support):
            return None
        held = _held(read(support), side, kind)
        if held:
            return None
        if held is None:
            unread.append(_need(side, kind))
    if unread:
        return (f"whether the game keeps it there is not judged: it stands "
                f"on {' or '.join(unread)}, which no table here reads")
    needs = " or ".join(_need(side, kind) for side, kind in rule)
    return f"nothing holds it up there: it needs {needs}"


def _heard(cells, planned: dict, claim, round_: _Round, flagged) -> list:
    """Clause 4: every sculk sensor outside the machine's ``claim``, and
    not faulted already (``flagged``), that hears a control of the machine
    a player uses, or a piston of it as it moves -- a part of
    :data:`_HEARD`'s classes -- from within its hearing (:data:`_HEARS`),
    each chunk that hearing could reach read first, the nearest part heard
    named. A fault each, as strings."""
    controls = [cell for cell in cells
                if any(kind in classes_of(planned[cell].name)
                       for kind in _HEARD)]
    if not controls:
        return []
    chunks: set = set()
    for x, _, z in controls:
        for chunk_x in range((x - _HEARING) >> 4, ((x + _HEARING) >> 4) + 1):
            for chunk_z in range((z - _HEARING) >> 4,
                                 ((z + _HEARING) >> 4) + 1):
                dx = max(chunk_x * 16 - x, 0, x - chunk_x * 16 - 15)
                dz = max(chunk_z * 16 - z, 0, z - chunk_z * 16 - 15)
                if dx * dx + dz * dz <= _HEARING * _HEARING:
                    chunks.add((chunk_x, chunk_z))
    known = {chunk for chunk in sorted(chunks)
             if round_.known((chunk[0] * 16, 0, chunk[1] * 16))}
    y0 = min(cell[1] for cell in controls) - _HEARING
    y1 = max(cell[1] for cell in controls) + _HEARING
    faults: list = []
    for cell in round_.find(known, y0, y1,
                            lambda state: _hearing(state.name) is not None):
        if cell in claim or cell in flagged:
            continue
        found = round_.state(cell)
        radius = _hearing(found.name)
        heard = sorted((_distance2(cell, control), control)
                       for control in controls
                       if _distance2(cell, control) <= radius * radius)
        if heard:
            control = heard[0][1]
            when = ("when it moves"
                    if _MOVES in classes_of(planned[control].name)
                    else "when it is used")
            faults.append(f"{found} at {cell} hears the "
                          f"{_noun(planned[control].name)} at {control} "
                          f"{when}, and answers what it hears "
                          f"within {_blocks(radius)} with a signal of its "
                          f"own")
    return faults


def _at(x: float, y: float, z: float) -> str:
    """Where an entity stands, as its ``Pos`` says, in words."""
    return f"({x:g}, {y:g}, {z:g})"


def _holds_items(state) -> bool:
    """Whether a hopper finds a container in a cell holding ``state``: a
    block whose block entity has slots, or a composter."""
    holds = block_entity_of(state.name)
    if holds is not None and holds[1] is not None and holds[1] >= 1:
        return True
    return any(kind in _WORLDLY for kind in classes_of(state.name))


#: A face of a collision shape covered whole: every sixteenth of it.
_WHOLE_FACE = (1 << 256) - 1


def _blocks_pickup(state) -> bool:
    """Whether ``state``, standing over a block hopper, keeps that hopper
    from taking up any item lying in the world. Where it finds no container
    over it, a hopper that stands on the grid -- a block hopper, never a
    hopper minecart, whose ``isGridAligned`` is false -- takes up no item
    entity under a block whose collision shape is a full block and is not
    of the game's ``does_not_block_hoppers`` tag
    (``HopperBlockEntity.suckInItems``, javap 26.3).

    It hides items alone, and from a block hopper's pull alone: a hopper
    finds the container it takes from -- a block's, or an entity's, a
    minecart with a chest or a hopper -- through ``getSourceContainer``
    before that test, and a hopper, a dropper and a dispenser find the one
    they put into through ``getContainerAt``, neither asking what block
    stands there, so a container entity is found inside any block. The
    generated facts record no full block as such, so it is read as a
    collision shape covering all six faces whole; and that tag holds the
    beehives alone, each with a block entity, so a block holding a block
    entity is taken never to keep items from a hopper -- a full one that
    does then has the items under it faulted, the side to err on."""
    if block_entity_of(state.name) is not None:
        return False
    collision = facts(state.name, state.properties).collision
    return all(face == _WHOLE_FACE for face in collision)


def _ports_met(placed) -> dict:
    """``{(cell, kind): port name}``: the cell each item port of the placed
    circuit meets the world by -- the cell its face looks into -- by its
    kind, ``item_in`` or ``item_out``."""
    return {(_plus(port.cell, STEP[port.face]), port.kind): port.name
            for port in placed.world_ports().values()
            if port.kind in _ITEM_PORTS}


def _met_words(cell, kind: str, name: str) -> str:
    """What is named, and not judged, of the world an item port meets."""
    if kind == "item_in":
        return f"{cell}: what the world feeds port {name!r}"
    return f"{cell}: what port {name!r} feeds the world"


def _met_by_port(finding, planned: dict, meets: dict):
    """``(cell, kind)`` where the items-net ``finding`` is the world an item
    port meets -- a hopper of the net pulling items out of the cell an
    ``item_in`` port's face looks into (``"joins"``), or pushing them into
    the one an ``item_out`` port's does (``"escapes"``) -- and None
    otherwise: a port is where the rule says the world meets it, so what
    stands there is named, as clause 5 names it, and never a fault."""
    hopper = finding.cell
    if finding.kind == "joins":
        cell = _plus(hopper, STEP["up"])
        return (cell, "item_in") if (cell, "item_in") in meets else None
    if finding.kind == "escapes":
        state = planned.get(hopper)
        facing = (state.canonical().properties.get("facing")
                  if state is not None else None)
        if facing in STEP:
            cell = _plus(hopper, STEP[facing])
            if (cell, "item_out") in meets:
                return (cell, "item_out")
    return None


def _items_reach(placed, planned: dict, round_: _Round, meets: dict) -> tuple:
    """Clause 5 over the placed circuit ``placed``, whose blocks are
    ``planned``: ``(faults, named)``, the faults as strings in cell order
    and, for each cell an item port meets the world by (``meets``) where
    something stands, what it names and does not judge, ``{cell:
    words}``.

    * **takes**: the cell above every machine hopper and machine hopper
      minecart -- where it takes items from -- holding a container of the
      world's (:func:`_holds_items`); or, where no container block stands
      there, an entity the machine does not own within a block of it,
      since a container entity's box, or an item's, reaches the cell from
      there -- every one, but an item lying where a block hopper's pull
      meets a full block (:func:`_blocks_pickup`), which the game hides
      from that hopper;
    * **puts**: the cell every machine hopper faces and every machine
      dropper or dispenser fires into, the same way, an item lying there
      among the faults whatever block stands there: ``getContainerAt``
      finds a container entity inside any block, asking nothing of it;
    * **under**: the cell under every machine container, and within a
      block of it an entity the machine does not own -- a hopper minecart
      there takes items out of the container over its cell;
    * **reads**: the cell behind every machine comparator holding a world
      block a comparator reads by what it holds (``block_facts.analog_of``),
      and, where that cell is a conductor and reads by nothing it holds,
      the cell behind it, holding such a block or an item frame facing the
      comparator's own way.

    A machine entity -- one of its occupants, of its kind, standing in its
    cell -- is the machine's own, and so is an animal standing in a pen of
    the kind it holds (``world_pens()``), and a track's cart
    (``world_tracks()``) standing on any rail of its track, where it is the
    one cart of its id there, as :func:`_occupants_said` reads it: a
    station's cart resting at its far stop over a hopper is play, never a
    stranger's. Two or more there own only the rule's cell, as before, and
    are :func:`_track_said`'s complaint. So, for a circuit that catches
    monsters and no other, are a monster, or one of its quarry, in a catch
    and what a worked farm leaves in its claim (:func:`_at_work`). Where an
    ``item_in`` port's face looks into a cell taken from, or an ``item_out``
    port's into a cell put into or under a container, what stands there is
    the world the port meets: named, never a fault, and nothing is named
    where nothing stands.
    A cell in a chunk not there to read is the chunk's own fault, said once;
    entity storage that cannot be read raises its ``NBTError``."""
    occupants = placed.world_entities()
    owned = {(cell, occupant.kind) for cell, occupant in occupants.items()}
    # The owner's stock in its pens is the machine's to stand there.
    owned |= set(placed.world_pens().items())
    # Each move is (part, its word, the cell it takes from or puts into,
    # whether a full block there hides the items lying in it): a block
    # hopper's pull alone (_blocks_pickup).
    takes, puts, unders, reads = [], [], [], []
    for cell in sorted(planned, key=_yzx):
        state = planned[cell]
        classes = classes_of(state.name)
        facing = state.canonical().properties.get("facing")
        if _TAKES in classes:
            takes.append((cell, "hopper", _plus(cell, STEP["up"]), True))
            if facing in STEP:
                puts.append((cell, "hopper", _plus(cell, STEP[facing]),
                             False))
        elif _FIRES in classes and facing in STEP:
            puts.append((cell, _noun(state.name), _plus(cell, STEP[facing]),
                         False))
        elif _READS in classes and facing in STEP:
            reads.append((cell, facing))
        if _holds_items(state):
            unders.append((cell, _noun(state.name), _plus(cell, STEP["down"])))
    for cell in sorted(occupants, key=_yzx):
        if occupants[cell].kind == _HOPPER_CART:
            takes.append((cell, "hopper minecart", _plus(cell, STEP["up"]),
                          False))
    if not (takes or puts or unders or reads):
        return [], {}

    looked = [move[2] for move in takes + puts + unders]
    for part, facing in reads:
        looked.append(_plus(part, STEP[facing]))
        looked.append(_plus(_plus(part, STEP[facing]), STEP[facing]))
    tracks = placed.world_tracks()
    railed = looked + [cell for track in tracks for cell in track.rails]
    low = tuple(min(cell[i] for cell in railed) - 1 for i in range(3))
    high = tuple(max(cell[i] for cell in railed) + 1 for i in range(3))
    read = [(ident, x, y, z, tag)
            for ident, x, y, z, tag in round_.view.entities(low, high)]
    for track in tracks:
        kind = occupants[track.cart].kind
        rails = set(track.rails)
        on = [(math.floor(x), math.floor(y), math.floor(z))
              for ident, x, y, z, _ in read
              if ident == kind
              and (math.floor(x), math.floor(y), math.floor(z)) in rails]
        if len(on) == 1:
            owned.add((on[0], kind))
    work = _at_work(placed, round_.view)
    beings = []
    for ident, x, y, z, tag in read:
        at = (math.floor(x), math.floor(y), math.floor(z))
        if ((at, ident) not in owned
                and (work is None or work(at, ident) is None)):
            beings.append((at, ident, (x, y, z), tag))

    def near(cell) -> list:
        return [(ident, where) for at, ident, where, _ in beings
                if max(abs(at[i] - cell[i]) for i in range(3)) <= 1]

    found: list = []
    named: dict = {}

    def world(cell):
        """The block at ``cell`` with the plan laid, as the game loads it,
        or None where its chunk is not there to read."""
        if cell in planned:
            return planned[cell]
        return round_.state(cell) if round_.known(cell) else None

    def met(cell, kind: str) -> bool:
        name = meets.get((cell, kind))
        if name is None:
            return False
        named[cell] = _met_words(cell, kind, name)
        return True

    for moves, port, verb, it in (
            (takes, "item_in", "takes items from", "takes items from it"),
            (puts, "item_out", "puts items into", "puts items into it")):
        for part, word, cell, hides in moves:
            state = world(cell)
            if state is None:
                continue
            if _holds_items(state):
                # The block's container is found before any entity's.
                if cell not in planned and not met(cell, port):
                    found.append((cell, (
                        f"{state} at {cell} is a container the machine does "
                        f"not own, and the {word} at {part} {it}: a machine "
                        f"moves no item it does not own")))
                continue
            strangers = near(cell)
            if hides and _blocks_pickup(state):
                # A block hopper under a full block takes up no item lying
                # anywhere; a container entity in that block it still finds.
                strangers = [(ident, where) for ident, where in strangers
                             if ident not in _LYING]
            if strangers and not met(cell, port):
                for ident, where in strangers:
                    found.append((cell, (
                        f"a {ident} at {_at(*where)}, which the machine does "
                        f"not own, stands within a block of {cell}, where the "
                        f"{word} at {part} {verb}: a machine moves no item it "
                        f"does not own")))
    for part, word, cell in unders:
        strangers = near(cell)
        if strangers and not met(cell, "item_out"):
            for ident, where in strangers:
                found.append((cell, (
                    f"a {ident} at {_at(*where)}, which the machine does not "
                    f"own, stands within a block of {cell}, under the "
                    f"machine's {word} at {part}, where a hopper minecart "
                    f"would take items out of it: a machine moves no item it "
                    f"does not own")))
    for part, facing in reads:
        first = _plus(part, STEP[facing])
        state = world(first)
        if state is None:
            continue
        if analog_of(state.name, state.properties) is not None:
            if first not in planned:
                found.append((first, (
                    f"{state} at {first} gives a signal by what it holds, and "
                    f"the comparator at {part} reads it: a machine reads no "
                    f"contents of the world's")))
            continue
        if not facts(state.name, state.properties).conductor:
            continue
        second = _plus(first, STEP[facing])
        behind = world(second)
        if (behind is not None and second not in planned
                and analog_of(behind.name, behind.properties) is not None):
            found.append((second, (
                f"{behind} at {second} gives a signal by what it holds, and "
                f"the comparator at {part} reads it: a machine reads no "
                f"contents of the world's")))
        for at, ident, where, tag in beings:
            facing_byte = tag.get("Facing") if hasattr(tag, "get") else None
            if (at == second and ident in _FRAMES
                    and isinstance(facing_byte, int)
                    and 0 <= facing_byte < len(SIDES)
                    and SIDES[facing_byte] == facing):
                found.append((second, (
                    f"a {ident} at {_at(*where)} hangs in {second} facing "
                    f"{facing}, and the comparator at {part} reads it: a "
                    f"machine reads no contents of the world's")))
    faults = list(dict.fromkeys(
        text for _, text in sorted(found, key=lambda item: _yzx(item[0]))))
    return faults, named


#: What a jammed piston of the machine's own is, as the rest check's fault
#: says it: one the game holds at rest powered, since its structure does
#: not resolve, and which no rule declares. Taking away what holds it
#: sends the piston no update -- ``checkIfExtend`` is called from
#: ``neighborChanged``, ``onPlace`` and ``setPlacedBy`` alone (javap,
#: 26.3) -- so it stays retracted until one reaches it, which is at once
#: only where what held it stood beside it.
_JAMMED = ("a piston held back at rest extends at its next update once "
           "what holds it has gone -- at once where that stands beside it "
           "-- and no rule here declares one")


class _JammedFault(NamedTuple):
    """The rest check's fault for a piston of the machine's held back at
    rest: ``jam``, the rest report's ``Jammed``, and in words that note
    and then :data:`_JAMMED`. A type of its own, so a caller tells it
    from the surroundings rule's faults, which are strings, by its type
    and never by its words; ``cell`` is the piston's."""

    jam: Jammed

    @property
    def cell(self) -> tuple:
        return self.jam.cell

    def __str__(self) -> str:
        return f"{self.jam}: {_JAMMED}"


#: The families whose output can fall while what feeds them rises, or rise
#: while it falls: a redstone torch inverts, and a comparator subtracts its
#: side or compares against it. Without one among a circuit's cells a
#: lever's throw only raises every signal it reaches (or only lowers it),
#: a repeater's lock only engaging where nothing falls, so a piston it
#: feeds settles once and is never pulsed. With one, the model's settle
#: names a pulse its rounds make -- a piston that would travel a second
#: time is unknown -- but it counts every family's update as one round and
#: never its delay, so a pulse made by two paths of unequal delay meeting
#: at a piston (a lever into a repeater at delay 4 and into a wall torch,
#: both feeding it: the torch drops the piston's power once its own two
#: game ticks have passed, and the repeater's eight restore it) settles to
#: the pose it ends in with nothing unjudged. A narrower guard -- only
#: where such paths meet -- would be a timing rule of this module's own,
#: which the model does not keep.
_INVERTERS = ("torch", "wall torch", "comparator")


def _own_family(state) -> str | None:
    """The signal model's family of ``state``'s block, by its own class, as
    :mod:`~heaton_voxel.craft.redstone` reads it: one of
    :data:`~heaton_voxel.craft.redstone.FAMILIES`' words, or None."""
    chain = classes_of(state.name)
    return FAMILIES.get(chain[0]) if chain else None


def _piston_sinks_unsettled(planned: dict, signals) -> dict:
    """``{(net, sink): why}`` for each piston sink of a signal net whose
    reading the signal model's settle does not vouch for. The settle
    follows no stroke. It makes unknown a piston whose own update reads a
    cell another piston's travel changes -- its resolver, its arm's cell
    or the cell beyond, its power read through a cell a block moves
    through -- and so ``unreached`` names that sink unjudged itself; but
    every other cell that reads a cell a block moves into or through is
    read as laid, so a block of redstone carried up to dust that feeds the
    sink is not seen. And it names a pulse only where its rounds make one,
    never one made by unequal delays (:data:`_INVERTERS`). So a piston
    sink is not judged -- reached or not -- where another piston of the
    machine's stands among its cells, which may travel in the same settle,
    or where a redstone torch or a comparator of the machine's may pulse
    it. A circuit with one piston and neither, as the retractable bridge
    is, keeps the model's answer.

    Neither clause is narrowed to the cases the settle misses: each
    residual is a path through cells the settle reads as laid or a timing
    it does not count, and telling them apart here would be a second
    signal model."""
    pistons = sorted((cell for cell, state in planned.items()
                      if _own_family(state) == "piston"), key=_yzx)
    if not pistons:
        return {}
    inverters = sorted((cell for cell, state in planned.items()
                        if _own_family(state) in _INVERTERS), key=_yzx)
    found: dict = {}
    for name, _, sinks in signals:
        for sink in sinks:
            if sink not in pistons:
                continue
            others = [cell for cell in pistons if cell != sink]
            if others:
                why = (f"another piston of the machine's, at "
                       f"{_cells_words(others)}, may travel as the circuit "
                       f"settles, and the signal model, which follows no "
                       f"stroke, reads a cell a block is carried into as it "
                       f"was laid wherever another cell reads it -- dust "
                       f"beside a block of redstone carried up to it, say")
            elif inverters:
                why = (f"a redstone torch or a comparator of the machine's, "
                       f"at {_cells_words(inverters)}, may pulse it as the "
                       f"circuit settles, and the signal model counts each "
                       f"update as one round and never its delay, so a "
                       f"pulse made by paths of unequal delay meeting at "
                       f"the piston is not seen")
            else:
                continue
            found[(name, sink)] = (f"whether the net reaches the piston at "
                                   f"{sink} is not judged: {why}")
    return found


def _piston_findings(findings: list, planned: dict, signals) -> list:
    """``findings`` with each piston sink :func:`_piston_sinks_unsettled`
    names made an ``"unjudged"`` finding: an ``"unreached"`` one replaced,
    saying what the model alone read, and one added for a sink the model
    reads as reached; a sink already unjudged keeps its own."""
    unsettled = _piston_sinks_unsettled(planned, signals)
    if not unsettled:
        return findings
    kept = []
    said = set()
    for finding in findings:
        key = (finding.net, finding.cell)
        if key in unsettled and finding.kind == "unreached":
            kept.append(Finding("unjudged", finding.net, finding.cell, (
                f"{unsettled[key]}; the model alone reads: "
                f"{finding.reason}")))
            said.add(key)
        else:
            if key in unsettled and finding.kind == "unjudged":
                said.add(key)
            kept.append(finding)
    for key in sorted(unsettled):
        if key not in said:
            kept.append(Finding("unjudged", key[0], key[1], unsettled[key]))
    return kept


def _experimental(view) -> None:
    if view.experimental:
        raise Refused("the world enables the redstone_experiments pack, whose "
                      "wire the game's test server does not run and nothing "
                      "here models: its signals are not judged")


def signal_check(placed, save, *, overlay=None, block_entities=None,
                 entities=(), dimension=None, spill=()) -> SignalCheck:
    """The surroundings rule, then rest and the declared nets, over save
    with overlay laid on it. faults never holds an unjudged entry: what an
    unjudged entry costs is the caller's to say. spill: the world cells
    water or lava may run into when play sends it an update (the
    surroundings rule's third clause), as Builder.machine excuses them --
    its spill= and the volume it keeps for a flow.

    ``placed`` is a placed circuit (an unplaced one is an ``NBTError``);
    ``overlay`` the cells the plan writes, with air for a volume cell it
    takes, in any form ``read_overlay`` reads -- the world as it stands
    where none is given, as ``finish()`` checks a machine already written.
    ``block_entities`` maps a cell the overlay writes to the block entity
    the plan stores there, rendered as it will be stored -- at its chunk's
    DataVersion -- and ``entities`` is the entity compounds the plan
    stores, ``Pos`` in world doubles: the machine's own. The view is
    ``PlanView.over(save, overlay=overlay, block_entities=block_entities,
    entities=entities, dimension=dimension)``, so every block, block entity
    and entity is read as the game loads it, the plan's in place of the
    world's in every cell it writes.

    Three parts, in order (the module docstring has each): the surroundings
    rule, whose faults are strings; rest, a ``RestFault`` for each machine
    cell its next update would change, and for each piston of the machine's
    the rest report holds back (``RestReport.jammed``) a ``_JammedFault``,
    which reads ``"<jammed>: a piston held back at rest extends at its next
    update once what holds it has gone -- at once where that stands beside
    it -- and no rule here declares one"``; and the declared nets, a
    ``Finding`` for each sink no lever of its signal net reaches -- a piston
    sink the model's settle does not vouch for, beside another piston of the
    machine's or a redstone torch or a comparator that may pulse it, named
    in ``unjudged`` instead, reached or not
    (:func:`_piston_sinks_unsettled`) -- and for each fault of its items
    nets (``redstone.unreached_items``: a sink unreached, items that escape
    the machine or join it from the world, or are stranded). ``unjudged``
    names, as ``"<cell or aspect>: <why>"``, the world each item port meets
    where something stands there, each machine cell the rest rule does not
    judge, each sink, source or route it could not try, each net's least
    strength (``level``), which is not judged, and a circuit that declares
    no net but holds something to drive one -- a signal source, or a
    ``power_in`` port. A hopper of an items net taking items out of the cell
    an ``item_in`` port meets the world by, or putting them into the one an
    ``item_out`` port does, is the port's: the world it meets is named
    there, as the surroundings rule names it, and never a fault. ``judged``
    names the parts that judged something.

    Refused for a world that enables the experimental redstone, before
    anything is judged; an unreadable chunk, or entity storage that cannot
    be read, raises its ``NBTError``."""
    spill = frozenset(_spill(spill, "spill="))
    planned = placed.world_cells()
    claim = frozenset(placed.claim())
    nets = placed.world_nets()
    view = PlanView.over(save, overlay=overlay, block_entities=block_entities,
                         entities=entities, dimension=dimension)
    _experimental(view)
    round_ = _Round(view, save, dimension, read_overlay(overlay))
    meets = _ports_met(placed)
    faults, named = _surroundings(placed, planned, claim, round_, spill,
                                  meets)

    cells = sorted(planned)
    rest = rest_state(view, cells)
    faults += list(rest.faults)
    faults += [_JammedFault(jam) for jam in rest.jammed
               if jam.cell in planned]
    unjudged = [f"{entry.cell}: {entry.reason}" if entry.block is None
                else f"{entry.cell} {entry.block}: {entry.reason}"
                for entry in rest.unjudged]

    signals = [(net.name, net.sources, net.sinks) for net in nets
               if net.kind != "items"]
    items = [(net.name, net.sources, net.sinks) for net in nets
             if net.kind == "items"]
    findings = unreached(view, signals, cells=cells) if signals else []
    findings = _piston_findings(findings, planned, signals)
    if items:
        findings += unreached_items(view, items, cells=cells)
    findings.sort(key=lambda each: (each.net, each.cell, each.kind,
                                    each.reason))
    for finding in findings:
        met = _met_by_port(finding, planned, meets)
        if met is not None:
            named.setdefault(met[0], _met_words(*met, meets[met]))
        elif finding.kind == "unjudged":
            unjudged.append(f"net {finding.net}: {finding.cell}: "
                            f"{finding.reason}")
        else:
            faults.append(finding)
    unjudged = [named[cell] for cell in sorted(named, key=_yzx)] + unjudged
    unjudged += [f"net {net.name}: the strength its sinks reach (at least "
                 f"{net.level}) is not judged"
                 for net in nets if net.level is not None]
    if not nets and _drives(placed, planned):
        unjudged.append("declared nets: none, so what reaches what is not "
                        "judged")
    judged = ("surroundings",) + (("rest",) if rest.judged else ()) \
        + (("declared nets",) if nets else ())
    return SignalCheck(tuple(faults), tuple(unjudged), judged)


def _drives(placed, planned: dict) -> bool:
    """Whether the placed circuit holds something to drive a net: a signal
    source among its blocks (``Mechanics.source``), or a ``power_in``
    port. A circuit with neither -- hoppers and a chest, a frame and a
    cart -- has nothing for a net to say."""
    if any(port.kind == "power_in" for port in placed.world_ports().values()):
        return True
    return any(mechanics(state.name, state.properties).source
               for state in planned.values())


# --------------------------------------------------------------------------
# Motion: the writer's check 13, and how a stroke stands
# --------------------------------------------------------------------------

class MotionCheck(NamedTuple):
    """What :func:`motion_check` found."""

    #: Its faults, as strings, in the order made.
    faults: tuple
    #: ``"<stroke or piston>: <why>"`` for what it read and could not
    #: judge, in the order made.
    unjudged: tuple
    #: ``("motion",)`` where a piston was judged, else ``()``.
    judged: tuple
    #: ``((stroke name, pose), ...)`` in name order, each pose ``"rest"``,
    #: ``"out"``, ``"moving"`` or ``"neither"`` (:func:`stroke_poses`).
    poses: tuple
    #: Every world cell an extension it judged enters
    #: (``PushSet.swept``), and every cell a travel of a flight it judged
    #: writes.
    swept: frozenset


#: The class a piston's base is of, by which a machine's pistons are found.
_PISTON = "PistonBaseBlock"

#: The class of a moving piston, a travel in progress.
_MOVING = "MovingPistonBlock"

#: The block entity type a moving piston keeps what it carries in.
_CARRIER = "minecraft:piston"


def _side(state) -> str:
    """The way a piston's arm pushes out: its ``facing``."""
    return state.canonical().properties.get("facing", "north")


def _cells_words(cells) -> str:
    """Cells in a message, sorted, or ``none``."""
    return ", ".join(str(cell) for cell in sorted(cells)) or "none"


def _held_as(found, want) -> bool:
    """Whether ``found`` -- as the game loads a cell, or None where it
    could not be read -- stands as ``want`` stands there in play, None
    being a cell the rule leaves empty."""
    if found is None:
        return False
    if want is None:
        return _empty(found)
    return _same_standing(found, want, played(want.name))


def _crops(placed) -> dict:
    """``{world cell: (block id, ...)}`` of every crop and sapling of the
    placed circuit ``placed`` (``Part.crop``, ``Part.sapling``), in cell
    order: the cells its own work empties, each with what may stand in it,
    the block its rule plants first (``parts._planted``) -- a crop's plant
    alone, or a sapling and then its tree's log -- and each at rest empty
    or holding one of them, whatever its age or stage."""
    return {cell: ids for cell, ids in sorted(
        (placed.world_cell(part.at), _planted(part))
        for part in placed.parts) if ids}


def _bitten_line(cell) -> str:
    """The line ``verify(at_rest=True)`` and ``finish()``'s
    ``machines_not_at_rest`` say of a turf found bitten: its cell dirt,
    which is at rest, as a crop's cell found empty is."""
    return f"bitten: {cell} is dirt, where its rule lays grass"


def _turfs(placed) -> frozenset:
    """The world cells of every turf of the placed circuit ``placed``
    (``Part.turf``): grass a sheep bites, whose cell found as dirt, the
    other block of its pair, is at rest (``parts._turf_rests``)."""
    return frozenset(placed.world_cell(part.at) for part in placed.parts
                     if part.kind == "turf")


def _penned_beings(placed, beings: dict) -> frozenset:
    """The ``id`` of each entity of ``beings`` (:func:`_beings`) standing in
    a pen of the placed circuit ``placed`` (``world_pens()``) and of the
    kind that pen holds: the owner's stock, which the writer leaves where it
    stands and counts, and which neither ``verify`` nor ``finish()`` holds
    to anything."""
    pens = placed.world_pens()
    return frozenset(id(being) for cell, kind in pens.items()
                     for being in beings.get(cell, ())
                     if being.ident == kind)


def _at_work(placed, view, taken=frozenset()):
    """``word(cell, ident)``, what an entity of the type ``ident`` standing
    in the world cell ``cell`` is to the placed circuit ``placed`` at its
    work, or None for a circuit that catches nothing, whose claim holds no
    entity but its own as before:

    * ``"caught"``: one of the kinds its catches hold -- its ``quarry``
      where it names one, a monster (``ecology.MONSTERS``) where it does
      not -- in one of its catches (``world_catches()``), where its own
      work brings them;
    * ``"left"``: one of ``ecology.LEAVINGS`` -- a loose item, an arrow, an
      orb of experience, a bat -- in a cell of its claim that stands
      already as its rule has it, read over ``view``: the block it lays, as
      it may stand in play, a cell it keeps clear empty, or what its rule
      lets grow there. A cell of ``taken``, those a write is about to
      change, does not stand yet: what lies there may be something somebody
      dropped;
    * None: anything else, a stranger as before -- a monster in any other
      cell among them.

    The game's own work puts both there, so the writer leaves and counts
    them, and neither ``verify`` nor ``finish()`` holds them to
    anything. Of an entity riding another nothing is said: it is stored in
    its mount."""
    catches = frozenset(placed.world_catches())
    if not catches:
        return None
    quarry = placed.quarry or MONSTERS
    claim = placed.claim()
    cells = placed.world_cells()
    grows = placed.world_grows()

    def stands(cell) -> bool:
        found = view.state(cell)
        if found is None:
            return False
        if found.name in grows.get(cell, ()):
            return True
        want = cells.get(cell)
        if want is None:
            return _empty(found)
        return _same_standing(found, want, played(want.name))

    def word(cell, ident):
        if ident in quarry and cell in catches:
            return "caught"
        if (ident in LEAVINGS and cell in claim and cell not in taken
                and stands(cell)):
            return "left"
        return None

    return word


def _worked_beings(placed, beings: dict, view, taken=frozenset()) -> tuple:
    """``(caught, left)``: the ``id`` of each entity of ``beings``
    (:func:`_beings`) that a catch of ``placed`` holds there, and of each
    that is one of a worked farm's leavings (:func:`_at_work`). Both are
    empty for a circuit that catches nothing."""
    word = _at_work(placed, view, taken)
    if word is None:
        return frozenset(), frozenset()
    found: dict = {"caught": set(), "left": set()}
    for cell, standing in beings.items():
        for being in standing:
            said = word(cell, being.ident)
            if said is not None:
                found[said].add(id(being))
    return frozenset(found["caught"]), frozenset(found["left"])


def _anothers(kind: str) -> str:
    """An entity type as whose a spawner is: ``a cave spider's``, ``an
    enderman's``, one of no vanilla namespace by its whole id."""
    space, _, bare = kind.partition(":")
    said = bare.replace("_", " ") if space == "minecraft" else kind
    return f"{'an' if said[:1] in 'aeiou' else 'a'} {said}'s"


def _spawner_faults(placed, save, dimension, view=None) -> list:
    """What the spawner cells of the placed circuit ``placed``
    (``world_spawners()``) lack over ``save``, one fault a cell, in cell
    order: no spawner standing there, one whose mob cannot be said
    (``ecology.spawner_at``, in its words), or one of a kind the circuit
    does not name. A spawner is the world's, so it is read off the world
    alone: with ``view``, a plan laid over it, a spawner cell the plan
    writes is a fault whatever it writes there. Empty for a circuit that
    needs none."""
    faults = []
    for cell, kinds in placed.world_spawners().items():
        wants = f"this machine is for {' or '.join(map(_anothers, kinds))}"
        if view is not None and view.written(cell):
            faults.append(f"the plan writes {view.state(cell)} at {cell}, "
                          f"where the world's own spawner must stand: {wants}")
            continue
        found = spawner_at(save, cell, dimension=dimension)
        if found.why is not None:
            faults.append(f"{found.why} -- {wants}")
        elif found.mob not in kinds:
            faults.append(f"the spawner at {cell} is {_anothers(found.mob)}: "
                          f"{wants}")
    return faults


def _cut_line(cell, ids) -> str:
    """The line ``verify(at_rest=True)`` and ``finish()``'s
    ``machines_not_at_rest`` say of a plant's cell (:func:`_crops`) found
    empty, which is at rest: the harvest taken, or the tree felled."""
    return f"cut: {cell} is empty, where its rule plants {ids[0]}"


def _cut_or_grown(found, ids) -> bool:
    """Whether ``found`` -- as the game loads a plant's cell
    (:func:`_crops`), or None where it could not be read -- stands there at
    rest: empty, the cell after a harvest or a felling, or holding one of
    its ``ids``, a crop's plant at any age, or a sapling at any stage or
    its tree's log."""
    return found is not None and (_empty(found) or found.name in ids)


def _exactly(found, want) -> bool:
    """Whether ``found`` is ``want`` state for state, each canonical, None
    being a cell left empty: the motion model's cells against a pose."""
    if found is None or want is None:
        return (found is None or _empty(found)) and (want is None
                                                     or _empty(want))
    return found.canonical() == want.canonical()


def _found_words(state) -> str:
    """What a cell holds, in a fault: its block, air included, or that
    nothing could be read there."""
    return "nothing read" if state is None else str(state)


def _want_words(state) -> str:
    """What a rule lays in a cell, in a fault: its block, or nothing."""
    return "nothing" if state is None else str(state)


def stroke_poses(placed, view) -> dict:
    """``{stroke name: (pose, cell or None)}`` in name order: how each
    declared stroke of the placed circuit ``placed`` stands in ``view``,
    over the world cells it touches (``world_stroke_cells``):

    * ``"moving"`` where a cell holds a moving piston, with the first such
      cell -- a travel in progress;
    * else ``"rest"`` where every cell holds what the rule lays there
      (``world_cells()``), as it may stand in play (``_same_standing``
      with :func:`played`), and every other cell of it is empty -- a
      crop's cell (``Part.crop``) at rest empty, the row after a harvest,
      or holding its plant at any age, and a sapling's (``Part.sapling``)
      empty, or holding the sapling or its tree's log;
    * else ``"out"`` where every cell holds what the stroke's pose
      (``world_pose(name)``) has there, the same way;
    * else ``"neither"``, with the first cell that holds neither -- or,
      where each holds one of the two and they are not one pose, the
      first that does not hold the rest.

    A cell that cannot be read holds neither. Geometry against the rule,
    never the game: what a stroke does is :func:`motion_check`'s."""
    rest = placed.world_cells()
    crops = _crops(placed)
    poses: dict = {}

    def resting(cell, found) -> bool:
        if cell in crops:
            return _cut_or_grown(found, crops[cell])
        return _held_as(found, rest.get(cell))

    for stroke in placed.world_strokes():
        cells = placed.world_stroke_cells(stroke.name)
        found = {cell: view.state(cell) for cell in cells}
        moving = next((cell for cell in cells if found[cell] is not None
                       and _MOVING in classes_of(found[cell].name)), None)
        if moving is not None:
            poses[stroke.name] = ("moving", moving)
            continue
        if all(resting(cell, found[cell]) for cell in cells):
            poses[stroke.name] = ("rest", None)
            continue
        out = placed.world_pose(stroke.name)
        if all(_held_as(found[cell], out.get(cell)) for cell in cells):
            poses[stroke.name] = ("out", None)
            continue
        astray = [cell for cell in cells
                  if not resting(cell, found[cell])]
        poses[stroke.name] = ("neither", next(
            (cell for cell in astray
             if not _held_as(found[cell], out.get(cell))), astray[0]))
    return poses


#: A flight's travel words (``circuit.TRAVELS``) as the motion model's
#: ``(extending, dropping)``.
_TRAVELS = {"extend": (True, False), "drop": (False, True),
            "retract": (False, False)}


def flight_poses(placed, view) -> tuple:
    """``(pose, at)``: the whole pose the placed circuit ``placed``, which
    declares flights, stands in over ``view``, read over every cell of its
    claim (``claim()``):

    * ``("moving", cell)`` where a cell holds a moving piston, the first
      such cell in cell order -- a travel in progress;
    * else ``("rest", 0)`` where every cell holds what the rule lays there
      (``world_cells()``), as it may stand in play (``_same_standing``
      with :func:`played`: a lever left on, a lamp left lit), and every
      other cell is empty;
    * else ``(name, k)`` for the first flight, in the order its chains run,
      and the least ``k``, 1 to its cycles, whose pose
      (``world_flight_pose(name, k)``) every cell holds the same way -- the
      engine whole, ``k`` cycles along flight ``name``;
    * else ``("neither", cell)``, the first cell that does not hold the
      rest.

    Which of the four it is is read off ``at``, never off ``pose``, since a
    flight may be named ``"rest"``, ``"moving"`` or ``"neither"``: a cell
    for moving and neither, 0 at rest and ``k``, 1 or more, in a pose of a
    flight (:func:`_flight_kind`). A cell that cannot be read holds
    nothing. Geometry against the rule, never the game: what a flight does
    is :func:`motion_check`'s."""
    claim = sorted(placed.claim())
    found = {cell: view.state(cell) for cell in claim}
    moving = next((cell for cell in claim if found[cell] is not None
                   and _MOVING in classes_of(found[cell].name)), None)
    if moving is not None:
        return ("moving", moving)
    rest = placed.world_cells()
    astray = [cell for cell in claim
              if not _held_as(found[cell], rest.get(cell))]
    if not astray:
        return ("rest", 0)
    for flight in placed.world_flights():
        for k in range(1, flight.cycles + 1):
            pose = placed.world_flight_pose(flight.name, k)
            if all(_held_as(found[cell], pose.get(cell)) for cell in claim):
                return (flight.name, k)
    return ("neither", astray[0])


def _flight_kind(pose) -> str:
    """``"rest"``, ``"flight"``, ``"moving"`` or ``"neither"``: which of
    :func:`flight_poses`' four ``pose`` is, read off its second element --
    a cell for moving and neither, 0 at rest, ``k`` of 1 or more in a pose
    of a flight -- so a flight named ``"rest"``, ``"moving"`` or
    ``"neither"`` is read as the flight it is."""
    head, at = pose
    if isinstance(at, tuple):
        return head
    return "rest" if at == 0 else "flight"


def _spent_rest(placed, pose) -> tuple:
    """The world cells of the charges the placed circuit ``placed`` has
    spent where ``pose`` (:func:`flight_poses`) is the last pose of the last
    flight of a chain -- its last cycle, no flight started after it -- and
    that pose is the rest less those cells, every one of them a charge a
    flight of the chain spends (``Flight.spends``, a rest cell): the engine
    home again with its charge gone, at rest but for the charge. Sorted;
    ``()`` for any other pose, a chain that spends nothing, or one whose
    last pose is not its rest less what it spent. Geometry against the
    rule, never the game."""
    if _flight_kind(pose) != "flight":
        return ()
    name, k = pose
    flights = {flight.name: flight for flight in placed.world_flights()}
    flight = flights.get(name)
    if flight is None or k != flight.cycles:
        return ()
    if any(other.after == name for other in flights.values()):
        return ()
    spent: set = set()
    seen: set = set()
    link = flight
    while link is not None and link.name not in seen:
        seen.add(link.name)
        spent.update(link.spends)
        link = flights.get(link.after) if link.after is not None else None
    if not spent:
        return ()
    rest = placed.world_cells()
    if not spent <= set(rest):
        return ()
    less = {cell: state for cell, state in rest.items() if cell not in spent}
    if placed.world_flight_pose(name, k) != less:
        return ()
    return tuple(sorted(spent))


def _laid_at_rest(placed, view, pose):
    """``view`` with the placed circuit's flights brought back to rest
    where ``pose`` (:func:`flight_poses`) is a whole pose of a flight: every
    cell of that pose and of the rest laid as the rule lays it at rest, so
    a block of the world's standing in the corridor is met as the engine
    would meet it. ``view`` itself at rest or in no pose."""
    if _flight_kind(pose) != "flight":
        return view
    planned = placed.world_cells()
    cells = set(planned) | set(placed.world_flight_pose(*pose))
    return view.with_cells({cell: planned.get(cell, _AIR) for cell in cells})


def _flight_named(placed) -> set:
    """The world cells, at rest, of the pistons a flight names in its cycle
    -- each travel's cell, or a step back from it, where that is a cell its
    chain carries: judged by its flight, never as a piston declaring no
    stroke. A flight started after another names its cells where that one
    ends (``Flight.cycle``), so each is taken back to rest by the steps of
    every flight before it in its chain, and held to what its chain's
    flight from rest carries; a carried cell is named only where a piston
    stands in it at rest."""
    planned = placed.world_cells()
    named = set()
    carried_at: dict = {}
    shift_at: dict = {}
    for flight in placed.world_flights():
        if flight.after is None:
            carried, shift = set(flight.carries), (0, 0, 0)
        else:
            carried = carried_at.get(flight.after, set())
            shift = shift_at.get(flight.after, (0, 0, 0))
        carried_at[flight.name] = carried
        shift_at[flight.name] = tuple(s + flight.cycles * v for s, v
                                      in zip(shift, flight.step))
        home = tuple(-value for value in shift)
        back = tuple(-value for value in flight.step)
        for cell, _ in flight.cycle:
            cell = _plus(cell, home)
            for at in (cell, _plus(cell, back)):
                if at in carried and _PISTON in classes_of(planned[at].name):
                    named.add(at)
    return named


def _flights_judged(placed, view, pose, claim) -> tuple:
    """``(faults, unjudged, swept, judged)``: each flight chain of the
    placed circuit ``placed`` from rest, by the motion model
    (``motion.flight``) over ``view`` brought back to rest from ``pose``
    (:func:`_laid_at_rest`) -- :func:`motion_check`'s half for a flying
    machine, whose docstring says what is a fault."""
    faults: list = []
    unjudged: list = []
    swept: set = set()
    if _flight_kind(pose) == "moving":
        unjudged.append(f"its flights: mid-flight, a moving piston at "
                        f"{pose[1]}: what they move is judged once its "
                        f"engine has come to rest")
        return faults, unjudged, swept, False
    planned = placed.world_cells()
    start = _laid_at_rest(placed, view, pose)
    flights = placed.world_flights()
    ends: dict = {}
    carried_at: dict = {}
    shifts: dict = {}
    for flight in flights:
        label = f"flight {flight.name!r}"
        if flight.after is None:
            begin, carried, shift = start, set(flight.carries), (0, 0, 0)
        else:
            begin = ends.get(flight.after)
            if begin is None:
                unjudged.append(f"{label}: it starts where flight "
                                f"{flight.after!r} ends, which does not fly "
                                f"as its rule declares, so it is not judged")
                ends[flight.name] = None
                continue
            carried = set(carried_at[flight.after])
            shift = shifts[flight.after]
        travels = [_motion.Travel(cell, *_TRAVELS[kind])
                   for cell, kind in flight.cycle]
        flown = _motion.flight(begin, travels, flight.step,
                               limit=flight.cycles + 1)
        said: list = []
        before = begin
        per = len(travels)
        after_cycle: dict = {}
        for index, done in enumerate(flown.replayed):
            result = done.result
            if not isinstance(result, _motion.PushSet):
                break
            swept.update(result.swept())
            strangers = [cell for cell in result.to_push
                         if cell not in carried]
            if strangers:
                cell = strangers[0]
                said.append(f"{label} would move {before.state(cell)} at "
                            f"{cell}, which is none of the blocks it carries")
            if result.to_destroy:
                cell = result.to_destroy[0]
                said.append(f"{label} would pop {before.state(cell)} at "
                            f"{cell}")
            outside = [cell for cell in result.swept() if cell not in claim]
            if outside:
                said.append(f"{label} would sweep {outside[0]}, a cell the "
                            f"machine does not claim")
            moved = [(source, into) for source, into in result.moved()
                     if source in carried]
            carried -= {source for source, _ in moved}
            carried |= {into for _, into in moved}
            before = done.view
            if (index + 1) % per == 0:
                after_cycle[(index + 1) // per] = done.view
        # How it ended first, then what its travels did on the way.
        cycles = flight.cycles
        stop = flown.stop
        if flown.torn:
            said.insert(0, f"{label} is torn: {flown.torn}")
        elif stop is None:
            said.insert(0, f"{label}: nothing stops it after its "
                           f"{_count(cycles, 'cycle')}: the motion model "
                           f"flies it on into a cycle more")
        elif flown.cycles < cycles:
            said.insert(0, f"{label} stops after {flown.cycles} of its "
                           f"{_count(cycles, 'cycle')}: {stop.block} at "
                           f"{stop.at} stops it -- {stop}")
        elif stop.at not in planned:
            said.insert(0, f"{label} is stopped by {stop.block} at "
                           f"{stop.at}, which is no block of the machine: "
                           f"its stop is the world's, not its rule's")
        for k in range(1, min(flown.cycles, cycles) + 1):
            pose_of = placed.world_flight_pose(flight.name, k)
            seen = after_cycle[k]
            wrong = next((cell for cell in sorted(claim) if not _held_as(
                seen.state(cell), pose_of.get(cell))), None)
            if wrong is None:
                continue
            # Where its chain's steps sum to nothing, the pose is the rest
            # (flight_pose moves each carried block by those steps), and
            # the fault is a chain that does not come home.
            home = all(s + k * v == 0 for s, v in zip(shift, flight.step))
            if home:
                said.append(f"{label}: after cycle {k} its chain's steps "
                            f"sum to nothing, and it is not at rest: "
                            f"{wrong} holds "
                            f"{_found_words(seen.state(wrong))}, where its "
                            f"rest has {_want_words(planned.get(wrong))}")
            else:
                said.append(f"{label}: after cycle {k}, {wrong} holds "
                            f"{_found_words(seen.state(wrong))}, where its "
                            f"rule's pose has "
                            f"{_want_words(pose_of.get(wrong))}")
            break
        faults += said
        if said:
            ends[flight.name] = None
            continue
        ends[flight.name] = flown.view
        carried_at[flight.name] = carried
        shifts[flight.name] = tuple(s + cycles * v for s, v
                                    in zip(shift, flight.step))
    return faults, unjudged, swept, True


def _count(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _motion_view(placed, save, overlay, block_entities, entities, dimension):
    """The view check 13 reads: ``save`` with ``overlay`` laid as
    :func:`signal_check` reads it, or with no save the plan alone in empty
    space (``PlanView.of``): ``overlay``, or the placed circuit's cells
    where none is given."""
    if save is None:
        cells = placed.world_cells() if overlay is None else overlay
        return PlanView.of(cells, block_entities=block_entities,
                           entities=entities)
    return PlanView.over(save, overlay=overlay, block_entities=block_entities,
                         entities=entities, dimension=dimension)


def motion_check(placed, save=None, *, overlay=None, block_entities=None,
                 entities=(), dimension=None) -> MotionCheck:
    """The writer's check 13: what each piston of the placed circuit
    ``placed`` would move, by the motion model, over ``save`` with
    ``overlay`` laid as :func:`signal_check` reads it -- or, with no save,
    the circuit alone in empty space (``PlanView.of``), which is how a
    rule's own test asks it.

    Each piston, in ``(y, z, x)`` order of its world cell, is judged from
    the rule's rest: over the view as it stands, but a declared stroke
    found ``out``, whose cells are laid as the rule lays them at rest
    first, and one found ``moving``, which is named as not judged and
    judged no further -- so a block of the world's standing in a stroke's
    way is met as the stroke would meet it. Its
    extension and its return are replayed (``motion.replay``) and the
    model's faults found (``motion.check``, claimed the circuit's
    ``claim()``, popping only what grows: each cell of its
    ``world_grows()`` that holds one of the blocks its rule lets grow
    there -- the rule's own work, a cane cut or a fruit broken off -- the
    growth read off the circuit as it was handed, since none of it travels
    in a schematic) -- once what stands in the piston's own
    cell is read: nothing readable there, or a moving piston, is named as
    not judged, and any block but the rule's piston is a fault, the model
    asked nothing: a travel the game does not make, one
    that writes a cell the machine does not claim and one that pops a
    block are faults, each opened ``stroke '<name>': `` for a declared
    stroke; a travel the model cannot judge is named, as is a piston with
    no stroke that would not move. Where the extension does not happen its
    return is not judged. Then what only a declaration can say:

    * a block the extension pushes that is no block of the machine, nor
      one its rule lets grow where it stands -- the same cells a pop is let
      in, a trunk grown beside a ram -- a fault;
    * for a declared stroke, a push set other than ``stroke.moves``, a
      fault; and where they agree, the cells the extension leaves other
      than ``world_pose(name)`` over the stroke's cells, state for state,
      and the return: a block it pulls back that the extension did not
      move, so a sticky return dragging another of the machine's blocks
      along is a fault inside the claim too; then with ``returns`` the
      stroke's cells after it other than the rest -- each crop's cell the
      stroke cuts (``world_cuts(name)``) expected empty, the rest having
      the plant there -- and
      without it each moved block not standing where the extension left
      it -- each a fault naming the first cell;
    * for a piston with no stroke, what it would move, named and not
      judged;
    * two pistons whose cells -- their own, and every cell either travel
      writes -- meet: named, once a pair, since the order strokes fire in
      is not judged.

    A flying machine -- a circuit declaring flights -- is judged by them,
    and each piston a flight's cycle names (each travel's cell, or a step
    back from it, that its chain carries, a flight started after another
    taken back to rest by the steps before it) by its flight alone, never
    as a piston declaring no stroke. Its engine is read by its whole pose
    (:func:`flight_poses`): found moving, it is named as not judged and
    judged no further; found in a pose of a flight, every cell of that pose
    and of the rest is laid as the rule lays it at rest first, as a stroke
    found out is. Then each flight, in the order its chains run, from rest
    or from where the flight it starts after ends: ``motion.flight`` over
    the view with its cycle's travels -- ``"extend"``, ``"drop"`` (a
    return whose pulse was short, the rule's word) and ``"retract"`` -- its
    step and a limit of one cycle more than it declares. Each a fault,
    whatever the proof, opened ``flight '<name>'``: it is torn (a later
    travel blocked, a travel the model cannot judge, no piston where the
    cycle names one); it stops before its cycles, naming the block and the
    cell that stop it; nothing stops it after its cycles; the block that
    stops it is no block of the machine; a travel pushes a block that is
    none of those it carries, pops anything or writes a cell outside the
    claim; after cycle ``k`` a cell of the claim does not hold what
    ``world_flight_pose(name, k)`` has there, as it may stand in play --
    after a cycle where its chain's steps sum to nothing that pose is the
    rest, and the fault says the chain does not come home to it. A flight
    starting where one that faulted ends is named as not judged.

    ``faults`` and ``unjudged`` are strings in the order made; an unjudged
    entry is a fault unless the proof is ``run``, ``equivalent`` or
    ``tiled``, which is the caller's to say. ``poses`` is
    :func:`stroke_poses` over the view, and ``swept`` every cell an
    extension judged enters and every cell a flight's travels write. A
    circuit with no piston and no flight judges nothing. Nothing here has
    run it: see :data:`~heaton_voxel.craft.motion.D7`."""
    planned = placed.world_cells()
    named = _flight_named(placed)
    pistons = sorted((cell for cell, state in planned.items()
                      if _PISTON in classes_of(state.name)
                      and cell not in named), key=_yzx)
    if not pistons and not placed.flights:
        return MotionCheck((), (), (), (), frozenset())
    view = _motion_view(placed, save, overlay, block_entities, entities,
                        dimension)
    poses = stroke_poses(placed, view)
    declared = {stroke.piston: stroke for stroke in placed.world_strokes()}
    claim = placed.claim()
    grows = placed.world_grows()
    faults: list = []
    unjudged: list = []
    swept: set = set()
    touched: list = []
    judged = False
    if placed.flights:
        # A flying machine's engine is judged by its flights, from rest:
        # found in a whole pose of one, it is laid back to rest first, as a
        # stroke found out is.
        flown = _flights_judged(placed, view, flight_poses(placed, view),
                                claim)
        faults += flown[0]
        unjudged += flown[1]
        swept.update(flown[2])
        judged = flown[3]
    for piston in pistons:
        stroke = declared.get(piston)
        base = planned[piston]
        side = _side(base)
        if stroke is not None:
            name = stroke.name
            label = f"stroke {name!r}"
            pose, at = poses[name]
            if pose == "moving":
                unjudged.append(f"{label}: mid-stroke, a moving piston at "
                                f"{at}: what it moves is judged once it has "
                                f"come to rest")
                continue
            cells = placed.world_stroke_cells(name)
        else:
            name = None
            label = f"the piston at {piston}"
            cells = (piston,)
            pose = None
        # A stroke found out is judged from its rest; every other one over
        # the world as it stands, a block of the world's in its sweep and
        # all.
        laid = (view.with_cells({cell: planned.get(cell, _AIR)
                                 for cell in cells})
                if pose == "out" else view)
        # The model asks a travel only of a piston's own cell, so what
        # stands there is read first: a piston broken, replaced or mid-
        # travel is said, never raised.
        at_base = laid.state(piston)
        if at_base is None:
            unjudged.append(f"{label}: {piston}: nothing to read -- "
                            f"{laid.why(piston) or 'it could not be read'}")
            continue
        if _MOVING in classes_of(at_base.name):
            unjudged.append(f"{label}: mid-stroke, a moving piston at "
                            f"{piston}: what it moves is judged once it has "
                            f"come to rest")
            continue
        judged = True
        if at_base.name != base.name:
            faults.append(f"{label}: {piston} holds {at_base}, where the "
                          f"rule has its {base}")
            continue
        travels = (_motion.Travel(piston, True),
                   _motion.Travel(piston, False))
        replayed = _motion.replay(laid, travels)
        pushed = replayed[0].result
        # What stands grown where the rule lets it grow is popped, or
        # pushed, by the rule's own work; a pop or a push of anything else,
        # or anywhere else, stays a fault.
        rooted = [cell for cell, ids in grows.items()
                  if getattr(laid.state(cell), "name", None) in ids]
        for fault in _motion.check(laid, travels, claimed=claim, pops=rooted):
            if fault.travel and not isinstance(pushed, _motion.PushSet):
                continue                    # no extension, nothing to return
            if fault.kind == "unjudged":
                unjudged.append(f"{label}: {fault.words}")
            elif fault.kind == "blocked" and name is None:
                unjudged.append(f"{label} declares no stroke: pushed {side} "
                                f"it would not move -- {fault.words} -- and "
                                f"whether it should is not judged")
            elif name is None:
                faults.append(fault.words)
            else:
                faults.append(f"{label}: {fault.words}")
        if not isinstance(pushed, _motion.PushSet):
            touched.append((label, {piston}))
            continue
        swept.update(pushed.swept())
        mine = {piston, *pushed.swept()}
        back = replayed[1].result
        if isinstance(back, _motion.PushSet):
            mine.update(back.swept())
        touched.append((label, mine))
        strangers = [cell for cell in pushed.to_push
                     if cell not in planned and cell not in rooted]
        for cell in sorted(strangers):
            faults.append(f"{label} would move {laid.state(cell)} at {cell}, "
                          f"which is not the machine's")
        if name is None:
            unjudged.append(f"{label} declares no stroke: pushed {side} it "
                            f"would move {_blocks(len(pushed.to_push))}, and "
                            f"whether it should is not judged")
            continue
        if set(pushed.to_push) != set(stroke.moves):
            faults.append(f"{label} would move "
                          f"{_blocks(len(pushed.to_push))} -- "
                          f"{_cells_words(pushed.to_push)} -- where its rule "
                          f"declares {_cells_words(stroke.moves)}")
            continue
        if strangers:
            continue
        out = replayed[0].view
        pose_of = placed.world_pose(name)
        for cell in cells:
            found, want = out.state(cell), pose_of.get(cell)
            if not _exactly(found, want):
                faults.append(f"{label} leaves {cell} holding "
                              f"{_found_words(found)} once out, where its "
                              f"rule's pose has {_want_words(want)}")
                break
        if not isinstance(back, _motion.PushSet):
            continue
        # The return pulls back no block but those the extension left out,
        # so a sticky return that drags another of the machine's blocks
        # along is a fault even where it stays inside the claim. A block
        # the extension left out and the return should or should not bring
        # back is the two checks after this one's.
        landed = {_plus(cell, STEP[side]) for cell in stroke.moves}
        dragged = set(back.to_push) - landed
        if dragged:
            faults.append(f"{label} would pull back "
                          f"{_blocks(len(dragged))} its extension did not "
                          f"move -- {_cells_words(dragged)} -- where its rule "
                          f"moves {_cells_words(landed)}")
            continue
        home = replayed[1].view
        if stroke.returns:
            # A plant the extension cut is gone: the stroke comes back with
            # its cell empty, and every other cell as the rest has it.
            cut = set(placed.world_cuts(name))
            for cell in cells:
                found = home.state(cell)
                want = None if cell in cut else planned.get(cell)
                if not _exactly(found, want):
                    faults.append(f"{label} does not come back as its rule "
                                  f"declares: pulled back, {cell} holds "
                                  f"{_found_words(found)}, where its rest has "
                                  f"{_want_words(want)}")
                    break
        else:
            for cell in sorted(stroke.moves):
                landed = _plus(cell, STEP[side])
                found, want = home.state(landed), pose_of.get(landed)
                if not _exactly(found, want):
                    faults.append(f"{label} does not leave its blocks out as "
                                  f"its rule declares: pulled back, {landed} "
                                  f"holds {_found_words(found)}, where its "
                                  f"extension left {_want_words(want)}")
                    break
    for index, (first, mine) in enumerate(touched):
        for second, theirs in touched[index + 1:]:
            met = sorted(mine & theirs)
            if met:
                unjudged.append(f"{first} and {second} move through one "
                                f"cell, {met[0]}: the order they fire in is "
                                f"not judged until strokes are programmed "
                                f"(M2)")
    names = tuple((name, poses[name][0]) for name in sorted(poses))
    # A return sweeps the arm's cell its extension swept: said once.
    return MotionCheck(tuple(dict.fromkeys(faults)),
                       tuple(dict.fromkeys(unjudged)),
                       ("motion",) if judged else (), names,
                       frozenset(swept))


# --------------------------------------------------------------------------
# verify
# --------------------------------------------------------------------------

def _flag(value, what: str) -> None:
    if not isinstance(value, bool):
        raise NBTError(f"{what} is True or False, not {value!r}")


def _type_of(tile) -> str:
    """A block entity's ``id``, with the game's namespace where it names
    none."""
    found = str(tile.get("id", ""))
    return found if ":" in found or not found else f"minecraft:{found}"


def _contents_said(cell, want, tile, rule, version) -> list:
    """The complaint, if any, that the block entity ``tile`` stored at
    ``cell`` -- under ``want``, of its block's type -- holds other contents
    than ``rule``, read as this library reads one stored at ``version``:
    ``Contents.read``, typed where a contents case reads it and raw
    otherwise, which is never the rule's."""
    try:
        found = Contents.read(tile, version)
    except (NBTError, TypeError) as error:
        return [f"{cell}: its block entity holds what this library does not "
                f"read at DataVersion {version}: {error}"]
    if found == rule:
        return []
    return [f"{cell}: its {want.name} holds {found.describe()}, where the "
            f"rule has {rule.describe()}"]


# --------------------------------------------------------------------------
# What stands in a machine's claim: its own entities, and the world's
# --------------------------------------------------------------------------

class _Being(NamedTuple):
    """An entity standing in a machine's claim, as the checks read one: its
    id, where its ``Pos`` puts it, the cell that falls in, and its compound
    as stored -- the plan's, where the plan stores one there."""

    ident: str
    where: tuple
    cell: tuple
    tag: object


def _beings(view, placed) -> dict:
    """``{cell: [entity, ...]}``: each entity standing in the claim of the
    placed circuit ``placed``, a :class:`_Being` under the cell its ``Pos``
    falls in, read once through ``view`` over the claim's box -- the
    plan's first, where the view lays any, then the world's, each in the
    order read (``PlanView.entities``). One whose position falls inside the
    box and outside the claim is not here: what stands where a machine's
    items go is the surroundings rule's to judge. Entity storage that
    cannot be read raises its ``NBTError``, which never reads as a claim
    with nobody in it."""
    claim = placed.claim()
    low, high = placed.box()
    found: dict = {}
    for ident, x, y, z, tag in view.entities(low, high):
        cell = (math.floor(x), math.floor(y), math.floor(z))
        if cell in claim:
            found.setdefault(cell, []).append(
                _Being(ident, (x, y, z), cell, tag))
    return found


def _faces(tag, ident=None) -> str | None:
    """The way a stored item frame faces by its ``Facing`` byte, as the
    game reads one (``Direction.LEGACY_ID_CODEC``: down 0, up 1, north 2,
    south 3, west 4, east 5), or None where it holds no such byte; with
    ``ident`` a painting's id, the way a stored painting faces by its
    ``facing`` byte (``Direction.LEGACY_ID_CODEC_2D``: south 0, west 1,
    north 2, east 3), or None where it holds no such byte -- stricter than
    the game, which reads a painting holding none as facing south."""
    if ident == _PAINTING:
        key, ways = "facing", _FACING_2D
    else:
        key, ways = "Facing", FACINGS
    facing = tag.get(key) if hasattr(tag, "get") else None
    if (isinstance(facing, int) and not isinstance(facing, bool)
            and 0 <= facing < len(ways)):
        return ways[int(facing)]
    return None


def _hung_in(tag) -> tuple | None:
    """The cell a stored item frame's or painting's ``block_pos`` names --
    where the game hangs it once loaded, when that is within 16 blocks of the cell its
    ``Pos`` falls in (``BlockAttachedEntity.readAdditionalSaveData``, javap
    26.3) -- or None where it names none as three whole numbers."""
    block = tag.get("block_pos") if hasattr(tag, "get") else None
    if isinstance(block, TagIntArray) and len(block) == 3:
        return (int(block[0]), int(block[1]), int(block[2]))
    return None


def _as_ruled(being: _Being, occupant) -> bool:
    """Whether ``being`` stands as its rule stands ``occupant`` in the
    cell it stands in, whatever it holds: of its id, and an item frame or
    a painting facing its way and hung by its ``block_pos`` in that very
    cell."""
    if being.ident != occupant.kind:
        return False
    if not occupant.hangs:
        return True
    return (_faces(being.tag, being.ident) == occupant.facing
            and _hung_in(being.tag) == being.cell)


def _whole(value) -> int | None:
    """``value`` as an int where it is a whole number, else None."""
    if isinstance(value, int) and not isinstance(value, bool):
        return int(value)
    return None


def _entity_version(save, dimension, cell) -> int | None:
    """The DataVersion an entity standing in ``cell`` is read at, the
    version of what stores it: the one its chunk's entity chunk records;
    where the chunk has none, the terrain chunk's for a chunk Minecraft
    saved before entities had files of their own, which keeps them in its
    own ``Level``, and otherwise ``level.dat``'s, at which a paste makes a
    new entity chunk -- where a plan's entity would be stored. None where
    that records none. An entity chunk that cannot be read, and a terrain
    chunk that cannot be read where the chunk has no entity chunk -- the
    one that says whether the chunk keeps its entities in its own
    ``Level`` -- raise their ``NBTError``, as entity storage that cannot be
    read does everywhere here: a version taken past either would read the
    entity at a DataVersion nothing recorded for it."""
    dim = save.dimension(dimension)
    chunk = (cell[0] >> 4, cell[2] >> 4)
    storage = dim.entity_chunk(*chunk)
    if storage is not None:
        data = storage.data
        if data is None:
            raise NBTError(f"entity storage for chunk {chunk} exists but "
                           f"cannot be read: {storage.parse_error}")
        return _whole(data.get("DataVersion"))
    terrain = dim.blocks(*chunk)
    if (terrain is not None and terrain.data_version is not None
            and terrain.data_version < LEGACY_ENTITY_STORAGE_DATA_VERSION):
        return terrain.data_version
    level = getattr(save, "level", None)
    root = getattr(level, "root", None)
    data = root.get("Data") if hasattr(root, "get") else None
    return _whole(data.get("DataVersion") if hasattr(data, "get") else None)


def _a(occupant) -> str:
    """An occupant in words, with its article: ``an item frame hung on the
    block to its south, ...``, ``a hopper minecart, empty``; one read raw
    in its own words, which carry theirs."""
    text = occupant.describe()
    if occupant.raw:
        return text
    return f"{'an' if text[:1] in 'aeiou' else 'a'} {text}"


def _rests(occupant) -> str:
    """How an occupant takes its cell: a frame hangs in it, a cart stands
    in it."""
    return "hangs" if occupant.hangs else "stands"


def _entity_word(occupant) -> str:
    """What an occupant is, with no article: ``item frame``, ``glow item
    frame``, ``hopper minecart``."""
    return noun(occupant.kind).split(" ", 1)[1]


def _called(ident: str) -> str:
    """An entity in a complaint, by its id, after ``a``; one that names no
    type as that."""
    return f"a {ident}" if ident else "an entity naming no type"


def _delivery_sinks(placed) -> frozenset:
    """The world cells of the sinks of each item net (``world_nets()``,
    kind ``items``) of the placed circuit ``placed`` that starts at the
    hopper under a stop of one of its tracks (``world_tracks()``): the net
    a cart's load is delivered into. What they hold is play -- a cart may
    have brought them any part of its load -- and is not compared; the
    containers its route runs through, a sorter's filters and gates among
    them, are, as every block entity is. Empty for a circuit with no such
    net."""
    unders = {(x, y - 1, z) for track in placed.world_tracks()
              for x, y, z in track.stops}
    if not unders:
        return frozenset()
    return frozenset(sink for net in placed.world_nets()
                     if net.kind == "items" and unders & set(net.sources)
                     for sink in net.sinks)


def _kinds(occupant) -> dict:
    """``{stack of one: count}``: what a cart holds, each kind of stack --
    its item and its components, its count set aside -- and how many of
    it, in all its slots."""
    held: dict = {}
    for _, stack in occupant.items:
        kind = stack.with_count(1)
        held[kind] = held.get(kind, 0) + stack.count
    return held


def _delivered(occupant, found) -> tuple | None:
    """``(n, m)`` where the container cart ``found`` -- read back as the
    game reads it, of the same kind as ``occupant``, its rule's -- holds
    nothing its rule does not load and no more of any kind of stack than
    its rule loads, ``n`` the items it holds and ``m`` those its rule
    loads; None where it is no such cart: a cart read raw, of another kind
    or with another ``enabled``, one holding a stranger's item, or more of
    one, each a complaint as before."""
    if (found.raw or occupant.raw or found.kind != occupant.kind
            or occupant.slots is None or found.enabled != occupant.enabled):
        return None
    loads = _kinds(occupant)
    holds = _kinds(found)
    if any(count > loads.get(kind, 0) for kind, count in holds.items()):
        return None
    return sum(holds.values()), sum(loads.values())


def _occupant_held(cell, occupant, being: _Being, save, dimension, how: str,
                   rule: str, *, on_rail: bool = False,
                   delivered: list | None = None) -> list:
    """The complaint, if any, that the entity ``being`` -- standing in
    ``cell`` as ``rule`` stands ``occupant`` there -- holds otherwise than
    the occupant, read at the DataVersion of what stores it
    (:func:`_entity_version`): with ``how`` ``"exact"``, its stored
    compound less its ``UUID``, which a paste mints, against the occupant
    rendered there at that version (``Occupant.nbt``), as a write leaves it
    -- a minecart on a rail with ``on_rail``, which the writer renders it
    with where its cell holds one of the circuit's rails;
    with ``"typed"``, ``Occupant.read`` of it against the occupant, what the
    game rewrites -- a frame's ``Rotation``, a cart's play state -- read as
    the game reads it.

    ``delivered``, a list, is given for a cart on its track: with
    ``"typed"``, a container cart there holding fewer of what its rule
    loads and nothing else (:func:`_delivered`) is no complaint, and the
    line ``"delivered: the cart at <cell> holds <n> of the <m> its rule
    loads"`` is appended to it -- none where it holds as many of each, in
    other slots."""
    kind = occupant.kind
    version = _entity_version(save, dimension, cell)
    if version is None:
        return [f"{cell}: the {kind} there is stored where no DataVersion is "
                f"recorded, so what it holds is not read"]
    if how == "exact":
        stored = TagCompound((key, value) for key, value in being.tag.items()
                             if key != "UUID")
        try:
            rendered = occupant.nbt(version, cell=cell, on_rail=on_rail)
        except (NBTError, TypeError) as error:
            return [f"{cell}: its {kind} holds what nothing here renders at "
                    f"DataVersion {version}: {error}"]
        if to_snbt(stored) == to_snbt(rendered):
            return []
        return [f"{cell}: its {kind} holds {to_snbt(stored)}, where {rule} "
                f"wrote {to_snbt(rendered)}"]
    try:
        found = Occupant.read(being.tag, version).occupant
    except (NBTError, TypeError) as error:
        return [f"{cell}: the {kind} there holds what this library does not "
                f"read at DataVersion {version}: {error}"]
    if found == occupant:
        return []
    if delivered is not None:
        held = _delivered(occupant, found)
        if held is not None:
            n, m = held
            if n < m:
                delivered.append(f"delivered: the cart at {cell} holds {n} "
                                 f"of the {m} its rule loads")
            return []
    return [f"{cell}: the {kind} there is {_a(found)}, where {rule} has "
            f"{_a(occupant)}"]


class _TrackCart(NamedTuple):
    """How a placed circuit's cart stands on its track, as check 9,
    ``verify`` and ``finish()`` read it: the world :class:`~.circuit.Track`,
    the rule's cart (an ``Occupant``), every entity of the cart's id whose
    ``Pos`` falls in a cell of one of the track's rails, in cell order and
    then in the order read, and the pose that makes, one of
    :data:`_CART_POSES`."""

    track: tuple
    occupant: object
    carts: tuple
    pose: str


#: The poses a track's cart is read in: ``"home"`` at rest in its rule's
#: stop, ``"other"`` at rest in its other stop, ``"mid"`` at rest on a
#: rail between them, ``"moving"`` with a ``Motion`` that is not zero,
#: ``"ridden"`` carrying a passenger, ``"none"`` where no cart of its id
#: stands on the track, and ``"many"`` where two or more do. At rest is
#: ``Motion`` zero and no passenger, and the cell its ``Pos`` falls in is
#: read, never where in the cell: a cart braked against its stop's end
#: block rests about half a block in, one at count 12 about 0.14 short of
#: it, and one whose far button was let go as it arrived off center
#: (group 10's facts 16 and 17), each at rest in its stop.
_CART_POSES = ("home", "other", "mid", "moving", "ridden", "none", "many")

#: What a cart away from both its stops, or not at rest in one, is doing,
#: by its pose, in the words check 9, ``verify`` and ``finish()`` say it.
_TRIP_WORDS = {"mid": "between its stops", "moving": "moving",
               "ridden": "carrying a passenger"}


def _still(tag) -> bool:
    """Whether a stored entity's ``Motion`` is zero: three numbers, each 0,
    or none stored, which the game loads as zero. Anything else -- a
    ``Motion`` that is no list of three numbers among it -- is not still,
    so a cart nothing here can read the motion of is never taken for one
    at rest."""
    motion = tag.get("Motion") if hasattr(tag, "get") else None
    if motion is None:
        return True
    try:
        values = [float(value) for value in motion]
    except (TypeError, ValueError):
        return False
    return len(values) == 3 and all(value == 0.0 for value in values)


def _ridden(tag) -> bool:
    """Whether a stored entity carries a passenger: a ``Passengers`` list
    holding one or more. A cart a player logged out riding is saved with
    the player and never here (``ServerPlayer.saveParentVehicle``), which
    the writer names as not judged."""
    riders = tag.get("Passengers") if hasattr(tag, "get") else None
    try:
        return riders is not None and len(riders) > 0
    except TypeError:
        return True


def _cart_pose(being: _Being, track) -> str:
    """The pose of the one cart ``being`` found on ``track``: ``"ridden"``,
    ``"moving"``, or at rest ``"home"``, ``"other"`` or ``"mid"`` by the
    cell its ``Pos`` falls in."""
    if _ridden(being.tag):
        return "ridden"
    if not _still(being.tag):
        return "moving"
    if being.cell == track.cart:
        return "home"
    if being.cell in track.stops:
        return "other"
    return "mid"


def _track_carts(placed, beings: dict) -> list:
    """A :class:`_TrackCart` for each track of the placed circuit
    ``placed`` (``world_tracks()``), in its order, read off ``beings``
    (:func:`_beings`): the entities of the track's cart's id standing on
    its rails, and the pose they make."""
    occupants = placed.world_entities()
    found = []
    for track in placed.world_tracks():
        occupant = occupants[track.cart]
        carts = tuple(being for cell in sorted(track.rails)
                      for being in beings.get(cell, ())
                      if being.ident == occupant.kind)
        if not carts:
            pose = "none"
        elif len(carts) > 1:
            pose = "many"
        else:
            pose = _cart_pose(carts[0], track)
        found.append(_TrackCart(track, occupant, carts, pose))
    return found


def _track_words(track) -> str:
    """A track in words, by its stops: ``its track from (a) to (b)``, or
    ``its track at (a)`` for a track of one rail."""
    if len(track.stops) == 1:
        return f"its track at {track.stops[0]}"
    return f"its track from {track.stops[0]} to {track.stops[1]}"


def _stops_words(track) -> str:
    """A track's stops in words: ``(a) or (b)``, or ``(a)`` alone."""
    return " or ".join(str(stop) for stop in track.stops)


def _cart_away(found: _TrackCart) -> str | None:
    """The line ``verify(at_rest=True)`` and ``finish()``'s
    ``machines_not_at_rest`` say of a track's one cart where it does not
    rest in its rule's stop -- ``"cart: at (..), its other stop"``, at rest
    and never a fault, or ``"cart: at (x, y, z), mid-trip -- <how>"`` --
    and None where it does, or where the track holds no cart or more than
    one, each a fault."""
    if found.pose == "other":
        return f"cart: at {found.carts[0].cell}, its other stop"
    if found.pose in _TRIP_WORDS:
        being = found.carts[0]
        return (f"cart: at {_at(*being.where)}, mid-trip -- "
                f"{_TRIP_WORDS[found.pose]}")
    return None


def _track_said(found: _TrackCart, rule: str) -> str | None:
    """The complaint, if any, that the track of ``found`` holds no cart of
    its id or more than one: ``"<rule cell>: no <id> stands on its track
    ..."`` and ``"<rule cell>: <n> <id> stand on its track ..."``, as the
    complaints of an entity's cell are opened. None for one cart, which
    stands wherever on the track it stands."""
    cell = found.track.cart
    kind = found.occupant.kind
    if found.pose == "none":
        return (f"{cell}: no {kind} stands on {_track_words(found.track)}, "
                f"where {rule} runs {_a(found.occupant)}")
    if found.pose == "many":
        where = ", ".join(_at(*being.where) for being in found.carts)
        return (f"{cell}: {len(found.carts)} {kind} stand on "
                f"{_track_words(found.track)}, at {where}, where {rule} runs "
                f"one")
    return None


def _occupants_said(placed, beings: dict, save, dimension, *, held=None,
                    strangers: bool, rule: str, away=None,
                    worked=frozenset()) -> list:
    """What stands in the claim of the placed circuit ``placed`` that is
    not as its rule says, entity by entity, as complaints in a total order:
    each occupant's cell sorted, then each entity the rule does not hold,
    by the cell it stands in and in the order read. ``beings`` is what
    stands there (:func:`_beings`), and ``rule`` names the rule in a
    complaint -- ``"the rule"`` or ``"the machine"``.

    Each occupant (``world_entities()``) has exactly one entity of its id
    standing in its cell -- the cell its ``Pos`` falls in -- and an item
    frame or a painting faces its way and is hung by its ``block_pos`` in
    that very cell, since a comparator reads a frame only alone and the
    game hangs either where its ``block_pos`` says. Where ``held``
    (``{cell: how}``) names the cell, what it holds is compared too, ``"exact"`` or ``"typed"``
    (:func:`_occupant_held`). With ``strangers``, every other entity in the
    claim is a complaint: one the rule does not hold.

    A cart on a track (``world_tracks()``) is read off the whole track
    (:func:`_track_carts`), never its rule's cell alone: one cart of its id
    on the track's rails is the machine's, wherever on the track it stands,
    held where ``held`` names its rule's cell as it stands in the cell its
    ``Pos`` falls in -- but for one carrying a passenger, mid-trip, whose
    rider is play -- and never a stranger; no cart there, or more than
    one, is a complaint (:func:`_track_said`). Where it does not rest in
    its rule's stop -- at rest in the other, or mid-trip -- the line
    :func:`_cart_away` gives is appended to ``away``, a list, where one is
    given: never a complaint here. A container cart there holding fewer
    of what its rule loads and nothing else is at rest whatever it holds
    of it, where ``held`` names its cell ``"typed"``: where it holds fewer,
    the line ``"delivered: the cart at <cell> holds <n> of the <m> its
    rule loads"`` is appended to ``away`` after its pose's
    (:func:`_occupant_held`); a stranger's item, or more of one, is a
    complaint. A villager's cell holding no villager
    is the complaint ``"stall: <cell> holds no villager"``, and holding more
    than one ``"stall: <cell> holds <n> villagers, where <rule> has one"``;
    one villager there is the stall's by its entity id alone, a baby
    (``Age`` below 0) as much as a grown one, as the writer leaves it.

    A bin's cart (``world_bins()``) holds play, the harvest it gathers:
    where ``held`` names its cell ``"typed"`` what it holds is not
    compared, and only ``"exact"``, the read-back right after the write,
    compares it. An animal standing in a pen (``world_pens()``) of the
    kind the pen holds is the owner's stock (:func:`_penned_beings`):
    never a stranger, and never held to anything. Nor is one of ``worked``,
    the ``id`` of each entity the machine's own work has caught or left
    there (:func:`_worked_beings`)."""
    complaints: list = []
    occupants = placed.world_entities()
    blocks = placed.world_cells()
    held = held or {}
    tracked = {found.track.cart: found
               for found in _track_carts(placed, beings)}
    carted = {id(being) for found in tracked.values()
              for being in found.carts}
    # A bin's cart holds play, the harvest it gathers: read back, never
    # compared to what was written (but right after the write, "exact").
    bins = set(placed.world_bins())
    # The owner's stock in its pens: never a stranger, never held.
    carted |= _penned_beings(placed, beings)
    carted |= worked
    for cell in sorted(occupants):
        occupant = occupants[cell]
        kind = occupant.kind
        found = tracked.get(cell)
        if found is not None:
            said = _track_said(found, rule)
            if said is not None:
                complaints.append(said)
                continue
            line = _cart_away(found)
            if line is not None and away is not None:
                away.append(line)
            how = held.get(cell)
            if how == "typed" and cell in bins:
                how = None
            # A cart carrying a passenger is mid-trip, which its line says;
            # its rider is play no reading of a cart's holds reads.
            if how is not None and found.pose != "ridden":
                being = found.carts[0]
                lines: list = []
                complaints += _occupant_held(being.cell, occupant, being,
                                             save, dimension, how, rule,
                                             on_rail=being.cell in blocks,
                                             delivered=lines)
                if away is not None:
                    away += lines
            continue
        mine = [being for being in beings.get(cell, ()) if being.ident == kind]
        if not mine:
            if occupant.villager_type is not None:
                complaints.append(f"stall: {cell} holds no villager")
            else:
                complaints.append(f"{cell}: no {kind} stands there, where "
                                  f"{rule} {_rests(occupant)} {_a(occupant)}")
            continue
        if len(mine) > 1:
            if occupant.villager_type is not None:
                complaints.append(f"stall: {cell} holds {len(mine)} "
                                  f"villagers, where {rule} has one")
            else:
                complaints.append(f"{cell}: {len(mine)} {kind} stand there, "
                                  f"where {rule} has one")
            continue
        being = mine[0]
        if occupant.hangs:
            faces = _faces(being.tag, being.ident)
            if faces != occupant.facing:
                complaints.append(
                    f"{cell}: the {kind} there faces "
                    f"{faces or 'no way the game reads'}, where {rule} has it "
                    f"face {occupant.facing}")
                continue
            hung = _hung_in(being.tag)
            if hung != cell:
                where = (hung if hung is not None
                         else "no cell its block_pos names")
                complaints.append(f"{cell}: the {kind} there hangs in "
                                  f"{where}, where {rule} hangs it in {cell}")
                continue
        how = held.get(cell)
        if how is not None:
            complaints += _occupant_held(cell, occupant, being, save,
                                         dimension, how, rule,
                                         on_rail=cell in blocks)
    if strangers:
        for cell in sorted(beings):
            occupant = occupants.get(cell)
            for being in beings[cell]:
                if id(being) in carted or (occupant is not None
                                           and being.ident == occupant.kind):
                    continue
                complaints.append(f"{_at(*being.where)}: "
                                  f"{_called(being.ident)} stands in the "
                                  f"machine's claim, which its rule does not "
                                  f"hold")
    return complaints


def verify(circuit, save, *, overlay=None, block_entities=None, entities=(),
           dimension=None, at_rest=False, signals=False,
           motion=False) -> list[str]:
    """Circuit.verify's body.

    Every reason the placed ``circuit`` does not stand as its rule says,
    against ``save`` or, with ``overlay``, that plan laid over it -- its
    ``block_entities`` and ``entities`` beside it, as :func:`signal_check`
    takes them -- every block read as the game loads it (``PlanView``):

    * each cell of ``world_cells()`` holds the block planned there:
      ``_same_crown`` with ``at_rest=True``, ``_same_standing`` with
      :func:`played` with ``at_rest=False``; a cell with nothing to read --
      its chunk not generated or not readable, or ``y`` outside the world
      -- says so;
    * a cell whose block keeps a block entity holds one of its type, and
      with ``at_rest=True`` one holding what the rule's holds
      (``world_block_entities()``): ``Contents.read`` of it, at the
      DataVersion of the chunk it is stored in, equal to the rule's value --
      a hopper's ``TransferCooldown`` among what is compared, which the
      rule writes at 0, what an idle hopper keeps. Play moves items, so
      with ``at_rest=False`` what a container holds is not compared; and a
      block entity this library reads raw, or cannot read, holds other
      contents than the rule's;
    * each declared stroke is read by its pose (:func:`stroke_poses`): at
      rest, or neither, its cells are compared as every cell is; out, its
      cells are not compared with the rest, and with ``at_rest=True`` it
      is one complaint, ``"stroke '<name>': not at rest -- the <piston> at
      <cell> stands with its arm out"``; moving, its blocks must be
      conserved -- over its cells the blocks standing and those the moving
      pistons there carry, each carried block read by its block entity's
      ``blockState`` alone, exactly one base, at most one arm and the
      blocks it moves, each once, every other cell empty -- a complaint in
      either mode where they are not, or where a moving piston keeps no
      block entity saying what it carries, and with ``at_rest=True`` one
      saying it is mid-stroke where they are. A piston with no stroke is
      compared cell by cell, its ``extended`` a property play moves;
    * a flying machine -- a circuit declaring flights -- is read by the
      whole pose its engine stands in (:func:`flight_poses`): in a pose of
      a flight, its cells and its volume are not compared with the rest,
      and with ``at_rest=True`` it is one complaint, ``"flight '<name>':
      not at rest -- the engine stands <k> blocks out along '<name>'"``;
      moving, or in no pose, one line says so before every other
      complaint, and its cells are compared with the rest as every cell
      is. One home again at the last pose of the last flight of its chain,
      where that pose is the rest less the charges its flights spend
      (:func:`_spent_rest`), is at rest but for its charge: its cells are
      compared as at rest, and each spent charge's cell found empty is no
      complaint -- with ``at_rest=True`` one line in its place in the
      order, ``"spent: <cell> is empty, where its rule hangs its
      charge"``, and with ``at_rest=False`` nothing. At rest means its
      levers off too, as for every machine: a dock lever a sortie has left
      thrown is its own complaint with ``at_rest=True``, as it is of an
      engine home again whole;
    * each ``world_volume()`` cell is empty, but one of a stroke found out
      or moving, or of an engine in a pose of a flight, and each
      ``world_expects()`` cell holds what it expects;
    * a cell of ``world_grows()`` -- read off ``circuit`` as it is given,
      since no growth travels in a schematic -- holding one of the blocks
      its rule lets grow there, where it would otherwise be a complaint (a
      volume cell a plant has grown into, a part's cell holding another
      block its rule lets stand there), is no complaint: with
      ``at_rest=True`` it is one line, ``"grown: <cell> holds <block>,
      which its rule lets grow there"``, in its place in the order, as a
      stroke found out is one line, and with ``at_rest=False`` nothing;
    * a crop's cell (``Part.crop``) found empty, the row after a harvest,
      is no complaint either: with ``at_rest=True`` it is one line, ``"cut:
      <cell> is empty, where its rule plants <plant>"``, and with
      ``at_rest=False`` nothing; its plant at another age is a growth, the
      line above. A sapling's cell (``Part.sapling``) is read the same way:
      empty, its tree felled, the ``cut:`` line naming the sapling, and
      holding its tree's log, or the sapling at its next stage, a growth;
    * a turf's cell (``Part.turf``) found dirt, the other block of its pair
      (``parts._turf_rests``), the turf a sheep has bitten, is no complaint
      either: with ``at_rest=True`` it is one line, ``"bitten: <cell> is
      dirt, where its rule lays grass"``, and with ``at_rest=False``
      nothing;
    * each cell an entity of the rule stands or hangs in
      (``world_entities()``) holds no block, and exactly one entity of its
      id stands there, by the cell its ``Pos`` falls in -- an item frame
      facing its way and hung there by its ``block_pos`` -- and with
      ``at_rest=True`` one holding what the rule's holds: ``Occupant.read``
      of it, at the DataVersion of the entity chunk that stores it, equal
      to the rule's occupant, what the game rewrites -- a frame's
      ``Rotation``, a cart's motion, its footing and where in its cell it
      stands -- read as the game reads it. Play moves items, so with
      ``at_rest=False`` what an entity holds is not compared; and with
      ``at_rest=True`` an entity standing in the claim that the rule does
      not hold -- an item, a mob, a cart of nobody's -- is a complaint. A
      villager in its stall is at rest whatever it holds -- its type, its
      profession, its trades, where in the cell it stands -- since the
      writer leaves any villager it finds there, so what it holds is never
      compared, and a baby (``Age`` below 0) is the stall's villager as
      much as a grown one; its cell holding none is ``"stall: <cell> holds
      no villager"``, and more than one ``"stall: <cell> holds <n>
      villagers, where the rule has one"``. An animal standing in a pen
      (``world_pens()``) of the kind the pen holds is the owner's stock,
      never a complaint in either mode, and what a bin's cart
      (``world_bins()``) holds is play, never compared. Nor, for a circuit
      that catches monsters (``world_catches()``) and no other, is a
      monster, or one of its quarry, in a catch, or a loose item, an arrow,
      an orb or a bat in a cell of the claim that stands as the rule has it:
      the farm at work
      (:func:`_at_work`);
    * each cell a spawner must stand in (``world_spawners()``) holds one of
      a kind the circuit names, in either mode (:func:`_spawner_faults`);
    * a cart on a track (``world_tracks()``) is read off the whole track,
      by the cell its ``Pos`` falls in and never where in that cell: one
      cart of its id at rest -- ``Motion`` zero, no passenger -- in its
      rule's stop is at rest; at rest in its other stop it is at rest too,
      and with ``at_rest=True`` one line, ``"cart: at <cell>, its other
      stop"``; anywhere else on the track, moving or carrying a passenger
      it is mid-trip, and with ``at_rest=True`` one line, ``"cart: at (x,
      y, z), mid-trip -- <how>"``; with ``at_rest=False`` neither is
      anything. No cart of its id on the track, or more than one, is a
      complaint in either mode, opened by its rule's cell. With
      ``at_rest=True`` a container cart there holding nothing its rule
      does not load, and no more of any item than its rule loads, is at
      rest whatever it holds of them: where it holds fewer, one line after
      its pose's, ``"delivered: the cart at <cell> holds <n> of the <m> its
      rule loads"``; a stranger's item, or more of one, is a complaint as
      before. The net it delivers into is the item net that starts at the
      hopper under a stop of its track (:func:`_delivery_sinks`): what
      that net's sinks hold is play and is not compared, while every
      container its route runs through -- a filter, a gate -- is;
    * with ``signals=True``, each fault of :func:`signal_check` over the
      world and ``overlay``, and each entry it did not judge, as ``"not
      judged: ..."``;
    * with ``motion=True``, each fault of :func:`motion_check` over the
      world and ``overlay``, then each entry it did not judge, the same
      way.

    In a total order: a flying machine's line where it is moving or in no
    pose, the cells sorted, each cell's complaints together, then each
    stroke found out or moving, by name, and an engine in a pose of a
    flight, the volume, the expects, the spawners, the
    entities' cells sorted, the entities the rule does not hold, each
    track's cart line in track order, the signals and the motion. An
    unplaced circuit, and a flag that is no bool, are an ``NBTError``;
    entity storage in the claim's box that cannot be read raises its
    ``NBTError``, and with ``at_rest=True`` so does what stores an entity
    of the rule, where what it holds is read at that storage's DataVersion
    and it cannot be read (:func:`_entity_version`)."""
    _flag(at_rest, "at_rest=")
    _flag(signals, "signals=")
    _flag(motion, "motion=")
    planned = circuit.world_cells()
    contents = circuit.world_block_entities()
    grows = circuit.world_grows()
    crops = _crops(circuit)
    turfs = _turfs(circuit)
    sinks = _delivery_sinks(circuit)
    spent: frozenset = frozenset()
    view = PlanView.over(save, overlay=overlay, block_entities=block_entities,
                         entities=entities, dimension=dimension)
    complaints: list[str] = []

    def grown(cell, found) -> bool:
        """Whether ``found`` at ``cell`` is what the rule lets grow there,
        said once with ``at_rest=True``."""
        if found.name not in grows.get(cell, ()):
            return False
        if at_rest:
            complaints.append(f"grown: {cell} holds {found}, which its rule "
                              f"lets grow there")
        return True

    def read(cell):
        """The block at ``cell``, or a complaint that there is nothing to
        read there."""
        found = view.state(cell)
        if found is None:
            return None, (f"{cell}: nothing to read -- "
                          f"{view.why(cell) or 'it could not be read'}")
        if not view.written(cell) and save.get_block(
                *cell, dimension=dimension) is None:
            return None, f"{cell}: nothing to read -- y is outside the world"
        return found, None

    # Each declared stroke by its pose: one out, or moving, is compared as
    # a stroke stands, never cell by cell against the rest.
    moved: set = set()
    posed: list = []
    poses = stroke_poses(circuit, view) if circuit.strokes else {}
    for stroke in circuit.world_strokes():
        pose, at = poses[stroke.name]
        if pose not in ("out", "moving"):
            continue
        moved.update(circuit.world_stroke_cells(stroke.name))
        if pose == "out":
            if at_rest:
                posed.append(f"stroke {stroke.name!r}: not at rest -- the "
                             f"{_noun(planned[stroke.piston].name)} at "
                             f"{stroke.piston} stands with its arm out")
            continue
        said = _conserved(circuit, stroke, view)
        posed += said
        if at_rest and not said:
            posed.append(f"stroke {stroke.name!r}: not at rest -- "
                         f"mid-stroke, a moving piston at {at}")

    # A flying machine by the whole pose its engine stands in: one found in
    # a pose of a flight is no complaint, and its cells are not compared
    # with the rest; one found moving or in no pose has its cells compared
    # with the rest, after a line saying so.
    if circuit.flights:
        flown, at = flight_poses(circuit, view)
        kind = _flight_kind((flown, at))
        if kind == "moving":
            complaints.append(f"its flights: mid-flight, a moving piston at "
                              f"{at}; its cells against its rest follow")
        elif kind == "neither":
            complaints.append(f"its flights: in no pose -- {at} holds "
                              f"{_found_words(view.state(at))}, which is "
                              f"neither its rest nor any pose of its "
                              f"flights; its cells against its rest follow")
        elif kind == "flight":
            # Home again with its charge spent: at rest but for the charge,
            # its cells compared as at rest and the charge's said in its
            # place, as a crop's cell after a harvest is.
            spent = frozenset(_spent_rest(circuit, (flown, at)))
            if not spent:
                moved.update(planned)
                moved.update(circuit.world_volume())
                if at_rest:
                    posed.append(f"flight {flown!r}: not at rest -- the "
                                 f"engine stands {_blocks(at)} out along "
                                 f"{flown!r}")

    for cell in sorted(planned):
        if cell in moved:
            continue
        want = planned[cell]
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif cell in crops and _empty(found):
            if at_rest:
                complaints.append(_cut_line(cell, crops[cell]))
        elif (cell in turfs and found.name == _BITTEN
              and _turf_rests(found)):
            # Turf a sheep has bitten: at rest, and laid again as grass.
            if at_rest:
                complaints.append(_bitten_line(cell))
        elif cell in spent and _empty(found):
            if at_rest:
                complaints.append(f"spent: {cell} is empty, where its rule "
                                  f"hangs its charge")
        elif not (_same_crown(found, want) if at_rest
                  else _same_standing(found, want, played(want.name))):
            if not grown(cell, found):
                complaints.append(f"{cell}: holds {found}, where the rule "
                                  f"has {want}")
        else:
            keeps = block_entity_of(want.name)
            if keeps is not None:
                tile = view.block_entity(cell)
                if tile is None or _type_of(tile) != keeps[0]:
                    complaints.append(f"{cell}: {found} holds no {keeps[0]} "
                                      f"block entity, which its rule keeps "
                                      f"there")
                elif at_rest and cell in contents and cell not in sinks:
                    # What a delivery net's sinks hold is play.
                    complaints += _contents_said(cell, want, tile,
                                                 contents[cell],
                                                 view.chunk_version(cell))

    complaints += posed

    for cell, kind in sorted(circuit.world_volume().items()):
        if cell in moved:
            continue
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not _empty(found) and not grown(cell, found):
            complaints.append(f"{cell}: holds {found}, in the space the "
                              f"machine keeps clear ({kind})")

    for cell, want in sorted(circuit.world_expects().items()):
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not _state_matches(found, want):
            complaints.append(f"{cell}: holds {found}, where the machine "
                              f"expects {want}")

    complaints += _spawner_faults(circuit, save, dimension, view)

    occupants = circuit.world_entities()
    for cell in sorted(occupants):
        if cell in planned:
            # A cart on its rail, whose cell holds the rail, compared above.
            continue
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not _empty(found):
            complaints.append(f"{cell}: holds {found}, where the rule's "
                              f"{_entity_word(occupants[cell])} "
                              f"{_rests(occupants[cell])}")
    if occupants or at_rest:
        # A villager in its stall is at rest whatever it holds: the writer
        # leaves any villager it finds there, of any type or profession.
        held = ({cell: "typed" for cell, occupant in occupants.items()
                 if occupant.villager_type is None} if at_rest else None)
        away: list = []
        beings = _beings(view, circuit)
        caught, left = _worked_beings(circuit, beings, view)
        complaints += _occupants_said(circuit, beings, save, dimension,
                                      held=held, strangers=at_rest,
                                      rule="the rule", away=away,
                                      worked=caught | left)
        if at_rest:
            complaints += away

    if signals:
        check = signal_check(circuit, save, overlay=overlay,
                             block_entities=block_entities, entities=entities,
                             dimension=dimension)
        complaints += [str(fault) for fault in check.faults]
        complaints += [f"not judged: {entry}" for entry in check.unjudged]
    if motion:
        moves = motion_check(circuit, save, overlay=overlay,
                             block_entities=block_entities, entities=entities,
                             dimension=dimension)
        complaints += list(moves.faults)
        complaints += [f"not judged: {entry}" for entry in moves.unjudged]
    return complaints


def _carried(view, cell) -> tuple:
    """``(state, complaint)``: the block the moving piston at ``cell``
    carries, by its block entity's ``blockState`` alone, read as a palette
    entry is (``BlockState.from_nbt``) and as the game loads it -- a base,
    an arm or a moved block, whatever its ``source`` says -- or None and
    why it cannot be said."""
    tile = view.block_entity(cell)
    if tile is None or _type_of(tile) != _CARRIER:
        return None, (f"{cell}: a moving piston with no {_CARRIER} block "
                      f"entity to say what it carries")
    try:
        carried = loads_as(BlockState.from_nbt(tile["blockState"]))
    except (KeyError, NBTError, TypeError, ValueError,
            AttributeError) as error:
        return None, (f"{cell}: the moving piston there says nothing this "
                      f"library reads of what it carries: {error}")
    return carried, None


def _conserved(circuit, stroke, view) -> list:
    """The complaints, if any, that stroke ``stroke`` of the placed
    ``circuit``, found mid-stroke in ``view``, has not kept its blocks:
    over the cells it touches, the blocks standing and the blocks the
    moving pistons there carry (:func:`_carried`) must be exactly one base
    -- its piston's block, facing its way, standing or carried -- at most
    one arm, standing or carried, and the blocks it moves, each once, as
    each may stand in play (``_same_standing`` with :func:`played`); every
    other cell empty. A moving piston whose carried block cannot be read is
    a complaint of its own."""
    rest = circuit.world_cells()
    base = rest[stroke.piston]
    side = _side(base)
    complaints: list = []
    held: list = []
    for cell in circuit.world_stroke_cells(stroke.name):
        found = view.state(cell)
        if found is None:
            complaints.append(f"{cell}: nothing to read -- "
                              f"{view.why(cell) or 'it could not be read'}")
            continue
        if _MOVING in classes_of(found.name):
            found, why = _carried(view, cell)
            if why is not None:
                complaints.append(why)
                continue
        if not _empty(found):
            held.append(found)
    if complaints:
        return complaints
    bases = [state for state in held
             if state.name == base.name and _side(state) == side]
    arms = [state for state in held if state.name == _motion.ARM]
    others = [state for state in held
              if not any(state is each for each in bases[:1] + arms[:1])]
    want = [rest[cell] for cell in stroke.moves]
    left = list(others)
    kept = len(bases) >= 1 and len(arms) <= 1
    for state in want:
        match = next((each for each in left
                      if _same_standing(each, state, played(state.name))),
                     None)
        if match is None:
            kept = False
            break
        left.remove(match)
    if kept and not left:
        return []
    holds = ", ".join(str(state) for state in held) or "nothing"
    moves = ", ".join(str(state) for state in want) or "nothing else"
    return [f"stroke {stroke.name!r}: mid-stroke, and the cells it moves hold "
            f"{holds}, where its rule moves {base}, at most its arm, and "
            f"{moves}"]
