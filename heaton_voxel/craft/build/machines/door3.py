"""The 3x3 piston door: a doorway three wide and three high, family
``doors3``.

One rule stands here, :class:`PistonDoor3`, which answers the catalog's
request "piston door 3×3", the plan's ``PistonDoor(3,3)``: its layout
shares nothing with :class:`~.pistons.PistonDoor`'s 2x2, so it is a rule of
its own, in that rule's mold, and ``PistonDoor(3, 3, ...)`` refuses naming
it.

**Where the design came from.** The game's own ``PistonBaseBlock``,
``PistonStructureResolver``, ``HoneyBlock`` and ``ObserverBlock`` (javap
26.3). The double piston extender and a sticky block carrying a second
one are standard piston-door technique (Minecraft Wiki, "Tutorial: Piston
uses"); the layout, the feed that depends on where the front piston
stands, the delays and the observer's pull are ours, worked out from the
bytecode. The layout is the group's scratch prototype
(``core-set/group2/proto/door3.py``, ``door()``) cell for cell, run in all
eight turns on 2026-11-30 as development runs that wrote nothing -- at 16
hash classes and 16 seams, at all 256 classes and 16 seams, and set into
stone ground -- and the game's own verdicts are the ``doors3`` family's
fixture's.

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

__all__ = ["PistonDoor3"]

#: The circuit's name, and its twin's.
_NAME = "piston door 3x3"
_TWIN_NAME = "piston door 3x3, front piston not sticky"

#: The rule's name, as its refusals say it.
_RULE = "PistonDoor3"

#: The casing roles (``casing.ROLES``): the casing cells carry or stand
#: under the signal, and the leaves are carried.
_CASING_ROLE = "line"
_LEAF_ROLE = "leaf"

#: The door's own rows, beyond the roles.
_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must pass "
                    "through the block it hangs on to the dust on it and "
                    "under it, the east line's through the block behind "
                    "the east piston, and the observer's pulse through the "
                    "block behind the front piston's home")
_NO_FULL_TOP = ("a walker crosses the bottom row's leaves, the doorway's "
                "floor at rest: its top is not full")

def _arithmetic(rows: int, front: int, back: int) -> MappingProxyType:
    """The door's arithmetic, in ticks, for repeaters of delay ``rows``
    before the rows and the east piston, ``front`` before the anchor under
    the front piston's forward cell, and ``back`` before the back piston:
    each line ``(tick, what happens)`` from the pull (``shutting``) or the
    push back (``opening``), and ``closed`` and ``opened``, the ticks the
    box goes still at. A repeater of delay ``d`` passes an edge ``2 d``
    ticks on; a piston's block event runs in the tick it is powered after
    a scheduled tick or another block event (``ServerLevel.runBlockEvents``
    runs its queue until it is empty, javap 26.3), and in the next tick
    after a lever or after a moving piston sets its block down, a block
    entity's tick, which runs after that tick's block events; a stroke
    sets its block down 2 ticks after it starts; an observer's pulse
    starts 2 ticks after what it watches changes and lasts 2.

    The table holds only for ``0 < rows < front < back``: the rows must
    clear the cells beside the honey before the front piston pulls, and
    the anchor must be powered before the front piston lands beside it,
    so any other order is refused. Only the rule's own delays, 1, 2 and
    4, have been run in the game (``closed`` 13, ``opened`` 14); the rest
    is the arithmetic's answer."""
    if not (isinstance(rows, int) and isinstance(front, int)
            and isinstance(back, int) and 0 < rows < front < back):
        raise NBTError(f"the door's arithmetic holds only for repeater "
                       f"delays 0 < rows < front < back, not rows {rows!r}, "
                       f"front {front!r} and back {back!r}")
    shut_rows, shut_anchor, shut_back = 2 * rows, 2 * front, 2 * back
    shutting = (
        (shut_rows, "the top and bottom rows and the east piston go out, "
                    "each behind a repeater of delay "
                    f"{rows}"),
        (shut_anchor, "the anchor under the front piston's forward cell is "
                      "powered"),
        (shut_back, "the back piston goes out, pushing the front piston, "
                    "the honey and the center leaf"),
        (shut_back + 2, "the front piston lands beside its powered anchor"),
        (shut_back + 3, "the front piston goes out"),
        (shut_back + 5, "the honey stands in the west middle doorway cell "
                        "and the center leaf in the center"),
    )
    opening = (
        (shut_rows, "the top and bottom rows go back: the cells beside the "
                    "honey are air"),
        (shut_anchor, "the front piston goes back, pulling the honey and "
                      "the center leaf one cell"),
        (shut_back, "the back piston goes back, pulling the front piston "
                    "home"),
        (shut_back + 2, "the observer's pulse reaches the block behind the "
                        "front piston's home as it lands"),
        (shut_back + 3, "the front piston goes out into the empty cell"),
        (shut_back + 4, "the pulse ends and the front piston goes back"),
        (shut_back + 6, "the honey and the center leaf are home"),
    )
    return MappingProxyType({"shutting": shutting, "opening": opening,
                             "closed": shutting[-1][0],
                             "opened": opening[-1][0]})


