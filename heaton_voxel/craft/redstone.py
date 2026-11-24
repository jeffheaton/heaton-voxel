"""The static signal model: what the game's own redstone code says of a plan
laid over a world, worked out without running the game.

Five families are modeled, each by its block's own class (:data:`FAMILIES`):
dust (``RedstoneWireBlock``), the repeater, the standing and the wall
redstone torch, the redstone lamp and the lever. Every other block takes
part only as the generated facts record it
(:func:`~heaton_voxel.craft.block_facts.mechanics` and
:func:`~heaton_voxel.craft.block_facts.facts`): the signal it gives each
way, weak and strong, whether it conducts, whether dust joins it, and what
dust stands on and climbs.

**Local power** is the game's ``SignalGetter``, an interface of default
methods that ``Level`` and ``ServerLevel`` override none of, ported line
by line: :func:`emission` (a block state's ``getSignal``), :func:`strong`
(``getDirectSignal``), :func:`signal` (``SignalGetter.getSignal``: a
conductor hands on the strongest strong power reaching it),
:func:`strong_into` (``getDirectSignalTo``), :func:`power_into`
(``getBestNeighborSignal``, or with ``for_wire=True`` the wire's own
``getBlockSignal``, which asks it with every dust silenced),
:func:`powered` (``hasNeighborSignal``) and :func:`control_input`
(``getControlInputSignal``, what a diode takes from beside it).

**The wire** is ``RedstoneWireBlock`` and its default evaluator:
:func:`wire_side` and :func:`wire_sides` (``getConnectingSide`` and
``getConnectionState``: which ways dust points, which decides what it
powers), :func:`incoming_wire` and :func:`wire_target`
(``getIncomingWireSignal`` and ``calculateTargetStrength``: the power one
neighbor update gives it) and :func:`settle_wires`, the one power every
dust of a region comes to, whatever order the game updates it in.

**The other families' inputs** are their blocks' own methods:
:func:`diode_input`, :func:`alternate`, :func:`locked` and
:func:`prioritized` (a repeater's input, side input, lock and tick
priority, ``DiodeBlock`` and ``RepeaterBlock``), :func:`torch_fed` (what
the block a torch stands or hangs on gives it) and :func:`survives`
(``canSurvive``, by the generated footing). A lamp is lit by
:func:`powered`; a lever reads nothing.

**One update, and rest** (D6: a machine is at rest when no block changes
without a stimulus). :func:`next_update` is what one round of updates
does to a cell of the five -- a shape update from each side
(``updateShape``) and a neighbor update (``handleNeighborChanged``) -- as
an :class:`Update`, the state it comes to included; :func:`rest_state`
judges every cell of a plan by it into a :class:`RestReport`: a
:class:`RestFault` for each cell that would change, and an
:class:`Unjudged` for each cell no rule here judges (:func:`considered`:
every other source, reader or analog block), never a yes or no.

**The power view** (:func:`power_level`) prints the one number a cell
shows: dust its power, a source the most it gives, a reader what reaches
it, a conductor the strong power it hands on. :func:`output_sides` is
where a block could give a signal at all.

**Steady state and nets.** :func:`settle` brings the five families among
some cells to rest, some cells held at a state (a lever thrown), round by
round, and names an :class:`Unknown` wherever no rest can be named: a loop
through a torch or a repeater it disturbs, a lock that moves while it
settles, a cell that would break, a circuit still changing after its
rounds. :func:`rest_states` is the states a machine is written in, or a
refusal. :func:`reach` settles a circuit again with each :class:`Driver`
of each :class:`Trial` thrown, and compares every load's reading:
:func:`unreached`, in the writer's form, gives a :class:`Finding` for each
declared load no lever reaches and for whatever it could not try.

Conventions:

* A cell is ``(x, y, z)``; a side is one of :data:`SIDES`, the game's
  ``Direction.values()`` order. A malformed cell or side is an
  ``NBTError`` naming it.
* A signal function names the emitter's cell and ``toward``, the side of
  it the receiver is on: ``signal(view, lamp, "east")`` is what the block
  at ``lamp`` gives the cell east of it. The game names the receiver's
  view instead -- ``SignalGetter.getSignal(pos, direction)`` is the block
  at ``pos`` as the cell at ``pos.relative(direction.getOpposite())`` sees
  it -- so the game's direction is ``OPPOSITE[toward]``, everywhere.
* A value is an ``int`` 0..15, a ``bool``, a ``BlockState`` or an
  :class:`Unknown`. Nothing returns ``None`` for a cell it could not read:
  where the game would read something the model cannot -- a chunk not
  generated, a signal that reads a block entity -- the answer is an
  :class:`Unknown` saying why, which refuses to be a number. Each function
  reads cells where, and in the order, the ported method reads them, so an
  :class:`Unknown` stands only where the game would have read something,
  and a known answer that dominates it (a known 15 in a maximum, a known
  signal in "is anything powering it") is given as known.
* States are read through the view, which reads them as the game loads
  them (:func:`~heaton_voxel.craft._plan.loads_as`): complete, a retired
  name the block it became, an id the game lacks air. The game's identity
  tests (``is(Blocks.REDSTONE_WIRE)``, ``is(Blocks.REDSTONE_BLOCK)``) are
  made by exact id, as the game makes them.
* A view is a :class:`~heaton_voxel.craft._plan.PlanView`: the signal
  functions read its ``state``, ``why`` and ``experimental``,
  :func:`rest_state` its ``cells`` where none are given, and
  :func:`settle` lays cells over it with ``with_cells``. Every public
  function refuses a view whose world runs the experimental redstone
  (:class:`~heaton_voxel.craft.errors.Refused`): its dust follows another
  evaluator, which nothing here ports.
* Nothing writes, schedules or ticks; every sweep over cells runs in
  sorted cell order, so an answer never depends on the order of a set.
* A report says what it read and what it did not judge, and ends saying
  that nothing here has run it (D7): only a verdict of the game's says a
  machine ran.

Not promised: tick timing and pulse widths; the order updates spread in
(the default evaluator walks a ``HashSet``); torch burnout; inputs an
entity drives; random ticks; block events; the experimental evaluator;
anything in a chunk not read; any family but the five, which a later
phase names rather than judges quietly.
"""

from __future__ import annotations

import itertools
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from ..blocks import AIR_BLOCKS, BlockState
from ..nbt import NBTError
from ._plan import _cell, loads_as
from .block_facts import (
    FACES,
    SIGNAL_MAX,
    WIRE_SIDES,
    WORLD,
    Facts,
    Mechanics,
    classes_of,
    facts,
    family_of,
    footing,
    mechanics,
)
from .block_registry import properties_of
from .errors import Refused

if TYPE_CHECKING:  # pragma: no cover
    from ._plan import PlanView

__all__ = [
    "Unknown",
    "known",
    "SIDES",
    "STEP",
    "OPPOSITE",
    "HORIZONTAL",
    "CLOCKWISE",
    "FAMILIES",
    "WIRE",
    "emission",
    "strong",
    "signal",
    "strong_into",
    "power_into",
    "powered",
    "control_input",
    "wire_side",
    "wire_sides",
    "incoming_wire",
    "wire_target",
    "settle_wires",
    "alternate",
    "locked",
    "diode_input",
    "prioritized",
    "torch_fed",
    "survives",
    "Update",
    "Unjudged",
    "next_update",
    "RestFault",
    "RestReport",
    "rest_state",
    "considered",
    "power_level",
    "output_sides",
    "Settled",
    "settle",
    "rest_states",
    "Driver",
    "Trial",
    "Reach",
    "Finding",
    "ReachReport",
    "worked",
    "reach",
    "unreached",
]


# --------------------------------------------------------------------------
# The compass and the families
# --------------------------------------------------------------------------

#: The six sides of a cell, in the game's ``Direction.values()`` order:
#: :data:`~heaton_voxel.craft.block_facts.FACES` itself.
SIDES: tuple[str, ...] = FACES

#: The unit step to the neighbor on each side: north is ``-z``, east ``+x``.
STEP = MappingProxyType({
    "down": (0, -1, 0), "up": (0, 1, 0),
    "north": (0, 0, -1), "south": (0, 0, 1),
    "west": (-1, 0, 0), "east": (1, 0, 0),
})

#: Each side's opposite (``Direction.getOpposite``).
OPPOSITE = MappingProxyType({
    "down": "up", "up": "down",
    "north": "south", "south": "north",
    "west": "east", "east": "west",
})

#: The four sides a dust has, in ``WIRE_SIDES``' order without its climb.
HORIZONTAL: tuple[str, ...] = tuple(side for side in WIRE_SIDES if side is not None)

#: The next horizontal side clockwise seen from above
#: (``Direction.getClockWise``): north, east, south, west, and round.
CLOCKWISE = MappingProxyType({
    "north": "east", "south": "west", "west": "north", "east": "south",
})

#: The five families, by their block's own class (``classes_of(name)[0]``):
#: in 26.3 each class makes exactly one block -- ``redstone_wire``,
#: ``repeater``, ``redstone_torch``, ``redstone_wall_torch``,
#: ``redstone_lamp`` and ``lever`` -- and no block but these six has one
#: among its classes (the wall torch's own class extends the torch's).
FAMILIES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "wall torch",
    "RedstoneLampBlock": "lamp",
    "LeverBlock": "lever",
})

#: Dust, by the id the game's identity test names (``Blocks.REDSTONE_WIRE``).
WIRE = "minecraft:redstone_wire"

#: The block a diode's side input reads as 15 whatever faces it
#: (``getControlInputSignal``'s ``Blocks.REDSTONE_BLOCK``).
_REDSTONE_BLOCK = "minecraft:redstone_block"

#: For each side a receiver stands on, where the game's direction
#: (``OPPOSITE[toward]``) sits in a signal record.
_ASKED = MappingProxyType({side: FACES.index(OPPOSITE[side]) for side in SIDES})
#: Each side with its step and its opposite, in ``SIDES`` order.
_AROUND = tuple((side, STEP[side], OPPOSITE[side]) for side in SIDES)
#: Where ``Mechanics.connects`` answers for dust on a side, and for dust a
#: step up or down (the climb check, ``shouldConnectTo(getter, pos)``).
_JOINS = MappingProxyType({side: WIRE_SIDES.index(side) for side in HORIZONTAL})
_CLIMB = WIRE_SIDES.index(None)


# --------------------------------------------------------------------------
# A value the model cannot give
# --------------------------------------------------------------------------


class Unknown:
    """A value the model cannot give: never a number, never read as 0.

    Where the game would read something the model cannot -- a cell in a
    chunk nobody generated, a comparator's block entity -- the answer is
    one of these, saying why. It knows only the bounds the value lies
    within, ``low`` and ``high`` (``0 <= low < high <= 15``; a yes or no
    is ``0..1``, and a point would be a known value, so the two are never
    equal), the reasons in plain words, and the cells it came from.

    It refuses to be read as a number: ``bool()``, ``int()``, ``float()``,
    an index, ``<``, ``<=``, ``>``, ``>=``, ``+`` and ``-`` raise
    ``TypeError`` -- ask :func:`known` first. Two are equal when all four
    fields are, and an :class:`Unknown` never equals an ``int`` or a
    ``bool``. It is a value: it cannot be changed once made.
    """

    __slots__ = ("reasons", "cells", "low", "high")

    reasons: tuple[str, ...]
    cells: tuple[tuple[int, int, int], ...]
    low: int
    high: int

    def __init__(self, reason, *, cells=(), low: int = 0,
                 high: int = SIGNAL_MAX):
        """``reason`` is one reason or several; ``cells`` where the
        unknown came from. ``ValueError`` unless ``0 <= low < high <= 15``
        and at least one reason is given; a reason that is no text is a
        ``TypeError``, and a malformed cell an ``NBTError``."""
        reasons = (reason,) if isinstance(reason, str) else tuple(reason)
        for each in reasons:
            if not isinstance(each, str):
                raise TypeError(f"a reason is text, not {each!r}")
        reasons = tuple(sorted({each for each in reasons if each}))
        if not reasons:
            raise ValueError("an Unknown says why it is one: give a reason")
        if (type(low) is not int or type(high) is not int
                or not 0 <= low < high <= SIGNAL_MAX):
            raise ValueError(
                f"an Unknown lies between two bounds, 0 <= low < high <= "
                f"{SIGNAL_MAX}, not {low!r}..{high!r}: a point is a known "
                f"value")
        put = object.__setattr__
        put(self, "reasons", reasons)
        put(self, "cells", tuple(sorted({_cell(cell) for cell in cells})))
        put(self, "low", low)
        put(self, "high", high)

    @property
    def reason(self) -> str:
        """Every reason, joined by ``"; "``."""
        return "; ".join(self.reasons)

    def _refuse(self, *_):
        raise TypeError(f"an Unknown is not a number ({self.reason}): ask "
                        f"redstone.known() first")

    __bool__ = __int__ = __index__ = __float__ = _refuse
    __lt__ = __le__ = __gt__ = __ge__ = _refuse
    __add__ = __radd__ = __sub__ = __rsub__ = _refuse

    def __setattr__(self, name, value):
        raise AttributeError("an Unknown is a value: make another one")

    def __delattr__(self, name):
        raise AttributeError("an Unknown is a value: make another one")

    def __eq__(self, other) -> bool:
        if not isinstance(other, Unknown):
            return False
        return ((self.reasons, self.cells, self.low, self.high)
                == (other.reasons, other.cells, other.low, other.high))

    def __ne__(self, other) -> bool:
        return not self == other

    def __hash__(self) -> int:
        return hash((Unknown, self.reasons, self.cells, self.low, self.high))

    def __reduce__(self):
        return (_unknown, (self.reasons, self.cells, self.low, self.high))

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __repr__(self) -> str:
        more = len(self.reasons) - 1
        tail = f" (+{more} more)" if more else ""
        return f"Unknown({self.low}..{self.high}: {self.reasons[0]}{tail})"


