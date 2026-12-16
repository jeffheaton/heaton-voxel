"""Stations: the machines that send a cart along a line and bring it home.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule CartStation``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`CartStation`, of the family ``stations``, which answers the
catalog's request "minecart station, auto-return".

**Where the design came from.** A stop of a powered rail against a block
with a button on it is a standard community design (the Minecraft Wiki's
"Tutorials/Train station" describes one in words). This layout is the
later track's group 10 design's (``later/group10/DESIGN.md`` 4.1), drawn
from the game's own ``OldMinecartBehavior``, ``PoweredRailBlock`` and
``ButtonBlock`` (javap 26.4) and run before it was written: its prototype
(``later/group10/proto/stationlay.py``, the layout that ran, with the cart
written at the other stop) passed in all eight frames, 10 copies each, at
counts 1, 2, 3 and 12 and ridden at 1 and 2, and its twin failed in every
copy (``station2``, 2026-12-14). No grid was consulted.

**Why it works.** A cart at rest on a powered rail is given 0.02 a tick
away from a redstone conductor at the rail's end, and on a powered rail a
cart going faster than 0.01 gains 0.06 a tick, up to 0.4; on an unpowered
one it is halved, and under 0.03 stopped (``OldMinecartBehavior``). A
stone button powers the block it is on strongly for 20 ticks
(``ButtonBlock``), so the stop beside that block reads powered in the tick
of the press, the cart resting there is pushed away from the block, the
boosters -- powered rails held on by a block of redstone under each --
carry it, and the far stop, unpowered, brakes it against its own block.
Each stop's neighbor is a plain rail, so no stop is within a booster's
chain of eight (``PoweredRailBlock.findPoweredRailSignal``), and each
button powers its own stop alone.

**Where a cart rests.** Anywhere in its stop's cell. The design's review
ran it (``rv1``, 2026-12-14): a cart braked against its stop's end block
rests about half a block from it, but at count 12 a trip that starts
against its end block stops about 0.14 short of the far one, its box
reaching a little into the rail beside the stop, and the trip back from
that short rest ends against the block. So at count 12 a cart written at
its home stop's center takes 192 ticks on its first trip away, and after
that the trips alternate, 189 home and 200 away; and a far button let
go just as the cart arrives leaves it off-center in its stop's cell.
Each is at rest, and each is sent by its stop's button, so nothing here
names an offset: the scenarios, the writer and ``verify`` read the cell.
The far button does something only in the last second before the cart
arrives there -- pressed earlier its 20 ticks end before the cart comes
-- and then sends it back the way it came.

**No dust, no torch, no piston**, so no update order a site's position
fixes reaches it, and a verdict covers every site. A button is a source no rule
throws, so neither net is judged statically, and the rule is written at
``run`` or ``tiled`` only.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...contents import Occupant
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Present,
    Press,
    Ride,
    Scenario,
    Snapshot,
    Stand,
    Still,
    Unchanged,
    Wake,
)

__all__ = ["CartStation"]

#: The rule's name, as its refusals say it.
_RULE = "CartStation"

#: The circuit's name, and its twin's.
_NAME = "cart station"
_TWIN_NAME = "cart station, its away stop held powered"

#: The casing role of every casing cell (``casing.ROLES``): the floor
#: course every rail stands on, and the two end blocks each button stands
#: on.
_ROLE = "line"

#: The rule's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and each button powers its stop "
                    "through the end block it stands on, which must also "
                    "be a redstone conductor behind the cart for the game "
                    "to push the cart away from it")

#: The blocks the mechanism lays, never the caller's.
_BUTTON = "minecraft:stone_button"
_REDSTONE = "minecraft:redstone_block"

#: The way a floor button lies, as the prototype laid both.
_HANDLE = "east"

#: The rails a unit holds, and where its booster stands among them.
_UNIT = 5
_BOOST_AT = 2

#: The most units one line carries.
_MOST = 12

#: The ticks a ``Still`` after a press waits at most: ``40 + 6 L``.
_BOUND = 40
_BOUND_PER_RAIL = 6

#: The kind of minecart the rule lays, and its entity type.
_CART_KIND = "plain"
_CART = Occupant.minecart(_CART_KIND).kind


def _counted(count) -> int:
    """``count`` as a :class:`CartStation` keeps it, or the refusal saying
    why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of units, 1 to "
                        f"{_MOST}, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} lays 1 unit of {_UNIT} rails or more, not "
                       f"{count}")
    if count > _MOST:
        raise NBTError(
            f"{_RULE} lays {_MOST} units at most, not {count}: an unridden "
            f"cart travels only through chunks that tick, and stops where "
            f"one does not, so the line is kept to the longest the game was "
            f"asked of, {_UNIT * _MOST + 2} rails. Lay two stations, each "
            f"with its own cart and buttons")
    return count


