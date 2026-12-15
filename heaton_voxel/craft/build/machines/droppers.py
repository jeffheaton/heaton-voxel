"""Droppers: a column of droppers that lifts items up into a chest.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule DropperElevator``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`DropperElevator`, of the family ``droppers``, which answers the
catalog's "water streams, item elevators" for the item elevator; the water
stream and the bubble lift are tranche C's.

**Where the design came from.** A column of droppers clocked to pass items
up is common knowledge of the game (the Minecraft Wiki's "Tutorials/Item
transportation" describes one in words). This layout is the later track's
group 9 design's (``later/group9/DESIGN.md`` 4.1), drawn from the game's
own ``DispenserBlock``, ``DropperBlock``, ``DiodeBlock``,
``RedstoneTorchBlock`` and ``DefaultRedstoneWireEvaluator`` (javap 26.4)
and changed by its development runs of 2026-12-14
(``later/group9/proto/liftlay.py``, the layout that ran). No grid was
consulted.

**A dropper hears its tap and nothing else** (the design's section 2). A
dropper is powered by what would power the cell above it as well as its
own (``hasNeighborSignal(pos) || hasNeighborSignal(pos.above())``), and
hears of a change only when something updates it: rising with
``triggered`` false it schedules its tick 4 on, and falling it clears
``triggered``. So each dropper's *tap*, a block of casing beside it, is
powered by one repeater, and nothing else that changes may update the
dropper: a repeater that changes updates the block it faces and that
block's other neighbors, and dust or a torch that changes updates every
cell within taxicab distance 2 of it. The first development run (``lift1``)
had the return run two cells from the column, its dust in a straight line
two from a dropper: its fall came 4 ticks after that dropper's own tap
fell, while the tap above was on, so the dropper read quasi-power,
triggered again and was left ``triggered=true`` after the stop, one a
unit, in every copy at 2 and 3 units. Moved a cell out (``lift2``), the
fault went. The rule refuses, over its own parts as its circuit is made,
everything that would bring it back, and power reaching the chest's cell,
which the top dropper reads as the cell over it (:class:`DropperElevator`'s
docstring).

**The three-phase feed.** A held ``RepeaterClock((1, 1))`` sends its square
wave, 6 ticks on and 6 off, up a chain that climbs round the column, 8
ticks a level: a repeater ``R`` powers each level's tap, and a second
repeater ``C`` reads the tap and hands the wave up a level. 8 of 12 is a
lag of more than half the period and less than the whole, so when a tap
falls the tap above is off, and every dropper fires once a period: one
item enters the column a period and each climbs a level every 8 ticks.

Run in the game's test server in all eight frames at 1, 2 and 3 units
(``lift-full``, every hash class and seamed residue once, and ``exact``,
the ``lift`` scenario as written here): every copy of every rule frame
held, and every copy of the twin failed.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...blockinfo import check_state
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .parts import Part
from .scenario import (
    Holds,
    Lying,
    Put,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from .stock import SORTED_FIRST
from .timing import RepeaterClock, _one_block

__all__ = ["DropperElevator"]

#: The rule's name, as its refusals say it.
_RULE = "DropperElevator"

#: The circuit's name, and its twin's.
_NAME = "dropper elevator"
_TWIN_NAME = "dropper elevator, its first chain repeater turned round"

#: The casing role of every casing cell (``casing.ROLES``).
_ROLE = "line"

#: The most units, sixty levels: a choice, since the arithmetic has none.
_MOST = 20

#: The item the samples lift: the iron ingot, under the name ``stock``
#: gives it.
_ITEM = SORTED_FIRST

#: Where the clock's loop block stands, local: the clock moved 10 west.
_CLOCK_AT = (-10, 0, 0)

#: The clock's delays, and its period in game ticks.
_DELAYS = (1, 1)
_PERIOD = 12

#: Game ticks a level: the chain's two repeaters of delay 2.
_LAG = 8

#: The ticks the first item takes beyond ``8 H``, and the stop beyond it.
_FIRST = 8
_STOPPED = 6
#: The ``Still`` after the stop is given ``8 H + 26`` ticks.
_STILL = 26

#: The items each sample lifts, and the restart's.
_LIFTED = 16
_RESTARTED = 8
#: Ticks after the pull the restart pushes the lever back, with items in
#: the column, and the windows it gives the box to come still and the
#: chest to fill: what ``liftx1`` ran.
_HALT_AFTER = 67
_RESTART_STILL = 300
_RESTART_WITHIN = 400
#: The count the restart runs at.
_RESTART_UNITS = 2

#: The compass words and their local steps.
_STEP = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
         "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
_OPPOSITE = {"north": "south", "south": "north", "west": "east",
             "east": "west", "up": "down", "down": "up"}
_TURN = ("east", "south", "west", "north")

_DROPPER = "minecraft:dropper"
_REPEATER = "minecraft:repeater"
_COMPARATOR = "minecraft:comparator"
_DUST = "minecraft:redstone_wire"
_TORCHES = ("minecraft:redstone_torch", "minecraft:redstone_wall_torch")
_REDSTONE_BLOCK = "minecraft:redstone_block"

#: How far a dust or a torch that changes reaches: every cell within this
#: taxicab distance of it is updated.
_REACH = 2

#: The return run round the south side, three cells out, ``(across,
#: out)``, in the order the wave runs along it.
_RETURN = ((1, 3), (0, 3), (-1, 3), (-2, 3), (-3, 3), (-3, 2), (-3, 1))

#: The casing's rows beyond the role ``line``.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and every tap is the casing: a repeater powers "
    "it, the dropper beside it reads it and a second repeater reads it, as "
    "the clock's loop block and lever's block are")
_NO_TORCH = ("a wall torch does not hang on its {side} side, where the "
             "clock's {which} torch hangs")
_NO_LEVER = ("a lever does not hang on its north side, where the clock's "
             "lever hangs")


def _rot(cell, turns: int) -> tuple:
    """``cell`` turned ``turns`` quarter turns clockwise seen from above,
    about the column."""
    x, y, z = cell
    for _ in range(turns % 4):
        x, z = -z, x
    return (x, y, z)


def _turned(side: str, turns: int) -> str:
    return _TURN[(_TURN.index(side) + turns) % 4]


def _counted(count) -> int:
    """``count`` as a :class:`DropperElevator` keeps it, or the refusal
    saying why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of units, 1 to "
                        f"{_MOST}, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} lifts 1 unit or more, not {count}")
    if count > _MOST:
        raise NBTError(f"{_RULE} lays {_MOST} units at most, {3 * _MOST} "
                       f"levels, not {count}: a choice, since its arithmetic "
                       f"has no limit")
    return count


