"""Logic with no dust: what a rule built of repeaters, comparators, torches
and blocks draws itself with, and what it is held to before anything is
written.

No rule stands here. A machine that holds no dust and no piston reaches no
position-ordered collection of the game's (``scenario.POSITIONAL_BLOCKS``),
so one verdict covers every site; what it gives up for that is the wire, and
the few idioms that take its place each have a way to go wrong that no
picture shows. This module holds the drawing and the checks they share:

* :func:`deck` reads one level of a layout, drawn as rows of glyphs
  (:data:`GLYPHS`), into parts;
* :func:`faults` names what breaks the rules such a layout keeps;
* :func:`longest` is the slowest way from a set of cells to another, in game
  ticks and in elements;
* :func:`sight` says whether a player at a stand sees a cell;
* :func:`turnoffs` replays a script of lever throws tick by tick and counts
  how often each torch goes out, since a torch that goes out
  :data:`BURNOUT` times in :data:`BURNOUT_TICKS` ticks burns out.

**The idioms** (javap 26.4.1, each settled by the static model in
``tests/test_logic.py``):

* a wire is repeater, block, repeater, block: a repeater strongly powers the
  block it faces, and a strongly powered block feeds every diode whose rear
  it is, lights a lamp beside it and puts out a torch hung on it. A block
  powers no block;
* two diodes facing one block are an or;
* a comparator in subtract mode gives its rear less the stronger of its
  sides, so with every signal 0 or 15 it is "rear, and neither side". Its
  rear reads a strongly powered block, a diode facing in, a lever's cell or
  a torch's; its side reads dust, a block of redstone or a source whose
  strong signal points at it (``SignalGetter.getControlInputSignal``), which
  of the parts here is a diode facing straight in and nothing else;
* a signal changes height only by a torch, only upward, and inverted: a
  torch strongly powers the block over it, a wall torch as a standing one
  does, and feeds the diodes whose rear its cell is;
* a diode facing into a repeater's side locks it, so nothing here does.

The checks are static: they read parts, no world and no game.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import heapq
from collections.abc import Mapping
from types import MappingProxyType
from typing import NamedTuple

from ....nbt import NBTError
from ... import redstone
from ..._plan import PlanView
from ...block_facts import facts, mechanics
from ...redstone import OPPOSITE, SIDES, STEP, Unknown
from .circuit import Circuit
from .parts import Part, _cell
from .scenario import POSITIONAL_BLOCKS

__all__ = ["BURNOUT", "BURNOUT_TICKS", "FAULTS", "Fault", "GLYPHS", "Longest",
           "SETTLED_ELEMENTS", "Turnoffs", "deck", "faults", "longest", "sight",
           "turnoffs"]

#: How many times a redstone torch goes out before it burns out
#: (``RedstoneTorchBlock.isToggledTooFrequently``, javap 26.4.1: the eighth
#: turn-off, not the ninth).
BURNOUT = 8

#: The game ticks those turn-offs are counted over: one is forgotten once
#: more than this many ticks have passed since it (``tick`` 38-73, ``lcmp``
#: and ``ifle``), so two turn-offs exactly this far apart count together.
BURNOUT_TICKS = 60

#: The most elements -- repeaters, comparators and torches -- between a lever
#: and a lamp that ``redstone.settle`` follows at its own 64 rounds: one a
#: round, and the lamp's own. A longer path leaves the lamp unknown, and so
#: its net not judged.
SETTLED_ELEMENTS = 63

#: The kinds of part whose signals :func:`longest` and :func:`turnoffs`
#: follow, beside plain blocks.
_GIVES = ("repeater", "comparator", "torch", "lever")

#: The parts one tick of the game's moves: what an element is.
_ELEMENTS = ("repeater", "comparator", "torch")

_KIT = _GIVES + ("lamp", "block")

#: A lamp's wait before it goes dark (``RedstoneLampBlock.neighborChanged``,
#: javap 26.4.1); it lights at once.
_LAMP_TICKS = 4

#: The game's tick priorities, the earliest first (``TickPriority``).
_EXTREMELY_HIGH, _VERY_HIGH, _HIGH, _NORMAL = -3, -2, -1, 0


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------

def _glyphs() -> dict:
    found = {"#": ("block", {}), "*": ("torch", {"on": "down", "lit": True}),
             "o": ("torch", {"on": "down", "lit": False}),
             "@": ("lamp", {"lit": True}), "%": ("lamp", {"lit": False})}
    toward = ("north", "south", "east", "west")
    for chars, powered in (("^v><", False), ("AV}{", True)):
        for char, side in zip(chars, toward):
            found[char] = ("repeater", {"toward": side, "powered": powered})
    for chars, powered in (("nsew", False), ("NSEW", True)):
        for char, side in zip(chars, toward):
            found[char] = ("comparator", {
                "toward": side, "mode": "subtract", "powered": powered,
                "output": 15 if powered else 0})
    for chars, lit in (("udrl", False), ("UDRL", True)):
        for char, side in zip(chars, toward):
            found[char] = ("torch", {"on": OPPOSITE[side], "lit": lit})
    for chars, powered in (("58264", False), ("09137", True)):
        for char, side in zip(chars, ("down",) + toward):
            found[char] = ("lever", {"on": side, "powered": powered})
    return {char: (kind, MappingProxyType(how))
            for char, (kind, how) in found.items()}


#: What :func:`deck` reads each character as: ``{character: (kind of part,
#: its arguments)}``. North is up the page and east to its right.
#:
#: ========= ========= ====================================================
#: at rest   on        what it is
#: ========= ========= ====================================================
#: ``#``               a casing block
#: ``^v><``  ``AV}{``  a repeater, delay 1, its signal leaving north, south,
#:                     east or west
#: ``nsew``  ``NSEW``  a subtracting comparator, likewise; on, it gives 15
#: ``o``     ``*``     a torch standing on the block under it, dark and lit
#: ``udrl``  ``UDRL``  a wall torch leaning up, down, right or left the
#:                     page: ``u`` hangs on the block south of it
#: ``5``     ``0``     a floor lever
#: ``8264``  ``9137``  a wall lever hung on the block north, south, east or
#:                     west of it, as a number pad lies; on, the key beside
#: ``%``     ``@``     a lamp, dark and lit
#: ========= ========= ====================================================
#:
#: A torch at rest is as often lit as dark, so each is drawn as it stands. A
#: ``.`` and a space are empty cells.
GLYPHS = MappingProxyType(_glyphs())

_EMPTY = ". "


def deck(rows, at=(0, 0, 0), *, casing="minecraft:stone",
         role="line") -> tuple:
    """One level of a layout read out of ``rows`` of glyphs
    (:data:`GLYPHS`): a tuple of :class:`~.parts.Part`, in reading order.

    ``rows`` is a sequence of strings, each one ``out`` further south than
    the one before, and ``at`` the local ``(across, up, out)`` cell of the
    first row's first character, so every row's characters run east from it.
    Rows may differ in length. ``casing`` is the block of every ``#``, and
    ``role`` what ``Part.block`` is told it is (``casing=``): a role of
    ``casing.ROLES``, or True or False.

    Each glyph has a form at rest and one that is on, so a layout is drawn
    as it is written: nothing here settles one. A layout of several levels is
    several decks, their tuples added together, and ``Circuit`` refuses two
    parts in one cell.

    ``NBTError`` for rows that are one string or no strings, and for a
    character that is no glyph, naming its cell.
    """
    x, y, z = _cell(at, "a deck's first cell")
    if isinstance(rows, (str, bytes)):
        raise NBTError(f"a deck is a sequence of rows, one string a row, not "
                       f"the one string {rows!r}")
    try:
        rows = tuple(rows)
    except TypeError:
        raise NBTError(f"a deck is a sequence of rows, one string a row, not "
                       f"{rows!r}") from None
    parts = []
    for dz, row in enumerate(rows):
        if not isinstance(row, str):
            raise NBTError(f"row {dz} of the deck is {row!r}, not a string of "
                           f"glyphs")
        for dx, char in enumerate(row):
            if char in _EMPTY:
                continue
            cell = (x + dx, y, z + dz)
            found = GLYPHS.get(char)
            if found is None:
                raise NBTError(f"{char!r} at {cell}, row {dz} column {dx} of "
                               f"the deck, is no glyph: one of "
                               f"{' '.join(GLYPHS)}, or . for an empty cell")
            kind, how = found
            if kind == "block":
                parts.append(Part.block(cell, casing, casing=role))
            else:
                parts.append(getattr(Part, kind)(cell, **how))
    return tuple(parts)


# --------------------------------------------------------------------------
# Reading a layout
# --------------------------------------------------------------------------

def _step(cell, side: str) -> tuple:
    dx, dy, dz = STEP[side]
    return cell[0] + dx, cell[1] + dy, cell[2] + dz


def _cells(value, what: str) -> tuple:
    """``value`` as a tuple of cells: a collection of them, never one cell
    given bare, which would read as three."""
    try:
        found = tuple(value)
    except TypeError:
        raise NBTError(f"{what} must be a collection of cells, got "
                       f"{value!r}") from None
    if any(isinstance(each, int) for each in found):
        raise NBTError(f"{what} must be a collection of cells, got the one "
                       f"cell {value!r}: put it in a tuple")
    return tuple(_cell(each, f"a cell of {what}") for each in found)


class _Layout:
    """The blocks of a circuit or of some parts, in the circuit's own cells,
    and which of them can signal which."""

    def __init__(self, what):
        if isinstance(what, Circuit):
            what = what.parts
        elif isinstance(what, Mapping):
            what = what.values()
        self.parts: dict = {}
        self.states: dict = {}
        tiles = {}
        try:
            each = list(what)
        except TypeError:
            raise NBTError(f"give a Circuit or its parts, not "
                           f"{what!r}") from None
        for part in each:
            if not isinstance(part, Part):
                raise NBTError(f"give a Circuit or its parts: {part!r} is no "
                               f"Part")
            for cell, state in part.cells.items():
                if cell in self.states:
                    raise NBTError(f"two parts at {cell}: "
                                   f"{self.parts[cell].describe()}, and "
                                   f"{part.describe()}")
                self.parts[cell] = part
                self.states[cell] = state
                if part.contents is not None:
                    tiles[cell] = part.contents.tag()
        self.view = PlanView.of(self.states, block_entities=tiles)
        self._sides: dict = {}

    def kind(self, cell) -> str | None:
        part = self.parts.get(cell)
        return None if part is None else part.kind

    def conducts(self, cell) -> bool:
        state = self.states.get(cell)
        return state is not None and facts(state.name, state.properties).conductor

    def gives(self, cell, toward: str, *, strong: bool = False) -> bool:
        """Whether the block at ``cell`` could itself signal the cell on its
        ``toward`` side, in some state it can come to. What the model cannot
        say counts as a signal."""
        state = self.states.get(cell)
        if state is None:
            return False
        if state.name == redstone.WIRE:
            # A dust's sides are its neighbors', so it is no answer to keep.
            sides = redstone.output_sides(self.view, cell, strong=strong)
        else:
            key = (str(state), strong)
            sides = self._sides.get(key)
            if sides is None:
                sides = self._sides[key] = redstone.output_sides(
                    self.view, cell, strong=strong)
        return isinstance(sides, Unknown) or toward in sides

    def powering(self, cell) -> tuple:
        """The cells whose blocks can strongly power the block at ``cell``,
        where it is one that hands power on."""
        if not self.conducts(cell):
            return ()
        return tuple(near for side in SIDES
                     for near in (_step(cell, side),)
                     if self.gives(near, OPPOSITE[side], strong=True))

    def signaling(self, cell, toward: str) -> tuple:
        """The cells whose blocks decide what the cell on ``cell``'s
        ``toward`` side receives from it: the block there, where it gives a
        signal of its own, and all that power it through."""
        own = (cell,) if self.gives(cell, toward) else ()
        return own + self.powering(cell)

    def behind(self, cell) -> str:
        """The side a diode takes its input from."""
        return self.states[cell].properties["facing"]

    def beside(self, cell) -> tuple:
        """A diode's two sides."""
        facing = self.behind(cell)
        return tuple(side for side in ("north", "south", "west", "east")
                     if side not in (facing, OPPOSITE[facing]))

    def diode_into(self, cell, side: str) -> bool:
        """Whether a diode on ``cell``'s ``side`` faces into it."""
        near = _step(cell, side)
        return (self.kind(near) in ("repeater", "comparator")
                and self.behind(near) == side)

    def said(self, cell) -> str:
        state = self.states.get(cell)
        return "nothing" if state is None else str(state)


