"""Random-access memory: four words of four bits, family ``rams``.

One rule stands here, :class:`Ram`, which answers the catalog's row
"memory cells, T flip-flop arrays, RAM" for its RAM: four words of four
bits, two address levers, four data levers, a write button and four lamps
that show the word the address levers name. Each bit is a locked repeater;
a word unlocks only while the write button is held and its address is set;
a torch a bit gates the read.

**Where the design came from.** The later track's sixth group (its design,
section 4.3 and appendix A): the mechanisms are standard ones -- a
repeater locked by a diode facing into its side holds what it last read
(``RepeaterBlock.isLocked``), and a redstone torch is a NOR of the block it
stands on (javap 26.3) -- described on the Minecraft Wiki's pages for the
repeater and in its memory-circuit tutorials. The layout is our own,
drawn from the game's facts and not copied from any grid, and was drawn
whole as a generator, which this module promotes cell for cell: the
circuit less the stands its ports add is the generator's layout. Its
static settles are this module's tests; the game's verdicts are the
``rams`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from .casing import keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Press,
    Scenario,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)

__all__ = ["Ram"]

#: The rule's name, as its refusals say it.
_RULE = "Ram"

#: The circuit's name, and its twin's.
_NAME = "ram"
_TWIN_NAME = "ram, a lock repeater turned round"

#: The casing role of every casing cell (``casing.ROLES``): what dust lies
#: on, what a repeater, a torch and the button stand or hang on, and the
#: blocks the torches read.
_ROLE = "line"

#: The rule's own rows for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("each bit's torch reads the block its latch's dust and "
                    "its word's not-selected stub point into, and each "
                    "address inverter the block its line points into, so "
                    "the casing must conduct")
_READ_AS_ITSELF = ("a comparator reads an analog signal of it: the RAM holds "
                   "no comparator, but it is held to the same rows as its "
                   "group's other rules, so one casing serves all four")

#: The button the RAM is written by.
_BUTTON = "minecraft:stone_button"

#: The one size built: four words of four bits.
WORDS = 4
BITS = 4

#: The pitch of the bit columns along ``across`` and of the word slots along
#: ``out``.
PITCH = 6

#: The word each slot holds, slot 0 at the back: a Gray order from the
#: front, slot 3 at the front holding word 0, so ``a1`` needs one inverter
#: along its line and ``a0`` two.
SLOT_WORD = MappingProxyType({3: 0, 2: 1, 1: 3, 0: 2})
WORD_SLOT = MappingProxyType({word: slot for slot, word in SLOT_WORD.items()})

#: The last row, along ``out``, of the two bus decks.
FRONT = PITCH * (WORDS - 1) + 3

#: The ``across`` of the address strip's columns: ``a0``'s line, ``a1``'s
#: line over the decode blocks, and the not-writing bus.
_XA0, _XA1, _XNW = -9, -7, -3

#: The levers and the button, local cells.
A0 = (_XA0, 0, FRONT + 1)
A1 = (_XA1, 0, FRONT + 2)
BUTTON = (_XNW, 1, FRONT + 2)

#: The four data patterns the scenario stores at addresses 0 to 3.
PATTERNS = (0b0101, 0b1010, 0b0011, 0b1100)

#: The data the scenario moves its levers to before it reads back.
RECALL_DATA = 0b1001

#: The twin's cell: slot 3 (word 0), bit column 1 (``d2``).
TWIN = (3, 1)

#: How long a stone button holds, in game ticks (``ButtonBlock``).
HOLD = 20

#: How long a lamp takes to go dark once its power ends, in game ticks: it
#: goes dark on a tick scheduled 4 on.
DARK = 4

#: How long every read of the scenario waits after an address or data
#: lever, and after the write button: what :func:`arithmetic` works out of
#: the layout, held to these figures by the tests.
SETTLE = 24
WRITE = 40


def column(bit: int) -> int:
    """The ``across`` of bit column ``bit``, 0 the high bit ``d3``."""
    return PITCH * bit


def slot_out(slot: int) -> int:
    """The ``out`` of word slot ``slot``'s latch row, 0 at the back."""
    return PITCH * slot


def data_lever(bit: int) -> tuple:
    """Bit column ``bit``'s data lever."""
    return (column(bit), 0, FRONT + 3)


def lamp(bit: int) -> tuple:
    """Bit column ``bit``'s lamp."""
    return (column(bit) + 4, 2, FRONT + 4)


def latch(slot: int, bit: int) -> tuple:
    """The latch ``L`` of slot ``slot``, bit column ``bit``: a repeater
    toward east, written locked."""
    return (column(bit) + 2, 0, slot_out(slot))


def lock(slot: int, bit: int) -> tuple:
    """The lock repeater ``K`` facing into that latch's side, toward
    north."""
    return (column(bit) + 2, 0, slot_out(slot) + 1)


def gate(slot: int, bit: int) -> tuple:
    """The torch ``T`` standing on that bit's block ``B``: lit only where
    the word is selected and the latch is off."""
    return (column(bit) + 4, 1, slot_out(slot))