def _unknown(reasons, cells, low, high) -> Unknown:
    """An :class:`Unknown` made again from its fields, for pickling."""
    return Unknown(reasons, cells=cells, low=low, high=high)


def known(value) -> bool:
    """Whether ``value`` is known: anything but an :class:`Unknown`."""
    return not isinstance(value, Unknown)


def _merged(unknowns, low: int, high: int) -> Unknown:
    """One :class:`Unknown` between ``low`` and ``high`` holding every
    reason and cell of ``unknowns``."""
    reasons: set[str] = set()
    cells: set = set()
    for each in unknowns:
        reasons.update(each.reasons)
        cells.update(each.cells)
    return Unknown(tuple(reasons), cells=tuple(cells), low=low, high=high)


def _top(*values):
    """The largest of ``values``, the game's ``Math.max``, unknowns kept.

    A known 15 is 15, whatever else is unknown. Otherwise the answer lies
    between the largest of the known values and the lows, and the largest
    of the known values and the highs; a point there is known, and an
    unknown that cannot reach the low bound adds nothing to the reasons.
    """
    best = 0
    unsure = None
    for value in values:
        if isinstance(value, Unknown):
            if unsure is None:
                unsure = [value]
            else:
                unsure.append(value)
        elif value > best:
            best = value
    if unsure is None or best >= SIGNAL_MAX:
        return best
    low = max(best, max(each.low for each in unsure))
    high = max(best, max(each.high for each in unsure))
    if low == high:
        return low
    return _merged([each for each in unsure if each.high > low], low, high)


def _minus_one(value):
    """``max(0, value - 1)``, the power one step of dust loses."""
    if not isinstance(value, Unknown):
        return value - 1 if value > 0 else 0
    low, high = max(0, value.low - 1), max(0, value.high - 1)
    if low == high:
        return low
    return Unknown(value.reasons, cells=value.cells, low=low, high=high)


def _positive(value):
    """Whether ``value > 0``: known where the bounds decide it."""
    if not isinstance(value, Unknown):
        return value > 0
    if value.low > 0:
        return True
    if value.high == 0:
        return False
    return Unknown(value.reasons, cells=value.cells, low=0, high=1)


def _any_positive(values):
    """Whether any of ``values`` is above 0: ``True`` as soon as one is
    known to be, else an unknown yes or no where one might be, else
    ``False``. Read lazily, so a generator stops at the first known yes,
    as the game's ``hasNeighborSignal`` stops reading there."""
    unsure = []
    for value in values:
        decided = _positive(value)
        if decided is True:
            return True
        if isinstance(decided, Unknown):
            unsure.append(decided)
    if unsure:
        return _merged(unsure, 0, 1)
    return False


def _not(value):
    """``not value`` for a yes or no; an unknown one stays as unknown."""
    if isinstance(value, Unknown):
        return value
    return not value


def _maybe(condition: Unknown, value):
    """``value`` where an undecided ``condition`` holds, else 0: what a
    read the game makes only on that condition can give."""
    if not isinstance(value, Unknown):
        if value == 0:
            return 0
        return Unknown(condition.reasons, cells=condition.cells, low=0,
                       high=value)
    return _merged((condition, value), 0, value.high)


# --------------------------------------------------------------------------
# The generated facts, read once a state
# --------------------------------------------------------------------------

_MECHANICS: dict[BlockState, Mechanics] = {}
_FACTS: dict[BlockState, Facts] = {}
_PROPERTIES: dict[BlockState, dict] = {}
_POWER: dict[BlockState, int] = {}
_DIODE: dict[str, bool] = {}


def _mechanics(state: BlockState) -> Mechanics:
    """How ``state`` takes part in a machine, from the generated table."""
    found = _MECHANICS.get(state)
    if found is None:
        found = _MECHANICS[state] = mechanics(state.name, state.properties)
    return found


def _facts(state: BlockState) -> Facts:
    """How ``state`` holds and conducts, from the generated table."""
    found = _FACTS.get(state)
    if found is None:
        found = _FACTS[state] = facts(state.name, state.properties)
    return found


def _properties(state: BlockState) -> dict:
    """``state``'s properties, kept: never to be changed by a reader."""
    found = _PROPERTIES.get(state)
    if found is None:
        found = _PROPERTIES[state] = state.properties
    return found


def _power(state: BlockState) -> int:
    """A dust's stored ``power``."""
    found = _POWER.get(state)
    if found is None:
        found = _POWER[state] = int(_properties(state).get("power", "0"))
    return found


def _dust_power(view, cell, state: BlockState):
    """The power the game reads of the block ``state`` at ``cell`` where it
    reads a dust's power by identity: ``RedstoneWireEvaluator
    .getWireSignal``, a diode's input, a comparator's side. The dust's
    power, and 0 for any other block; unknown for dust whose power a
    settle could not say."""
    if state.name != WIRE:
        return 0
    if view.__class__ is _Unsure:
        unsure = view.unsure.get(cell)
        if unsure is not None:
            return unsure
    return _power(state)


def _is_diode(state: BlockState) -> bool:
    """``DiodeBlock.isDiode``: the block is a ``DiodeBlock`` (a repeater or
    a comparator), by its classes."""
    found = _DIODE.get(state.name)
    if found is None:
        found = _DIODE[state.name] = "DiodeBlock" in classes_of(state.name)
    return found


def _is_dot(state: BlockState) -> bool:
    """``RedstoneWireBlock.isDot``: none of a dust's four sides joined."""
    props = _properties(state)
    return all(props.get(side, "none") == "none" for side in HORIZONTAL)


#: Every dust state the wire rule has built, by its sides and power.
_DUST: dict[tuple, BlockState] = {}


def _dust(north: str, south: str, west: str, east: str, power: str) -> BlockState:
    """The dust state with these sides and this power, complete, its
    properties in name order."""
    key = (north, south, west, east, power)
    found = _DUST.get(key)
    if found is None:
        found = _DUST[key] = BlockState(WIRE, {
            "east": east, "north": north, "power": power, "south": south,
            "west": west})
    return found


def _noun(name: str) -> str:
    """A block id as words, with its article: ``a trapped chest``."""
    words = (name.partition(":")[2] or name).replace("_", " ")
    return ("an " if words[:1] in ("a", "e", "i", "o", "u") else "a ") + words


# --------------------------------------------------------------------------
# What a call is given
# --------------------------------------------------------------------------

_EXPERIMENTAL = (
    "this world runs the experimental redstone (level.dat enables "
    "redstone_experiments): its dust settles by other rules, which this "
    "model does not follow, so nothing here was judged")


def _refuse_experimental(view) -> None:
    """Refuse a view of a world whose redstone this model does not port."""
    if view.experimental:
        raise Refused(_EXPERIMENTAL)


def _side(side) -> str:
    """``side`` if it is one of :data:`SIDES`, else a refusal naming it."""
    if isinstance(side, str) and side in STEP:
        return side
    raise NBTError(f"{side!r} is not a side: a side is one of "
                   f"{', '.join(SIDES)}")


def _horizontal(side) -> str:
    """``side`` if it is one of the four a dust has, else a refusal."""
    if isinstance(side, str) and side in _JOINS:
        return side
    raise NBTError(f"{side!r} is not a side a dust has: those are "
                   f"{', '.join(HORIZONTAL)}")


def _unread(view, cell, high: int = SIGNAL_MAX) -> Unknown:
    """What a cell the view could not read gives: anything up to ``high``,
    for the reason the view gives."""
    return Unknown(view.why(cell) or f"{cell} was not read", cells=(cell,),
                   high=high)


def _dust_at(view, cell):
    """The dust state at ``cell``, an :class:`Unknown` where it was not
    read, or a refusal naming what stands there instead."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if state.name != WIRE:
        raise NBTError(f"{cell} holds {state}, not redstone dust: the wire's "
                       f"rule is asked of dust alone")
    return state


# --------------------------------------------------------------------------
# Local power: SignalGetter's defaults
# --------------------------------------------------------------------------


def _world_signal(state: BlockState, cell) -> Unknown:
    """What a block whose signal reads the world gives: unknown, naming it
    (a comparator, a trapped chest, a jukebox, a test block in 26.3) and
    the phase that brings a rule for it (:func:`_phase_of`), the one a
    rest report names it with."""
    what = ("its block entity" if _mechanics(state).block_entity
            else "the world")
    return Unknown(f"{_noun(state.name)} reads {what} for its signal; no "
                   f"rule for it before phase {_phase_of(state)}", cells=(cell,))


def _emitted(view, cell, state: BlockState, toward: str, direct: bool,
             for_wire: bool):
    """What the block ``state`` at ``cell`` gives the cell on its
    ``toward`` side, weak or, ``direct``, strong (``getDirectSignal``): the
    generated record, but dust by the wire's own rule, and a record that
    read the world unknown. A cell whose play properties a settle could
    not say gives anything toward a side it could give toward."""
    if view.__class__ is _Unsure:
        unsure = view.unsure.get(cell)
        if unsure is not None:
            return _unsure_gives(view, cell, state, toward, direct, for_wire, unsure)
    if state.name == WIRE:
        return _dust_gives(view, cell, state, toward, for_wire)
    record = _mechanics(state)
    value = (record.strong if direct else record.weak)[_ASKED[toward]]
    if value == WORLD:
        return _world_signal(state, cell)
    return value


def _emit(view, cell, toward: str, direct: bool, for_wire: bool):
    """:func:`_emitted` for whatever stands at ``cell``."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    return _emitted(view, cell, state, toward, direct, for_wire)


def _signal(view, cell, toward: str, for_wire: bool):
    """``SignalGetter.getSignal`` (0-41): what the block gives, and for a
    conductor the larger of that and the strong power reaching it."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    given = _emitted(view, cell, state, toward, False, for_wire)
    if not _facts(state).conductor:
        return given
    if not isinstance(given, Unknown) and given >= SIGNAL_MAX:
        return given
    return _top(given, _strong_into(view, cell, for_wire))


def _strong_into(view, cell, for_wire: bool):
    """``SignalGetter.getDirectSignalTo`` (0-159): the strongest strong
    signal any of the six neighbors gives ``cell``, below, above, north,
    south, west, east, stopping at a known 15 as the game does."""
    x, y, z = cell
    best = 0
    unsure = None
    for _side_, (dx, dy, dz), back in _AROUND:
        value = _emit(view, (x + dx, y + dy, z + dz), back, True, for_wire)
        if isinstance(value, Unknown):
            unsure = [value] if unsure is None else unsure + [value]
        elif value >= SIGNAL_MAX:
            return value
        elif value > best:
            best = value
    return best if unsure is None else _top(best, *unsure)


def _power_into(view, cell, for_wire: bool):
    """``SignalGetter.getBestNeighborSignal`` (0-68): the strongest signal
    any of the six neighbors gives ``cell``, stopping at a known 15."""
    x, y, z = cell
    best = 0
    unsure = None
    for _side_, (dx, dy, dz), back in _AROUND:
        value = _signal(view, (x + dx, y + dy, z + dz), back, for_wire)
        if isinstance(value, Unknown):
            unsure = [value] if unsure is None else unsure + [value]
        elif value >= SIGNAL_MAX:
            return value
        elif value > best:
            best = value
    return best if unsure is None else _top(best, *unsure)


def _powered(view, cell):
    """``SignalGetter.hasNeighborSignal`` (0-111): whether any neighbor
    gives ``cell`` a signal, stopping at the first that is known to."""
    x, y, z = cell
    return _any_positive(_signal(view, (x + dx, y + dy, z + dz), back, False)
                         for _side_, (dx, dy, dz), back in _AROUND)


def _control_input(view, cell, toward: str, diodes_only: bool):
    """``SignalGetter.getControlInputSignal`` (0-92)."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if diodes_only:
        if _is_diode(state):
            return _emitted(view, cell, state, toward, True, False)
        return 0
    if state.name == _REDSTONE_BLOCK:
        return SIGNAL_MAX
    if state.name == WIRE:
        return _dust_power(view, cell, state)
    if _mechanics(state).source:
        return _emitted(view, cell, state, toward, True, False)
    return 0


def emission(view: PlanView, cell, toward: str, *, for_wire: bool = False):
    """The weak signal the block at ``cell`` gives the cell on its
    ``toward`` side, before any conducting: the game's
    ``BlockState.getSignal(level, cell, OPPOSITE[toward])``.

    Every block but dust gives its generated record
    (:func:`~heaton_voxel.craft.block_facts.mechanics`); one whose record
    read the world -- a comparator, a trapped chest, a jukebox, a test
    block -- is an :class:`Unknown` naming it. Dust gives its power to the
    block under it, nothing to the cell above, and sideways only where the
    wire's rule (:func:`wire_sides`) points it. ``for_wire=True`` asks as
    ``RedstoneWireBlock.getBlockSignal`` does, with the wire's
    ``shouldSignal`` down: every dust gives 0. An :class:`Unknown` where
    the cell, or what the answer reads, was not read.
    """
    _refuse_experimental(view)
    return _emit(view, _cell(cell), _side(toward), False, bool(for_wire))


