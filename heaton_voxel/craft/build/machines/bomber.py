"""The bomber: a flying machine that carries one charge to a fuse and comes
home without it.

Each rule here is a value, as every machine rule is: named by what it is
made of, it gives the :class:`~.circuit.Circuit` it lays, the twin built to
fail beside it, the shelled form the game's test server runs, and the
scenario it is asked, so the probe (``tools/probe_machines.py --rule
Bomber``) and the writer (``Builder.machine``) read one description. One
rule stands here, :class:`Bomber`, of the family ``bombers``, which answers
the catalog's request "TNT payloads".

**Where the design came from.** A flying machine that drops primed TNT is a
long-standing design (the Minecraft Wiki's "Tutorial: Flying machines", TNT
bombers), usually by a dispenser or a duplicator. Ours carries one block
and primes it at a fixed fuse: :class:`~.flying.FlyingMachine`'s level
slime engine (core set group 4) with a TNT hung under its lead half's far
slime, flying to a far dock beside which a powered obsidian fuse stands --
the H1 pilot's "south" fuse of X8 (c), moved from beside a charge on top of
the engine to beside one under it. The later track's group 11 design's
(``later/group11/DESIGN.md`` 4.3), laid out from the game's own
``TntBlock``, ``PrimedTnt``, ``ServerExplosion`` and the piston classes
(javap 26.4) and run before it was written: its prototype
(``later/group11/proto/cases/bomb.py``, ``bomb2``, 2026-12-16) held 32
copies of 32 in all eight frames at distance 3, and its twin failed in
every copy. No grid was copied.

**Why it works.** The engine carries a block stuck under its slime both
ways, five blocks pushed and five pulled against a limit of 12. No sticky
block of the engine is ever powered and an observer signals only into its
own piston, so nothing the engine does primes the charge. A moving piston
sets its block down through ``setBlock``, which runs ``TntBlock.onPlace``:
where ``hasNeighborSignal`` answers true there, ``prime`` makes a primed
TNT and the block is taken away. So the charge, set down at the far dock
beside obsidian a powered repeater faces into, is primed in the tick it
lands. A primed TNT starts 0.2 up; hung under the slime it has 0.02 of
room, so it falls at once, drifts under half a block in a fall of 9, and
blows 80 ticks after it was primed, at power 4: no block 7 or more away is
broken, and nothing past 8 is hurt.

**Rule S, a static rule, never run.** Where the charge falls and what its
blast reaches stand on the bytecode's numbers alone: the writer holds the 9
cells under the fall cell in each of the nine columns round it to be empty,
so the charge comes to rest more than 8 from the engine and both docks, and
bounds the blast by the box 8 round where it bursts -- the first block
under it, or 80 cells down, since in its 80 ticks it falls 79.8. Every
place it is said, it is labeled S.

**The world's rule ``tnt_explodes``.** ``TntBlock.prime`` reads it first:
off, nothing is primed, and the engine carries its charge to the far dock
and home again, the twin's behavior. The writer refuses such a world.

**Proven in an obsidian shell.** The game runs :meth:`Bomber.bench`, the
circuit inside a hollow box of obsidian (``Circuit.shelled``), the
charge over 3 cells of air (:meth:`Bomber.drop`) -- the box reaches
``SHELL_SHAFT``, 3, cells under the charge's fall cell, and the fuse
repeater's obsidian, one under the engine's floor, is within those 3 --
with the primed charge counted under the landing
and discarded with its fuse above 10, so nothing a charge does leaves the
case. That shell is the bench's alone: no Builder writes a shelled
circuit, and the writer asks the proof of the shell's layout at the
shell's site (``proof.proof_subject``).

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....nbt import NBTError
from ...geometry import OPPOSITE, Frame, heading_of
from .circuit import HAND, Circuit, Flight, Port, Tiles
from .flying import FlyingMachine
from .parts import Part
from .scenario import (
    Discard,
    Expect,
    Plan,
    Present,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)

__all__ = ["Bomber"]

#: The rule's name, as its refusals say it.
_RULE = "Bomber"

#: The circuit's name, and its twin's.
_NAME = "bomber"
_TWIN_NAME = "bomber, its fuse's repeater turned round"

_OBSIDIAN = "minecraft:obsidian"
_REDSTONE = "minecraft:redstone_block"
_AIR = "minecraft:air"

#: The entity a primed charge is.
_PRIMED = "minecraft:tnt"

#: The flights' names, and the ports' names: FlyingMachine's.
_OUT, _BACK = "out", "back"
_LAUNCH, _RECALL = "launch", "recall"

#: The charge's rest cell, under the lead half's far slime at ``(4, 1, 1)``.
_CHARGE = (4, 0, 1)

#: The fuse a primed charge is counted under: a fuse of 80 at priming, and
#: every charge discarded while it is above 10, so the probe's fuse guard,
#: which takes a charge at 10, never meets one.
_FUSE_ABOVE = 10

#: Game ticks of a leg after its lever, FlyingMachine's: 2 to the first
#: pulse, 10 a block, 2 for the last pulse against the stop.
_FIRST, _PER_BLOCK, _LAST = 2, 10, 2

#: Ticks a primed charge waits to be counted under the landing, from the
#: step that asks it.
_PRIMED_WITHIN = 60


def _distance(distance) -> int:
    """``distance`` as the bomber keeps it, or the refusal."""
    if isinstance(distance, bool) or not isinstance(distance, int):
        raise TypeError(f"{_RULE}'s distance is a whole number of blocks "
                        f"flown, 2 or more, not {distance!r}")
    if distance < 2:
        raise NBTError(f"{_RULE} flies 2 blocks or more, not {distance}: "
                       f"its fuse stands beside the cell its charge lands "
                       f"in, one slice short of the far dock, and the "
                       f"corridor before it is a whole number of slices")
    return distance


class Bomber:
    """:class:`~.flying.FlyingMachine`'s level slime engine carrying one
    charge, a TNT hung under its lead half, ``distance`` blocks to a far
    dock where a powered obsidian fuse primes it: the catalog's "TNT
    payloads".

    ``distance`` is the whole blocks flown, 2 or more (:attr:`DISTANCES`,
    2 to 4, are what the game is asked; any other is ``tiled``). Slime,
    level, one charge; there is no casing (:attr:`casing` is None): the
    docks and the fuse are obsidian, fixed.

    **The mechanism.** FlyingMachine's: the launch lever starts the engine,
    which walks itself one block every 10 ticks until its lead half meets
    the far obsidian. The charge rides under the lead half's far slime and
    is set down in the cell beside the fuse at the first travel of the
    last cycle, where ``TntBlock.onPlace`` primes it: the block is gone and
    a primed TNT falls from that cell. The engine docks whole without it.
    The recall lever flies it home empty.

    **The layout**, local ``(across, up, out)`` designed facing south, the
    frame's origin the floor block under ``(0, 0, 0)``; ``d`` is
    ``distance``. FlyingMachine(``d``)'s level layout, and:

    ==============================  ======================================
    cell                            part
    ==============================  ======================================
    ``(4, 0, 1)``                   a TNT (:meth:`~.parts.Part.tnt`), under
                                    the lead half's far slime
    ``(d + 4, 0, 2)``               obsidian, the fuse, beside the cell the
                                    charge lands in
    ``(d + 4, 0, 3)``               a repeater toward north, powered, on
                                    obsidian at ``(d + 4, -1, 3)``
    ``(d + 4, 0, 4)``               a block of redstone
    ==============================  ======================================

    Volume: FlyingMachine's, with ``flight`` at ``(x, 0, 1)`` for ``x`` in
    5 to ``d + 4``, the charge's path, where the engine's ring had
    ``clear``. No engine piston's cell (``up=1``) and no piston's quasi
    cell (``up=2``) is beside the obsidian, the repeater or the block of
    redstone at any pose (``motion.flight_signals``).

    **Ports**: ``launch``, a hand port stood at ``(0, -1, 2)``, as
    FlyingMachine's; ``recall``, the far lever, not walked to
    (``walked=False``): the far dock stands over the drop, and the engine
    at it is reached by flying. :attr:`doorstep` is ``(0, -1, 3)``.

    **Flights**: ``out`` from ``launch``, FlyingMachine's cycle and step,
    ``d`` cycles, carrying the engine's eight blocks and the charge, and
    spending the charge (``Flight.spends``): its last cycle leaves it
    primed, so no later pose holds it. ``back`` from ``recall`` after it,
    carrying what ``out`` carried less the charge. :attr:`needs` names the
    fall cell, ``("fall", (d + 4, 0, 1))``.

    **Tiles**: step ``(1, 0, 0)``, count ``d - 1``, the unit one slice of
    corridor at ``x = 5`` -- its three ``flight`` cells and five ``clear``
    cells -- and the tail every cell at ``x >= d + 4``: the slice with the
    fuse and the far dock. So distances 2, 3 and 4 are counts 1, 2 and 3.

    **The twin** (:meth:`twin`) is the same layout with the fuse's
    repeater turned round, toward south and unpowered, so the obsidian is
    never powered; its ``out`` flight declares no ``spends``, so the
    motion model carries the charge to the far dock and home and the
    writer's motion check has nothing to refuse: the game alone fails it,
    at ``primed``. It declares no tiles. Its bench is
    :meth:`twin_bench`, the twin in its rule's own shell.

    **What is honest about it** (:meth:`describe`). The game ran the
    flight, that nothing is primed before the far dock, that exactly one
    charge is primed there and falls clear of the engine, and that the
    engine comes home. It did not run the charge past 3 cells of fall
    (:meth:`drop`), its blast, a flight over anything but those 3 cells of
    air and an obsidian floor, a second sortie, or a world with
    ``tnt_explodes`` off.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, and
    :meth:`bench` and :meth:`twin_bench` their shelled forms, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``distance`` that is no
    whole number (a ``TypeError``, a bool among them) or less than 2 (an
    ``NBTError``).

    Immutable and hashable: equal to another when its distance is. A copy
    is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The distances the catalog samples, which the game is asked.
    DISTANCES = (2, 3, 4)
    #: The distance whose twin the game is asked.
    TWIN_DISTANCE = 3
    #: The charge's rest cell, local.
    CHARGE = _CHARGE

    __slots__ = ("_distance", "_memo")

    def __init__(self, distance=6):
        set_ = object.__setattr__
        set_(self, "_distance", _distance(distance))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a Bomber is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Bomber is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "Bomber":
        return self

    def __deepcopy__(self, memo) -> "Bomber":
        return self

    def __reduce__(self):
        return _rebuilt, (self._distance,)

    # -- what it is ----------------------------------------------------------

    @property
    def distance(self) -> int:
        """The whole blocks flown, 2 or more."""
        return self._distance

    @property
    def casing(self) -> None:
        """None: it has no casing; its docks and fuse are obsidian, fixed."""
        return None

    @property
    def doorstep(self) -> tuple:
        """The local floor block one beyond the launch lever's stand,
        ``(0, -1, 3)``."""
        return (0, -1, 3)

    @property
    def launch(self) -> tuple:
        """The launch lever's local cell, ``(0, 1, 1)``."""
        return (0, 1, 1)

    @property
    def recall(self) -> tuple:
        """The recall lever's local cell, ``(d + 5, 1, 0)``."""
        return (self._distance + 5, 1, 0)

    @property
    def landing(self) -> tuple:
        """The local cell the charge is set down and primed in, the fall
        cell: ``(d + 4, 0, 1)``."""
        return (self._distance + 4, 0, 1)

    @property
    def fuse(self) -> MappingProxyType:
        """The fuse's local cells, ``{cell: what}``: ``"obsidian"`` at
        ``(d + 4, 0, 2)``, ``"repeater"`` at ``(d + 4, 0, 3)``,
        ``"base"`` at ``(d + 4, -1, 3)`` and ``"redstone"`` at ``(d + 4, 0,
        4)``."""
        x = self._distance + 4
        return MappingProxyType({(x, 0, 2): "obsidian", (x, 0, 3): "repeater",
                                 (x, -1, 3): "base", (x, 0, 4): "redstone"})

    def engine(self, k: int) -> tuple:
        """The local cells of the engine's eight blocks, ``k`` blocks from
        its near dock: FlyingMachine's."""
        return self._flyer().engine(k)

    def _key(self) -> tuple:
        return (self._distance,)

    def __eq__(self, other) -> bool:
        if not isinstance(other, Bomber):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Bomber, self._key()))

    def __repr__(self) -> str:
        return f"<Bomber distance={self._distance}>"

    # -- its circuits --------------------------------------------------------

    def _flyer(self) -> FlyingMachine:
        return FlyingMachine(self._distance)

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`Bomber`'s docstring; the twin's where
        ``twin``, which declares no spends and no tiles."""
        d = self._distance
        base = self._flyer().circuit()
        x = d + 4
        parts = list(base.parts) + [
            Part.tnt(_CHARGE),
            Part.block((x, 0, 2), _OBSIDIAN),
            Part.block((x, -1, 3), _OBSIDIAN),
            Part.repeater((x, 0, 3), toward="south" if twin else "north",
                          powered=not twin),
            Part.block((x, 0, 4), _REDSTONE)]
        volume = {cell: kind for cell, kind in base.volume.items()
                  if cell != _CHARGE}
        for along in range(5, x + 1):
            volume[(along, 0, 1)] = "flight"
        launch = base.ports[_LAUNCH]
        ports = [launch, Port(_RECALL, self.recall, "north", HAND,
                              walked=False)]
        flights = []
        for flight in base.flights:
            if flight.name == _OUT:
                flight = flight._replace(
                    carries=tuple(flight.carries) + (_CHARGE,),
                    spends=() if twin else (_CHARGE,))
            flights.append(flight)
        tiles = None
        if not twin:
            cells = {part.at for part in parts} | set(volume)
            tiles = Tiles(d - 1, (1, 0, 0),
                          unit=tuple(sorted(c for c in cells if c[0] == 5)),
                          tail=tuple(sorted(c for c in cells if c[0] >= x)))
        return Circuit(parts, name=name, ports=ports, volume=volume,
                       flights=flights, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The bomber, unplaced, named ``"bomber"``: what a session places.
        It declares its tiles; the game runs it in its shell
        (:meth:`bench`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"bomber, its fuse's
        repeater turned round"``: the same parts but the fuse's repeater,
        toward south and unpowered, and an ``out`` flight that spends
        nothing. It declares no tiles. Only the twin at
        :attr:`TWIN_DISTANCE` is run (:meth:`cases`)."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    def bench(self) -> Circuit:
        """What the game runs: ``circuit().shelled()``, the bomber in a
        hollow box of obsidian, the charge over :meth:`drop`, 3, cells of
        air (``Circuit.shelled`` reaches ``SHELL_SHAFT``, 3, cells under the
        charge's fall cell; the fuse repeater's obsidian, one under the
        engine's floor, is within them).
        No Builder writes it."""
        return self._memoized("bench", lambda: self.circuit().shelled())

    def drop(self) -> int:
        """How many cells of air stand under the charge's fall cell,
        :attr:`landing`, in :meth:`bench`'s box, down to its obsidian
        floor: what the game was asked of a fall. 3 at every distance,
        read off the box, never argued."""
        (_, low, _), _ = self.bench().bounds()
        return self.landing[1] - (low + 1)

    def twin_bench(self) -> Circuit:
        """What the game runs of the twin: ``twin().shelled(falls=(the
        rule's fall cell,))``, the twin in its rule's own box, since its
        flight spends nothing and so declares no fall cell."""
        return self._memoized(
            "twin_bench", lambda: self.twin().shelled(falls=(self.landing,)))

    # -- what the game is asked ----------------------------------------------

    def arithmetic(self) -> MappingProxyType:
        """``{Still name: ticks}`` of what the flight's own arithmetic
        fixes: ``back_1``, the leg home, still ``4 + 10 d`` game ticks
        after the recall lever -- 2 to the first pulse, 10 a block, 2 for
        the last pulse against the stop -- as FlyingMachine's legs are
        (``bomb2``: 34 at distance 3). The tick the charge is primed and
        the ``out_1`` leg, whose ``Still`` follows the discard, are the
        game run's measures, not argued here."""
        leg = _FIRST + _PER_BLOCK * self._distance + _LAST
        return MappingProxyType({"back_1": leg})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures by the flight's arithmetic,
        ``{scenario: {name: ticks}}``: ``{"sortie": arithmetic()}``."""
        return {"sortie": dict(self.arithmetic())}

    def scenarios(self) -> tuple:
        """What the game is asked of :meth:`bench` (and of
        :meth:`twin_bench`), ``(sortie,)``, in the cells of the unturned
        circuit, under ``Plan(explosive=True)`` -- the probe maps them
        through each frame. ``inside`` is every cell strictly inside the
        shell; ``under the landing`` the column from the shell's floor up
        to the fall cell.

        ``Snapshot("rest")``, a ``Wake()``, ``Unchanged("rest")``; a
        ``Use`` of the launch lever; ``Wait(10 d - 10)``; no primed TNT
        inside (``in_flight``); one primed TNT under the landing with its
        fuse at least 11, within 60 ticks (``primed``); one inside
        (``only_one``); the primed TNT inside discarded, and none left; a
        ``Still`` (``out_1``) and at once ``Snapshot("out_1")``, the pose
        the probe holds to the flight's last pose, the charge's cell air; a
        ``Use`` of the recall lever; a ``Still`` (``back_1``) and at once
        ``Snapshot("back_1")``, the engine home; and the charge's rest cell
        air (``spent``). It does not end ``Unchanged("rest")``: a spent
        bomber is not its rest. Every charge is discarded with its fuse
        above 10, so a trip of the fuse guard is a fault, since no plan
        names it."""
        return self._memoized("scenarios", lambda: (self._sortie(),))

    def _sortie(self) -> Scenario:
        d = self._distance
        (a0, u0, o0), (a1, u1, o1) = self.bench().bounds()
        inside = ((a0 + 1, u0 + 1, o0 + 1), (a1 - 1, u1 - 1, o1 - 1))
        fall = self.landing
        under = ((fall[0], u0 + 1, fall[2]), fall)
        fused = {"nbt": {"fuse": {"at_least": _FUSE_ABOVE + 1}}}
        timeout = 40 + 12 * d
        steps = (
            Snapshot("rest"), Wake(), Unchanged("rest"),
            Use(self.launch),
            Wait(10 * d - 10),
            Present(_PRIMED, *inside, count=0, name="in_flight"),
            Present(_PRIMED, *under, fused, count=1, within=_PRIMED_WITHIN,
                    name="primed"),
            Present(_PRIMED, *inside, count=1, name="only_one"),
            Discard(_PRIMED, *inside),
            Present(_PRIMED, *inside, count=0),
            Still(timeout=timeout, name="out_1"),
            Snapshot("out_1"),
            Use(self.recall),
            Still(timeout=timeout, name="back_1"),
            Snapshot("back_1"),
            Expect(_CHARGE, block=_AIR, name="spent"))
        return Scenario("sortie", steps, Plan(explosive=True))

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``, every circuit a
        shelled one: ``bomber_<d>``, :meth:`bench`, which must pass in
        every frame; and, at :attr:`TWIN_DISTANCE` only, ``bomber_3_twin``,
        :meth:`twin_bench`, asked the same ``sortie``, which must fail."""
        d = self._distance
        scenarios = self.scenarios()
        found = ((f"bomber_{d}", self.bench(), scenarios, "pass"),)
        if d == self.TWIN_DISTANCE:
            found += ((f"bomber_{d}_twin", self.twin_bench(), scenarios,
                       "fail"),)
        return found

    def describe(self, frame=None) -> str:
        """What it does, what is left to a hand and what it is honest
        about, one sentence a line: the lines a session's ``use()`` and the
        catalog's entry say. ``frame`` is the
        :class:`~heaton_voxel.craft.geometry.Frame` it is placed by: given,
        the words name its compass heading; None, they name none."""
        d = self._distance
        drop = self.drop()
        lines = [
            f"A slime flying machine that carries one charge of TNT {d} "
            f"blocks level to a far dock and comes home without it: the "
            f"lever at the near dock (launch) sends it out, and the charge, "
            f"hung under its lead slime, is primed as it lands beside the "
            f"powered obsidian fuse at the far dock and falls away under the "
            f"engine; the lever at the far dock (recall) sends it home "
            f"empty.",
            "The charge is real: it blows 80 ticks after it is primed, at "
            "power 4.",
            "S: where the charge falls and what its blast reaches are a "
            "static rule on the game's own numbers, never run: the 9 cells "
            "under the fall cell, in each of the nine columns round it, "
            "must be empty, so it rests more than 8 from the engine and "
            "both docks, and the blast is bounded by the box 8 round where "
            "it bursts, the first block under it or 80 cells down.",
            "The world's rule tnt_explodes must be on: with it off nothing "
            "is primed, and the engine carries its charge to the far dock "
            "and home again, so the writer refuses such a world.",
            "The far lever, recall, stands over the drop with nothing to "
            "stand on: reach it by flying.",
            "To fly again, run the example again: the writer lays a spent "
            "bomber again at rest, its levers off and its charge hung, "
            "which is the layout the game was asked of. Hanging a charge by "
            "hand and pushing the levers back is a second sortie, which no "
            "run has made.",
            "Keep the corridor and the drop empty: the writer refuses a "
            "block in either.",
            f"The game was asked of it in an obsidian shell, the charge "
            f"over {drop} cells of air: the flight, that nothing is primed "
            "before the far dock, that exactly one charge is primed there "
            "and falls clear of the engine, and that the engine comes home. "
            f"It was not asked of a fall deeper than {drop}, the blast, a "
            "flight over any other ground, or a second sortie.",
        ]
        if frame is not None:
            turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
            dx, _, dz = turned.cell(1, 0, 0)
            out = heading_of(dx, dz)
            lines.append(f"Placed by this frame it flies out {out} and "
                         f"back {OPPOSITE[out]}.")
        return "\n".join(lines)

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Pull the launch lever: the bomber flies out, its charge is "
            "primed at the far dock and falls away, blowing 80 ticks later "
            "(S: the fall and the blast are a static rule, never run). Pull "
            "the recall lever, reached by flying, to bring it home empty. "
            "The world's tnt_explodes must be on. To fly again, run the "
            "example again, which lays it again at rest with a new charge.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The bomber stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The bomber placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _rebuilt(distance) -> Bomber:
    """A bomber rebuilt through its constructor, which is how one
    unpickles."""
    return Bomber(distance)
