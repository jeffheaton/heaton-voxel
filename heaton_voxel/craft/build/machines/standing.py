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
     stands only until an update reaches it;
   * no sculk sensor hears a control a player uses -- a lever, a button
     or a pressure plate, each of which sends a vibration when it is used
     -- from within its hearing, 8 blocks, or 16 for a calibrated one:
     it answers with a signal of its own, past the two blocks the skin
     reaches;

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
   a dispenser) and the containers it judges at rest (a chest, a barrel,
   a furnace, a smoker, a blast furnace) as its next update leaves it
   (:func:`~heaton_voxel.craft.redstone.rest_state`), each block entity as
   the plan stores it;
3. **the declared nets** -- each sink of each signal net reached from its
   levers (:func:`~heaton_voxel.craft.redstone.unreached`), and each sink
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

:func:`verify` is ``Circuit.verify``'s body: every reason a placed
circuit does not stand as its rule says, as complaints -- each of its
entities standing in its cell, one of its id and an item frame facing its
way, and with ``at_rest=True`` each block entity's contents and each
entity's among them, read as this library reads a stored block entity at
its chunk's DataVersion and a stored entity at its entity chunk's, and
every entity in its claim that its rule does not hold. The writer's own
check of what it wrote reads its entities through the same helpers
(:func:`_beings`, :func:`_occupants_said`).

Nothing here writes, and nothing imports ``circuit.py``: a circuit is read
by what it answers, so the circuit module can import this one.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from ....blocks import AIR_BLOCKS, LEGACY_ENTITY_STORAGE_DATA_VERSION
from ....nbt import NBTError, TagCompound, TagIntArray
from ....snbt import to_snbt
from ... import item_registry
from ..._plan import PlanView, loads_as, read_overlay
from ...block_facts import (analog_of, block_entity_of, classes_of, facts,
                            family_of, footing, holds_fluid, holds_water,
                            mechanics)
from ...contents import FACINGS, Contents, Occupant, noun
from ...errors import Refused
from ...light import MELT_ICE, MELT_SNOW
from ...redstone import (OPPOSITE, SIDES, STEP, considered, rest_state,
                         unreached, unreached_items)
from ...survey import _fragile, contained, unsupported
from .._common import (_empty, _same_crown, _same_standing, _spill,
                       _state_matches)
from . import proven

__all__ = ["SignalCheck", "played", "signal_check", "verify"]

#: (block id, property) -> why: properties the game changes in play that
#: no vendored scenario has changed yet. A test fails an entry once
#: proven.PLAYED lists it (stale), and fails one naming a property its
#: block does not have. A hopper's ``enabled`` and a dropper's
#: ``triggered`` stood here until the vendored traces of the part rigs
#: showed the game changing each after its wake, and proven.PLAYED holds
#: them now. A dispenser's ``triggered``, a comparator's ``powered`` and a
#: furnace's ``lit`` stand: no rig's trace sees those cells change after
#: its wake, since each watches its control and what its part acts on, and
#: a furnace only as it is filled, before it lights.
_PLAY_CHOICES = {
    ("minecraft:redstone_torch", "lit"):
        "a torch goes out while the block it stands on is powered, and "
        "comes back on when it is not (RedstoneTorchBlock.tick)",
    ("minecraft:redstone_wall_torch", "lit"):
        "the same, for the block it hangs on (RedstoneWallTorchBlock)",
    ("minecraft:repeater", "locked"):
        "a repeater locks while a diode powers its side "
        "(RepeaterBlock.updateShape, isLocked)",
    ("minecraft:dispenser", "triggered"):
        "a dispenser is triggered while it is powered, and fires as it is "
        "(DispenserBlock.neighborChanged)",
    ("minecraft:comparator", "powered"):
        "a comparator is powered while it gives a signal "
        "(ComparatorBlock.refreshOutputState)",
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
    #: ``RestFault`` for each machine cell its next update would change,
    #: and a ``Finding`` for each declared sink no lever reaches. Never an
    #: entry it could not judge.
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
#: observer send none.
_HEARD = ("LeverBlock", "ButtonBlock", "BasePressurePlateBlock")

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
    # not keep within one goes.
    moving = [cell for cell in cells if considered(planned[cell])]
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
    found_at: dict = {}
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
                f"a shape update from {near} in play reaches {fault.cell}: "
                f"{fault.block} -- {fault.reason}")
    for cell in sorted({_plus(c, STEP[side]) for c in moving
                        for side in SIDES} - claim):
        if not round_.known(cell):
            continue
        found = round_.state(cell)
        if _empty(found) or _fragile(found.name):
            continue
        why = _not_kept(found, cell, round_)
        if why is not None:
            near, _ = _nearest(cell, moving)
            found_at.setdefault(cell, []).append(
                f"a shape update from {near} in play reaches {cell}: "
                f"{found} -- {why}")
    return [fault for cell in sorted(found_at) for fault in found_at[cell]]


