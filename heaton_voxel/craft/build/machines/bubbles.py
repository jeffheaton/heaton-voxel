"""Bubbles: a column of water that soul sand pushes up, carrying items to a
chest.

Each rule here is a value, as every machine rule is: named by what it asks
for, it gives the :class:`~.circuit.Circuit` it lays, the twin built to
fail beside it, and the scenarios the game's test server is asked, so the
probe (``tools/probe_machines.py --rule BubbleLift``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`BubbleLift`, of the family ``bubbles``, which answers the catalog's
"water streams, item elevators" for the bubble lift; the water stream is
``ItemStream``'s (``streams``) and the dropper elevator
``DropperElevator``'s (:mod:`.droppers`).

**Where the design came from.** A soul sand bubble elevator for items is
common knowledge of the game (the Minecraft Wiki's "Tutorials/Item
transportation" describes one in words). This layout is the later track's
group 12 design's (``later/group12/DESIGN.md`` 4.2), drawn from the game's
own ``BubbleColumnBlock``, ``LiquidBlock``, ``FlowingFluid``,
``ItemEntity``, ``HopperBlockEntity`` and ``TrapDoorBlock`` (javap 26.4)
and changed by its development runs of 2026-12-20 (rounds 1 to 6; the cells
round 6 ran are ``later/group12/revise/proto/cases/final.py``'s). No grid
was consulted. Ours: the iron trapdoor's sill one block over the ground,
the four glass blocks round the soul sand, the ceiling over the head, the
one flow that carries what rises onto the hopper, and the tiling.

**The water is the game's, never worked out here.** Every cell of the
shaft is a bubble column (:meth:`~.parts.Part.bubbles`), whose state is its
floor's alone; the one cell of flowing water at the head is a
:meth:`~.parts.Part.stream`, its level read from the captured table
(:mod:`.captured`), which the game settled from :meth:`BubbleLift.sources`
-- the lift as a player lays it, every column a plain source and the flow
left out -- in the family ``captures``
(``python tools/probe_machines.py --version 26.4 --family captures``).
Until that table holds the lift's unit, :meth:`BubbleLift.circuit` is
refused by ``Part.stream`` in words that name that run, while
:meth:`BubbleLift.sources` and :meth:`BubbleLift.captures` build from
nothing captured.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....nbt import NBTError
from .circuit import Circuit, HAND, Net, Port, Tiles
from .parts import Part
from .scenario import Drop, Holds, Lying, Scenario, Snapshot, Unchanged, Wake
from .stock import SORTED_FIRST

__all__ = ["BubbleLift"]

#: The rule's name, as its refusals say it.
_RULE = "BubbleLift"

#: The circuit's name, its twin's, and their sources circuits'.
_NAME = "bubble lift"
_TWIN_NAME = "bubble lift, on magma"
_SOURCES_NAME = "bubble lift, its sources"
_TWIN_SOURCES_NAME = "bubble lift on magma, its sources"

#: The least rise, and the most: a rise of 2 would be a head and a tail
#: with no unit between them, and 48 is a choice (the design's owner
#: question 6).
_LEAST = 3
_MOST = 48

#: The blocks of the mechanism, never the caller's.
_SOUL = "minecraft:soul_sand"
_MAGMA = "minecraft:magma_block"
_GLASS = "minecraft:glass"
_IRON = "minecraft:iron_trapdoor"

#: What the scenario drops, and how many: one stack of iron ingots.
_ITEM = SORTED_FIRST
_DROPPED = 64

#: The hopper passes one item each 8 game ticks, so the last of the stack
#: is in the chest ``8 (64 - 1)`` ticks after the first.
_BEAT = 8
_ALL_AFTER = _BEAT * (_DROPPED - 1)

#: What the game gave, the first ingot in the chest this many game ticks
#: after the drop in the foot cell, by rise: rounds 4 and 6 of the design,
#: development runs, every copy and frame alike. A measure, never argued.
_MEASURED = {3: 22, 4: 24, 5: 25}

#: The capture's settle, game ticks: the game turned every source over the
#: soul sand into a column 20 ticks on
#: (``LiquidBlock.tryScheduleBubbleBlockColumn``, whose tick calls
#: ``BubbleColumnBlock.updateColumn``)
#: and made the head's flow at tick 5, so 40 is twice the last.
_CAPTURE_SETTLE = 40


def _rise(rise) -> int:
    """``rise`` as a :class:`BubbleLift` keeps it, or the refusal."""
    if isinstance(rise, bool) or not isinstance(rise, int):
        raise TypeError(f"{_RULE}'s rise is a whole number of blocks, "
                        f"{_LEAST} to {_MOST}, not {rise!r}")
    if rise < _LEAST:
        raise NBTError(
            f"{_RULE} rises {_LEAST} to {_MOST} blocks, not {rise}: a rise "
            f"of {_LEAST - 1} or less would be the lift's foot and its head "
            f"with no shaft cell between them to repeat, which is not built")
    if rise > _MOST:
        raise NBTError(
            f"{_RULE} rises {_MOST} blocks at most, not {rise}: past it, "
            f"lay a second lift on the floor the first serves and carry "
            f"the stack to it")
    return rise


def _bound(rise: int) -> int:
    """The ticks from the drop to the first ingot in the chest, as a wait:
    the game's own measure at a rise it ran (:data:`_MEASURED`), and
    otherwise ``2 rise + 16``, a bound -- equal to what the game gave at 3
    and 4, above it at 5, 6 and 10 (25, 27 and 32 in the design's rounds) --
    never a tick the rule pins."""
    found = _MEASURED.get(rise)
    return found if found is not None else 2 * rise + 16


@lru_cache(maxsize=None)
def _sources_digest(twin: bool) -> str:
    """The layout digest of the least lift's sources circuit -- or its
    twin's -- which is the captured unit its head's flow names: built from
    nothing captured."""
    return _made(_LEAST, twin=twin, sources=True, tiled=not twin,
                 name=_TWIN_SOURCES_NAME if twin else _SOURCES_NAME
                 ).layout_digest()


def _made(rise: int, *, twin: bool, sources: bool, tiled: bool,
          name: str) -> Circuit:
    """The layout of :class:`BubbleLift`'s docstring at ``rise``: on magma
    with every column dragging down where ``twin``; with every column a
    plain source and the head's flow left out, the cell a ``flow`` of its
    volume, where ``sources``; with its tiles where ``tiled``."""
    parts: list = []
    volume: dict = {}
    head = rise + 1
    hopper, chest = (1, rise, 0), (1, rise, 1)
    sill = BubbleLift.SILL

    def glass(cell):
        parts.append(Part.block(cell, _GLASS))

    parts.append(Part.block((0, 0, 0), _MAGMA if twin else _SOUL))
    for cell in ((-1, 0, 0), (1, 0, 0), (0, 0, -1), (0, 0, 1)):
        glass(cell)
    for up in range(1, rise + 1):
        cell = (0, up, 0)
        parts.append(Part.water(cell) if sources
                     else Part.bubbles(cell, drag=twin))
        for wall in ((-1, up, 0), (1, up, 0), (0, up, -1), (0, up, 1)):
            if wall == sill:
                parts.append(Part.trapdoor(wall, _IRON, against="south",
                                           top=False))
            elif wall == hopper:
                parts.append(Part.hopper(wall, into="south"))
            else:
                glass(wall)
    parts.append(Part.chest(chest, front="south"))
    parts.append(Part.water((-1, head, 0)))
    flow = (0, head, 0)
    if sources:
        volume[flow] = "flow"
    else:
        parts.append(Part.stream(flow, unit=_sources_digest(twin),
                                 cell=(0, _LEAST + 1, 0)))
    volume[(1, head, 0)] = "clear"
    for cell in ((-2, head, 0), (2, head, 0)):
        glass(cell)
    for across in (-1, 0, 1):
        glass((across, head, -1))
        glass((across, head, 1))
        glass((across, head + 1, 0))
    volume[BubbleLift.BEFORE_SILL] = "clear"
    tiles = None
    if tiled:
        cells = {part.at for part in parts} | set(volume)
        tiles = Tiles(rise - 2, BubbleLift.STEP,
                      unit=tuple(sorted(c for c in cells if c[1] == 2)),
                      tail=tuple(sorted(c for c in cells if c[1] >= rise)))
    return Circuit(
        parts, name=name,
        ports=[Port("in", sill, "north", "item_in"),
               Port("chest", chest, "south", HAND, walked=False)],
        nets=[Net("catch", (hopper,), (chest,), kind="items")],
        volume=volume, tiles=tiles)


class BubbleLift:
    """A shaft of bubble columns over soul sand that carries what is thrown
    in at its foot up ``rise`` blocks to a hopper and a chest: the
    catalog's "water streams, item elevators", for the bubble lift.

    ``rise`` is how far over the ground the lift is laid on the chest
    stands -- its cell is at up ``rise``, the level of a floor ``rise``
    blocks up -- and is the count of the shaft's cells, ``3`` to
    :attr:`MOST`, 48 (:attr:`UNITS`, 3, 4 and 5, are what the game runs; 6
    to 48 are ``tiled``). Nothing else is the caller's: the soul sand, the
    glass, the iron trapdoor, the water, the hopper and the chest are the
    mechanism's.

    **The mechanism.** Water over soul sand is a bubble column, which
    pushes what is in it up, at most 0.7 a block a tick
    (``BubbleColumnBlock.entityInside``, ``onInsideBubbleColumn``). A stack
    thrown in over the sill, an iron trapdoor shut at the bottom of the
    cell beside the foot, falls into the foot and rises to the top of the
    shaft. There the head row -- a water source west, its one flow over the
    top column and a dry cell east, under a glass ceiling -- pushes it east
    onto the hopper beside the top column, which hands it into the chest
    one item each 8 ticks. Under the glass ceiling a lift took 22 ticks
    where an open head took 45 (round 1, a development run). The flow over
    the top column goes down and never sideways (``FlowingFluid.spread``),
    so the dry cell stays dry; a trapdoor takes only a source, and one source
    beside it does not make one, so the sill stays dry
    (``SimpleWaterloggedBlock.canPlaceLiquid``).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: nothing is written at
    ``up=-1``, so it stands on the ground as it is.

    ===============================================  ======================
    cells                                            part
    ===============================================  ======================
    ``(0, 0, 0)``                                    soul sand
    ``(-1, 0, 0)``, ``(1, 0, 0)``, ``(0, 0, -1)``,   glass, the pedestal
    ``(0, 0, 1)``
    ``(0, 1..rise, 0)``                              the shaft
                                                     (``Part.bubbles``,
                                                     ``drag=False``), the
                                                     foot ``(0, 1, 0)``
    the four sides of each shaft cell                glass, but the two
                                                     below
    ``(0, 1, -1)``                                   the sill, an iron
                                                     trapdoor at the bottom
                                                     of its cell, its open
                                                     panel against south
    ``(1, rise, 0)``; ``(1, rise, 1)``               a hopper into south;
                                                     a chest, its front
                                                     south
    ``(-1, rise+1, 0)``                              a water source
                                                     (``Part.water``)
    ``(0, rise+1, 0)``                               the head's flow
                                                     (``Part.stream``)
    ``(-2, rise+1, 0)``, ``(2, rise+1, 0)``          glass, the head's ends
    ``(-1..1, rise+1, -1)``, ``(-1..1, rise+1, 1)``  glass, its sides
    ``(-1..1, rise+2, 0)``                           glass, its ceiling
    ===============================================  ======================

    ``5 rise + 19`` blocks in a box 5 by ``rise + 3`` by 4. The source's
    floor is the shaft's west wall and the dry cell's floor the hopper.
    Volume: the dry cell ``(1, rise+1, 0)`` and the cell before the sill,
    ``(0, 1, -2)``, which a throw comes through, ``clear``. Ports: ``in``,
    ``item_in``, on the sill's cell, meeting the outside by its north face
    -- not on the foot cell, every side of which is a cell of the circuit
    (``Circuit._ports`` refuses a port that faces into its own circuit) --
    and ``chest``, a hand port nobody walks to (``walked=False``), since the
    chest stands ``rise`` over the floor the lift is laid on and serves the
    floor above. Net: ``catch``, items, the hopper to the chest. No stroke,
    no signal, no source of one. Tiles: step ``(0, 1, 0)``, ``rise - 2``
    copies of the shaft cell at up 2 and its four walls; the head the soul
    sand, the pedestal, the foot cell, its three glass walls, the sill and
    the cell kept clear before it; the tail the top shaft cell, its three
    glass walls, the hopper, the chest and the head row with its walls and
    ceiling.

    **The twin** (:meth:`twin`, rise 3) stands on a magma block, its
    columns dragging down: nothing reaches the chest. It declares no tiles
    and has its own captured head.

    **What it is honest about.** A stack is thrown in from the floor the
    lift stands on, standing at the trapdoor -- within a block of it, on
    the floor before the sill -- facing it and throwing level or a little
    up, as every throw the game was given was thrown; an item
    that stops on the sill may stay there, and is picked up and thrown
    again. The chest is reached from the floor ``rise`` up. :meth:`describe`
    says it in words, and :meth:`use` in one line.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``rise`` that is no whole
    number (a ``TypeError``, a bool among them), or less than 3 or more
    than :attr:`MOST` (an ``NBTError`` naming why). Immutable and hashable:
    equal to another when its rise is. A copy is the value itself, and a
    pickle rebuilds it through its constructor.
    """

    #: The rises the catalog samples, which the game runs.
    UNITS = (3, 4, 5)
    #: The least rise, and the most.
    LEAST = _LEAST
    MOST = _MOST
    #: The rise of the twin the game runs.
    TWIN_RISE = _LEAST
    #: The soul sand's cell, the foot cell the scenario drops in, the
    #: sill's cell and the cell kept clear before it, local.
    SOUL = (0, 0, 0)
    FOOT = (0, 1, 0)
    SILL = (0, 1, -1)
    BEFORE_SILL = (0, 1, -2)
    #: Where a thrower stands: the floor block under the cell before the
    #: sill, within a block of the trapdoor, where every throw the game
    #: was given left the hand (0.3 to 0.9 north of the sill's face).
    THROW_STAND = (0, -1, -2)
    #: The step from one shaft cell to the next.
    STEP = (0, 1, 0)
    #: What the scenario drops in the foot cell, and how many.
    ITEM = _ITEM
    DROPPED = _DROPPED

    __slots__ = ("_rise", "_memo")

    def __init__(self, rise):
        set_ = object.__setattr__
        set_(self, "_rise", _rise(rise))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a BubbleLift is immutable")

    def __delattr__(self, name):
        raise AttributeError("a BubbleLift is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "BubbleLift":
        return self

    def __deepcopy__(self, memo) -> "BubbleLift":
        return self

    def __reduce__(self):
        return BubbleLift, (self._rise,)

    # -- what it is ----------------------------------------------------------

    @property
    def rise(self) -> int:
        """How far over the ground the chest stands, and how many shaft
        cells: 3 to :attr:`MOST`."""
        return self._rise

    @property
    def hopper(self) -> tuple:
        """The hopper's local cell, ``(1, rise, 0)``."""
        return (1, self._rise, 0)

    @property
    def chest(self) -> tuple:
        """The chest's local cell, ``(1, rise, 1)``."""
        return (1, self._rise, 1)

    @property
    def flow(self) -> tuple:
        """The head's flow, local, ``(0, rise + 1, 0)``."""
        return (0, self._rise + 1, 0)

    @property
    def casing(self) -> None:
        """None: it has no casing, every block of it the mechanism's -- the
        soul sand, the glass, the trapdoor, the water, the hopper and the
        chest -- so ``lamp_switch.lay``'s first line names none."""
        return None

    def __eq__(self, other) -> bool:
        if not isinstance(other, BubbleLift):
            return NotImplemented
        return self._rise == other._rise

    def __hash__(self) -> int:
        return hash((BubbleLift, self._rise))

    def __repr__(self) -> str:
        return f"<BubbleLift rise={self._rise}>"

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The lift, unplaced, named ``"bubble lift"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles. Its head's flow is read from the captured table, so it is
        refused, naming the run that settles it, until the table holds the
        lift's unit."""
        return self._memoized("circuit", lambda: _made(
            self._rise, twin=False, sources=False, tiled=True, name=_NAME))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"bubble lift, on
        magma"``: rise 3, whatever this lift's, on a magma block, its
        columns dragging down, its head's flow its own captured unit's. It
        declares no tiles."""
        return self._memoized("twin", lambda: _made(
            _LEAST, twin=True, sources=False, tiled=False, name=_TWIN_NAME))

    def sources(self) -> Circuit:
        """The lift as a player lays it: every shaft cell a plain source
        (``Part.water``) and the head's flow left out, its cell a ``flow``
        of the volume, the rest as :meth:`circuit` has it, tiles and all.
        It names nothing captured, so it builds with any table. The game
        settles it in the family ``captures`` (:meth:`captures`)."""
        return self._memoized("sources", lambda: _made(
            self._rise, twin=False, sources=True, tiled=True,
            name=_SOURCES_NAME))

    def twin_sources(self) -> Circuit:
        """The twin as a player lays it, as :meth:`sources` is the lift's:
        rise 3 on magma, every shaft cell a plain source and the head's
        flow left out. No tiles."""
        return self._memoized("twin_sources", lambda: _made(
            _LEAST, twin=True, sources=True, tiled=False,
            name=_TWIN_SOURCES_NAME))

    @classmethod
    def capture_scenario(cls, rise: int) -> Scenario:
        """The scenario the family ``captures`` asks a sources circuit of
        rise ``rise``: a wake that settles 40 ticks and must change exactly
        ``rise + 1`` cells -- every shaft source turned to a column and the
        head's flow made -- a snapshot ``settled``, a second wake of 40,
        and the snapshot again (``rewoken``), since what the game settled
        is at rest."""
        return _capture(_rise(rise))

    @classmethod
    def captures(cls) -> tuple:
        """What the family ``captures`` runs, each ``(case id, sources
        circuit, scenarios, expect)``: ``bubble_lift_<rise>_capture`` at
        each rise of :attr:`UNITS`, and ``bubble_lift_3_twin_capture``, the
        twin's, each asked :meth:`capture_scenario` and each to pass. A
        classmethod, since no catalog sample builds the instance: the
        probe asks it of the class."""
        found = tuple((f"bubble_lift_{rise}_capture",
                       BubbleLift(rise).sources(), (_capture(rise),), "pass")
                      for rise in cls.UNITS)
        twin = BubbleLift(cls.TWIN_RISE).twin_sources()
        return found + ((f"bubble_lift_{cls.TWIN_RISE}_twin_capture", twin,
                         (_capture(cls.TWIN_RISE),), "pass"),)

    @classmethod
    def unit(cls, *, twin: bool = False) -> str:
        """The captured unit the head's flow names: the layout digest of
        the least lift's sources circuit, or of the twin's
        (:meth:`twin_sources`)."""
        return _sources_digest(bool(twin))

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{rise: {measure: ticks}}``, at the rises of
        :attr:`UNITS` alone, counted from the drop: ``first``, the first
        ingot in the chest, 22, 24 and 25 at rises 3, 4 and 5, and
        ``all``, the sixty-fourth, 504 later -- the hopper's beat of 8 for
        each after the first. Measured, never argued: the design's rounds
        4 and 6 gave them, and the family's run holds the rule to them. No
        formula is claimed for a rise the game does not run."""
        return MappingProxyType({
            rise: MappingProxyType({"first": first,
                                    "all": first + _ALL_AFTER})
            for rise, first in _MEASURED.items()})

    def bound(self) -> int:
        """The ticks from the drop to the first ingot in the chest, as a
        wait: the measure at a rise of :attr:`UNITS`, and ``2 rise + 16``
        at any other, a bound above every rise the design's rounds gave and
        never a tick the rule pins."""
        return _bound(self._rise)

    def measures(self) -> dict:
        """What :meth:`scenarios` measures at this rise, ``{"rise":
        {"first": ticks, "all": ticks}}``, where the rise is one of
        :attr:`UNITS`; ``{}`` at a tiled rise, of which nothing is
        pinned."""
        if self._rise not in self.UNITS:
            return {}
        return {"rise": dict(self.arithmetic()[self._rise])}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(rise,)``.

        ``rise``: ``Snapshot("rest")``, a ``Wake()`` and
        ``Unchanged("rest", name="at_rest")``; a stack of 64 iron ingots
        dropped in the foot cell ``(0, 1, 0)``, named by its cell and never
        by the port -- a drop at the port's cell is a drop on the sill,
        which is not the lift's work; the chest holding 1 within ``first``
        (``first``) and 64 within ``first + 504`` (``all``), ``first`` the
        game's measure at a rise of :attr:`UNITS` and :meth:`bound`
        otherwise; the hopper empty; nothing lying in the box grown by one
        (``none_left``); and ``Unchanged("rest",
        name="water_as_it_was")``."""
        return (_scenario(self._rise),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``rise`` at rise 3, its drop in the
        foot cell, which it fails at ``first``."""
        return (_scenario(_LEAST),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``bubble_lift_<rise>``, which must pass in every frame; and, at
        rise 3 only, ``bubble_lift_3_twin``, its twin, which must fail."""
        rise = self._rise
        found = ((f"bubble_lift_{rise}", self.circuit(), self.scenarios(),
                  "pass"),)
        if rise == self.TWIN_RISE:
            found += ((f"bubble_lift_{rise}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the lift asks of whoever keeps it, one sentence a line:
        where to stand to throw, what an item left on the sill needs, where
        the chest is reached, what the water is and what it is held by."""
        rise = self._rise
        return "\n".join((
            f"A bubble lift of rise {rise}: a stack thrown in over the iron "
            f"trapdoor at the foot of the glass shaft rises {rise} blocks "
            f"on the bubbles over the soul sand and is handed by a hopper "
            f"into the chest, one item each 8 ticks.",
            "Throw from the floor the lift stands on: stand at the "
            "trapdoor, within a block of it, on the floor before the sill, "
            "the sill one block over that floor, face it and throw the "
            "stack level or a little up, and it goes in over the sill; "
            "nothing dropped at your feet reaches it.",
            "An item that stops on the sill may stay there: pick it up and "
            "throw it again. The trapdoor is iron, so no hand opens it.",
            f"The chest stands {rise} blocks over that floor, beside the "
            f"top of the shaft, and is reached from the floor at its level; "
            f"nobody walks to it from below.",
            "The flow at the head is the level the game settled from the "
            "lift's sources, read from the captured table: break the glass "
            "round the water and it runs out, and a rerun is refused until "
            "the glass is put back.",
            "No hopper, dust or source of signal stands in the shaft: the "
            "hopper to the chest is judged statically, and what the water "
            "carries from the sill to the hopper is the game's to answer, "
            "at run or tiled.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Stand at the iron trapdoor at the foot of the shaft, within a "
            "block of it on the floor before the sill, face it and throw a "
            "stack level or a little up: it goes in over the sill and "
            "comes up to the chest beside the top. An item left lying on "
            "the sill may stay there; pick it up and throw it again.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lift stood on the ground block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the soul sand at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lift placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        ground block under the soul sand: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


def _box(rise: int) -> tuple:
    """The lift's box at ``rise``, unplaced, grown by one: where nothing may
    lie loose."""
    return ((-3, -1, -3), (3, rise + 3, 2))


@lru_cache(maxsize=None)
def _scenario(rise: int) -> Scenario:
    """BubbleLift's ``rise`` (:meth:`BubbleLift.scenarios`) at ``rise``,
    built once a rise."""
    chest, hopper = (1, rise, 1), (1, rise, 0)
    first = _bound(rise)
    low, high = _box(rise)
    return Scenario("rise", (
        Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
        Drop(BubbleLift.FOOT, _ITEM, _DROPPED),
        Holds(chest, _ITEM, 1, within=first, name="first"),
        Holds(chest, _ITEM, _DROPPED, within=first + _ALL_AFTER,
              name="all"),
        Holds(hopper, None, 0),
        Lying(low, high, None, 0, name="none_left"),
        Unchanged("rest", name="water_as_it_was")))


@lru_cache(maxsize=None)
def _capture(rise: int) -> Scenario:
    """The family ``captures``' scenario at ``rise``
    (:meth:`BubbleLift.capture_scenario`), built once a rise."""
    return Scenario("capture", (
        Wake(settle=_CAPTURE_SETTLE, changes=rise + 1),
        Snapshot("settled"), Wake(settle=_CAPTURE_SETTLE),
        Unchanged("settled", name="rewoken")))