# --------------------------------------------------------------------------
# The rules a layout with no dust keeps
# --------------------------------------------------------------------------

#: The kinds of :class:`Fault`.
FAULTS = ("positional", "footing", "lock", "side", "tap", "lamp", "declared")


class Fault(NamedTuple):
    """One thing in a layout that breaks the rules :func:`faults` holds."""

    #: One of :data:`FAULTS`.
    kind: str
    #: The cell it is found at.
    cell: tuple
    #: What is wrong there, in words.
    reason: str


def _declared_feeds(feeds) -> dict:
    if feeds is None:
        return {}
    if not isinstance(feeds, Mapping):
        raise NBTError(f"feeds is a mapping, each lamp's cell to the cells "
                       f"that light it, not {feeds!r}")
    return {_cell(lamp, "a lamp's cell"): _cells(cells, "a lamp's feeds")
            for lamp, cells in feeds.items()}


def _side_faults(layout: _Layout, cell) -> list:
    found = []
    repeater = layout.kind(cell) == "repeater"
    for side in layout.beside(cell):
        near = _step(cell, side)
        if repeater:
            if layout.diode_into(cell, side):
                found.append(Fault("lock", cell, (
                    f"the repeater at {cell} is locked by the "
                    f"{layout.kind(near)} at {near}, which faces into its "
                    f"{side} side")))
            continue
        state = layout.states.get(near)
        if state is None or layout.diode_into(cell, side):
            continue
        # SignalGetter.getControlInputSignal: a block of redstone and dust by
        # their own name, whatever way the dust points, then any source by
        # its strong signal.
        if (state.name in (redstone.WIRE, "minecraft:redstone_block")
                or layout.gives(near, OPPOSITE[side], strong=True)):
            found.append(Fault("side", cell, (
                f"the comparator at {cell} reads {state} at {near}, its "
                f"{side} side, where only a diode facing in belongs")))
    return found


