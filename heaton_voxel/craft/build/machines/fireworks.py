"""Fireworks: a show of rockets fired up by dispensers standing in one line
of repeaters, family ``shows``.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenario the game's test server is asked,
so the probe (``tools/probe_machines.py --rule FireworkShow``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`FireworkShow`, which answers the catalog's request "fireworks
displays", with the value its show is written in, :class:`Volley`.

**Where the design came from.** The layout is the later track's group 8
design's (``later/group8/DESIGN.md`` 4.2): the spine of :mod:`.sequence`,
which :class:`~.music.NoteSequencer` stands its note blocks on, with a
dispenser firing up where a note block would stand. It is drawn from the
game's own ``DispenserBlock``, ``RepeaterBlock`` and ``LeverBlock`` (javap
26.4) and was run in the design's ``lines`` prototype of 2026-12-11. No
grid was consulted. Every dispenser in the line *is* a block of the line:
the repeater before it powers it strongly, the dispensers beside it read
that in the same tick, and the repeater after it carries the line on.

**What a dispenser does** (``DispenserBlock``, javap 26.4). At a neighbor
update, powered at its own cell or the cell above and not ``triggered``,
it schedules its tick 4 on and sets ``triggered``; falling, it clears it.
Its tick draws a filled slot with the level's random and runs the item's
dispense behavior, which for a firework rocket is ``shoot_projectile``
(``data/minecraft/dispense_behavior/firework_rocket.json``): the rocket
is shot and its stack shrinks by one. So each dispenser holds one stack,
in slot 0, and the draw has one slot to take.

**What a rocket does** (``FireworkRocketEntity``, javap 26.4, read and not
run): it climbs for ``10 (1 + flight) + nextInt(6) + nextInt(7)`` ticks
and bursts; a rocket with stars bursts at once on the first block it
meets, while one with none is stopped there until its flight is spent,
since ``onHitBlock`` explodes it only where ``hasExplosion()`` is true; a
burst with stars hurts anything living within 5 blocks of it in line of
sight. No
run of the game counts a rocket in the air: a scenario counts item
entities alone (``Lying``), and a rocket is none.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from ...contents import Fireworks, Star, Stack
from .circuit import HAND, Circuit, Net, Port
from .parts import Part
from .scenario import (Expect, Holds, Scenario, Snapshot, Unchanged, Use,
                       Wait, Wake)
from .sequence import DOORSTEP, LEVER, MOST_STATIONS, STAND, kept_casing, spine
from .stock import ROCKET

__all__ = ["FireworkShow", "Volley"]

#: The rule's name, as its refusals say it.
_RULE = "FireworkShow"

#: The circuit's name.
_NAME = "firework show"

#: The casing role of the block under each dispenser.
_COURSE = "course"

#: How many cells over each dispenser are kept clear: the rocket's way up
#: out of the machine, where a block would burst a rocket with stars
#: against it and stop one with none until its flight is spent.
_CLEAR = 3

#: The game ticks from a dispenser's arming to its shot: its tick is
#: scheduled 4 on.
_SHOT = 4

#: The volley whose repeater the twin turns round, where the show has one;
#: a shorter show's twin turns its last volley's.
_TWIN_VOLLEY = 3

#: The ticks the scenario waits once every volley has fired, before the
#: lever is pushed back.
_HOLD = 10

#: How many times the scenario pulls the lever.
_PULLS = 2

#: The gaps, in redstone ticks, after which a volley's arming carries no
#: measure: the step that asks for it starts only once the volley before
#: has fired, ``T_k + 4``, which with a gap of 2 is the tick it arms and
#: with a gap of 1 two ticks past it.
_UNMEASURED = (1, 2)

#: The longest window a scenario step waits, in game ticks (the
#: scenario's own bound on ``within``): the last volley's shot, ``T_k +
#: 4``, must fall inside it for the show to have a scenario.
_MOST_TICKS = 72000

#: Where a rocket bursts, blocks over its dispenser, by flight: the
#: lifetime ``10 (1 + flight) + nextInt(6) + nextInt(7)`` read off the
#: bytecode, never run.
_BURSTS = {1: "10 to 16", 2: "15 to 21", 3: "20 to 26"}


class Volley(NamedTuple):
    """One volley of a show: ``after``, the redstone ticks since the
    volley before (since the lever, for the first), 1 or more, a redstone
    tick being two game ticks; and ``loads``, one to three
    :class:`~heaton_voxel.craft.contents.Stack` values of firework
    rockets, one a dispenser, all fired together. A value with nothing
    checked; a :class:`FireworkShow` holds every volley as it is made."""

    after: int
    loads: tuple


def _load(value, volley: int, n: int) -> Stack:
    """``value``, a stack of rockets, as the show keeps it, or the refusal
    naming volley ``volley``'s dispenser ``n``."""
    what = f"{_RULE}'s volley {volley}, dispenser {n}"
    if not isinstance(value, Stack):
        raise TypeError(f"{what} holds a Stack of {ROCKET}, as "
                        f"Stack({ROCKET!r}, 16, fireworks=Fireworks(flight=2)), "
                        f"not {value!r}")
    if value.item != ROCKET:
        raise NBTError(f"{what} holds firework rockets, {ROCKET}, the one item "
                       f"a dispenser shoots up as a rocket, not {value.item}")
    return value


