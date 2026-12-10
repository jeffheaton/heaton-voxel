"""Adders: a machine that adds two numbers -- family ``adders``.

One rule stands here, :class:`Calculator`, which answers the catalog's row
"calculators": two numbers of four bits each set on eight floor levers, and
their sum, 0 to 30, shown on five redstone lamps.

**Where the design came from.** The later track's sixth group (its design,
section 4.4): a ripple-carry adder of four bit slices, each slice six
subtracting comparators and no torch. The mechanism is the comparator's
own arithmetic (``ComparatorBlock.calculateOutputSignal``, javap 26.3): a
comparator in subtract mode with ``x`` at its rear and ``y`` at its side
gives ``x - y``, which is "``x`` and not ``y``" wherever the side arrives
at least as strong as the rear, and two of them facing one block are an
exclusive or. The layout is our own, drawn from the game's facts and not
copied from any grid, as one slice of literal cells laid four times; it was
settled by the static signal model at every input of one slice, then over
all 256 sums, before anything was committed, which is what this module
promotes cell for cell. Its static settles are this module's tests; the
game's verdicts are the ``adders`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from ...blockinfo import check_state
from .casing import keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block
from .scenario import Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake

__all__ = ["Calculator"]

#: The rule's name, as its refusals say it.
_RULE = "Calculator"

#: The casing role of every casing cell (``casing.ROLES``): what dust lies
#: on and diodes stand on, the hubs the levers power, and the blocks the
#: comparators and repeaters face, which the next diode reads.
_ROLE = "line"

#: The rule's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("every lever hub and every block a comparator or a "
                    "repeater faces is read by the diode behind it, so the "
                    "casing must conduct")
#: The rule's other row for its casing: no block a comparator reads an
#: analog signal of, since every comparator's rear is a casing block a
#: diode faces.
_READ_AS_ITSELF = ("a comparator reads an analog signal of it, which "
                   "ComparatorBlock.getInputSignal takes ahead of the power "
                   "into the block, and every comparator of the adder reads "
                   "a casing block behind it, so it would read the block "
                   "and not the signal")

#: The one width built: four bits.
BITS = 4

#: The local origin of the decks below: ``(across, up, out)`` of each
#: deck's first character, designed facing south, ``up=-1`` the floor
#: course, ``up=0`` the feet cell and ``up=1`` the cell over it.
_ORIGIN = (0, -1, 0)

#: The layout as literal decks, bottom up, each row one ``out`` from the
#: back (``out=0``) to the front, where the player stands: ``#`` a casing
#: block, ``+`` dust, ``^ v > <`` a repeater at delay 1 whose signal leaves
#: north, south, east or west, ``n s e w`` a subtracting comparator whose
#: signal leaves that way, ``L`` a lamp (:data:`_LAMPS`) and ``V`` a floor
#: lever on the block under it (:data:`_LEVERS`). Four slices ten apart
#: along ``across``, bit 3 to the west and bit 0 to the east, the carry
#: running west from each slice's carry-out block into the next slice's
#: dust; lamp ``c`` at ``(0, 0, 3)`` beside bit 3's carry-out block, and
#: the casing block at ``(41, 0, 3)`` bit 0's carry-in, which nothing
#: powers.
_DECKS = (
    (   # up -1: the floor course, under every cell of up 0 and each stand
        # of a lever a
        ".....#####.....#####.....#####.....#####..",
        ".#####...#.#####...#.#####...#.#####...#..",
        ".#.####..#.#.####..#.#.####..#.#.####..#..",
        "####.#########.#########.#########.#######",
        ".#.###.....#.###.....#.###.....#.###......",
        ".#.#.#.....#.#.#.....#.#.#.....#.#.#......",
        "..####......####......####......####......",
        "...#.#.......#.#.......#.#.......#.#......",
        "...#.#.......#.#.......#.#.......#.#......",
        "...#.#.......#.#.......#.#.......#.#......",
        "...#####.....#####.....#####.....#####....",
        "...##.##.....##.##.....##.##.....##.##....",
        "...####......####......####......####.....",
        "...##.#......##.#......##.#......##.#.....",
        "...####......####......####......####.....",
    ),
    (   # up 0: the gates, the lamps and the carry
        ".....#++++.....#++++.....#++++.....#++++..",
        ".+>#>s...+.+>#>s...+.+>#>s...+.+>#>s...+..",
        ".#.s<#L..+.#.s<#L..+.#.s<#L..+.#.s<#L..+..",
        "L#<#.n<++++#<#.n<++++#<#.n<++++#<#.n<++++#",
        ".#.n<#.....#.n<#.....#.n<#.....#.n<#......",
        ".#.^.^.....#.^.^.....#.^.^.....#.^.^......",
        "..#^##......#^##......#^##......#^##......",
        "...+.^.......+.^.......+.^.......+.^......",
        "...+.+.......+.+.......+.+.......+.+......",
        "...+.^.......+.^.......+.^.......+.^......",
        "...#e#w+.....#e#w+.....#e#w+.....#e#w+....",
        "...^^.^#.....^^.^#.....^^.^#.....^^.^#....",
        "...^###......^###......^###......^###.....",
        "...^..^......^..^......^..^......^..^.....",
        "...#++#......#++#......#++#......#++#.....",
    ),
    (   # up 1: the levers and the lanes that cross over the deck below
        "..........................................",
        ".#.........#.........#.........#..........",
        ".^.........^.........^.........^..........",
        ".^.........^.........^.........^..........",
        ".+.........+.........+.........+..........",
        ".+.........+.........+.........+..........",
        ".#<#++.....#<#++.....#<#++.....#<#++......",
        "..........................................",
        "..........................................",
        "..........................................",
        ".......#.........#.........#.........#....",
        ".......^.........^.........^.........^....",
        "....V>>#......V>>#......V>>#......V>>#....",
        "..........................................",
        "......V.........V.........V.........V.....",
    ),
)

#: The lamps by name, local cells: ``c`` the carry out of bit 3, 16, and
#: ``s3`` to ``s0`` the sum's bits, 8 to 1.
_LAMPS = MappingProxyType({
    "c": (0, 0, 3), "s3": (6, 0, 2), "s2": (16, 0, 2), "s1": (26, 0, 2),
    "s0": (36, 0, 2)})

#: The levers by name, local cells: ``a3`` to ``a0`` the first number's
#: bits, 8 to 1, in the row two from the front, and ``b3`` to ``b0`` the
#: second's in the front row, each on the block under it.
_LEVERS = MappingProxyType({
    "a3": (4, 1, 12), "a2": (14, 1, 12), "a1": (24, 1, 12),
    "a0": (34, 1, 12), "b3": (6, 1, 14), "b2": (16, 1, 14),
    "b1": (26, 1, 14), "b0": (36, 1, 14)})

#: What each lever is worth.
VALUES = MappingProxyType({f"{ab}{k}": 1 << k for ab in "ab"
                           for k in range(BITS)})

#: Each slice's carry repeater, the one ``c_out`` leaves by, bit by bit:
#: the repeater behind the block the slice's ``G`` and ``K`` face.
CARRY_REPEATERS = MappingProxyType({k: (32 - 10 * k, 0, 3)
                                    for k in range(BITS)})

#: The twin's one change: bit 1's carry repeater turned round.
TWIN_REPEATER = CARRY_REPEATERS[1]

#: The most game ticks from a lever to a lamp, 2 a repeater or a
#: comparator, counted over the layout's structure: a lever through its own
#: slice to its carry, 30 (15 diodes, by way of P's restoring lane, S and
#: K), then 10 through each slice west of it, so bit 0's levers reach lamp
#: ``c`` at 60. In play bit 0's K never fires, since its carry in is never
#: on, so the worst a lever can do is 50; the structural bound is kept as
#: the safe one.
LONGEST = 60

#: How long every read of the scenario waits after a lever: the longest
#: path, 2 ticks more for a hazard and 4 for a lamp going dark (a lamp goes
#: dark on a tick scheduled 4 on), and never under 20.
SETTLE = max(20, LONGEST + 2 + 4)

#: The whole seconds :data:`LONGEST` rounds up to, in words, for
#: :meth:`Calculator.describe`.
_SECONDS = ("no", "one", "two", "three", "four", "five", "six")


def _word_levers(word: int) -> tuple:
    """The levers on at ``word``: bit ``k`` of it lever ``a{k}`` for ``k``
    from 0 to 3, and bit ``4 + k`` lever ``b{k}``."""
    return tuple(f"a{k}" for k in range(BITS) if word >> k & 1) + tuple(
        f"b{k}" for k in range(BITS) if word >> (BITS + k) & 1)


#: The cyclic Gray path over the eight levers, as words (bit ``k`` lever
#: ``a{k}``, bit ``4 + k`` lever ``b{k}``): every word once, one lever a
#: step, and back to 0.
GRAY = tuple(i ^ (i >> 1) for i in range(1 << (2 * BITS))) + (0,)


def shown(a: int, b: int) -> dict:
    """The lamps lit at ``a + b``: ``{lamp: bool}`` for ``c``, ``s3``,
    ``s2``, ``s1`` and ``s0``. ``NBTError`` for a number that is no whole
    number from 0 to 15."""
    for name, value in (("a", a), ("b", b)):
        if isinstance(value, bool) or not isinstance(value, int) \
                or not 0 <= value < 1 << BITS:
            raise NBTError(f"{_RULE} adds two numbers from 0 to 15, and "
                           f"{name}={value!r} is not one")
    total = a + b
    found = {"c": bool(total >> BITS & 1)}
    for k in reversed(range(BITS)):
        found[f"s{k}"] = bool(total >> k & 1)
    return found


_GLYPHS = {"^": "north", "v": "south", ">": "east", "<": "west",
           "n": "north", "s": "south", "e": "east", "w": "west"}


def _layout() -> dict:
    """The literal decks read out: ``{local cell: (kind, ...)}``, each kind
    ``block``, ``dust``, ``repeater`` (its toward), ``comparator`` (its
    toward), ``lamp`` (its name) or ``lever`` (its name), held to the two
    name tables cell for cell."""
    x0, y0, z0 = _ORIGIN
    lamps = {cell: name for name, cell in _LAMPS.items()}
    levers = {cell: name for name, cell in _LEVERS.items()}
    found = {}
    for dy, deck in enumerate(_DECKS):
        for dz, row in enumerate(deck):
            for dx, char in enumerate(row):
                cell = (x0 + dx, y0 + dy, z0 + dz)
                if char == ".":
                    continue
                if char == "#":
                    found[cell] = ("block",)
                elif char == "+":
                    found[cell] = ("dust",)
                elif char in "^v<>":
                    found[cell] = ("repeater", _GLYPHS[char])
                elif char in "nsew":
                    found[cell] = ("comparator", _GLYPHS[char])
                elif char == "L":
                    found[cell] = ("lamp", lamps.pop(cell))
                elif char == "V":
                    found[cell] = ("lever", levers.pop(cell))
                else:  # pragma: no cover - a literal table
                    raise AssertionError(f"glyph {char!r} at {cell}")
    if lamps or levers:  # pragma: no cover - a literal table
        raise AssertionError(f"named and not drawn: {lamps} {levers}")
    return found


#: The layout, ``{local cell: kind}``: 572 cells in a box 42 across, 3 up
#: and 15 out.
CELLS = MappingProxyType(_layout())


class Calculator:
    """A four-bit adder: levers ``a3`` to ``a0`` set one number and ``b3``
    to ``b0`` another, and lamps ``c``, ``s3``, ``s2``, ``s1`` and ``s0``
    -- 16, 8, 4, 2 and 1 -- show their sum -- the catalog's
    "calculators".

    ``bits`` is 4, the one width built, given by position or by name
    (``Calculator(4)``, the catalog row's spelling); any other is refused
    by name.
    ``casing`` names the block of every casing cell -- the floor course,
    the hubs the levers stand on, and the blocks the comparators and
    repeaters face: an id, a :class:`~heaton_voxel.blocks.BlockState` or
    ``(name, properties)``. It is stone when not named -- the rule's own
    default, as ``SevenSegment``'s is -- and is never read from a
    Builder's palette; it is kept as its canonical state less what a
    block update derives. It must play the role ``line`` (:mod:`.casing`),
    conduct, and be no block a comparator reads an analog signal of.
    A :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused.

    **The logic**, one slice a bit, six subtracting comparators and no
    torch: ``P = a xor b``, two comparators ``a - b`` and ``b - a`` facing
    one block; ``G = b - P``, which is ``a and b``; a repeater bringing
    ``P`` back to 15; ``S = P xor c_in``, the bit's lamp beside its output
    block; ``K = P - S``, which is ``P and c_in``; and ``G`` and ``K``
    facing one block, a repeater behind it ``c_out``, 15 into the next
    slice's carry dust. **Every side input of every comparator arrives
    through a repeater facing into it**, 15, so a side is never weaker than
    the rear and "``x`` and not ``y``" is exact; no side is dust. There is
    no loop anywhere: a hazard is a blink, never a state. Bit 0's carry in
    is a casing block nothing powers, and bit 3's carry out lights lamp
    ``c``.

    **The layout** (:data:`CELLS`, local ``(across, up, out)`` designed
    facing south, ``up=0`` the feet cell and ``up=-1`` the floor course):
    four slices ten apart along ``across``, bit 3 to the west and bit 0 to
    the east, so the numbers read left to right as the player faces the
    machine. Each lever stands on a casing block at ``up=0`` -- the ``a``
    levers in the row two from the front, ``out=12``, the ``b`` levers in
    the front row, ``out=14`` -- and the lamps lie at the back, ``s3`` to
    ``s0`` at ``out=2`` and ``c`` at ``(0, 0, 3)``. A ``b`` lever's stand
    is the floor block in front of it, outside the box; an ``a`` lever's
    is the floor block in front of it inside the box, reached over the
    front row's dust. Lanes cross at ``up=1`` over the gates. In all 572
    blocks in a box 42 across, 3 up and 15 out.

    Ports ``a3`` to ``b0``, each a lever worked by hand from the south,
    its stand :attr:`STANDS`. Nets ``a0`` to ``b3``, each a lever and the
    sum lamp of its own bit, the only lamp it lights from rest. No volume,
    no block entities, no needs.

    **At rest** every lever is off and every lamp dark, every diode
    unpowered and every comparator's output 0.

    **It may blink, and it ripples.** A carry crosses a slice in 10 game
    ticks, so a lamp of a higher bit can show a wrong value for up to
    three seconds (:data:`LONGEST` ticks) while a carry ripples; every lamp
    has settled :data:`SETTLE` ticks after a lever.

    **Mirrored, it reads backwards.** A mirrored frame puts bit 0 on the
    left: its levers and lamps keep their names, and the numbers read
    right to left. :meth:`describe` says so.

    **The twin** (:meth:`twin`) is the same parts with bit 1's carry
    repeater, :data:`TWIN_REPEATER`, turned round: bit 1's carry never
    leaves it. No lever's own net crosses a carry, so no static check
    refuses it; the game fails it at the first sum whose carry leaves
    bit 1.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: ``bits`` other than 4 (an
    ``NBTError``); for ``casing``, ``FROM_PALETTE``, ``None``, a Mix, a
    Material or anything that is no block (a ``TypeError``); text that
    does not parse (the parser's ``ValueError``); a block, property or
    value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), that is no plain block, or that is no
    conductor -- glass -- or that a comparator reads an analog signal of
    -- a respawn anchor, which ``ComparatorBlock.getInputSignal`` reads in
    place of the power into it, so such an adder could not add. Stone,
    smooth stone, stone bricks and planks carry it.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    BITS = BITS
    GRAY = GRAY
    SETTLE = SETTLE
    LONGEST = LONGEST
    VALUES = VALUES
    #: The levers by name: local cells.
    LEVERS = _LEVERS
    #: The lamps by name: local cells.
    LAMPS = _LAMPS
    #: Each lever's stand: the floor block in front of it, south.
    STANDS = MappingProxyType({name: (cell[0], -1, cell[2] + 1)
                               for name, cell in _LEVERS.items()})
    #: The floor block a player comes from, one beyond the front stands.
    DOORSTEP = (21, -1, 16)
    TWIN_REPEATER = TWIN_REPEATER
    CARRY_REPEATERS = CARRY_REPEATERS

    __slots__ = ("_casing", "_memo")

    def __init__(self, bits: int = BITS, *, casing="minecraft:stone"):
        if type(bits) is not int or bits != BITS:
            raise NBTError(f"{_RULE} is built at bits=4 alone, four bits a "
                           f"number and a sum to 30, not bits={bits!r}")
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a Calculator is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Calculator is immutable")

    def __copy__(self) -> "Calculator":
        return self

    def __deepcopy__(self, memo) -> "Calculator":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing,)

    @property
    def bits(self) -> int:
        """4, the width of each number."""
        return BITS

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
        if not isinstance(other, Calculator):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Calculator, self._key()))

    def __repr__(self) -> str:
        return f"<Calculator bits=4 casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        casing = self._casing
        parts = []
        for cell, kind in CELLS.items():
            what = kind[0]
            if what == "block":
                parts.append(Part.block(cell, casing, casing=_ROLE))
            elif what == "dust":
                parts.append(Part.dust(cell))
            elif what == "repeater":
                toward = kind[1]
                if twin and cell == TWIN_REPEATER:
                    toward = _TURNED[toward]
                parts.append(Part.repeater(cell, toward=toward))
            elif what == "comparator":
                parts.append(Part.comparator(cell, toward=kind[1],
                                             mode="subtract"))
            elif what == "lamp":
                parts.append(Part.lamp(cell))
            else:
                parts.append(Part.lever(cell, on="down"))
        ports = [Port(lever, cell, "south", HAND, stand=self.STANDS[lever])
                 for lever, cell in sorted(_LEVERS.items())]
        nets = [Net(lever, (cell,), (_LAMPS[f"s{lever[1]}"],))
                for lever, cell in sorted(_LEVERS.items())]
        return Circuit(parts, name=name, ports=ports, nets=nets)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The adder, unplaced, named ``"calculator"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(
            "calculator", False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"calculator, bit 1's
        carry turned round"``: :data:`TWIN_REPEATER` facing back into its
        slice, every other cell as :meth:`circuit` lays it."""
        return self._memoized("twin", lambda: self._made(
            "calculator, bit 1's carry turned round", True))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(sums,)``, in the cells of the
        unturned circuit:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``:
           nothing changes at its first updates;
        2. five ``Expect``s: every lamp dark, 0 + 0;
        3. the 256 steps of :data:`GRAY`, each a ``Use`` of the one lever
           that changes, ``Wait(SETTLE)`` and five ``Expect``s of the new
           sum, ``c`` to ``s0``, read at that tick;
        4. ``Unchanged("rest", name="restored")``: back at 0 + 0, every
           cell as it stood at rest.

        Every sum is read once, 0 + 0 twice. No step needs a player, the
        sky or a dimension."""
        return (_sums(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``calculator``, which must pass in every frame, and
        ``calculator_twin``, which must fail. No cross-run: an adder in
        another casing is ``static``, which the static checks judge
        whole."""
        scenarios = self.scenarios()
        return (("calculator", self.circuit(), scenarios, "pass"),
                ("calculator_twin", self.twin(), scenarios, "fail"))

    def describe(self) -> str:
        """What it shows, what is left to a hand and what it is honest
        about, in words: the lines a session's ``use()`` and the catalog's
        entry say."""
        return " ".join((
            "Adds two numbers from 0 to 15: the back row of levers is the "
            "first, a3 to a0, the front row the second, b3 to b0, each 8, "
            "4, 2 and 1 from the left, and the five lamps show the sum, c "
            "to s0, 16, 8, 4, 2 and 1.",
            "A carry ripples from bit to bit, so a lamp may blink or show "
            f"a wrong bit for up to {_SECONDS[-(-LONGEST // 20)]} seconds "
            f"while it does; every lamp has settled {SETTLE} game ticks "
            "after a lever.",
            "There is no carry-in lever and no subtraction.",
            "Laid mirrored, the other hand, its bits run the other way, 1 "
            "to 8 from the left: lay it unmirrored, facing any way, for "
            "numbers that read."))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The adder stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, lamp ``c`` at ``(x, y + 1, z +
        3)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The adder placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


_TURNED = {"north": "south", "south": "north", "east": "west",
           "west": "east"}


def _kept_casing(casing) -> BlockState:
    """``casing`` as the adder keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    rule's own rows: that it conducts, and that no comparator reads an
    analog signal of it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its dust lies on, its diodes stand on and its "
                       "levers hang on",
                probe=_PROBE)
    written = check_state(casing).canonical()
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_READ_AS_ITSELF}")
    return kept


#: Lever ``b0``'s hub, where a refusal of the casing says it would have
#: stood.
_PROBE = (_LEVERS["b0"][0], 0, _LEVERS["b0"][2])


@lru_cache(maxsize=None)
def _sums() -> Scenario:
    """Calculator's one scenario (:meth:`Calculator.scenarios`), built
    once."""
    def reads(word: int) -> list:
        a, b = word & 0xF, word >> BITS
        lit = shown(a, b)
        return [Expect(_LAMPS[name], {"lit": "true" if lit[name] else "false"})
                for name in ("c", "s3", "s2", "s1", "s0")]

    steps = [Snapshot("rest"), Wake(), Unchanged("rest")] + reads(0)
    for before, after in zip(GRAY, GRAY[1:]):
        (lever,) = set(_word_levers(before)) ^ set(_word_levers(after))
        steps += [Use(_LEVERS[lever]), Wait(SETTLE)] + reads(after)
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("sums", tuple(steps))


def _rebuilt(casing) -> Calculator:
    """An adder rebuilt through its constructor, which is how one
    unpickles."""
    return Calculator(casing=casing)