def _lamp_faults(layout: _Layout, lamp, feeds) -> list:
    found = []
    for side in SIDES:
        near = _step(lamp, side)
        if near in feeds:
            if not layout.signaling(near, OPPOSITE[side]):
                found.append(Fault("declared", lamp, (
                    f"the lamp at {lamp} is declared lit from {near}, where "
                    f"{layout.said(near)} gives it no signal")))
            continue
        if layout.gives(near, OPPOSITE[side]):
            found.append(Fault("lamp", lamp, (
                f"the lamp at {lamp} is lit by {layout.said(near)} at {near}, "
                f"{_where(side)} it, which is not declared its feed")))
            continue
        powering = layout.powering(near)
        if powering:
            found.append(Fault("lamp", lamp, (
                f"the lamp at {lamp} is lit by the block at {near}, "
                f"{_where(side)} it, which {layout.said(powering[0])} at "
                f"{powering[0]} powers, and which is not declared its feed")))
    for near in feeds:
        if all(_step(lamp, side) != near for side in SIDES):
            found.append(Fault("declared", lamp, (
                f"the lamp at {lamp} is declared lit from {near}, which is "
                f"not beside it")))
    return found


def _where(side: str) -> str:
    return {"down": "under", "up": "over"}.get(side, f"{side} of")