def _kept_casing(casing) -> BlockState:
    """``casing`` as the station keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    station's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its rails and its buttons stand on",
                probe=CartStation.HOME_END)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _rails(count: int) -> int:
    """``L``, the rails of a line of ``count`` units: ``5 count + 2``."""
    return _UNIT * count + 2


def _boosters(count: int) -> tuple:
    """The ``across`` of each booster, ``4 + 5 k`` for ``k`` under
    ``count``."""
    return tuple(2 + _BOOST_AT + _UNIT * k for k in range(count))


def _layout(count: int, casing: BlockState, twin: bool) -> tuple:
    """The parts, volume, unit and tail of :class:`CartStation`'s layout at
    ``count`` units, the away stop powered over a block of redstone where
    ``twin``."""
    L = _rails(count)
    boosters = set(_boosters(count))
    redstone = {(x, -1, 0) for x in boosters}
    if twin:
        redstone.add((L, -1, 0))
    parts = []
    for x in range(L + 2):
        for z in (-1, 0, 1):
            cell = (x, -1, z)
            if cell in redstone:
                parts.append(Part.block(cell, _REDSTONE))
            else:
                parts.append(Part.block(cell, casing, casing=_ROLE))
    for end in ((0, 0, 0), (L + 1, 0, 0)):
        parts.append(Part.block(end, casing, casing=_ROLE))
        parts.append(Part.button((end[0], 1, 0), on="down", block=_BUTTON,
                                 handle=_HANDLE))
    for x in range(1, L + 1):
        if x in (1, L):
            powered = twin and x == L
            parts.append(Part.rail((x, 0, 0), ("east", "west"),
                                   kind="powered", powered=powered))
        elif x in boosters:
            parts.append(Part.rail((x, 0, 0), ("east", "west"),
                                   kind="powered", powered=True))
        else:
            parts.append(Part.rail((x, 0, 0), ("east", "west")))
    parts.append(Part.cart(CartStation.HOME, kind=_CART_KIND))
    volume = {(x, 1, 0): "access" for x in range(1, L + 1)}
    cells = {part.at for part in parts} | set(volume)
    unit = tuple(sorted(c for c in cells if 2 <= c[0] <= 1 + _UNIT))
    tail = tuple(sorted(c for c in cells if c[0] >= L))
    return parts, volume, unit, tail


class CartStation:
    """A straight, level line of rails between two dead-end stops on a
    floor of casing, its cart sent from one stop to the other by a press of
    the stone button at the stop it rests at: the catalog's "minecart
    station, auto-return". A rider gets in at the home stop and presses the
    button beside the cart; at the far end they get out and press that
    button to send the cart home.

    ``count`` is how many units of five rails stand between the stops, 1 to
    :attr:`MOST`, 12 (:attr:`UNITS` are what the game runs; 4 to 11 are
    ``tiled``). ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line``. The
    rails, the buttons, the blocks of redstone and the cart are the
    mechanism's, never the caller's: the buttons are stone, whose 20-tick
    hold is the one every run here pressed.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``L = 5 count + 2`` rails along across at
    ``up=0, out=0``:

    * the floor course at ``up=-1``, across ``0`` to ``L + 1``, out ``-1``
      to ``1``: casing, but a block of redstone under each booster;
    * the end blocks, casing, at :attr:`HOME_END`, ``(0, 0, 0)``, and
      ``(L + 1, 0, 0)``, each with a stone button on top, ``face=floor``
      (:attr:`HOME_BUTTON` and :attr:`away_button`);
    * the stops, unpowered powered rails: home at :attr:`HOME`, ``(1, 0,
      0)``, and away at ``(L, 0, 0)`` (:attr:`away`);
    * the units, rails at across ``2`` to ``L - 1``, plain but for a
      powered rail written ``powered=true`` at across ``4 + 5 k``, ``k``
      under ``count``, a booster; each stop's neighbor is a plain rail;
    * the cart, a plain minecart, on the home stop;
    * the cell over every rail kept clear as ``access``, a rider's head.

    ``20 count + 18`` blocks, in a box ``L + 2`` by 3 by 3.

    **Ports**: ``send_away``, the button at home, and ``send_home``, the
    button at away, hand ports worked from above, each with the floor block
    beside its stop as its stand (:attr:`HOME_STAND`, :attr:`away_stand`).
    **Nets**: ``send_away``, the home button to the home stop, and
    ``send_home``, the away button to the away stop; a button is a source no
    rule throws, so neither is judged statically, and the rule is written
    at ``run`` or ``tiled`` only. **Strokes**: none. **Tiles**: one unit of
    five rails with its floor, step ``(5, 0, 0)``, the head the cells at
    across ``0`` and ``1``, the tail the cells at ``L`` and ``L + 1``.
    **It keeps** one entity, the cart, and no block entity; its track is
    derived from its rails (:attr:`~.circuit.Circuit.tracks`), the cart's
    stop and the other.

    **The twin** (:meth:`twin`) is the line of 1 unit with its away stop
    written ``powered=true`` over a block of redstone: the cart arrives at
    a powered stop, is pushed back and rests at home. The static model
    reads it at rest and no static check refuses it; only the game fails
    it, at ``trips``' ``at_away_0``. It declares no tiles. Only the twin of
    1 unit is run (:meth:`cases`).

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them), under 1, or over
    :attr:`MOST`, in words that say an unridden cart travels only through
    chunks that tick (an ``NBTError``). For ``casing``: ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); text that does not parse; a block, property or value
    the game does not have; and, as an ``NBTError`` naming why, a casing
    that cannot play the role ``line``, is no plain block, or is no
    redstone conductor -- the button powers its stop through the block it
    stands on, and the game pushes a resting cart away from a conductor.

    Immutable and hashable: equal to another when its count and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The counts the catalog samples, which the game runs: the longest
    #: line, 12, is run, not argued.
    UNITS = (1, 2, 3, 12)
    #: The counts ``ridden`` is run at.
    RIDDEN = (1, 2)
    #: The count the twin is built at.
    TWIN_COUNT = 1
    #: The most units one line carries.
    MOST = _MOST
    #: The rails a unit holds.
    UNIT = _UNIT
    #: The step from one unit to the next.
    STEP = (_UNIT, 0, 0)
    #: The home stop, where the cart is written, its end block, its button
    #: and the floor block beside it a player stands on to press it, local
    #: (across, up, out), designed facing south.
    HOME = (1, 0, 0)
    HOME_END = (0, 0, 0)
    HOME_BUTTON = (0, 1, 0)
    HOME_STAND = (1, -1, -1)
    #: The cell a rider stands in before getting in at home: over
    #: :attr:`HOME_STAND`.
    RIDER = (1, 0, -1)
    #: The button blocks and their hold, the one every run here pressed.
    BUTTON = _BUTTON
    HOLD = 20

    __slots__ = ("_count", "_casing", "_memo")

    def __init__(self, count, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a CartStation is immutable")

    def __delattr__(self, name):
        raise AttributeError("a CartStation is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "CartStation":
        return self

    def __deepcopy__(self, memo) -> "CartStation":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many units of five rails, 1 to :attr:`MOST`."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def rails(self) -> int:
        """``L``, how many rails the line holds: ``5 count + 2``."""
        return _rails(self._count)

    @property
    def away(self) -> tuple:
        """The away stop, ``(L, 0, 0)``."""
        return (self.rails, 0, 0)

    @property
    def away_end(self) -> tuple:
        """The away stop's end block, ``(L + 1, 0, 0)``."""
        return (self.rails + 1, 0, 0)

    @property
    def away_button(self) -> tuple:
        """The button on the away end block, ``(L + 1, 1, 0)``: the port
        ``send_home``."""
        return (self.rails + 1, 1, 0)

    @property
    def away_stand(self) -> tuple:
        """The floor block beside the away stop, ``(L, -1, -1)``: where a
        player stands to press :attr:`away_button`."""
        return (self.rails, -1, -1)

    @property
    def boosters(self) -> tuple:
        """Each booster's cell, ``(4 + 5 k, 0, 0)``, unit 0's first."""
        return tuple((x, 0, 0) for x in _boosters(self._count))

    @property
    def bound(self) -> int:
        """The ticks a ``Still`` after a press waits at most, ``40 + 6 L``:
        the rule states this bound and the game's records hold the
        ticks."""
        return _BOUND + _BOUND_PER_RAIL * self.rails

    @property
    def cart(self) -> str:
        """The cart's entity type, a plain minecart's, as
        :class:`~heaton_voxel.craft.contents.Occupant` names it."""
        return _CART

    @property
    def key(self) -> str:
        """The key the game's test server binds the cart to, by the cell it
        is written in and its type: ``placed:1,0,0:<type>``, in the
        unturned circuit's cells."""
        x, y, z = self.HOME
        return f"placed:{x},{y},{z}:{_CART}"

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, CartStation):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((CartStation, self._key()))

    def __repr__(self) -> str:
        return f"<CartStation count={self._count} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`CartStation`'s docstring, the away stop
        powered over a block of redstone where ``twin``, with its tiles
        where it is not."""
        parts, volume, unit, tail = _layout(self._count, self._casing, twin)
        home, away = self.HOME, self.away
        return Circuit(
            parts, name=name,
            ports=[Port("send_away", self.HOME_BUTTON, "up", HAND,
                        stand=self.HOME_STAND),
                   Port("send_home", self.away_button, "up", HAND,
                        stand=self.away_stand)],
            nets=[Net("send_away", (self.HOME_BUTTON,), (home,)),
                  Net("send_home", (self.away_button,), (away,))],
            volume=volume,
            tiles=None if twin else Tiles(self._count, self.STEP, unit,
                                          tail=tail))

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The station, unplaced, named ``"cart station"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"cart station, its
        away stop held powered"``: the same parts but the away stop, written
        ``powered=true``, and the floor block under it, a block of redstone.
        It declares no tiles. Only the twin of 1 unit is run
        (:meth:`cases`)."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(trips,
        ridden)`` at :attr:`RIDDEN`'s counts, ``(trips,)`` at any other.

        ``trips``: ``Snapshot("rest")``, a ``Wake()``, ``Unchanged("rest",
        name="at_rest")`` and the cart resting at home (``Present`` of
        :attr:`cart` over the home stop's cell, its key and ``resting``,
        count 1, ``waiting``); then twice, for ``r`` 0 and 1: the home
        button pressed, the home stop powered and the away stop not in that
        tick (``sent_away_<r>``, ``away_unpowered_<r>``), a ``Still`` of at
        most :attr:`bound` ticks over the cart (``away_<r>``), the cart
        resting in the away stop's cell (``at_away_<r>``), none from ``(0,
        0, 0)`` to ``(L - 2, 1, 0)`` (``only_away_<r>``) and the blocks as
        at rest (``rest_away_<r>``); and the same back -- the away button,
        ``sent_home_<r>``, ``home_unpowered_<r>``, ``home_<r>``,
        ``at_home_<r>``, none from ``(3, 0, 0)`` to ``(L + 1, 1, 0)``
        (``only_home_<r>``), ``rest_home_<r>``. Each count-0 box runs from
        two cells past the occupied stop to the far end, both levels: the
        rail beside the stop is left out, since a cart resting short of its
        block reaches into it. Every ``Present`` is read at the still tick,
        never by a window, which could catch a cart passing.

        ``ridden``: a player stood at :attr:`RIDER`, before the wake; then
        ``trips``' first steps, the player riding the cart, and one trip
        each way, ``r`` 0. It stands a player, so its trace is free on a
        rerun."""
        return _scenarios(self._count, self._count in self.RIDDEN, False)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin, ``(trips,)``: :meth:`scenarios`'
        ``trips`` less the steps that read the far stop unpowered in the
        tick of a press (``away_unpowered_<r>`` and ``home_unpowered_<r>``),
        which the twin's away stop, held powered, would fail before the cart
        moved. So the twin fails where the cart does: it is pushed back
        from the powered away stop and rests at home, and ``at_away_0``
        finds no cart there."""
        return _scenarios(self._count, False, True)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``cart_station_<count>``, which must pass in every frame; and, at
        :attr:`TWIN_COUNT` only, ``cart_station_1_twin``, its twin, asked
        :meth:`twin_scenarios`, which must fail."""
        n = self._count
        found = ((f"cart_station_{n}", self.circuit(), self.scenarios(),
                  "pass"),)
        if n == self.TWIN_COUNT:
            found += ((f"cart_station_{n}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the station asks of whoever rides it, one sentence a line:
        how it is worked, where a cart rests, what the far button does, how
        long a line goes, what it is proven by."""
        n, L = self._count, self.rails
        units = "1 unit" if n == 1 else f"{n} units"
        return "\n".join((
            f"A cart station of {units}, {L} rails between two stops on a "
            f"floor of {self._casing.name}, its plain minecart written at "
            f"the home stop: press the stone button beside the cart's stop "
            f"(send_away at home, send_home at away) and the cart goes to "
            f"the other stop and rests there.",
            "A cart at rest stands anywhere in its stop's cell: against the "
            "end block, a little short of it after some trips of a long "
            "line, or off-center after a button let go just as it arrived. "
            "Each is at rest, and its stop's button still sends it.",
            f"The button at the stop the cart is not at does nothing, unless "
            f"it is pressed in the last second before the cart arrives there "
            f"(pressed 19 ticks or less before, its {self.HOLD}-tick hold is "
            f"still on when the cart comes, which sends the cart back the "
            f"way it came; pressed 20 to 22 ticks before, the hold ends as "
            f"the cart comes, and it rests off-center). No run pressed the "
            f"far button with a rider aboard.",
            f"An unridden cart travels only through chunks that tick: one "
            f"line carries {_MOST} units at most, and the writer names each "
            f"chunk border the track crosses.",
            "Do not lay the station again while logged out in its cart: the "
            "cart is then saved with the player, and the writer, seeing none "
            "on the track, would write a second.",
            "A button is a source no rule throws, so neither net is judged "
            "statically: it is written only where the game has a verdict on "
            "its layout, at run or tiled.",
        ))

    def use(self) -> str:
        """How to ride it, on one line: what a session's ``use()`` prints."""
        return (
            "Get in at the home end and press the button beside you; at the "
            "far end get out and press that button to send the cart home. "
            "The button at the end the cart is not at does nothing, unless "
            "it is pressed in the last second before the cart arrives "
            "there, which sends the cart back the way it came; a button let "
            "go just as the cart arrives leaves it a little off-center in "
            "its stop, still at rest, and its button still sends it. A cart "
            "at rest stands anywhere in its stop's cell. Do not lay the "
            "station again while logged out in its cart.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The station stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the home end block at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The station placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the home end block: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _scenarios(n: int, ridden: bool, twin: bool) -> tuple:
    """CartStation's scenarios at ``n`` units, built once: ``trips``, and
    ``ridden`` where ``ridden``; the twin's ``trips`` where ``twin``."""
    L = _rails(n)
    home, away = CartStation.HOME, (L, 0, 0)
    home_button, away_button = CartStation.HOME_BUTTON, (L + 1, 1, 0)
    key = f"placed:{home[0]},{home[1]},{home[2]}:{_CART}"
    bound = _BOUND + _BOUND_PER_RAIL * L
    resting = {"key": key, "resting": True}

    def trip(r: int, out: bool) -> list:
        if out:
            button, here, there, label = home_button, home, away, "away"
            empty = ((0, 0, 0), (L - 2, 1, 0))
            sent, unpowered = f"sent_away_{r}", f"away_unpowered_{r}"
        else:
            button, here, there, label = away_button, away, home, "home"
            empty = ((3, 0, 0), (L + 1, 1, 0))
            sent, unpowered = f"sent_home_{r}", f"home_unpowered_{r}"
        steps = [Press(button), Expect(here, {"powered": "true"}, name=sent)]
        if not twin:
            steps.append(Expect(there, {"powered": "false"}, name=unpowered))
        steps += [Still(timeout=bound, name=f"{label}_{r}",
                        entities=(_CART,)),
                  Present(_CART, there, there, resting, count=1,
                          name=f"at_{label}_{r}"),
                  Present(_CART, *empty, count=0, name=f"only_{label}_{r}"),
                  Unchanged("rest", name=f"rest_{label}_{r}")]
        return steps

    def scenario(name: str, rounds: int, rider: bool) -> Scenario:
        steps = [Stand(CartStation.RIDER)] if rider else []
        steps += [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
                  Present(_CART, home, home, resting, count=1,
                          name="waiting")]
        if rider:
            steps.append(Ride(key))
        for r in range(rounds):
            steps += trip(r, True) + trip(r, False)
        return Scenario(name, tuple(steps))

    found = (scenario("trips", 2, False),)
    if ridden:
        found += (scenario("ridden", 1, True),)
    return found


def _rebuilt(count, casing) -> CartStation:
    """A station rebuilt through its constructor, which is how one
    unpickles."""
    return CartStation(count, casing=casing)