def _kept_casing(casing) -> BlockState:
    """``casing`` as the lift keeps it: refused as a Mix or a Material, then
    held to the role ``line`` (:func:`.casing.keep`), then to the rows the
    clock's and the taps' casing must meet: that it conducts, that a wall
    torch hangs on its east and its south side and a lever on its north
    side, as they hang in the unturned layout."""
    _one_block(casing, _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its dust and repeaters stand on, its clock's torches "
                       "and lever hang on, and its taps are",
                probe=(-1, 0, 0))
    written = check_state(casing).canonical()
    found = facts(written.name, written.properties)
    if not found.conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    for side, which in (("east", "loop's"), ("south", "hold's")):
        if not found.holds(side):
            raise NBTError(f"{_RULE} refuses casing={written}: "
                           + _NO_TORCH.format(side=side, which=which))
    # RepeaterClock's row, kept beside the clock's two torch rows. No block
    # of 26.4's registry, at its default state, that keep() and the rows
    # above pass fails it (315 do pass, 2026-12-14), so no test reaches it.
    if not found.holds("north"):
        raise NBTError(f"{_RULE} refuses casing={written}: {_NO_LEVER}")
    return kept


def _module(level: int, turns: int, casing: BlockState, parts: list,
            c_reversed: bool = False) -> None:
    """One level's module, drawn on the west side and turned ``turns``
    quarter turns clockwise seen from above: the tap, ``R`` into it, the
    feed dust, ``C`` reading the tap, its output dust, and the casing under
    the two repeaters and the two dusts."""
    def at(x, z, dy=0):
        px, _, pz = _rot((x, 0, z), turns)
        return (px, level + dy, pz)

    def block(x, z, dy=0):
        parts.append(Part.block(at(x, z, dy), casing, casing=_ROLE))

    block(-1, 0)
    parts.append(Part.repeater(at(-2, 0), toward=_turned("east", turns),
                               delay=2))
    parts.append(Part.dust(at(-3, 0)))
    parts.append(Part.repeater(
        at(-1, -1), toward=_turned("south" if c_reversed else "north", turns),
        delay=2))
    parts.append(Part.dust(at(-1, -2)))
    for x, z in ((-2, 0), (-3, 0), (-1, -1), (-1, -2)):
        block(x, z, -1)