def faults(parts, *, outputs=(), feeds=None) -> tuple:
    """What in ``parts`` breaks the rules a layout with no dust keeps: a
    tuple of :class:`Fault`, in cell order, empty where nothing does.

    ``parts`` is a :class:`~.circuit.Circuit`, some
    :class:`~.parts.Part`\\ s or a mapping whose values are; its cells are the
    circuit's own, whether it is placed or not. The kinds:

    * ``"positional"``: dust, a piston, its arm or a moving piston, whose
      updates run in an order the site fixes;
    * ``"footing"``: a repeater or a comparator with no rigid top under it,
      or a torch or a lever with nothing to hold it. The ground is no part,
      so a diode of the lowest level stands on a floor course or is named;
    * ``"lock"``: a diode facing into a repeater's side;
    * ``"side"``: at a comparator's side, anything the game reads there but
      a diode facing in -- dust, a block of redstone, a source whose strong
      signal points at the comparator. What it does not read passes: a plain
      block, powered or not, a torch, and a repeater that stands beside the
      side and faces another way;
    * ``"tap"``: a block that hands power on over a torch, which powers it,
      and which is not among ``outputs``, the cells declared to be a torch's
      output;
    * ``"lamp"``: beside, over or under a lamp, a block that could light it
      -- a lever, a torch, a diode facing in, or a block one of those can
      strongly power, another lamp among them -- and that is not among its
      declared feeds, ``feeds``, ``{lamp's cell: cells}``. What a torch or a
      lever is at rest does not matter: it can come on;
    * ``"declared"``: a declaration that no longer says anything -- an
      output with no torch under it, a feed that gives its lamp nothing or is
      not beside it, and a feed for a cell that holds no lamp.

    What a fault's block *could* do is read over every state it can come to
    (``redstone.output_sides``), and what cannot be said counts as a signal.
    An empty tuple says these rules find nothing, and nothing of what the
    layout computes.
    """
    layout = _Layout(parts)
    outputs = frozenset(_cells(outputs, "outputs"))
    feeds = _declared_feeds(feeds)
    found = []
    for cell in sorted(layout.states):
        state, kind = layout.states[cell], layout.kind(cell)
        if state.name in POSITIONAL_BLOCKS:
            found.append(Fault("positional", cell, (
                f"{state} at {cell}: what it moves is updated in an order the "
                f"site fixes")))
        if kind in _GIVES and redstone.survives(layout.view, cell) is not True:
            under = _step(cell, "down" if kind not in ("torch", "lever")
                          else layout.parts[cell].intent["on"])
            found.append(Fault("footing", cell, (
                f"the {kind} at {cell} has {layout.said(under)} at {under}, "
                f"which does not hold it")))
        if kind in ("repeater", "comparator"):
            found += _side_faults(layout, cell)
        elif kind == "torch":
            over = _step(cell, "up")
            if (layout.conducts(over) and over not in outputs
                    and cell not in feeds.get(over, ())):
                found.append(Fault("tap", over, (
                    f"the torch at {cell} powers {layout.said(over)} at "
                    f"{over}, over it, which is not declared its output")))
        elif kind == "lamp":
            found += _lamp_faults(layout, cell, feeds.get(cell, ()))
    for cell in sorted(outputs):
        under = _step(cell, "down")
        if not layout.conducts(cell) or layout.kind(under) != "torch":
            found.append(Fault("declared", cell, (
                f"{cell} is declared a torch's output, and holds "
                f"{layout.said(cell)} over {layout.said(under)}")))
    for cell in sorted(feeds):
        if layout.kind(cell) != "lamp":
            found.append(Fault("declared", cell, (
                f"{cell} is given feeds as a lamp, and holds "
                f"{layout.said(cell)}")))
    return tuple(sorted(found, key=lambda each: (each.cell, each.kind,
                                                 each.reason)))


# --------------------------------------------------------------------------
# Which element reads which
# --------------------------------------------------------------------------

