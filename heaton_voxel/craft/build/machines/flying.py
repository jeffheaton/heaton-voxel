"""Flyers: the machines that move themselves.

Each rule here is a value, as every machine rule is: named by what it is
made of, it gives the :class:`~.circuit.Circuit` it lays, the twin built
to fail beside it, and the scenarios the game's test server is asked, so
the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`FlyingMachine`, which answers the catalog's request "slime and
honey flying machines" (``catalog.RULES``): an engine of eight blocks that
walks itself between two obsidian docks, a lever at each dock sending it
to the other.

**Where the design came from.** The family is the standard two-way engine
of observers and sticky pistons that the Minecraft Wiki's "Tutorial:Flying
machines" describes; no grid of it was consulted or copied. Ours, from the
parts' own code (javap 26.3, group 4's design, section 2): the eight-block
flat engine, each observer directly behind its own piston so that no
sticky block is ever powered, the docks, the lamp at the top dock of an
upright machine, and the layout. The facts it rests on, each read off the
26.3 bytecode:

* an observer moved by a piston pulses as it lands -- the moving piston
  sets its block down through ``Block.updateFromNeighbourShapes``, which
  asks every side, and ``ObserverBlock.updateShape`` schedules its tick for
  an update from the side it watches; on 2 ticks later, off 2 after that;
* an observer gives 15 only toward the side opposite the one it watches
  (``getSignal``), and a piston reads every neighbor but the one it faces
  (``PistonBaseBlock.getNeighborSignal``), so an observer behind a piston
  powers it, and slime and honey need not conduct;
* a sticky piston whose power ends while the block it pushed is still a
  moving piston two before it **leaves that block** where its extension
  put it (``checkIfExtend`` sends event 2, ``triggerEvent`` ends the travel
  and pulls nothing): an observer's pulse of 2 ticks is shorter than a
  stroke, so the piston that pushes the lead half leaves it, and the
  piston that reached into an empty gap pulls the trailing half up;
* a retracted piston is pushed and pulled like any block, an observer is
  ``PUSH_PULL``, and obsidian is pushed by nothing: a line that meets it
  fails whole, which is the stop;
* a sticky block drags what stands beside it and behind it, only where
  that can move, and slime and honey do not stick to each other: the ring
  of cells round the corridor is kept clear;
* a piston is powered by what would power the cell above it too
  (quasi-connectivity), so a lever in the cell the top observer of an
  upright machine watches would hold the piston under it out and stall
  the engine: the top lever lights a lamp, and the observer watches the
  lamp (``RedstoneLampBlock``: lit at once, dark on a tick 4 on).

The prototypes the design flew are ``core-set/group4/proto/fly.py`` and
``fly2.py`` (development runs of 2026-12-01, nothing written); the cells
here are theirs.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....nbt import NBTError
from ...geometry import OPPOSITE, Frame, heading_of
from .circuit import HAND, Circuit, Flight, Port, Tiles
from .parts import Part
from .scenario import (
    Expect,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
)

__all__ = ["FlyingMachine"]

#: The circuit's name, and its twin's.
_NAME = "flying machine"
_TWIN_NAME = "flying machine, lead piston not sticky"

#: The rule's name, as its refusals say it.
_RULE = "FlyingMachine"

_OBSIDIAN = "minecraft:obsidian"
_AIR = "minecraft:air"

#: The flights' names, and the ports' names.
_OUT, _BACK = "out", "back"
_LAUNCH, _RECALL = "launch", "recall"

#: The cells a sticky block passes beside, one slice of the corridor, as
#: offsets of a corridor cell pair: level, at ``(x, 1, 0)`` and ``(x, 1,
#: 1)``; upright, at ``(0, y, 0)`` and ``(1, y, 0)``.
_LEVEL_RING = ((0, -1, 0), (0, -1, 1), (0, 1, 0), (0, 1, 1), (0, 0, -1),
               (0, 0, 2))
_UPRIGHT_RING = ((-1, 0, 0), (2, 0, 0), (0, 0, -1), (1, 0, -1), (0, 0, 1),
                 (1, 0, 1))

#: Game ticks of a leg after its lever: 2 to the first pulse, 10 a block,
#: 2 for the last pulse against the stop; and 4 more where the leg is
#: started by pushing the top lever back, since the lamp the top observer
#: watches goes dark on a tick scheduled 4 on.
_FIRST, _PER_BLOCK, _LAST, _LAMP_DARK = 2, 10, 2, 4


def _distance(distance) -> int:
    """``distance`` as the machine keeps it, or the refusal."""
    if isinstance(distance, bool) or not isinstance(distance, int):
        raise TypeError(f"{_RULE}'s distance is a whole number of blocks "
                        f"flown, 1 or more, not {distance!r}")
    if distance < 1:
        raise NBTError(f"{_RULE} flies 1 block or more, not {distance}")
    return distance


def _choice(value, choices, argument: str) -> str:
    """``value`` if it is one of ``choices``, or the refusal."""
    if not isinstance(value, str):
        raise TypeError(f"{_RULE}'s {argument} is one of "
                        f"{', '.join(repr(c) for c in choices)}, not "
                        f"{value!r}")
    if value not in choices:
        raise NBTError(f"{_RULE} has no {argument} {value!r}: it is one of "
                       f"{', '.join(repr(c) for c in choices)}")
    return value


class FlyingMachine:
    """An engine of eight blocks that flies ``distance`` blocks between two
    docks of obsidian, out at one lever and back at the other: the
    catalog's "slime and honey flying machines".

    ``distance`` is the whole blocks flown, 1 or more (:attr:`DISTANCES`,
    1 to 3, are what the game is asked; any other is ``tiled``).
    ``heading`` is ``"level"``, flying out along local east, so its eight
    frames are the four compass headings in both hands; ``"up"``, resting
    at the bottom dock and flying up; or ``"down"``, the same layout
    resting at the top dock. ``sticky`` is ``"slime"`` or ``"honey"``, all
    four sticky blocks the same. There is no casing (:attr:`casing` is
    None): the docks are obsidian, fixed.

    **The mechanism.** Two halves, each two sticky blocks in line, a sticky
    piston beside one and an observer beside the other, directly behind
    that piston. The halves are one another turned half round, so each
    piston's face lies on the other half's sticky block. The launch
    observer sees its lever and pulses into the trailing half's piston,
    which pushes the lead half one block and, its pulse over before the
    stroke is, leaves it. The lead half's observer lands, pulses into its
    own piston, which reaches back into the gap and, its arm having pushed
    nothing, pulls the trailing half up. That half's observer lands and the
    cycle repeats: 10 ticks a block. At a stop the lead half's line meets
    obsidian, the push fails whole, and the engine stands retracted and
    whole. The other lever starts the same cycle the other way. No sticky
    block is ever powered.

    **The layout**, local ``(across, up, out)`` designed facing south, the
    frame's origin the floor block under ``(0, 0, 0)``; ``d`` is
    ``distance`` and ``S`` the sticky block. Level, at rest:

    ==============================  ======================================
    cell                            part
    ==============================  ======================================
    ``(0, 1, 0)``                   obsidian, the near stop
    ``(0, 1, 1)``                   a lever on the block to its north;
                                    port ``launch``
    ``(1, 1, 0)``, ``(2, 1, 0)``    ``S``, ``S`` (trailing half)
    ``(1, 1, 1)``                   an observer watching west
    ``(2, 1, 1)``                   a sticky piston pushing east
    ``(3, 1, 0)``                   a sticky piston pushing west
    ``(4, 1, 0)``                   an observer watching east
    ``(3, 1, 1)``, ``(4, 1, 1)``    ``S``, ``S`` (lead half)
    ``(d + 5, 1, 1)``               obsidian, the far stop
    ``(d + 5, 1, 0)``               a lever on the block to its south;
                                    port ``recall``
    ==============================  ======================================

    Volume: ``flight`` at ``(x, 1, 0)`` and ``(x, 1, 1)`` for ``x`` in 5
    to ``d + 4``; ``clear`` at ``(x, 0, 0)``, ``(x, 0, 1)``, ``(x, 2,
    0)``, ``(x, 2, 1)``, ``(x, 1, -1)`` and ``(x, 1, 2)`` for ``x`` in 0
    to ``d + 5``: every cell a sticky block passes beside. The engine
    flies one clear cell over the floor and writes nothing at ``up=0`` or
    below.

    Upright, resting low (``heading="up"``), all at ``out=0``:

    ==============================  ======================================
    cell                            part
    ==============================  ======================================
    ``(0, 0, 0)``                   obsidian, the bottom stop
    ``(1, 0, 0)``                   a lever on the block to its west; port
                                    ``launch``
    ``(0, 1, 0)``, ``(0, 2, 0)``    ``S``, ``S``
    ``(1, 1, 0)``                   an observer watching down
    ``(1, 2, 0)``                   a sticky piston pushing up
    ``(0, 3, 0)``                   a sticky piston pushing down
    ``(0, 4, 0)``                   an observer watching up
    ``(1, 3, 0)``, ``(1, 4, 0)``    ``S``, ``S``
    ``(1, d + 5, 0)``               obsidian, the top stop
    ``(0, d + 5, 0)``               a redstone lamp, which the top observer
                                    watches
    ``(1, d + 6, 0)``               obsidian
    ``(0, d + 6, 0)``               a lever on the block to its east, over
                                    the lamp; port ``recall``
    ==============================  ======================================

    Volume: ``flight`` at ``(0, y, 0)`` and ``(1, y, 0)`` for ``y`` in 5
    to ``d + 4``; ``clear`` at ``(-1, y, 0)``, ``(2, y, 0)``, ``(0, y,
    -1)``, ``(1, y, -1)``, ``(0, y, 1)`` and ``(1, y, 1)`` for ``y`` in 0
    to ``d + 5``. ``heading="down"`` is the same cells with the eight
    engine blocks ``d`` higher, the ``flight`` cells ``y`` in 1 to ``d``,
    and the ports' names exchanged: ``launch`` is the top lever.

    **Ports**, both hand ports: level, ``launch`` stood at ``(0, -1, 2)``
    and ``recall`` at ``(d + 5, -1, -1)``; upright, the bottom lever stood
    at ``(1, -1, 1)``. The top lever hangs ``d + 6`` up with nothing to
    stand on, so its port is not walked to (``walked=False``): the writer's
    walk leaves it out and its result names it. Resting low that is
    ``recall``; resting high it is ``launch``, started from the air or by
    the owner's own way up. :attr:`doorstep` is the floor block one beyond
    the walked lever's stand: level ``(0, -1, 3)``, upright ``(1, -1,
    2)``.

    **Flights**, each cell where its piston stands when its travel is made
    in the flight's first cycle: level, ``out`` from ``launch`` --
    ``(2, 1, 1)`` extends and drops, ``(4, 1, 0)`` extends and retracts --
    step ``(1, 0, 0)``, ``d`` cycles, carrying the eight; and ``back`` from
    ``recall`` after it -- ``(d + 3, 1, 0)`` extends and drops, ``(d + 1,
    1, 1)`` extends and retracts -- step ``(-1, 0, 0)``. Upright likewise,
    climbing with ``(1, 2, 0)`` and ``(0, 4, 0)``, step ``(0, 1, 0)``, and
    coming down with ``(0, d + 3, 0)`` and ``(1, d + 1, 0)``, step ``(0,
    -1, 0)``; resting high, ``out`` is the way down. A circuit that
    declares a flight is destructive: it is written only with
    ``allow_destruction=True``, from a worksite's builder. No strokes and
    no nets: an observer's pulse is play, which the static model does not
    follow, so it is written at ``run`` or ``tiled`` only.

    **Tiles**: step along the corridor away from the low or near dock,
    ``(1, 0, 0)`` level and ``(0, 1, 0)`` upright whichever way it rests
    (so resting high it is not ``out``'s step), ``count`` the distance,
    the unit one slice of corridor -- its two ``flight`` cells and six
    ``clear`` cells, level at ``x = 5``, upright at ``y = 5``, resting
    high at ``y = 1`` -- and the tail everything past the last slice:
    the far dock, and resting high the engine and the top dock too.

    **The twin** (:meth:`twin`) is the same layout with the piston whose
    return pulls the trailing half plain: the lead half goes one block and
    the trailing half is never pulled. The catalog asks the game of the
    level slime twin at distance 3, whose piston at ``(3, 1, 0)`` is
    plain; the motion model replays one whole cycle of it and is torn at
    the first travel of cycle 2, where no piston stands. It declares no
    tiles.

    **What it is honest about.** It carries only its own eight blocks; a
    block left in its corridor or against its slime is no part of any
    flight, and the writer refuses one. A chunk border in its path is not
    judged. A level flight of 62 blocks or more heading north or south
    stands at a seamed site wherever it is placed, and the shipped table
    cannot write it (group 4's design, G5). :meth:`describe` says it in
    words.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``distance`` that is no
    whole number (a ``TypeError``, a bool among them) or less than 1 (an
    ``NBTError``); a ``heading`` or ``sticky`` that is no string (a
    ``TypeError``) or not one of its choices (an ``NBTError``).

    Immutable and hashable: equal to another when its distance, heading and
    sticky block are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The distances the catalog samples, which the game is asked.
    DISTANCES = (1, 2, 3)
    #: The headings it is built in.
    HEADINGS = ("level", "up", "down")
    #: Its sticky blocks.
    STICKIES = ("slime", "honey")

    __slots__ = ("_distance", "_heading", "_sticky", "_memo")

    def __init__(self, distance, *, heading="level", sticky="slime"):
        set_ = object.__setattr__
        set_(self, "_distance", _distance(distance))
        set_(self, "_heading", _choice(heading, self.HEADINGS, "heading"))
        set_(self, "_sticky", _choice(sticky, self.STICKIES, "sticky"))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a FlyingMachine is immutable")

    def __delattr__(self, name):
        raise AttributeError("a FlyingMachine is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "FlyingMachine":
        return self

    def __deepcopy__(self, memo) -> "FlyingMachine":
        return self

    def __reduce__(self):
        return _rebuilt, (self._distance, self._heading, self._sticky)

    # -- what it is ----------------------------------------------------------

    @property
    def distance(self) -> int:
        """The whole blocks flown, 1 or more."""
        return self._distance

    @property
    def heading(self) -> str:
        """``"level"``, ``"up"`` or ``"down"``."""
        return self._heading

    @property
    def sticky(self) -> str:
        """``"slime"`` or ``"honey"``."""
        return self._sticky

    @property
    def casing(self) -> None:
        """None: it has no casing; its docks are obsidian, fixed."""
        return None

    @property
    def upright(self) -> bool:
        """Whether it flies up and down."""
        return self._heading != "level"

    @property
    def step(self) -> tuple:
        """The local step of its flight ``out``: level ``(1, 0, 0)``, up
        ``(0, 1, 0)``, down ``(0, -1, 0)``."""
        return {"level": (1, 0, 0), "up": (0, 1, 0),
                "down": (0, -1, 0)}[self._heading]

    @property
    def doorstep(self) -> tuple:
        """The local floor block one beyond the walked lever's stand:
        level ``(0, -1, 3)``, upright ``(1, -1, 2)``."""
        return (1, -1, 2) if self.upright else (0, -1, 3)

    def engine(self, k: int) -> tuple:
        """The local cells of the engine's eight blocks, ``k`` blocks from
        its bottom or near dock: ``k`` 0 is the near dock of a level or
        upright machine, ``k == distance`` the far one."""
        if self.upright:
            return tuple(sorted((x, k + y, 0) for x in (0, 1)
                                for y in (1, 2, 3, 4)))
        return tuple(sorted((k + x, 1, z) for x in (1, 2, 3, 4)
                            for z in (0, 1)))

    @property
    def rest(self) -> int:
        """Where the engine rests, as :meth:`engine` counts: ``distance``
        resting high, else 0."""
        return self._distance if self._heading == "down" else 0

    def _key(self) -> tuple:
        return (self._distance, self._heading, self._sticky)

    def __eq__(self, other) -> bool:
        if not isinstance(other, FlyingMachine):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((FlyingMachine, self._key()))

    def __repr__(self) -> str:
        return (f"<FlyingMachine distance={self._distance} "
                f"heading={self._heading} sticky={self._sticky}>")

    # -- its circuits --------------------------------------------------------

    def _engine_parts(self, k: int, plain: bool) -> list:
        """The engine's eight parts ``k`` blocks along, the piston whose
        return pulls the trailing half plain where ``plain``."""
        S = Part.slime if self._sticky == "slime" else Part.honey
        if self.upright:
            # The pulling piston is the one that pushes down when the
            # engine climbs, and up when it comes down.
            down_plain = plain and self._heading == "up"
            up_plain = plain and self._heading == "down"
            return [S((0, k + 1, 0)), S((0, k + 2, 0)),
                    Part.observer((1, k + 1, 0), watching="down"),
                    Part.piston((1, k + 2, 0), pushing="up",
                                sticky=not up_plain),
                    Part.piston((0, k + 3, 0), pushing="down",
                                sticky=not down_plain),
                    Part.observer((0, k + 4, 0), watching="up"),
                    S((1, k + 3, 0)), S((1, k + 4, 0))]
        return [S((k + 1, 1, 0)), S((k + 2, 1, 0)),
                Part.observer((k + 1, 1, 1), watching="west"),
                Part.piston((k + 2, 1, 1), pushing="east", sticky=True),
                Part.piston((k + 3, 1, 0), pushing="west",
                            sticky=not plain),
                Part.observer((k + 4, 1, 0), watching="east"),
                S((k + 3, 1, 1)), S((k + 4, 1, 1))]

    def _made(self, name: str, plain: bool, tiled: bool) -> Circuit:
        """The layout of :class:`FlyingMachine`'s docstring; the twin's
        where ``plain``, with its tiles where ``tiled``."""
        d = self._distance
        parts = self._engine_parts(self.rest, plain)
        volume: dict = {}
        if not self.upright:
            parts += [Part.block((0, 1, 0), _OBSIDIAN),
                      Part.lever((0, 1, 1), on="north"),
                      Part.block((d + 5, 1, 1), _OBSIDIAN),
                      Part.lever((d + 5, 1, 0), on="south")]
            ports = [Port(_LAUNCH, (0, 1, 1), "south", HAND,
                          stand=(0, -1, 2)),
                     Port(_RECALL, (d + 5, 1, 0), "north", HAND,
                          stand=(d + 5, -1, -1))]
            flights = [
                Flight(_OUT, _LAUNCH,
                       (((2, 1, 1), "extend"), ((2, 1, 1), "drop"),
                        ((4, 1, 0), "extend"), ((4, 1, 0), "retract")),
                       (1, 0, 0), d, carries=self.engine(0)),
                Flight(_BACK, _RECALL,
                       (((d + 3, 1, 0), "extend"), ((d + 3, 1, 0), "drop"),
                        ((d + 1, 1, 1), "extend"),
                        ((d + 1, 1, 1), "retract")),
                       (-1, 0, 0), d, after=_OUT)]
            for x in range(5, d + 5):
                volume[(x, 1, 0)] = volume[(x, 1, 1)] = "flight"
            for x in range(0, d + 6):
                for dx, dy, dz in _LEVEL_RING:
                    volume[(x + dx, 1 + dy, dz)] = "clear"
            axis = 0
            unit_at, tail_from = 5, d + 5
        else:
            parts += [Part.block((0, 0, 0), _OBSIDIAN),
                      Part.lever((1, 0, 0), on="west"),
                      Part.block((1, d + 5, 0), _OBSIDIAN),
                      Part.lamp((0, d + 5, 0)),
                      Part.block((1, d + 6, 0), _OBSIDIAN),
                      Part.lever((0, d + 6, 0), on="east")]
            low, high = ((_LAUNCH, _RECALL) if self._heading == "up"
                         else (_RECALL, _LAUNCH))
            ports = [Port(low, (1, 0, 0), "south", HAND, stand=(1, -1, 1)),
                     Port(high, (0, d + 6, 0), "west", HAND, walked=False)]
            climb = (((1, 2, 0), "extend"), ((1, 2, 0), "drop"),
                     ((0, 4, 0), "extend"), ((0, 4, 0), "retract"))
            descend = (((0, d + 3, 0), "extend"), ((0, d + 3, 0), "drop"),
                       ((1, d + 1, 0), "extend"), ((1, d + 1, 0), "retract"))
            if self._heading == "up":
                flights = [Flight(_OUT, _LAUNCH, climb, (0, 1, 0), d,
                                  carries=self.engine(0)),
                           Flight(_BACK, _RECALL, descend, (0, -1, 0), d,
                                  after=_OUT)]
                corridor = range(5, d + 5)
                unit_at, tail_from = 5, d + 5
            else:
                flights = [Flight(_OUT, _LAUNCH, descend, (0, -1, 0), d,
                                  carries=self.engine(d)),
                           Flight(_BACK, _RECALL, climb, (0, 1, 0), d,
                                  after=_OUT)]
                corridor = range(1, d + 1)
                unit_at, tail_from = 1, d + 1
            for y in corridor:
                volume[(0, y, 0)] = volume[(1, y, 0)] = "flight"
            for y in range(0, d + 6):
                for dx, dy, dz in _UPRIGHT_RING:
                    volume[(dx, y + dy, dz)] = "clear"
            axis = 1
        tiles = None
        if tiled:
            cells = {part.at for part in parts} | set(volume)
            step = (1, 0, 0) if axis == 0 else (0, 1, 0)
            tiles = Tiles(d, step,
                          unit=tuple(sorted(c for c in cells
                                            if c[axis] == unit_at)),
                          tail=tuple(sorted(c for c in cells
                                            if c[axis] >= tail_from)))
        return Circuit(parts, name=name, ports=ports, volume=volume,
                       flights=flights, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The flying machine, unplaced, named ``"flying machine"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_NAME, False, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"flying machine, lead
        piston not sticky"``: the same parts and flights with the piston
        whose return pulls the trailing half plain -- level, the one at
        ``(3, 1, 0)`` -- so the lead half goes one block and the trailing
        half is never pulled. It differs from :meth:`circuit` in that
        piston's block alone, and declares no tiles."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, True, False))

    # -- what the game is asked ----------------------------------------------

    def _top_pushed_back(self) -> str:
        """The name of the ``Still`` that ends the leg started by pushing
        the top lever back, or ``""`` for a level machine."""
        return {"level": "", "up": "back_2", "down": "out_2"}[self._heading]

    def arithmetic(self) -> MappingProxyType:
        """Each leg of :meth:`scenarios`' ``trip``, ``{Still name:
        ticks}``: still ``4 + 10 d`` game ticks after its lever -- 2 to the
        first pulse, 10 a block, 2 for the last pulse against the stop --
        and 4 more for the leg the top lever's push back starts, since the
        lamp goes dark on a tick scheduled 4 on: ``back_2`` resting low,
        ``out_2`` resting high. The prototypes' runs measured these to the
        tick at distances 1, 2, 3 and 12."""
        leg = _FIRST + _PER_BLOCK * self._distance + _LAST
        pushed = self._top_pushed_back()
        return MappingProxyType({
            name: leg + (_LAMP_DARK if name == pushed else 0)
            for name in ("out_1", "back_1", "out_2", "back_2")})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: ``{"trip": arithmetic()}``."""
        return {"trip": dict(self.arithmetic())}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(trip,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``; then
        two round trips. Each out leg: a ``Use`` of the ``launch`` lever's
        cell, a ``Still`` within ``40 + 12 d`` ticks (``60 + 12 d``
        upright) named ``out_1`` or ``out_2``, then at once eight
        ``Expect``s of the engine's blocks at the far dock, each state
        whole, and an ``Expect`` of air in each rest cell the far pose
        leaves. Each back leg: a ``Use`` of the ``recall`` lever's cell, a
        ``Still`` named ``back_1`` or ``back_2``, and eight ``Expect``s of
        the engine at rest. The levers are named by their cells, since the
        probe maps a scenario's cells through each frame and refuses a
        port's name left in one. The first round takes ``Snapshot("out_1")`` and
        ``Snapshot("back_1")`` at once after their ``Still``s, the flight
        poses gate 8 replays the motion model between. After two round
        trips both levers are back off, so the box must stand exactly as it
        did: ``Unchanged("rest", name="restored")``. Each ``Still``'s
        measure is :meth:`arithmetic`'s."""
        return self._memoized("scenarios", lambda: (self._trip(),))

    def _trip(self) -> Scenario:
        circuit = self.circuit()
        d = self._distance
        far = circuit.flight_pose(_OUT, d)
        home = circuit.flight_pose(_BACK, d)
        rest_cells = self.engine(self.rest)
        far_cells = self.engine(d - self.rest)

        def whole(pose, cells):
            return [Expect(cell, dict(pose[cell].properties),
                           block=pose[cell].name) for cell in cells]

        away = whole(far, far_cells)
        away += [Expect(cell, block=_AIR) for cell in rest_cells
                 if cell not in far_cells]
        back = whole(home, rest_cells)
        timeout = (60 if self.upright else 40) + 12 * d
        # The levers by their cells: the probe maps a scenario's cells
        # through each frame, and asks that no port name is left in it.
        launch = circuit.ports[_LAUNCH].cell
        recall = circuit.ports[_RECALL].cell
        steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
        for n in (1, 2):
            steps += [Use(launch), Still(timeout=timeout, name=f"out_{n}")]
            if n == 1:
                steps.append(Snapshot("out_1"))
            steps += away
            steps += [Use(recall), Still(timeout=timeout,
                                         name=f"back_{n}")]
            if n == 1:
                steps.append(Snapshot("back_1"))
            steps += back
        steps.append(Unchanged("rest", name="restored"))
        return Scenario("trip", tuple(steps))

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``flying_machine_<heading>_<sticky>_<distance>``, which must pass
        in every frame; and, for the level slime machine at distance 3
        only, ``flying_machine_level_slime_3_twin``, its twin, asked the
        same ``trip``, which must fail."""
        case = (f"flying_machine_{self._heading}_{self._sticky}_"
                f"{self._distance}")
        scenarios = self.scenarios()
        found = ((case, self.circuit(), scenarios, "pass"),)
        if self._key() == (3, "level", "slime"):
            found += ((f"{case}_twin", self.twin(), scenarios, "fail"),)
        return found

    def describe(self, frame=None) -> str:
        """What starts it and what stops it, what is left to a hand and
        what it is honest about, in words: the lines a session's ``use()``
        and the catalog's entry say. ``frame`` is the
        :class:`~heaton_voxel.craft.geometry.Frame` it is placed by: given,
        the words name its compass heading; None, they name none, since
        that depends on the frame."""
        d = self._distance
        blocks = "1 block" if d == 1 else f"{d} blocks"
        sticky = self._sticky
        lines = []
        if not self.upright:
            lines.append(
                f"A {sticky} flying machine that flies {blocks} level "
                f"between two docks of obsidian: the lever at the near dock "
                f"(launch) sends it out, and the lever at the far dock "
                f"(recall) sends it back.")
        elif self._heading == "up":
            lines.append(
                f"A {sticky} flying machine that flies {blocks} straight up "
                f"from its bottom dock and back down: the bottom lever "
                f"(launch) sends it up, and the top lever (recall), over "
                f"the lamp, sends it down.")
        else:
            lines.append(
                f"A {sticky} flying machine resting at its top dock that "
                f"flies {blocks} straight down and back up: the top lever "
                f"(launch), over the lamp, sends it down, and the bottom "
                f"lever (recall) sends it up.")
        lines.append(
            "Each flip of either lever, on or off, is one leg; a lever "
            "flipped while the engine stands at the other dock does "
            "nothing. It stops when its leading half meets the far "
            "obsidian: that push fails whole, and the engine stands still "
            "and whole, every piston retracted.")
        if self.upright:
            which = ("the launch lever" if self._heading == "down"
                     else "the recall lever")
            lines.append(
                f"The top lever, {which}, hangs {d + 6} blocks up with "
                f"nothing to stand on, and no stand is built for it: reach "
                f"it from the air or by your own way up, clear of the cells "
                f"the machine keeps.")
        row = "column" if self.upright else "row"
        if self._heading == "up":
            # The up machine's observer column ends at the lamp, so a
            # stray block takes the lamp's cell and the lamp the lever's.
            popped = ("one ahead of the observer column is pushed into the "
                      "lamp's place and the lamp into the top lever's, "
                      "which pops off, so the lamp must be put back under "
                      "the lever as well as the lever hung again")
        else:
            popped = (f"one ahead of the observer {row} is pushed into the "
                      f"far lever and pops it off")
        # The level outcomes were run (the design review's development run
        # of 2026-12-01); no run put a block in an upright corridor, so
        # there both are the motion model's answers alone, held by
        # tests/test_motion.py, and are said as such.
        source = (" By the motion model, which no run has tried upright, "
                  "one" if self.upright else " One")
        lines.append(
            f"Keep the corridor empty: a block left in it is not simply "
            f"pushed along.{source} ahead of the sticky {row}, the "
            f"{row} the far stop stands in, is pushed to that stop and "
            f"strands the engine one block short of the dock, where neither "
            f"lever reaches it; {popped}. A block standing beside the "
            f"corridor, against the {sticky}, is dragged along with the "
            f"engine or stops it. The writer refuses either.")
        lines.append(
            "Nothing may be hung on it by this rule: it carries its own "
            "eight blocks and nothing else.")
        lines.append(
            "A chunk border in its path is not judged: the game's test "
            "server keeps every chunk loaded, and a half pushed into a "
            "chunk the game has not loaded is not judged.")
        lines.append(
            "A level flight of 62 blocks or more heading north or south "
            "cannot be written from the shipped table: every site of one "
            "is seamed, and the writer refuses it there; heading east or "
            "west, or upright, it stands at an interior site almost "
            "everywhere.")
        if frame is not None:
            turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
            if not self.upright:
                dx, _, dz = turned.cell(1, 0, 0)
                out = heading_of(dx, dz)
                lines.append(f"Placed by this frame it flies out {out} and "
                             f"back {OPPOSITE[out]}.")
            else:
                dx, _, dz = turned.cell(0, 0, 1)
                side = heading_of(dx, dz)
                lines.append(f"Placed by this frame it flies straight up "
                             f"and down, and its bottom lever is pulled "
                             f"from its {side} side.")
        return "\n".join(lines)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The machine stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The machine placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _rebuilt(distance, heading, sticky) -> FlyingMachine:
    """A machine rebuilt through its constructor, which is how one
    unpickles."""
    return FlyingMachine(distance, heading=heading, sticky=sticky)
