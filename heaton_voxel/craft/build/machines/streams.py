"""Streams: the machines that carry items on flowing water.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`ItemStream`, of the family ``streams``, which answers the
catalog's request "water streams, item elevators" for its stream; the lift
of that row is ``BubbleLift``'s (:mod:`.bubbles`) and ``DropperElevator``'s
(:mod:`.droppers`).

**Where the design came from.** A channel of flowing water carrying items
into a hopper is the long-standing water stream (the Minecraft Wiki's item
transportation tutorials), and its rules are the game's own:
``FlowingFluid.getNewLiquid`` and ``spread``, which give each cell its
level, ``EntityFluidInteraction.applyCurrentsTo``, which adds the
water's current (``FluidState.getFlow``) to an item's motion and so pushes
it along the flow, ``ItemEntity.setUnderwaterMovement``, which only keeps
it afloat, and ``Hopper.SUCK_AABB``, through which the hopper takes what floats
over it (javap 26.4). No grid was copied. Ours: the rows that step down a
block each, the one-cell fall under every row's last flow, so that every
unit is the same eight cells of water and the tiling one text at every
count; the source under a glass lid; the cheeks; the bed's five rows -- the
later track's group 12 design's (``later/group12/DESIGN.md`` 4.1), whose
prototype ran in the game before it was written (round 6,
``revise/proto/cases/final.py``, 2026-12-20).

**Its water is the game's.** A level alone does not say which layout of
sources made it, so no flow here is worked out: each is a
:meth:`~.parts.Part.stream`, whose state is the captured table's
(:mod:`.captured`) for the sources-only layout the game settled,
:meth:`ItemStream.sources` at one unit on stone, which ``python
tools/probe_machines.py --version 26.4 --family captures`` lays and lets
the game make the water of (:meth:`ItemStream.captures`). Until that run
has written the table, a stream builds no circuit and says so.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts
from ...block_registry import properties_of
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Drop,
    Holds,
    Lying,
    Scenario,
    Snapshot,
    Unchanged,
    Wake,
)
from .stock import SORTED_FIRST

__all__ = ["ItemStream"]

#: The circuit's name, and its twin's.
_NAME = "item stream"
_TWIN_NAME = "item stream, its source over the well"

#: The rule's name, as its refusals say it.
_RULE = "ItemStream"

#: The casing role of every cell of the bed (``casing.ROLES``).
_COURSE = "course"

_GLASS = "minecraft:glass"
_STONE = "minecraft:stone"
_BLUE_ICE = "minecraft:blue_ice"

#: The most units one stream lays: a choice (DESIGN.md, owner question 6),
#: past which two are laid.
_MOST = 16

#: The step from one row to the next: seven across, one up.
_STEP = (7, 1, 0)

#: Each row's flows, by level: level ``L`` stands at across ``7 - L`` of
#: its row, so level 1 is beside the row's lead and level 7 over its fall.
_LEVELS = tuple(range(1, 8))

#: Game ticks a hopper waits after it moves an item
#: (``HopperBlockEntity.MOVE_ITEM_SPEED``, javap 26.4).
_PERIOD = 8

#: How many items the ride drops, one stack of :data:`_ITEM`.
_DROPPED = 64

#: The item the ride drops: an iron ingot.
_ITEM = SORTED_FIRST

#: What the game gave of the ride at each count it ran, every tick counted
#: from the drop (DESIGN.md section 1, round 6, the cells this rule lays,
#: in every copy and frame that returned): ``first``, the first ingot in
#: the chest, and ``all``, the 64th, one hopper beat behind each other.
#: Measured, never argued.
_MEASURED = {n: {"first": first, "all": first + _PERIOD * (_DROPPED - 1)}
             for n, first in ((1, 35), (2, 52), (3, 69))}

#: The capture's settle: a stream of ``n`` units has made its last cell of
#: water by tick ``40 n`` (DESIGN.md section 1), and 20 ticks more.
_CAPTURE_SETTLE = 40
_CAPTURE_SPARE = 20

#: The stream's own rows for its bed, beyond the role ``course``.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and the stream's source stands "
    "on its bed: the game turns a water source over such a block into a "
    "bubble column (LiquidBlock.tryScheduleBubbleBlockColumn, "
    "BubbleColumnBlock.updateColumn)")
_BED_NOT_WHOLE = (
    "its collision shape does not close every face, and the water runs over "
    "it and beside it: water passes a face that is not closed "
    "(FlowingFluid.canPassThroughWall)")
_BED_TAKES_WATER = (
    "it has a waterlogged property, so water can stand in it: the stream's "
    "bed keeps its water over it, and no cell of it holds any")
_BED_BRITTLE = (
    "the fall under each row stands beside its bed's first cell, and beside "
    "blue ice the game turns water to brittle ice "
    "(LiquidBlock.shouldSpreadLiquid, 26.4), which would close the fall")
_BED_CRACKS = (
    "brittle ice cracks under a player or a mob that stands on it and breaks "
    "to air (BrittleIceBlock.stepOn), and the channel is open over every "
    "flow, so whatever drops in stands on the bed")
_BRITTLE_ICE = "minecraft:brittle_ice"


def _counted(count) -> int:
    """``count`` as an :class:`ItemStream` keeps it, or the refusal."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of units, 1 to "
                        f"{_MOST}, not {count!r}")
    if not 1 <= count <= _MOST:
        raise NBTError(f"{_RULE} lays 1 to {_MOST} units, not {count}: past "
                       f"{_MOST}, lay two streams, the first's chest fed into "
                       f"the second's inlet")
    return count