class _Wired:
    """A layout of the kit's parts as elements reading elements: for each
    repeater, comparator, torch and lamp, the givers its reading is the
    strongest of, and a comparator's two sides' apart."""

    def __init__(self, what, asking: str):
        layout = self.layout = _Layout(what)
        self.rear: dict = {}
        self.sides: dict = {}
        self.readers: dict = {}
        for cell in sorted(layout.states):
            kind, state = layout.kind(cell), layout.states[cell]
            if kind not in _KIT:
                raise NBTError(f"{asking} follows repeaters, comparators, "
                               f"torches, levers, lamps and plain blocks, not "
                               f"{state} at {cell}")
            if kind == "block":
                how = mechanics(state.name, state.properties)
                if how.source or how.analog:
                    raise NBTError(f"{asking} does not follow {state} at "
                                   f"{cell}, which has a signal or a reading "
                                   f"of its own")
                continue
            if kind == "lever":
                continue
            if kind == "lamp":
                rear = tuple(giver for side in SIDES
                             for giver in layout.signaling(
                                 _step(cell, side), OPPOSITE[side]))
            else:
                back = (layout.parts[cell].intent["on"] if kind == "torch"
                        else layout.behind(cell))
                rear = layout.signaling(_step(cell, back), OPPOSITE[back])
            beside = ()
            if kind in ("repeater", "comparator"):
                into = [side for side in layout.beside(cell)
                        if layout.gives(_step(cell, side), OPPOSITE[side],
                                        strong=True)]
                if kind == "repeater" and any(layout.diode_into(cell, side)
                                              for side in into):
                    raise NBTError(f"{asking} does not follow a locked "
                                   f"repeater, and a diode faces into a side "
                                   f"of the one at {cell}")
                if kind == "comparator":
                    beside = tuple(_step(cell, side) for side in into)
            self.rear[cell] = tuple(dict.fromkeys(rear))
            self.sides[cell] = beside
            for giver in dict.fromkeys(rear + beside):
                self.readers.setdefault(giver, []).append(cell)

    def reads(self, cell) -> tuple:
        """The givers ``cell`` waits on: an element's, or a plain block's
        that hands power on."""
        if cell in self.rear:
            return tuple(dict.fromkeys(self.rear[cell] + self.sides[cell]))
        return self.layout.powering(cell)

    def ticks(self, cell) -> int:
        """The game ticks from a change of what ``cell`` reads to its own."""
        kind = self.layout.kind(cell)
        if kind == "repeater":
            return 2 * int(self.layout.states[cell].properties["delay"])
        return 2 if kind in _ELEMENTS else 0

    def reached(self, cells) -> set:
        """``cells`` and every element that reads one, or one that does."""
        found, waiting = set(cells), list(cells)
        while waiting:
            for reader in self.readers.get(waiting.pop(), ()):
                if reader not in found:
                    found.add(reader)
                    waiting.append(reader)
        return found

    def in_order(self, cells, asking: str) -> list:
        """``cells`` with every one after all it reads among them; refused
        where a loop leaves no such order."""
        inside = set(cells)
        left = {cell: sum(giver in inside for giver in self.reads(cell))
                for cell in sorted(inside)}
        ready = [cell for cell, count in left.items() if not count]
        order = []
        while ready:
            cell = ready.pop()
            order.append(cell)
            for reader in self.readers.get(cell, ()):
                if reader in inside:
                    left[reader] -= 1
                    if not left[reader]:
                        ready.append(reader)
        if len(order) < len(inside):
            loop = sorted(inside.difference(order))
            raise NBTError(f"{asking} follows no loop, and one runs through or "
                           f"into {', '.join(map(str, loop[:6]))}"
                           + (f" and {len(loop) - 6} more"
                              if len(loop) > 6 else ""))
        return order


# --------------------------------------------------------------------------
# The slowest way through
# --------------------------------------------------------------------------

class Longest(NamedTuple):
    """The slowest way :func:`longest` found."""

    #: Its game ticks: 2 a comparator or a torch, 2 for each of a repeater's
    #: delay, and none for a lamp, which lights at once -- it goes dark 4
    #: later, which is not counted here. How long a repeater slower than
    #: delay 1 can hold a pulse past it, :func:`longest` says.
    ticks: int
    #: The most repeaters, comparators and torches on any way, which where a
    #: repeater is slower than the rest may be another way than the slowest.
    #: Past :data:`SETTLED_ELEMENTS`, ``redstone.settle`` does not follow it.
    elements: int
    #: The cells of the slowest way, its source first: levers, repeaters,
    #: comparators, torches and the sink, never the blocks between them.
    path: tuple


def longest(circuit, sources, sinks) -> Longest:
    """The slowest way any signal takes from a cell of ``sources`` to one of
    ``sinks``: a :class:`Longest`, in ticks and in elements.

    ``circuit`` is a :class:`~.circuit.Circuit` or its parts, and the cells
    its own. A source is a lever, a repeater, a comparator or a torch, whose
    own delay is not counted; a sink is a lamp or one of those, whose own is,
    or a block that hands power on, reached when what powers it changes.

    It is the layout's and not a run's: a way counts whether or not any
    setting sends a signal down it, so something may never take so long.
    Where every repeater is at delay 1, as :func:`deck` draws them, nothing
    takes longer once the sources have changed in one tick, since no part of
    the kit gives a pulse under 2 ticks. A slower repeater can: it holds a
    pulse shorter than its delay for its whole delay (``DiodeBlock.tick``), so
    a hazard on a quicker way may end after the slowest signal has arrived, by
    up to ``2 * delay - 2`` ticks for each such repeater on a way, which is
    not counted here.

    ``NBTError`` for a part that is not a repeater, a comparator, a torch, a
    lever, a lamp or a plain block, for a locked repeater, for a loop on the
    way, and where no way runs from any source to any sink.
    """
    wired = _Wired(circuit, "longest")
    layout = wired.layout
    sources = _cells(sources, "sources")
    sinks = _cells(sinks, "sinks")
    for cell in sources:
        if layout.kind(cell) not in _GIVES:
            raise NBTError(f"a source is a lever, a repeater, a comparator or "
                           f"a torch, and {cell} holds {layout.said(cell)}")
    for cell in sinks:
        if cell not in wired.rear and not layout.conducts(cell):
            raise NBTError(f"a sink is a lamp, a repeater, a comparator, a "
                           f"torch or a block that hands power on, and {cell} "
                           f"holds {layout.said(cell)}")
    after = wired.reached(sources)
    # Only what lies on a way counts, so a loop off to one side is no matter.
    between, waiting = set(), list(sinks)
    seen = set(waiting)
    while waiting:
        cell = waiting.pop()
        if cell in after:
            between.add(cell)
        for giver in wired.reads(cell):
            if giver not in seen:
                seen.add(giver)
                waiting.append(giver)
    # For each cell on a way: the slowest ticks to it, the giver they came
    # by, and the most elements to it.
    slowest = {cell: (0, (), 0) for cell in sources}
    for cell in wired.in_order(between, "longest"):
        ticks, before, elements = slowest.get(cell, (-1, (), -1))
        for giver in wired.reads(cell):
            if giver not in slowest:
                continue
            taken, _before, count = slowest[giver]
            if taken + wired.ticks(cell) > ticks:
                ticks, before = taken + wired.ticks(cell), giver
            elements = max(elements,
                           count + (layout.kind(cell) in _ELEMENTS))
        slowest[cell] = (ticks, before, elements)
    found = {}
    for cell in sinks:
        if layout.kind(cell) == "block":
            ways = [slowest[giver] + (giver,) for giver in wired.reads(cell)
                    if giver in slowest]
            if ways:
                ticks, _before, _count, giver = max(
                    ways, key=lambda way: way[0])
                found[cell] = (ticks, giver, max(way[2] for way in ways))
        elif cell in slowest:
            found[cell] = slowest[cell]
    if not found:
        raise NBTError(f"no way runs from {sources} to {sinks}")
    last = max(sorted(found), key=lambda cell: found[cell][0])
    path = [last]
    step = found[last][1]
    while step != ():
        path.append(step)
        step = slowest[step][1]
    return Longest(found[last][0], max(way[2] for way in found.values()),
                   tuple(reversed(path)))