def strong(view: PlanView, cell, toward: str, *, for_wire: bool = False):
    """The strong signal the block at ``cell`` gives the cell on its
    ``toward`` side -- what powers a conductor through, so that it powers
    its own neighbors: the game's ``BlockState.getDirectSignal``, which is
    ``SignalGetter.getDirectSignal``. Dust gives as strongly as weakly
    (``getDirectSignal`` is its ``getSignal`` with the guard up), and
    nothing with ``for_wire=True``."""
    _refuse_experimental(view)
    return _emit(view, _cell(cell), _side(toward), True, bool(for_wire))


def signal(view: PlanView, cell, toward: str, *, for_wire: bool = False):
    """What the cell on ``cell``'s ``toward`` side receives from it:
    ``SignalGetter.getSignal(cell, OPPOSITE[toward])``. The block's own
    :func:`emission`, and for a conductor the larger of that and
    :func:`strong_into` -- so a block a lever hangs on powers what stands
    beside it, and weak power never goes through a block."""
    _refuse_experimental(view)
    return _signal(view, _cell(cell), _side(toward), bool(for_wire))


def strong_into(view: PlanView, cell, *, for_wire: bool = False):
    """The strongest strong signal any of the six neighbors gives ``cell``:
    ``SignalGetter.getDirectSignalTo``, read below, above, north, south,
    west and east, stopping at 15. What a conductor hands on."""
    _refuse_experimental(view)
    return _strong_into(view, _cell(cell), bool(for_wire))


def power_into(view: PlanView, cell, *, for_wire: bool = False):
    """The strongest signal reaching ``cell`` from its six neighbors:
    ``SignalGetter.getBestNeighborSignal``. With ``for_wire=True`` it is
    ``RedstoneWireBlock.getBlockSignal(level, cell)``, the same question
    asked with every dust silenced, which is the power a dust takes from
    the blocks round it rather than from other dust."""
    _refuse_experimental(view)
    return _power_into(view, _cell(cell), bool(for_wire))


def powered(view: PlanView, cell):
    """Whether any neighbor gives ``cell`` a signal:
    ``SignalGetter.hasNeighborSignal``, what a lamp is lit by. ``True``,
    ``False``, or an :class:`Unknown` yes or no where a neighbor that might
    give one was not read and none is known to give one."""
    _refuse_experimental(view)
    return _powered(view, _cell(cell))


def control_input(view: PlanView, cell, toward: str, *, diodes_only: bool):
    """What a diode on ``cell``'s ``toward`` side takes from it as a side
    input: ``SignalGetter.getControlInputSignal(cell, OPPOSITE[toward],
    diodes_only)``. With ``diodes_only`` (a repeater's), a repeater's or a
    comparator's strong signal and nothing from any other block; without
    (a comparator's), 15 from a block of redstone, a dust's stored power,
    and a signal source's strong signal."""
    _refuse_experimental(view)
    return _control_input(view, _cell(cell), _side(toward), bool(diodes_only))


# --------------------------------------------------------------------------
# The wire: RedstoneWireBlock and its default evaluator
# --------------------------------------------------------------------------


def _connecting(view, cell, side: str, above_open: bool):
    """``RedstoneWireBlock.getConnectingSide(getter, pos, direction,
    aboveOpen)`` (0-134): ``"up"``, ``"side"`` or ``"none"``.

    Where the cell over the dust is open, dust climbs a block it can stand
    on, or a trapdoor, to dust on top of it -- ``"up"`` where the block's
    face toward the dust is whole, ``"side"`` where it is not. Otherwise
    it joins a block that takes it on that side, and dust a step down past
    a block that does not conduct. The cell over the side is read only
    where the side can be climbed, the cell under it only where the side
    neither joins nor conducts, as the game reads them."""
    x, y, z = cell
    dx, _dy, dz = STEP[side]
    beside_cell = (x + dx, y, z + dz)
    beside = view.state(beside_cell)
    if beside is None:
        return _unread(view, beside_cell)
    record = _mechanics(beside)
    if above_open and record.dust:
        over_cell = (x + dx, y + 1, z + dz)
        over = view.state(over_cell)
        if over is None:
            return _unread(view, over_cell)
        if _mechanics(over).connects[_CLIMB]:
            return "up" if _facts(beside).holds(OPPOSITE[side]) else "side"
    if record.connects[_JOINS[side]]:
        return "side"
    if not _facts(beside).conductor:
        under_cell = (x + dx, y - 1, z + dz)
        under = view.state(under_cell)
        if under is None:
            return _unread(view, under_cell)
        if _mechanics(under).connects[_CLIMB]:
            return "side"
    return "none"


def _side_of(view, cell, side: str, above, above_cell):
    """:func:`_connecting` with the cell over the dust as it was read:
    open unless it conducts. Where it was not read, the side is known only
    if both readings of it give one answer."""
    if above is not None:
        return _connecting(view, cell, side, not _facts(above).conductor)
    open_ = _connecting(view, cell, side, True)
    shut = _connecting(view, cell, side, False)
    if not isinstance(open_, Unknown) and open_ == shut:
        return open_
    return _merged([_unread(view, above_cell)]
                   + [each for each in (open_, shut) if isinstance(each, Unknown)],
                   0, SIGNAL_MAX)


def _fresh(view, cell):
    """``RedstoneWireBlock.getMissingConnections`` (0-120) over a dot: the
    four sides of the dust at ``cell`` worked out afresh, ``{side: "none" |
    "side" | "up"}``, reading the cell over the dust once for whether it is
    open; an :class:`Unknown` where a side cannot be said."""
    x, y, z = cell
    above_cell = (x, y + 1, z)
    above = view.state(above_cell)
    fresh = {side: _side_of(view, cell, side, above, above_cell)
             for side in HORIZONTAL}
    unsure = [each for each in fresh.values() if isinstance(each, Unknown)]
    if unsure:
        return _merged(unsure, 0, SIGNAL_MAX)
    return fresh


def _extended(fresh: dict, was_dot: bool, power: str) -> BlockState:
    """The rest of ``getConnectionState`` (0-241) over the sides ``fresh``
    worked out: a stored dot with nothing joining stays a dot; anything
    else with nothing joining is a cross; one join makes a line through
    the dust; two or more leave the joined sides alone. Read from the
    sides as they were found, before any is changed, as the game reads
    them."""
    north, south = fresh["north"] != "none", fresh["south"] != "none"
    west, east = fresh["west"] != "none", fresh["east"] != "none"
    if was_dot and not (north or south or west or east):
        return _dust("none", "none", "none", "none", power)
    sides = dict(fresh)
    no_north_south = not north and not south
    no_east_west = not east and not west
    if not west and no_north_south:
        sides["west"] = "side"
    if not east and no_north_south:
        sides["east"] = "side"
    if not north and no_east_west:
        sides["north"] = "side"
    if not south and no_east_west:
        sides["south"] = "side"
    return _dust(sides["north"], sides["south"], sides["west"], sides["east"],
                 power)


def _shaped(view, cell, stored: BlockState):
    """``RedstoneWireBlock.getConnectionState(getter, stored, pos)``
    (0-241), over ``getMissingConnections`` (0-120): the dust with every
    side worked out afresh and its power as stored.

    A stored dot with nothing joining stays a dot; anything else with
    nothing joining is a cross; one join makes a line through the dust;
    two or more leave the joined sides alone. An :class:`Unknown` where a
    side cannot be said."""
    fresh = _fresh(view, cell)
    if isinstance(fresh, Unknown):
        return fresh
    return _extended(fresh, _is_dot(stored), _properties(stored).get("power", "0"))


def _dust_gives(view, cell, stored: BlockState, toward: str, for_wire: bool):
    """What dust gives, weak or strong alike (``getSignal`` 0-80,
    ``getDirectSignal`` 0-17): nothing with the guard down or to the cell
    above, its power to the block under it, and sideways its power only
    toward a side its shape (:func:`_shaped`, which reads the world)
    points at -- so a stored dot with nothing joining gives nothing
    sideways."""
    if for_wire or toward == "up":
        return 0
    power = _power(stored)
    if power == 0:
        return 0
    if toward == "down":
        return power
    shape = _shaped(view, cell, stored)
    if isinstance(shape, Unknown):
        return Unknown(shape.reasons, cells=shape.cells, low=0, high=power)
    return power if _properties(shape)[toward] != "none" else 0


def _reads(view, cell):
    """What ``RedstoneWireEvaluator.getIncomingWireSignal`` (0-165) reads
    at the dust at ``cell``, in its order, as ``(at, extra)`` pairs: the
    dust power at ``at`` (``extra`` None); the dust power at ``at`` where
    the undecided ``extra`` holds; or, with ``at`` None, a value already
    worked out (a side nothing could be read at).

    For each side: the power of dust beside it; then past a conductor the
    dust on top of it, unless the cell over this dust conducts too (read
    for each side, as the game reads it); past anything else the dust a
    step down."""
    x, y, z = cell
    above_cell = (x, y + 1, z)
    found = []
    for side in HORIZONTAL:
        dx, _dy, dz = STEP[side]
        beside_cell = (x + dx, y, z + dz)
        beside = view.state(beside_cell)
        if beside is None:
            found.append((None, _unread(view, beside_cell)))
            continue
        found.append((beside_cell, None))
        if _facts(beside).conductor:
            above = view.state(above_cell)
            if above is None:
                found.append(((x + dx, y + 1, z + dz),
                              _unread(view, above_cell, high=1)))
            elif not _facts(above).conductor:
                found.append(((x + dx, y + 1, z + dz), None))
        else:
            found.append(((x + dx, y - 1, z + dz), None))
    return found