#: The ports by name: each a lever's or the button's local cell.
PORTS = MappingProxyType({
    "a0": A0, "a1": A1,
    **{f"d{BITS - 1 - bit}": data_lever(bit) for bit in range(BITS)},
    "write": BUTTON})

#: The lamps by name, ``q3`` over the high bit to ``q0``.
LAMPS = MappingProxyType({f"q{BITS - 1 - bit}": lamp(bit)
                          for bit in range(BITS)})

#: Each port's stand: the floor block south of its lever or button.
STANDS = MappingProxyType({name: (cell[0], -1, cell[2] + 1)
                           for name, cell in PORTS.items()})

#: The floor block a player comes from: one beyond the data levers'
#: stands, outside the box.
DOORSTEP = (0, -1, FRONT + 5)


def _bits(value: int) -> list:
    """``value``'s four bits, column 0 (the high bit) first."""
    return [bool(value >> (BITS - 1 - bit) & 1) for bit in range(BITS)]


def _layout(casing: BlockState, words, addr: int, data: int,
            twin: bool) -> list:
    """The parts of the RAM holding ``words`` (``words[w]`` the value at
    address ``w``), its address levers at ``addr`` and its data levers at
    ``data``, nothing being written, and its stands; the twin's two parts
    where ``twin``. Every rest state of a torch, a repeater, a lever and a
    lamp is worked out here from those; the circuit settles its dust."""
    a1, a0 = bool(addr & 2), bool(addr & 1)
    d = _bits(data)
    stored = {(slot, bit): _bits(words[SLOT_WORD[slot]])[bit]
              for slot in range(WORDS) for bit in range(BITS)}
    # Each slot's decode: a1's line reaches its decode block uninverted at
    # the two front slots and inverted behind the torch at the back two; a0's
    # line uninverted at slot 3, once inverted at slots 1 and 2, twice at
    # slot 0. A slot is not selected while either reaches its block.
    lit1 = {3: a1, 2: a1, 1: not a1, 0: not a1}
    lit0 = {3: a0, 2: not a0, 1: not a0, 0: a0}
    not_selected = {slot: lit1[slot] or lit0[slot] for slot in range(WORDS)}
    parts, floor, cased = [], set(), set()

    def low(part):
        """A part on the floor deck, with the floor course under it."""
        x, _, z = part.at
        floor.add((x, -1, z))
        parts.append(part)

    # -- the word strip: address a0, a lower column, two inverters --------
    low(Part.lever(A0, on="down", powered=a0))
    for z in (list(range(14, FRONT + 1)) + list(range(2, 12)) + [-1, -2]):
        low(Part.dust((_XA0, 0, z)))
    for block_z, lit in ((13, not a0), (1, a0)):
        cased.add((_XA0, 0, block_z))
        floor.add((_XA0, -1, block_z))
        low(Part.torch((_XA0, 0, block_z - 1), on="south", lit=lit))
    # -- address a1: a raised line over the decode blocks, one inverter ---
    low(Part.lever(A1, on="down", powered=a1))
    low(Part.dust((_XA1, 0, FRONT + 1)))
    for z in range(-2, FRONT + 1):
        cased.add((_XA1, 0, z))
        floor.add((_XA1, -1, z))
    for z in list(range(8, FRONT + 1)) + list(range(-2, 6)):
        parts.append(Part.dust((_XA1, 1, z)))
    cased.add((_XA1, 1, 7))
    parts.append(Part.torch((_XA1, 1, 6), on="south", lit=not a1))
    # -- write: the button's block, its torch, the not-writing bus --------
    cased.add((_XNW, 0, FRONT + 1))
    cased.add((_XNW, 1, FRONT + 1))
    parts.append(Part.button(BUTTON, on="north", block=_BUTTON))
    parts.append(Part.torch((_XNW, 2, FRONT + 1), on="down", lit=True))
    for z in range(0, FRONT + 1):
        cased.add((_XNW, 1, z))
        if z == 10:
            parts.append(Part.repeater((_XNW, 2, z), toward="north",
                                       powered=True))
        else:
            parts.append(Part.dust((_XNW, 2, z)))
    # -- each word slot: its lines and its four cells ---------------------
    for slot in range(WORDS):
        out = slot_out(slot)
        low(Part.dust((_XA0 + 1, 0, out - 2)))          # a0's stub into D
        cased.add((_XA0 + 1, 1, out - 2))                # its lid
        low(Part.repeater((_XA1 + 1, 0, out - 2), toward="east",
                          powered=not_selected[slot]))   # Rn
        for z in range(out - 2, out + 3):                # the branch to Rl
            low(Part.dust((-5, 0, z)))
        low(Part.repeater((-4, 0, out + 2), toward="east",
                          powered=not_selected[slot]))   # Rl
        cased.add((-2, 0, out))                          # the write tap
        floor.add((-2, -1, out))
        parts.append(Part.dust((-2, 1, out)))
        low(Part.repeater((-2, 0, out + 1), toward="south",
                          powered=True))                 # Rw
        for x in range(-4, column(BITS - 1) + 5):        # not-selected line
            if x == 9:
                low(Part.repeater((x, 0, out - 2), toward="east",
                                  powered=not_selected[slot]))
            else:
                low(Part.dust((x, 0, out - 2)))
        for x in range(-3, column(BITS - 1) + 3):        # lock line
            if x == 11:
                low(Part.repeater((x, 0, out + 2), toward="east",
                                  powered=True))
            else:
                low(Part.dust((x, 0, out + 2)))
        for bit in range(BITS):
            x = column(bit)
            cased.add((x + 1, 0, out))
            floor.add((x + 1, -1, out))
            parts.append(Part.dust((x + 1, 1, out)))     # the data tap
            if twin and (slot, bit) == TWIN:
                low(Part.repeater(latch(slot, bit), toward="east",
                                  powered=stored[slot, bit], locked=False))
                low(Part.repeater(lock(slot, bit), toward="south",
                                  powered=False))
            else:
                low(Part.repeater(latch(slot, bit), toward="east",
                                  powered=stored[slot, bit], locked=True))
                low(Part.repeater(lock(slot, bit), toward="north",
                                  powered=True))
            low(Part.dust((x + 3, 0, out)))               # L's own dust
            cased.add((x + 4, 0, out))                    # B
            floor.add((x + 4, -1, out))
            parts.append(Part.torch(
                gate(slot, bit), on="down",
                lit=not (stored[slot, bit] or not_selected[slot])))
            low(Part.dust((x + 4, 0, out - 1)))           # the stub into B
    # -- the front: each bit's buses, lever and lamp ----------------------
    for bit in range(BITS):
        x = column(bit)
        shows_zero = {slot: not (stored[slot, bit] or not_selected[slot])
                      for slot in range(WORDS)}
        low(Part.lever(data_lever(bit), on="down", powered=d[bit]))
        low(Part.dust((x, 0, FRONT + 2)))
        cased.add((x, 0, FRONT + 1))
        floor.add((x, -1, FRONT + 1))
        parts.append(Part.dust((x, 1, FRONT + 1)))
        for z in range(0, FRONT + 1):                     # the data bus
            cased.add((x, 1, z))
            if z == 10:
                parts.append(Part.repeater((x, 2, z), toward="north",
                                           powered=d[bit]))
            else:
                parts.append(Part.dust((x, 2, z)))
        for z in range(0, FRONT + 1):                     # the read bus
            cased.add((x + 4, 2, z))
            if z == 11:
                parts.append(Part.repeater(
                    (x + 4, 3, z), toward="south",
                    powered=shows_zero[0] or shows_zero[1]))
            else:
                parts.append(Part.dust((x + 4, 3, z)))
        cased.add((x + 4, 1, FRONT + 1))
        parts.append(Part.dust((x + 4, 2, FRONT + 1)))
        cased.add((x + 4, 0, FRONT + 2))
        floor.add((x + 4, -1, FRONT + 2))
        parts.append(Part.dust((x + 4, 1, FRONT + 2)))
        low(Part.dust((x + 4, 0, FRONT + 3)))
        cased.add((x + 4, 0, FRONT + 4))
        floor.add((x + 4, -1, FRONT + 4))
        shows = not any(shows_zero.values())
        parts.append(Part.torch((x + 4, 1, FRONT + 4), on="down",
                                lit=shows))
        parts.append(Part.lamp(lamp(bit), lit=shows))
    # -- the stands: floor course where a player stands at each port ------
    floor.update(STANDS.values())
    taken = {part.at for part in parts}
    for cell in sorted((cased | floor) - taken):
        parts.append(Part.block(cell, casing, casing=_ROLE))
    return parts


