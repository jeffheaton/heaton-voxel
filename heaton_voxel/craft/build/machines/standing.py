"""How a machine stands: the properties play may move, the signal check, and
``verify``.

A machine is written at rest (D6), and then played: a lever is pulled, the
dust powers up, a lamp lights. So a cell a rule laid is the cell it laid
-- by :func:`~heaton_voxel.craft.build._common._same_standing` -- apart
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

   a chunk within reach that is not generated, or not finished, is a
   fault too -- what will stand there is not known -- and so is a block
   id the game does not have within two blocks of the machine, which a
   modded world may load as something else;
2. **rest** -- every cell of the five families the model knows (dust, a
   repeater, a torch, a lamp, a lever) as its next update leaves it
   (:func:`~heaton_voxel.craft.redstone.rest_state`);
3. **the declared nets** -- each sink of each net reached from its levers
   (:func:`~heaton_voxel.craft.redstone.unreached`).

Whatever it could not judge -- a part outside the five families, a sink
it cannot read, a net's least strength, a circuit that declares no net --
it names, and never as a fault: what an unjudged entry costs is the
caller's to say, which is a fault unless the game has run the layout.

:func:`verify` is ``Circuit.verify``'s body: every reason a placed
circuit does not stand as its rule says, as complaints.

Nothing here writes, and nothing imports ``circuit.py``: a circuit is read
by what it answers, so the circuit module can import this one.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from typing import NamedTuple

from ....blocks import AIR_BLOCKS
from ....nbt import NBTError
from ..._plan import PlanView, loads_as, read_overlay
from ...block_facts import (block_entity_of, classes_of, facts, family_of,
                            footing, holds_fluid, holds_water, mechanics)
from ...errors import Refused
from ...light import MELT_ICE, MELT_SNOW
from ...redstone import (OPPOSITE, SIDES, STEP, considered, rest_state,
                         unreached)
from ...survey import _fragile, contained, unsupported
from .._common import (_empty, _same_crown, _same_standing, _spill,
                       _state_matches)
from . import proven

__all__ = ["SignalCheck", "played", "signal_check", "verify"]

#: (block id, property) -> why: properties the game changes in play that
#: no vendored scenario has changed yet. A test fails an entry once
#: proven.PLAYED lists it (stale), and fails one naming a property its
#: block does not have.
_PLAY_CHOICES = {
    ("minecraft:redstone_torch", "lit"):
        "a torch goes out while the block it stands on is powered, and "
        "comes back on when it is not (RedstoneTorchBlock.tick)",
    ("minecraft:redstone_wall_torch", "lit"):
        "the same, for the block it hangs on (RedstoneWallTorchBlock)",
    ("minecraft:repeater", "locked"):
        "a repeater locks while a diode powers its side "
        "(RepeaterBlock.updateShape, isLocked)",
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


def _surroundings(planned: dict, claim, round_: _Round, spill) -> list:
    """The surroundings rule over the machine whose blocks are ``planned``
    (``{world cell: state}``) and whose claim is ``claim``: its faults, as
    strings."""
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
    return round_.chunk_faults() + faults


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


def _experimental(view) -> None:
    if view.experimental:
        raise Refused("the world enables the redstone_experiments pack, whose "
                      "wire the game's test server does not run and nothing "
                      "here models: its signals are not judged")


def signal_check(placed, save, *, overlay=None, dimension=None,
                 spill=()) -> SignalCheck:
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
    The view is ``PlanView.over(save, overlay=overlay,
    dimension=dimension)``, so every block is read as the game loads it.

    Three parts, in order (the module docstring has each): the
    surroundings rule, whose faults are strings; rest, a ``RestFault`` for
    each machine cell its next update would change; and the declared nets,
    a ``Finding`` for each sink no lever of its net reaches. ``unjudged``
    names, as ``"<cell or aspect>: <why>"``, each machine cell the rest
    rule does not judge, each sink, source or net it could not try, each
    net's least strength (``level``), which is not judged, and a circuit
    with no declared net. ``judged`` names the parts that judged
    something.

    Refused for a world that enables the experimental redstone, before
    anything is judged; an unreadable chunk raises its ``NBTError``."""
    spill = frozenset(_spill(spill, "spill="))
    planned = placed.world_cells()
    claim = frozenset(placed.claim())
    nets = placed.world_nets()
    view = PlanView.over(save, overlay=overlay, dimension=dimension)
    _experimental(view)
    round_ = _Round(view, save, dimension, read_overlay(overlay))
    faults = _surroundings(planned, claim, round_, spill)

    cells = sorted(planned)
    rest = rest_state(view, cells)
    faults += list(rest.faults)
    unjudged = [f"{entry.cell}: {entry.reason}" if entry.block is None
                else f"{entry.cell} {entry.block}: {entry.reason}"
                for entry in rest.unjudged]

    triples = [(net.name, net.sources, net.sinks) for net in nets]
    findings = unreached(view, triples, cells=cells) if triples else []
    faults += [finding for finding in findings if finding.kind == "unreached"]
    unjudged += [f"net {finding.net}: {finding.cell}: {finding.reason}"
                 for finding in findings if finding.kind != "unreached"]
    unjudged += [f"net {net.name}: the strength its sinks reach (at least "
                 f"{net.level}) is not judged"
                 for net in nets if net.level is not None]
    if not nets:
        unjudged.append("declared nets: none, so what reaches what is not "
                        "judged")
    judged = ("surroundings",) + (("rest",) if rest.judged else ()) \
        + (("declared nets",) if nets else ())
    return SignalCheck(tuple(faults), tuple(unjudged), judged)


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


def verify(circuit, save, *, overlay=None, dimension=None, at_rest=False,
           signals=False) -> list[str]:
    """Circuit.verify's body.

    Every reason the placed ``circuit`` does not stand as its rule says,
    against ``save`` or, with ``overlay``, that plan laid over it, every
    block read as the game loads it (``PlanView``):

    * each cell of ``world_cells()`` holds the block planned there:
      ``_same_crown`` with ``at_rest=True``, ``_same_standing`` with
      :func:`played` with ``at_rest=False``; a cell with nothing to read --
      its chunk not generated or not readable, or ``y`` outside the world
      -- says so;
    * a cell whose block keeps a block entity holds one of its type;
    * a piston, its arm or a moving piston is a complaint of its own:
      motion is not judged yet, and an aspect nothing judged is never
      passed over in silence;
    * each ``world_volume()`` cell is empty, and each ``world_expects()``
      cell holds what it expects;
    * with ``signals=True``, each fault of :func:`signal_check` over the
      world and ``overlay``, and each entry it did not judge, as ``"not
      judged: ..."``.

    In a total order: cells sorted, each cell's complaints together, then
    the volume, the expects and the signals. An unplaced circuit, and a
    flag that is no bool, are an ``NBTError``."""
    _flag(at_rest, "at_rest=")
    _flag(signals, "signals=")
    planned = circuit.world_cells()
    view = PlanView.over(save, overlay=overlay, dimension=dimension)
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

    if signals:
        check = signal_check(circuit, save, overlay=overlay,
                             dimension=dimension)
        complaints += [str(fault) for fault in check.faults]
        complaints += [f"not judged: {entry}" for entry in check.unjudged]
    return complaints