def _wire_power_at(view, cell):
    """The dust power at ``cell`` (``getWireSignal``), unknown where it was
    not read."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    return _dust_power(view, cell, state)


def _incoming(view, cell):
    """:func:`incoming_wire` with its arguments checked."""
    values = []
    for at, extra in _reads(view, cell):
        if at is None:
            values.append(extra)
        elif extra is None:
            values.append(_wire_power_at(view, at))
        else:
            values.append(_maybe(extra, _wire_power_at(view, at)))
    return _minus_one(_top(*values))


def _target(view, cell):
    """:func:`wire_target` with its arguments checked."""
    given = _power_into(view, cell, True)
    if not isinstance(given, Unknown) and given >= SIGNAL_MAX:
        return given
    return _top(given, _incoming(view, cell))


def wire_side(view: PlanView, cell, side: str):
    """Which way the dust at ``cell`` meets its ``side``: ``"none"``,
    ``"side"`` or ``"up"`` (climbing a block to dust on top of it), as
    ``RedstoneWireBlock.getConnectingSide(getter, cell, side)`` decides
    it, reading the cell over the dust for whether it is open. An
    :class:`Unknown` where what it reads was not read. ``NBTError`` for a
    cell that holds no dust, or a side a dust does not have."""
    _refuse_experimental(view)
    cell, side = _cell(cell), _horizontal(side)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    x, y, z = cell
    above_cell = (x, y + 1, z)
    return _side_of(view, cell, side, view.state(above_cell), above_cell)


def wire_sides(view: PlanView, cell):
    """The dust at ``cell`` with its four sides as an update from above
    would leave them, and its power as stored: the game's
    ``getConnectionState`` over the dust's stored state.

    It reads one thing of the dust itself, whether it is stored as a dot
    (all four sides ``none``). A stored dot with nothing joining stays a
    dot; anything else with nothing joining is a cross; one join makes a
    line through the dust; two or more leave the joined sides. Power
    plays no part. The state comes back complete, its properties in name
    order; an :class:`Unknown` where a side cannot be said. ``NBTError``
    for a cell that holds no dust."""
    _refuse_experimental(view)
    cell = _cell(cell)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    return _shaped(view, cell, stored)


def incoming_wire(view: PlanView, cell):
    """The power the dust at ``cell`` takes from other dust:
    ``RedstoneWireEvaluator.getIncomingWireSignal``, one less than the most
    any dust it reads holds, and never below 0. It reads dust beside it,
    dust on top of a conductor beside it unless the cell over it conducts
    too, and dust a step down past anything else -- so dust climbs onto
    glass and takes nothing back down off it. Its sides play no part.
    ``NBTError`` for a cell that holds no dust."""
    _refuse_experimental(view)
    cell = _cell(cell)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    return _incoming(view, cell)


def wire_target(view: PlanView, cell):
    """The power the dust at ``cell`` comes to at its next neighbor update:
    ``DefaultRedstoneWireEvaluator.calculateTargetStrength``, 15 where the
    blocks round it give 15 (``getBlockSignal``), else the larger of what
    they give and :func:`incoming_wire`. ``NBTError`` for a cell that holds
    no dust."""
    _refuse_experimental(view)
    cell = _cell(cell)
    stored = _dust_at(view, cell)
    if isinstance(stored, Unknown):
        return stored
    return _target(view, cell)


def _spread(start: dict, feeds: dict) -> dict:
    """Dust power from ``start`` until nothing rises: each dust at ``p``
    offers ``p - 1`` to every dust ``feeds`` says reads it, highest first,
    so every cell is handed on once, at the power it ends at."""
    power = dict(start)
    waiting: list[set] = [set() for _ in range(SIGNAL_MAX + 1)]
    for cell, value in power.items():
        waiting[value].add(cell)
    for value in range(SIGNAL_MAX, 0, -1):
        for cell in sorted(waiting[value]):
            if power[cell] != value:
                continue
            for reader in feeds.get(cell, ()):
                if power[reader] < value - 1:
                    power[reader] = value - 1
                    waiting[value - 1].add(reader)
    return power


def _low(value) -> int:
    return value.low if isinstance(value, Unknown) else value


def _high(value) -> int:
    return value.high if isinstance(value, Unknown) else value


def settle_wires(view: PlanView, cells) -> dict:
    """The power every dust among ``cells`` comes to, every other cell held
    as the view holds it: ``{cell: int or Unknown}`` for each dust cell, in
    sorted cell order.

    It is the one fixed point of the game's rule, ``power(w) = max(B(w),
    most power among the dust w reads - 1)`` with ``B(w)`` the power the
    blocks round ``w`` give it (``getBlockSignal``, every dust silenced):
    two fixed points cannot differ, since where the first is highest above
    the second it is above ``B`` and so one below a dust it reads that is
    higher still. The game's evaluator stops when every dust is at its
    target (:func:`wire_target`), so it comes here whatever order it
    updates in. Dust not among ``cells`` keeps its stored power and is
    read at it.

    Where something it reads was not read, the dust it reaches is worked
    out twice, every unknown at its low and then at its high; where the
    two agree the power is known, and elsewhere it is an
    :class:`Unknown` between them, naming what it reaches back to. A cell
    of ``cells`` that could not be read is an :class:`Unknown` saying why;
    one that holds anything but dust is left out.
    """
    _refuse_experimental(view)
    asked = sorted({_cell(cell) for cell in cells})
    region: dict = {}
    answers: dict = {}
    for cell in asked:
        state = view.state(cell)
        if state is None:
            answers[cell] = _unread(view, cell)
        elif state.name == WIRE:
            region[cell] = state

    # What each dust takes from outside the region, at its low and its
    # high; whom it reads inside the region, surely or maybe; and the
    # unknowns that decided any of it, by the dust they fall on.
    low_start: dict = {}
    high_start: dict = {}
    sure_feeds: dict = {}
    every_feed: dict = {}
    unknowns: dict = {}
    for cell in region:
        given = _power_into(view, cell, True)
        found = [given] if isinstance(given, Unknown) else []
        low, high = _low(given), _high(given)
        for at, extra in _reads(view, cell):
            if at is not None and at in region:
                every_feed.setdefault(at, []).append(cell)
                if extra is None:
                    sure_feeds.setdefault(at, []).append(cell)
                else:
                    found.append(extra)
                continue
            if at is None:
                value = extra
            elif extra is None:
                value = _wire_power_at(view, at)
            else:
                value = _maybe(extra, _wire_power_at(view, at))
            if isinstance(value, Unknown):
                found.append(value)
            low = max(low, _low(value) - 1)
            high = max(high, _high(value) - 1)
        low_start[cell], high_start[cell] = low, high
        if found:
            unknowns[cell] = found

    lows = _spread(low_start, sure_feeds)
    highs = _spread(high_start, every_feed)
    undecided = [cell for cell in region if lows[cell] != highs[cell]]
    reached: dict = {}
    if undecided:
        # The unknowns each undecided dust reaches back to: every dust an
        # unknown falls on, and every dust that reads one of those, on.
        for origin in sorted(unknowns):
            seen = {origin}
            queue = [origin]
            while queue:
                current = queue.pop()
                reached.setdefault(current, []).extend(unknowns[origin])
                for reader in every_feed.get(current, ()):
                    if reader not in seen:
                        seen.add(reader)
                        queue.append(reader)
    for cell in region:
        if lows[cell] == highs[cell]:
            answers[cell] = lows[cell]
        else:
            answers[cell] = _merged(reached[cell], lows[cell], highs[cell])
    return {cell: answers[cell] for cell in asked if cell in answers}


# --------------------------------------------------------------------------
# The other families' inputs
# --------------------------------------------------------------------------

#: The axis each side lies on, for a repeater's shape update.
_AXIS = MappingProxyType({"down": "y", "up": "y", "north": "z", "south": "z",
                          "west": "x", "east": "x"})

#: Each family's word for itself in a message, by its block's id.
_NOUNS = MappingProxyType({WIRE: "dust"})

_FAMILY: dict[str, str | None] = {}
_FOOTING: dict[BlockState, object] = {}


def _family(state: BlockState) -> str | None:
    """The family of ``state``'s block, by its own class: one of
    :data:`FAMILIES`' words, or None."""
    name = state.name
    if name not in _FAMILY:
        chain = classes_of(name)
        _FAMILY[name] = FAMILIES.get(chain[0]) if chain else None
    return _FAMILY[name]


def _footing_of(state: BlockState):
    """The generated footing of ``state`` (``block_facts.footing``)."""
    found = _FOOTING.get(state)
    if found is None:
        found = _FOOTING[state] = footing(state.name, _properties(state))
    return found


def _named_block(state: BlockState) -> str:
    """A block in a message, with its article: ``dust``, ``a repeater``."""
    return _NOUNS.get(state.name) or _noun(state.name)


def _text(value: bool) -> str:
    """A yes or no as a block property spells it."""
    return "true" if value else "false"


def _at(cell, side: str):
    """The cell on ``cell``'s ``side``."""
    dx, dy, dz = STEP[side]
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz)


def _holds(neighbor: BlockState, side: str, kind: str) -> bool:
    """Whether ``neighbor``, on a block's ``side``, holds it up by
    ``kind``, asked of the face it shows the block: the four kinds the
    five families' footings name. ``dust`` is what dust stands on, a
    sturdy top or a hopper (``Mechanics.dust`` bit 1); ``rigid`` a rigid
    top; ``center`` a face sturdy at its middle (``SupportType.CENTER``);
    ``full`` a face sturdy all over (``SupportType.FULL``). Any other kind,
    or a top asked of another face, is refused by name."""
    face = OPPOSITE[side]
    if kind in ("dust", "rigid") and face != "up":
        raise NBTError(f"a {kind} footing is asked of the top of the block "
                       f"under it, not of its {face} face")
    if kind == "dust":
        return bool(_mechanics(neighbor).dust & 1)
    if kind == "rigid":
        return _mechanics(neighbor).rigid
    if kind == "center":
        return _facts(neighbor).holds(face, center=True)
    if kind == "full":
        return _facts(neighbor).holds(face)
    raise NBTError(f"no footing rule read here for {kind!r}: the five families "
                   f"stand by dust, rigid, center and full alone")


def _rule_of(cell, state: BlockState) -> tuple:
    """``state``'s footing as ``((side, kind), ...)``; refused where no
    rule here reads it."""
    rule = _footing_of(state)
    if isinstance(rule, str):
        raise NBTError(f"{cell} holds {state}, whose footing no rule here "
                       f"reads: {rule}")
    return rule


def _survives(view, cell, state: BlockState):
    """``BlockState.canSurvive``, by the generated footing: ``True`` where
    it stands anywhere or a side it names holds it, ``False`` where none
    does, and an :class:`Unknown` yes or no where a side that might hold
    it was not read and none known does."""
    rule = _rule_of(cell, state)
    if not rule:
        return True
    unsure = []
    for side, kind in rule:
        at = _at(cell, side)
        neighbor = view.state(at)
        if neighbor is None:
            unsure.append(_unread(view, at, high=1))
        elif _holds(neighbor, side, kind):
            return True
    if unsure:
        return _merged(unsure, 0, 1)
    return False


def _support(cell, state: BlockState):
    """The sides whose shape update asks whether ``state`` survives: those
    its footing names."""
    return tuple(side for side, _kind in _rule_of(cell, state))


def _alternate(view, cell, state: BlockState):
    """``DiodeBlock.getAlternateSignal`` (0-67), a repeater's: the stronger
    of what the two diodes beside it give it, clockwise from its facing
    first (``sideInputDiodesOnly`` is true)."""
    facing = _properties(state)["facing"]
    clockwise = CLOCKWISE[facing]
    return _top(*(_control_input(view, _at(cell, side), OPPOSITE[side], True)
                  for side in (clockwise, OPPOSITE[clockwise])))


def _diode_input(view, cell, state: BlockState):
    """``DiodeBlock.getInputSignal`` (0-82): the signal the block at the
    repeater's facing gives it, and below 15 the larger of that and the
    power of dust standing there."""
    facing = _properties(state)["facing"]
    at = _at(cell, facing)
    given = _signal(view, at, OPPOSITE[facing], False)
    if not isinstance(given, Unknown) and given >= SIGNAL_MAX:
        return given
    there = view.state(at)
    if there is None:
        return _top(given, _unread(view, at))
    return _top(given, _dust_power(view, at, there))


def _prioritized(view, cell, state: BlockState):
    """``DiodeBlock.shouldPrioritize`` (0-55): whether the block in front of
    the repeater, on the side it gives out of, is a diode facing any other
    way than that side."""
    ahead = OPPOSITE[_properties(state)["facing"]]
    at = _at(cell, ahead)
    front = view.state(at)
    if front is None:
        return _unread(view, at, high=1)
    return _is_diode(front) and _properties(front).get("facing") != ahead


def _torch_fed(view, cell, state: BlockState):
    """``RedstoneTorchBlock.hasNeighborSignal`` (0-11), or the wall torch's
    override (0-27): whether the block it stands on, or hangs on, gives it
    a signal."""
    if _family(state) == "torch":
        return _positive(_signal(view, _at(cell, "down"), "up", False))
    facing = _properties(state)["facing"]
    return _positive(_signal(view, _at(cell, OPPOSITE[facing]), facing, False))


def _of_family(view, cell, families: tuple, what: str):
    """The state at ``cell`` if its family is among ``families``, an
    :class:`Unknown` where it was not read, or a refusal naming what
    stands there."""
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if _family(state) not in families:
        raise NBTError(f"{cell} holds {state}, not {what}: this rule is asked "
                       f"of {what} alone")
    return state


_REPEATER = ("repeater",)
_TORCHES = ("torch", "wall torch")
_FAMILY_WORDS = tuple(FAMILIES.values())


def alternate(view: PlanView, cell):
    """The side input of the repeater at ``cell``: the stronger of the
    strong signals the diodes on its two sides give it, as
    ``DiodeBlock.getAlternateSignal`` reads it (a repeater takes a side
    input from a repeater or a comparator alone). ``NBTError`` for a cell
    that holds no repeater."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _REPEATER, "a repeater")
    if isinstance(state, Unknown):
        return state
    return _alternate(view, cell, state)


def locked(view: PlanView, cell):
    """Whether the repeater at ``cell`` is locked, as the game works it out
    from the world (``RepeaterBlock.isLocked``: a side input above 0),
    whatever its stored ``locked`` says. ``NBTError`` for a cell that holds
    no repeater."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _REPEATER, "a repeater")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _positive(_alternate(view, cell, state))


def diode_input(view: PlanView, cell):
    """The input of the repeater at ``cell``, from the block at its
    ``facing`` (a repeater's facing is its input side):
    ``DiodeBlock.getInputSignal``. ``NBTError`` for a cell that holds no
    repeater."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _REPEATER, "a repeater")
    if isinstance(state, Unknown):
        return state
    return _diode_input(view, cell, state)


def prioritized(view: PlanView, cell):
    """Whether the repeater at ``cell`` schedules its tick ahead of the
    others (``DiodeBlock.shouldPrioritize``): the block it gives into is a
    diode that does not face back at it. ``NBTError`` for a cell that holds
    no repeater."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _REPEATER, "a repeater")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _prioritized(view, cell, state)


def torch_fed(view: PlanView, cell):
    """Whether the block the redstone torch at ``cell`` stands on, or hangs
    on, gives it a signal: ``RedstoneTorchBlock.hasNeighborSignal``, the
    wall torch's override for one on a wall. A torch that is fed goes
    dark. ``NBTError`` for a cell that holds no redstone torch."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _TORCHES, "a redstone torch")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _torch_fed(view, cell, state)


def survives(view: PlanView, cell):
    """Whether the block at ``cell`` stays where it stands
    (``BlockState.canSurvive``), by its generated footing
    (:func:`~heaton_voxel.craft.block_facts.footing`): dust on a sturdy top
    or a hopper, a repeater on a rigid top, a torch on a top sturdy at its
    middle, a wall torch or a lever on a whole sturdy face, a lamp
    anywhere. ``NBTError`` for a block that is none of the five
    families."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = _of_family(view, cell, _FAMILY_WORDS,
                       "dust, a repeater, a redstone torch, a lamp or a lever")
    if isinstance(state, Unknown):
        return Unknown(state.reasons, cells=state.cells, high=1)
    return _survives(view, cell, state)


# --------------------------------------------------------------------------
# One update, and rest state
# --------------------------------------------------------------------------


class Update(NamedTuple):
    """What one round of updates does to a cell of the five families: the
    game's answer to a shape update from each of its six sides
    (``BlockState.updateShape``, the neighbor on that side as it stands)
    and to one neighbor update (``BlockState.handleNeighborChanged``, from
    a block that is not dust).

    ``shape`` holds ``(side, result)`` for each side, in :data:`SIDES`
    order, whose shape update changes the cell, ``result`` None where it
    leaves air (the block breaks); a side that changes nothing is left
    out. ``neighbor`` is ``()`` where the neighbor update does nothing,
    ``("set", state)``, ``("tick", delay, priority)`` -- the game's
    ``TickPriority`` name -- or ``("remove",)``. ``after`` is the cell once
    every change is made and a tick scheduled has run as the family's
    ``tick`` would run it, the world round it standing as it is; None
    where it breaks."""

    cell: tuple
    stored: BlockState
    shape: tuple
    neighbor: tuple
    after: BlockState | None

    @property
    def at_rest(self) -> bool:
        """Whether nothing changes: no shape update changes the cell and
        the neighbor update does nothing."""
        return not self.shape and not self.neighbor