def _not_kept(found, cell, round_: _Round) -> str | None:
    """Why the game may not keep ``found`` at ``cell`` past a shape update,
    by its generated footing, for a block ``survey.unsupported`` never
    looks at: None where it stands anywhere, where one side its footing
    names holds it, or where a side stands in a chunk not there to read,
    which that chunk's own fault says."""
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
        held = _held(round_.state(support), side, kind)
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
    a player uses -- a part of :data:`_HEARD`'s classes -- from within its
    hearing (:data:`_HEARS`), each chunk that hearing could reach read
    first. A fault each, as strings."""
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
            faults.append(f"{found} at {cell} hears the "
                          f"{_noun(planned[control].name)} at {control} "
                          f"when it is used, and answers what it hears "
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
    cell -- is the machine's own. Where an ``item_in`` port's face looks
    into a cell taken from, or an ``item_out`` port's into a cell put into
    or under a container, what stands there is the world the port meets:
    named, never a fault, and nothing is named where nothing stands. A
    cell in a chunk not there to read is the chunk's own fault, said
    once; entity storage that cannot be read raises its ``NBTError``."""
    occupants = placed.world_entities()
    owned = {(cell, occupant.kind) for cell, occupant in occupants.items()}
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
    low = tuple(min(cell[i] for cell in looked) - 1 for i in range(3))
    high = tuple(max(cell[i] for cell in looked) + 1 for i in range(3))
    beings = []
    for ident, x, y, z, tag in round_.view.entities(low, high):
        at = (math.floor(x), math.floor(y), math.floor(z))
        if (at, ident) not in owned:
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

    Three parts, in order (the module docstring has each): the
    surroundings rule, whose faults are strings; rest, a ``RestFault`` for
    each machine cell its next update would change; and the declared nets,
    a ``Finding`` for each sink no lever of its signal net reaches, and
    for each fault of its items nets (``redstone.unreached_items``: a sink
    unreached, items that escape the machine or join it from the world, or
    are stranded). ``unjudged`` names, as ``"<cell or aspect>: <why>"``,
    the world each item port meets where something stands there, each
    machine cell the rest rule does not judge, each sink, source or route
    it could not try, each net's least strength (``level``), which is not
    judged, and a circuit that declares no net but holds something to
    drive one -- a signal source, or a ``power_in`` port. A hopper of an
    items net taking items out of the cell an ``item_in`` port meets the
    world by, or putting them into the one an ``item_out`` port does, is
    the port's: the world it meets is named there, as the surroundings
    rule names it, and never a fault. ``judged`` names the parts that
    judged something.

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
    unjudged = [f"{entry.cell}: {entry.reason}" if entry.block is None
                else f"{entry.cell} {entry.block}: {entry.reason}"
                for entry in rest.unjudged]

    signals = [(net.name, net.sources, net.sinks) for net in nets
               if net.kind != "items"]
    items = [(net.name, net.sources, net.sinks) for net in nets
             if net.kind == "items"]
    findings = unreached(view, signals, cells=cells) if signals else []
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


#: The classes whose blocks move other blocks, which nothing judges yet.
_MOVERS = ("PistonBaseBlock", "PistonHeadBlock", "MovingPistonBlock")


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