# --------------------------------------------------------------------------
# What a player sees
# --------------------------------------------------------------------------

#: A block's edge in the units :func:`sight` counts in: hundredths, so that
#: an eye 1.62 up and a quarter of a face are both whole.
_UNIT = 100

#: A standing player's eye over the floor (``Avatar.DEFAULT_EYE_HEIGHT``,
#: javap 26.4.1).
_EYE = 162

_QUARTERS = (25, 50, 75)


def _hides(state) -> bool:
    """Whether ``state`` is a full block nothing is seen through."""
    found = facts(state.name, state.properties)
    return found.sturdy == 63 and found.dampening == 15


def _crosses(eye, to, block) -> bool:
    """Whether the segment from ``eye`` to ``to`` meets the block at
    ``block``, its faces and edges counted, in whole numbers."""
    # The segment is eye + t (to - eye) for t = n / d in 0..1; keep the
    # latest it enters a slab and the earliest it leaves one.
    enter, leave = (0, 1), (1, 1)
    for axis in range(3):
        low = block[axis] * _UNIT
        high = low + _UNIT
        start, along = eye[axis], to[axis] - eye[axis]
        if along == 0:
            if not low <= start <= high:
                return False
            continue
        first, last = low - start, high - start
        if along < 0:
            first, last, along = -last, -first, -along
        if first * enter[1] > enter[0] * along:
            enter = (first, along)
        if last * leave[1] < leave[0] * along:
            leave = (last, along)
    return enter[0] * leave[1] <= leave[0] * enter[1]