class Unjudged(NamedTuple):
    """A cell no rule here judged, and why: ``block`` is its state, or None
    where it could not be read."""

    cell: tuple
    block: BlockState | None
    reason: str

    def __str__(self) -> str:
        if self.block is None:
            return f"{self.cell}: not judged: {self.reason}"
        return f"{self.cell} {self.block}: not judged: {self.reason}"


class RestFault(NamedTuple):
    """A cell the game would change with no stimulus: what it is
    (``block``, as stored), whether it ``breaks`` or is ``stale``, the
    ``props`` an update would change (sorted; none for a break), the
    state it comes to (``derived``, None where it breaks), the update
    that changes it first (``by``: ``"shape:<side>"`` for the first side
    in :data:`SIDES` order whose shape update changes it, else
    ``"neighbor"``), the delay of the tick that neighbor update schedules
    (0 where it changes the cell at once), and in words what would
    happen."""

    cell: tuple
    block: BlockState
    kind: str
    props: tuple
    derived: BlockState | None
    by: str
    delay: int
    reason: str

    def __str__(self) -> str:
        return f"{self.cell} {self.block}: {self.reason}"


def _next_dust(view, cell, state: BlockState):
    """:func:`next_update` for dust (``RedstoneWireBlock.updateShape``
    0-169 and ``neighborChanged`` 0-57), or an :class:`Unknown`."""
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    fresh = _fresh(view, cell)
    if isinstance(fresh, Unknown):
        return fresh
    props = _properties(state)
    power = props["power"]
    shaped = _extended(fresh, _is_dot(state), power)
    shape = []
    if not held:
        shape.append(("down", None))
    if shaped != state:
        shape.append(("up", shaped))
    cross = all(props[side] != "none" for side in HORIZONTAL)
    for side in HORIZONTAL:
        joined = fresh[side]
        if (joined != "none") == (props[side] != "none") and not cross:
            result = (state if props[side] == joined
                      else state.with_properties(**{side: joined}))
        else:
            # The game reconnects a cross with this side set, which is
            # never a dot.
            result = _extended(fresh, False, power)
        if result != state:
            shape.append((side, result))
    if not held:
        return Update(cell, state, tuple(shape), ("remove",), None)
    target = _target(view, cell)
    if isinstance(target, Unknown):
        return target
    level = str(target)
    neighbor = () if level == power else ("set", state.with_properties(power=level))
    after = shaped if level == power else shaped.with_properties(power=level)
    return Update(cell, state, tuple(shape), neighbor, after)


def _next_repeater(view, cell, state: BlockState):
    """:func:`next_update` for a repeater (``RepeaterBlock.updateShape``
    0-96, ``DiodeBlock.neighborChanged`` 0-107 and ``checkTickOnNeighbor``
    0-102), or an :class:`Unknown`."""
    props = _properties(state)
    facing = props["facing"]
    was_locked = props["locked"] == "true"
    was_powered = props["powered"] == "true"
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    lock = _positive(_alternate(view, cell, state))
    if isinstance(lock, Unknown):
        return lock
    relocked = state if lock == was_locked else state.with_properties(locked=_text(lock))
    shape = []
    for side in SIDES:
        if side == "down" and not held:
            shape.append(("down", None))
        elif side in ("down", "up") or _AXIS[side] != _AXIS[facing]:
            if relocked != state:
                shape.append((side, relocked))
    if not held:
        return Update(cell, state, tuple(shape), ("remove",), None)
    if lock:
        return Update(cell, state, tuple(shape), (), relocked)
    on = _positive(_diode_input(view, cell, state))
    if isinstance(on, Unknown):
        return on
    if on == was_powered:
        return Update(cell, state, tuple(shape), (), relocked)
    first = _prioritized(view, cell, state)
    if isinstance(first, Unknown):
        return first
    priority = ("EXTREMELY_HIGH" if first else "VERY_HIGH" if was_powered
                else "HIGH")
    return Update(cell, state, tuple(shape),
                  ("tick", 2 * int(props["delay"]), priority),
                  relocked.with_properties(powered=_text(on)))


def _next_torch(view, cell, state: BlockState):
    """:func:`next_update` for a redstone torch, standing or on a wall
    (``BaseTorchBlock.updateShape`` 0-43, ``RedstoneWallTorchBlock
    .updateShape`` 0-33, ``RedstoneTorchBlock.neighborChanged`` 0-44, which
    asks no footing), or an :class:`Unknown`."""
    lit = _properties(state)["lit"] == "true"
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    shape = () if held else tuple((side, None) for side in _support(cell, state))
    fed = _torch_fed(view, cell, state)
    if isinstance(fed, Unknown):
        return fed
    neighbor = ("tick", 2, "NORMAL") if lit == fed else ()
    if not held:
        return Update(cell, state, shape, neighbor, None)
    after = state if lit != fed else state.with_properties(lit=_text(not fed))
    return Update(cell, state, shape, neighbor, after)


def _next_lamp(view, cell, state: BlockState):
    """:func:`next_update` for a redstone lamp (no shape rule of its own;
    ``RedstoneLampBlock.neighborChanged`` 0-65), or an :class:`Unknown`."""
    lit = _properties(state)["lit"] == "true"
    power = _powered(view, cell)
    if isinstance(power, Unknown):
        return power
    if lit == power:
        return Update(cell, state, (), (), state)
    if lit:
        return Update(cell, state, (), ("tick", 4, "NORMAL"),
                      state.with_properties(lit="false"))
    lighter = state.with_properties(lit="true")
    return Update(cell, state, (), ("set", lighter), lighter)


def _next_lever(view, cell, state: BlockState):
    """:func:`next_update` for a lever (``FaceAttachedHorizontalDirectional
    Block.updateShape``; no neighbor rule), or an :class:`Unknown`."""
    held = _survives(view, cell, state)
    if isinstance(held, Unknown):
        return held
    if held:
        return Update(cell, state, (), (), state)
    return Update(cell, state, tuple((side, None) for side in _support(cell, state)),
                  (), None)


_NEXT = {"dust": _next_dust, "repeater": _next_repeater, "torch": _next_torch,
         "wall torch": _next_torch, "lamp": _next_lamp, "lever": _next_lever}


def _next(view, cell, state: BlockState):
    """:func:`next_update` for a cell of the five families: an
    :class:`Update`, or the :class:`Unknown` an answer it needed is."""
    return _NEXT[_family(state)](view, cell, state)


#: The phase that brings each block's rules, by a class of its block, as
#: the plan's phase rows bring them: the comparator, the hopper, the
#: dispenser and the dropper (a ``DispenserBlock``) in phase 2's contents
#: (the comparator's rest rule comes with ``analog.py``, and with it what
#: its block entity gives), the piston and the sticky piston
#: (``PistonBaseBlock``) in phase 3's motion, and every other block in
#: phase 4, which completes the model. Every message that names a phase
#: takes it from here (:func:`_phase_of`), so no report names two phases
#: for one block.
_RULE_PHASES = (("ComparatorBlock", 2), ("HopperBlock", 2),
                ("DispenserBlock", 2), ("PistonBaseBlock", 3))


def _phase_of(state: BlockState) -> int:
    """The phase that brings the rules for ``state``'s block
    (:data:`_RULE_PHASES`): its rest rule, and for a block whose signal
    reads the world (:func:`_world_signal`), the rule for that signal."""
    chain = set(classes_of(state.name))
    return next((phase for name, phase in _RULE_PHASES if name in chain), 4)


def _no_rest_rule(state: BlockState) -> str:
    """Why a block outside the five families is not judged."""
    return f"no rest rule for {_named_block(state)} before phase {_phase_of(state)}"


def _no_rule(state: BlockState) -> str:
    """Why :func:`next_update` gives no answer for a block."""
    if _considered(state):
        return _no_rest_rule(state)
    return (f"no rule here says what an update does to {_named_block(state)}: "
            f"only to dust, a repeater, a redstone torch, a lamp or a lever")


def next_update(view: PlanView, cell):
    """What the game's next round of updates would do to the cell, with no
    stimulus: one shape update from each of its six sides and one neighbor
    update, as an :class:`Update`.

    Asked of the five families alone. Any other block, and a cell of the
    five whose answer reads something that could not be read -- a chunk
    nobody generated, a comparator's block entity -- is an
    :class:`Unjudged` saying why, as is a cell that could not be read."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        return Unjudged(cell, None, view.why(cell) or f"{cell} was not read")
    if _family(state) is None:
        return Unjudged(cell, state, _no_rule(state))
    found = _next(view, cell, state)
    if isinstance(found, Unknown):
        return Unjudged(cell, state, found.reason)
    return found


#: How a footing's kind holds a block up, in a fault's words.
_FOOTING_WORDS = MappingProxyType({
    "dust": "a sturdy top or a hopper",
    "rigid": "a rigid top",
    "center": "a top sturdy at its middle",
    "full": "a whole sturdy face toward it",
})


def _listed(words) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return ", ".join(words[:-1]) + " and " + words[-1]


def _sides_words(state: BlockState) -> str:
    """A dust's sides in words: a dot, a cross, or the sides it joins."""
    props = _properties(state)
    joined = [side for side in HORIZONTAL if props[side] != "none"]
    if not joined:
        return "a dot"
    if len(joined) == 4 and all(props[side] == "side" for side in joined):
        return "a cross"
    climbs = [side for side in joined if props[side] == "up"]
    words = "joined " + _listed(joined)
    if climbs:
        words += f", climbing {_listed(climbs)}"
    return words


def _level_words(value) -> str:
    """A signal in a message: a number, or the range an unknown lies in."""
    if isinstance(value, Unknown):
        return f"{value.low} to {value.high}"
    return str(value)


def _because(view, update: Update, changed: tuple) -> str:
    """What ``update`` would do, in the words of the family's rule."""
    stored, after = update.stored, update.after
    if after is None:
        side = next(side for side, result in update.shape if result is None)
        kind = dict(_rule_of(update.cell, stored))[side]
        return (f"would break at a shape update from {side}: "
                f"{_named_block(stored)} needs {_FOOTING_WORDS[kind]} there")

    def first(prop: str):
        was = _properties(stored)[prop]
        return next((side for side, result in update.shape
                     if result is not None and _properties(result)[prop] != was),
                    None)

    now = _properties(after)
    family = _family(stored)
    parts = []
    if family == "dust":
        reshaped = [side for side in HORIZONTAL if side in changed]
        if reshaped:
            by = next(side for side, _result in update.shape)
            parts.append(f"would reshape to {_sides_words(after)} at a shape "
                         f"update from {by}")
        if "power" in changed:
            parts.append(f"would become power {now['power']} at its next "
                         f"neighbor update (it is {_properties(stored)['power']})")
    elif family == "repeater":
        if "locked" in changed:
            lock = now["locked"] == "true"
            parts.append(f"would {'lock' if lock else 'unlock'} at a shape update "
                         f"from {first('locked')}: "
                         f"{'a powered' if lock else 'no powered'} diode beside it")
        if "powered" in changed:
            on = now["powered"] == "true"
            given = _diode_input(view, update.cell, stored)
            parts.append(f"would {'turn on' if on else 'turn off'} "
                         f"{update.neighbor[1]} ticks after its next neighbor "
                         f"update: its input is {_level_words(given)}")
    elif family in _TORCHES:
        lit = now["lit"] == "true"
        where = "stands on" if family == "torch" else "hangs on"
        parts.append(f"would {'light' if lit else 'go dark'} 2 ticks after its "
                     f"next neighbor update: the block it {where} is "
                     f"{'not powered' if lit else 'powered'}")
    elif family == "lamp":
        if now["lit"] == "true":
            parts.append("would light at its next neighbor update")
        else:
            parts.append("would go dark 4 ticks after its next neighbor update: "
                         "nothing powers it")
    return "; ".join(parts)


def _fault(view, update: Update) -> RestFault:
    """The :class:`RestFault` an update that is not at rest makes."""
    stored, after = update.stored, update.after
    by = f"shape:{update.shape[0][0]}" if update.shape else "neighbor"
    delay = (update.neighbor[1]
             if by == "neighbor" and update.neighbor[:1] == ("tick",) else 0)
    if after is None:
        return RestFault(update.cell, stored, "breaks", (), None, by, delay,
                         _because(view, update, ()))
    was, now = _properties(stored), _properties(after)
    changed = tuple(sorted(key for key in set(was) | set(now)
                           if was.get(key) != now.get(key)))
    return RestFault(update.cell, stored, "stale", changed, after, by, delay,
                     _because(view, update, changed))


#: Every block that takes part in a machine by its state, by its state.
_CONSIDERED: dict[BlockState, bool] = {}


def _considered(state: BlockState) -> bool:
    """:func:`considered` for a state already as the game loads it."""
    found = _CONSIDERED.get(state)
    if found is None:
        record = _mechanics(state)
        found = _CONSIDERED[state] = bool(
            record.source or record.analog or family_of(state.name) is not None)
    return found


def considered(state) -> bool:
    """Whether a rest report must name the block ``state``, judged or not:
    a signal source (``Mechanics.source``), a block that reads a signal
    (``family_of`` is not None), or one a comparator reads
    (``Mechanics.analog``). Stone, glass and air are none of them.
    ``state`` is read as the game loads it."""
    return _considered(loads_as(state))


def _cells_of(cells) -> tuple:
    """``cells`` as a sorted tuple of distinct cells, each refused by name
    where it is not one."""
    if isinstance(cells, (str, bytes)):
        raise NBTError(f"{cells!r} is not a collection of cells")
    try:
        each = list(cells)
    except TypeError:
        raise NBTError(f"{cells!r} is not a collection of cells") from None
    return tuple(sorted({_cell(cell) for cell in each}))