def _volley(value, volley: int) -> Volley:
    """``value``, a :class:`Volley` or ``(after, loads)`` -- a tuple or a
    list of two -- as the show keeps it, or the refusal naming volley
    ``volley``."""
    what = f"{_RULE}'s volley {volley}"
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise TypeError(f"{what} is a Volley(after, loads), not {value!r}")
    after, loads = value
    if isinstance(after, bool) or not isinstance(after, int):
        raise TypeError(f"{what}: its after is a whole number of redstone "
                        f"ticks since the volley before, not {after!r}")
    if after < 1:
        raise NBTError(f"{what}: its after is 1 redstone tick or more -- "
                       f"each volley stands behind a repeater of its own -- "
                       f"not {after}")
    if isinstance(loads, (str, bytes, Stack)) or not isinstance(loads, (tuple,
                                                                         list)):
        raise TypeError(f"{what}: its loads are a tuple of one to "
                        f"{MOST_STATIONS} Stacks of {ROCKET}, one a dispenser, "
                        f"not {loads!r}")
    if not 1 <= len(loads) <= MOST_STATIONS:
        raise NBTError(f"{what} fires 1 to {MOST_STATIONS} dispensers -- one "
                       f"in the line and one each side -- not {len(loads)}")
    return Volley(after, tuple(_load(load, volley, n)
                               for n, load in enumerate(loads)))


def _show(volleys) -> tuple:
    """``volleys`` as the rule keeps them, a tuple of :class:`Volley`, or
    the refusal."""
    if isinstance(volleys, (str, bytes)) or not isinstance(volleys,
                                                           (tuple, list)):
        raise TypeError(f"{_RULE}'s volleys are a tuple of Volley(after, "
                        f"loads), not {volleys!r}")
    if not volleys:
        raise NBTError(f"{_RULE} has one volley or more, and this one has "
                       f"none")
    return tuple(_volley(volley, k) for k, volley in enumerate(volleys))


def _rockets(flight: int, *stars) -> Stack:
    """Sixteen rockets of ``flight`` carrying ``stars``: a load of the
    sample."""
    return Stack(ROCKET, 16, fireworks=Fireworks(flight=flight, stars=stars))


