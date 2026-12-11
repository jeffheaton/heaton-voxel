"""The 4x4 piston door: a doorway four wide and four high, family
``doors4``.

One rule stands here, :class:`PistonDoor4`, which answers the catalog's
request "piston door 4×4", the plan's ``PistonDoor(4,4)``: its layout
shares nothing with :class:`~.pistons.PistonDoor`'s 2x2, so it is a rule of
its own, in :class:`~.door3.PistonDoor3`'s mold, and ``PistonDoor(4, 4,
...)`` refuses naming it.

**Where the design came from.** :class:`~.door3.PistonDoor3`'s double
extender, carried by a sticky block and pulled home by an observer's pulse,
four times over; and the game's own ``PistonBaseBlock``,
``PistonStructureResolver``, ``HoneyBlock``, ``SlimeBlock``,
``ObserverBlock`` and ``RedstoneWireBlock`` (javap 26.3; each is in
26.4's jar under that name, and the door ran at 26.4). Glass carrying dust
up a stair and never down is standard redstone technique (Minecraft Wiki,
"Redstone circuits"); the layout, the power map, the obsidian round
the carriers and the delays are ours. The mechanism is the later track's
seventh group's prototype (``later/group7/proto/door4.py``), run on twelve
levers in air; the one lever's wiring was drawn over it in that group's
segment S2. Its third round (``later/group7/s2/door4w.py``, ``door()``)
is this layout but for the two blocks under the bottom back pistons,
stone there and obsidian here (:attr:`PistonDoor4.BASES`); its fourth,
this rule's own :meth:`~PistonDoor4.cases`, is this layout cell for cell.
Each ran in all eight turns on 2026-12-10 at 26.4 as a development run
that wrote nothing -- standing free, and boxed in stone in every empty
cell of its box grown by one that is no volume cell -- and passed in 32
copies of 32 each, shut 15 ticks after the pull and open 16 after the
push back, the fourth's twin failing in every copy. The game's own
verdicts are the ``doors4`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from .casing import keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    Expect,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
)

__all__ = ["PistonDoor4"]

#: The circuit's name, and its twin's.
_NAME = "piston door 4x4"
_TWIN_NAME = "piston door 4x4, lower east front piston not sticky"

#: The rule's name, as its refusals say it.
_RULE = "PistonDoor4"

#: The casing roles (``casing.ROLES``): the casing cells carry or stand
#: under the signal, and the leaves are carried.
_CASING_ROLE = "line"
_LEAF_ROLE = "leaf"

#: The door's own rows, beyond the roles.
_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must pass "
                    "through the block it stands on to the dust beside it "
                    "and under it, each side feed's through the block "
                    "behind its side pistons, and each observer's pulse "
                    "through the block it faces and the block beside its "
                    "front piston's home")
_NO_FULL_TOP = ("a walker crosses the bottom row's leaves, the doorway's "
                "floor at rest: its top is not full")


def _arithmetic(side: int, hold: int, back: int) -> MappingProxyType:
    """The door's arithmetic, in ticks, for repeater delays totaling
    ``side`` before each side block, ``hold`` before each hold anchor and
    ``back`` before each back piston: each line ``(tick, what happens)``
    from the pull (``shutting``) or the push back (``opening``), and
    ``closed`` and ``opened``, the ticks the box goes still at. A repeater
    of delay ``d`` passes an edge ``2 d`` ticks on, and two in a row their
    sum; a piston's block event runs in the tick it is powered after a
    scheduled tick, and in the next tick after a moving piston sets its
    block down, a block entity's tick (``ServerLevel.runBlockEvents``,
    javap 26.3, the method in 26.4's jar too, where the door ran); a
    stroke sets its block down 2 ticks after it starts; an observer's
    pulse starts 2 ticks after what it watches changes and lasts 2.

    The table holds only for ``0 < side < hold < back``: opening, the side
    pistons must take their leaves home before a carrier moves, or it
    would drag a side leaf into an anchor, and the fronts must pull before
    the backs; shutting, a front piston must find its hold anchor powered
    as it lands. Only the rule's own totals, 2, 3 and 5, have been run in
    the game (``closed`` 15, ``opened`` 16); the rest is the arithmetic's
    answer."""
    if not (isinstance(side, int) and isinstance(hold, int)
            and isinstance(back, int) and 0 < side < hold < back):
        raise NBTError(f"the door's arithmetic holds only for repeater "
                       f"delays 0 < side < hold < back, not side {side!r}, "
                       f"hold {hold!r} and back {back!r}")
    sides, holds, backs = 2 * side, 2 * hold, 2 * back
    shutting = (
        (sides, "the eight side pistons go out, each pushing its leaf "
                "into the doorway's west or east column"),
        (holds, "the four hold anchors are powered"),
        (backs, "the four back pistons go out, each pushing its front "
                "piston, its carrier and its leaf a cell"),
        (backs + 2, "each front piston lands beside its powered hold "
                    "anchor"),
        (backs + 3, "each front piston goes out"),
        (backs + 5, "each carrier stands in the doorway's top or bottom "
                    "row and its leaf in the row inside it"),
    )
    opening = (
        (sides, "the eight side pistons go back, pulling their leaves "
                "home"),
        (holds, "each front piston goes back, pulling its carrier and "
                "leaf a cell"),
        (backs, "each back piston goes back, pulling its front piston "
                "home"),
        (backs + 2, "each observer's pulse reaches the block beside its "
                    "front piston's home as it lands"),
        (backs + 3, "each front piston goes out into the empty cell"),
        (backs + 4, "the pulse ends and each front piston goes back"),
        (backs + 6, "every carrier and leaf is home"),
    )
    return MappingProxyType({"shutting": shutting, "opening": opening,
                             "closed": shutting[-1][0],
                             "opened": opening[-1][0]})


class PistonDoor4:
    """A doorway four wide and four high, shut by sixteen sticky pistons
    at the pull of a lever and opened by its push back: the catalog's
    "piston door 4×4".

    ``casing`` names the block of the fifty-three casing cells and ``leaf``
    the block of the twelve leaves: each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both. The
    carriers (:attr:`HONEY`, :attr:`SLIME`), the twenty-six obsidian cells
    (:attr:`ANCHOR`) and the twenty-eight glass steps (:attr:`STEP`) are
    the mechanism's, not materials.

    **The scheme.** The doorway's west and east columns are filled by
    eight side pistons, one a cell; rows 1 and 3 are fed, and rows 0 and 2
    follow by quasi-connectivity. Its middle columns, 1 and 2, are two
    cells from the jambs, so each is filled from over the doorway and from
    under it by a double extender, :class:`~.door3.PistonDoor3`'s way: a
    back piston behind a front one moves a carrier and a leaf two cells,
    the carrier in the doorway's top or bottom row and the leaf in the row
    inside it. The carriers alternate so that two side by side never stick
    to each other -- honey over column 1 and slime over column 2, slime
    under column 1 and honey under column 2 -- and beside each carrier's
    two cells stands obsidian, which neither drags: the eight anchors in
    the door's plane, and sixteen more before and behind it, the
    threshold, ``(1..2, -2..-1, -1)`` and ``(1..2, -2..-1, 1)``, and the
    lintel's face, ``(1..2, 4..5, -1)`` and ``(1..2, 4..5, 1)``. Without
    them each bottom carrier drags the floor a walker steps on, and each
    top one the wall over the doorway.

    **The power map.** Each piston is held by one cell, which no other
    powers: a side piston by the block behind it in row 1 or 3; a top back
    piston by the air cell over it, a repeater facing into it, by
    quasi-connectivity alone, since a block there would power the front
    piston under it at home; a top front piston, pushed a cell, by the
    hold anchor in its row, ``(0, 5, 0)`` or ``(3, 5, 0)``; a bottom back
    piston by the block under it; a bottom front piston, pushed, by the
    transit anchor ``(0, -1, 0)`` or ``(3, -1, 0)``, by quasi-connectivity.
    At home a front piston is pulled by an observer's pulse: the top ones
    through a block beside the home cell, ``(0, 6, 0)`` or ``(3, 6, 0)``,
    the bottom ones through the rest anchor, ``(0, -2, 0)`` or ``(3, -2,
    0)``, by quasi-connectivity. No threshold or face cell is powered at
    either lever position, nor any dust pointed into one.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. The doorway is :attr:`DOORWAY`, ``(0..3, 0..3, 0)``, and ``c``
    below is 1 or 2, ``x`` 0 or 3:

    ==============================================  ========================
    cells                                           part
    ==============================================  ========================
    ``(-2, 0..3, 0)``; ``(-1, 0..3, 0)``            sticky pistons pushing
                                                    east; leaves
    ``(5, 0..3, 0)``; ``(4, 0..3, 0)``              sticky pistons pushing
                                                    west; leaves
    ``(-3, 1, 0)``, ``(-3, 3, 0)``, ``(6, 1, 0)``,  casing: the side blocks
    ``(6, 3, 0)``
    ``(c, 7, 0)``, ``(c, 6, 0)``                    sticky pistons pushing
                                                    down: back, front
    ``(c, 5, 0)``; ``(c, 4, 0)``                    honey at 1, slime at 2;
                                                    leaves
    ``(c, -4, 0)``, ``(c, -3, 0)``                  sticky pistons pushing
                                                    up: back, front
    ``(c, -2, 0)``; ``(c, -1, 0)``                  slime at 1, honey at 2;
                                                    leaves
    ``(x, 4, 0)``, ``(x, 5, 0)``, ``(x, -1, 0)``,   obsidian: the anchors
    ``(x, -2, 0)``
    ``(c, -2..-1, -1)``, ``(c, -2..-1, 1)``,        obsidian: the threshold
    ``(c, 4..5, -1)``, ``(c, 4..5, 1)``             and the lintel's face
    ``(c, 7, 1)``, ``(c, -4, 1)``                   observers watching
                                                    north, at each back
                                                    piston
    ``(c, 7, 2)``, ``(c, -4, 2)``                   casing: each
                                                    observer's output block
    ``(c, 6, 2)`` on casing ``(c, 5, 2)``;          dust: the top pull, into
    ``(x, 6, 2)``, ``(x, 6, 1)`` on casing          casing ``(x, 6, 0)``
    ``(x, 5, 2)``, ``(x, 5, 1)``
    ``(c, -3, 2)``, ``(x, -3, 2)`` on casing        dust: the bottom pull,
    ``(x, -4, 2)``; ``(x, -2, 1)`` on casing        into the rest anchors
    ``(x, -3, 1)``
    ``(-4, -1, 2)`` (:attr:`SWITCH`); ``(-4, 0,     casing; a lever on its
    2)`` (:attr:`LEVER`)                            top, off
    ``(-4, -2, 2)``, ``(-3, -3, 2)``, ``(-2, -4,    dust stepping down to
    2)``, ``(-1, -5, 2)``, each on casing           the bottom line
    ``(-1, -5, 3)``, ``(0..2, -5, 3)``,             dust, the bottom line,
    ``(4..5, -5, 3)``, each on casing; ``(3, -5,    each on casing; a
    3)`` on casing                                  repeater toward east,
                                                    delay 1
    ``(-3, -1..8, 2 or 3)``, ``(6, -4..5, 2 or      dust climbing the
    3)``, each on glass                             jambs, out 2 at odd
                                                    ``up`` and 3 at even
    ``(-2, 8, 3)`` on casing; ``(-1..2, 8, 3)``     a repeater toward east,
    on casing                                       delay 1; dust, the top
                                                    line
    ``(c, 8, 2)``, ``(c, 8, 1)``                    repeaters toward north,
                                                    delays 1 and 3, into
                                                    the air over each top
                                                    back piston
    ``(c, -5, 2)``, ``(c, -5, 1)`` on casing;       repeaters toward north,
    ``(c, -5, 0)``                                  delays 1 and 4;
                                                    obsidian, under each
                                                    bottom back
    ``(-3, 1, 1)``, ``(-3, 3, 1)``;                 repeaters toward north,
    ``(6, 1, 1)``, ``(6, 3, 1)``, each on casing    delay 2 west and 1
                                                    east, into the side
                                                    blocks
    ``(-2, 5, 0)``, ``(-1, 5, 0)``, ``(-2, -1,      repeaters toward east,
    0)``, ``(-1, -1, 0)``, each on casing           delays 1 and 2, into
                                                    the west hold anchors
    ``(5, 5, 0)``, ``(4, 5, 0)``, ``(5, -1, 0)``,   repeaters toward west,
    ``(4, -1, 0)``, each on casing                  delay 1, into the east
                                                    hold anchors
    ``(-3, 5, 0..1)``, ``(-3, -1, 0..1)``,          dust off each riser to
    ``(6, 5, 0..1)``, ``(6, -1, 0..1)``, each on    the hold repeaters
    glass
    ==============================================  ========================

    220 blocks -- 53 casing, 54 dust, 28 glass, 26 obsidian, 22
    repeaters, 16 sticky pistons, 12 leaves, 4 observers, 2 honey, 2 slime
    and a lever -- 11 across by 15 up by 5 out. The casing cells are marked
    ``casing="line"`` and the leaves ``casing="leaf"``.

    **The feeds.** The lever's block powers the dust beside it and under
    it: up the west jamb to the top line, down a stair to the bottom line,
    and from the bottom line's east end up the east jamb. Glass carries
    dust up a step and never down, so each riser climbs from its foot
    alone. Every feed's repeaters total one delay more than the plan's 1,
    2 and 4, since the top line and the east are reached through a
    refresher of delay 1: 2 before each side block (:attr:`SIDE_DELAY`), 3
    before each hold anchor (:attr:`HOLD_DELAY`) and 5 before each back
    piston (:attr:`BACK_DELAY`).

    **Volume.** The doorway, ``sweep``; the sixteen cells before it and
    the sixteen behind it, ``(0..3, 0..3, -1)`` and ``(0..3, 0..3, 1)``,
    ``access``; and nine cells ``clear`` (:attr:`CLEAR`): the seven where
    a conductor would cut a dust's climb or step, found by standing stone
    in every empty cell of the box grown by one and reading each dust's
    shape again, and the air over each top back piston, ``(1, 8, 0)`` and
    ``(2, 8, 0)``, which its repeater powers and which a conductor would
    carry to the front piston under it at home. No threshold or face cell
    is claimed: all sixteen are obsidian. One port, ``switch``, the lever
    worked by hand from :attr:`STAND`. One net, ``switch``, from the lever
    to all sixteen pistons (:attr:`PISTONS`), which the writer does not
    judge: another piston of the machine's may travel as the circuit
    settles, and each front piston's second feed is an observer's pulse.
    So the rule is written only at ``run``. **No strokes**: each front
    piston travels twice, its second travel starting where its first
    ended, so none is declared, the scenario takes no snapshot of a pose,
    and ``verify`` reads the door as its rule only open.

    **The arithmetic** (:meth:`arithmetic`): shut 15 ticks after the pull,
    open 16 after the push back, as the game measured them in every copy.
    Shutting, the side pistons go out first, the hold anchors are powered
    next, and the back pistons go out last, each pushing its front piston
    beside its powered anchor, which goes out as it lands. Opening, the
    sides go first, then the fronts, each pulling its carrier and leaf a
    cell, then the backs, each pulling its front piston home; and each
    observer, watching its back piston, pulses the front piston at home,
    which goes out into the empty cell and comes back with its carrier and
    leaf.

    **Chiral and positional**, as the 2x2 and the 3x3: its eight turns are
    eight layouts, and it holds dust and pistons. Its cells' box is 11 by
    15 by 5, so it is seamed at 9.6% of sites facing south or north and
    18.4% facing east or west.

    **What it is honest about.** It is open at rest and the lever shuts
    it, since a piston is written retracted. Its one lever stands behind
    the door, out 2 (:attr:`LEVER`, worked from :attr:`STAND`), so set in
    a wall the door is shut and opened from its far side, and the lever is
    reached from the front only through the open doorway. Four of its sixteen face
    cells -- the carriers, two honey and two slime -- are sticky blocks,
    and the threshold under the doorway's middle columns and the wall over
    them are obsidian whatever the casing, and so is the block under each
    bottom back piston (:attr:`BASES`): it carries that piston's feed as
    any conductor would, and it stops a chain no stroke of the door makes
    but the writer's motion check replays -- a bottom front piston's
    stroke alone from rest, whose return pulls its carrier back beside the
    other column's leaf, which the carrier drags, and that column down
    with it. Over obsidian that pull is refused, which the game does too,
    and the check finds nothing written outside the door. It stands in a
    frame of its
    own, five blocks under the floor course and five over the doorway's
    top, a box 15 high (local up -6 to 8, the doorway 0 to 3), with
    its jambs' dust climbing behind the door; its walk (:meth:`passage`)
    answers for the doorway's four columns alone. It ran standing free
    and boxed in stone; a hillside against its upper works, which leaves
    some of its box open and some not, has not been run. Another casing
    or leaf is ``static`` and refused at the default proof.

    **The twin** (:meth:`twin`) is the same 220 parts with the lower east
    front piston, ``(2, -3, 0)``, not sticky. Shut, it is the door; opened,
    the honey and the leaf it carried stay in the doorway. No stroke is
    declared, so the static checks cannot refuse it; the game fails it.

    Refused as it is made, with nothing read: for ``casing`` and ``leaf``
    each, ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is
    no block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` or that is no conductor, and a leaf that cannot play the role
    ``leaf`` or whose top is not full.

    Immutable and hashable: equal to another when their casings and leaves
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The mechanism's own blocks: the carriers, the obsidian that neither
    #: drags, and the glass the risers' dust steps on.
    HONEY = "minecraft:honey_block"
    SLIME = "minecraft:slime_block"
    ANCHOR = "minecraft:obsidian"
    STEP = "minecraft:glass"

    #: The doorway's sixteen cells, local (across, up, out), designed
    #: facing south: the west column low to high, then the next.
    DOORWAY = tuple((across, up, 0) for across in range(4)
                    for up in range(4))
    #: Each piston, by name: the sixteen sinks of the net ``switch``.
    PISTONS = MappingProxyType({
        **{f"west_{row}": (-2, row, 0) for row in range(4)},
        **{f"east_{row}": (5, row, 0) for row in range(4)},
        **{f"top_back_{c}": (c, 7, 0) for c in (1, 2)},
        **{f"top_front_{c}": (c, 6, 0) for c in (1, 2)},
        **{f"bottom_back_{c}": (c, -4, 0) for c in (1, 2)},
        **{f"bottom_front_{c}": (c, -3, 0) for c in (1, 2)}})
    #: Each leaf's home, by the line that carries it.
    HOMES = MappingProxyType({
        **{f"west_{row}": (-1, row, 0) for row in range(4)},
        **{f"east_{row}": (4, row, 0) for row in range(4)},
        **{f"top_{c}": (c, 4, 0) for c in (1, 2)},
        **{f"bottom_{c}": (c, -1, 0) for c in (1, 2)}})
    #: Where each leaf stands with the door shut.
    SHUT = MappingProxyType({
        **{f"west_{row}": (0, row, 0) for row in range(4)},
        **{f"east_{row}": (3, row, 0) for row in range(4)},
        **{f"top_{c}": (c, 2, 0) for c in (1, 2)},
        **{f"bottom_{c}": (c, 1, 0) for c in (1, 2)}})
    #: Each carrier's home and block, and its cell with the door shut.
    CARRIERS = MappingProxyType({
        (1, 5, 0): HONEY, (2, 5, 0): SLIME,
        (1, -2, 0): SLIME, (2, -2, 0): HONEY})
    CARRIED = MappingProxyType({
        (1, 5, 0): (1, 3, 0), (2, 5, 0): (2, 3, 0),
        (1, -2, 0): (1, 0, 0), (2, -2, 0): (2, 0, 0)})
    #: The eight anchors in the door's plane: over and under each column
    #: of carriers, the hold anchors (``up`` 5 and -1) and the rest
    #: anchors (``up`` 4 and -2).
    ANCHORS = ((0, 4, 0), (0, 5, 0), (3, 4, 0), (3, 5, 0),
               (0, -1, 0), (0, -2, 0), (3, -1, 0), (3, -2, 0))
    #: The threshold and the lintel's face: obsidian before and behind
    #: each carrier's rest and transit cells.
    THRESHOLD = tuple((across, up, out) for across in (1, 2)
                      for up in (-2, -1) for out in (-1, 1))
    FACE = tuple((across, up, out) for across in (1, 2)
                 for up in (4, 5) for out in (-1, 1))
    #: The obsidian under each bottom back piston, which no pull drags.
    BASES = ((1, -5, 0), (2, -5, 0))
    #: The observers watching the back pistons.
    OBSERVERS = ((1, 7, 1), (2, 7, 1), (1, -4, 1), (2, -4, 1))
    #: The lever's block, and the lever on its top.
    SWITCH = (-4, -1, 2)
    LEVER = (-4, 0, 2)
    #: The floor block a player stands on to work the lever.
    STAND = (-5, -1, 2)
    #: The floor blocks :meth:`passage` walks from and to: two before the
    #: doorway's column 1, over the threshold, and two behind it.
    NEAR = (1, -1, -2)
    FAR = (1, -1, 2)
    #: The repeater delays each feed totals: before each side block, each
    #: hold anchor and each back piston.
    SIDE_DELAY = 2
    HOLD_DELAY = 3
    BACK_DELAY = 5
    #: The nine ``clear`` cells: the seven where a conductor would cut a
    #: dust's climb or step, then the air over each top back piston.
    CLEAR = ((-3, 8, 2), (-2, -3, 2), (-1, -4, 2), (0, -2, 2), (3, -2, 2),
             (5, -4, 3), (6, 5, 3), (1, 8, 0), (2, 8, 0))

    __slots__ = ("_casing", "_leaf", "_memo")

    def __init__(self, *, casing, leaf):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_leaf", _kept_leaf(leaf))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a PistonDoor4 is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PistonDoor4 is immutable")

    def __copy__(self) -> "PistonDoor4":
        return self

    def __deepcopy__(self, memo) -> "PistonDoor4":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._leaf)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The block of the fifty-three casing cells: its canonical state
        less the properties a block update derives."""
        return self._casing

    @property
    def leaf(self) -> BlockState:
        """The block of the twelve leaves: its canonical state less the
        properties a block update derives."""
        return self._leaf

    def _key(self) -> tuple:
        return ((self._casing.name,
                 tuple(sorted(self._casing.properties.items()))),
                (self._leaf.name,
                 tuple(sorted(self._leaf.properties.items()))))

    def __eq__(self, other) -> bool:
        if not isinstance(other, PistonDoor4):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PistonDoor4, self._key()))

    def __repr__(self) -> str:
        return (f"<PistonDoor4 casing={self._casing} "
                f"leaf={self._leaf}>")

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """The door's arithmetic at its own delays (:func:`_arithmetic`):
        ``closed`` 15 and ``opened`` 16, with each line of both
        tables."""
        return _arithmetic(cls.SIDE_DELAY, cls.HOLD_DELAY, cls.BACK_DELAY)

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, east_front_sticky: bool) -> Circuit:
        """The door of :class:`PistonDoor4`'s docstring, the lower east
        front piston sticky or not."""
        parts = []

        def casing(cell):
            parts.append(Part.block(cell, self._casing, casing=_CASING_ROLE))

        def leaf(cell):
            parts.append(Part.block(cell, self._leaf, casing=_LEAF_ROLE))

        def step(cell):
            parts.append(Part.block(cell, self.STEP))

        def dust(cell):
            parts.append(Part.dust(cell))

        def repeater(cell, toward, delay):
            parts.append(Part.repeater(cell, toward=toward, delay=delay))

        # The side pistons, their leaves and their blocks.
        for row in range(4):
            parts.append(Part.piston((-2, row, 0), pushing="east",
                                     sticky=True))
            parts.append(Part.piston((5, row, 0), pushing="west",
                                     sticky=True))
            leaf((-1, row, 0))
            leaf((4, row, 0))
        for row in (1, 3):
            casing((-3, row, 0))
            casing((6, row, 0))
        for cell in self.ANCHORS + self.THRESHOLD + self.FACE:
            parts.append(Part.block(cell, self.ANCHOR))
        # The double extenders, their observers and the pulls' first cells.
        for across in (1, 2):
            parts.append(Part.piston((across, 7, 0), pushing="down",
                                     sticky=True))
            parts.append(Part.piston((across, 6, 0), pushing="down",
                                     sticky=True))
            parts.append(_carrier((across, 5, 0)))
            parts.append(Part.observer((across, 7, 1), watching="north"))
            leaf((across, 4, 0))
            casing((across, 7, 2))
            casing((across, 5, 2))
            dust((across, 6, 2))
            parts.append(Part.piston((across, -4, 0), pushing="up",
                                     sticky=True))
            parts.append(Part.piston(
                (across, -3, 0), pushing="up",
                sticky=east_front_sticky or across != 2))
            parts.append(_carrier((across, -2, 0)))
            parts.append(Part.observer((across, -4, 1), watching="north"))
            leaf((across, -1, 0))
            casing((across, -4, 2))
            dust((across, -3, 2))
        # The pulls' runs to the jamb columns.
        for across in (0, 3):
            casing((across, -4, 2))
            casing((across, -3, 1))
            dust((across, -3, 2))
            dust((across, -2, 1))
            casing((across, 6, 0))
            casing((across, 5, 2))
            casing((across, 5, 1))
            dust((across, 6, 2))
            dust((across, 6, 1))
        # The lever, and the stair down from it.
        casing(self.SWITCH)
        parts.append(Part.lever(self.LEVER, on="down", handle="north"))
        for cell in _STAIR:
            dust(cell)
            casing(_under(cell))
        # The back pistons' feeds.
        for across in (1, 2):
            repeater((across, 8, 2), "north", _TOP_BACK[0])
            repeater((across, 8, 1), "north", _TOP_BACK[1])
            repeater((across, -5, 2), "north", _BOTTOM_BACK[0])
            casing((across, -6, 2))
            repeater((across, -5, 1), "north", _BOTTOM_BACK[1])
            casing((across, -6, 1))
            parts.append(Part.block((across, -5, 0), self.ANCHOR))  # BASES
        # The top line, from the west riser's top through a refresher.
        repeater(_TOP_REFRESH, "east", _REFRESH)
        casing(_under(_TOP_REFRESH))
        for across in range(-1, 3):
            dust((across, 8, 3))
            casing((across, 7, 3))
        # The bottom line, from the stair, its refresher before the east.
        for across in range(-1, 3):
            dust((across, -5, 3))
            casing((across, -6, 3))
        repeater(_BOTTOM_REFRESH, "east", _REFRESH)
        casing(_under(_BOTTOM_REFRESH))
        for across in (4, 5):
            dust((across, -5, 3))
            casing((across, -6, 3))
        # The risers: dust on glass, which carries it up and never down.
        for cell in _RISERS:
            dust(cell)
            step(_under(cell))
        # The side feeds.
        for row in (1, 3):
            repeater((-3, row, 1), "north", _SIDE_WEST)
            casing((-3, row - 1, 1))
            repeater((6, row, 1), "north", _SIDE_EAST)
            casing((6, row - 1, 1))
        # The hold feeds, from the jamb side.
        for up in (5, -1):
            repeater((-2, up, 0), "east", _HOLD_WEST[0])
            casing((-2, up - 1, 0))
            repeater((-1, up, 0), "east", _HOLD_WEST[1])
            casing((-1, up - 1, 0))
            for cell in ((-3, up, 0), (-3, up, 1)):
                dust(cell)
                step(_under(cell))
            repeater((5, up, 0), "west", _HOLD_EAST[0])
            casing((5, up - 1, 0))
            repeater((4, up, 0), "west", _HOLD_EAST[1])
            casing((4, up - 1, 0))
            for cell in ((6, up, 0), (6, up, 1)):
                dust(cell)
                step(_under(cell))
        volume = dict.fromkeys(self.DOORWAY, "sweep")
        for across, up, _ in self.DOORWAY:
            volume[(across, up, -1)] = "access"
            volume[(across, up, 1)] = "access"
        volume.update(dict.fromkeys(self.CLEAR, "clear"))
        return Circuit(
            parts, name=name, volume=volume,
            ports=[Port("switch", self.LEVER, "west", HAND,
                        stand=self.STAND)],
            nets=[Net("switch", (self.LEVER,),
                      tuple(self.PISTONS.values()))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The 4x4 door, unplaced, named ``"piston door 4x4"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"piston door 4x4,
        lower east front piston not sticky"``: it differs from
        :meth:`circuit` in that piston's block alone, which pushes its
        honey and leaf into the doorway and leaves them there."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the door is written at rest, open;
        2. the lever is pulled, and the box goes still within 80 ticks of
           the pull, the ticks it took measured as ``closed`` (15 by
           :meth:`arithmetic`): the leaf block in each of the twelve
           doorway cells a leaf is carried to, honey at ``(1, 3, 0)`` and
           ``(2, 0, 0)``, and slime at ``(2, 3, 0)`` and ``(1, 0, 0)``;
        3. the lever is pushed back, and the box goes still within 100
           ticks, measured as ``opened`` (16): the sixteen doorway cells
           air, every leaf and carrier home, each front piston home and
           retracted, and every state of the box as it stood at rest.

        No snapshot of a pose is taken after a ``Still``: no stroke is
        declared. Built for the leaf's id, which its steps name."""
        return (_toggle(self._leaf.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame."""
        scenarios = self.scenarios()
        return (("piston_door_4x4", self.circuit(), scenarios, "pass"),
                ("piston_door_4x4_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned: the
        floor block under the doorway's low west cell, the west transit
        anchor ``(0, -1, 0)``, at ``(x, y, z)`` itself."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The door placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the doorway's low west
        cell."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def shut(self, placed) -> dict:
        """The world cells ``placed``, a placed circuit of this door or its
        twin, holds with the door shut, by the rule: each side piston
        extended with its arm in its leaf's home and its leaf in the
        doorway; each back piston extended with its arm where its front
        piston stood, and the front piston extended a cell on with its arm
        where its leaf stood; each carrier in the doorway's top or bottom
        row and its leaf in the row inside it. Laid by the rule, not by the
        motion model, which replays one travel a piston."""
        cells = placed.world_cells()
        found = {}

        def extended(piston, at, arm):
            state = cells[placed.world_cell(piston)]
            found[placed.world_cell(at)] = BlockState(
                state.name, {**state.properties, "extended": "true"})
            found[placed.world_cell(arm)] = BlockState(
                "minecraft:piston_head",
                {"facing": state.properties["facing"], "short": "false",
                 "type": ("sticky" if state.name == "minecraft:sticky_piston"
                          else "normal")})

        for line, home in self.HOMES.items():
            found[placed.world_cell(self.SHUT[line])] = cells[
                placed.world_cell(home)]
            if line.startswith(("west", "east")):
                piston = self.PISTONS[line]
                extended(piston, piston, home)
        for across in (1, 2):
            for back, front, carrier, step in (
                    ((across, 7, 0), (across, 6, 0), (across, 5, 0), -1),
                    ((across, -4, 0), (across, -3, 0), (across, -2, 0), 1)):
                extended(back, back, front)
                extended(front, carrier,
                         (across, carrier[1] + step, 0))
                found[placed.world_cell(self.CARRIED[carrier])] = cells[
                    placed.world_cell(carrier)]
        return found

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this door or its twin, laid over the world -- its cells, its volume
        as air -- so it reads the same before the machine is written and
        after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`NEAR`'s world cell, over the threshold as it is laid,
        in the box of the doorway's four columns alone -- ``across`` 0 to
        3, ``out`` -2 to 2, ``up`` -1 to ``HEAD_ROOM`` -- as
        :meth:`.door3.PistonDoor3.passage` walks:

        1. at rest, with no jump, :attr:`FAR` must be reached and the walk
           come back, else ``"with the door open nobody walks through from
           <near> to <far> and back"``;
        2. with the door shut, laid by :meth:`shut`, with a jump allowed,
           :attr:`FAR` must not be reached, else ``"with the door shut a
           walk passes from <near> to <far>"``.

        Where nobody can stand on :attr:`NEAR`, the first walk has nowhere
        to start, and its fault is the answer.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one."""
        from ...survey import StepSpace, reachable
        from .._common import AIR, HEAD_ROOM

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        near = placed.world_cell(self.NEAR)
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((across, up, out))
                   for across in (0, 3) for up in (-1, HEAD_ROOM)
                   for out in (-2, 2)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        shut = dict(rest)
        shut.update(self.shut(placed))
        faults = []
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*near) is None:
            return [f"with the door open nobody walks through from {near} to "
                    f"{far} and back"]
        walked = reachable(space, near, low, high, allow_jump=False)
        if far not in walked.reached or far in walked.stranded:
            faults.append(f"with the door open nobody walks through from "
                          f"{near} to {far} and back")
        # The shut pose changes nothing at ``out`` -2, so where the open
        # walk could start the shut one can.
        space = StepSpace(save, overlay=shut, dimension=dimension)
        walked = reachable(space, near, low, high, allow_jump=True)
        if far in walked.reached:
            faults.append(f"with the door shut a walk passes from {near} to "
                          f"{far}")
        return faults


def _under(cell) -> tuple:
    return (cell[0], cell[1] - 1, cell[2])


def _carrier(cell) -> Part:
    """The carrier at its home ``cell``, honey or slime as
    :attr:`PistonDoor4.CARRIERS` names it."""
    if PistonDoor4.CARRIERS[cell] == PistonDoor4.HONEY:
        return Part.honey(cell)
    return Part.slime(cell)


#: The repeater delays of each feed, in the order the signal meets them:
#: the refresher on the top line and on the bottom line before the east,
#: then each feed's own, so that every feed totals its class's delay.
_REFRESH = 1
_TOP_REFRESH = (-2, 8, 3)
_BOTTOM_REFRESH = (3, -5, 3)
_SIDE_WEST = 2
_SIDE_EAST = 1
_HOLD_WEST = (1, 2)
_HOLD_EAST = (1, 1)
_TOP_BACK = (1, 3)
_BOTTOM_BACK = (1, 4)
#: The stair from under the lever's block down to the bottom line.
_STAIR = ((-4, -2, 2), (-3, -3, 2), (-2, -4, 2), (-1, -5, 2))
#: The risers' dust, west then east, foot to top: out 2 at odd ``up``,
#: out 3 at even, so each dust steps up onto the glass beside the last.
_RISERS = tuple((across, up, 2 if up % 2 else 3)
                for across, low, high in ((-3, -1, 8), (6, -4, 5))
                for up in range(low, high + 1))


def _kept_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    door's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _CASING_ROLE, rule=_RULE,
                stands="its lever, its dust and its repeaters stand on",
                probe=PistonDoor4.SWITCH)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _kept_leaf(leaf) -> BlockState:
    """``leaf`` as the door keeps it: refused as a Mix or a Material, then
    held to the role ``leaf`` (:func:`.casing.keep`), then to the door's
    own row, that its top is full to walk on."""
    _one_block(leaf, "leaf", _RULE)
    kept = keep(leaf, _LEAF_ROLE, rule=_RULE,
                stands="its pistons push into the doorway",
                probe=PistonDoor4.HOMES["bottom_1"], argument="leaf")
    written = _written(leaf)
    if not facts(written.name, written.properties).holds("up"):
        raise NBTError(f"{_RULE} refuses leaf={written}: {_NO_FULL_TOP}")
    return kept


@lru_cache(maxsize=None)
def _toggle(leaf: str) -> Scenario:
    """PistonDoor4's one scenario (:meth:`PistonDoor4.scenarios`) for
    leaves of the block ``leaf``, built once a block."""
    door = PistonDoor4
    carried = {door.CARRIED[home]: block
               for home, block in door.CARRIERS.items()}
    fronts = tuple(door.PISTONS[f"{end}_front_{c}"] for end in ("top",
                                                                "bottom")
                   for c in (1, 2))
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(door.LEVER),
        Still(timeout=80, name="closed"),
        *(Expect(cell, block=carried.get(cell, leaf))
          for cell in door.DOORWAY),
        Use(door.LEVER),
        Still(timeout=100, name="opened"),
        *(Expect(cell, block="minecraft:air") for cell in door.DOORWAY),
        *(Expect(home, block=leaf) for home in door.HOMES.values()),
        *(Expect(home, block=block) for home, block in door.CARRIERS.items()),
        *(Expect(front, {"extended": "false"}) for front in fronts),
        Unchanged("rest", name="restored"),
    ))


def _rebuilt(casing, leaf) -> PistonDoor4:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return PistonDoor4(casing=casing, leaf=leaf)