#: The order a rest report counts the families in, and its words for each.
_COUNTED = (("dust", "dust", "dust"), ("repeater", "repeater", "repeaters"),
            ("torch", "torch", "torches"), ("lamp", "lamp", "lamps"),
            ("lever", "lever", "levers"))

#: What every static report ends with (D7): it says what it read, never
#: that anything ran.
_D7 = "This says it sits as written. Nothing here has run it."


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _section(title: str, lines) -> list:
    """A report's section: ``N title:`` and its lines, or ``0 title``."""
    lines = list(lines)
    if not lines:
        return [f"0 {title}"]
    return [f"{len(lines)} {title}:"] + [f"  {line}" for line in lines]


class RestReport:
    """What :func:`rest_state` found: ``read`` (the cells it read),
    ``judged`` (the cells of the five families whose rule ran),
    ``faults`` (a :class:`RestFault` for each judged cell the game would
    change with no stimulus), ``intended`` (the same, on cells the caller
    declared not at rest) and ``unjudged`` (an :class:`Unjudged` for each
    cell no rule here judged: a signal source, a reader or an analog block
    outside the five families, a cell of the five whose answer reads
    something that could not be read, and a cell that could not be read).
    Every list is sorted by cell. There is no yes or no on it: a caller
    reads ``faults`` and ``unjudged``, and :meth:`text` says both."""

    __slots__ = ("read", "judged", "faults", "intended", "unjudged", "_counts")

    def __init__(self, read: int, judged: int, faults: tuple, intended: tuple,
                 unjudged: tuple, counts: dict):
        self.read = read
        self.judged = judged
        self.faults = faults
        self.intended = intended
        self.unjudged = unjudged
        self._counts = counts

    def __eq__(self, other) -> bool:
        if not isinstance(other, RestReport):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name)
                   for name in self.__slots__)

    def __hash__(self) -> int:
        return hash((self.read, self.judged, self.faults, self.intended,
                     self.unjudged))

    def text(self) -> str:
        """The report as lines: what was read, what would change, what was
        declared not at rest, what was not judged, and the sentence every
        static report ends with."""
        counts = self._counts
        found = [_count(counts[family], one, many)
                 for family, one, many in _COUNTED if counts[family]]
        others = counts["others"]
        named = ", ".join(found) if found else (
            "no dust, repeater, redstone torch, lamp or lever")
        first = (f"read {_count(self.read, 'cell', 'cells')}: {named}; "
                 f"{_count(others, 'other', 'others')}")
        if counts["unread"]:
            first += f"; {counts['unread']} more could not be read"
        lines = [first]
        lines += _section("would change", self.faults)
        lines += _section("declared not at rest", self.intended)
        lines += _section("not judged", self.unjudged)
        lines.append(_D7)
        return "\n".join(lines)

    def __repr__(self) -> str:
        return (f"<RestReport {self.judged} judged, {len(self.faults)} would "
                f"change, {len(self.unjudged)} not judged>")


def rest_state(view: PlanView, cells=None, *, intended=()) -> RestReport:
    """Whether the cells sit at rest: every cell of ``cells`` (the view's
    plan where none are given) holding one of the five families is judged
    by :func:`next_update`, and is at rest where the next round of updates
    would change nothing (D6: no block changes without a stimulus). A
    fault on a cell of ``intended`` -- a cell the caller declares not at
    rest -- is listed under :attr:`RestReport.intended`, never dropped.

    A signal source, a reader or an analog block outside the five
    (:func:`considered`: a button, an observer, a comparator) is listed
    as not judged, with why, as is a cell of the five whose answer reads
    something that could not be read, and a cell that could not be read.
    Any other block -- stone, glass, air -- is counted as read and nothing
    else."""
    _refuse_experimental(view)
    asked = _cells_of(view.cells if cells is None else cells)
    declared = set(_cells_of(intended))
    counts = dict.fromkeys(("dust", "repeater", "torch", "lamp", "lever",
                            "others", "unread"), 0)
    judged = 0
    faults, held, unjudged = [], [], []
    for cell in asked:
        state = view.state(cell)
        if state is None:
            counts["unread"] += 1
            unjudged.append(Unjudged(cell, None, view.why(cell) or f"{cell} was not read"))
            continue
        family = _family(state)
        if family is None:
            counts["others"] += 1
            if _considered(state):
                unjudged.append(Unjudged(cell, state, _no_rest_rule(state)))
            continue
        counts["torch" if family == "wall torch" else family] += 1
        found = _next(view, cell, state)
        if isinstance(found, Unknown):
            unjudged.append(Unjudged(cell, state, found.reason))
            continue
        judged += 1
        if not found.at_rest:
            (held if cell in declared else faults).append(_fault(view, found))
    read = len(asked) - counts["unread"]
    return RestReport(read, judged, tuple(faults), tuple(held), tuple(unjudged),
                      counts)


# --------------------------------------------------------------------------
# For the power view, and for settling
# --------------------------------------------------------------------------

#: The properties that aim a block's signal, which :func:`output_sides`
#: holds as stored, every other property free.
_AIMED = ("facing", "face", "axis", "rotation", "orientation")

_COULD: dict[tuple, tuple] = {}
_READER: dict[str, bool] = {}


def _could_give(state: BlockState, strong: bool) -> tuple:
    """The sides, in :data:`SIDES` order, toward which some state of
    ``state``'s block aimed as ``state`` is gives a signal other than 0,
    weak or ``strong``: every property but the aiming ones free, and a
    signal that reads the world counting as one that could."""
    props = _properties(state)
    takes = properties_of(state.name) or {}
    fixed = tuple((key, props[key]) for key in _AIMED if key in takes and key in props)
    key = (state.name, fixed, strong)
    found = _COULD.get(key)
    if found is None:
        held = dict(fixed)
        free = sorted(name for name in takes if name not in held)
        gives: set = set()
        for combo in itertools.product(*(takes[name] for name in free)):
            record = mechanics(state.name, {**held, **dict(zip(free, combo))})
            signals = record.strong if strong else record.weak
            gives.update(side for side in SIDES if signals[_ASKED[side]] != 0)
        found = _COULD[key] = tuple(side for side in SIDES if side in gives)
    return found


def _output_sides(view, cell, state: BlockState, strong: bool):
    """:func:`output_sides` for the state at ``cell``."""
    if state.name == WIRE:
        shape = _shaped(view, cell, state)
        if isinstance(shape, Unknown):
            return shape
        props = _properties(shape)
        return ("down",) + tuple(side for side in HORIZONTAL if props[side] != "none")
    return _could_give(state, strong)


def _is_reader(state: BlockState) -> bool:
    """Whether a class of ``state``'s block reads a signal
    (``block_facts.family_of``)."""
    name = state.name
    if name not in _READER:
        _READER[name] = family_of(name) is not None
    return _READER[name]


def power_level(view: PlanView, cell, *, derived: bool = False):
    """The one number a power view shows for the cell, the first of these
    that applies:

    * a cell that could not be read: an :class:`Unknown` saying why;
    * any of the game's airs: None, a blank;
    * dust: its stored power, or with ``derived=True`` the power its next
      neighbor update gives it (:func:`wire_target`);
    * a signal source: the most it gives any side (:func:`emission` over
      :data:`SIDES`), so a lit torch shows 15;
    * a block that reads a signal (a lamp, a door, a piston): what
      reaches it, :func:`power_into`;
    * a conductor: the strong power reaching it, :func:`strong_into` --
      what it hands a torch, a repeater or a lamp reading it, since a
      conductor hands on no weak power;
    * anything else: 0.
    """
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    if state.name in AIR_BLOCKS:
        return None
    if state.name == WIRE:
        return _target(view, cell) if derived else _dust_power(view, cell, state)
    if _mechanics(state).source:
        return _top(*(_emitted(view, cell, state, side, False, False)
                      for side in SIDES))
    if _is_reader(state):
        return _power_into(view, cell, False)
    if _facts(state).conductor:
        return _strong_into(view, cell, False)
    return 0


def output_sides(view: PlanView, cell, *, strong: bool = False):
    """The sides, in :data:`SIDES` order, toward which the block at
    ``cell`` could give a weak signal other than 0 (``strong=True``: a
    strong one), over every state of its block aimed as it is -- its
    ``facing``, ``face``, ``axis``, ``rotation`` and ``orientation`` held,
    every other property free, a signal that reads the world counting as
    one it could give. Dust gives the block under it and the sides its
    shape points at (:func:`wire_sides`), weak and strong alike. ``()`` for
    a block that gives nothing; an :class:`Unknown` where what it reads
    could not be read."""
    _refuse_experimental(view)
    cell = _cell(cell)
    state = view.state(cell)
    if state is None:
        return _unread(view, cell)
    return _output_sides(view, cell, state, bool(strong))


# --------------------------------------------------------------------------
# Steady state: where the five families settle
# --------------------------------------------------------------------------


class _Unsure:
    """A view in which some cells' play properties are unknown: what
    :func:`settle` reads through while it works, since a view holds states
    and never an :class:`Unknown`.

    ``unsure`` maps a cell to the :class:`Unknown` it is. Such a cell gives
    an unknown signal toward every side its block could give one toward
    (:func:`output_sides`) and nothing elsewhere, and a dust among them has
    an unknown power; its block -- what conducts, what joins dust, what it
    stands on -- is read from its state, which a settle never changes."""

    __slots__ = ("view", "unsure")

    def __init__(self, view, unsure: dict):
        self.view = view
        self.unsure = unsure

    @property
    def experimental(self) -> bool:
        return self.view.experimental

    def state(self, cell):
        return self.view.state(cell)

    def why(self, cell):
        return self.view.why(cell)

    def block_entity(self, cell):
        return self.view.block_entity(cell)


def _unsure_gives(view, cell, state: BlockState, toward: str, direct: bool,
                  for_wire: bool, unsure: Unknown):
    """What a cell whose play properties are unknown gives the cell on its
    ``toward`` side: anything toward a side it could give toward, nothing
    elsewhere; dust its unknown power where its shape points, and nothing
    up or with the wire's guard down."""
    if state.name == WIRE and (for_wire or toward == "up"):
        return 0
    sides = _output_sides(view, cell, state, direct)
    if isinstance(sides, Unknown):
        return _merged((unsure, sides), 0, SIGNAL_MAX)
    if toward not in sides:
        return 0
    if state.name == WIRE:
        return unsure
    return Unknown(unsure.reasons, cells=unsure.cells)


class Settled(NamedTuple):
    """Where :func:`settle` left a circuit.

    ``states`` is every cell of the five families among the cells
    settled, in cell order, at the state it comes to, or an
    :class:`Unknown` saying why no state can be named; ``changed`` the
    cells whose state differs from the view's (an unknown one among them),
    sorted; ``rounds`` how many rounds changed anything; ``loops`` every
    loop through a torch or a repeater among the cells, each a sorted
    tuple of its cells; ``outside`` a :class:`RestFault` for each cell of
    the five outside the cells settled, within two of one that changed,
    that the settled cells leave not at rest; ``unjudged`` an
    :class:`Unjudged` for each cell no rule here could settle or judge --
    a source, a reader or an analog block outside the five, held as it
    stands; a cell whose state is unknown; a cell outside, near a change,
    that could not be judged or read."""

    states: dict
    changed: tuple
    rounds: int
    loops: tuple
    outside: tuple
    unjudged: tuple


#: Every offset within two steps of a cell, itself left out.
_NEAR = tuple(sorted((dx, dy, dz) for dx in range(-2, 3) for dy in range(-2, 3)
                     for dz in range(-2, 3) if 0 < abs(dx) + abs(dy) + abs(dz) <= 2))

#: The families a loop must hold one of to be a clock or a latch: dust
#: alone settles to one answer, and a lamp gives nothing.
_TIMED = ("repeater", "torch", "wall torch")


def _cells_words(cells) -> str:
    """Some cells in a message: the first eight, and how many more."""
    cells = list(cells)
    shown = ", ".join(str(cell) for cell in cells[:8])
    return shown + (f" and {len(cells) - 8} more" if len(cells) > 8 else "")


def _inputs(view, cell, family: str, nodes, gives) -> set:
    """The cells among ``nodes`` whose play properties the next update of
    the cell can read: through the signal functions, each emitter toward
    a side it could give toward (``gives``), and each strong emitter
    beside a conductor it reads; and the dust whose power it reads by
    identity. A dust's own reads silence every dust, as
    ``getBlockSignal`` does."""
    found: set = set()

    def through(at, toward: str, silenced: bool) -> None:
        neighbor = view.state(at)
        if neighbor is None:
            return
        if (at in nodes and not (silenced and neighbor.name == WIRE)
                and toward in gives(at, False)):
            found.add(at)
        if _facts(neighbor).conductor:
            for _side_, (dx, dy, dz), back in _AROUND:
                beside = (at[0] + dx, at[1] + dy, at[2] + dz)
                if beside not in nodes:
                    continue
                other = view.state(beside)
                if other is None or (silenced and other.name == WIRE):
                    continue
                if back in gives(beside, True):
                    found.add(beside)

    if family == "dust":
        for side, _step, back in _AROUND:
            through(_at(cell, side), back, True)
        for at, _extra in _reads(view, cell):
            if at is not None and at in nodes:
                state = view.state(at)
                if state is not None and state.name == WIRE:
                    found.add(at)
    elif family == "repeater":
        facing = _properties(view.state(cell))["facing"]
        at = _at(cell, facing)
        through(at, OPPOSITE[facing], False)
        state = view.state(at)
        if at in nodes and state is not None and state.name == WIRE:
            found.add(at)
        clockwise = CLOCKWISE[facing]
        for side in (clockwise, OPPOSITE[clockwise]):
            beside = _at(cell, side)
            other = view.state(beside)
            if (beside in nodes and other is not None and _is_diode(other)
                    and OPPOSITE[side] in gives(beside, True)):
                found.add(beside)
    elif family == "torch":
        through(_at(cell, "down"), "up", False)
    elif family == "wall torch":
        facing = _properties(view.state(cell))["facing"]
        through(_at(cell, OPPOSITE[facing]), facing, False)
    elif family == "lamp":
        for side, _step, back in _AROUND:
            through(_at(cell, side), back, False)
    return found