def sight(circuit, stand, cell) -> bool:
    """Whether a player on ``stand`` sees the block at ``cell``: whether a
    straight line from the eye, 1.62 over the top of the floor block
    ``stand`` at its middle, reaches a face of ``cell`` and meets no full
    block of the circuit on the way.

    ``circuit`` is a :class:`~.circuit.Circuit` or its parts, the cells its
    own, and ``stand`` the floor block, as a port's is. Nine points are tried
    on each face turned toward the eye, at its quarters, and one seen is
    enough; a line that grazes a block's edge is taken as stopped by it. A
    full block with something seen through it -- glass -- stops nothing, and
    neither does what fills less than its cell: a repeater, a torch, a lever.
    What the world stands round the circuit is not read. ``NBTError`` where
    the circuit puts no block in ``cell``.
    """
    layout = _Layout(circuit)
    stand = _cell(stand, "a stand")
    cell = _cell(cell, "the cell looked at")
    if cell not in layout.states:
        raise NBTError(f"the circuit puts no block in {cell}, so there is "
                       f"nothing there to see")
    eye = (stand[0] * _UNIT + _UNIT // 2, (stand[1] + 1) * _UNIT + _EYE,
           stand[2] * _UNIT + _UNIT // 2)
    walls = [each for each, state in layout.states.items()
             if each != cell and _hides(state)]
    for axis in range(3):
        low = cell[axis] * _UNIT
        if eye[axis] < low:
            face = low
        elif eye[axis] > low + _UNIT:
            face = low + _UNIT
        else:
            continue
        across, along = (each for each in range(3) if each != axis)
        for a in _QUARTERS:
            for b in _QUARTERS:
                to = [0, 0, 0]
                to[axis] = face
                to[across] = cell[across] * _UNIT + a
                to[along] = cell[along] * _UNIT + b
                if not _stopped(eye, to, walls):
                    return True
    return False


def _stopped(eye, to, walls) -> bool:
    low = [min(eye[axis], to[axis]) // _UNIT - 1 for axis in range(3)]
    high = [max(eye[axis], to[axis]) // _UNIT for axis in range(3)]
    return any(low[0] <= wall[0] <= high[0] and low[1] <= wall[1] <= high[1]
               and low[2] <= wall[2] <= high[2] and _crosses(eye, to, wall)
               for wall in walls)


# --------------------------------------------------------------------------
# How often a torch goes out
# --------------------------------------------------------------------------

class Turnoffs(NamedTuple):
    """What :func:`turnoffs` counted."""

    #: For each torch's cell, the most times it goes out in any
    #: :data:`BURNOUT_TICKS` ticks. At :data:`BURNOUT` the game burns it out,
    #: which the replay does not follow, so past there the numbers are what
    #: it would do if it did not burn.
    most: dict
    #: The steps of the script, counted from 0, that ended with a tick still
    #: to come, so what stood then was not where the circuit settles.
    unsettled: tuple

    @property
    def worst(self) -> int:
        """The most of any torch, 0 where there is none."""
        return max(self.most.values(), default=0)


class _Replay:
    """The kit's parts run tick by tick from the states they are laid in."""

    def __init__(self, wired: _Wired):
        self.wired = wired
        self.now = 0
        self.on: dict = {}
        self.out: dict = {}
        self.offs: dict = {}
        self._queue: list = []
        self._waiting: set = set()
        self._due: set = set()
        self._order = 0
        layout = wired.layout
        for cell, part in layout.parts.items():
            if part.kind == "block":
                continue
            said = layout.states[cell].properties
            self.on[cell] = said.get("lit", said.get("powered")) == "true"
            if part.kind == "comparator":
                self.out[cell] = part.intent["output"]
            elif part.kind == "torch":
                self.offs[cell] = []

    # -- what each reads -----------------------------------------------------

    def _signal(self, cell) -> int:
        return self.out.get(cell, 15) if self.on[cell] else 0

    def _strongest(self, cells) -> int:
        return max(map(self._signal, cells), default=0)

    def _comparator(self, cell) -> tuple:
        """``calculateOutputSignal`` and ``shouldTurnOn``."""
        rear = self._strongest(self.wired.rear[cell])
        side = self._strongest(self.wired.sides[cell])
        subtracts = (self.wired.layout.states[cell].properties["mode"]
                     == "subtract")
        if not rear or side > rear:
            return 0, False
        return rear - side if subtracts else rear, rear > side or not subtracts

    # -- its ticks -----------------------------------------------------------

    def _schedule(self, cell, delay: int, priority: int) -> None:
        if cell not in self._waiting:
            self._waiting.add(cell)
            self._order += 1
            heapq.heappush(self._queue, (self.now + delay, priority,
                                         self._order, cell))

    def _ahead(self, cell) -> bool:
        """``DiodeBlock.shouldPrioritize``: a diode in front that faces any
        way but back at this one."""
        layout = self.wired.layout
        gives = OPPOSITE[layout.behind(cell)]
        near = _step(cell, gives)
        return (layout.kind(near) in ("repeater", "comparator")
                and layout.behind(near) != gives)

    def _update(self, cell) -> None:
        """A neighbor update of the element at ``cell``."""
        kind, on = self.wired.layout.kind(cell), self.on[cell]
        if kind == "lamp":
            if on != bool(self._strongest(self.wired.rear[cell])):
                if on:
                    self._schedule(cell, _LAMP_TICKS, _NORMAL)
                else:
                    self.on[cell] = True
            return
        if cell in self._due:       # willTickThisTick
            return
        if kind == "torch":
            if on == bool(self._strongest(self.wired.rear[cell])):
                self._schedule(cell, 2, _NORMAL)
        elif kind == "repeater":
            if on != bool(self._strongest(self.wired.rear[cell])):
                self._schedule(cell, self.wired.ticks(cell),
                               _EXTREMELY_HIGH if self._ahead(cell)
                               else _VERY_HIGH if on else _HIGH)
        elif (self.out[cell], on) != self._comparator(cell):
            self._schedule(cell, 2, _HIGH if self._ahead(cell) else _NORMAL)

    def _tick(self, cell) -> None:
        """The scheduled tick of the element at ``cell``."""
        kind, on = self.wired.layout.kind(cell), self.on[cell]
        if kind == "comparator":
            output, turns_on = self._comparator(cell)
            moved = output != self.out[cell]
            self.out[cell] = output
            if (not moved and self.wired.layout.states[cell]
                    .properties["mode"] == "subtract"):
                return
            self.on[cell] = turns_on
            self._told(cell)
            return
        fed = bool(self._strongest(self.wired.rear[cell]))
        if kind == "lamp":
            if on and not fed:
                self.on[cell] = False
        elif kind == "torch":
            if on == fed:
                self.on[cell] = not on
                if on:
                    self.offs[cell].append(self.now)
                self._told(cell)
        elif on and not fed:
            self.on[cell] = False
            self._told(cell)
        elif not on:
            # A pulse gone before the repeater came on is still passed on.
            self.on[cell] = True
            self._told(cell)
            if not fed:
                self._schedule(cell, self.wired.ticks(cell), _VERY_HIGH)

    def _told(self, cell) -> None:
        for reader in self.wired.readers.get(cell, ()):
            self._update(reader)

    # -- running it ----------------------------------------------------------

    @property
    def pending(self) -> bool:
        return bool(self._queue)

    def throw(self, lever) -> None:
        self.on[lever] = not self.on[lever]
        self._told(lever)

    def run(self, until: int | None) -> None:
        """Every tick to ``until``, or with None until none is to come."""
        while self._queue and (until is None or self._queue[0][0] <= until):
            self.now = self._queue[0][0]
            each = []
            while self._queue and self._queue[0][0] == self.now:
                each.append(heapq.heappop(self._queue)[3])
            self._due = set(each)
            self._waiting.difference_update(each)
            for cell in each:
                self._due.discard(cell)
                self._tick(cell)
        if until is not None:
            self.now = until


def _held_to_the_settle(replay: _Replay, levers: dict, known: dict) -> None:
    """Hold what the replay left to where ``redstone.settle`` brings the
    layout with the levers as they now stand."""
    layout = replay.wired.layout
    thrown = tuple(lever for lever, laid in levers.items()
                   if replay.on[lever] != laid)
    settled = known.get(thrown)
    if settled is None:
        found = redstone.settle(layout.view, tuple(layout.states), forced={
            lever: redstone.worked(layout.states[lever]) for lever in thrown})
        settled = known[thrown] = (found.states, dict(found.outputs))
    states, outputs = settled
    for cell, on in replay.on.items():
        state = states[cell]
        if isinstance(state, Unknown):
            raise NBTError(f"the replay is held to where the circuit settles, "
                           f"and {cell} cannot be said: {state.reason}")
        said = state.properties
        if on != (said.get("lit", said.get("powered")) == "true") \
                or replay.out.get(cell, 0) != outputs.get(cell, 0):
            what = (f"on at {replay.out[cell]}" if on and cell in replay.out
                    else "on" if on else "off")
            raise NBTError(f"the {layout.kind(cell)} at {cell} is left {what} "
                           f"by the replay with "
                           f"{_thrown_words(thrown)}, where the circuit "
                           f"settles it to {state}"
                           + (f" at {outputs[cell]}" if cell in outputs
                              else ""))


def _thrown_words(thrown) -> str:
    return (f"the levers at {', '.join(map(str, thrown))} thrown" if thrown
            else "no lever thrown")


def turnoffs(circuit, script) -> Turnoffs:
    """How often each torch of ``circuit`` goes out over ``script``: a
    :class:`Turnoffs`, by a tick-by-tick replay of the parts' own delays.

    ``circuit`` is a :class:`~.circuit.Circuit` or its parts, laid at rest,
    the cells its own. ``script`` is a sequence of steps, each ``(levers,
    ticks)``: the cells of the levers thrown, all in one tick, and the game
    ticks waited after them. After the last step the replay goes on until no
    tick is to come, and what goes out then counts as well.

    The replay is the game's rules for a repeater, a comparator, a torch and
    a lamp (javap 26.4.1): a change schedules what reads it 2 ticks on, 2 for
    each of a repeater's delay, 4 for a lamp going dark; ticks due together
    run by the game's priorities and then in the order they were scheduled;
    and a repeater passes on a pulse shorter than itself. It is a model and
    never the game: two updates sent in one tick are taken in cell order,
    which is not the game's, and a torch never burns out in it. So it is held
    to ``redstone.settle`` as laid, at the end of every step where no tick is
    to come, and after the last, and refuses where the two differ; a step
    that ends before the circuit has settled is named in ``unsettled``, and
    is held to nothing.

    ``NBTError`` for a part, a lock or a loop :func:`longest` would refuse,
    for a circuit that is not laid at rest, for a step that is no pair of a
    collection of cells and a whole number, and for a cell that holds no
    lever.
    """
    wired = _Wired(circuit, "turnoffs")
    wired.in_order(wired.rear, "turnoffs")
    layout = wired.layout
    steps = []
    for index, step in enumerate(script):
        try:
            throws, ticks = step
        except (TypeError, ValueError):
            raise NBTError(f"step {index} of the script is {step!r}, not the "
                           f"levers thrown and the ticks waited") from None
        throws = _cells(throws, f"step {index}'s levers")
        if isinstance(ticks, bool) or not isinstance(ticks, int) or ticks < 0:
            raise NBTError(f"step {index} of the script waits {ticks!r}: a "
                           f"wait is a whole number of ticks, 0 or more")
        for cell in throws:
            if layout.kind(cell) != "lever":
                raise NBTError(f"step {index} of the script throws {cell}, "
                               f"which holds {layout.said(cell)} and no lever")
        steps.append((throws, ticks))
    replay = _Replay(wired)
    levers = {cell: replay.on[cell] for cell in sorted(replay.on)
              if layout.kind(cell) == "lever"}
    known: dict = {}
    _held_to_the_settle(replay, levers, known)
    unsettled = []
    for index, (throws, ticks) in enumerate(steps):
        for lever in throws:
            replay.throw(lever)
        replay.run(replay.now + ticks)
        if replay.pending:
            unsettled.append(index)
        else:
            _held_to_the_settle(replay, levers, known)
    replay.run(None)
    _held_to_the_settle(replay, levers, known)
    return Turnoffs({cell: _most_within(offs)
                     for cell, offs in sorted(replay.offs.items())},
                    tuple(unsettled))


def _most_within(offs) -> int:
    """The most of the ticks ``offs`` within :data:`BURNOUT_TICKS` of the
    last of them."""
    most = first = 0
    for index, when in enumerate(offs):
        while when - offs[first] > BURNOUT_TICKS:
            first += 1
        most = max(most, index - first + 1)
    return most
