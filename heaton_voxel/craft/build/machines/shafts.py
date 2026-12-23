"""Shafts: two bubble columns side by side that carry a body up one and
down the other.

Each rule here is a value, as every machine rule is: named by what it asks
for, it gives the :class:`~.circuit.Circuit` it lays, the twin built to
fail beside it, and the scenarios the game's test server is asked, so the
probe (``tools/probe_machines.py --rule BubbleElevator``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`BubbleElevator`, of the family ``elevators``, which answers the
catalog's "water elevator"; the bubble lift for items is ``BubbleLift``'s
(:mod:`.bubbles`) and the piston elevator ``PistonElevator``'s
(:mod:`.lifts`).

**Where the design came from.** A pair of bubble columns, one over soul
sand and one over a magma block, is common knowledge of the game. This
layout is the later track's group 13 design's (``later/group13/DESIGN.md``
4.1), drawn from the game's own ``BubbleColumnBlock``, ``LivingEntity``,
``FlowingFluid``, ``LadderBlock`` and ``MagmaBlock`` (javap 26.4.1) and
laid as its review's development run ``rlift1`` laid it on 2026-12-22. No
grid was consulted. Ours: the two ladders in each opening, which keep the
water in where the plan sketched signs or doors, the wall between the
shafts the ladders hang on, the glass thresholds, ceilings and landing,
and the tiling.

**No water flows in it.** Every water cell is a bubble column
(:meth:`~.parts.Part.bubbles`), whose state is its floor's alone, so
nothing of it is captured and no :meth:`~.parts.Part.stream` is laid.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....nbt import NBTError
from .circuit import Circuit, Port, Tiles
from .parts import Part
from .pistons import _refuse_unready
from .scenario import Present, Scenario, Snapshot, Spawn, Unchanged, Wait, Wake
from .stock import RIDER

__all__ = ["BubbleElevator"]

#: The rule's name, as its refusals say it.
_RULE = "BubbleElevator"

#: The circuit's name and its twin's.
_NAME = "bubble elevator"
_TWIN_NAME = "bubble elevator, on magma"

#: The least rise, and the most: a rise of 2 would be a foot and a head
#: with no level between them to repeat, and 32 is a choice -- the walk's
#: fall scan is 40 cells, so a shaft walked as a whole is at most 32 high
#: (the design's W1).
_LEAST = 3
_MOST = 32

#: The blocks of the mechanism, never the caller's.
_SOUL = "minecraft:soul_sand"
_MAGMA = "minecraft:magma_block"
_GLASS = "minecraft:glass"
_LADDER_UP = "minecraft:ladder[facing=west]"
_LADDER_DOWN = "minecraft:ladder[facing=east]"

#: What the scenario spawns at each shaft's entry: the rider, invulnerable,
#: since the one that rides down stands on the magma 200 ticks
#: (``MagmaBlock.stepOn``). Composed from :data:`.stock.RIDER`, so no id is
#: spelled here.
_RIDER_TAG = f'{{id:"{RIDER}",Invulnerable:1b}}'

#: How long the scenario waits before it counts both riders again.
_STAY = 200

#: What the game gave, ``{rise: (risen, sunk)}``, the ticks from each spawn
#: to the rider counted at the head of the up shaft and at the foot of the
#: down shaft: the design's development runs, every copy and frame alike.
#: Rises 3 and 5 are ``rlift1``'s, the final layout's (rise 3 in eight
#: frames, rise 5 facing south), and ``lift1``'s too; rise 4's pair is
#: ``lift1``'s alone, the prototype before the thresholds and the landing
#: two deep, so for this layout the family's run is what holds it. A
#: measure, never argued.
_MEASURED = {3: (9, 12), 4: (11, 15), 5: (13, 19)}


def _rise(rise) -> int:
    """``rise`` as a :class:`BubbleElevator` keeps it, or the refusal."""
    if isinstance(rise, bool) or not isinstance(rise, int):
        raise TypeError(f"{_RULE}'s rise is a whole number of blocks, "
                        f"{_LEAST} to {_MOST}, not {rise!r}")
    if rise < _LEAST:
        raise NBTError(
            f"{_RULE} rises {_LEAST} to {_MOST} blocks, not {rise}: a rise "
            f"of {_LEAST - 1} or less would be the elevator's foot and its "
            f"head with no level of the shafts between them to repeat, "
            f"which is not built")
    if rise > _MOST:
        raise NBTError(
            f"{_RULE} rises {_MOST} blocks at most, not {rise}: the walk "
            f"that judges its passage counts a fall of 40 cells at most, so "
            f"past it lay a second elevator on the floor the first serves")
    return rise


def _bound(rise: int) -> int:
    """The ticks the scenario gives each ride, ``40 + 8 rise``: a bound,
    above what the game gave at every rise the design's runs rode (67 up
    and 110 down at rise 32), never a tick the rule pins."""
    return 40 + 8 * rise


def _made(rise: int, *, twin: bool, tiled: bool, name: str) -> Circuit:
    """The layout of :class:`BubbleElevator`'s docstring at ``rise``: the
    up shaft on magma, its columns dragging down, where ``twin``; with its
    tiles where ``tiled``."""
    parts: list = []
    volume: dict = {}
    opens = {0, 1, rise, rise + 1}

    def glass(cell):
        parts.append(Part.block(cell, _GLASS))

    parts.append(Part.block((0, -1, 0), _MAGMA if twin else _SOUL))
    parts.append(Part.block((2, -1, 0), _MAGMA))
    for up in range(0, rise + 2):
        parts.append(Part.bubbles((0, up, 0), drag=twin))
        parts.append(Part.bubbles((2, up, 0), drag=True))
        for cell in ((-1, up, 0), (1, up, 0), (3, up, 0),
                     (0, up, -1), (1, up, -1), (2, up, -1)):
            glass(cell)
        for across, ladder in ((0, _LADDER_UP), (2, _LADDER_DOWN)):
            if up in opens:
                parts.append(Part.block((across, up, 1), ladder))
            else:
                glass((across, up, 1))
        glass((1, up, 1))
    for across in (0, 2):
        glass((across, rise + 2, 0))
        glass((across, rise + 2, 1))
    glass((1, -1, 0))
    for across in range(3):
        glass((across, -1, 1))
    for across in range(3):
        for out in (2, 3):
            glass((across, rise - 1, out))
            volume[(across, rise, out)] = "clear"
            volume[(across, rise + 1, out)] = "clear"
    for across in (0, 2):
        volume[(across, 0, 2)] = "clear"
        volume[(across, 1, 2)] = "clear"
    tiles = None
    if tiled:
        cells = {part.at for part in parts} | set(volume)
        unit = tuple(sorted(part.at for part in parts
                            if part.at[1] == 2 and part.at[2] <= 1))
        tail = tuple(sorted(cell for cell in cells
                            if cell[1] >= rise
                            or (cell[1] == rise - 1 and cell[2] >= 2)))
        tiles = Tiles(rise - 2, BubbleElevator.STEP, unit=unit, tail=tail)
    return Circuit(
        parts, name=name,
        ports=[Port("up", BubbleElevator.UP_ENTRY, "south", "entity_in"),
               Port("top", (0, rise, 1), "south", "entity_out"),
               Port("down", (2, rise, 1), "south", "entity_in"),
               Port("out", BubbleElevator.DOWN_EXIT, "south", "entity_out")],
        volume=volume, tiles=tiles)


def _ride_faults(space, near, landing, box) -> list:
    """The reasons a walk over ``space``, a
    :class:`~heaton_voxel.craft.survey.StepSpace`, does not ride as
    :meth:`BubbleElevator.passage` states, ``[]`` where it does: one walk
    by :func:`~heaton_voxel.craft.survey.reachable` with no jump from
    ``near``, the world cell of the doorstep, in ``box``, ``(low, high)``,
    world corners.

    1. ``landing``, the world cell of the landing block, must be reached,
       else ``"nobody rises from <near> to the landing at <landing>"``;
       where nobody can stand on ``near`` that fault alone is the answer;
    2. no cell reached may be stranded, else ``"a rider reaches <cell> and
       has no way back down"``, naming the landing where it is stranded and
       otherwise the first stranded cell in order.

    A module function, so a test hands it a space over any overlay."""
    from ...survey import reachable

    first = f"nobody rises from {near} to the landing at {landing}"
    if space.stand_top(*near) is None:
        return [first]
    low, high = box
    walked = reachable(space, near, low, high, allow_jump=False)
    faults = []
    if landing not in walked.reached:
        faults.append(first)
    if walked.stranded:
        cell = (landing if landing in walked.stranded
                else min(walked.stranded))
        faults.append(f"a rider reaches {cell} and has no way back down")
    return faults


class BubbleElevator:
    """Two shafts of bubble columns side by side that carry a body up
    ``rise`` blocks in one and down again in the other: the catalog's
    "water elevator".

    ``rise`` is how far the upper floor stands over the lower: ``3`` to
    :attr:`MOST`, 32 (:attr:`UNITS`, 3, 4 and 5, are what the game runs; 6
    to 32 are ``tiled``). Nothing else is the caller's: the soul sand, the
    magma block, the glass, the ladders and the water are the mechanism's.

    **The mechanism.** Water over soul sand is a bubble column that pushes
    what is in it up, and water over a magma block one that drags it down
    (``BubbleColumnBlock.entityInside``); a column's water drowns nothing
    (``LivingEntity.baseTick``). Each shaft opens through two ladders hung
    on the glass between the shafts: a ladder takes only a water source,
    and the one column cell beside it is a source of its own, so it stays
    dry (``SimpleWaterloggedBlock``, ``FlowingFluid.getNewLiquid``), while
    a body walks through it. A body that walks in at the foot of the up
    shaft is lifted to its glass ceiling, its feet at ``rise`` and a fifth,
    where the top opening is exactly its height; it walks out over the
    sill onto the landing, two cells along it (east, before it is
    turned), in at the top of the down shaft,
    and sinks to the magma block, which burns what stands on it unless it
    sneaks (``MagmaBlock.stepOn``).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=-1`` the floor course, which a machine
    may write.

    ================================================  ======================
    cells                                             part
    ================================================  ======================
    ``(0, -1, 0)``; ``(2, -1, 0)``                    soul sand; a magma
                                                      block
    ``(0, y, 0)``, ``(2, y, 0)``, ``y`` 0 to          ``Part.bubbles``,
    ``rise + 1``                                      pushing up; dragging
                                                      down
    ``(-1, y, 0)``, ``(1, y, 0)``, ``(3, y, 0)``,     glass: the walls, the
    ``(0..2, y, -1)``                                 wall between
    ``(0, y, 1)``, ``(2, y, 1)``, ``y`` in 0, 1,      a ladder, facing west
    ``rise``, ``rise + 1``                            and east: hung on
                                                      ``(1, y, 1)``
    ``(0..2, y, 1)`` otherwise                        glass
    ``(0, rise + 2, 0..1)``, ``(2, rise + 2, 0..1)``  glass: the ceilings
                                                      and lintels
    ``(1, -1, 0)``, ``(0..2, -1, 1)``                 glass: the thresholds
    ``(0..2, rise - 1, 2..3)``                        glass: the landing
    ================================================  ======================

    ``11 rise + 38`` blocks. Volume: the two cells over each landing cell
    and the two before each foot opening, ``clear``. Ports, each facing
    south: ``up`` ``(0, 0, 1)`` and ``down`` ``(2, rise, 1)``,
    ``entity_in``; ``top`` ``(0, rise, 1)`` and ``out`` ``(2, 0, 1)``,
    ``entity_out``. No hand port, no net, no stroke, no signal. Tiles: step
    ``(0, 1, 0)``, ``rise - 2`` copies of the eleven cells of level 2 --
    both columns, their walls, the wall between and the jamb row -- the
    head everything under level 2, the tail every cell from level ``rise``
    up and the landing with its clear cells. No item, so no filling class.

    **The landing is the stub of an upper floor.** It has no rail, and the
    outer side of each top opening is open air: where the elevator stands
    alone, the landing's edge is a drop of ``rise`` blocks. A rail would
    shut a rider in at the top, since the landing is where the owner's
    own floor joins, so none is laid (the design's owner question 9), and
    :meth:`passage` is walked in the rule's own columns.

    **The twin** (:meth:`twin`, rise 3) stands its up shaft on a magma
    block, its columns written dragging, as their floor gives them: it is
    at rest, and nothing rises. It declares no tiles.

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
    #: The step from one level of the shafts to the next.
    STEP = (0, 1, 0)
    #: Where a rider walks in at the foot of the up shaft, and out at the
    #: foot of the down shaft: the ladder cells of the foot openings.
    UP_ENTRY = (0, 0, 1)
    DOWN_EXIT = (2, 0, 1)
    #: The cells the scenario spawns its riders in, local: the foot of the
    #: up shaft, and the top of the down shaft is ``(2, rise, 0)``.
    UP_FOOT = (0, 0, 0)
    #: Where the walk of :meth:`passage` starts: the floor block before the
    #: up shaft's foot opening.
    DOORSTEP = (0, -1, 2)

    __slots__ = ("_rise", "_memo")

    def __init__(self, rise):
        set_ = object.__setattr__
        set_(self, "_rise", _rise(rise))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a BubbleElevator is immutable")

    def __delattr__(self, name):
        raise AttributeError("a BubbleElevator is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "BubbleElevator":
        return self

    def __deepcopy__(self, memo) -> "BubbleElevator":
        return self

    def __reduce__(self):
        return BubbleElevator, (self._rise,)

    # -- what it is ----------------------------------------------------------

    @property
    def rise(self) -> int:
        """How far the upper floor stands over the lower: 3 to
        :attr:`MOST`."""
        return self._rise

    @property
    def landing(self) -> tuple:
        """The landing block the walk of :meth:`passage` must reach, local,
        ``(0, rise - 1, 2)``: the cell before the up shaft's top opening."""
        return (0, self._rise - 1, 2)

    @property
    def casing(self) -> None:
        """None: it has no casing, every block of it the mechanism's -- the
        soul sand, the magma block, the glass, the ladders and the water --
        so ``lamp_switch.lay``'s first line names none."""
        return None

    def __eq__(self, other) -> bool:
        if not isinstance(other, BubbleElevator):
            return NotImplemented
        return self._rise == other._rise

    def __hash__(self) -> int:
        return hash((BubbleElevator, self._rise))

    def __repr__(self) -> str:
        return f"<BubbleElevator rise={self._rise}>"

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The elevator, unplaced, named ``"bubble elevator"``: what a
        session places and what the game runs (:meth:`cases`). It declares
        its tiles."""
        return self._memoized("circuit", lambda: _made(
            self._rise, twin=False, tiled=True, name=_NAME))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"bubble elevator, on
        magma"``: rise 3, whatever this elevator's, its up shaft on a magma
        block and its columns dragging down. It declares no tiles."""
        return self._memoized("twin", lambda: _made(
            _LEAST, twin=True, tiled=False, name=_TWIN_NAME))

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{rise: (risen, sunk)}``, at the rises of
        :attr:`UNITS` alone: the ticks from the spawn at the up shaft's
        foot to the rider counted at its head, and from the spawn at the
        down shaft's top to the rider counted at its foot -- 9 and 12, 11
        and 15, 13 and 19 at rises 3, 4 and 5. Measured, never argued: the
        design's development runs gave them -- rise 4's only of the
        prototype, before the thresholds and the landing two deep -- and the
        family's run holds the rule to them. The rise came to ``2 rise + 3`` at every rise ridden,
        67 at 32; no formula is claimed for the fall."""
        return MappingProxyType(dict(_MEASURED))

    def bound(self) -> int:
        """The ticks the scenario gives each ride, ``40 + 8 rise``: a
        bound, never a tick the rule pins."""
        return _bound(self._rise)

    def measures(self) -> dict:
        """What :meth:`scenarios` measures at this rise, ``{"ride":
        {"risen": ticks, "sunk": ticks}}``, where the rise is one of
        :attr:`UNITS`; ``{}`` at a tiled rise, of which nothing is
        pinned."""
        found = _MEASURED.get(self._rise)
        if found is None:
            return {}
        return {"ride": {"risen": found[0], "sunk": found[1]}}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(ride,)``.

        ``ride`` (format 5, a plan with entities, the bench's environment):
        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest",
        name="at_rest")``; a rider spawned with no free will in the up
        shaft's foot cell ``(0, 0, 0)``, invulnerable, its tag composed
        from ``stock.RIDER``, and counted once in the top two cells of the
        up shaft within :meth:`bound` (``risen``); a second spawned in the
        down shaft's top cell ``(2, rise, 0)`` and counted once in its
        foot cell within :meth:`bound` (``sunk``); a wait of 200 ticks and
        both counted again where they were (``stays_up``,
        ``stays_down``); and ``Unchanged("rest",
        name="water_as_it_was")``."""
        return (_scenario(self._rise),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``ride`` at rise 3, which it fails
        at ``risen``."""
        return (_scenario(_LEAST),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``bubble_elevator_<rise>``, which must pass in every frame; and, at
        rise 3 only, ``bubble_elevator_3_twin``, its twin, which must
        fail."""
        rise = self._rise
        found = ((f"bubble_elevator_{rise}", self.circuit(),
                  self.scenarios(), "pass"),)
        if rise == self.TWIN_RISE:
            found += ((f"bubble_elevator_{rise}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the elevator asks of whoever keeps it, one sentence a line:
        how to ride it, that the landing has no rail and how far the drop
        off it is, the magma at the foot, the ladders, and what is
        judged."""
        rise = self._rise
        return "\n".join((
            f"A bubble elevator of rise {rise}: walk into the opening at its "
            f"foot over the soul sand and the bubbles carry you up {rise} "
            f"blocks to stop under the glass; step out onto the landing, "
            f"walk two cells along it to the other top opening, the one "
            f"over the magma block, step in, and the bubbles take you down.",
            f"The landing is the stub of an upper floor and has no rail: "
            f"where the elevator stands alone, its edges -- beside each top "
            f"opening on the side away from the other, and along the "
            f"landing's front -- are a drop of {rise} blocks to the floor it "
            f"stands on.",
            "You land on the magma block at the foot of the down shaft, "
            "which burns what stands on it: hold sneak as you land, and "
            "walk out of the opening there.",
            "Each opening is two ladders hung on the glass between the "
            "shafts: a ladder keeps the water in, and you walk through it.",
            "No redstone, no casing and no net: what its water carries from "
            "one opening to the other, and when, is the game's to answer, "
            "at run or tiled; the walk from the foot to the landing and "
            "home again, in the rule's own columns, is judged here.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            f"Walk into the foot opening over the soul sand to rise "
            f"{self._rise} blocks, step out onto the landing, walk two cells "
            f"along it into the other top opening to sink, and hold sneak "
            f"as you land on the magma block; the landing has no rail, and "
            f"its edge is a drop of {self._rise} blocks.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The elevator stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the soul sand in that floor block's
        course at ``(x, y, z)`` itself."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The elevator placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this elevator or its twin, laid over the world -- its cells, its
        volume as air -- so it reads the same before the machine is written
        and after. One walk by :func:`~heaton_voxel.craft.survey.reachable`
        with no jump, a column that pushes up a way up and never a way down
        (``StepSpace.rises``), from :attr:`DOORSTEP`'s world cell, in the
        box of the rule's own columns alone -- ``across`` 0 to 2, ``out`` 0
        to 3, ``up`` -2 to ``rise + 4``, turned with the frame -- since the
        landing has no rail, the outer side of each top opening is open,
        and a walk that counts a fall as a move comes home off any open
        edge (:func:`_ride_faults`):

        1. the landing, :attr:`landing`'s world cell, must be reached, else
           ``"nobody rises from <doorstep> to the landing at <cell>"``;
        2. nothing reached may be stranded, else ``"a rider reaches <cell>
           and has no way back down"``. Since the walk is held to the
           rule's own columns, this clause fires too where the world cuts
           the foot of the down shaft off from the doorstep within them --
           a pillar two high in the two cells before the wall between the
           shafts -- though a rider does come down: "no way back down" is
           then "no way back to the doorstep within the elevator's own
           columns".

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one, as
        :meth:`.hidden.HiddenDoor.passage` refuses them."""
        from ...survey import StepSpace
        from .._common import AIR

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        rise = (self._rise if placed.unplaced() == self.circuit()
                else _LEAST)
        corners = (placed.world_cell((0, -2, 0)),
                   placed.world_cell((2, rise + 4, 3)))
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        space = StepSpace(save, overlay=rest, dimension=dimension)
        return _ride_faults(space, placed.world_cell(self.DOORSTEP),
                            placed.world_cell((0, rise - 1, 2)), (low, high))


@lru_cache(maxsize=None)
def _scenario(rise: int) -> Scenario:
    """BubbleElevator's ``ride`` (:meth:`BubbleElevator.scenarios`) at
    ``rise``, built once a rise."""
    bound = _bound(rise)
    head = ((0, rise, 0), (0, rise + 1, 0))
    foot = ((2, 0, 0), (2, 0, 0))
    up, down = {"key": "spawned:up"}, {"key": "spawned:down"}
    return Scenario("ride", (
        Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
        Spawn("up", BubbleElevator.UP_FOOT, _RIDER_TAG, free_will=False),
        Present(RIDER, *head, up, count=1, within=bound, name="risen"),
        Spawn("down", (2, rise, 0), _RIDER_TAG, free_will=False),
        Present(RIDER, *foot, down, count=1, within=bound, name="sunk"),
        Wait(_STAY),
        Present(RIDER, *head, up, count=1, name="stays_up"),
        Present(RIDER, *foot, down, count=1, name="stays_down"),
        Unchanged("rest", name="water_as_it_was")))