def _feeds(view, region, kinds: dict, held: dict) -> dict:
    """``{cell: (reader, ...)}``: for each cell of the region or forced,
    the region cells whose next update can read its play properties --
    the edges of the potential dependency graph, an emitter to a reader,
    where an emitter feeds only toward a side some state of its block
    gives a signal toward."""
    nodes = set(region) | set(held)
    could: dict = {}

    def gives(cell, strong_: bool) -> tuple:
        key = (cell, strong_)
        if key not in could:
            state = view.state(cell)
            sides = () if state is None else _output_sides(view, cell, state, strong_)
            # A dust whose shape cannot be said could point anywhere.
            could[key] = (("down",) + HORIZONTAL) if isinstance(sides, Unknown) else sides
        return could[key]

    readers: dict = {}
    for cell in region:
        if cell in held:
            continue
        for source in _inputs(view, cell, kinds[cell], nodes, gives):
            readers.setdefault(source, set()).add(cell)
    return {source: tuple(sorted(found)) for source, found in sorted(readers.items())}


def _loops(region, kinds: dict, feeds: dict) -> tuple:
    """Every loop through a torch or a repeater: a strongly connected set
    of the region's cells (Tarjan's, run without recursion, in cell
    order) of two or more, or one cell that reads itself, holding one."""
    index: dict = {}
    low: dict = {}
    stack: list = []
    on_stack: set = set()
    found = []
    counter = 0
    for root in region:
        if root in index:
            continue
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        work = [(root, iter(feeds.get(root, ())))]
        while work:
            node, children = work[-1]
            descended = False
            for child in children:
                if child not in index:
                    index[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(feeds.get(child, ()))))
                    descended = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            if descended:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                found.append(tuple(sorted(component)))
    loops = []
    for component in found:
        if len(component) == 1 and component[0] not in feeds.get(component[0], ()):
            continue
        if any(kinds[cell] in _TIMED for cell in component):
            loops.append(component)
    return tuple(sorted(loops))


def _downstream(feeds: dict, starts) -> set:
    """Every cell that reads, step by step, any of ``starts``."""
    seen: set = set()
    queue = sorted(starts)
    while queue:
        for reader in feeds.get(queue.pop(), ()):
            if reader not in seen:
                seen.add(reader)
                queue.append(reader)
    return seen


def _loop_unknown(loop) -> Unknown:
    return Unknown(f"a loop through {_cells_words(loop)}: a clock or a latch, "
                   f"whose state depends on timing this model does not follow",
                   cells=loop)


def _forced_of(forced, inside) -> dict:
    """``forced`` as ``{cell: state}``, each cell among those settled."""
    if forced is None:
        return {}
    if not hasattr(forced, "items"):
        raise NBTError(f"forced= maps cells to the states they are held at, and "
                       f"is no {type(forced).__name__}")
    held = {}
    for cell, state in forced.items():
        cell = _cell(cell)
        if cell not in inside:
            raise NBTError(f"the forced cell {cell} is not among the cells settled: "
                           f"a cell is held at a state only among them")
        held[cell] = state
    return held


def settle(view: PlanView, cells, *, forced=None, rounds: int = 64) -> Settled:
    """Where the five families among ``cells`` come to rest, with every
    cell of ``forced`` (``{cell: state}``, each among ``cells``) laid first
    and held there: a lever thrown, say.

    Round after round, all at once: the dust's power by
    :func:`settle_wires`, its shape by :func:`wire_sides` (which no play
    property changes); then every other cell to its :class:`Update`'s
    ``after``, read over the dust just settled; until a round changes
    nothing. Cells outside ``cells`` are read and never changed.

    Where no state can be named, the cell's state is an :class:`Unknown`
    saying why, and what reads it reads an unknown signal: a loop through
    a torch or a repeater that the settling disturbs (a cell of it
    changes, or a forced cell's change reaches it), whose state depends on
    timing this model does not follow -- a loop nothing disturbs keeps its
    states; a repeater whose lock moves while it settles, since whether its
    lock or its input moves first depends on their delays; a cell that
    would break; and, past ``rounds`` rounds still changing, every cell
    that would still change and every cell reading one. ``NBTError`` for a
    forced cell outside ``cells``."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    held = _forced_of(forced, inside)
    if type(rounds) is not int or rounds < 0:
        raise NBTError(f"rounds={rounds!r}: say how many rounds, a whole number "
                       f"from 0")
    base = view.with_cells(held) if held else view
    unjudged: dict = {}
    region: list = []
    kinds: dict = {}
    for cell in asked:
        state = base.state(cell)
        if state is None:
            unjudged[cell] = Unjudged(cell, None, base.why(cell) or f"{cell} was not read")
            continue
        family = _family(state)
        if family is not None:
            region.append(cell)
            kinds[cell] = family
        elif cell not in held and _considered(state):
            unjudged[cell] = Unjudged(cell, state, _no_rest_rule(state))
    free = [cell for cell in region if cell not in held]
    dust = [cell for cell in free if kinds[cell] == "dust"]
    others = [cell for cell in free if kinds[cell] != "dust"]
    feeds = _feeds(base, region, kinds, held)
    loops = _loops(region, kinds, feeds)
    # A dust's shape: what joins it, which no play property moves.
    sides: dict = {}
    shapeless: dict = {}
    for cell in dust:
        shape = _shaped(base, cell, base.state(cell))
        if isinstance(shape, Unknown):
            shapeless[cell] = shape
            sides[cell] = base.state(cell)
        else:
            sides[cell] = shape
    sticky: dict = {}
    marked: set = set()
    # Dust settles by settle_wires, which asks nothing of what it stands
    # on: what does not stand breaks, whatever its power.
    for cell in dust:
        state = base.state(cell)
        held_up = _survives(base, cell, state)
        if isinstance(held_up, Unknown):
            sticky[cell] = Unknown(held_up.reasons, cells=held_up.cells)
        elif not held_up:
            broken = Update(cell, state, tuple((side, None) for side in
                                               _support(cell, state)), ("remove",), None)
            sticky[cell] = Unknown(_because(base, broken, ()), cells=(cell,))

    def stick(loop) -> None:
        marked.add(loop)
        unknown = _loop_unknown(loop)
        for member in loop:
            sticky[member] = unknown

    moved = [cell for cell in held if base.state(cell) != view.state(cell)]
    reached = _downstream(feeds, moved)
    for loop in loops:
        if reached.intersection(loop):
            stick(loop)
    states = {cell: base.state(cell) for cell in free}
    unsure = dict(sticky)

    def evaluate():
        """One round over ``states`` and ``unsure``, all at once: the
        states and unknowns it gives, and what it finds sticks."""
        now = _Unsure(base.with_cells(states), unsure)
        live = [cell for cell in dust if cell not in sticky]
        powers = settle_wires(now, live) if live else {}
        next_states = dict(states)
        next_unsure = dict(sticky)
        for cell in live:
            power = powers[cell]
            if isinstance(power, Unknown):
                next_unsure[cell] = power
            else:
                level = str(power)
                shape = sides[cell]
                next_states[cell] = (shape if _properties(shape)["power"] == level
                                     else shape.with_properties(power=level))
        now = _Unsure(base.with_cells(next_states),
                      {**{cell: value for cell, value in unsure.items()
                          if kinds[cell] != "dust"}, **next_unsure})
        fresh: dict = {}
        for cell in others:
            if cell in sticky:
                continue
            found = _next(now, cell, states[cell])
            if isinstance(found, Unknown):
                next_unsure[cell] = found
                continue
            if found.after is None:
                fresh[cell] = next_unsure[cell] = Unknown(
                    _because(now, found, ()), cells=(cell,))
                continue
            after = _properties(found.after)
            if kinds[cell] == "repeater" and after["locked"] == "true" and cell in unsure:
                # Locked, it holds a powered nobody could say.
                next_unsure[cell] = unsure[cell]
                continue
            if (kinds[cell] == "repeater"
                    and after["locked"] != _properties(base.state(cell))["locked"]):
                fresh[cell] = next_unsure[cell] = Unknown(
                    f"the repeater at {cell} locks or unlocks as the circuit "
                    f"settles: whether its lock or its input moves first depends "
                    f"on their delays, which this model does not follow",
                    cells=(cell,))
                continue
            next_states[cell] = found.after
        return next_states, next_unsure, fresh

    applied = 0
    while True:
        next_states, next_unsure, fresh = evaluate()
        sticky.update(fresh)
        moving = {cell for cell in free
                  if next_states[cell] != states[cell]
                  or next_unsure.get(cell) != unsure.get(cell)}
        for loop in loops:
            if loop not in marked and moving.intersection(loop):
                stick(loop)
                for member in loop:
                    next_unsure[member] = sticky[member]
                moving.update(loop)
        if not moving or applied == rounds:
            break
        states, unsure = next_states, next_unsure
        applied += 1
    final: dict = {}
    if moving:
        # Still changing after the last round: every cell that would
        # change again, and every cell reading one.
        stuck = (moving | _downstream(feeds, moving)).intersection(free)
        why = Unknown(f"does not settle in {rounds} rounds: a clock, or a chain "
                      f"longer than that", cells=sorted(moving))
        for cell in stuck:
            unsure[cell] = (why if cell not in unsure
                            else _merged((unsure[cell], why), 0, SIGNAL_MAX))
    for cell in region:
        if cell in held:
            final[cell] = base.state(cell)
        elif cell in unsure and cell in shapeless:
            final[cell] = _merged((unsure[cell], shapeless[cell]), 0, SIGNAL_MAX)
        elif cell in unsure:
            final[cell] = unsure[cell]
        elif cell in shapeless:
            final[cell] = shapeless[cell]
        else:
            final[cell] = states[cell]
    changed = tuple(sorted(
        cell for cell in set(region) | set(held)
        if isinstance(final.get(cell), Unknown)
        or final.get(cell, base.state(cell)) != view.state(cell)))
    for cell in region:
        value = final[cell]
        if isinstance(value, Unknown):
            unjudged.setdefault(cell, Unjudged(cell, base.state(cell), value.reason))
    # What the settled cells leave beside them: a play property nobody can
    # say reads as unknown; a shape nobody can say reads as itself.
    settled_view = _Unsure(base.with_cells(states), {
        cell: value for cell, value in unsure.items() if cell in final})
    outside = []
    near = sorted({(x + dx, y + dy, z + dz) for (x, y, z) in changed
                   for dx, dy, dz in _NEAR} - inside)
    for cell in near:
        state = settled_view.state(cell)
        if state is None:
            unjudged.setdefault(cell, Unjudged(
                cell, None, settled_view.why(cell) or f"{cell} was not read"))
            continue
        if _family(state) is None:
            continue
        found = _next(settled_view, cell, state)
        if isinstance(found, Unknown):
            unjudged.setdefault(cell, Unjudged(cell, state, found.reason))
        elif not found.at_rest:
            outside.append(_fault(settled_view, found))
    return Settled(final, changed, applied, loops, tuple(outside),
                   tuple(unjudged[cell] for cell in sorted(unjudged)))


def rest_states(view: PlanView, cells) -> dict:
    """The states a machine is written in (D4, D6): where the five
    families among ``cells`` settle with nothing forced, each dust's
    sides as :func:`wire_sides` gives them, ``{cell: BlockState}`` in cell
    order. Refused (:class:`~heaton_voxel.craft.errors.Refused`, every
    cell an :class:`Unjudged` in its ``faults``) where any of them has no
    state this model can name: a machine is written at rest."""
    _refuse_experimental(view)
    found = settle(view, cells)
    faults = [Unjudged(cell, view.state(cell), value.reason)
              for cell, value in found.states.items() if isinstance(value, Unknown)]
    if faults:
        raise Refused(f"a machine is written at rest, and {len(faults)} of these "
                      f"cells have no rest this model can name, first: {faults[0]}",
                      faults=faults)
    return dict(found.states)


# --------------------------------------------------------------------------
# What a hand reaches
# --------------------------------------------------------------------------


class Driver(NamedTuple):
    """A cell a hand works, and the state it leaves it in
    (:func:`worked`)."""

    cell: tuple
    active: BlockState


class Trial(NamedTuple):
    """A net to try: its ``name``, the :class:`Driver` cells a hand works,
    and the ``loads`` each should change."""

    name: str
    drivers: tuple
    loads: tuple


class Reach(NamedTuple):
    """One driver against one load: whether throwing the driver changes
    the load's reading (``reached``), and its reading at rest and with the
    driver thrown -- ``"lit"`` or ``"dark"`` for a lamp or a torch,
    ``"powered"`` or ``"unpowered"`` for dust or a repeater -- each an
    :class:`Unknown` where the settle could not say."""

    net: str
    driver: tuple
    load: tuple
    reached: bool | Unknown
    rest: str | Unknown
    active: str | Unknown


class Finding(NamedTuple):
    """A load no driver of its net changes (``kind`` ``"unreached"``), or
    one, a source or a sink this model could not try (``"unjudged"``),
    with why."""

    kind: str
    net: str
    cell: tuple
    reason: str

    def __str__(self) -> str:
        return f"net {self.net}: {self.cell}: {self.kind}: {self.reason}"


#: The families a load is read from, and their readings.
_READABLE = ("dust", "repeater", "torch", "wall torch", "lamp")


def _the(state: BlockState) -> str:
    """A block in a message, as ``the`` one: ``the lever``, ``the dust``."""
    if state.name == WIRE:
        return "the dust"
    return "the " + (state.name.partition(":")[2] or state.name).replace("_", " ")


def _reading(value):
    """A load's reading, from its settled state or the :class:`Unknown` it
    is."""
    if isinstance(value, Unknown):
        return Unknown(value.reasons, cells=value.cells, high=1)
    props = _properties(value)
    family = _family(value)
    if family == "dust":
        return "powered" if props["power"] != "0" else "unpowered"
    if family == "repeater":
        return "powered" if props["powered"] == "true" else "unpowered"
    return "lit" if props["lit"] == "true" else "dark"


def _load_value(settled: Settled, view, cell):
    """A load's state in a settle, or why there is none."""
    if cell in settled.states:
        return settled.states[cell]
    return _unread(view, cell, high=1)