class PistonDoor3:
    """A doorway three wide and three high, shut by nine sticky pistons at
    the pull of a lever and opened by its push back: the catalog's "piston
    door 3×3".

    ``casing`` names the block of the fifty casing cells and ``leaf`` the
    block of the eight leaves: each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both. The
    honey (:attr:`HONEY`), the four anchors (:attr:`ANCHOR`, obsidian) and
    the one floor tile (:attr:`COVER`, glass) are the mechanism's, not
    materials.

    **The scheme.** Eight of the nine doorway cells touch the frame and are
    each filled by one stroke. The center is two cells from every edge, so
    its leaf travels twice along one line and passes the west middle cell,
    which that line must fill behind it; and a sticky piston pulls one
    block. So the west middle cell is the honey: it rides the line with the
    center leaf ahead of it and drags the leaf home. Two sticky pistons in
    line, the back one behind the front, move the pair two cells, a double
    extender. Over and under the honey's two resting cells stand the four
    anchors, which honey cannot drag.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. The doorway is :attr:`DOORWAY`, ``(0..2, 0..2, 0)``:

    ============================================  ==========================
    cells                                         part
    ============================================  ==========================
    ``(0..2, 4, 0)``; ``(0..2, 3, 0)``            sticky pistons pushing
                                                  down; leaves
    ``(0..2, -2, 0)``; ``(0..2, -1, 0)``          sticky pistons pushing up;
                                                  leaves, the doorway's
                                                  floor at rest
    ``(4, 1, 0)``; ``(3, 1, 0)``                  sticky piston pushing
                                                  west; leaf
    ``(-4, 1, 0)`` back, ``(-3, 1, 0)`` front     sticky pistons pushing
                                                  east
    ``(-2, 1, 0)``; ``(-1, 1, 0)``                the honey; the center leaf
    ``(-2, 0, 0)``, ``(-2, 2, 0)``,               anchors
    ``(-1, 0, 0)``, ``(-1, 2, 0)``
    ``(3, 0, 0)``, ``(3, 2, 0)``, ``(-1, 3, 0)``,  casing: the frame
    ``(3, 3, 0)``, ``(-1, -1, 0)``,
    ``(3, -1, 0)``
    ``(-6, 1, 2)``; ``(-7, 1, 2)`` (:attr:`LEVER`)  casing, the lever's
                                                  block; a lever on its
                                                  west face, off
    ``(-6, 0, 2)``, ``(-6, 0, 1)``,               dust, the ground bus, each
    ``(-6, 0, 3)``, ``(-6, 0, 4)``,               on casing at ``up=-1``
    ``(-5..-2, 0, 4)``, ``(-2, 0, 3)``,
    ``(-2, 0, 2)``
    ``(-6, 1, 0)``; ``(-5, 1, 0)``, each on       dust; a repeater toward
    casing                                        east, delay 4, into the
                                                  back piston
    ``(-2, 0, 1)`` on casing ``(-2, -1, 1)``      a repeater toward north,
                                                  delay 2, into the anchor
                                                  under the front piston's
                                                  forward cell
    ``(-4, 1, 1)``; ``(-4, 1, 2)``;               an observer watching the
    ``(-3, 1, 2)`` on casing;                     back piston; casing; dust;
    ``(-3, 1, 1)`` (:attr:`PULSE`)                casing, the block behind
                                                  the front piston's home
    ``(-2, 1, 2)``                                casing: a cap keeping that
                                                  dust off the bus
    ``(-6, 2, 2)``; ``(-5, 3, 2)``,               dust on the lever's block,
    ``(-4, 4, 2)``, ``(-3..-1, 5, 2)``, each      climbing to the top line
    on casing one below
    ``(-1, 5, 1)`` on casing                      a repeater toward north,
                                                  delay 1
    ``(-1, 5, 0)`` on casing; ``(0..2, 5, 0)``    dust, the top line
    on the pistons; ``(3, 5, 0)``,
    ``(4, 5, 0)`` on casing
    ``(5, 4, 0)``, ``(5, 3, 1)``, ``(4, 2, 1)``,  dust stepping down to the
    each on casing one below                      block behind the east
                                                  piston
    ``(-1, -1, 3)`` on casing; ``(-1, -2, 2)``,   dust stepping down off the
    ``(0..2, -2, 2)``, each on casing             bus to the cellar bus
    ``(0..2, -2, 1)`` on casing                   repeaters toward north,
                                                  delay 1, into the bottom
                                                  pistons
    ``(0..2, -1, 1)``, ``(0..2, -1, 2)``          casing: the walkway's
                                                  floor over the cellar
    ``(-1, -1, 2)``                               the cover: a floor tile
                                                  that does not cut the
                                                  dust's step down
    ============================================  ==========================

    113 blocks -- 50 casing, 32 dust, 9 sticky pistons, 8 leaves, 6
    repeaters, 4 anchors, a lever, an observer, the honey and the cover --
    13 across by 9 up by 5 out. The casing cells are marked
    ``casing="line"`` and the leaves ``casing="leaf"``.

    **Volume.** The doorway, ``sweep``; the nine cells before it and the
    nine behind it, ``(0..2, 0..2, -1)`` and ``(0..2, 0..2, 1)``,
    ``access``; and twelve cells ``clear`` (:attr:`CLEAR`): before and
    behind the honey's line, ``(-2..-1, 1, -1)`` and ``(-2..-1, 1, 1)``,
    where the honey would drag a block out of; and the eight where a
    conductor would cut a dust's climb or step, found by standing stone in
    every empty cell of the box grown by one and reading each dust's shape
    again. One port, ``switch``, the lever worked by hand from
    :attr:`STAND`. One net, ``switch``, from the lever to all nine pistons
    (:attr:`PISTONS`), which the writer does not judge: another piston of
    the machine's may travel as the circuit settles, and the front piston's
    second feed is an observer's pulse. So the rule is written only at
    ``run``. **No strokes**: a stroke is one piston's extension from the
    rule's rest and its return, and the front piston's second travel starts
    where its first ended, so none is declared, the scenario takes no
    snapshot of a pose, and ``verify`` reads the door as its rule only
    open.

    **The arithmetic** (:meth:`arithmetic`): shut 13 ticks after the pull,
    open 14 after the push back. Shutting, the rows and the east piston go
    out first, behind repeaters of delay 1; the back piston, behind a
    repeater of delay 4, goes out last, pushing the front piston beside the
    anchor a repeater of delay 2 has powered, and the front piston goes out
    as it lands. Opening, the rows go first, since the honey in the west
    middle cell would drag the leaves over and under it; the front piston
    goes back 2 ticks later, pulling the honey and the center leaf a cell;
    the back piston, 4 after that, pulls the front piston home; and the
    observer watching the back piston pulses the block behind the front
    piston's home, which goes out into the empty cell and comes back with
    the honey and the leaf.

    **Chiral and positional**, as the 2x2: its eight turns are eight
    layouts, and it holds dust and pistons.

    **What it is honest about.** It is open at rest and the lever shuts
    it, since a piston is written retracted. A honey block is one of the
    nine. It stands in a frame of its own, with a cellar under the far side
    of the doorway and a mechanism eight blocks wide on its west; its walk
    (:meth:`passage`) answers for the doorway's three columns alone. It
    ran standing free and set into flat stone; a hillside against its
    upper works has not been run. Another casing or leaf is ``static`` and
    refused at the default proof.

    **The twin** (:meth:`twin`) is the same 113 parts with the front
    piston not sticky. Shut, it is the door; opened, the honey and the
    center leaf stay in the doorway. No stroke is declared, so the static
    checks cannot refuse it; the game fails it.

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

    #: The mechanism's own blocks: the honey that carries the center leaf,
    #: the anchors it cannot drag, and the floor tile over the cellar
    #: dust's step down.
    HONEY = "minecraft:honey_block"
    ANCHOR = "minecraft:obsidian"
    COVER = "minecraft:glass"

    #: The doorway's nine cells, local (across, up, out), designed facing
    #: south: the west column low to high, then the middle, then the east.
    DOORWAY = tuple((across, up, 0) for across in range(3)
                    for up in range(3))
    #: Each piston, by name: the nine sinks of the net ``switch``.
    PISTONS = MappingProxyType({
        "top_west": (0, 4, 0), "top_middle": (1, 4, 0),
        "top_east": (2, 4, 0),
        "bottom_west": (0, -2, 0), "bottom_middle": (1, -2, 0),
        "bottom_east": (2, -2, 0),
        "middle_east": (4, 1, 0), "back": (-4, 1, 0), "front": (-3, 1, 0)})
    #: Each leaf's home, by the piston line that carries it; the center
    #: leaf is the front piston's line's, carried by the honey.
    HOMES = MappingProxyType({
        "top_west": (0, 3, 0), "top_middle": (1, 3, 0),
        "top_east": (2, 3, 0),
        "bottom_west": (0, -1, 0), "bottom_middle": (1, -1, 0),
        "bottom_east": (2, -1, 0),
        "middle_east": (3, 1, 0), "center": (-1, 1, 0)})
    #: Where each leaf stands with the door shut.
    SHUT = MappingProxyType({
        "top_west": (0, 2, 0), "top_middle": (1, 2, 0),
        "top_east": (2, 2, 0),
        "bottom_west": (0, 0, 0), "bottom_middle": (1, 0, 0),
        "bottom_east": (2, 0, 0),
        "middle_east": (2, 1, 0), "center": (1, 1, 0)})
    #: The honey's home, and its cell with the door shut.
    CARRIER = (-2, 1, 0)
    CARRIED = (0, 1, 0)
    #: The four anchors.
    ANCHORS = ((-2, 0, 0), (-2, 2, 0), (-1, 0, 0), (-1, 2, 0))
    #: The observer watching the back piston, and the block its pulse
    #: powers, behind the front piston's home.
    OBSERVER = (-4, 1, 1)
    PULSE = (-3, 1, 1)
    #: The lever's block, and the lever on its west face.
    SWITCH = (-6, 1, 2)
    LEVER = (-7, 1, 2)
    #: The floor block a player stands on to work the lever.
    STAND = (-8, -1, 2)
    #: The cover over the cellar dust's step down.
    TILE = (-1, -1, 2)
    #: The floor blocks :meth:`passage` walks from and to: two before the
    #: doorway's middle column, and two behind it.
    NEAR = (1, -1, -2)
    FAR = (1, -1, 2)
    #: The repeater delays: before the rows and the east piston, before the
    #: anchor under the front piston's forward cell, and before the back
    #: piston.
    ROW_DELAY = 1
    FRONT_DELAY = 2
    BACK_DELAY = 4
    #: The twelve ``clear`` cells: before and behind the honey's line, then
    #: the eight where a conductor would cut a dust's climb or step.
    CLEAR = ((-2, 1, -1), (-1, 1, -1), (-2, 1, 1), (-1, 1, 1),
             (-6, 1, 1), (-6, 3, 2), (-5, 4, 2), (-4, 5, 2), (-1, 0, 3),
             (4, 3, 1), (5, 4, 1), (5, 5, 0))

    __slots__ = ("_casing", "_leaf", "_memo")

    def __init__(self, *, casing, leaf):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_leaf", _kept_leaf(leaf))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a PistonDoor3 is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PistonDoor3 is immutable")

    def __copy__(self) -> "PistonDoor3":
        return self

    def __deepcopy__(self, memo) -> "PistonDoor3":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._leaf)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The block of the fifty casing cells: its canonical state less
        the properties a block update derives."""
        return self._casing

    @property
    def leaf(self) -> BlockState:
        """The block of the eight leaves: its canonical state less the
        properties a block update derives."""
        return self._leaf

    def _key(self) -> tuple:
        return ((self._casing.name,
                 tuple(sorted(self._casing.properties.items()))),
                (self._leaf.name,
                 tuple(sorted(self._leaf.properties.items()))))

    def __eq__(self, other) -> bool:
        if not isinstance(other, PistonDoor3):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PistonDoor3, self._key()))

    def __repr__(self) -> str:
        return (f"<PistonDoor3 casing={self._casing} "
                f"leaf={self._leaf}>")

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """The door's arithmetic at its own delays (:func:`_arithmetic`):
        ``closed`` 13 and ``opened`` 14, with each line of both
        tables."""
        return _arithmetic(cls.ROW_DELAY, cls.FRONT_DELAY, cls.BACK_DELAY)

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, front_sticky: bool) -> Circuit:
        """The door of :class:`PistonDoor3`'s docstring, the front piston
        sticky or not."""
        parts = []

        def casing(cell):
            parts.append(Part.block(cell, self._casing, casing=_CASING_ROLE))

        def leaf(cell):
            parts.append(Part.block(cell, self._leaf, casing=_LEAF_ROLE))

        for cell in self.ANCHORS:
            parts.append(Part.block(cell, self.ANCHOR))
        parts.append(Part.piston(self.PISTONS["back"], pushing="east",
                                 sticky=True))
        parts.append(Part.piston(self.PISTONS["front"], pushing="east",
                                 sticky=front_sticky))
        parts.append(Part.honey(self.CARRIER))
        leaf(self.HOMES["center"])
        for across in range(3):
            parts.append(Part.piston((across, 4, 0), pushing="down",
                                     sticky=True))
            leaf((across, 3, 0))
        for across in range(3):
            parts.append(Part.piston((across, -2, 0), pushing="up",
                                     sticky=True))
            leaf((across, -1, 0))
            parts.append(Part.repeater((across, -2, 1), toward="north",
                                       delay=self.ROW_DELAY))
            casing((across, -3, 1))
            casing((across, -1, 1))
            casing((across, -1, 2))
        parts.append(Part.piston(self.PISTONS["middle_east"],
                                 pushing="west", sticky=True))
        leaf(self.HOMES["middle_east"])
        for cell in ((3, 0, 0), (3, 2, 0), (-1, 3, 0), (3, 3, 0),
                     (-1, -1, 0), (3, -1, 0)):
            casing(cell)
        # The extender's feeds and its pulse.
        for across, _, out in _BUS + (_FRONT_FEED,):
            casing((across, -1, out))
        for cell in ((-6, 0, 0), (-5, 0, 0), (-3, 0, 2), self.SWITCH,
                     (-4, 1, 2), self.PULSE, (-2, 1, 2)):
            casing(cell)
        parts.append(Part.repeater(_FRONT_FEED, toward="north",
                                   delay=self.FRONT_DELAY))
        parts.append(Part.repeater(_BACK_FEED, toward="east",
                                   delay=self.BACK_DELAY))
        parts.append(Part.observer(self.OBSERVER, watching="north"))
        parts += [Part.dust(cell) for cell in _BUS + ((-6, 1, 0),
                                                     (-3, 1, 2))]
        parts.append(Part.lever(self.LEVER, on="east"))
        for dust, under in _UP + _TOP_LINE + _DOWN:
            parts.append(Part.dust(dust))
            if under is not None:
                casing(under)
        parts.append(Part.repeater(_TOP_FEED, toward="north",
                                   delay=self.ROW_DELAY))
        casing((-1, 4, 1))
        parts.append(Part.block(self.TILE, self.COVER))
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
        """The 3x3 door, unplaced, named ``"piston door 3x3"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"piston door 3x3,
        front piston not sticky"``: it differs from :meth:`circuit` in the
        front piston's block alone, which pushes the honey and the center
        leaf into the doorway and leaves them there."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the door is written at rest, open;
        2. the lever is pulled, and the box goes still within 80 ticks of
           the pull, the ticks it took measured as ``closed`` (13 by
           :meth:`arithmetic`): the honey in the west middle doorway cell
           and the leaf block in the other eight, the seven row and east
           pistons and the back piston extended, and the front piston,
           pushed on to the honey's home, extended there;
        3. the lever is pushed back, and the box goes still within 100
           ticks, measured as ``opened`` (14): the nine doorway cells air,
           every leaf and the honey home, and every state of the box as it
           stood at rest.

        No snapshot of a pose is taken after a ``Still``: no stroke is
        declared. Built for the leaf's id, which its steps name."""
        return (_toggle(self._leaf.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame."""
        scenarios = self.scenarios()
        return (("piston_door_3x3", self.circuit(), scenarios, "pass"),
                ("piston_door_3x3_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned: the
        bottom row's west leaf, under the doorway's low west cell, at
        ``(x, y, z)`` itself."""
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
        twin, holds with the door shut, by the rule: each row and the east
        piston extended with its arm in its leaf's home and its leaf in the
        doorway, the back piston extended with its arm where the front
        piston stood, the front piston extended on the honey's home with
        its arm on the center leaf's, the honey in the west middle doorway
        cell and the center leaf in the center. Laid by the rule, not by
        the motion model, which replays one travel a piston."""
        cells = placed.world_cells()
        found = {}

        def extended(local, arm):
            state = cells[placed.world_cell(self.PISTONS[local])]
            found[placed.world_cell(arm[0])] = BlockState(
                state.name, {**state.properties, "extended": "true"})
            found[placed.world_cell(arm[1])] = BlockState(
                "minecraft:piston_head",
                {"facing": state.properties["facing"], "short": "false",
                 "type": ("sticky" if state.name == "minecraft:sticky_piston"
                          else "normal")})

        for line, home in self.HOMES.items():
            if line != "center":
                extended(line, (self.PISTONS[line], home))
            found[placed.world_cell(self.SHUT[line])] = cells[
                placed.world_cell(home)]
        extended("back", (self.PISTONS["back"], self.PISTONS["front"]))
        extended("front", (self.CARRIER, self.HOMES["center"]))
        found[placed.world_cell(self.CARRIED)] = cells[
            placed.world_cell(self.CARRIER)]
        return found

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this door or its twin, laid over the world -- its cells, its volume
        as air -- so it reads the same before the machine is written and
        after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`NEAR`'s world cell, in the box of the doorway's three
        columns alone -- ``across`` 0 to 2, ``out`` -2 to 2, ``up`` -1 to
        ``HEAD_ROOM`` -- as :meth:`.pistons.PistonDoor.passage` walks:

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
                   for across in (0, 2) for up in (-1, HEAD_ROOM)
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


#: The ground bus, the first dust under the lever's block, each on casing
#: at ``up=-1``.
_BUS = ((-6, 0, 2), (-6, 0, 1), (-6, 0, 3), (-6, 0, 4), (-5, 0, 4),
        (-4, 0, 4), (-3, 0, 4), (-2, 0, 4), (-2, 0, 3), (-2, 0, 2))
#: The repeater into the anchor under the front piston's forward cell, the
#: one into the back piston, and the one before the top line.
_FRONT_FEED = (-2, 0, 1)
_BACK_FEED = (-5, 1, 0)
_TOP_FEED = (-1, 5, 1)
#: The climb to the top line: each dust and the casing under it, None
#: where the lever's block is under it.
_UP = (((-6, 2, 2), None), ((-5, 3, 2), (-5, 2, 2)),
       ((-4, 4, 2), (-4, 3, 2)), ((-3, 5, 2), (-3, 4, 2)),
       ((-2, 5, 2), (-2, 4, 2)), ((-1, 5, 2), (-1, 4, 2)))
#: The top line and its step down to the block behind the east piston:
#: None where a piston is under it.
_TOP_LINE = (((-1, 5, 0), (-1, 4, 0)), ((0, 5, 0), None),
             ((1, 5, 0), None), ((2, 5, 0), None), ((3, 5, 0), (3, 4, 0)),
             ((4, 5, 0), (4, 4, 0)), ((5, 4, 0), (5, 3, 0)),
             ((5, 3, 1), (5, 2, 1)), ((4, 2, 1), (4, 1, 1)))
#: The step down off the bus to the cellar bus.
_DOWN = (((-1, -1, 3), (-1, -2, 3)), ((-1, -2, 2), (-1, -3, 2)),
         ((0, -2, 2), (0, -3, 2)), ((1, -2, 2), (1, -3, 2)),
         ((2, -2, 2), (2, -3, 2)))


def _kept_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    door's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _CASING_ROLE, rule=_RULE,
                stands="its lever, its dust and its repeaters stand on",
                probe=PistonDoor3.SWITCH)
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
                probe=PistonDoor3.HOMES["center"], argument="leaf")
    written = _written(leaf)
    if not facts(written.name, written.properties).holds("up"):
        raise NBTError(f"{_RULE} refuses leaf={written}: {_NO_FULL_TOP}")
    return kept


@lru_cache(maxsize=None)
def _toggle(leaf: str) -> Scenario:
    """PistonDoor3's one scenario (:meth:`PistonDoor3.scenarios`) for
    leaves of the block ``leaf``, built once a block."""
    door = PistonDoor3
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(door.LEVER),
        Still(timeout=80, name="closed"),
        Expect(door.CARRIED, block=door.HONEY),
        *(Expect(cell, block=leaf) for cell in door.DOORWAY
          if cell != door.CARRIED),
        *(Expect(piston, {"extended": "true"})
          for line, piston in door.PISTONS.items() if line != "front"),
        Expect(door.CARRIER, {"extended": "true"}),
        Use(door.LEVER),
        Still(timeout=100, name="opened"),
        *(Expect(cell, block="minecraft:air") for cell in door.DOORWAY),
        *(Expect(home, block=leaf) for home in door.HOMES.values()),
        Expect(door.CARRIER, block=door.HONEY),
        Unchanged("rest", name="restored"),
    ))


def _rebuilt(casing, leaf) -> PistonDoor3:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return PistonDoor3(casing=casing, leaf=leaf)
