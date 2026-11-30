"""Timing: the machines whose work is keeping time -- a clock that beats
while it is enabled, and one that marks the turn of the day.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. Two rules stand here, both of
the family ``clocks``: :class:`RepeaterClock` answers the catalog's
"repeater-loop clock", and :class:`DaylightClock` "daylight clock, dusk and
dawn". The third clock of the core set, ``HopperClock``, keeps its items,
so it stands with the item routes in :mod:`.itemways`.

**Where each design came from.**

* ``RepeaterClock``: a torch on a block, two repeaters and a ring of dust
  back into that block -- the game's own ``RedstoneTorchBlock`` (it answers
  its block 2 ticks on) and ``RepeaterBlock`` (``DELAY * 2`` ticks). The
  torch-and-repeater loop is a standard clock, re-expressed here from those
  two classes; no grid was consulted. Ours: the layout, and the hold -- a
  second torch, lit while the enable lever is off, powering the loop block
  through one dust, so the loop's torch stays out and its ring dark.
* ``DaylightClock``: an inverted daylight detector, a repeater reading it,
  an observer watching that repeater and a lamp behind the observer -- the
  game's own ``DaylightDetectorBlock``, ``RepeaterBlock`` and
  ``ObserverBlock``. Ours, the whole of it.

Both were run in the game's test server on 2026-11-30, in all eight
frames, by ``python tools/probe_machines.py --version 26.3 --family
clocks``, and what the game answered is that family's vendored fixture,
``fixtures/machines/clocks.json``.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ..._plan_entry import refuse_many
from ...block_facts import facts
from ...blockinfo import check_state
from ...style import FROM_PALETTE
from .casing import _pair, keep
from .circuit import HAND, Circuit, Net, Port
from .parts import Part
from .scenario import (Delay, Expect, Sample, Scenario, SetTime, Snapshot,
                       Unchanged, Use, Wait, Wake)

__all__ = ["RepeaterClock", "DaylightClock"]

#: The repeater clock's circuit name, and its twin's.
_REPEATER_NAME = "repeater clock"
_REPEATER_TWIN_NAME = "repeater clock, first repeater reversed"

#: The daylight clock's circuit name, its night stand's and its twin's.
_DAYLIGHT_NAME = "daylight clock"
_DAYLIGHT_NIGHT_NAME = "daylight clock, as it stands at night"
_DAYLIGHT_TWIN_NAME = "daylight clock, observer turned"

#: The rules' names, as their refusals say them.
_REPEATER = "RepeaterClock"
_DAYLIGHT = "DaylightClock"

#: The casing role of every cell of either floor course.
_ROLE = "line"

#: The repeater clock's own rows for its casing, beyond the role ``line``:
#: the loop block and the lever's block are the casing's block.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and the loop block and the lever's block are the "
    "casing: the ring's repeater and the hold's dust power the loop block, "
    "the lever its own, and a torch hanging on each reads it")
_NO_LOOP_TORCH = (
    "a wall torch does not hang on it: the loop's torch hangs on the east "
    "side of the loop block, which must be sturdy there")
_NO_HOLD_TORCH = (
    "a wall torch does not hang on it: the hold's torch hangs on the south "
    "side of the lever's block, which must be sturdy there")
_NO_LEVER = (
    "a lever does not hang on it: the lever hangs on the north side of its "
    "block, which must be sturdy there")


def _one_block(casing, rule: str) -> None:
    """The refusals of a casing that is no single block, before
    :func:`.casing.keep` is asked: a Mix or a Material (``refuse_many``'s
    words), and anything else that is no id, ``BlockState`` or ``(name,
    properties)``. ``FROM_PALETTE`` and ``None`` are left to
    :func:`.casing.keep`, whose words name them."""
    if casing is FROM_PALETTE or casing is None:
        return
    refuse_many(casing)
    if not (isinstance(casing, (str, BlockState)) or _pair(casing)):
        raise TypeError(f"{rule}'s casing is a block -- an id, a BlockState "
                        f"or (name, properties) -- not {casing!r}")


# -- RepeaterClock ------------------------------------------------------------

class RepeaterClock:
    """A torch on a block and two repeaters in a ring of dust, beating
    while a lever is on and lighting a lamp once a beat: the catalog's
    "repeater-loop clock". Pushed back, the lever stops it at rest, from
    any phase.

    ``delays`` is ``(d1, d2)``, the two repeaters' delays, each 1 to 4
    repeater steps of 2 game ticks: the first carries the torch's signal
    into the ring and the lamp's line, the second carries the ring back
    into the loop block. The period is ``4 (1 + d1 + d2)`` game ticks
    (:meth:`period`), 12 to 36. ``casing`` is the one block every casing
    cell, the loop block and the lever's block are, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused: a clock in
    another casing than the one the game ran is ``static``. Every cell of
    the floor course plays the role ``line`` (:mod:`.casing`); the loop
    block and the lever's block are the casing's block and play no role.

    **The mechanism.** The loop's torch, on the loop block, lights; its
    signal goes through the first repeater, round the ring and through the
    second repeater, ``2 (d1 + d2)`` ticks, into the loop block, which puts
    the torch out 2 ticks later; the dark goes round the same way, and the
    torch lights again. The first repeater also drives a dust into the
    lamp. **The hold** is a second torch, on the lever's block, lit while
    the lever is off, which powers the loop block through one dust pointing
    into it: the loop's torch stays out and the ring is dark, which is the
    rest state. The lever powers its block, the hold goes out 2 ticks
    later, and the clock starts; pushed back, the hold relights, the loop
    block is powered whatever the ring holds, and the clock runs down to
    rest.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course:

    =====================================================  ================
    cells                                                  part
    =====================================================  ================
    ``(0, 0, 0)`` (:attr:`LOOP`)                           the casing
                                                           block, the loop
                                                           block
    ``(1, 0, 0)`` (:attr:`TORCH`)                          a wall torch on
                                                           the block west
                                                           of it, unlit
    ``(2, 0, 0)`` (:attr:`FIRST`)                          a repeater
                                                           toward east,
                                                           delay ``d1``
    ``(3, 0, 0)``, ``(3, 0, 1)``, ``(3, 0, 2)``,           dust, the ring
    ``(2, 0, 2)``, ``(1, 0, 2)``, ``(0, 0, 2)``
    ``(0, 0, 1)`` (:attr:`SECOND`)                         a repeater
                                                           toward north,
                                                           delay ``d2``,
                                                           into the loop
                                                           block
    ``(4, 0, 0)``; ``(5, 0, 0)`` (:attr:`LAMP`)            dust; the lamp
                                                           it points into
    ``(0, 0, -1)``                                         dust, pointing
                                                           into the loop
                                                           block
    ``(0, 0, -2)`` (:attr:`HOLD`)                          a wall torch on
                                                           the block north
                                                           of it, lit: the
                                                           hold
    ``(0, 0, -3)`` (:attr:`LEVER_BLOCK`)                   the casing
                                                           block, the
                                                           lever's
    ``(0, 0, -4)`` (:attr:`LEVER`)                         a wall lever on
                                                           the block south
                                                           of it, off
    under every dust, repeater and the lamp, ``up=-1``     the casing, role
                                                           ``line``: 11
                                                           cells
    =====================================================  ================

    27 blocks in a 6 x 2 x 7 box. Ports: ``enable``, a hand port at the
    lever met from the north, a player standing on ``(0, -1, -5)``
    (:attr:`STAND`); and ``out``, power out of the lamp's east side. A lamp
    is no signal source: ``out`` is the lamp read as a block that conducts,
    by a repeater or a comparator facing away from it. One net, ``clock``,
    lever to lamp.

    **The arithmetic**, by the bytecode (javap 26.3) and in every frame of
    the vendored run of 2026-11-30 at ``(1, 1)`` and ``(4, 4)``: with
    ``h = 2 (d1 + d2) + 2``, the first repeater's output is on ``h`` ticks
    and off as long, so the period is ``2 h``, ``4 (1 + d1 + d2)``. From
    the enabling pull the hold goes out at 2, the loop's torch lights at 4,
    and the lamp lights at ``4 + 2 d1`` (:meth:`first_lit`) and every
    period after; it is lit ``h + 4`` (:meth:`lit`), the lamp holding 4
    ticks past its power, and dark ``h - 4`` (:meth:`dark`). The loop's
    torch goes out once a period: at the fastest, ``(1, 1)``, the game
    counts 6 of its goings-out in its 60-tick window (ages 0 to 60, both
    counted: ``RedstoneTorchBlock.tick`` drops one only past 60), under
    the 8 at which a redstone torch burns out
    (``isToggledTooFrequently``, javap 26.3).

    **Stopped in any phase**, it comes to rest within ``period + 12``
    ticks (:meth:`settle`): the hold relights 2 ticks after the lever is
    pushed back, and the loop block is powered from then on. A development
    run of 2026-11-30 pushed the lever back at each of 19 ticks of the
    period at ``(1, 1)`` and 43 at ``(4, 4)``, and every time the box stood
    as at rest within that, and the clock then started again as from rest.

    **What it is honest about.**

    * The static checks find a loop through the loop block and the ring --
      a clock or a latch, whose state depends on timing the model does not
      follow -- so its net is unjudged, and it is written only at ``run``.
    * It is run at ``(1, 1)`` and ``(4, 4)`` on stone, its catalog samples;
      any other delays or casing are ``static`` and refused until
      ``tools/bench_machine.py --record`` runs them.
    * It stands on dust, so where it stands decides the order the game
      updates its dust in: its verdicts list the hash classes and residues
      they cover, as every wire-bearing machine's do.

    **The twin** (:meth:`twin`) is the same parts with the first repeater
    turned round: the torch lights and nothing goes round, so the lamp
    never lights. At rest it stands as the rule does; the static check of
    its net finds the lamp unreached.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: ``delays`` that is no pair of
    whole numbers (a ``TypeError``, a bool among them) or a delay that is
    not 1 to 4 (an ``NBTError``). For ``casing``: ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's ``ValueError``);
    a block, property or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), that is no plain block, that is no conductor
    -- glass -- or on whose east or south side a wall torch, or on whose
    north side a lever, does not hang. Stone, smooth stone, stone bricks
    and planks carry it.

    Immutable and hashable: equal to another when its delays and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The delays a repeater takes, in repeater steps.
    DELAYS = (1, 2, 3, 4)
    #: The loop block, which the loop's torch hangs on: local (across, up,
    #: out), designed facing south.
    LOOP = (0, 0, 0)
    #: The loop's torch, on the loop block's east side, unlit at rest.
    TORCH = (1, 0, 0)
    #: The first repeater, toward east, delay ``d1``: the twin turns it.
    FIRST = (2, 0, 0)
    #: The second repeater, toward north into the loop block, delay ``d2``.
    SECOND = (0, 0, 1)
    #: The ring of dust from the first repeater to the second, in order.
    RING = ((3, 0, 0), (3, 0, 1), (3, 0, 2), (2, 0, 2), (1, 0, 2), (0, 0, 2))
    #: The dust from the first repeater into the lamp.
    LAMP_DUST = (4, 0, 0)
    #: The lamp, the out port.
    LAMP = (5, 0, 0)
    #: The dust from the hold into the loop block.
    HOLD_DUST = (0, 0, -1)
    #: The hold: a wall torch lit while the lever is off.
    HOLD = (0, 0, -2)
    #: The lever's block.
    LEVER_BLOCK = (0, 0, -3)
    #: The lever, the enable port.
    LEVER = (0, 0, -4)
    #: The floor block a player stands on to work the lever: the world's,
    #: not the machine's.
    STAND = (0, -1, -5)
    #: Game ticks from the enabling pull to the loop's torch lighting: the
    #: hold's 2 and the loop torch's 2.
    TORCH_LIT = 4

    __slots__ = ("_delays", "_casing", "_memo")

    def __init__(self, delays, *, casing):
        set_ = object.__setattr__
        set_(self, "_delays", _repeater_delays(delays))
        set_(self, "_casing", _kept_repeater_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a RepeaterClock is immutable")

    def __delattr__(self, name):
        raise AttributeError("a RepeaterClock is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "RepeaterClock":
        return self

    def __deepcopy__(self, memo) -> "RepeaterClock":
        return self

    def __reduce__(self):
        return _rebuilt_repeater_clock, (self._delays, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def delays(self) -> tuple:
        """``(d1, d2)``: the first and second repeater's delays, in
        repeater steps."""
        return self._delays

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    def period(self) -> int:
        """Game ticks from one lamp rise to the next: ``4 (1 + d1 + d2)``."""
        return _repeater_period(*self._delays)

    def first_lit(self) -> int:
        """Game ticks from the enabling pull to the lamp's first rise:
        ``4 + 2 d1``."""
        return _repeater_first_lit(*self._delays)

    def lit(self) -> int:
        """Game ticks the lamp is lit each period: ``h + 4``, ``h = 2 (d1 +
        d2) + 2``."""
        return _repeater_lit(*self._delays)

    def dark(self) -> int:
        """Game ticks the lamp is dark each period: ``h - 4``, the period
        less :meth:`lit`."""
        return self.period() - self.lit()

    def settle(self) -> int:
        """Game ticks it is given to come to rest after the lever is
        pushed back, in any phase: ``period + 12``."""
        return self.period() + 12

    def stop_after(self) -> int:
        """Game ticks after the third lamp rise that :meth:`scenarios`
        pushes the lever back: ``d1 + d2 + 3``, half way through the lit
        span, the signal part way round the ring."""
        return _repeater_stop_after(*self._delays)

    def edges(self) -> tuple:
        """The ticks after the enabling pull at which :meth:`scenarios`
        reads the lamp, ``(tick, lit)`` in tick order: each edge of the
        first two periods read on both sides -- the tick before it and its
        own -- and the third rise the same way. :meth:`scenarios` is built
        from it."""
        return _repeater_edges(*self._delays)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._delays, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, RepeaterClock):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((RepeaterClock, self._key()))

    def __repr__(self) -> str:
        return (f"<RepeaterClock delays={self._delays} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, first_toward: str) -> Circuit:
        """The layout of :class:`RepeaterClock`'s docstring, the first
        repeater's signal leaving ``first_toward``."""
        casing = self._casing
        d1, d2 = self._delays
        dust = list(self.RING) + [self.LAMP_DUST, self.HOLD_DUST]
        standing = [self.FIRST, self.SECOND, self.LAMP] + dust
        floor = sorted({(across, -1, out) for (across, _, out) in standing})
        parts = [Part.block(cell, casing, casing=_ROLE) for cell in floor]
        parts += [
            Part.block(self.LOOP, casing),
            Part.block(self.LEVER_BLOCK, casing),
            Part.torch(self.TORCH, on="west", lit=False),
            Part.repeater(self.FIRST, toward=first_toward, delay=d1),
            Part.repeater(self.SECOND, toward="north", delay=d2),
        ]
        parts += [Part.dust(cell) for cell in dust]
        parts += [
            Part.torch(self.HOLD, on="north", lit=True),
            Part.lever(self.LEVER, on="south"),
            Part.lamp(self.LAMP),
        ]
        return Circuit(
            parts, name=name,
            ports=[Port("enable", self.LEVER, "north", HAND,
                        stand=self.STAND),
                   Port("out", self.LAMP, "east", "power_out")],
            nets=[Net("clock", (self.LEVER,), (self.LAMP,))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The clock, unplaced, named ``"repeater clock"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_REPEATER_NAME, "east"))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"repeater clock, first
        repeater reversed"``: the same parts with the first repeater's
        signal leaving west, back into the loop's torch, so nothing goes
        round and the lamp never lights. It differs from :meth:`circuit`
        in :attr:`FIRST` alone."""
        return self._memoized("twin",
                              lambda: self._made(_REPEATER_TWIN_NAME, "west"))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(run,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, a ``Wake()``, and the lamp dark;
        2. the lever pulled, and from then a ``Sample`` named ``wave`` of
           the lamp, the loop's torch and both repeaters every tick for
           ``3 period + 30`` ticks;
        3. the lamp read on both sides of every edge of :meth:`edges` --
           dark the tick before a rise and lit at it, lit the tick before
           it goes dark and dark at it -- for two periods and the third
           rise;
        4. the lever pushed back mid phase, :meth:`stop_after` ticks after
           that rise, half way through its lit span;
        5. :meth:`settle` ticks more; then the lamp is dark and every state
           of the box stands as it did at rest; and twenty ticks later it
           still does.

        No step needs a player, the sky or a dimension."""
        return (_repeater_run(*self._delays),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``repeater_clock_<d1><d2>``, which must pass in every frame, and
        ``repeater_clock_<d1><d2>_twin``, its twin, which must fail. No
        cross-run."""
        d1, d2 = self._delays
        scenarios = self.scenarios()
        return ((f"repeater_clock_{d1}{d2}", self.circuit(), scenarios,
                 "pass"),
                (f"repeater_clock_{d1}{d2}_twin", self.twin(), scenarios,
                 "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The clock stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the loop block at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The clock placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the loop block: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _repeater_half(d1: int, d2: int) -> int:
    """``h``: the ticks the first repeater's output stays on, and off --
    the signal round both repeaters and back to the loop's torch,
    ``2 (d1 + d2) + 2``."""
    return 2 * (d1 + d2) + 2


def _repeater_period(d1: int, d2: int) -> int:
    """RepeaterClock's period: ``2 h``, ``4 (1 + d1 + d2)``."""
    return 2 * _repeater_half(d1, d2)


def _repeater_first_lit(d1: int, d2: int) -> int:
    """Ticks from the enabling pull to the lamp's first rise: the loop's
    torch at 4, and the first repeater's ``2 d1``."""
    return RepeaterClock.TORCH_LIT + 2 * d1


def _repeater_lit(d1: int, d2: int) -> int:
    """Ticks the lamp is lit each period: ``h``, and the lamp's 4."""
    return _repeater_half(d1, d2) + 4


def _repeater_stop_after(d1: int, d2: int) -> int:
    """Ticks after the third rise the scenario stops the clock: half the
    lit span, ``d1 + d2 + 3``."""
    return _repeater_lit(d1, d2) // 2


def _repeater_edges(d1: int, d2: int) -> tuple:
    """The lamp's readings of the ``run`` scenario, ``(tick, lit)`` in tick
    order, counted from the enabling pull."""
    period = _repeater_period(d1, d2)
    lit = _repeater_lit(d1, d2)
    first = _repeater_first_lit(d1, d2)
    found = []
    for k in range(2):
        on = first + k * period
        off = on + lit
        found += [(on - 1, False), (on, True), (off - 1, True), (off, False)]
    third = first + 2 * period
    found += [(third - 1, False), (third, True)]
    return tuple(found)


def _repeater_delays(delays) -> tuple:
    """``delays`` as a :class:`RepeaterClock` keeps it, a tuple of two, or
    the refusal."""
    if isinstance(delays, (str, bytes)) or not isinstance(delays,
                                                          (tuple, list)):
        raise TypeError(f"{_REPEATER}'s delays is a pair (d1, d2) of "
                        f"repeater delays, 1 to 4, not {delays!r}")
    if len(delays) != 2:
        raise TypeError(f"{_REPEATER}'s delays is a pair (d1, d2) of "
                        f"repeater delays, not {len(delays)} of them")
    for delay in delays:
        if isinstance(delay, bool) or not isinstance(delay, int):
            raise TypeError(f"{_REPEATER}'s delays are whole numbers of "
                            f"repeater steps, 1 to 4, not {delay!r}")
        if delay not in RepeaterClock.DELAYS:
            raise NBTError(f"{_REPEATER}'s repeaters take a delay of 1 to 4 "
                           f"steps, as a repeater does, not {delay}")
    return (delays[0], delays[1])


def _kept_repeater_casing(casing) -> BlockState:
    """``casing`` as the clock keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    clock's own rows for the loop block and the lever's block, that it
    conducts, that a wall torch hangs on its east and its south side and a
    lever on its north side, as they hang in the unturned layout."""
    _one_block(casing, _REPEATER)
    kept = keep(casing, _ROLE, rule=_REPEATER,
                stands="its dust, repeaters and lamp stand on, its torches "
                       "and lever hang on",
                probe=RepeaterClock.LOOP)
    written = check_state(casing).canonical()
    found = facts(written.name, written.properties)
    if not found.conductor:
        raise NBTError(f"{_REPEATER} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if not found.holds("east"):
        raise NBTError(f"{_REPEATER} refuses casing={written}: "
                       f"{_NO_LOOP_TORCH}")
    if not found.holds("south"):
        raise NBTError(f"{_REPEATER} refuses casing={written}: "
                       f"{_NO_HOLD_TORCH}")
    if not found.holds("north"):
        raise NBTError(f"{_REPEATER} refuses casing={written}: "
                       f"{_NO_LEVER}")
    return kept


@lru_cache(maxsize=None)
def _repeater_run(d1: int, d2: int) -> Scenario:
    """RepeaterClock's one scenario (:meth:`RepeaterClock.scenarios`),
    built once a pair of delays."""
    clock = RepeaterClock
    lamp, lever = clock.LAMP, clock.LEVER
    period = _repeater_period(d1, d2)
    steps = [Snapshot("rest"), Wake(), Expect(lamp, {"lit": "false"}),
             Use(lever),
             Sample([lamp, clock.TORCH, clock.FIRST, clock.SECOND], every=1,
                    ticks=3 * period + 30, name="wave")]
    now = 0
    for tick, lit in _repeater_edges(d1, d2):
        if tick > now:
            steps.append(Wait(tick - now))
            now = tick
        steps.append(Expect(lamp, {"lit": "true" if lit else "false"}))
    steps += [Wait(_repeater_stop_after(d1, d2)), Use(lever),
              Wait(period + 12), Expect(lamp, {"lit": "false"}),
              Unchanged("rest"), Wait(20), Unchanged("rest")]
    return Scenario("run", tuple(steps))


def _rebuilt_repeater_clock(delays, casing) -> RepeaterClock:
    """A repeater clock rebuilt through its constructor, which is how one
    unpickles."""
    return RepeaterClock(delays, casing=casing)


# -- DaylightClock ------------------------------------------------------------

class DaylightClock:
    """A lamp that blinks once at dusk and once at dawn: the catalog's
    "daylight clock, dusk and dawn". An inverted daylight detector reads
    the night, a repeater makes any power of it a full signal -- the night
    as one bit -- and an observer watching that repeater, an edge detector,
    gives the lamp behind it one pulse each time the repeater turns.

    ``casing`` names the block of the floor course, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused: a clock in
    another casing than the one the game ran is ``static``. Every cell of
    the course plays the role ``line`` (:mod:`.casing`).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course:

    ======================================  ===============================
    cells                                   part
    ======================================  ===============================
    ``(0..3, -1, 0)``                       the casing, role ``line``
    ``(0, 0, 0)`` (:attr:`DETECTOR`)        a daylight detector, inverted,
                                            power 0
    ``(1, 0, 0)`` (:attr:`REPEATER`)        a repeater toward east, delay 1
    ``(2, 0, 0)`` (:attr:`OBSERVER`)        an observer watching west, the
                                            repeater
    ``(3, 0, 0)`` (:attr:`LAMP`)            a redstone lamp, unlit
    ======================================  ===============================

    8 blocks in a 4 x 2 x 1 box, the detector holding the block entity the
    game makes for one. It needs the sky over the detector
    (``Circuit.needs``: ``("sky", (0, 0, 0))``), every cell over it to the
    world's top empty, in the overworld; the writer refuses it elsewhere.
    One port, ``pulse``, power out of the lamp's east side, read by a
    repeater or a comparator facing away from it: no enable input, since
    the day holds it and its stimulus is the sky. One net, ``night``, from
    the detector to the repeater; the pulse is no net, since the static
    model reads no observer's pulse.

    :meth:`night` is the same circuit as it stands at night: the detector
    at power 11, what an inverted detector under open sky reads at the
    clock's 18000, and the repeater powered. It differs from
    :meth:`circuit` in those two properties alone, both play.

    **The arithmetic**, by the bytecode (javap 26.3) and the development
    runs of 2026-11-30: the detector reads the sky only on a game tick that
    is a multiple of 20 (``DaylightDetectorBlock.tickEntity``), so from the
    clock's change it turns within 20 ticks, at a tick ``g`` the launch's
    game time decides. From ``g`` the repeater turns at ``g + 2``
    (:attr:`REPEATER_AFTER_BEAT`), the observer fires two ticks after the
    repeater's shape update, so the lamp lights at ``g + 4``
    (:attr:`LIT_AFTER_BEAT`), and the observer's pulse of 2 and the lamp's
    hold of 4 put it out at ``g + 10`` (:attr:`DARK_AFTER_BEAT`). The two
    exact figures are measured as ``Delay`` steps counted from the
    detector's own change, one a scenario (:meth:`scenarios`); the rest are
    bounds from the clock's change.

    **What it is honest about.**

    * "Night" is the sky, not the clock: an inverted detector reads above 0
      from about 12040 to 23960, and by day in rain and thunder, which
      blend the sky's light toward night; so it blinks as a storm starts
      and as it ends.
    * The static model judges no daylight detector's cell -- what it reads
      is the sky -- so the writer names it unjudged, and it is written only
      at ``run``.
    * It is run on stone, its catalog sample; any other casing is
      ``static`` and refused until ``tools/bench_machine.py --record`` runs
      it.
    * One pulse port marks both dusk and dawn; which one a pulse was is
      read off the repeater.

    **The twin** (:meth:`twin`) is the same parts with the observer
    watching north, a quarter turn off: the repeater turns at dusk and no
    lamp lights. It is asked ``dusk`` alone, which it fails.

    :meth:`circuit`, :meth:`night` and :meth:`twin` are unplaced circuits,
    built once a value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`) or that is no plain block.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: The detector, inverted: local (across, up, out), designed facing
    #: south.
    DETECTOR = (0, 0, 0)
    #: The repeater reading it, toward east, delay 1.
    REPEATER = (1, 0, 0)
    #: The observer watching the repeater.
    OBSERVER = (2, 0, 0)
    #: The lamp behind the observer, the pulse port.
    LAMP = (3, 0, 0)
    #: The detector's power at night, at the clock's 18000 under open sky.
    NIGHT_POWER = 11
    #: The clock time the ``dusk`` and ``midnight`` scenarios set.
    NIGHT_TIME = 18000
    #: Game ticks from the detector's change to the repeater's.
    REPEATER_AFTER_BEAT = 2
    #: Game ticks from the detector's change to the lamp lighting.
    LIT_AFTER_BEAT = 4
    #: Game ticks from the detector's change to the lamp dark again.
    DARK_AFTER_BEAT = 10
    #: The most game ticks from the clock's change to the detector's.
    BEAT = 20

    __slots__ = ("_casing", "_memo")

    def __init__(self, *, casing):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_daylight_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a DaylightClock is immutable")

    def __delattr__(self, name):
        raise AttributeError("a DaylightClock is immutable")

    def __copy__(self) -> "DaylightClock":
        return self

    def __deepcopy__(self, memo) -> "DaylightClock":
        return self

    def __reduce__(self):
        return _rebuilt_daylight_clock, (self._casing,)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, DaylightClock):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((DaylightClock, self._key()))

    def __repr__(self) -> str:
        return f"<DaylightClock casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, *, night: bool = False,
              watching: str = "west") -> Circuit:
        """The layout of :class:`DaylightClock`'s docstring, as it stands
        at night with ``night``, its observer watching ``watching``."""
        casing = self._casing
        parts = [Part.block((across, -1, 0), casing, casing=_ROLE)
                 for across in range(4)]
        parts += [
            Part.detector(self.DETECTOR, inverted=True,
                          power=self.NIGHT_POWER if night else 0),
            Part.repeater(self.REPEATER, toward="east", delay=1,
                          powered=night),
            Part.observer(self.OBSERVER, watching=watching),
            Part.lamp(self.LAMP),
        ]
        return Circuit(
            parts, name=name,
            ports=[Port("pulse", self.LAMP, "east", "power_out")],
            nets=[Net("night", (self.DETECTOR,), (self.REPEATER,))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The clock, unplaced, as it stands by day, named ``"daylight
        clock"``: what a session places and what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_DAYLIGHT_NAME))

    def night(self) -> Circuit:
        """The same clock as it stands at night, unplaced, named
        ``"daylight clock, as it stands at night"``: the detector at power
        11 and the repeater powered. The game runs it from that stand under
        the bench's noon, which is how the way back at dawn is asked."""
        return self._memoized(
            "night", lambda: self._made(_DAYLIGHT_NIGHT_NAME, night=True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"daylight clock,
        observer turned"``: the same parts with the observer watching
        north, a quarter turn off, so the repeater's turn reaches no
        observer and the lamp never lights. It differs from
        :meth:`circuit` in :attr:`OBSERVER` alone."""
        return self._memoized(
            "twin", lambda: self._made(_DAYLIGHT_TWIN_NAME, watching="north"))

    def scenarios(self) -> tuple:
        """What the game is asked of :meth:`circuit`, ``(noon, dusk)``, in
        the cells of the unturned circuit:

        * ``noon``: ``Snapshot("rest")``, a ``Wake()``, 25 ticks, the lamp
          dark and every state of the box as at rest -- the clock stands
          still under the bench's noon;
        * ``dusk``: the clock set to 18000 as step 0; the repeater turning
          exactly :attr:`REPEATER_AFTER_BEAT` ticks after the detector does,
          measured as ``repeater_after_beat``; the lamp lit within 24 ticks
          of the clock's change (``pulse``) and dark within 34
          (``over``); 12 ticks on, the repeater powered, the detector at
          11 and the lamp dark; then ``Snapshot("night")``, a ``Wake()``
          and the box as that snapshot holds it.

        One ``Delay`` a scenario: a second starts only once the first is
        over, by when what it counts from has passed."""
        return (_daylight_noon(), _daylight_dusk())

    def night_scenarios(self) -> tuple:
        """What the game is asked of :meth:`night`, ``(midnight, dawn)``:

        * ``midnight``: the clock set to 18000 as step 0,
          ``Snapshot("rest")``, a ``Wake()``, 25 ticks, the lamp dark and
          the box as at rest -- the night stand is at rest at night;
        * ``dawn``: under the bench's noon, the lamp lighting exactly
          :attr:`LIT_AFTER_BEAT` ticks after the detector falls to 0,
          measured as ``lit_after_beat``; 20 ticks on, the repeater
          unpowered, the detector at 0 and the lamp dark; then
          ``Snapshot("day")``, a ``Wake()`` and the box as that snapshot
          holds it. It is the one case shape that starts away from rest:
          none of its steps is a stimulus, and the sky is its stimulus."""
        return (_daylight_midnight(), _daylight_dawn())

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``daylight_clock``, :meth:`circuit` with :meth:`scenarios`, and
        ``daylight_clock_night``, :meth:`night` with
        :meth:`night_scenarios`, which must pass in every frame; and
        ``daylight_clock_twin``, :meth:`twin` asked ``dusk`` alone, which
        must fail, since a twin's every case must. No cross-run."""
        noon, dusk = self.scenarios()
        return (("daylight_clock", self.circuit(), (noon, dusk), "pass"),
                ("daylight_clock_night", self.night(),
                 self.night_scenarios(), "pass"),
                ("daylight_clock_twin", self.twin(), (dusk,), "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The clock stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the detector at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The clock placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the detector: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _kept_daylight_casing(casing) -> BlockState:
    """``casing`` as the daylight clock keeps it: refused as a Mix or a
    Material, then held to the role ``line`` (:func:`.casing.keep`)."""
    _one_block(casing, _DAYLIGHT)
    return keep(casing, _ROLE, rule=_DAYLIGHT,
                stands="its detector, repeater, observer and lamp stand on")


def _lamp(lit: bool) -> Expect:
    return Expect(DaylightClock.LAMP, {"lit": "true" if lit else "false"})


@lru_cache(maxsize=None)
def _daylight_noon() -> Scenario:
    """DaylightClock's ``noon`` (:meth:`DaylightClock.scenarios`)."""
    return Scenario("noon", (Snapshot("rest"), Wake(), Wait(25), _lamp(False),
                             Unchanged("rest")))


@lru_cache(maxsize=None)
def _daylight_dusk() -> Scenario:
    """DaylightClock's ``dusk`` (:meth:`DaylightClock.scenarios`), asked of
    the clock and of its twin."""
    clock = DaylightClock
    night = str(clock.NIGHT_POWER)
    return Scenario("dusk", (
        SetTime(clock.NIGHT_TIME),
        Delay((clock.DETECTOR, {"power": night}),
              (clock.REPEATER, {"powered": "true"}),
              clock.REPEATER_AFTER_BEAT, timeout=30,
              name="repeater_after_beat"),
        Expect(clock.LAMP, {"lit": "true"},
               within=clock.BEAT + clock.LIT_AFTER_BEAT, name="pulse"),
        Expect(clock.LAMP, {"lit": "false"},
               within=clock.BEAT + clock.DARK_AFTER_BEAT + 4, name="over"),
        Wait(12),
        Expect(clock.REPEATER, {"powered": "true"}),
        Expect(clock.DETECTOR, {"power": night}),
        _lamp(False),
        Snapshot("night"),
        Wake(),
        Unchanged("night"),
    ))


@lru_cache(maxsize=None)
def _daylight_midnight() -> Scenario:
    """DaylightClock's ``midnight`` (:meth:`DaylightClock.night_scenarios`)."""
    return Scenario("midnight", (SetTime(DaylightClock.NIGHT_TIME),
                                 Snapshot("rest"), Wake(), Wait(25),
                                 _lamp(False), Unchanged("rest")))


@lru_cache(maxsize=None)
def _daylight_dawn() -> Scenario:
    """DaylightClock's ``dawn`` (:meth:`DaylightClock.night_scenarios`)."""
    clock = DaylightClock
    return Scenario("dawn", (
        Delay((clock.DETECTOR, {"power": "0"}), (clock.LAMP, {"lit": "true"}),
              clock.LIT_AFTER_BEAT, timeout=30, name="lit_after_beat"),
        Wait(20),
        Expect(clock.REPEATER, {"powered": "false"}),
        Expect(clock.DETECTOR, {"power": "0"}),
        _lamp(False),
        Snapshot("day"),
        Wake(),
        Unchanged("day"),
    ))


def _rebuilt_daylight_clock(casing) -> DaylightClock:
    """A daylight clock rebuilt through its constructor, which is how one
    unpickles."""
    return DaylightClock(casing=casing)