def _differs(before, after):
    """Whether two readings differ, unknown where either is."""
    unsure = [each for each in (before, after) if isinstance(each, Unknown)]
    if unsure:
        return _merged(unsure, 0, 1)
    return before != after


def _trials_of(trials) -> list:
    """``trials`` as :class:`Trial` values, sorted by name, every driver a
    :class:`Driver` and every cell refused by name where it is none."""
    if isinstance(trials, (str, bytes)):
        raise NBTError(f"{trials!r} is not a collection of nets to try")
    found = []
    seen = set()
    for trial in list(trials):
        try:
            name, drivers, loads = trial
        except (TypeError, ValueError):
            raise NBTError(f"{trial!r} is not a net to try: give (name, drivers, "
                           f"loads)") from None
        if not isinstance(name, str) or not name:
            raise NBTError(f"a net to try is named, not {name!r}")
        if name in seen:
            raise NBTError(f"two nets to try are named {name!r}")
        seen.add(name)
        made = []
        for driver in drivers:
            try:
                cell, active = driver
            except (TypeError, ValueError):
                raise NBTError(f"net {name}: {driver!r} is not a driver: give "
                               f"(cell, the state a hand leaves it in)") from None
            made.append(Driver(_cell(cell), loads_as(active)))
        made.sort(key=lambda each: (each.cell, str(each.active)))
        found.append(Trial(name, tuple(made), _cells_of(loads)))
    return sorted(found, key=lambda each: each.name)


class ReachReport:
    """What :func:`reach` found: ``reaches`` (a :class:`Reach` for every
    driver and load of every net, by net, then driver, then load),
    ``findings`` (a :class:`Finding` for every load no driver of its net
    changes, or none can be said to, sorted by net and cell), ``unjudged``
    (an :class:`Unjudged` for every cell its settles could not say,
    sorted by cell) and ``outside`` (a :class:`RestFault` for every cell
    outside the ones settled that throwing a driver would change). It
    says no more than that: :meth:`text` ends saying so."""

    __slots__ = ("reaches", "findings", "unjudged", "outside", "_nets", "_loads")

    def __init__(self, reaches: tuple, findings: tuple, unjudged: tuple,
                 outside: tuple, nets: int, loads: int):
        self.reaches = reaches
        self.findings = findings
        self.unjudged = unjudged
        self.outside = outside
        self._nets = nets
        self._loads = loads

    def __eq__(self, other) -> bool:
        if not isinstance(other, ReachReport):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name)
                   for name in self.__slots__)

    def __hash__(self) -> int:
        return hash((self.reaches, self.findings, self.unjudged, self.outside))

    def text(self) -> str:
        """The report as lines: every driver against every load, what was
        not reached, what was not judged, what outside would change, and
        the sentence every static report ends with."""
        drivers = {(each.net, each.driver) for each in self.reaches}
        lines = [f"{_count(self._nets, 'net', 'nets')}, "
                 f"{_count(len(drivers), 'driver', 'drivers')}, "
                 f"{_count(self._loads, 'load', 'loads')}"]
        for each in self.reaches:
            rest = _reading_words(each.rest)
            active = _reading_words(each.active)
            what = ("changes" if each.reached is True else "stays"
                    if each.reached is False else "cannot be said")
            lines.append(f"  net {each.net}: {each.driver} thrown: {each.load} "
                         f"{rest} at rest, {active} thrown: {what}")
        missed = [each for each in self.findings if each.kind == "unreached"]
        unsure = [each for each in self.findings if each.kind != "unreached"]
        lines += _section("unreached", missed)
        lines += _section("not judged", unsure + list(self.unjudged))
        lines += _section("outside the cells would change", self.outside)
        lines.append(_D7)
        return "\n".join(lines)

    def __repr__(self) -> str:
        missed = sum(1 for each in self.findings if each.kind == "unreached")
        unsure = sum(1 for each in self.findings if each.kind != "unreached")
        return (f"<ReachReport {_count(self._nets, 'net', 'nets')}, "
                f"{_count(self._loads, 'load', 'loads')}, {missed} unreached, "
                f"{unsure} not judged>")


def _reading_words(value) -> str:
    if isinstance(value, Unknown):
        return f"unknown ({value.reason})"
    return value


def worked(state) -> BlockState:
    """The state a hand leaves a driver in: a lever with ``powered``
    flipped. ``NBTError`` for any other block -- a button's press and a
    plate's step are pulses, which no rule here follows."""
    state = loads_as(state)
    if _family(state) != "lever":
        raise NBTError(f"no rule here says what a hand does to "
                       f"{_named_block(state)} in this phase: only to a lever")
    thrown = _properties(state)["powered"] != "true"
    return state.with_properties(powered=_text(thrown))


def reach(view: PlanView, cells, trials) -> ReachReport:
    """Whether each net's drivers reach its loads: the circuit among
    ``cells`` settled as it stands (:func:`settle`), and again with each
    driver of each :class:`Trial` held at its ``active`` state, every
    load's reading compared. A load no driver of its net changes is a
    :class:`Finding` ``"unreached"``, naming the driver tried and the
    reading it kept; a load none is known to change and some cannot be
    said to is ``"unjudged"``, never unreached.

    A load is read as dust or a repeater powered or not, a lamp or a torch
    lit or dark; ``NBTError`` for a driver or a load outside ``cells``,
    and for a load of any other block. Exact under the game's rules where
    the circuit holds no loop a driver disturbs; a loop, a lock that moves
    and whatever reads them are unjudged."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    plan = _trials_of(trials)
    for trial in plan:
        for driver in trial.drivers:
            if driver.cell not in inside:
                raise NBTError(f"net {trial.name}: the driver at {driver.cell} is "
                               f"not among the cells")
        for load in trial.loads:
            if load not in inside:
                raise NBTError(f"net {trial.name}: the load at {load} is not "
                               f"among the cells")
            state = view.state(load)
            if state is not None and _family(state) not in _READABLE:
                raise NBTError(f"net {trial.name}: no reading for "
                               f"{_named_block(state)} at {load} in this phase: "
                               f"a load is dust, a lamp, a redstone torch or a "
                               f"repeater")
    rest = settle(view, asked)
    unjudged = {each.cell: each for each in rest.unjudged}
    outside: dict = {}
    reaches = []
    findings = []
    for trial in plan:
        mine: dict = {load: [] for load in trial.loads}
        for driver in trial.drivers:
            active = settle(view, asked, forced={driver.cell: driver.active})
            for each in active.unjudged:
                unjudged.setdefault(each.cell, each)
            for fault in active.outside:
                outside.setdefault(fault.cell, fault)
            for load in trial.loads:
                before = _reading(_load_value(rest, view, load))
                after = _reading(_load_value(active, view, load))
                found = Reach(trial.name, driver.cell, load,
                              _differs(before, after), before, after)
                reaches.append(found)
                mine[load].append(found)
        for load in trial.loads:
            tried = mine[load]
            if any(each.reached is True for each in tried):
                continue
            noun = _the_load(view, load)
            unsure = [each.reached for each in tried if isinstance(each.reached, Unknown)]
            if not tried:
                findings.append(Finding("unjudged", trial.name, load, (
                    f"the net has no driver to throw, so whether anything "
                    f"reaches {noun} at {load} is not judged")))
            elif unsure:
                findings.append(Finding("unjudged", trial.name, load, (
                    f"whether throwing {_drivers_words(view, tried)} changes "
                    f"{noun} at {load} cannot be said: "
                    f"{_merged(unsure, 0, 1).reason}")))
            else:
                findings.append(Finding("unreached", trial.name, load, (
                    f"with {_drivers_words(view, tried)} thrown {noun} at {load} "
                    f"stays {tried[0].rest}, as it is at rest")))
    findings.sort(key=lambda each: (each.net, each.cell, each.kind, each.reason))
    loads = sum(len(trial.loads) for trial in plan)
    return ReachReport(tuple(reaches), tuple(findings),
                       tuple(unjudged[cell] for cell in sorted(unjudged)),
                       tuple(outside[cell] for cell in sorted(outside)),
                       len(plan), loads)


def _the_load(view, cell) -> str:
    state = view.state(cell)
    return "the cell" if state is None else _the(state)


def _drivers_words(view, tried) -> str:
    """The drivers a load was tried against, in a message."""
    drivers = sorted({each.driver for each in tried})
    if len(drivers) == 1:
        state = view.state(drivers[0])
        noun = "the driver" if state is None else _the(state)
        return f"{noun} at {drivers[0]}"
    return f"any one of the {len(drivers)} drivers at {_cells_words(drivers)}"


def _nets_of(nets) -> list:
    """``nets`` as ``(name, sources, sinks)`` triples of cells."""
    if isinstance(nets, (str, bytes)):
        raise NBTError(f"{nets!r} is not a collection of nets")
    found = []
    seen = set()
    for net in list(nets):
        if isinstance(net, (str, bytes)) or not isinstance(net, (tuple, list)) \
                or len(net) != 3:
            raise NBTError(f"{net!r} is not a net: give (name, sources, sinks), "
                           f"the sources and sinks cells of the world")
        name, sources, sinks = net
        if not isinstance(name, str) or not name:
            raise NBTError(f"a net is named, not {name!r}")
        if name in seen:
            raise NBTError(f"two nets are named {name!r}")
        seen.add(name)
        found.append((name, _cells_of(sources), _cells_of(sinks)))
    return found


def unreached(view: PlanView, nets, *, cells) -> list:
    """The declared nets' loads no source reaches: 1e's form of
    :func:`reach`. ``nets`` is ``(name, sources, sinks)`` triples of world
    cells, each among ``cells``. Each source is thrown as :func:`worked`
    says and the circuit among ``cells`` settled; the result, sorted by
    net and cell, is a :class:`Finding` ``"unreached"`` for each sink no
    source of its net changes, and a :class:`Finding` ``"unjudged"`` for
    each sink whose outcome cannot be said, each source no rule here can
    throw (anything but a lever) or read, and each sink with no reading
    -- a sink a source that could not be thrown might reach is unjudged,
    never unreached. It never raises for what it cannot judge: it names
    it. ``NBTError`` for a source or a sink outside ``cells``."""
    _refuse_experimental(view)
    asked = _cells_of(cells)
    inside = set(asked)
    declared = _nets_of(nets)
    for name, sources, sinks in declared:
        for cell in sources + sinks:
            if cell not in inside:
                raise NBTError(f"net {name}: {cell} is not among the cells")
    findings = []
    trials = []
    untried: dict = {}
    for name, sources, sinks in declared:
        drivers = []
        for source in sources:
            state = view.state(source)
            if state is None:
                untried.setdefault(name, []).append(source)
                findings.append(Finding("unjudged", name, source, (
                    f"the source could not be read: "
                    f"{view.why(source) or 'it was not read'}")))
            elif _family(state) != "lever":
                untried.setdefault(name, []).append(source)
                findings.append(Finding("unjudged", name, source, (
                    f"no rule here says what a hand does to {_named_block(state)} "
                    f"in this phase: only to a lever")))
            else:
                drivers.append(Driver(source, worked(state)))
        loads = []
        for sink in sinks:
            state = view.state(sink)
            if state is not None and _family(state) not in _READABLE:
                findings.append(Finding("unjudged", name, sink, (
                    f"no reading for {_named_block(state)} in this phase: a sink "
                    f"is read as dust, a lamp, a redstone torch or a repeater")))
            else:
                loads.append(sink)
        if drivers:
            trials.append(Trial(name, tuple(drivers), tuple(loads)))
        else:
            for sink in loads:
                findings.append(Finding("unjudged", name, sink, (
                    f"no source of the net could be thrown here, so whether one "
                    f"reaches {_the_load(view, sink)} at {sink} is not judged")))
    for finding in reach(view, asked, trials).findings:
        if finding.kind == "unreached" and finding.net in untried:
            findings.append(Finding("unjudged", finding.net, finding.cell, (
                f"{finding.reason}; but the sources at "
                f"{_cells_words(untried[finding.net])} could not be thrown here, "
                f"and might reach it")))
        else:
            findings.append(finding)
    return sorted(findings, key=lambda each: (each.net, each.cell, each.kind,
                                              each.reason))