def _unit(j: int, casing: BlockState, parts: list, twin: bool) -> None:
    """Unit ``j``'s 48 blocks: its three droppers, its three modules, the
    two links between them and its return run."""
    base = 3 * j
    for level in range(3):
        parts.append(Part.dropper((0, base + level, 0), firing="up"))
    _module(base, 0, casing, parts, c_reversed=twin and j == 0)
    parts.append(Part.block((-1, base, -3), casing, casing=_ROLE))
    parts.append(Part.dust((-1, base + 1, -3)))
    _module(base + 1, 1, casing, parts)
    parts.append(Part.block((3, base + 1, -1), casing, casing=_ROLE))
    parts.append(Part.dust((3, base + 2, -1)))
    _module(base + 2, 2, casing, parts)
    for x, z in _RETURN:
        parts.append(Part.dust((x, base + 2, z)))
        parts.append(Part.block((x, base + 1, z), casing, casing=_ROLE))


def _head(casing: BlockState) -> list:
    """The head: the clock moved to :data:`_CLOCK_AT`, its 27 blocks as they
    are, and one repeater reading its lamp's block, on casing."""
    clock = RepeaterClock(_DELAYS, casing=casing)
    parts = list(clock.circuit().moved(*_CLOCK_AT).parts)
    feed = _plus(_CLOCK_AT, (6, 0, 0))
    parts.append(Part.repeater(feed, toward="east", delay=1))
    parts.append(Part.block(_plus(feed, (0, -1, 0)), casing, casing=_ROLE))
    return parts


def _plus(a, b) -> tuple:
    return tuple(p + q for p, q in zip(a, b))


def _layout(n: int, casing: BlockState, twin: bool) -> tuple:
    """The parts of :class:`DropperElevator`'s table at ``n`` units, unit
    0's first ``C`` turned round where ``twin``, and the tiles' unit and
    tail."""
    head = _head(casing)
    parts: list = list(head)
    for j in range(n):
        _unit(j, casing, parts, twin)
    chest = (0, 3 * n, 0)
    parts.append(Part.chest(chest, front="south"))
    first: list = []
    _unit(0, casing, first, False)
    unit = tuple(sorted(part.at for part in first))
    return parts, unit, (chest,)


def _output(state: BlockState) -> str:
    """The side a repeater's or a comparator's signal leaves by: the
    opposite of its ``facing``, which is its input side."""
    return _OPPOSITE[state.properties["facing"]]


def _taxicab(a, b) -> int:
    return sum(abs(p - q) for p, q in zip(a, b))


def _beside(cell) -> tuple:
    """The six cells beside ``cell``."""
    return tuple(_plus(cell, step) for step in _STEP.values())