def _kept_casing(casing) -> BlockState:
    """``casing`` as the stream keeps it: refused as a Mix or a Material,
    then held to the role ``course`` (:func:`.casing.keep`), as
    ``HopperRun`` keeps its floor, then to the stream's own five rows, each
    in its own words: no block of either bubble column tag, a collision
    that closes every face, no ``waterlogged`` property, not blue ice, and
    not brittle ice."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _COURSE, rule=_RULE,
                stands="its water runs over", probe=ItemStream.BED)
    written = _written(casing)
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_RAISES_A_COLUMN}")
    if facts(written.name, written.properties).collision != FULL_FACES:
        raise NBTError(f"{_RULE} refuses casing={written}: {_BED_NOT_WHOLE}")
    if "waterlogged" in (properties_of(written.name) or {}):
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_BED_TAKES_WATER}")
    if written.name == _BLUE_ICE:
        raise NBTError(f"{_RULE} refuses casing={written}: {_BED_BRITTLE}")
    if written.name == _BRITTLE_ICE:
        raise NBTError(f"{_RULE} refuses casing={written}: {_BED_CRACKS}")
    return kept


def _water_cells(row: int) -> tuple:
    """Row ``row``'s eight cells of water, local: its fall first, then its
    flows by level, 1 to 7, as ``(cell, level)``, the fall at level 8."""
    across, up = _STEP[0] * row, _STEP[1] * row
    return (((across, 1 + up, 0), 8),) + tuple(
        ((across + 7 - level, 2 + up, 0), level) for level in _LEVELS)


def _moved(cell, row: int) -> tuple:
    """``cell`` of row 0 moved ``row`` steps on."""
    return tuple(c + row * s for c, s in zip(cell, _STEP))


class ItemStream:
    """A channel of flowing water stepping down from one source to a
    hopper and a chest, ``count`` rows of seven flows: what is dropped into
    it rides the water down every row into the chest, one item each 8
    ticks. The stream of the catalog's "water streams, item elevators".

    ``count`` is how many units, 1 to :attr:`MOST` (16); :attr:`UNITS`, 1
    to 3, are what the game ran, and a longer stream is ``tiled``.
    ``casing`` is the block of the bed the water runs over, every cell of
    it, ``minecraft:stone`` unless said: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    kept as its canonical state less what a block update derives. The
    water, the glass, the hopper and the chest are the mechanism's, never
    the caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: nothing is written at
    ``up=-1``, so it stands on the ground as it is. Rows ``r = 0 .. n -
    1`` are counted up from the chest, ``n`` the count:

    ===================================================  =================
    cells                                                part
    ===================================================  =================
    ``(0, 0, 0)`` (:attr:`HOPPER`)                       a hopper into
                                                         south, empty
    ``(0, 0, 1)`` (:attr:`CHEST`)                        a chest, its
                                                         front south,
                                                         empty
    ``(7r, 1 + r, 0)``                                   the fall under row
                                                         ``r``, falling
                                                         water
                                                         (``Part.stream``)
    ``(7r + 7 - L, 2 + r, 0)``, ``L`` 1 to 7             row ``r``'s flow
                                                         of level ``L``
                                                         (``Part.stream``)
    ``(7r + 1 .. 7r + 7, 1 + r, 0)``                     row ``r``'s bed,
                                                         the casing
                                                         (``course``)
    both sides, out -1 and 1, of every water cell        glass walls
    ``(7r - 1, 2 + r, -1)``, ``(7r - 1, 2 + r, 1)``      row ``r``'s
                                                         cheeks, glass
    ``(-1, 1, 0)``, ``(-1, 2, 0)``                       the end walls,
                                                         glass
    ``(7n, 1 + n, 0)``                                   the source
                                                         (``Part.water``),
                                                         walled both sides
    ``(7n + 1, 1 + n, 0)``; ``(7n, 2 + n, 0)``           its back wall and
                                                         its lid, glass
    ===================================================  =================

    ``33 n + 9`` blocks in a box ``7n + 3`` by ``n + 3`` by 3, its low
    corner at the hopper's level. The fall under row ``r + 1`` stands at
    row ``r``'s level and is row ``r``'s lead, a block of falling water
    feeding its level-1 flow; the fall under row 0 is the well over the
    hopper. Past each row's level-7 flow is open air over the row below,
    the open joint, and the cheeks are the two glass cells beside it, the
    prototype's; row 0's stand beside the end wall, touching no water, so
    that every unit is the same cells. Volume: ``clear`` the cell over
    every flow, so nothing roofs the channel or closes a joint.

    **Its water.** One unit is a row's eight cells of water, and every
    cell of it is a :meth:`~.parts.Part.stream` naming the captured unit
    (:meth:`unit`) -- :meth:`sources` at one unit on stone, settled by the
    game -- and its cell there, row ``r``'s parts standing ``r`` steps on,
    whatever the bed. Until the capture run has written the table
    (:mod:`.captured`), :meth:`circuit` and :meth:`twin` are refused,
    naming it; :meth:`sources` and :meth:`captures` need no table.

    **Ports.** ``in``, ``item_in``, at the top row's first flow,
    ``(7n - 1, 1 + n, 0)``, met from above: what drops into the open cell
    over it rides. ``chest``, a hand port at the chest met from the south,
    a player standing on ``(0, -1, 2)``. One net, ``catch``, of kind
    ``items``, from the hopper to the chest, judged statically. No stroke,
    no signal and no source of one.

    **The inlet is high.** It is the open cell over the top row's first
    flow, :attr:`inlet`, ``count + 2`` over the ground, between walls whose
    tops stand 3 up at the chest's end and higher further on, and nothing
    thrown from the ground clears them. So a stream is fed from above: a
    dropper or a floor at its inlet's level, or anything dropped into the
    open channel from over it. Never a hopper: one facing an open cell
    ejects nothing (``HopperBlockEntity.ejectItems``, javap 26.4), and the
    inlet is kept clear, so no container stands there.

    **The twin** (:meth:`twin`), at one unit, is the row's source over the
    well, ``(0, 2, 0)``, its lid over it, and levels 1 to 7 running back up
    to the top, ``(L, 2, 0)``, a capture of its own (:meth:`twin_sources`):
    nothing reaches the chest. No static check refuses it: it is contained
    and settled. The game fails it at ``first``. It declares no tiles.

    **What the game gave.** At 1, 2 and 3 units the first ingot dropped at
    the inlet reached the chest 35, 52 and 69 ticks after the drop, and the
    64th 504 later, a hopper beat each (:meth:`arithmetic`); past three, a
    bound and no measure: ``20 n + 20`` ticks to the first (:meth:`bound`).
    It holds no dust and no piston, so a verdict covers every site.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them) or outside 1 to 16 (an
    ``NBTError``). For ``casing``: ``FROM_PALETTE``, ``None``, a Mix, a
    Material or anything that is no block (a ``TypeError``); text that does
    not parse (the parser's ``ValueError``); a block, property or value the
    game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why: a casing that cannot play the role ``course``
    (:func:`.casing.unfit`) -- ice, frosted ice, a sponge, anything that
    falls -- or that is no plain block; and the stream's own five rows: a
    block of either bubble column tag (soul sand, the magma block), one
    whose collision does not close every face (mud), one with a
    ``waterlogged`` property (a waxed copper grate, mangrove roots), blue
    ice, and brittle ice. Stone, andesite, smooth stone, stone bricks, planks and glass
    carry it.

    Immutable and hashable: equal to another when its count and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The counts the catalog samples, which the game runs.
    UNITS = (1, 2, 3)
    #: The count the twin is built at.
    TWIN_COUNT = 1
    #: The most units one stream lays.
    MOST = _MOST
    #: The step from one row to the next.
    STEP = _STEP
    #: The hopper under the well, the chest it feeds and the floor block a
    #: player stands on to reach the chest, local (across, up, out),
    #: designed facing south.
    HOPPER = (0, 0, 0)
    CHEST = (0, 0, 1)
    STAND = (0, -1, 2)
    #: Row 0's first bed cell, under its level-6 flow.
    BED = (1, 1, 0)
    #: The item the ride drops, and how many.
    ITEM = _ITEM
    DROPPED = _DROPPED
    #: Game ticks a hopper waits after it moves an item.
    PERIOD = _PERIOD

    __slots__ = ("_count", "_casing", "_memo")

    def __init__(self, count=1, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("an ItemStream is immutable")

    def __delattr__(self, name):
        raise AttributeError("an ItemStream is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "ItemStream":
        return self

    def __deepcopy__(self, memo) -> "ItemStream":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many units, 1 to :attr:`MOST`."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The bed's block: its canonical state less the properties a block
        update derives."""
        return self._casing

    @property
    def source(self) -> tuple:
        """The one source, ``(7n, 1 + n, 0)``, under its lid."""
        n = self._count
        return (7 * n, 1 + n, 0)

    @property
    def first_flow(self) -> tuple:
        """The top row's first flow, level 1, ``(7n - 1, 1 + n, 0)``: the
        port ``in``."""
        n = self._count
        return (7 * n - 1, 1 + n, 0)

    @property
    def inlet(self) -> tuple:
        """The open cell over :attr:`first_flow`, ``(7n - 1, 2 + n, 0)``,
        ``count + 2`` over the ground: where what is dropped in falls into
        the water."""
        n = self._count
        return (7 * n - 1, 2 + n, 0)

    @property
    def water(self) -> tuple:
        """Every cell of flowing water, ``(cell, level)``, row 0's first:
        each row's fall at level 8, then its flows, levels 1 to 7."""
        return tuple(item for row in range(self._count)
                     for item in _water_cells(row))

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, ItemStream):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((ItemStream, self._key()))

    def __repr__(self) -> str:
        return f"<ItemStream count={self._count} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, *, twin: bool, flows: bool) -> Circuit:
        """The layout of :class:`ItemStream`'s docstring; the twin's where
        ``twin``. With ``flows``, every cell of flowing water a
        :meth:`~.parts.Part.stream` of its capture, the ports and the net
        declared; without, every such cell left air as ``flow`` volume and
        no port or net: the sources-only layout the game is given to
        settle, what a player lays. Tiles where it is not the twin."""
        n = 1 if twin else self._count
        casing = self._casing
        parts: list = []
        volume: dict = {}
        unit: set = set()
        tail: set = set()
        captured = None
        if flows:
            captured = _twin_unit() if twin else _unit()

        def put(part, row=None):
            parts.append(part)
            if row == 0:
                unit.add(part.at)

        put(Part.hopper(self.HOPPER, into="south"))
        put(Part.chest(self.CHEST, front="south"))
        put(Part.block((-1, 1, 0), _GLASS))
        put(Part.block((-1, 2, 0), _GLASS))
        for row in range(n):
            for across in range(1, 8):
                put(Part.block(_moved((across, 1, 0), row), casing,
                               casing=_COURSE), row)
            for side in (-1, 1):
                put(Part.block(_moved((-1, 2, side), row), _GLASS), row)
            for cell, _ in _water_cells(row):
                for side in (-1, 1):
                    put(Part.block((cell[0], cell[1], side), _GLASS), row)
        # The water, and what stands over it: the rule's runs down from the
        # source at the top; the twin's back up from a source over the well.
        if twin:
            water = (((0, 1, 0), 8),) + tuple(((level, 2, 0), level)
                                              for level in _LEVELS)
            source, lid = (0, 2, 0), (0, 3, 0)
            back = (8, 2, 0)
        else:
            water = self.water
            source = self.source
            lid = (source[0], source[1] + 1, 0)
            back = (source[0] + 1, source[1], 0)
        for cell, level in water:
            row = 0 if twin else _row_of(cell)
            if flows:
                put(Part.stream(cell, unit=captured, cell=_unit_cell(
                    cell, row)), row)
            else:
                volume[cell] = "flow"
                if row == 0:
                    unit.add(cell)
            if level != 8:
                over = (cell[0], cell[1] + 1, 0)
                volume[over] = "clear"
                if row == 0:
                    unit.add(over)
        # The top of the channel, the source's cell in the rule, is walled
        # both sides in the twin too, where its level-7 flow stands.
        top = (7 * n, 1 + n)
        sourced = [Part.water(source), Part.block(back, _GLASS),
                   Part.block(lid, _GLASS)]
        sourced += [Part.block((top[0], top[1], side), _GLASS)
                    for side in (-1, 1)]
        for part in sourced:
            put(part)
            tail.add(part.at)
        tiles = None
        if not twin:
            tiles = Tiles(n, _STEP, unit=tuple(sorted(unit)),
                          tail=tuple(sorted(tail)))
        ports, nets = [], []
        if flows:
            ports = [Port("in", self.first_flow if not twin else (6, 2, 0),
                          "up", "item_in"),
                     Port("chest", self.CHEST, "south", HAND,
                          stand=self.STAND)]
            nets = [Net("catch", (self.HOPPER,), (self.CHEST,),
                        kind="items")]
        return Circuit(parts, name=name, ports=ports, nets=nets,
                       volume=volume, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The stream, unplaced, named ``"item stream"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles. Refused (``NBTError``, naming the capture run) until the
        captured table holds its unit."""
        return self._memoized(
            "circuit", lambda: self._made(_NAME, twin=False, flows=True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"item stream, its
        source over the well"``: at one unit whatever this stream's count,
        its source over the well and its flows running back up to the top,
        a capture of its own. It declares no tiles. Refused like
        :meth:`circuit` until the captured table holds its unit."""
        return self._memoized(
            "twin", lambda: self._made(_TWIN_NAME, twin=True, flows=True))

    def sources(self) -> Circuit:
        """The stream with every cell of flowing water left air, kept as
        ``flow`` volume, and no port or net: what a player lays, its
        source, its bed and its glass, and what the game is given to make
        the water of (:meth:`captures`). It names no captured state, so it
        builds with any table, the empty one included. It declares the
        stream's tiles, its water cells among each unit's."""
        return self._memoized(
            "sources", lambda: self._made(f"{_NAME}, sources", twin=False,
                                          flows=False))

    def twin_sources(self) -> Circuit:
        """The twin's sources-only layout, as :meth:`sources` is the
        stream's: its source over the well, every flow left air."""
        return self._memoized(
            "twin_sources", lambda: self._made(f"{_TWIN_NAME}, sources",
                                               twin=True, flows=False))

    @classmethod
    def unit(cls) -> str:
        """The captured unit every stream's water names: the layout digest
        of :meth:`sources` at one unit on stone, whatever this stream's
        count or bed, since the water is the same over any bed the rows
        keep."""
        return _unit()

    @classmethod
    def twin_unit(cls) -> str:
        """The twin's captured unit: the layout digest of its
        :meth:`twin_sources`."""
        return _twin_unit()

    @classmethod
    def captures(cls) -> tuple:
        """What ``tools/probe_machines.py --family captures`` runs for this
        rule, each ``(case id, sources circuit, scenarios, expect)``: the
        sources of 1, 2 and 3 units (:attr:`UNITS`), on stone,
        ``item_stream_<n>_sources``, and the twin's,
        ``item_stream_1_twin_sources``, each asked ``capture`` and each to
        pass. ``capture``: a ``Wake`` that settles ``40 n + 20`` ticks and
        changes exactly ``8 n`` cells -- every cell of flowing water, the
        twin's eight -- a ``Snapshot("settled")``, a second ``Wake`` of 40
        that changes none, and ``Unchanged("settled", name="rewoken")``:
        the game made the water, and it is at rest."""
        found = tuple((f"item_stream_{n}_sources", cls(n).sources(),
                       (_capture(n),), "pass") for n in cls.UNITS)
        twin = cls(cls.TWIN_COUNT)
        return found + ((f"item_stream_{cls.TWIN_COUNT}_twin_sources",
                         twin.twin_sources(), (_capture(1),), "pass"),)

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{count: {measure: ticks}}``, at the counts
        of :attr:`UNITS` alone, every tick counted from the drop:
        ``first``, the first ingot in the chest, and ``all``, the 64th, 504
        ticks (63 hopper beats) behind it. Measured, never argued: no
        formula is claimed for a count the game does not run, of which
        :meth:`bound` is a bound and no measure."""
        return MappingProxyType({count: MappingProxyType(dict(row))
                                 for count, row in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures at this count, ``{"ride":
        {measure: ticks}}``, where the count is one of :attr:`UNITS`;
        ``{}`` at a tiled count, of which nothing is pinned."""
        if self._count not in self.UNITS:
            return {}
        return {"ride": dict(_MEASURED[self._count])}

    def bound(self) -> int:
        """Ticks from a drop at the inlet to the first item in the chest,
        as a bound: ``20 n + 20``, above every count the game ran (35, 52
        and 69 at 1, 2 and 3), and never a tick the rule pins."""
        return 20 * self._count + 20

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(ride,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit.

        ``ride``: ``Snapshot("rest")``, a ``Wake()``,
        ``Unchanged("rest", name="at_rest")``: the water is at rest as it
        is written; a stack of 64 iron ingots dropped at the port ``in``'s
        cell, the top row's first flow, :attr:`first_flow`; the chest holding one of them within
        ``first`` ticks of the drop (``first``) and all 64 within ``first
        + 504`` (``all``), ``first`` the count's measure (:meth:`arithmetic`)
        at 1, 2 and 3 and :meth:`bound` past them; the hopper empty;
        nothing lying in the box grown by one (``none_left``); and the box
        as it was at rest (``water_as_it_was``). No step needs a player,
        the sky or a dimension."""
        return (_ride(self._count),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: :meth:`scenarios`' ``ride`` at one
        unit, which it fails at ``first``."""
        return (_ride(self.TWIN_COUNT),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``item_stream_<n>``, which must pass in every frame; and, at
        :attr:`TWIN_COUNT` only, ``item_stream_1_twin``, its twin, which
        must fail."""
        n = self._count
        found = ((f"item_stream_{n}", self.circuit(), self.scenarios(),
                  "pass"),)
        if n == self.TWIN_COUNT:
            found += ((f"item_stream_{n}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the stream asks of whoever works it, one sentence a line:
        how it is fed, how long the ride takes, what its water is, what a
        broken wall does, and what it is proven by."""
        n = self._count
        units = "1 unit" if n == 1 else f"{n} units"
        on_stone = self._casing.name == _STONE
        if n in self.UNITS:
            first = _MEASURED[n]["first"]
            if on_stone:
                timing = (f"The game gave the first item in the chest "
                          f"{first} ticks after it was dropped and each next "
                          f"one 8 ticks behind it, 64 by {first + 504}.")
            else:
                timing = (f"The game was asked the stone stream of {units} and "
                          f"gave the first item in the chest {first} ticks "
                          f"after it was dropped and each next one 8 ticks "
                          f"behind it, 64 by {first + 504}; on "
                          f"{self._casing.name} the game has not run it, so "
                          f"that is stone's measure and no measure of this "
                          f"bed.")
        else:
            ran = ("The game was asked 1, 2 and 3 units" if on_stone else
                   "The game was asked 1, 2 and 3 units on stone")
            timing = (f"{ran} and gave the first item in the chest 35, 52 "
                      f"and 69 ticks after the drop; at {units} the first is "
                      f"within {self.bound()} ticks, a bound and no measure, "
                      f"and each next one 8 ticks behind it.")
        return "\n".join((
            f"An item stream of {units}, {8 * n} cells of flowing water over "
            f"a bed of {self._casing.name} between glass: what is dropped "
            f"into its inlet, the open cell over the top row's first flow at "
            f"{self.inlet}, rides the water down every row into the hopper "
            f"under the last fall and on into the chest, one item each 8 "
            f"ticks.",
            f"It is fed from above: its inlet is {n + 2} blocks over the "
            f"ground, count + 2, between walls whose tops stand 3 up at the "
            f"chest's end and higher further on, so nothing thrown from the "
            f"ground clears them; a dropper or a floor at the inlet's "
            f"level, or anything dropped into the open channel from "
            f"over it, feeds it.",
            timing,
            "Its water is the game's own: one source under a glass lid at "
            "its top, every flow at the level the game settled when it was "
            "given the source alone, never reckoned here.",
            "Break a wall and the water runs out by it; put the glass back by "
            "hand and lay the stream again over itself, which writes nothing "
            "where the water has come back -- while water stands in a cell "
            "of the stream's, the writer refuses it.",
            "An item stops where a chunk does not tick entities, so the "
            "writer names each chunk border the water crosses; and below "
            "run or tiled, the ride is not judged.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        n = self._count
        return (
            f"Feed it from above: drop items into the open channel at its "
            f"inlet, over the top row's first flow beside the lidded source, "
            f"{n + 2} blocks over the ground, from a dropper or a floor at "
            f"that level, or from over the channel; they ride the "
            f"water down into the chest, one each 8 ticks. Nothing thrown "
            f"from the ground clears its walls.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The stream stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its hopper at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The stream placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the hopper: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _row_of(cell) -> int:
    """The row a cell of water of the stream stands in: a fall at across
    ``7r``, a flow at across ``7r`` to ``7r + 6``."""
    return cell[0] // _STEP[0]


def _unit_cell(cell, row: int) -> tuple:
    """``cell`` of row ``row`` as the captured unit's cell: moved back to
    row 0."""
    return tuple(c - row * s for c, s in zip(cell, _STEP))


@lru_cache(maxsize=None)
def _unit() -> str:
    """The layout digest of :meth:`ItemStream.sources` at one unit on
    stone: the captured unit every stream's water names."""
    return ItemStream(1, casing=_STONE).sources().layout_digest()


@lru_cache(maxsize=None)
def _twin_unit() -> str:
    """The layout digest of the twin's sources-only layout."""
    return ItemStream(1, casing=_STONE).twin_sources().layout_digest()


@lru_cache(maxsize=None)
def _capture(n: int) -> Scenario:
    """The ``capture`` scenario of the sources of ``n`` units, built once
    a count (:meth:`ItemStream.captures`)."""
    return Scenario("capture", (
        Wake(settle=_CAPTURE_SETTLE * n + _CAPTURE_SPARE, changes=8 * n),
        Snapshot("settled"), Wake(settle=40),
        Unchanged("settled", name="rewoken")))


@lru_cache(maxsize=None)
def _ride(n: int) -> Scenario:
    """ItemStream's ``ride`` (:meth:`ItemStream.scenarios`) at ``n``
    units, built once a count."""
    first = (_MEASURED[n]["first"] if n in _MEASURED
             else ItemStream(n).bound())
    hopper, chest = ItemStream.HOPPER, ItemStream.CHEST
    low, high = (-2, -1, -2), (7 * n + 2, n + 3, 2)
    return Scenario("ride", (
        Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
        Drop((7 * n - 1, 1 + n, 0), _ITEM, _DROPPED),
        Holds(chest, _ITEM, 1, within=first, name="first"),
        Holds(chest, _ITEM, _DROPPED,
              within=first + _PERIOD * (_DROPPED - 1), name="all"),
        Holds(hopper, None, 0),
        Lying(low, high, None, 0, name="none_left"),
        Unchanged("rest", name="water_as_it_was")))


def _rebuilt(count, casing) -> ItemStream:
    """A stream rebuilt through its constructor, which is how one
    unpickles."""
    return ItemStream(count, casing=casing)