class FireworkShow:
    """A floor lever and one line of repeaters in which every dispenser is
    a block of the line, firing up, up to three a volley: pull the lever
    and each dispenser fires one rocket at its tick, push it back and it
    re-arms, firing nothing. The catalog's "fireworks displays".

    ``volleys`` is a sequence of :class:`Volley` (or ``(after, loads)``
    pairs, a tuple or a list of two), each ``after`` redstone ticks behind
    the one before and loading one to three dispensers, each with one
    :class:`~heaton_voxel.craft.contents.Stack` of
    :data:`~.stock.ROCKET`, its rockets carrying the
    :class:`~heaton_voxel.craft.contents.Fireworks` it shows. ``casing``
    names the block under the lever, every repeater and every dispenser,
    an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, ``minecraft:stone`` unless said, kept as its canonical
    state less what a block update derives. Every casing cell plays the
    role ``course``, and the casing is held to the role ``line`` besides,
    since the lever and the repeaters stand on it.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    floor course the machine writes: the spine of :mod:`.sequence`, the
    lever at ``(0, 0, 0)`` and the line running along across, each
    volley's repeaters then its stations. A station is a dispenser at up
    0 firing up, written ``triggered=false``, its stack in slot 0; under
    it at up -1 casing. The three cells over every dispenser are
    ``clear``. A volley's first load stands in the line, its second at
    out +1 and its third at out -1.

    One port, ``start``, the lever, worked by hand from the west, the
    player standing on :data:`.sequence.STAND`. One net, ``start``, the
    lever to every dispenser, which the static model judges: every cell
    is a family it knows, so any show is writable at ``proof="static"``.
    No stroke. Each dispenser's block entity holds its stack, rendered at
    its chunk's DataVersion. No dust, no piston: one copy an execution,
    every site. No need of the sky is declared to the writer: what stands
    over the three clear cells is the owner's to keep open.

    **When each volley fires.** Volley ``k``'s dispensers are triggered
    ``T_k = 2 x (after_0 + ... + after_k)`` game ticks after the pull
    (:attr:`ticks`), each fires one rocket 4 ticks later, and each clears
    ``triggered`` ``T_k`` after the push back. That is the bytecode's
    arithmetic, which the ``lines`` prototype measured exactly.

    **A gap of 1 or 2 after the first** (:attr:`unmeasured`): the
    scenario asks for a volley's arming only once the volley before has
    fired, at ``T_{k-1} + 4``, so a volley one or two redstone ticks
    behind it has armed already and its arming carries no measure. Such
    a show is written and its rockets counted; it is refused as a sample
    of the game's (:meth:`cases`).

    **The twin** (:meth:`twin`) is the line with the repeater right before
    volley 3 turned round (a show of fewer volleys: its last volley's):
    that volley and every one after it never fire. The static check
    refuses it as a net no lever reaches.

    **Proof.** :attr:`SAMPLE` is ``run`` where the game ran it. Any other
    show is ``static``: ``proof="static"`` writes it, leaving out that no
    tick is counted and nothing here sees a rocket fly.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: ``volleys`` that are no
    sequence, a volley that is no pair, an ``after`` that is no whole
    number, loads that are no sequence or a load that is no
    :class:`~heaton_voxel.craft.contents.Stack` (a ``TypeError``); no
    volleys, an ``after`` under 1, a volley of no loads or more than
    three, or a stack of anything but firework rockets (an ``NBTError``
    naming the volley and the dispenser). For ``casing``:
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the
    role ``line`` or ``course`` (:func:`.casing.unfit`) or is no plain
    block.

    Immutable and hashable: equal to another when its volleys and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The show the game runs: five volleys, ``after`` 2, 3, 5, 4 and 7,
    #: so they arm at 4, 10, 20, 28 and 42 game ticks and fire at 8, 14,
    #: 24, 32 and 46; of 1, 1, 3, 2 and 3 dispensers, ten in all, each
    #: holding 16 rockets of one kind, flights 1 to 3, stars of all five
    #: shapes. No gap after the first is 1 or 2, so every volley's arming
    #: is a measure.
    SAMPLE = (
        Volley(2, (_rockets(1, Star("small_ball", ("red",))),)),
        Volley(3, (_rockets(2, Star("large_ball", ("blue", "white"),
                                    fade=("light_blue",))),)),
        Volley(5, (_rockets(1, Star("star", ("yellow",), twinkle=True)),
                   _rockets(2, Star("burst", ("orange",), trail=True)),
                   _rockets(3, Star("creeper", ("lime",))))),
        Volley(4, (_rockets(2, Star("small_ball", ("magenta", "pink"))),
                   _rockets(3, Star("large_ball", ("cyan",),
                                    fade=("purple",), trail=True)))),
        Volley(7, (_rockets(3, Star("large_ball", ("red", "white", "blue"),
                                    trail=True, twinkle=True)),
                   _rockets(3, Star("burst", ("yellow",)),
                            Star("small_ball", ("orange",))),
                   _rockets(3, Star("star", ("white",), fade=("yellow",),
                                    twinkle=True)))),
    )
    #: The lever, the port ``start``.
    LEVER = LEVER
    #: The floor block a player stands on to work the lever.
    STAND = STAND
    #: A floor block a session may walk from to the stand.
    DOORSTEP = DOORSTEP
    #: The volley whose repeater the twin turns round.
    TWIN_VOLLEY = _TWIN_VOLLEY
    #: How many cells over each dispenser are kept clear.
    CLEAR = _CLEAR

    __slots__ = ("_volleys", "_casing", "_memo")

    def __init__(self, volleys, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_volleys", _show(volleys))
        set_(self, "_casing", kept_casing(casing, _RULE))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a FireworkShow is immutable")

    def __delattr__(self, name):
        raise AttributeError("a FireworkShow is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "FireworkShow":
        return self

    def __deepcopy__(self, memo) -> "FireworkShow":
        return self

    def __reduce__(self):
        return _rebuilt, (self._volleys, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def volleys(self) -> tuple:
        """The show, a tuple of :class:`Volley`, each holding a tuple of
        stacks."""
        return self._volleys

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def ticks(self) -> tuple:
        """The game tick each volley's dispensers are triggered at, counted
        from the pull, and cleared at, counted from the push back; each
        fires 4 ticks after it is triggered."""
        return self._spine().ticks

    @property
    def dispensers(self) -> tuple:
        """Each volley's dispensers, local, volley 0's first: the one in
        the line, then out +1, then out -1."""
        return self._spine().stations

    @property
    def unmeasured(self) -> tuple:
        """The volleys whose arming carries no measure: every volley after
        the first that comes 1 or 2 redstone ticks behind the one before,
        by index."""
        return tuple(k for k, volley in enumerate(self._volleys)
                     if k and volley.after in _UNMEASURED)

    @property
    def pulls(self) -> int:
        """How many pulls the show holds before a dispenser runs dry: the
        fewest rockets a dispenser holds."""
        return min(load.count for volley in self._volleys
                   for load in volley.loads)

    @property
    def twin_volley(self) -> int:
        """The volley whose repeater the twin turns round: volley 3, or the
        last volley of a shorter show."""
        return min(_TWIN_VOLLEY, len(self._volleys) - 1)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._volleys, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, FireworkShow):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((FireworkShow, self._key()))

    def __repr__(self) -> str:
        return (f"<FireworkShow volleys={len(self._volleys)} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def _spine(self, turned=None):
        return self._memoized(("spine", turned), lambda: spine(
            [volley.after for volley in self._volleys],
            [len(volley.loads) for volley in self._volleys],
            self._casing, turned=turned))

    def _made(self, name: str, turned) -> Circuit:
        """The layout of :class:`FireworkShow`'s docstring, the repeater
        right before volley ``turned`` turned round where it is not
        None."""
        laid = self._spine(turned)
        parts = list(laid.parts)
        volume = {}
        for volley, cells in zip(self._volleys, laid.stations):
            for load, cell in zip(volley.loads, cells):
                x, _, z = cell
                parts += [Part.dispenser(cell, firing="up", items=(load,)),
                          Part.block((x, -1, z), self._casing,
                                     casing=_COURSE)]
                for up in range(1, _CLEAR + 1):
                    volume[(x, up, z)] = "clear"
        sinks = tuple(cell for cells in laid.stations for cell in cells)
        return Circuit(
            parts, name=name,
            ports=[Port("start", LEVER, "west", HAND, stand=STAND)],
            nets=[Net("start", (LEVER,), sinks)],
            volume=volume)

    def circuit(self) -> Circuit:
        """The show, unplaced, named ``"firework show"``: what a session
        places and, for :attr:`SAMPLE`, what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, None))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"firework show, the
        repeater before volley 3 turned round"`` (the volley
        :attr:`twin_volley` names): the same parts with that one
        repeater's signal leaving west, so that volley and every one after
        it never fire."""
        volley = self.twin_volley
        return self._memoized("twin", lambda: self._made(
            f"{_NAME}, the repeater before volley {volley} turned round",
            volley))

    # -- what the game is asked ----------------------------------------------

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``, for each volley ``k`` and each of the two pulls (the
        second's names with a ``2``): ``arm_<k>`` (``arm2_<k>``), the tick
        its dispenser in the line is triggered after the pull, ``T_k``;
        ``shot_<k>`` (``shot2_<k>``), the tick it holds one rocket fewer,
        ``T_k + 4``; and ``off_<k>`` (``off2_<k>``), the tick it is no
        longer triggered after the push back, ``T_k``. A volley of
        :attr:`unmeasured` has no ``arm``."""
        skipped = set(self.unmeasured)
        found = {}
        for pull in range(1, _PULLS + 1):
            mark = "" if pull == 1 else str(pull)
            for k, tick in enumerate(self.ticks):
                if k not in skipped:
                    found[f"arm{mark}_{k}"] = tick
                found[f"shot{mark}_{k}"] = tick + _SHOT
            for k, tick in enumerate(self.ticks):
                found[f"off{mark}_{k}"] = tick
        return {"show": found}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(show,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame. Every
        tick below counts from the use of the lever before it, and ``n``
        is what a dispenser holds at rest:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when no
           cell of the box changes, and ``Unchanged("rest",
           block_entities=True)``;
        2. twice over, pull ``p`` 1 and 2: the lever is used; for each
           volley in order, its dispenser in the line triggered by ``T_k``
           (``arm_<k>``, then ``arm2_<k>``), every dispenser of the volley
           holding ``n - p + 1`` rockets at once, not yet fired, its
           dispenser in the line ``n - p`` by ``T_k + 4`` (``shot_<k>``,
           ``shot2_<k>``), and the others ``n - p`` at once; a
           ``Wait(10)``, and the lever used again; for each volley in
           order, its dispenser in the line no longer triggered by ``T_k``
           (``off_<k>``, ``off2_<k>``), and the others at once;
        3. every block of the box as it was at rest (``Unchanged("rest",
           name="restored")``), each dispenser two rockets down.

        No step needs a player, the sky or a dimension. Refused (an
        ``NBTError``) where a dispenser holds fewer than two rockets,
        which two pulls would empty past nothing, and where the last
        volley fires later than 72000 game ticks after the pull, the
        longest a scenario step waits."""
        if self.ticks[-1] + _SHOT > _MOST_TICKS:
            raise NBTError(
                f"{_RULE}'s show scenario waits at most {_MOST_TICKS} game "
                f"ticks for a volley to fire, and this show's last volley "
                f"fires {self.ticks[-1] + _SHOT} game ticks after the pull")
        for k, volley in enumerate(self._volleys):
            for n, load in enumerate(volley.loads):
                if load.count < _PULLS:
                    raise NBTError(
                        f"{_RULE}'s show scenario pulls the lever "
                        f"{_PULLS} times, so every dispenser holds "
                        f"{_PULLS} rockets or more, and volley {k}'s "
                        f"dispenser {n} holds {load.count}")
        counts = tuple(tuple(load.count for load in volley.loads)
                       for volley in self._volleys)
        return (_show_scenario(self.ticks, self.dispensers, counts),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``firework_show``, which must pass in every frame, and
        ``firework_show_twin``, its twin, asked the same, which must fail
        at ``arm_<twin volley>``. The catalog samples :attr:`SAMPLE`
        alone.

        Refused (an ``NBTError``) for a show with a volley of
        :attr:`unmeasured`: a sample the game runs measures every arming,
        and such a volley's carries no measure."""
        if self.unmeasured:
            k = self.unmeasured[0]
            raise NBTError(
                f"{_RULE} refuses this show as a sample of the game's: its "
                f"volley {k} comes {self._volleys[k].after} redstone "
                f"tick{'' if self._volleys[k].after == 1 else 's'} behind "
                f"the one before, so it has armed before the scenario asks, "
                f"once volley {k - 1} has fired, and its arming carries no "
                f"measure; a sample's gaps after the first are 3 or more")
        scenarios = self.scenarios()
        return (("firework_show", self.circuit(), scenarios, "pass"),
                ("firework_show_twin", self.twin(), scenarios, "fail"))

    def describe(self) -> str:
        """What the show asks of whoever fires it, one sentence a line: how
        it is fired, how long it lasts, how many pulls it holds, what the
        sky must be, where a rocket bursts and what a burst does, what no
        run has seen, the gaps that carry no measure, and what it is
        proven by."""
        n = len(self._volleys)
        volleys = "1 volley" if n == 1 else f"{n} volleys"
        count = sum(len(volley.loads) for volley in self._volleys)
        dispensers = "1 dispenser" if count == 1 else f"{count} dispensers"
        last = self.ticks[-1] + _SHOT
        pulls = self.pulls
        flights = sorted({load.fireworks.flight for volley in self._volleys
                          for load in volley.loads})
        said = [f"{_BURSTS[flight]} at flight {flight}" for flight in flights]
        said[0] = (f"{_BURSTS[flights[0]]} blocks over its dispenser at "
                   f"flight {flights[0]}")
        heights = (said[0] if len(said) == 1
                   else f"{', '.join(said[:-1])} and {said[-1]}")
        lines = [
            f"A firework show of {volleys} and {dispensers}: stand at the "
            f"lever (start), at the end of the line, and pull it, and every "
            f"dispenser fires one rocket straight up, the last volley "
            f"{last} game ticks ({last / 20:g} s) after the pull; push it "
            f"back and the dispensers re-arm, firing nothing, ready for the "
            f"next pull.",
            f"Each pull fires one rocket a dispenser, so the show holds "
            f"{pulls} pull{'' if pulls == 1 else 's'} before a dispenser is "
            f"empty and must be filled again by hand.",
            f"The sky must be open over every dispenser, all the way up: a "
            f"rocket with stars bursts on the first block it meets, so under "
            f"a roof, a tree or a ledge it bursts there, against it, a rocket "
            f"with none is stopped there until its flight is spent, and "
            f"nothing here checks what stands over the {_CLEAR} cells kept "
            f"clear.",
            f"A rocket bursts in the open about {heights}; a burst with "
            f"stars hurts anything living within 5 "
            f"blocks of it in line of sight, so watch from the lever, not "
            f"from under the show.",
            "No run of the game sees a rocket in the air or its burst: what "
            "the game was asked is each dispenser triggered at its tick and "
            "holding one rocket fewer 4 ticks later.",
            "A volley 1 or 2 redstone ticks behind the one before has armed "
            "before the game is asked whether it has, so such a show is "
            "written and its rockets counted, but carries no measure of "
            "when that volley arms.",
        ]
        if self.unmeasured:
            named = ", ".join(str(k) for k in self.unmeasured)
            which = "volley" if len(self.unmeasured) == 1 else "volleys"
            lines.append(f"This show has such a gap before {which} {named}.")
        lines += [
            "A sculk sensor hears the lever, every rocket as it leaves its "
            "dispenser, a dispenser that fires empty, and every burst "
            "within its reach (8 blocks, 16 for a calibrated one): keep "
            "sensors out of that reach of the whole line and of the sky "
            "over it.",
            "Anything else that powers a dispenser or a repeater of the "
            "line fires it too.",
            "The sample show is written at run, where a verdict of the game "
            "covers it; any other show is written at proof='static', on "
            "the static signal model alone: no tick is counted there, and "
            "nothing here sees a rocket fly.",
        ]
        return "\n".join(lines)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The show stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the lever at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The show placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the lever: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _show_scenario(ticks: tuple, dispensers: tuple, counts: tuple) -> Scenario:
    """FireworkShow's ``show`` (:meth:`FireworkShow.scenarios`) for volleys
    armed at ``ticks`` in the dispensers ``dispensers``, holding
    ``counts`` rockets at rest, built once a show."""
    armed, idle = {"triggered": "true"}, {"triggered": "false"}
    steps = [Snapshot("rest"), Wake(),
             Unchanged("rest", block_entities=True)]
    for pull in range(1, _PULLS + 1):
        mark = "" if pull == 1 else str(pull)
        steps.append(Use(LEVER))
        for k, (tick, cells, held) in enumerate(zip(ticks, dispensers,
                                                    counts)):
            steps.append(Expect(cells[0], armed, within=tick,
                                name=f"arm{mark}_{k}"))
            steps += [Holds(cell, ROCKET, n - pull + 1)
                      for cell, n in zip(cells, held)]
            steps.append(Holds(cells[0], ROCKET, held[0] - pull,
                               within=tick + _SHOT, name=f"shot{mark}_{k}"))
            steps += [Holds(cell, ROCKET, n - pull)
                      for cell, n in zip(cells[1:], held[1:])]
        steps += [Wait(_HOLD), Use(LEVER)]
        for k, (tick, cells) in enumerate(zip(ticks, dispensers)):
            steps.append(Expect(cells[0], idle, within=tick,
                                name=f"off{mark}_{k}"))
            steps += [Expect(cell, idle) for cell in cells[1:]]
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("show", tuple(steps))


def _rebuilt(volleys, casing) -> FireworkShow:
    """A show rebuilt through its constructor, which is how one
    unpickles."""
    return FireworkShow(volleys, casing=casing)