def _made(casing: BlockState, words, addr: int, data: int, twin: bool,
          name: str) -> Circuit:
    """The RAM as :func:`_layout` lays it, with its ports and its one net."""
    ports = [Port(port, cell, "south", HAND, stand=STANDS[port])
             for port, cell in PORTS.items()]
    nets = [Net("write", (BUTTON,), tuple(LAMPS.values()))]
    return Circuit(_layout(casing, words, addr, data, twin), name=name,
                   ports=ports, nets=nets)


# -- the walk -----------------------------------------------------------------

_SIDES = MappingProxyType({"north": (0, 0, -1), "south": (0, 0, 1),
                           "east": (1, 0, 0), "west": (-1, 0, 0)})
_OPPOSITE = MappingProxyType({"north": "south", "south": "north",
                              "east": "west", "west": "east"})
_AROUND = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0),
           (0, -1, 0))
_UP, _DOWN = (0, 1, 0), (0, -1, 0)

#: The parts of a signal, by id less its namespace: every other block is a
#: block the signal passes through.
_SIGNAL = frozenset({"redstone_wire", "redstone_torch", "redstone_wall_torch",
                     "repeater", "lever", "redstone_lamp"})


def _plus(a: tuple, b: tuple) -> tuple:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _feeds(blocks) -> dict:
    """``{cell: cells}``: for each lever, button, torch and repeater of
    ``blocks``, the torches, repeaters and lamps its output reaches with no
    delay between -- through the dust as the game's wire joins it (one
    level up or down, unless a block stands over the lower dust), into each
    block a dust lies on or points into, from a powered block into the
    torch on it or hung on it, the repeater reading it from behind and the
    lamp beside it, and from a block a torch, a lever, a button or a
    repeater powers strongly into the dust beside it. A lock is no input:
    a diode facing into a repeater's side locks it and passes it nothing."""
    kind = {}
    for cell, state in blocks.items():
        word = state.name.split(":", 1)[1]
        kind[cell] = "button" if word.endswith("_button") else word

    def dust(cell):
        return kind.get(cell) == "redstone_wire"

    def block(cell):
        return cell in kind and kind[cell] not in _SIGNAL \
            and kind[cell] != "button"

    def facing(cell):
        return blocks[cell].properties["facing"]

    def support(cell):
        """The block a torch, a lever or a button stands or hangs on."""
        what = kind[cell]
        if what == "redstone_torch":
            return _plus(cell, _DOWN)
        if what in ("lever", "button"):
            face = blocks[cell].properties["face"]
            if face == "floor":
                return _plus(cell, _DOWN)
            if face == "ceiling":
                return _plus(cell, _UP)
        return _plus(cell, _SIDES[_OPPOSITE[facing(cell)]])

    def reads(diode, cell):
        return _plus(diode, _SIDES[facing(diode)]) == cell

    def links(cell):
        found = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (0, 1, -1):
                other = (cell[0] + dx, cell[1] + dy, cell[2] + dz)
                if not dust(other):
                    continue
                if dy and block(_plus(cell if dy > 0 else other, _UP)):
                    continue
                found.append(other)
        return found

    def reached(source):
        todo, found, seen = [], set(), set()
        what = kind[source]
        if what == "repeater":
            ahead = _plus(source, _SIDES[_OPPOSITE[facing(source)]])
            todo += [("strong", ahead), ("dust", ahead)]
        else:
            held = support(source)
            todo.append(("strong", held if what in ("lever", "button")
                         else _plus(source, _UP)))
            for step in _AROUND:
                cell = _plus(source, step)
                if cell == held or (what == "redstone_torch"
                                    and step == _DOWN):
                    continue
                todo.append(("dust", cell))
                if kind.get(cell) == "redstone_lamp":
                    found.add(cell)
        while todo:
            how, cell = todo.pop()
            if (how, cell) in seen:
                continue
            seen.add((how, cell))
            if how == "dust":
                if not dust(cell):
                    continue
                todo += [("dust", other) for other in links(cell)]
                into = [_plus(cell, _DOWN)] + [
                    _plus(cell, step) for side, step in _SIDES.items()
                    if blocks[cell].properties.get(side, "none") != "none"]
                for other in into:
                    if block(other):
                        todo.append(("weak", other))
                    elif kind.get(other) == "repeater" and reads(other, cell):
                        found.add(other)
                    elif kind.get(other) == "redstone_lamp":
                        found.add(other)
                continue
            if kind.get(cell) == "redstone_lamp":
                found.add(cell)
                continue
            if not block(cell):
                continue
            above = _plus(cell, _UP)
            if kind.get(above) == "redstone_torch":
                found.add(above)
            for step in _AROUND:
                other = _plus(cell, step)
                if kind.get(other) == "redstone_wall_torch" \
                        and support(other) == cell:
                    found.add(other)
                if kind.get(other) == "repeater" and reads(other, cell):
                    found.add(other)
                if kind.get(other) == "redstone_lamp":
                    found.add(other)
                if how == "strong" and dust(other):
                    todo.append(("dust", other))
        found.discard(source)
        return found

    return {cell: reached(cell) for cell, what in kind.items()
            if what in ("lever", "button", "redstone_torch",
                        "redstone_wall_torch", "repeater")}


