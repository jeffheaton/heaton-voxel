"""An arithmetic unit: a machine that adds, subtracts and combines two
numbers bit by bit -- family ``alus``.

One rule stands here, :class:`Alu`, the first half of the catalog's row "ALU,
redstone computer": two numbers of ``bits`` bits each on levers, four levers
that say what is done with them, a lamp a bit for the answer, and a carry lamp
and a zero lamp beside them.

**Where the design came from.** The later track's eighteenth group (its
design, section 4). The mechanisms are the standard ones: a ripple adder by
generate and kill, subtraction by inverting one number and carrying in 1, a
bitwise unit by gating the adder's own terms. They are built out of
:mod:`.logic`'s idioms, with no dust: the comparator's subtract mode as "and
not" (``ComparatorBlock.calculateOutputSignal``, javap 26.4.1), two of them
cross-fed as an exclusive or, a torch as the one way up and the inverter, and
a repeater and a block as the wire. The layout is our own, one slice of
literal cells laid once a bit between a head and a tail, drawn from those
facts and copied from no grid. It was found by a search over one slice on a
circle seven columns round, which is what lets a slice reach into its
neighbor's columns, and settled by the static signal model at every input of
one slice before it was drawn here. Its static settles are this module's
tests; the game's verdicts are the ``alus`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType
from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from ...blockinfo import check_state
from .casing import keep
from .circuit import Circuit, HAND, Net, Port, Tiles
from .logic import SETTLED_ELEMENTS, deck
from .parts import Part
from .pistons import _one_block, _refuse_unready
from .scenario import Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake

__all__ = ["Alu"]

#: The rule's name, as its refusals say it.
_RULE = "Alu"

#: The casing role of every casing cell (``casing.ROLES``): what the diodes
#: stand on, the levers and torches hang on, and every block a repeater or a
#: comparator powers for the next to read.
_ROLE = "line"

#: The rule's own rows for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("every wire is repeaters and blocks, each block powered "
                    "by the diode before it and read by the one behind it, "
                    "so the casing must conduct")
_READ_AS_ITSELF = ("a comparator reads an analog signal of it, which "
                   "ComparatorBlock.getInputSignal takes ahead of the power "
                   "into the block, and most of the unit's comparators read "
                   "a casing block behind them, so they would read the block "
                   "and not the signal")

#: How many cells a slice is from the next, along ``across``.
PITCH = 7

#: The box of a unit of one bit: ``across`` 0 to 16, and a slice more for
#: each bit more.
_SPAN = 17

#: The decks below are :func:`.logic.deck`'s, at the rest the unit is laid
#: at: adding, so the ``carry`` and ``xor`` levers on and every other off,
#: and each diode, torch and lamp drawn lit or dark as that leaves it. Each
#: row is one ``out`` from the back to the front, where the player stands,
#: and bit 0 is at the right. A table's first deck is at ``up=-1``, the floor
#: course, or as its origin says.
#:
#: ``_UNIT`` is the slice of one bit, and bit ``i``'s stands ``PITCH * (bits
#: - 1 - i)`` along ``across``; slices interlock, so its columns reach into
#: both neighbors'.
_UNIT_AT = (0, -1, 0)
_UNIT = (
    (   # up -1
        "............",
        "............",
        "............",
        "............",
        ".##.#.#.....",
        "............",
        "............",
        "............",
        ".....##.#.#.",
        "......##.#.#",
        "............",
        "...##.#.#...",
        "............",
        "............",
        "............",
        "..##.#.#....",
    ),
    (   # up 0
        "............",
        "............",
        "............",
        "............",
        "#{{#{#{.....",
        "............",
        "............",
        "............",
        "....#{{#{#{.",
        ".....#<<#<#<",
        "............",
        "...{{#{#{#..",
        ".........#..",
        ".........#..",
        "........##..",
        "..{{#{#{#...",
    ),
    (   # up 1
        "............",
        "............",
        "............",
        "............",
        "o#.#.##.....",
        ".##.........",
        "...#.##.....",
        ".#..#..#....",
        "...#o#......",
        ".#.##*##....",
        "..#.##.#....",
        "......#..o..",
        ".......##v#.",
        "......#L#w##",
        "......##n<8#",
        ".......#o.#.",
    ),
    (   # up 2
        "...#........",
        "..#.###.....",
        "..#..#.#....",
        "...##.#u....",
        "#W#{#{{.....",
        ".^A...#.....",
        ".##{#{{#....",
        ".^u.V.#A....",
        ".##W#<##....",
        ".^.n{#^A....",
        ".#<#<<#A....",
        "......^#....",
        "......#N<#<#",
        "..##.#^#...^",
        "......^V...^",
        "......#w6#>#",
    ),
    (   # up 3
        "..#>#.......",
        "..^.s<<#....",
        "..^.#>#^....",
        "..#>n.v#....",
        "..^.o.#.....",
        "..#...v.....",
        "..^...#.....",
        "..#...v.....",
        "......v.....",
        "......#.....",
        "......v.....",
        "......#>#...",
        "......v.D...",
        "..<<#<#<#...",
        "........#...",
        "............",
    ),
    (   # up 4
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "............",
        "........#...",
        "........d...",
        "........v...",
        "........%...",
    ),
)

#: The head, which stands once beyond bit 0 and moves on with the width: the
#: four function levers, the lines they start and the carry into bit 0.
_HEAD_AT = (7, -1, 4)
_HEAD = (
    (   # up -1
        ".##.#.#.#.",
        ".........#",
        ".........#",
        "..........",
        ".....#.#.#",
        "......#.#.",
        ".......###",
        "...#.#....",
        "......####",
        "..........",
        ".......###",
        "..##.#....",
    ),
    (   # up 0
        "#{{#{#{#{#",
        ".........A",
        ".........A",
        ".........#",
        "....#{#{#A",
        ".....#<#A#",
        ".......^AA",
        "...{#{####",
        "......A^AA",
        "......U###",
        "......#^AA",
        "..{{#{D###",
    ),
    (   # up 1
        "o#.#......",
        "..........",
        "....#.....",
        "..........",
        "....#.....",
        "..........",
        "....#.....",
        "....o.....",
        "..........",
        "..........",
        "......5...",
        ".......500",
    ),
    (   # up 2
        "#{#{U.....",
        "....#.....",
        "....^.....",
        "....#.....",
        "....^.....",
        "....#.....",
        "....^.....",
        "....#.....",
        "..........",
        "..........",
        "..........",
        "..........",
    ),
)

#: The tail, which stands once past the highest bit, at ``across`` 0 and 1
#: whatever the width: the two flags.
_TAIL_AT = (0, 3, 4)
_TAIL = (
    (   # up 3
        "o.",
        "#.",
        "..",
        "#.",
        "..",
        "#.",
        "..",
        "#.",
        "..",
        "##",
        "#D",
        ".@",
    ),
    (   # up 4
        "#.",
        "v.",
        "#.",
        "v.",
        "#.",
        "v.",
        "#.",
        "v.",
        "#.",
        "v.",
        "v.",
        "#%",
    ),
)

#: The cells of a slice by what they are, in the slice's own cells.
_A = (8, 2, 15)
_A_HOST = (9, 2, 15)
_B = (10, 1, 14)
_B_HOST = (10, 1, 13)
_LAMP = (8, 4, 15)
_RESULT = (4, 3, 2)
#: The floor block in front of a slice's two levers, which both are worked
#: from.
_STAND = (8, -1, 16)

#: The function levers, in the head's cells: those of a unit of one bit.
#: From the numbers outward, which is the order their lines leave the head
#: in without crossing.
_FUNCTION_LEVERS = MappingProxyType({
    "sub": (13, 1, 14), "and": (14, 1, 15), "xor": (15, 1, 15),
    "carry": (16, 1, 15)})

#: The two flags and the blocks that light them.
_CARRY_LAMP = (1, 4, 15)
_CARRY_BLOCK = (0, 4, 15)
_ZERO_LAMP = (1, 3, 15)
_ZERO_BLOCK = (1, 3, 13)

#: The levers written on: as laid, the unit adds.
_REST = frozenset(("carry", "xor"))

#: What the twin's one changed cell holds.
_GLASS = "minecraft:glass"

#: The slowest way from a lever to a lamp, ``logic.longest`` over the parts:
#: in game ticks the head's, with the one slice's, and each slice's, and the
#: same in elements. From the ``sub`` lever by bit 0's carry and down the
#: chain to the zero lamp.
_HEAD_TICKS, _STEP_TICKS = 62, 8
_HEAD_ELEMENTS, _STEP_ELEMENTS = 31, 4

#: The most bits, whatever the settle follows.
_CAP = 16

#: The widest unit the static check can settle from a lever to every lamp.
MOST = min(_CAP, (SETTLED_ELEMENTS - _HEAD_ELEMENTS) // _STEP_ELEMENTS)

#: The widths the family runs.
SAMPLES = (1, 2, 3, 8)

#: The widest unit whose ``table`` is walked.
_TABLED = 3

#: Ticks from ``b0`` to each flag of the scenario's ripple, less ``8 bits``:
#: every ``a`` lever on and ``b0`` thrown, the carry goes the unit's length.
_RIPPLE, _ZERO = 34, 48

#: What each function is, by the levers on.
FUNCTIONS = MappingProxyType({
    "add": ("carry", "xor"),
    "subtract": ("sub", "carry", "xor"),
    "xor": ("xor",),
    "or": ("and", "xor"),
    "and": ("and",),
    "none": (),
})

#: The pairs XOR, OR and AND are walked over at 3 bits, from ``(0, 0)`` and
#: back to it.
_PAIRS = ((0, 0), (7, 7), (5, 2), (2, 5), (7, 0), (0, 7), (3, 6), (6, 3))

#: The directed vectors at 8 bits, each function's in order. Under ``add``:
#: a carry the whole way, every bit making one, none, every bit passing none
#: on, the top bit's alone, one started at bit 0 and killed at bit 7, one
#: killed at bit 4, one started at bit 3 and killed at bit 5, and nothing.
_VECTORS = (
    ("add", ((255, 1), (255, 255), (170, 85), (85, 85), (128, 128), (1, 127),
             (15, 1), (24, 8), (0, 0))),
    ("subtract", ((0, 1), (0, 0), (1, 1), (128, 1), (85, 170), (170, 85),
                  (255, 255), (200, 200))),
    ("xor", ((170, 85), (255, 255), (240, 60), (85, 85))),
    ("and", ((170, 85), (255, 255), (240, 60), (85, 170))),
    ("or", ((170, 85), (255, 255), (240, 60), (0, 0))),
)


class Shown(NamedTuple):
    """What a unit shows once it has settled."""

    #: The answer, the lamps ``r0`` up read as a number.
    answer: int
    #: Whether the carry lamp is lit.
    carry: bool
    #: Whether the zero lamp is lit: whether every answer lamp is dark.
    zero: bool


class Drive(NamedTuple):
    """What stands in for one lever (:meth:`Alu.inputs`), local cells."""

    #: The cells that hold a strongly powered block while the lever would be
    #: on.
    on: tuple
    #: The cells that hold one while it would be off, each with a wall torch
    #: hung on its north face, in the lever's place.
    off: tuple = ()


def _moved(cell, across: int) -> tuple:
    return (cell[0] + across, cell[1], cell[2])


def _width(bits) -> int:
    """``bits`` as the rule takes it, or the refusal."""
    if isinstance(bits, bool) or not isinstance(bits, int):
        raise TypeError(f"{_RULE}'s bits is how wide its numbers are, a whole "
                        f"number, not {bits!r}")
    if not 1 <= bits <= MOST:
        raise NBTError(f"{_RULE} is built 1 to {MOST} bits wide, not {bits}: "
                       f"past {MOST} a carry passes more than "
                       f"{SETTLED_ELEMENTS} repeaters, comparators and "
                       f"torches on its way to a lamp, which the static check "
                       f"cannot settle, and this rule does not chain two "
                       f"units")
    return bits


def _drawn(table, at, casing) -> tuple:
    """The parts of a table of decks whose first stands at ``at``, each deck
    one ``up`` over the one before."""
    x, y, z = at
    return tuple(part for up, rows in enumerate(table)
                 for part in deck(rows, (x, y + up, z), casing=casing,
                                  role=_ROLE))


class Alu:
    """An arithmetic unit ``bits`` wide: levers ``a0`` up and ``b0`` up set
    two numbers, four function levers say what is done with them, lamps
    ``r0`` up show the answer, and two flags say whether a carry came out of
    the top and whether the answer is zero -- the first half of the catalog's
    "ALU, redstone computer".

    ``bits`` is 1 to :attr:`MOST`, 8 when not given. ``casing`` names the
    block of every casing cell -- what the diodes stand on, the levers and
    torches hang on, and the blocks the wires run through: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``. It is
    stone when not named -- the rule's own default, as ``Calculator``'s is --
    and is never read from a Builder's palette; it is kept as its canonical
    state less what a block update derives. It must play the role ``line``
    (:mod:`.casing`), conduct, and be no block a comparator reads an analog
    signal of. A :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused.

    **What it does**, by the function levers on (:attr:`FUNCTIONS`):

    ============  ==========================  ===============  =============
    function      levers on                   answer           carry lamp
    ============  ==========================  ===============  =============
    ``add``       ``carry`` ``xor``           ``a + b``        the carry out
    ``subtract``  ``sub`` ``carry`` ``xor``   ``a - b``        ``a >= b``
    ``xor``       ``xor``                     ``a xor b``      dark
    ``or``        ``and`` ``xor``             ``a or b``       dark
    ``and``       ``and``                     ``a and b``      dark
    ``none``      none                        0                dark
    ============  ==========================  ===============  =============

    The answer is the low ``bits`` bits. Under ``subtract`` the carry lamp
    is the chain's own carry, so it is lit where there was **no borrow**. The
    zero lamp is lit while every answer lamp is dark, whatever the levers say.
    The other ten settings are defined too, :meth:`shown` answers them, and
    the family runs all sixteen at 1 bit: ``sub`` and ``xor`` give "both or
    neither", ``sub`` and ``and`` "``a`` and not ``b``", and all three "``a``
    or not ``b``".

    **The logic**, one slice a bit, nine comparators in subtract mode, each
    its rear and neither side, ``+`` two diodes into one block::

        x  = (b - sub) + (sub - b)        b, inverted while sub is on
        w  = not x
        g  = a - w                        both on: this bit makes a carry
        k  = w - a                        neither on: this bit ends one
        np = g + k + not xor
        a2 = g - not and
        y  = np - a2
        nc' = (nc - g) + k + not carry    the carry out, inverted
        r  = (not y - not nc) + (not nc - not y)
        z' = z + r

    The carry chain and the zero chain are the two rows that run the length
    beside the function levers' lines, both from bit 0 up. Into bit 0 goes
    ``not sub + not carry``, and the flags are ``not nc`` and ``not z`` past
    the top bit. Every comparator's side is fed by a diode facing straight
    in, every signal is 0 or 15, and no loop is anywhere: a hazard is a
    blink, never a state.

    **The layout**, local ``(across, up, out)`` designed facing south,
    ``up=0`` the feet cell and ``up=-1`` the floor course: ``7 bits + 10``
    across, 6 up and 16 out, ``230 bits + 127`` blocks. The operator stands
    on the ground south of it. Bit 0's slice is at the east, the operator's
    right, so a number reads as it is written, and the function levers are
    beyond it, ``sub``, ``and``, ``xor`` and ``carry`` from the numbers
    outward. A slice's ``a`` lever is at ``up=2`` in the front row, and its
    ``b`` lever two columns to the right of it, a block lower and a block
    back: nearer its own ``a`` than any other, and both worked from the one
    stand in front of ``a``. ``b`` is seen from there and not from straight in
    front, where a block hides it. The answer lamps are in the front row at
    ``up=4``, each over its own ``a`` lever, the carry lamp where the next
    bit's would be, and the zero lamp under that.

    Ports ``a0`` up, ``b0`` up, ``sub``, ``and``, ``xor`` and ``carry``, each
    a lever worked by hand from the south (:attr:`levers`, :attr:`stands`).
    Nets ``r<i>``, ``a<i>`` to lamp ``r<i>``; ``carry``, ``sub`` to the
    carry lamp; and ``zero``, ``a0`` to the zero lamp: the fewest that reach
    every lamp, since the writer and ``finish()`` each settle the whole unit
    once a source. So a ``b`` lever is in no net, and what it reaches is
    held by the tests and the game and not by a write. ``Tiles`` of one
    slice. No volume, no needs; what its block entities hold is each
    comparator's output.
    The writer throws each from how the levers stand, so a unit is laid, and
    laid again over itself, with them as the rule has them (:attr:`FUNCTIONS`'
    ``add``): over one in use a net may read as unreached with nothing wrong.

    **At rest it adds 0 and 0**: ``carry`` and ``xor`` are written on and the
    zero lamp lit. From every lever off no one lever lights a lamp, so the
    static check, which throws one at a time, would find nothing reached.

    **It ripples.** A carry crosses a slice in 8 game ticks, and every lamp
    has settled :meth:`settle` ticks after the levers of a setting are thrown
    together; before that a lamp may show a wrong bit.

    **A lamp's blinks are counted.** A redstone torch that goes out 8 times
    in 60 ticks burns out, and when many levers change in one tick each bit's
    blink reaches the zero lamp's torch 8 ticks after the next one's. By the
    parts' own delays (:func:`.logic.turnoffs`) no torch goes out more than 4
    times in any scenario, and 6 is the most met at 8 bits in a search over a
    million changes among the six settings of :attr:`FUNCTIONS`, each thrown
    in one tick once the last had settled: a search and not a proof. One
    setting nothing names does burn it: at 8 bits, with ``and``, ``carry``
    and ``xor`` all on and both numbers 0, turning every ``a`` and ``b``
    lever on in one tick puts that torch out 8 times in 56 ticks, and then
    the zero lamp stays dark for 8 seconds whatever the answer. A hand, which
    throws one lever at a time, does not do it; a machine that drives the
    unit must not.

    **No dust and no piston**: one copy an execution, and a verdict covers
    every site. On stone it is written at ``run`` at 1, 2, 3 and 8 bits and
    ``tiled`` at any other width; in another casing at ``proof="static"``,
    which judges every net it declares.

    **The twin** (:meth:`twin`) has bit 0's result block, :attr:`RESULT`'s,
    of glass, which hands no power on: ``r0`` never lights and never reaches
    the zero chain. ``redstone.unreached`` names net ``r0``, and ``zero``
    with it, whose one source is ``a0``, so no proof writes it; and the game
    fails it at :meth:`twin_read`.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: ``bits`` that is no whole
    number (a ``TypeError``) or is not 1 to :attr:`MOST` (an ``NBTError``);
    for ``casing``, ``FROM_PALETTE``, ``None``, a Mix, a Material or anything
    that is no block (a ``TypeError``); text that does not parse (the
    parser's ``ValueError``); a block, property or value the game does not
    have (:class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), that is no plain block, that is no conductor --
    glass -- or that a comparator reads an analog signal of.

    Immutable and hashable: equal to another when its width and casing are. A
    copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The widest unit, derived: the most bits whose slowest way from a lever
    #: to a lamp the static check follows (``logic.SETTLED_ELEMENTS``).
    MOST = MOST
    #: The widths the family runs.
    SAMPLES = SAMPLES
    #: The functions by the levers on, the rest first.
    FUNCTIONS = FUNCTIONS
    #: How far a slice is from the next, along ``across``.
    PITCH = PITCH
    #: The slowest way's ticks: ``HEAD + STEP * bits``.
    HEAD, STEP = _HEAD_TICKS, _STEP_TICKS
    #: A slice's result block, in the slice's own cells: the block its two
    #: last comparators face, powered while the answer's bit is 1.
    RESULT = _RESULT

    __slots__ = ("_bits", "_casing", "_memo")

    def __init__(self, bits: int = 8, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_bits", _width(bits))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("an Alu is immutable")

    def __delattr__(self, name):
        raise AttributeError("an Alu is immutable")

    def __copy__(self) -> "Alu":
        return self

    def __deepcopy__(self, memo) -> "Alu":
        return self

    def __reduce__(self):
        return _rebuilt, (self._bits, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def bits(self) -> int:
        """How many bits each number has."""
        return self._bits

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    def _slice(self, cell, bit: int) -> tuple:
        """``cell`` of a slice, in bit ``bit``'s."""
        return _moved(cell, PITCH * (self._bits - 1 - bit))

    def _in_head(self, cell) -> tuple:
        return _moved(cell, PITCH * (self._bits - 1))

    @property
    def levers(self) -> MappingProxyType:
        """Every lever by its port's name, local cells: ``a0`` up, ``b0``
        up, then ``sub``, ``and``, ``xor`` and ``carry``."""
        found = {f"{name}{bit}": self._slice(cell, bit)
                 for name, cell in (("a", _A), ("b", _B))
                 for bit in range(self._bits)}
        found.update((name, self._in_head(cell))
                     for name, cell in _FUNCTION_LEVERS.items())
        return MappingProxyType(found)

    @property
    def stands(self) -> MappingProxyType:
        """The floor block each lever is worked from, by its port's name."""
        found = {f"{name}{bit}": self._slice(_STAND, bit)
                 for name in "ab" for bit in range(self._bits)}
        found.update((name, self._in_head((cell[0], -1, _STAND[2])))
                     for name, cell in _FUNCTION_LEVERS.items())
        return MappingProxyType(found)

    @property
    def lamps(self) -> MappingProxyType:
        """Every lamp by name, local cells: ``r0`` up, ``carry`` and
        ``zero``."""
        found = {f"r{bit}": self._slice(_LAMP, bit)
                 for bit in range(self._bits)}
        found.update(carry=_CARRY_LAMP, zero=_ZERO_LAMP)
        return MappingProxyType(found)

    @property
    def doorstep(self) -> tuple:
        """The local floor block a player comes from: the ground one out from
        the head's front corner, past the last function lever's stand."""
        return self._in_head((_SPAN - 1, -1, _STAND[2] + 1))

    def _key(self) -> tuple:
        casing = self._casing
        return (self._bits, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Alu):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Alu, self._key()))

    def __repr__(self) -> str:
        return f"<Alu bits={self._bits} casing={self._casing}>"

    # -- what it answers -----------------------------------------------------

    def shown(self, a: int, b: int, sub: bool = False, carry: bool = True,
              xor: bool = True, and_: bool = False) -> Shown:
        """What the lamps show at ``a`` and ``b`` with the function levers as
        given, its defaults the rest's, as plain arithmetic::

            b' = not b if sub else b
            into each bit, if carry: the carries of a + b' + sub
            q = (a xor b' if xor) or (a and b' if and)
            answer = q xor the carries

        A :class:`Shown`: the answer, the carry lamp and the zero lamp.
        ``NBTError`` for a number that is no whole number the width holds."""
        mask = (1 << self._bits) - 1
        for name, value in (("a", a), ("b", b)):
            if isinstance(value, bool) or not isinstance(value, int) \
                    or not 0 <= value <= mask:
                raise NBTError(f"{_RULE} of {self._bits} bits takes two "
                               f"numbers from 0 to {mask}, and "
                               f"{name}={value!r} is not one")
        other = ~b & mask if sub else b
        carries = out = 0
        if carry:
            total = a + other + bool(sub)
            carries, out = (total ^ a ^ other) & mask, total >> self._bits
        bitwise = ((a ^ other) if xor else 0) | ((a & other) if and_ else 0)
        answer = bitwise ^ carries
        return Shown(answer, bool(out), answer == 0)

    def _lit(self, on) -> dict:
        """``{lamp: bool}`` with the levers named in ``on`` on, in the order
        the scenarios read them: ``r0`` up, ``carry``, ``zero``."""
        a, b = (sum(1 << bit for bit in range(self._bits)
                    if f"{name}{bit}" in on) for name in "ab")
        found = self.shown(a, b, sub="sub" in on, carry="carry" in on,
                           xor="xor" in on, and_="and" in on)
        lit = {f"r{bit}": bool(found.answer >> bit & 1)
               for bit in range(self._bits)}
        lit.update(carry=found.carry, zero=found.zero)
        return lit

    def setting(self, function: str, a: int = 0, b: int = 0) -> frozenset:
        """The levers on, by name, at ``function`` of ``a`` and ``b``, a name
        of :attr:`FUNCTIONS`. ``NBTError`` for another name or a number the
        width does not hold."""
        if function not in FUNCTIONS:
            raise NBTError(f"{_RULE}'s functions are "
                           f"{', '.join(FUNCTIONS)}, not {function!r}")
        self.shown(a, b)
        return frozenset(FUNCTIONS[function]) | {
            f"{name}{bit}" for name, value in (("a", a), ("b", b))
            for bit in range(self._bits) if value >> bit & 1}

    # -- how long it takes ---------------------------------------------------

    @staticmethod
    def longest(bits: int) -> int:
        """The most game ticks from a lever to a lamp of a unit ``bits``
        wide, ``HEAD + STEP * bits``: ``logic.longest`` of its parts, which
        ``tests/test_alu.py`` holds it to."""
        return _HEAD_TICKS + _STEP_TICKS * _width(bits)

    @staticmethod
    def settle(bits: int) -> int:
        """Game ticks from the levers of a setting, thrown in one tick, to
        every lamp showing it for good: :meth:`longest`, 2 for a hazard and 4
        for a lamp going dark. What every read of a scenario waits, and what
        anything that takes the answer must."""
        return Alu.longest(bits) + 2 + 4

    @staticmethod
    def arithmetic(bits: int) -> dict:
        """The scenarios' two measures, worked out from the parts' delays:
        with every ``a`` lever on and settled, ticks from ``b0`` thrown to
        the carry lamp, ``"ripple"``, and to the zero lamp, ``"zero"``, each
        lit once and for good."""
        bits = _width(bits)
        return {"ripple": _RIPPLE + _STEP_TICKS * bits,
                "zero": _ZERO + _STEP_TICKS * bits}

    # -- what another machine needs of it ------------------------------------

    def inputs(self) -> dict:
        """What drives the unit in place of its levers, ``{port name:
        Drive}``: the cells that must each hold a strongly powered block, all
        together, while the lever would be on (``on``), and while it would be
        off (``off``).

        A number's lever is read apart in its own cell and through the block
        it hangs on, so each takes two, and either alone is half the signal.
        For a ``b`` both are blocks, its host and one in the lever's place,
        each free to a torch from below. For an ``a`` no block can stand in
        the lever's place, since a torch of the ``sub`` line is under it and
        would power it: a wall torch stands there instead, hung on a block in
        front of the machine, the ``off`` cell, and the host is the ``on``
        one, free to a diode from the front. For a function lever one, the
        block it stands on, the first of its line.

        Whatever drives them changes them together and no sooner than
        :meth:`settle` ticks after the last change, and keeps to the settings
        of :attr:`FUNCTIONS`: with ``and``, ``carry`` and ``xor`` all on, one
        change of both numbers can burn out the zero lamp's torch at 8 bits
        (the class says which).

        There is no carry in. The block over bit 0's ``carry`` torch is the
        carry into bit 0, inverted, and while ``sub`` is off the unit itself
        holds it on: a diode more into its free south face takes away the 1
        a subtraction carries in, which is a borrow, and cannot give a sum a
        carry."""
        found = {}
        for bit in range(self._bits):
            x, up, out = self._slice(_A, bit)
            found[f"a{bit}"] = Drive((self._slice(_A_HOST, bit),),
                                     ((x, up, out + 1),))
        for bit in range(self._bits):
            found[f"b{bit}"] = Drive((self._slice(_B_HOST, bit),
                                      self._slice(_B, bit)))
        for name, cell in _FUNCTION_LEVERS.items():
            x, up, out = self._in_head(cell)
            found[name] = Drive(((x, up - 1, out),))
        return found

    def outputs(self) -> dict:
        """Where the answer is taken, ``{lamp name: cell}``, each a strongly
        powered block whose top is free for a torch, which is the one way on
        and up: ``r<i>`` bit ``i``'s result block and ``carry`` the carry
        lamp's, each powered while its lamp is lit, and ``zero`` the end of
        the zero chain, powered while the answer is **not** zero. All are at
        ``up`` 3 but ``carry``'s, at 4."""
        found = {f"r{bit}": self._slice(_RESULT, bit)
                 for bit in range(self._bits)}
        found.update(carry=_CARRY_BLOCK, zero=_ZERO_BLOCK)
        return found

    # -- its circuits --------------------------------------------------------

    def _made(self, twin: bool) -> Circuit:
        bits, casing = self._bits, self._casing
        unit = _drawn(_UNIT, _moved(_UNIT_AT, PITCH * (bits - 1)), casing)
        cells = tuple(sorted(part.at for part in unit))
        parts = list(unit)
        for bit in range(1, bits):
            parts += _drawn(_UNIT, self._slice(_UNIT_AT, bit), casing)
        tail = _drawn(_TAIL, _TAIL_AT, casing)
        parts += _drawn(_HEAD, self._in_head(_HEAD_AT), casing)
        parts += tail
        if twin:
            broken = self._slice(_RESULT, 0)
            parts = [Part.block(broken, _GLASS) if part.at == broken else part
                     for part in parts]
        levers, stands, lamps = self.levers, self.stands, self.lamps
        # A ``b`` lever is met from above: a block of its slice stands in
        # front of it, and it is seen past that from its stand.
        ports = [Port(name, cell, "up" if name[0] == "b" else "south", HAND,
                      stand=stands[name]) for name, cell in levers.items()]
        nets = [Net(f"r{bit}", (levers[f"a{bit}"],), (lamps[f"r{bit}"],))
                for bit in range(bits)]
        nets += [Net("carry", (levers["sub"],), (lamps["carry"],)),
                 Net("zero", (levers["a0"],), (lamps["zero"],))]
        tiles = None if twin else Tiles(
            count=bits, step=(-PITCH, 0, 0), unit=cells,
            tail=tuple(sorted(part.at for part in tail)))
        name = f"alu, {bits} bit{'' if bits == 1 else 's'}"
        if twin:
            name += ", bit 0's result block glass"
        return Circuit(parts, name=name, ports=ports, nets=nets, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The unit, unplaced, named ``"alu, <n> bits"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"alu, <n> bits, bit 0's
        result block glass"``: that one cell glass, which hands no power on,
        every other cell as :meth:`circuit` lays it, and no tiles, since one
        slice is not the others'."""
        return self._memoized("twin", lambda: self._made(True))

    # -- what the game is asked ----------------------------------------------

    def _walked(self, settings) -> list:
        """The steps through ``settings``, sets of levers on, from the rest:
        for each, the levers that differ thrown in one tick, the settle, and
        every lamp read at that tick. A setting that changes nothing is no
        step."""
        levers, lamps = self.levers, self.lamps
        wait = self.settle(self._bits)
        steps, before = [], _REST
        for setting in settings:
            thrown = [name for name in levers if name in before ^ setting]
            if not thrown:
                continue
            steps += [Use(levers[name]) for name in thrown]
            steps.append(Wait(wait))
            steps += self._reads(setting, lamps)
            before = setting
        return steps

    def _reads(self, setting, lamps) -> list:
        return [Expect(lamps[name], {"lit": "true" if lit else "false"})
                for name, lit in self._lit(setting).items()]

    def _scenario(self, name: str, settings) -> Scenario:
        """The frame round a walk through ``settings``: the rest held, the
        ripple measured, and the rest again at the end."""
        bits, levers, lamps = self._bits, self.levers, self.lamps
        full = (1 << bits) - 1
        ready = self.setting("add", full)
        rippled = ready | {"b0"}
        wait, longest = Wait(self.settle(bits)), self.longest(bits)
        steps = [Snapshot("rest"), Wake(changes=0)]
        steps += self._reads(_REST, lamps)
        steps += [Use(levers[f"a{bit}"]) for bit in range(bits)]
        steps += [wait] + self._reads(ready, lamps)
        steps.append(Use(levers["b0"]))
        # In the order they light: a read waits for the one before it.
        steps += [Expect(lamps[lamp], {"lit": "true"}, within=longest,
                         name=measure)
                  for measure, lamp in (("ripple", "carry"), ("zero", "zero"))]
        steps += [wait] + self._reads(rippled, lamps)
        steps += [Use(levers[lever]) for lever in levers
                  if lever in rippled ^ _REST]
        steps += [wait] + self._reads(_REST, lamps)
        steps += self._walked(settings)
        steps.append(Unchanged("rest", block_entities=True, name="restored"))
        return Scenario(name, tuple(steps))

    def table(self, *, exhaustive: bool = False) -> tuple:
        """The settings the ``table`` walks, each the set of levers on, from
        the rest back to it: at 1 bit the cyclic Gray code of all six levers;
        at 2, for each of add, subtract, XOR, OR and AND, the Gray code of
        the four number levers, and between two functions the function levers
        that differ one at a time; at 3 the same for add and subtract, and
        eight pairs of numbers for XOR, OR and AND, or with ``exhaustive``
        all sixty-four. ``NBTError`` past 3 bits."""
        bits = self._bits
        if bits > _TABLED:
            raise NBTError(f"{_RULE}'s table is walked at 1 to {_TABLED} "
                           f"bits, not {bits}: its vectors are the wider "
                           f"units'")
        names = [f"{name}{bit}" for name in "ab" for bit in range(bits)]
        if bits == 1:
            names += list(_FUNCTION_LEVERS)
            return tuple(_REST ^ word for word in _gray(names))
        found = []
        before = _REST
        order = ("add", "subtract", "xor", "or", "and")
        for index, function in enumerate(order):
            base = frozenset(FUNCTIONS[function])
            if bits == 2 or exhaustive or function in ("add", "subtract"):
                found += [base | word for word in _gray(names)]
            else:
                found += [self.setting(function, *pair)
                          for pair in _PAIRS[1:] + _PAIRS[:1]]
            before = base
            after = frozenset(FUNCTIONS[order[(index + 1) % len(order)]])
            for lever in _FUNCTION_LEVERS:
                if lever in before ^ after:
                    before = before ^ {lever}
                    found.append(before)
        return tuple(found)

    def vectors(self) -> tuple:
        """The settings the ``vectors`` walk, each the set of levers on, and
        the rest last: directed pairs under each of the five functions,
        written for 8 bits and kept to the low bits of a narrower unit."""
        mask = (1 << self._bits) - 1
        return tuple(self.setting(function, a & mask, b & mask)
                     for function, pairs in _VECTORS
                     for a, b in pairs) + (_REST,)

    def scenarios(self, exhaustive: bool = False) -> tuple:
        """What the game is asked of it, one scenario, in the cells of the
        unturned circuit: ``table`` at 1, 2 and 3 bits and ``vectors`` past
        them. Each:

        1. ``Snapshot("rest")``, a ``Wake(changes=0)`` and every lamp as the
           rest shows it: 0 + 0;
        2. every ``a`` lever on in one tick, :meth:`settle` ticks, and every
           lamp read; then ``b0``, and the carry lamp and the zero lamp each
           ``within=`` :meth:`longest`, measured as ``"ripple"`` and
           ``"zero"`` in the order they light (:meth:`arithmetic`); then
           every lamp read, and back to rest;
        3. the walk, :meth:`table` or :meth:`vectors`: for each setting the
           levers that differ, all in one tick, then the settle, then every
           lamp read at that tick and never in a window;
        4. ``Unchanged("rest", block_entities=True)``: every cell as it stood
           at rest, and every comparator's output.

        ``exhaustive`` walks all sixty-four pairs under every function at 3
        bits. No step needs a player, the sky or a dimension."""
        if self._bits <= _TABLED:
            return self._memoized(
                f"table {bool(exhaustive)}", lambda: (self._scenario(
                    "table", self.table(exhaustive=exhaustive)),))
        if exhaustive:
            raise NBTError(f"{_RULE}'s exhaustive walk is its table's, at 1 "
                           f"to {_TABLED} bits, not {self._bits}")
        return self._memoized("vectors", lambda: (self._scenario(
            "vectors", self.vectors()),))

    def twin_read(self) -> int:
        """The step of the scenario, counted from 0, at which the twin first
        fails: the first read that asks ``r0`` lit."""
        lamp = self.lamps["r0"]
        return next(index for index, step
                    in enumerate(self.scenarios()[0].steps)
                    if isinstance(step, Expect) and step.at == lamp
                    and dict(step.props) == {"lit": "true"})

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: at a width of
        :attr:`SAMPLES`, ``alu_<bits>``, which must pass in every frame, and
        at 1 bit ``alu_1_twin`` too, which must fail. At any other width
        nothing: the tiling speaks for it. No cross-run: in another casing
        the unit is ``static``, which the static checks judge whole."""
        if self._bits not in SAMPLES:
            return ()
        scenarios = self.scenarios()
        found = ((f"alu_{self._bits}", self.circuit(), scenarios, "pass"),)
        if self._bits == 1:
            found += (("alu_1_twin", self.twin(), scenarios, "fail"),)
        return found

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of this
        unit or its twin, laid over the world, so it reads the same before
        the machine is written and after. One walk by
        :func:`~heaton_voxel.craft.survey.reachable` from
        :attr:`doorstep`'s world cell, with no jump, along the front: the
        stand of every lever must be reached and the walk come back, in the
        two rows south of the machine alone, ``out`` 16 and 17, a block up
        or down. A fault names the levers nobody can walk to. Where nobody
        can stand on the doorstep, that is the answer.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one."""
        from ...survey import StepSpace, reachable

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        doorstep = placed.world_cell(self.doorstep)
        corners = [placed.world_cell((across, up, out))
                   for across in (0, self.doorstep[0]) for up in (-2, 3)
                   for out in (_STAND[2], self.doorstep[2])]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        space = StepSpace(save, overlay=dict(placed.world_cells()),
                          dimension=dimension)
        if space.stand_top(*doorstep) is None:
            return [f"nobody can stand on the doorstep, {doorstep}"]
        walked = reachable(space, doorstep, low, high, allow_jump=False)
        missed = {}
        for name, stand in self.stands.items():
            cell = placed.world_cell(stand)
            if cell not in walked.reached or cell in walked.stranded:
                missed.setdefault(cell, []).append(name)
        return [f"nobody walks from {doorstep} to {cell} and back, the stand "
                f"of {' and '.join(names)}"
                for cell, names in missed.items()]

    # -- what it says of itself ----------------------------------------------

    @property
    def _seconds(self) -> int:
        """The whole seconds :meth:`settle` rounds up to."""
        return -(-self.settle(self._bits) // 20)

    def describe(self) -> str:
        """What it shows, what is left to a hand and what it is honest
        about, in words, one sentence a line: the lines a session's ``use()``
        and the catalog's entry say."""
        top = (1 << self._bits) - 1
        return "\n".join((
            f"Adds, subtracts and combines two numbers from 0 to {top}: the "
            f"upper levers are the first number, a, and the lower ones the "
            f"second, b, bit 0 at the right as you face it, and the lamps "
            f"over them are the answer.",
            "As laid it adds: of the four function levers at the right, "
            "carry and xor are on.",
            "From the numbers outward they are sub, and, xor and carry. Add "
            "is carry and xor; subtract is sub, carry and xor; XOR is xor "
            "alone; AND is and alone; OR is and with xor; with none on the "
            "answer is 0.",
            "Three more fall out: sub with xor is a and b alike, bit by bit; "
            "sub with and is a and not b; sub with and and xor is a or not "
            "b.",
            "The lamp beyond the highest bit is the carry: the carry out of "
            "a sum, and for a subtraction lit where a is b or more, which is "
            "no borrow. With the carry lever off it is dark.",
            "The lamp under it is lit while the answer is 0.",
            f"Set the levers, wait {self._seconds} second"
            f"{'' if self._seconds == 1 else 's'} and read the lamps: while "
            f"a carry ripples a lamp may show a wrong bit, and every lamp has "
            f"settled {self.settle(self._bits)} game ticks after the last "
            f"lever.",
            "Do not work a lever many times in a second: a redstone torch "
            "that goes out 8 times in 3 seconds burns out and stays dark for "
            "8 seconds, and the lamps are wrong until it is back.",
            "An answer larger than the lamps hold keeps its low bits; two "
            "units are not chained.",
            "Laid mirrored, the other hand, its bits run the other way: lay "
            "it unmirrored, facing any way, for numbers that read."))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (f"Stand in front of an upper lever: it is that bit of a, and "
                f"the lower lever beside it to the right is the same bit of "
                f"b. Set both numbers, wait {self._seconds} second"
                f"{'' if self._seconds == 1 else 's'} and read the lamps. It "
                f"is laid adding; the nearest of the four levers at the right "
                f"makes it subtract.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The unit stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its back west corner."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The unit placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _kept_casing(casing) -> BlockState:
    """``casing`` as the unit keeps it: refused as a Mix or a Material, then
    held to the role ``line`` (:func:`.casing.keep`), then to the rule's own
    rows: that it conducts, and that no comparator reads an analog signal of
    it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its diodes stand on and its levers and torches hang "
                       "on", probe=_A_HOST)
    written = check_state(casing).canonical()
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_READ_AS_ITSELF}")
    return kept


@lru_cache(maxsize=None)
def _gray_words(count: int) -> tuple:
    """The cyclic Gray code over ``count`` levers less its first word: every
    other word once and back to 0, one bit a step."""
    return tuple(i ^ (i >> 1) for i in range(1, 1 << count)) + (0,)


def _gray(names) -> list:
    """:func:`_gray_words` as sets of ``names``."""
    return [frozenset(name for bit, name in enumerate(names)
                      if word >> bit & 1)
            for word in _gray_words(len(names))]


def _rebuilt(bits, casing) -> Alu:
    """A unit rebuilt through its constructor, which is how one unpickles."""
    return Alu(bits, casing)