def _checked(parts) -> None:
    """The rule the lift stands on, over its own parts: each dropper is
    powered and updated by its own tap's repeater and by nothing else that
    changes. A dropper reads what powers the cell over it as well as its
    own (``hasNeighborSignal(pos.above())``), so the top dropper, whose
    cell over it is the chest and no dropper, reads that cell -- its
    *quasi cell* -- and is held there to what could power it: what the
    four rules say of the droppers, each with a second half for the quasi
    cell. Refused as an ``NBTError`` naming the first cell that breaks it,
    the rules in order and the cells of each in sorted order:

    1. a repeater or a comparator facing into a dropper;
    2. a tap -- a block that conducts, beside a dropper at its own level,
       that a repeater faces into -- that touches a second dropper, or a
       repeater or a comparator other than a dropper's own tap repeater
       facing a cell beside that dropper; and a repeater or a comparator
       facing into the quasi cell or into a block that conducts beside it;
    3. a redstone torch within taxicab distance 2 of a dropper, or a block
       of redstone beside one; and a redstone torch or a block of redstone
       beside the quasi cell, or a torch beside a block that conducts
       beside it;
    4. any dust within taxicab distance 2 of a dropper; and dust beside the
       quasi cell or beside a block that conducts beside it.

    The quasi cell's halves ask only what could power it, since an update
    to the chest updates no dropper. A lever or a button is no part of any
    rule here."""
    states = {cell: state for part in parts
              for cell, state in part.cells.items()}
    droppers = sorted(cell for cell, state in states.items()
                      if state.name == _DROPPER)
    dropped = set(droppers)
    quasi = sorted((_plus(d, _STEP["up"]), d) for d in droppers
                   if _plus(d, _STEP["up"]) not in dropped)
    # Each quasi cell's bridges, the blocks that conduct beside it, and the
    # cells a torch or dust could power it from: beside it, or beside one
    # of its bridges.
    bridges = {q: [c for c in _beside(q)
                   if c not in dropped and _conducts(states.get(c))]
               for q, _ in quasi}
    powers = {q: ({q} | set(_beside(q))
                  | {n for b in bridges[q] for n in _beside(b)})
              for q, _ in quasi}
    diodes = sorted((cell, state) for cell, state in states.items()
                    if state.name in (_REPEATER, _COMPARATOR))
    faced = [(cell, state, _plus(cell, _STEP[_output(state)]))
             for cell, state in diodes]
    for cell, state, into in faced:
        if into in dropped:
            raise NBTError(
                f"{_RULE} refuses its layout: the {_word(state)} at {cell} "
                f"faces into the dropper at {into}, which it would power as "
                f"a block, and with it the droppers above and below it and, "
                f"by quasi-connectivity, a fourth")
    for dropper in droppers:
        around = set(_beside(dropper))
        facing = [(cell, state, into) for cell, state, into in faced
                  if into in around]
        own = [(cell, state, into) for cell, state, into in facing
               if state.name == _REPEATER and into[1] == dropper[1]
               and _conducts(states.get(into))]
        if own:
            cell, _, tap = own[0]
            others = sorted(other for other in dropped & set(_beside(tap))
                            if other != dropper)
            if others:
                raise NBTError(
                    f"{_RULE} refuses its layout: the tap at {tap}, which "
                    f"the repeater at {cell} powers for the dropper at "
                    f"{dropper}, touches a second dropper at {others[0]}, "
                    f"which would fire on the first one's wave")
        for cell, state, into in facing:
            if own and cell == own[0][0]:
                continue
            raise NBTError(
                f"{_RULE} refuses its layout: the {_word(state)} at {cell} "
                f"faces {into}, beside the dropper at {dropper}, and is not "
                f"that dropper's own tap repeater: a diode that changes "
                f"updates the neighbors of the block it faces, and an "
                f"update the dropper's own tap does not send can trigger it "
                f"out of phase")
    for q, dropper in quasi:
        for cell, state, into in faced:
            if into == q or into in bridges[q]:
                where = ("into the cell" if into == q
                         else f"into {into}, which conducts, beside the cell")
                raise NBTError(
                    f"{_RULE} refuses its layout: the {_word(state)} at "
                    f"{cell} faces {where} {q} over the top dropper at "
                    f"{dropper}: {_HELD_ON}")
    for cell, state in sorted(states.items()):
        if state.name in _TORCHES:
            near = [d for d in droppers if _taxicab(d, cell) <= _REACH]
            if near:
                raise NBTError(
                    f"{_RULE} refuses its layout: the redstone torch at "
                    f"{cell} is within taxicab distance {_REACH} of the "
                    f"dropper at {near[0]}: a torch that changes updates "
                    f"every cell that near, as dust does")
            near = [q for q, _ in quasi if cell in powers[q]]
            if near:
                raise NBTError(
                    f"{_RULE} refuses its layout: the redstone torch at "
                    f"{cell} can power {_over(near[0])}: "
                    f"{_HELD_ON}")
        if state.name == _REDSTONE_BLOCK:
            near = [d for d in droppers if _taxicab(d, cell) <= 1]
            if near:
                raise NBTError(
                    f"{_RULE} refuses its layout: the block of redstone at "
                    f"{cell} stands beside the dropper at {near[0]}, which "
                    f"it would power always")
            near = [q for q, _ in quasi if _taxicab(q, cell) <= 1]
            if near:
                raise NBTError(
                    f"{_RULE} refuses its layout: the block of redstone at "
                    f"{cell} stands beside {_over(near[0])}: {_HELD_ON}")
    for cell, state in sorted(states.items()):
        if state.name != _DUST:
            continue
        near = [d for d in droppers if _taxicab(d, cell) <= _REACH]
        if near:
            raise NBTError(
                f"{_RULE} refuses its layout: the dust at {cell} is within "
                f"taxicab distance {_REACH} of the dropper at {near[0]}: "
                f"dust that changes updates every cell that near, so its "
                f"fall can trigger the dropper while the tap above is on "
                f"and leave it triggered after the stop")
        near = [q for q, _ in quasi if cell in powers[q]]
        if near:
            raise NBTError(
                f"{_RULE} refuses its layout: the dust at {cell} can power "
                f"{_over(near[0])}: {_HELD_ON}")


