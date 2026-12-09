"""Displays: the machines that show a number -- family ``displays``.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin built
to fail beside it, and the scenarios the game's test server is asked, so the
probe (``tools/probe_machines.py --family displays``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`SevenSegment`, the catalog's "7-segment displays": one digit, four
floor levers and seven redstone lamps flat on the floor.

**Where the design came from.** The core set's fourth design (section 4.2):
a fixed network of twenty redstone torches -- four inverters, nine terms
and seven outputs -- each torch a NOR of the block it stands or hangs on,
checked as boolean logic before any layout (its ``proto/seg_logic.py``),
and every part one the static signal model judges, so the truth table is
held with no game. The cells are not hand-drawn: the term field is a
three-by-three grid of term blocks found by a search of which rails can
border which term (each term reads the two rails along it on the floor and
the two running a deck above it), and the term nets to the output blocks
were found by a negotiated-congestion router over two decks, both scratch
tools of the build; what is committed is the layout they found, a literal
table, which
:class:`SevenSegment` builds its circuit from.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...blockinfo import check_state
from .casing import keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block
from .scenario import Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake

__all__ = ["SevenSegment"]

#: The rule's name, as its refusals say it.
_RULE = "SevenSegment"

#: The casing role of every casing cell (``casing.ROLES``): what dust lies
#: on, what a torch stands or hangs on, and the term and output blocks the
#: torches read.
_ROLE = "line"

#: The twin's block under segment ``g``'s output torch, which carries no
#: signal.
_GLASS = "minecraft:glass"

#: The rule's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("every term and output block is a NOR of the dust "
                    "pointing into it, read by the torch on it, so the "
                    "casing must conduct")

#: The netlist of section 4.2: each term's block, read by the rails named
#: (a prime is the inverted rail), and the codes its torch is lit for.
TERMS = MappingProxyType({
    "P1": ("D", "C", "B", "A'"), "P2": ("C'", "B", "A"),
    "P3": ("C'", "B", "A'"), "P4": ("C'", "B'", "A"),
    "P5": ("C", "B'", "A"), "P6": ("C'", "B'", "A'"),
    "P8": ("C'", "B"), "P9": ("C", "B'"), "P10": ("D", "C", "B")})

#: Each segment's output block, read by the terms (and, for ``e``, the rail
#: ``A``) named: its lamp is dark while any is on.
OUTPUTS = MappingProxyType({
    "a": ("P1", "P2"), "b": ("P3", "P4"), "c": ("P5",),
    "d": ("P1", "P2", "P6"), "e": ("A", "P8"), "f": ("P1", "P9", "P6"),
    "g": ("P10", "P6")})

#: The lit segments the rule declares, by code: 0 to 9 the digits, 10 to
#: 15 as built, reading as 2 to 7, since the decoder does not test the 8
#: lever where the 4 or the 2 is set.
TABLE = MappingProxyType({
    0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg", 5: "acdfg",
    6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg", 10: "abdeg",
    11: "abcdg", 12: "bcfg", 13: "acdfg", 14: "acdefg", 15: "abc"})

#: The cyclic Gray path the scenario flips through, one lever a step.
GRAY = (0, 1, 3, 2, 6, 7, 5, 4, 12, 13, 15, 14, 10, 11, 9, 8, 0)

#: The levers by name and the value each stands for.
LEVER_VALUES = MappingProxyType({"d": 8, "c": 4, "b": 2, "a": 1})

#: What each lever alone changes from code 0: the lamps of its net.
NETS = MappingProxyType({"a": "adef", "b": "cfg", "c": "adeg", "d": "g"})


def signals(code: int) -> dict:
    """Every signal of the netlist at ``code``, ``{name: bool}``: the four
    rails ``A`` to ``D`` (the levers ``a`` to ``d``, 1 to 8), their
    inverses ``A'`` to ``D'``, the nine terms and the seven segments -- a
    segment True where its lamp is lit. ``NBTError`` for a code that is no
    whole number from 0 to 15."""
    if isinstance(code, bool) or not isinstance(code, int) \
            or not 0 <= code <= 15:
        raise NBTError(f"a {_RULE} code is a whole number from 0 to 15, "
                       f"not {code!r}")
    found = {}
    for bit, rail in enumerate("ABCD"):
        found[rail] = bool(code >> bit & 1)
        found[rail + "'"] = not found[rail]
    for term, reads in TERMS.items():
        found[term] = not any(found[rail] for rail in reads)
    for segment, reads in OUTPUTS.items():
        found[segment] = not any(found[name] for name in reads)
    return found


# -- the layout ---------------------------------------------------------------
#
# Local (across, up, out), designed facing south -- across +x, out +z, the
# player out of the display on the +z side -- with up=0 the feet cell and
# up=-1 the floor course. One string a row, one row an ``out``, one deck an
# ``up``, each character the cell at across = _ORIGIN[0] + its index:
# ``.`` nothing, ``#`` casing, ``+`` dust, ``T`` a torch (_TORCHES), ``R`` a
# repeater at delay 1 (_REPEATERS), ``L`` a lamp (_LAMPS), ``V`` a floor
# lever (_LEVERS). Each torch and repeater names the side it hangs on or
# its signal leaves by, and the signal it carries, whose value at code 0 is
# its rest.

_ORIGIN = (-20, -1, -21)
_DECKS = (
    (  # up=-1
        ".............................",  # out=-21
        ".............................",  # out=-20
        "..................#...#...#..",  # out=-19
        "..................#...#...#..",  # out=-18
        "..........#.......#...#...#..",  # out=-17
        "..........#.......#...#...#..",  # out=-16
        "...#......#...#...#...#...#.#",  # out=-15
        "...#...#..#...#...#...#...#.#",  # out=-14
        "...#...#..#...#...#...#...#.#",  # out=-13
        "...#...#..#...#...#...#...#.#",  # out=-12
        "...#...#..#...#...#...#...#.#",  # out=-11
        "...#...#..#...#...#...#...#.#",  # out=-10
        "...#...#..#...#...#...#...#.#",  # out=-9
        "...#...#..#...#...#...#...#.#",  # out=-8
        "...#...#..#...#...#...#...#.#",  # out=-7
        "...#...#..#...#...#.......#.#",  # out=-6
        "...#...#..#...#...#.....#...#",  # out=-5
        "...#..###.#...#...#...#.##..#",  # out=-4
        "...#..#.#.#...#...#####.#...#",  # out=-3
        "...#..##..#...#.......#.#.###",  # out=-2
        "...####.###...#######.#.#.#..",  # out=-1
        "......##............#T#.#.#T.",  # out=0
    ),
    (  # up=0
        ".............................",  # out=-21
        "................#...#.....#..",  # out=-20
        ".................#+#..+#.#+..",  # out=-19
        "..........#.....#.+...+.#.+..",  # out=-18
        "..........+.......+...+...+..",  # out=-17
        "...#......+.......+.#.+...+.#",  # out=-16
        "...+...#..+...+#.#+..#+#..+.+",  # out=-15
        "...+...+..+...+.#.+.#.+.#.+.+",  # out=-14
        "...+...+..+...+...+...+...+.+",  # out=-13
        "...+...+..+...+.#.+.#.+...+.+",  # out=-12
        "..#+...+..+...+#.#+..#+#.#+.+",  # out=-11
        "..#+...+..+...+.#.+.#.+.#.R.+",  # out=-10
        "..#+..#+..+...+...+...+...+.+",  # out=-9
        "..#+..#+..+...+...+...+...+.+",  # out=-8
        "..#+..#+..R...R...R...+...+.+",  # out=-7
        "..#+..#+#.+...+...+...T.#.+.R",  # out=-6
        "..#R#.#+#.+...+...+...#.+.T.+",  # out=-5
        "..#+#.+L+.+...+...+...+.++#.+",  # out=-4
        "..#+#.L.L.+...+...+++++.+...+",  # out=-3
        "..#+##+L..+...+.......+.+.+++",  # out=-2
        "..#+++L.L++...+++++++.+.+.+..",  # out=-1
        "..####+L............V#V.V.V#.",  # out=0
    ),
    (  # up=1
        "................###########..",  # out=-21
        "................+...+.....+..",  # out=-20
        "..........#.....#+.+#..+#+...",  # out=-19
        "..........+.....+.......+....",  # out=-18
        "...#.........################",  # out=-17
        "...+...#............+.......+",  # out=-16
        ".......+.......+#+..#+.+#....",  # out=-15
        "................+...+...+....",  # out=-14
        "............#############....",  # out=-13
        "..#.........#...+...+........",  # out=-12
        "..+#........#..+#+..#+.+#+...",  # out=-11
        "..+#..#.....#...+...+...+....",  # out=-10
        "..+#..+#....#...############.",  # out=-9
        "..+#..+#....#..............#.",  # out=-8
        "..+#..+##...#############..#.",  # out=-7
        "..+##.+#+...............+..#.",  # out=-6
        "..+#+.+#+..................#.",  # out=-5
        "..+#+......................#.",  # out=-4
        "..+#+......................#.",  # out=-3
        "..+#++.....................#.",  # out=-2
        "..R###.....................#.",  # out=-1
        "..++++.....................+.",  # out=0
    ),
    (  # up=2
        "................+++++++++R+..",  # out=-21
        "..........#..................",  # out=-20
        "..........+.....T...T...T....",  # out=-19
        "...#.........................",  # out=-18
        "...+...#....#++R+++++++++++R+",  # out=-17
        ".......+.....................",  # out=-16
        "................T...T...T....",  # out=-15
        ".............................",  # out=-14
        "..#.........+++++++++++++....",  # out=-13
        "..+.........R................",  # out=-12
        "......#.....+...T...T...T....",  # out=-11
        "......+.....+................",  # out=-10
        "............+...++++++++++++.",  # out=-9
        "........#...+..............R.",  # out=-8
        "....#...+...+++++++R+++++..+.",  # out=-7
        "....+......................+.",  # out=-6
        "...........................+.",  # out=-5
        "...........................+.",  # out=-4
        "...........................+.",  # out=-3
        "...........................+.",  # out=-2
        "...........................+.",  # out=-1
        ".............................",  # out=0
    ),
    (  # up=3
        "...#.......##................",  # out=-21
        "...#......+.##...............",  # out=-20
        ".##........#.####.###...#....",  # out=-19
        "...+.##.##.#.....##..........",  # out=-18
        ".....#.+...#+.####...........",  # out=-17
        "..#..........##..............",  # out=-16
        "..#.#..#######..#...#..##....",  # out=-15
        "##.##.##........#............",  # out=-14
        "#.+...#..#......##...........",  # out=-13
        "#...##.###.......##..........",  # out=-12
        "#####.+..########.#.#..##....",  # out=-11
        "....#............##.#........",  # out=-10
        "....#.##.###..####..#........",  # out=-9
        "..##....+....##.....#........",  # out=-8
        "....+....#####......#........",  # out=-7
        "......####...................",  # out=-6
        ".............................",  # out=-5
        ".............................",  # out=-4
        ".............................",  # out=-3
        ".............................",  # out=-2
        ".............................",  # out=-1
        ".............................",  # out=0
    ),
    (  # up=4
        "...+#.....#++................",  # out=-21
        ".#.+......T.++...............",  # out=-20
        ".++#......#+.++++.+++...+....",  # out=-19
        "...T.++#++.+.....++.....#....",  # out=-18
        "....#+.T.#.+..++++...........",  # out=-17
        ".#+..........++..............",  # out=-16
        "..+.+#.++++R++..+..#+.#++....",  # out=-15
        "++#++.++........+............",  # out=-14
        "+.T...+.#+......++...........",  # out=-13
        "+...++#+++.......++..........",  # out=-12
        "+R+++.T..++++++++.+.+.#++....",  # out=-11
        "....+#...........++.+........",  # out=-10
        "....+.++#+++#.+R++..+........",  # out=-9
        "..++#.#.T....++.....+........",  # out=-8
        "..#.T....+++++.....#+........",  # out=-7
        ".....#+R++...................",  # out=-6
        ".............................",  # out=-5
        ".............................",  # out=-4
        ".............................",  # out=-3
        ".............................",  # out=-2
        ".............................",  # out=-1
        ".............................",  # out=0
    ),
    (  # up=5
        ".##.+#######.................",  # out=-21
        ".+#........##................",  # out=-20
        "..########+.#................",  # out=-19
        "............#...........+....",  # out=-18
        "...#+....+..#########...#....",  # out=-17
        "#+.#.....#..........##..#....",  # out=-16
        "#..#.+#############+.#+.#....",  # out=-15
        "####....................#....",  # out=-14
        "...#####+...............#....",  # out=-13
        "........................#....",  # out=-12
        "..........############+.#....",  # out=-11
        ".....+#####............##....",  # out=-10
        "............+###########.....",  # out=-9
        "......+......................",  # out=-8
        "..+...#############+.........",  # out=-7
        "..###+.......................",  # out=-6
        ".............................",  # out=-5
        ".............................",  # out=-4
        ".............................",  # out=-3
        ".............................",  # out=-2
        ".............................",  # out=-1
        ".............................",  # out=0
    ),
    (  # up=6
        ".++..+R+++++.................",  # out=-21
        "..+........++................",  # out=-20
        "..+R++++++..+................",  # out=-19
        "............+................",  # out=-18
        "...+........+R+++++++...+....",  # out=-17
        "+..+.....+..........++..+....",  # out=-16
        "+..+..++++R++++++++..+..+....",  # out=-15
        "++++....................+....",  # out=-14
        "...++R++................+....",  # out=-13
        "........................+....",  # out=-12
        "..........+R++++++++++..+....",  # out=-11
        "......+++++............++....",  # out=-10
        ".............++++++++R++.....",  # out=-9
        ".............................",  # out=-8
        "......+++++R+++++++..........",  # out=-7
        "..+++........................",  # out=-6
        ".............................",  # out=-5
        ".............................",  # out=-4
        ".............................",  # out=-3
        ".............................",  # out=-2
        ".............................",  # out=-1
        ".............................",  # out=0
    ),
)
_TORCHES = (
    ((-18, 4, -13), 'north', 'd'),
    ((-17, 4, -18), 'north', 'e'),
    ((-16, 4, -7), 'north', 'g'),
    ((-14, 4, -11), 'north', 'f'),
    ((-13, 4, -17), 'north', 'a'),
    ((-12, 4, -8), 'north', 'b'),
    ((-10, 4, -20), 'north', 'c'),
    ((-4, 2, -19), 'down', 'P5'),
    ((-4, 2, -15), 'down', 'P10'),
    ((-4, 2, -11), 'down', 'P1'),
    ((0, 2, -19), 'down', 'P9'),
    ((0, 2, -15), 'down', 'P2'),
    ((0, 2, -11), 'down', 'P3'),
    ((1, -1, 0), 'west', "D'"),
    ((2, 0, -6), 'south', "C'"),
    ((4, 2, -19), 'down', 'P4'),
    ((4, 2, -15), 'down', 'P8'),
    ((4, 2, -11), 'down', 'P6'),
    ((6, 0, -5), 'south', "B'"),
    ((7, -1, 0), 'west', "A'"),
)
_REPEATERS = (
    ((-19, 4, -11), 'west', 'P6'),
    ((-18, 1, -1), 'south', 'd'),
    ((-17, 0, -5), 'south', 'e'),
    ((-17, 6, -19), 'west', 'A'),
    ((-15, 6, -13), 'west', 'P1'),
    ((-14, 6, -21), 'west', 'P8'),
    ((-13, 4, -6), 'west', 'P10'),
    ((-10, 0, -7), 'south', 'c'),
    ((-10, 6, -15), 'west', 'P2'),
    ((-9, 4, -15), 'west', 'P9'),
    ((-9, 6, -11), 'west', 'P6'),
    ((-9, 6, -7), 'west', 'P3'),
    ((-8, 2, -12), 'north', 'B'),
    ((-7, 6, -17), 'west', 'P8'),
    ((-6, 0, -7), 'north', 'D'),
    ((-5, 2, -17), 'west', 'A'),
    ((-5, 4, -9), 'west', 'P10'),
    ((-2, 0, -7), 'north', 'C'),
    ((-1, 2, -7), 'west', 'B'),
    ((1, 6, -9), 'west', 'P4'),
    ((5, 2, -21), 'west', "B'"),
    ((6, 0, -10), 'north', "B'"),
    ((7, 2, -17), 'west', 'A'),
    ((7, 2, -8), 'north', "A'"),
    ((8, 0, -6), 'north', 'A'),
)
_LAMPS = MappingProxyType({
    'a': (-13, 0, -4), 'b': (-12, 0, -3), 'c': (-12, 0, -1),
    'd': (-13, 0, 0), 'e': (-14, 0, -1), 'f': (-14, 0, -3),
    'g': (-13, 0, -2)})
_LEVERS = MappingProxyType({
    'd': (0, 0, 0), 'c': (2, 0, 0), 'b': (4, 0, 0), 'a': (6, 0, 0)})

#: The longest path from a lever to a lamp, in game ticks: 2 a torch, 2 a
#: repeater at delay 1, worked out over the layout. It is three torches and
#: four repeaters, 14 ticks: for one, lever ``a``, the ``A'`` torch, the
#: repeater at (7, 2, -8), the ``P6`` torch, the repeaters at (-9, 6, -11)
#: and (-19, 4, -11), ``d``'s output torch and the repeater at (-18, 1, -1)
#: into lamp ``d``.
LONGEST = 14

#: How long every read of the scenario waits after a lever: the longest
#: path, 2 ticks more for a glitch pulse and 4 for a lamp going dark (a
#: lamp goes dark on a tick scheduled 4 on), and never under 20.
SETTLE = max(20, LONGEST + 2 + 4)


def _layout() -> dict:
    """The literal table read out: ``{local cell: (kind, ...)}``, each kind
    ``block``, ``dust``, ``torch`` (its side and signal), ``repeater`` (its
    toward and signal), ``lamp`` (its segment) or ``lever`` (its name),
    held to the side tables cell for cell."""
    x0, y0, z0 = _ORIGIN
    torches = {cell: (on, sig) for cell, on, sig in _TORCHES}
    repeaters = {cell: (toward, sig) for cell, toward, sig in _REPEATERS}
    lamps = {cell: seg for seg, cell in _LAMPS.items()}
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
                elif char == "T":
                    found[cell] = ("torch",) + torches.pop(cell)
                elif char == "R":
                    found[cell] = ("repeater",) + repeaters.pop(cell)
                elif char == "L":
                    found[cell] = ("lamp", lamps.pop(cell))
                elif char == "V":
                    found[cell] = ("lever", levers.pop(cell))
                else:
                    raise NBTError(f"{_RULE}'s table has {char!r} at {cell}")
    left = {**torches, **repeaters, **lamps, **levers}
    if left:
        raise NBTError(f"{_RULE}'s side tables name cells its decks leave "
                       f"out: {sorted(left)}")
    return found


#: The literal table, read once.
CELLS = MappingProxyType(_layout())

#: Segment ``g``'s output block, the block its torch hangs on: glass in the
#: twin.
TWIN_BLOCK = next(
    (cell[0] + d[0], cell[1], cell[2] + d[1])
    for cell, kind in CELLS.items() if kind[0] == "torch" and kind[2] == "g"
    for side, d in (("north", (0, -1)), ("south", (0, 1)),
                    ("east", (1, 0)), ("west", (-1, 0))) if side == kind[1])


class SevenSegment:
    """One digit of a seven-segment display: four floor levers ``d``,
    ``c``, ``b`` and ``a`` (8, 4, 2 and 1), left to right as the player
    stands at them, and seven redstone lamps flat on the floor beside them
    showing the code the levers set -- the catalog's "7-segment displays".

    ``casing`` names the block of every casing cell -- what the dust lies
    on, the torches stand and hang on, and the nine term and seven output
    blocks the torches read: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. It must play the
    role ``line`` (:mod:`.casing`) and conduct. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused.

    **The logic** is section 4.2's netlist (:data:`TERMS`,
    :data:`OUTPUTS`): eight rails -- each lever's line and its inverse
    through one torch (``D'`` is made and read by nothing) -- nine terms,
    each a block the rails named point into with a torch on it, and seven
    outputs, each a block its terms (and, for ``e``, the rail ``A``) point
    into with a torch on it, whose line lights the segment's lamp.
    :data:`TABLE` is what it shows: the digits 0 to 9, and 10 to 15 as 2 to
    7, the decoder not testing the 8 lever where the 4 or the 2 is set.

    **The layout** (:data:`CELLS`, local ``(across, up, out)`` designed
    facing south, ``up=0`` the feet cell and ``up=-1`` the floor course):
    the levers at ``(0, 0, 0)``, ``(2, 0, 0)``, ``(4, 0, 0)`` and ``(6, 0,
    0)``, each on a block of the floor course with its stand, the floor
    block a player stands on, one out of it at ``up=-1``, and the doorstep
    :attr:`DOORSTEP` one beyond. The lamps lie at ``up=0`` west of the
    levers in the 3 by 5 pattern, the top, ``a``, away from the player;
    :attr:`LAMPS` names each. Every lamp is lit by one dust end pointing
    into it: ``a`` from the far side, ``c`` from the east, ``e`` and ``g``
    from the west, ``g``'s end passing between ``f`` and ``e``, as the
    design has it -- and ``f``, ``b`` and ``d`` each through a corner cell
    of the 3 by 5 rectangle, ``f`` from its far west corner, ``b`` from its
    far east corner and ``d`` from its near west corner, where the sides
    the design names for them stand against other lines or outside the
    box. Those three corners hold the dust that lights their segment, and
    glow with it. Behind the levers, north, the term field:
    a three-by-three grid of term blocks at ``up=1``, each reading the
    rails run on the floor along it by a dust climbing into its side and
    the rails run a deck up, at ``up=2``, by a dust dropping into its
    other sides, its torch on top lighting the block over it, whose top is
    where the term's line starts at ``up=4``. The term lines run at
    ``up=4``, and at ``up=6`` where one crosses another, to the seven
    output blocks at ``up=4`` west of the field, each output torch hanging
    on its block's south side and the line under it stepping down to the
    lamp. The inverters of ``a`` and ``d`` are wall torches in the floor
    course hung on their levers' blocks, each lighting the block over it;
    those of ``b`` and ``c`` hang on blocks their levers' lines point into.
    Lines longer than a dust reaches carry repeaters at delay 1. In all,
    1,165 blocks in a box 29 across, 8 up and 22 out: past the design's
    soft limits of 700 blocks and 24 by 8 by 24, since the term field alone
    is 13 by 13 and its nets run to output blocks beside it.

    Ports ``d``, ``c``, ``b`` and ``a``, each a lever worked by hand from
    the south, its stand the floor block south of it. Nets ``a``, ``b``,
    ``c`` and ``d``, each a lever and the lamps it alone changes from code
    0 (:data:`NETS`). No volume, no block entities, no needs.

    **At rest** every lever is off and it shows 0: six lamps lit and ``g``
    dark, every torch and lamp written as :func:`signals` gives code 0, and
    the dust settled by the circuit.

    **It may blink.** Segment ``f`` is dark before and after the flips 1 to
    3, 3 to 7 and 11 to 15, and can show lit for a fraction of a second
    between them -- a term that goes off is two ticks ahead of one that
    comes on through an inverted rail, and which of two torch ticks due in
    one game tick runs first is the layout's and the site's. No read is
    taken before :data:`SETTLE` ticks after a lever.

    **Mirrored, it reads backwards.** A mirrored frame keeps each lamp's
    segment and moves it to the other side, so ``f`` and ``b``, and ``e``
    and ``c``, trade places and every digit shows as in a mirror -- 2 in
    the shape of a 5 -- and its levers are ``a``, ``b``, ``c`` and ``d``,
    1, 2, 4 and 8, from the left. The game runs the mirrored frames and
    passes them, since the scenario reads each lamp by its segment, not
    the picture they make; :meth:`describe` says so, and a digit meant to
    be read is laid unmirrored, facing any way.

    **The twin** (:meth:`twin`) is the same parts with segment ``g``'s
    output block, :data:`TWIN_BLOCK`, glass: its torch never goes out and
    ``g`` is lit at rest, so the static check finds ``g`` unreached on the
    nets ``b``, ``c`` and ``d``, and the game fails it at the read at rest,
    code 0.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`), that is no plain block, or that is no
    conductor -- glass. Stone, smooth stone, stone bricks and planks carry
    it.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    TABLE = TABLE
    GRAY = GRAY
    SETTLE = SETTLE
    LONGEST = LONGEST
    #: The levers by name: local cells.
    LEVERS = _LEVERS
    #: The lamps by segment: local cells.
    LAMPS = _LAMPS
    #: Each lever's stand: the floor block south of it.
    STANDS = MappingProxyType({name: (cell[0], -1, cell[2] + 1)
                               for name, cell in _LEVERS.items()})
    #: The floor block a player comes from, one beyond the stands.
    DOORSTEP = (3, -1, 2)
    TWIN_BLOCK = TWIN_BLOCK

    __slots__ = ("_casing", "_memo")

    def __init__(self, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a SevenSegment is immutable")

    def __delattr__(self, name):
        raise AttributeError("a SevenSegment is immutable")

    def __copy__(self) -> "SevenSegment":
        return self

    def __deepcopy__(self, memo) -> "SevenSegment":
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
        if not isinstance(other, SevenSegment):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((SevenSegment, self._key()))

    def __repr__(self) -> str:
        return f"<SevenSegment casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        casing = self._casing
        rest = signals(0)
        if twin:
            rest = dict(rest, g=True)
        parts = []
        for cell, kind in CELLS.items():
            what = kind[0]
            if what == "block":
                if twin and cell == TWIN_BLOCK:
                    parts.append(Part.block(cell, _GLASS))
                else:
                    parts.append(Part.block(cell, casing, casing=_ROLE))
            elif what == "dust":
                parts.append(Part.dust(cell))
            elif what == "torch":
                parts.append(Part.torch(cell, on=kind[1],
                                        lit=rest[kind[2]]))
            elif what == "repeater":
                parts.append(Part.repeater(cell, toward=kind[1],
                                           powered=rest[kind[2]]))
            elif what == "lamp":
                parts.append(Part.lamp(cell, lit=rest[kind[1]]))
            else:
                parts.append(Part.lever(cell, on="down"))
        ports = [Port(lever, cell, "south", HAND, stand=self.STANDS[lever])
                 for lever, cell in _LEVERS.items()]
        nets = [Net(lever, (_LEVERS[lever],),
                    tuple(_LAMPS[seg] for seg in NETS[lever]))
                for lever in "abcd"]
        return Circuit(parts, name=name, ports=ports, nets=nets)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The digit, unplaced, named ``"seven-segment display"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(
            "seven-segment display", False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"seven-segment
        display, g on glass"``: segment ``g``'s output block glass, its
        torch and lamp lit at rest, every other cell as :meth:`circuit`
        lays it."""
        return self._memoized("twin", lambda: self._made(
            "seven-segment display, g on glass", True))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(count,)``, in the cells of the
        unturned circuit:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``:
           nothing changes at its first updates;
        2. seven ``Expect``s: every lamp as :data:`TABLE` shows code 0;
        3. the sixteen flips of :data:`GRAY`, 0, 1, 3, 2, ..., 8, 0, each
           a ``Use`` of the one lever that changes, ``Wait(SETTLE)`` and
           seven ``Expect``s of the new code, read at that tick;
        4. ``Unchanged("rest", name="restored")``: back at 0, every cell as
           it stood at rest.

        Seventeen reads of all seven lamps. No step needs a player, the sky
        or a dimension."""
        return (_count(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``seven_segment``, which must pass in every frame, and
        ``seven_segment_twin``, which must fail. No cross-run: a digit in
        another casing is ``static``, which the static checks judge
        whole."""
        scenarios = self.scenarios()
        return (("seven_segment", self.circuit(), scenarios, "pass"),
                ("seven_segment_twin", self.twin(), scenarios, "fail"))

    def describe(self) -> str:
        """What it shows, what is left to a hand and what it is honest
        about, in words: the lines a session's ``use()`` and the catalog's
        entry say."""
        return " ".join((
            "One digit: the four levers are 8, 4, 2 and 1 from the left, "
            "and the seven lamps beside them show the code they set, all "
            "off showing 0.",
            "Codes 10 to 15 show 2 to 7: the decoder does not test the 8 "
            "lever where the 4 or the 2 is set.",
            "A segment may blink for a fraction of a second while a lever "
            "changes -- f between 1 and 3, 3 and 7, or 11 and 15 -- and "
            f"every lamp has settled {SETTLE} game ticks after a lever.",
            "Throw one lever at a time and wait a second between throws: "
            "a torch thrown off eight times in three seconds burns out "
            "for eight seconds.",
            "A second digit is the same circuit laid again with its own "
            "four levers; nothing joins them.",
            "Laid mirrored, the other hand, it shows every digit as a "
            "mirror does -- f and b, and e and c, trade sides -- and its "
            "levers are 1, 2, 4 and 8 from the left: lay it unmirrored, "
            "facing any way, for digits that read."))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The digit stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, lever ``d`` at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The digit placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under lever ``d``: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _kept_casing(casing) -> BlockState:
    """``casing`` as the digit keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    rule's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its dust lies on and its torches stand and hang on",
                probe=_PROBE)
    written = check_state(casing).canonical()
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


#: A term block, where a refusal of the casing says it would have stood.
_PROBE = next(cell for cell, kind in CELLS.items()
              if kind[0] == "block"
              and CELLS.get((cell[0], cell[1] + 1, cell[2]), ())[:1]
              == ("torch",)
              and CELLS[(cell[0], cell[1] + 1, cell[2])][2] == "P1")


@lru_cache(maxsize=None)
def _count() -> Scenario:
    """SevenSegment's one scenario (:meth:`SevenSegment.scenarios`), built
    once."""
    def reads(code: int) -> list:
        lit = TABLE[code]
        return [Expect(_LAMPS[seg],
                       {"lit": "true" if seg in lit else "false"})
                for seg in "abcdefg"]

    steps = [Snapshot("rest"), Wake(), Unchanged("rest")] + reads(0)
    for before, after in zip(GRAY, GRAY[1:]):
        changed = before ^ after
        lever = next(name for name, value in LEVER_VALUES.items()
                     if value == changed)
        steps += [Use(_LEVERS[lever]), Wait(SETTLE)] + reads(after)
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("count", tuple(steps))


def _rebuilt(casing) -> SevenSegment:
    """A digit rebuilt through its constructor, which is how one
    unpickles."""
    return SevenSegment(casing=casing)