def _delay(state: BlockState) -> int:
    """The game ticks a part of a signal takes to pass a change on: 2 a
    torch, 2 a delay step of a repeater, 0 anything else."""
    word = state.name.split(":", 1)[1]
    if word in ("redstone_torch", "redstone_wall_torch"):
        return 2
    if word == "repeater":
        return 2 * int(state.properties["delay"])
    return 0


def _longest(blocks, feeds, sources, ends) -> int:
    """The most game ticks from any of ``sources`` to any of ``ends`` along
    ``feeds``, each part on the way counted by :func:`_delay` -- an end's
    own included, a source's not -- or -1 where no end is reached.
    ``NBTError`` for a loop."""
    ends = frozenset(ends)
    memo = {}

    def depth(cell, path):
        if cell in ends:
            return _delay(blocks[cell])
        if cell in memo:
            return memo[cell]
        if cell in path:
            raise NBTError(f"{_RULE}'s walk meets a loop through {cell}")
        best = -1
        for other in feeds.get(cell, ()):
            best = max(best, depth(other, path | {cell}))
        memo[cell] = -1 if best < 0 else best + _delay(blocks[cell])
        return memo[cell]

    best = -1
    for source in sources:
        reach = [depth(other, frozenset({source}))
                 for other in feeds.get(source, ())]
        best = max([best] + reach)
    return best