def _conducts(state) -> bool:
    """Whether ``state`` is a block that conducts: what a tap is."""
    return state is not None and facts(state.name,
                                       state.properties).conductor


def _over(cell) -> str:
    """The quasi cell ``cell`` as a refusal names it."""
    return f"the cell {cell} over the top dropper"


#: Why power reaching the quasi cell is refused.
_HELD_ON = ("a dropper reads what powers the cell over it as well as its "
            "own, so it would be held on, and held on it fires once and "
            "never again")


def _word(state: BlockState) -> str:
    return "repeater" if state.name == _REPEATER else "comparator"


class DropperElevator:
    """A column of ``3 count`` droppers firing up into a chest, fed by a
    held clock's wave climbing round it: the catalog's "water streams, item
    elevators", for the item elevator. A stack put in the bottom dropper
    climbs whole into the chest while the lever is on, one item every 12
    ticks, each a level every 8.

    ``count`` is how many units of three levels, 1 to :attr:`MOST`, 20
    (:attr:`UNITS` are what the game runs; 4 to 20 are ``tiled``).
    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what a
    block update derives: every casing cell plays the role ``line``, as
    ``RepeaterClock``'s own floor course does, since the clock's cells and
    the taps share it.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=-1`` the floor course. The column is
    ``(0, L, 0)``, ``L`` from 0 to ``3 count - 1``, each a dropper firing
    up, under a chest at ``(0, 3 count, 0)``, its front south. Unit ``j``
    holds levels ``b = 3 j``, ``b + 1`` and ``b + 2``. One level's module,
    drawn on the west side:

    =====================  ================================================
    cell                   part
    =====================  ================================================
    ``(-1, L, 0)``         the tap: a block of casing beside the dropper
    ``(-2, L, 0)``         repeater ``R``, toward east into the tap, delay 2
    ``(-3, L, 0)``         the feed dust
    ``(-1, L, -1)``        repeater ``C``, toward north, reading the tap
                           from its south, delay 2
    ``(-1, L, -2)``        dust, ``C``'s output
    the four at ``L - 1``  casing, under the two repeaters and two dusts
    =====================  ================================================

    Level ``b`` has it as drawn; level ``b + 1`` turned a quarter clockwise
    seen from above (tap ``(0, b+1, -1)``, ``R`` ``(0, b+1, -2)`` toward
    south, feed ``(0, b+1, -3)``, ``C`` ``(1, b+1, -1)`` toward east, output
    ``(2, b+1, -1)``); level ``b + 2`` a half turn (tap ``(1, b+2, 0)``,
    ``R`` ``(2, b+2, 0)`` toward west, feed ``(3, b+2, 0)``, ``C`` ``(1,
    b+2, 1)`` toward south, output ``(1, b+2, 2)``). Each output climbs to
    the next feed by one dust on one block: ``(-1, b+1, -3)`` on ``(-1, b,
    -3)``, then ``(3, b+2, -1)`` on ``(3, b+1, -1)``. From the east module
    the return run goes round the south side three cells out, dust on
    casing at level ``b + 2``, ``(1, 3)``, ``(0, 3)``, ``(-1, 3)``, ``(-2,
    3)``, ``(-3, 3)``, ``(-3, 2)``, ``(-3, 1)`` as ``(across, out)``, from
    where the next unit's feed at ``(-3, b+3, 0)`` takes it up; the top
    unit's run feeds nothing. Every unit is unit 0 moved up.

    The head is ``RepeaterClock((1, 1), casing=casing)`` moved to ``(-10,
    0, 0)``, its 27 blocks as they are, its lamp at ``(-5, 0, 0)``, and one
    repeater at ``(-4, 0, 0)``, toward east, delay 1, on casing, reading
    the lamp's block and feeding ``(-3, 0, 0)``. ``30 + 48 count`` blocks
    (78, 126, 174) in a box 14 by ``3 count + 2`` by 8.

    **How it lifts.** Tap ``L`` rises ``12 + 8 L`` ticks after the pull
    and every 12 after; its dropper fires 4 later, and the item is in the
    dropper above 4 ticks before that dropper's tap rises. Tap ``L`` falls
    6 after it rose, when tap ``L + 1`` is off, so its dropper clears
    ``triggered`` and fires again next period. The first item is in the
    chest ``8 H + 8`` ticks after the pull, ``H = 3 count``, the ``k``-th
    ``12 (k - 1)`` later, and the box is still ``8 H + 6`` ticks after the
    push back (:meth:`arithmetic`).

    **What it refuses** of its own parts, as its circuit is made, each
    naming the cell -- the one thing all four keep is that a dropper is
    powered and updated by its own tap's repeater and nothing else that
    changes:

    1. a repeater or a comparator facing into a dropper;
    2. a tap that touches a second dropper, or a repeater or a comparator
       other than a dropper's own tap repeater facing a cell beside that
       dropper;
    3. a redstone torch within taxicab distance 2 of a dropper, or a block
       of redstone beside one;
    4. any dust within taxicab distance 2 of a dropper.

    A dropper also reads what powers the cell over it, and over the top
    dropper that cell is the chest, so rules 2 to 4 each hold the chest's
    cell too, to what could power it: no diode facing into it or into a
    block that conducts beside it, no block of redstone beside it, and no
    torch or dust beside it or beside a block that conducts beside it.
    Held on that way, the top dropper would fire once and never again. A
    lever or a button is no part of any rule. The layout meets them all:
    its nearest dust to a dropper is at taxicab 3 and its nearest torch at
    9. The checks are for whoever changes it; the twin breaks the second
    on purpose and is not held to them.

    **Ports**: ``enable``, the clock's lever at ``(-10, 0, -4)``, met from
    the north, a player standing on ``(-10, -1, -5)``; ``in`` (``item_in``)
    at the bottom dropper's south face; ``out`` (``item_out``) at the
    chest's south face. **Nets**: ``wave``, the lever to every dropper, and
    ``lift``, items, the bottom dropper to the chest. Both are not judged
    by the static checks -- the first runs through the clock's loop, the
    second through droppers -- so the lift is written at ``run`` or
    ``tiled`` only. No stroke. Every dropper and the chest written empty.
    **Tiles**: step ``(0, 3, 0)``, the unit unit 0's 48 cells, the tail the
    chest, the head the clock and its repeater. Positional: it holds dust.

    **The twin** (:meth:`twin`) is the lift with unit 0's first ``C``, at
    ``(-1, 0, -1)``, turned round: tap 1 never rises, the stack sits in
    dropper 1 and the chest stays empty. Nothing spills, and no static
    check refuses it. It declares no tiles.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them), less than 1, or more than
    :attr:`MOST` (an ``NBTError``). For ``casing``: ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's ``ValueError``);
    a block, property or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), is no plain block, does not conduct, or on
    whose east or south side a wall torch, or on whose north side a lever,
    does not hang. And the layout itself is held to the four rules above.

    Immutable and hashable: equal to another when its count and casing are.
    A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The counts the catalog samples, which the game runs.
    UNITS = (1, 2, 3)
    #: The most units: a choice.
    MOST = _MOST
    #: The bottom dropper, the in port: local (across, up, out).
    BOTTOM = (0, 0, 0)
    #: The clock's lever, the enable port, and the floor block a player
    #: stands on to work it: the world's, not the machine's.
    LEVER = _plus(_CLOCK_AT, RepeaterClock.LEVER)
    STAND = _plus(_CLOCK_AT, RepeaterClock.STAND)
    #: The clock's lamp, and the repeater reading it into the chain.
    LAMP = _plus(_CLOCK_AT, RepeaterClock.LAMP)
    FEED = _plus(_CLOCK_AT, (6, 0, 0))
    #: Unit 0's first ``C``: the twin turns it round.
    FIRST_C = (-1, 0, -1)
    #: The step from one unit to the next.
    STEP = (0, 3, 0)
    #: The item the samples lift.
    ITEM = _ITEM

    __slots__ = ("_count", "_casing", "_memo")

    def __init__(self, count, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})
        layout = _layout(self._count, self._casing, False)
        _checked(layout[0])
        self._memo["layout"] = layout

    def __setattr__(self, name, value):
        raise AttributeError("a DropperElevator is immutable")

    def __delattr__(self, name):
        raise AttributeError("a DropperElevator is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "DropperElevator":
        return self

    def __deepcopy__(self, memo) -> "DropperElevator":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many units, 1 to :attr:`MOST`."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def height(self) -> int:
        """``H``, how many droppers: ``3 count``."""
        return 3 * self._count

    @property
    def droppers(self) -> tuple:
        """Every dropper, local, the bottom one first."""
        return tuple((0, level, 0) for level in range(self.height))

    @property
    def chest(self) -> tuple:
        """The chest's local cell, ``(0, 3 count, 0)``: the out port."""
        return (0, self.height, 0)

    @property
    def taps(self) -> tuple:
        """Each level's tap, local, the bottom one first."""
        found = []
        for j in range(self._count):
            base = 3 * j
            for level, turns in ((0, 0), (1, 1), (2, 2)):
                x, _, z = _rot((-1, 0, 0), turns)
                found.append((x, base + level, z))
        return tuple(found)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, DropperElevator):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((DropperElevator, self._key()))

    def __repr__(self) -> str:
        return (f"<DropperElevator count={self._count} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`DropperElevator`'s docstring, unit 0's
        first ``C`` turned round where ``twin``, with its tiles where it is
        not."""
        if twin:
            layout = _layout(self._count, self._casing, True)
        else:
            layout = self._memo["layout"]
        parts, unit, tail = layout
        return Circuit(
            parts, name=name,
            ports=[Port("enable", self.LEVER, "north", HAND,
                        stand=self.STAND),
                   Port("in", self.BOTTOM, "south", "item_in"),
                   Port("out", self.chest, "south", "item_out")],
            nets=[Net("wave", (self.LEVER,), self.droppers),
                  Net("lift", (self.BOTTOM,), (self.chest,), kind="items")],
            tiles=None if twin else Tiles(self._count, self.STEP, unit,
                                          tail=tail))

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The lift, unplaced, named ``"dropper elevator"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"dropper elevator, its
        first chain repeater turned round"``: the same parts with unit 0's
        first ``C``, at :attr:`FIRST_C`, toward south, into the tap, so tap
        1 never rises. It differs from :meth:`circuit` in that one repeater
        and declares no tiles. Only the twin of 1 unit is run."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def arithmetic(self) -> dict:
        """The ticks :meth:`scenarios`' ``lift`` measures, ``{name:
        ticks}``, with ``H = 3 count``: ``first``, the first item in the
        chest ``8 H + 8`` ticks after the pull; ``all``, the sixteenth
        ``12 x 15`` later, ``8 H + 188``; and ``stopped``, the box still
        ``8 H + 6`` ticks after the push back. 32, 212 and 30 at 1 unit;
        56, 236 and 54 at 2; 80, 260 and 78 at 3: what ``lift-full`` and
        ``exact`` measured in every copy."""
        h = self.height
        first = _LAG * h + _FIRST
        return {"first": first,
                "all": first + _PERIOD * (_LIFTED - 1),
                "stopped": _LAG * h + _STOPPED}

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: ``{"lift": arithmetic()}``. The restart's ticks rest on
        the phase the clock is stopped in and are no measure here."""
        return {"lift": self.arithmetic()}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame. ``(lift,)``, and
        at 2 units ``(lift, restart)``.

        ``lift``: ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest",
        name="at_rest")``; 16 iron ingots put in the bottom dropper and the
        lever pulled; the chest holding 1 within ``8 H + 8`` (``first``) and
        16 within ``8 H + 188`` (``all``); every dropper empty
        (``empty_<L>``) and nothing lying in the box grown by one
        (``none_loose``); the lever pushed back and the box still within
        ``8 H + 26`` (``stopped``); and ``Unchanged("rest",
        name="restored")``. Both windows are the arithmetic to the tick.

        ``restart``: 8 ingots put in and the lever pulled, pushed back 67
        ticks later with items in the column, the box still within 300
        (``halted``) and its states as at rest (``rest_again``: what the
        droppers hold is not compared); the lever pulled again and the
        chest holding all 8 within 400 (``all``); the lever pushed back,
        still within 300 (``stopped``), as at rest (``restored``), and
        nothing lying (``none_loose``)."""
        found = (_lift(self._count),)
        if self._count == _RESTART_UNITS:
            found += (_restart(self._count),)
        return found

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin, ``(lift,)``: it fails at
        ``first``."""
        return (_lift(self._count),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``dropper_elevator_<n>``, which must pass in every frame; and, for
        one unit only, ``dropper_elevator_1_twin``, its twin, asked
        :meth:`twin_scenarios`, which must fail at ``first``."""
        n = self._count
        found = ((f"dropper_elevator_{n}", self.circuit(), self.scenarios(),
                  "pass"),)
        if n == 1:
            found += ((f"dropper_elevator_{n}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the lift asks of whoever keeps it, one sentence a line: how
        it is worked and fed, how the bottom dropper is reached, how fast
        it lifts, what it refuses, and what it is proven by. The words for
        the way to the bottom dropper are the rule's own, as designed facing
        south, with no frame in them; ``examples/dropper_elevator.py`` leaves
        that line out and says it again by world cells, turned."""
        n, h = self._count, self.height
        units = "1 unit" if n == 1 else f"{n} units"
        ticks = self.arithmetic()
        return "\n".join((
            f"A dropper elevator of {units}, {h} droppers: put a stack in "
            f"the bottom dropper, pull the lever on the clock (enable), and "
            f"the stack climbs into the chest {h} blocks up, the first item "
            f"{ticks['first']} ticks after the pull and one every "
            f"{_PERIOD} ticks after, 64 in {ticks['first'] + _PERIOD * 63} "
            f"ticks; push the lever back once it is in.",
            "The bottom dropper is reached from the north, between the "
            "clock and the column: step over the feed dust or the repeater "
            "just west of the column, which walking breaks neither of, into "
            "the pocket south of the bottom dropper, and open its south "
            "face. Its other faces cannot be stood at.",
            "Items go in at the bottom dropper and nowhere else; a mixed "
            "feed climbs whole, each item drawn from a random slot.",
            "Keep dust, torches and diodes away from the column and the "
            "chest: a dropper must hear its own tap and nothing else, so "
            "dust or a torch within two blocks of a dropper, or a diode "
            "facing a block beside one, can leave it triggered after the "
            "stop, and power reaching the chest's cell holds the top "
            "dropper on.",
            f"It lays {_MOST} units at most, {3 * _MOST} levels: a choice.",
            "Its wave runs through the clock's loop and its items through "
            "droppers, neither of which the static checks follow, so it is "
            "written at run, where a verdict covers it, or at tiled; "
            "proof='static' writes none.",
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lift stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the bottom dropper at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lift placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the bottom dropper:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _box(n: int) -> tuple:
    """The lift's box at ``n`` units, unplaced, grown by one: where nothing
    may lie loose."""
    return ((-11, -2, -5), (4, 3 * n + 1, 4))


@lru_cache(maxsize=None)
def _lift(n: int) -> Scenario:
    """DropperElevator's ``lift`` at ``n`` units, built once a count."""
    h = 3 * n
    lever, chest = DropperElevator.LEVER, (0, h, 0)
    low, high = _box(n)
    first = _LAG * h + _FIRST
    steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
             Put(DropperElevator.BOTTOM, _ITEM, _LIFTED), Use(lever),
             Holds(chest, _ITEM, 1, within=first, name="first"),
             Holds(chest, _ITEM, _LIFTED,
                   within=first + _PERIOD * (_LIFTED - 1), name="all")]
    steps += [Holds((0, level, 0), None, 0, name=f"empty_{level}")
              for level in range(h)]
    steps += [Lying(low, high, None, 0, name="none_loose"),
              Use(lever), Still(timeout=_LAG * h + _STILL, name="stopped"),
              Unchanged("rest", name="restored")]
    return Scenario("lift", tuple(steps))


@lru_cache(maxsize=None)
def _restart(n: int) -> Scenario:
    """DropperElevator's ``restart`` at ``n`` units, built once a count."""
    h = 3 * n
    lever, chest = DropperElevator.LEVER, (0, h, 0)
    low, high = _box(n)
    steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
             Put(DropperElevator.BOTTOM, _ITEM, _RESTARTED), Use(lever),
             Wait(_HALT_AFTER), Use(lever),
             Still(timeout=_RESTART_STILL, name="halted"),
             Unchanged("rest", name="rest_again"),
             Use(lever),
             Holds(chest, _ITEM, _RESTARTED, within=_RESTART_WITHIN,
                   name="all"),
             Use(lever), Still(timeout=_RESTART_STILL, name="stopped"),
             Unchanged("rest", name="restored"),
             Lying(low, high, None, 0, name="none_loose")]
    return Scenario("restart", tuple(steps))


def _rebuilt(count, casing) -> DropperElevator:
    """A lift rebuilt through its constructor, which is how one
    unpickles."""
    return DropperElevator(count, casing=casing)