def _faces(tag) -> str | None:
    """The way a stored item frame faces by its ``Facing`` byte, as the
    game reads one (``Direction.LEGACY_ID_CODEC``: down 0, up 1, north 2,
    south 3, west 4, east 5), or None where it holds no such byte."""
    facing = tag.get("Facing") if hasattr(tag, "get") else None
    if (isinstance(facing, int) and not isinstance(facing, bool)
            and 0 <= facing < len(FACINGS)):
        return FACINGS[int(facing)]
    return None


def _hung_in(tag) -> tuple | None:
    """The cell a stored item frame's ``block_pos`` names -- where the game
    hangs it once loaded, when that is within 16 blocks of the cell its
    ``Pos`` falls in (``BlockAttachedEntity.readAdditionalSaveData``, javap
    26.3) -- or None where it names none as three whole numbers."""
    block = tag.get("block_pos") if hasattr(tag, "get") else None
    if isinstance(block, TagIntArray) and len(block) == 3:
        return (int(block[0]), int(block[1]), int(block[2]))
    return None


def _as_ruled(being: _Being, occupant) -> bool:
    """Whether ``being`` stands as its rule stands ``occupant`` in the
    cell it stands in, whatever it holds: of its id, and an item frame
    facing its way and hung by its ``block_pos`` in that very cell."""
    if being.ident != occupant.kind:
        return False
    if not occupant.hangs:
        return True
    return (_faces(being.tag) == occupant.facing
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


def _occupant_held(cell, occupant, being: _Being, save, dimension, how: str,
                   rule: str) -> list:
    """The complaint, if any, that the entity ``being`` -- standing in
    ``cell`` as ``rule`` stands ``occupant`` there -- holds otherwise than
    the occupant, read at the DataVersion of what stores it
    (:func:`_entity_version`): with ``how`` ``"exact"``, its stored
    compound less its ``UUID``, which a paste mints, against the occupant
    rendered there at that version (``Occupant.nbt``), as a write leaves it;
    with ``"typed"``, ``Occupant.read`` of it against the occupant, what the
    game rewrites -- a frame's ``Rotation``, a cart's play state -- read as
    the game reads it."""
    kind = occupant.kind
    version = _entity_version(save, dimension, cell)
    if version is None:
        return [f"{cell}: the {kind} there is stored where no DataVersion is "
                f"recorded, so what it holds is not read"]
    if how == "exact":
        stored = TagCompound((key, value) for key, value in being.tag.items()
                             if key != "UUID")
        try:
            rendered = occupant.nbt(version, cell=cell)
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
    return [f"{cell}: the {kind} there is {_a(found)}, where {rule} has "
            f"{_a(occupant)}"]


def _occupants_said(placed, beings: dict, save, dimension, *, held=None,
                    strangers: bool, rule: str) -> list:
    """What stands in the claim of the placed circuit ``placed`` that is
    not as its rule says, entity by entity, as complaints in a total order:
    each occupant's cell sorted, then each entity the rule does not hold,
    by the cell it stands in and in the order read. ``beings`` is what
    stands there (:func:`_beings`), and ``rule`` names the rule in a
    complaint -- ``"the rule"`` or ``"the machine"``.

    Each occupant (``world_entities()``) has exactly one entity of its id
    standing in its cell -- the cell its ``Pos`` falls in -- and an item
    frame faces its way and is hung by its ``block_pos`` in that very cell,
    since a comparator reads a frame only alone and the game hangs one
    where its ``block_pos`` says. Where ``held`` (``{cell: how}``) names
    the cell, what it holds is compared too, ``"exact"`` or ``"typed"``
    (:func:`_occupant_held`). With ``strangers``, every other entity in the
    claim is a complaint: one the rule does not hold."""
    complaints: list = []
    occupants = placed.world_entities()
    held = held or {}
    for cell in sorted(occupants):
        occupant = occupants[cell]
        kind = occupant.kind
        mine = [being for being in beings.get(cell, ()) if being.ident == kind]
        if not mine:
            complaints.append(f"{cell}: no {kind} stands there, where {rule} "
                              f"{_rests(occupant)} {_a(occupant)}")
            continue
        if len(mine) > 1:
            complaints.append(f"{cell}: {len(mine)} {kind} stand there, where "
                              f"{rule} has one")
            continue
        being = mine[0]
        if occupant.hangs:
            faces = _faces(being.tag)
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
                                         dimension, how, rule)
    if strangers:
        for cell in sorted(beings):
            occupant = occupants.get(cell)
            for being in beings[cell]:
                if occupant is not None and being.ident == occupant.kind:
                    continue
                complaints.append(f"{_at(*being.where)}: "
                                  f"{_called(being.ident)} stands in the "
                                  f"machine's claim, which its rule does not "
                                  f"hold")
    return complaints