def _margin(ticks: int) -> int:
    """``ticks`` and a third again, rounded up to a whole tick.

    This is no fact of the game's: the design gives :data:`SETTLE` 24 and
    :data:`WRITE` 40 with no formula, and a third again of the walked
    bounds, 18 and 30, is the rule that restates both. Any slack through
    those two points would do as well; what holds the figures is the game
    runs, which read at 24 and 40 and passed."""
    return ticks + -(-ticks // 3)


@lru_cache(maxsize=None)
def arithmetic() -> MappingProxyType:
    """The RAM's arithmetic, walked over the rule's own layout on stone
    (:func:`_feeds`), in game ticks:

    * ``longest``, the most from an address or a data lever to a lamp --
      for one, ``a0`` at the back slot: its two inverters, ``Rn``, the
      not-selected line's repeater, the bit's torch ``T``, the read bus's
      repeater and the lamp's torch, 14;
    * ``relock``, the most from the write button to a lock repeater ``K``:
      the button's torch, the not-writing bus's repeater, ``Rw``, the lock
      line's repeater and ``K``, 10;
    * ``latched``, the most from a latch ``L`` turning to a lamp: ``L``,
      ``T``, the read repeater and the lamp's torch, 8;
    * ``settle``, a lever's longest and :data:`DARK` for a lamp going
      dark, and a third again: 24;
    * ``write``, the later of the release relocking every word
      (:data:`HOLD` and ``relock``) and a latch's new value reaching a
      lamp (``relock``, ``latched`` and ``DARK``), and a third again: 40.

    So a press at ``t`` has the farthest latch unlocked by ``t + 10``, its
    data taken at ``t + 12``, and every word locked again by ``t + 30``;
    address and data must stand still from the press until then.

    ``longest``, ``relock`` and ``latched`` are the walk's; the third again
    on ``settle`` and ``write`` is :func:`_margin`'s slack, which restates
    the design's figures rather than deriving them, and the game runs at 24
    and 40 are their proof. Built once a process."""
    blocks = _made(_kept_casing("minecraft:stone"), (0,) * WORDS, 0, 0,
                   False, _NAME).blocks
    feeds = _feeds(blocks)
    levers = [A0, A1] + [data_lever(bit) for bit in range(BITS)]
    lamps = list(LAMPS.values())
    locks = [lock(slot, bit) for slot in range(WORDS) for bit in range(BITS)]
    latches = [latch(slot, bit) for slot in range(WORDS)
               for bit in range(BITS)]
    longest = _longest(blocks, feeds, levers, lamps)
    relock = _longest(blocks, feeds, [BUTTON], locks)
    latched = (_longest(blocks, feeds, latches, lamps)
               + _delay(blocks[latches[0]]))
    return MappingProxyType({
        "longest": longest, "relock": relock, "latched": latched,
        "settle": _margin(longest + DARK),
        "write": _margin(max(HOLD + relock, relock + latched + DARK))})


# -- the rule -----------------------------------------------------------------


class Ram:
    """Four words of four bits: two address levers, four data levers, a
    write button and four lamps showing the word the address levers name --
    the catalog's "memory cells, T flip-flop arrays, RAM" for its RAM.

    ``words`` and ``bits`` are 4 and 4, the one size built; any other is
    refused by name. ``casing`` names the block of every casing cell --
    the floor course, what the dust lies on, what the repeaters, the
    torches and the button stand or hang on, and the blocks the torches
    read: an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, always named, since a machine has no material default,
    and kept as its canonical state less what a block update derives. It
    must play the role ``line`` (:mod:`.casing`), conduct, and be no block
    a comparator reads an analog signal of. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused. The button,
    stone, is the mechanism's, not a material.

    **The plan**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    floor course under every floor-deck part. Bit columns along across at a
    pitch of 6 (``X = 6 b``, column 0 the high bit ``d3``), word slots
    along out at a pitch of 6 (``Z = 6 s``), the front at ``+out``. The
    slots hold words 2, 3, 1, 0 from the back (:data:`SLOT_WORD`). Three
    decks: the word lines on the floor (``up=0``), the data buses at
    ``up=2`` on casing at ``up=1``, the read buses at ``up=3`` on casing at
    ``up=2``. :data:`FRONT`, 21, is the last row of the bus decks.

    **One cell**, slot ``s``, bit ``b``:

    ============================================  =========================
    cell                                          part
    ============================================  =========================
    ``(X, 2, z)`` on casing ``(X, 1, z)``,        the bit's data bus, a
    ``z`` 0..21                                   repeater toward north at
                                                  ``z=10``
    ``(X+1, 1, Z)`` on casing ``(X+1, 0, Z)``     the data tap: dust joined
                                                  to the bus a level up,
                                                  standing on the block
                                                  behind the latch
    ``(X+2, 0, Z)``                               latch ``L``, a repeater
                                                  toward east, written
                                                  locked (:func:`latch`)
    ``(X+2, 0, Z+1)``                             lock repeater ``K``
                                                  toward north, into
                                                  ``L``'s side; behind it
                                                  the word's lock line
                                                  (:func:`lock`)
    ``(X+3, 0, Z)``                               ``L``'s own dust,
                                                  pointing into ``B``
    ``(X+4, 0, Z)``                               casing ``B``
    ``(X+4, 0, Z-1)``                             a stub of the word's
                                                  not-selected line,
                                                  pointing into ``B``
    ``(X+4, 1, Z)``                               torch ``T`` standing on
                                                  ``B`` (:func:`gate`)
    ``(X+4, 2, Z)``                               the read bus's casing
                                                  over ``T``, which ``T``
                                                  powers strongly
    ``(X+4, 3, z)`` on casing ``(X+4, 2, z)``,    the bit's read bus, a
    ``z`` 0..21                                   repeater toward south at
                                                  ``z=11``
    ============================================  =========================

    Each latch faces one dust of its own, never a block under dust: a
    repeater facing a block powers it strongly and the dust on it would
    take that power, writing the latch into every word of its column. A
    block a dust points into is powered weakly and feeds no dust back.

    **One word slot's lines**, on the floor:

    ===========================  =============================================
    cells                        part
    ===========================  =============================================
    ``(x, 0, Z-2)``, x -4..22    the not-selected line ``NS``, a repeater
                                 toward east at ``x=9``
    ``(x, 0, Z+2)``, x -3..20    the lock line, a repeater toward east at
                                 ``x=11``
    row ``Z+3``                  empty: the gap between slots
    ===========================  =============================================

    **The word strip**, west of bit 0:

    ==============================  ==========================================
    cells                           part
    ==============================  ==========================================
    ``(-9, 0, 22)``                 lever ``a0``; dust ``(-9, 0, z)`` for
                                    ``z`` 14..21, casing at ``z=13`` with a
                                    wall torch at ``z=12``, dust ``z``
                                    2..11, casing at ``z=1`` with a wall
                                    torch at ``z=0``, dust at ``z`` -1 and -2
    ``(-8, 0, Z-2)``, lid           ``a0``'s stub into the slot's decode
    ``(-8, 1, Z-2)``                block, with a lid of casing
    ``(-7, 0, 23)``, ``(-7, 0,      lever ``a1`` and its dust
    22)``
    ``(-7, 0, z)``, ``z`` -2..21    casing: the decode blocks ``D`` are those
                                    at ``Z-2``; over them ``a1``'s line, dust
                                    at ``(-7, 1, z)`` for ``z`` 8..21 and
                                    -2..5, casing at ``(-7, 1, 7)`` with a
                                    wall torch at ``(-7, 1, 6)``
    ``(-6, 0, Z-2)``                repeater ``Rn`` toward east, reading
                                    ``D``: the slot's ``NS``
    ``(-5, 0, Z-2..Z+2)``           a branch of ``NS`` to the lock side
    ``(-4, 0, Z+2)``                repeater ``Rl`` toward east onto the lock
                                    line: locked while not selected
    ``(-3, 2, z)`` on casing        the not-writing bus ``NW``, a repeater
    ``(-3, 1, z)``, ``z`` 0..21     toward north at ``z=10``
    ``(-3, 1, 22)`` on casing       the write button's block, the button on
    ``(-3, 0, 22)``                 its south face at ``(-3, 1, 23)``, a
                                    torch on top at ``(-3, 2, 22)``, lit at
                                    rest, feeding ``NW``
    ``(-2, 1, Z)`` on casing        ``NW``'s tap for the slot
    ``(-2, 0, Z)``
    ``(-2, 0, Z+1)``                repeater ``Rw`` toward south onto the
                                    lock line: locked while not writing
    ==============================  ==========================================

    So a slot's lock line is ``NS`` or ``NW``, an OR of two repeaters with
    no torch in it: a word is unlocked only while it is addressed **and**
    the button is held, and moving an address lever with the button up
    never unlocks anything, since ``Rw`` holds every lock line meanwhile.

    **The front**, each bit: lever ``d<i>`` at ``(X, 0, 24)``, dust ``(X,
    0, 23)``, casing ``(X, 0, 22)`` with dust on it joining the data bus;
    the read bus steps down by ``(X+4, 2, 22)`` on casing and ``(X+4, 1,
    23)`` on casing to dust ``(X+4, 0, 24)`` pointing into casing ``(X+4,
    0, 25)``, a torch on it at ``(X+4, 1, 25)`` and the lamp ``q<i>`` over
    the torch at ``(X+4, 2, 25)``. The lamp is "no selected cell of this
    bit shows a zero": the stored bit of the addressed word.

    In all 1,325 blocks -- 705 of casing, 524 of dust, 61 repeaters, 24
    torches, 6 levers, 1 button and 4 lamps -- in a box 32 across, 5 up and
    28 out (across -9..22, up -1..3, out -2..25).

    **Ports** ``a0``, ``a1``, ``d3`` to ``d0`` and ``write``
    (:data:`PORTS`), each worked by hand from the south, its stand the
    floor block south of its lever or button (:data:`STANDS`), a block of
    casing the RAM lays: ``(-9, -1, 23)``, ``(-7, -1, 24)``, ``(X, -1,
    25)`` and ``(-3, -1, 24)``. The doorstep, :data:`DOORSTEP`, ``(0, -1,
    26)``, is one beyond the data levers' stands, outside the box. One net,
    ``write``, from the button to the four lamps; the address and data
    levers declare none, since no lamp follows any of them alone. No
    volume, no block entities, no needs.

    **Timing** (:func:`arithmetic`, walked over the layout): every read
    waits :data:`SETTLE`, 24 game ticks, after an address or data lever,
    and :data:`WRITE`, 40, after the write button. Address and data must
    stand still from a press until every word is locked again, a second
    and a half after it; :meth:`describe` asks for two seconds, the wait
    the scenario reads after.

    **At rest** it is written empty, every lever off and the button up:
    address 0, every lamp dark. What it remembers is what the owner
    stores, which is play.

    **The twin** (:meth:`twin`): the lock repeater of slot 3 (word 0), bit
    column 1 (``d2``), turned round and written unpowered, and that cell's
    latch written unlocked -- two parts, so the twin is at rest as written.
    That latch follows its data lever, so the scenario's first read with
    data set and nothing written, at address 0 and data 0101, finds ``q2``
    lit. No static check refuses it.

    **Proof.** Dust, so a positional layout, every hash class and seamed
    residue. The static checks leave the net ``write`` unjudged -- the
    button's pulse, and a lock that moves -- so it is written only at
    ``run``.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: ``words`` or ``bits`` other
    than 4, as an ``NBTError`` naming the one size built; for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`), that is no plain block, that is no
    conductor -- glass -- or that a comparator reads -- a respawn anchor.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    WORDS = WORDS
    BITS = BITS
    PITCH = PITCH
    FRONT = FRONT
    SLOT_WORD = SLOT_WORD
    WORD_SLOT = WORD_SLOT
    PORTS = PORTS
    LAMPS = LAMPS
    STANDS = STANDS
    DOORSTEP = DOORSTEP
    BUTTON = BUTTON
    PATTERNS = PATTERNS
    TWIN = TWIN
    HOLD = HOLD
    SETTLE = SETTLE
    WRITE = WRITE

    __slots__ = ("_casing", "_memo")

    def __init__(self, words: int = WORDS, bits: int = BITS, *, casing):
        _size(words, "words")
        _size(bits, "bits")
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a Ram is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Ram is immutable")

    def __copy__(self) -> "Ram":
        return self

    def __deepcopy__(self, memo) -> "Ram":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing,)

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def doorstep(self) -> tuple:
        """:attr:`DOORSTEP`, the local floor block a player comes from."""
        return self.DOORSTEP

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Ram):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Ram, self._key()))

    def __repr__(self) -> str:
        return f"<Ram casing={self._casing}>"

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """The RAM's arithmetic (:func:`arithmetic`)."""
        return arithmetic()

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The RAM, unplaced, named ``"ram"``, written empty: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: _made(
            self._casing, (0,) * WORDS, 0, 0, False, _NAME))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"ram, a lock repeater
        turned round"``: slot 3's lock repeater of bit column 1 turned
        round and written unpowered, and its latch written unlocked, every
        other cell as :meth:`circuit` lays it."""
        return self._memoized("twin", lambda: _made(
            self._casing, (0,) * WORDS, 0, 0, True, _TWIN_NAME))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(store,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``;
        2. for address 0 to 3: the address levers set (a ``Use`` and
           ``Wait(SETTLE)`` each that changes), the data levers set to the
           address's pattern of :data:`PATTERNS` (``Use``s and one
           ``Wait(SETTLE)``), the four lamps expected as the word held
           there before -- data with no write stores nothing -- then
           ``Press`` the button, ``Wait(WRITE)`` and the four lamps
           expected as the pattern;
        3. the data levers moved to 1001, then addresses 3, 1, 0 and 2
           visited, each one's pattern expected;
        4. the complement written at each address, then read back in the
           order 2, 0, 1, 3; 0000 written at 3, 2, 1 and 0;
        5. every lever returned and ``Unchanged("rest", name="restored")``.

        Every read is taken at its tick after a ``Wait``, never in a
        window, so a lamp that blinks while an address changes is no
        fault. It reads lamps and nothing else. No step needs a player, the
        sky or a dimension."""
        return (_store(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: ``ram``, which
        must pass in every frame, and ``ram_twin``, which must fail. No
        cross-run."""
        scenarios = self.scenarios()
        return (("ram", self.circuit(), scenarios, "pass"),
                ("ram_twin", self.twin(), scenarios, "fail"))

    def describe(self) -> str:
        """What it holds, what is left to a hand and what it is honest
        about, in words: the lines a session's ``use()`` and the catalog's
        entry say."""
        return " ".join((
            "Four words of four bits: set the address on levers a1 and a0, "
            "and the four lamps show the word stored there.",
            "To store a word, set its address, set the four data levers "
            "d3 to d0, and press the write button; the word is stored "
            f"while the button is held, every word is locked again "
            f"{HOLD + arithmetic()['relock']} game ticks after the press, "
            f"and the lamps show what was stored {WRITE} game ticks after "
            f"it.",
            "Leave the address and data levers as they are from the press "
            "until two seconds after it.",
            "Moving the data levers or the address stores nothing: only "
            "the button writes.",
            "It is laid empty, every word 0000, and holds what is stored "
            "until it is written again or broken; what it holds is play, "
            "kept in the world like a lever's position.",
            f"A lamp may blink while an address changes; every lamp has "
            f"settled {SETTLE} game ticks after a lever.",
            "Nearly half of all places put it across a hash seam, where "
            "the writer refuses it naming the shift onto a place it can "
            "be laid."))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The RAM stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its local ``(0, -1, 0)`` there."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The RAM placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _size(value, argument: str) -> int:
    """``words`` or ``bits``, held to 4, the one size built."""
    if value == 4 and isinstance(value, int) and not isinstance(value,
                                                                  bool):
        return value
    raise NBTError(f"{_RULE} is built at four words of four bits, the one "
                   f"size drawn: {argument}={value!r} is refused")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the RAM keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to its own
    rows: that it conducts, and that no comparator reads an analog signal
    of it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its dust lies on and its repeaters, torches and "
                       "button stand or hang on",
                probe=(4, 0, 0))
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_READ_AS_ITSELF}")
    return kept


def _word(value, argument: str, top: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 0 <= value <= top:
        raise NBTError(f"{argument} is a whole number from 0 to {top}, not "
                       f"{value!r}")
    return value


def _loaded(words, addr: int, data: int, *,
            casing="minecraft:stone") -> Circuit:
    """The RAM holding ``words`` -- four values 0 to 15, ``words[w]`` at
    address ``w`` -- its address levers at ``addr`` and its data levers at
    ``data``, nothing being written: every latch, torch, repeater, lever
    and lamp written as it then rests, for the tests' settles. The rule
    has no such parameter, since what it holds is play. ``NBTError`` for a
    value out of range."""
    if not isinstance(words, (tuple, list)) or len(words) != WORDS:
        raise NBTError(f"words is four values, one an address, not "
                       f"{words!r}")
    words = tuple(_word(word, "a word", 15) for word in words)
    return _made(_kept_casing(casing), words, _word(addr, "addr", 3),
                 _word(data, "data", 15), False, "ram, loaded")


@lru_cache(maxsize=None)
def _store() -> Scenario:
    """The RAM's one scenario (:meth:`Ram.scenarios`), built once."""
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    state = {"addr": 0, "data": 0}
    held = [0] * WORDS

    def lamps(value):
        return [Expect(lamp(bit),
                       {"lit": "true" if value >> (BITS - 1 - bit) & 1
                        else "false"})
                for bit in range(BITS)]

    def address(to):
        out = []
        for bit, cell in ((2, A1), (1, A0)):
            if (state["addr"] ^ to) & bit:
                out += [Use(cell), Wait(SETTLE)]
        state["addr"] = to
        return out

    def data(value):
        out = [Use(data_lever(bit)) for bit in range(BITS)
               if (state["data"] ^ value) >> (BITS - 1 - bit) & 1]
        state["data"] = value
        return out + [Wait(SETTLE)] if out else out

    def write(to, value):
        out = address(to) + data(value) + lamps(held[to])
        out += [Press(BUTTON), Wait(WRITE)] + lamps(value)
        held[to] = value
        return out

    for to in range(WORDS):
        steps += write(to, PATTERNS[to])
    steps += data(RECALL_DATA)
    for to in (3, 1, 0, 2):
        steps += address(to) + lamps(held[to])
    for to in range(WORDS):
        steps += write(to, PATTERNS[to] ^ 0b1111)
    for to in (2, 0, 1, 3):
        steps += address(to) + lamps(held[to])
    for to in (3, 2, 1, 0):
        steps += write(to, 0)
    steps += address(0) + data(0) + [Wait(SETTLE),
                                     Unchanged("rest", name="restored")]
    return Scenario("store", tuple(steps))


def _rebuilt(casing) -> Ram:
    """A RAM rebuilt through its constructor, which is how one
    unpickles."""
    return Ram(casing=casing)