def verify(circuit, save, *, overlay=None, block_entities=None, entities=(),
           dimension=None, at_rest=False, signals=False) -> list[str]:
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
    * a piston, its arm or a moving piston is a complaint of its own:
      motion is not judged yet, and an aspect nothing judged is never
      passed over in silence;
    * each ``world_volume()`` cell is empty, and each ``world_expects()``
      cell holds what it expects;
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
      not hold -- an item, a mob, a cart of nobody's -- is a complaint;
    * with ``signals=True``, each fault of :func:`signal_check` over the
      world and ``overlay``, and each entry it did not judge, as ``"not
      judged: ..."``.

    In a total order: cells sorted, each cell's complaints together, then
    the volume, the expects, the entities' cells sorted, the entities the
    rule does not hold and the signals. An unplaced circuit, and a flag
    that is no bool, are an ``NBTError``; entity storage in the claim's box
    that cannot be read raises its ``NBTError``, and with ``at_rest=True``
    so does what stores an entity of the rule, where what it holds is read
    at that storage's DataVersion and it cannot be read
    (:func:`_entity_version`)."""
    _flag(at_rest, "at_rest=")
    _flag(signals, "signals=")
    planned = circuit.world_cells()
    contents = circuit.world_block_entities()
    view = PlanView.over(save, overlay=overlay, block_entities=block_entities,
                         entities=entities, dimension=dimension)
    complaints: list[str] = []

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

    for cell in sorted(planned):
        want = planned[cell]
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not (_same_crown(found, want) if at_rest
                  else _same_standing(found, want, played(want.name))):
            complaints.append(f"{cell}: holds {found}, where the rule has "
                              f"{want}")
        else:
            keeps = block_entity_of(want.name)
            if keeps is not None:
                tile = view.block_entity(cell)
                if tile is None or _type_of(tile) != keeps[0]:
                    complaints.append(f"{cell}: {found} holds no {keeps[0]} "
                                      f"block entity, which its rule keeps "
                                      f"there")
                elif at_rest and cell in contents:
                    complaints += _contents_said(cell, want, tile,
                                                 contents[cell],
                                                 view.chunk_version(cell))
        if any(mover in classes_of(want.name) for mover in _MOVERS):
            complaints.append(f"{cell}: motion is not judged yet: the "
                              f"{_noun(want.name)} at {cell}")

    for cell, kind in sorted(circuit.world_volume().items()):
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not _empty(found):
            complaints.append(f"{cell}: holds {found}, in the space the "
                              f"machine keeps clear ({kind})")

    for cell, want in sorted(circuit.world_expects().items()):
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not _state_matches(found, want):
            complaints.append(f"{cell}: holds {found}, where the machine "
                              f"expects {want}")

    occupants = circuit.world_entities()
    for cell in sorted(occupants):
        found, nothing = read(cell)
        if nothing is not None:
            complaints.append(nothing)
        elif not _empty(found):
            complaints.append(f"{cell}: holds {found}, where the rule's "
                              f"{_entity_word(occupants[cell])} "
                              f"{_rests(occupants[cell])}")
    if occupants or at_rest:
        held = dict.fromkeys(occupants, "typed") if at_rest else None
        complaints += _occupants_said(circuit, _beings(view, circuit), save,
                                      dimension, held=held,
                                      strangers=at_rest, rule="the rule")

    if signals:
        check = signal_check(circuit, save, overlay=overlay,
                             block_entities=block_entities, entities=entities,
                             dimension=dimension)
        complaints += [str(fault) for fault in check.faults]
        complaints += [f"not judged: {entry}" for entry in check.unjudged]
    return complaints
