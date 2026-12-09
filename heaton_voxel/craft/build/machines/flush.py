"""The Jeb door: a flush 2x2 door across a passage two high, family
``jebs``.

One rule stands here, :class:`JebDoor`, which answers the catalog's request
"vault and Jeb doors, repeater cascade" for its Jeb half: a door whose
leaves leave the doorway by withdrawing into the mass round it, so that
neither face shows a piston, open or shut. The famous one draws its leaves
sideways into a full-height wall, which takes twelve pistons sequenced;
this one draws them into the floor and the ceiling of a passage two high,
which takes four sticky pistons and one stroke each, flush in both poses.

**Where the design came from.** The game's own ``PistonBaseBlock``,
``CopperBulbBlock``, ``ComparatorBlock`` and ``ButtonBlock`` (javap 26.3).
The flush door that hides its pistons is the community's "Jeb door"; a
copper bulb read by a comparator is the game's one-block toggle. The
passage, the two buttons, the two dust stairs and the delays are ours,
worked out from the bytecode (the group's design), and the layout
settles under the static signal model with the bulb lit and unlit. The
game's own verdicts are the ``jebs`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from .casing import keep
from .circuit import Circuit, HAND, Net, Port, Stroke
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    Expect,
    Press,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Wait,
    Wake,
)

__all__ = ["JebDoor"]

#: The circuit's name, and its twin's.
_NAME = "jeb door"
_TWIN_NAME = "jeb door, a piston not sticky"

#: The rule's name, as its refusals say it.
_RULE = "JebDoor"

#: The casing roles (``casing.ROLES``): the cells dust, a comparator or a
#: repeater stands on, the courses and walls that only stand, and the
#: leaves.
_LINE_ROLE = "line"
_COURSE_ROLE = "course"
_LEAF_ROLE = "leaf"

#: The door's own rows, beyond the roles.
_NOT_A_CONDUCTOR = ("it carries no signal, and each button's power must "
                    "pass through the wall block it hangs on to the dust "
                    "beside it")
_NO_FULL_TOP = ("a walker crosses the low leaves, flush in the passage's "
                "floor at rest: its top is not full")

#: The button the door is worked by, on each side.
_BUTTON = "minecraft:stone_button"

AIR = "minecraft:air"


def _arithmetic() -> MappingProxyType:
    """The door's arithmetic, in ticks from a press: each line ``(tick,
    what happens)`` shutting and opening, and ``measures``, the ticks the
    scenario's named steps are met at -- ``shut``, the low west leaf set
    down in the doorway, ``opened``, the low west doorway cell turned to
    air, and ``home``, the low west leaf set down in the floor again.

    A press powers the button's wall block at once, the dust beside it
    takes 15 and the bulb flips in that update
    (``CopperBulbBlock.checkAndFlip``); a comparator passes an edge 2 ticks
    on and a repeater of delay 1 2 ticks on; a piston powered in a
    scheduled tick runs its block event in that tick
    (``ServerLevel.runBlockEvents`` runs its queue until it is empty), and
    its block is set down 2 ticks later (``PistonMovingBlockEntity``); a
    retraction sets every cell it leaves to air in its block event
    (``PistonBaseBlock.moveBlocks``), and sets its leaf down at home 2
    ticks later (javap 26.3). The high pistons stand under the comparator's
    own dust, the low ones behind the repeaters, so each layer moves 2
    ticks after the other, both ways."""
    shutting = (
        (0, "the bulb lights"),
        (2, "both comparators rise, and the high pistons go out"),
        (4, "the high leaves are set down in the doorway's upper cells; "
            "the repeaters rise, and the low pistons go out"),
        (6, "the low leaves are set down in the doorway's lower cells"),
    )
    opening = (
        (0, "the bulb goes dark"),
        (2, "both comparators fall, the high pistons go back, and the "
            "doorway's upper cells are air"),
        (4, "the high leaves are home in the ceiling; the repeaters fall, "
            "the low pistons go back, and the doorway's lower cells are "
            "air"),
        (6, "the low leaves are home in the floor"),
    )
    return MappingProxyType({
        "shutting": shutting, "opening": opening,
        "measures": MappingProxyType({"shut": 6, "opened": 4, "home": 6})})


class JebDoor:
    """A doorway two wide and two high across a passage, shut by four
    sticky pistons hidden under its floor and over its ceiling, worked by a
    stone button on either side: the catalog's "vault and Jeb doors,
    repeater cascade" for its Jeb half.

    ``casing`` names the block of the casing cells -- the passage's floor,
    ceiling and walls, and the blocks the signal stands on -- and ``leaf``
    the block of the four leaves: each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both. The
    buttons, stone (:attr:`BUTTON`), and the bulb, waxed copper, are the
    mechanism's, not materials.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. The passage is across 0..1, up 0..1, running along ``out``; the
    door plane is ``out`` 0, and :attr:`DOORWAY` is ``(0..1, 0..1, 0)``:

    ===============================================  ======================
    cells                                            part
    ===============================================  ======================
    ``(0..1, -1, 0)``, ``(0..1, 2, 0)``              the leaves at home, in
    (:attr:`HOMES`)                                  the floor and in the
                                                     ceiling
    ``(0..1, -2, 0)``; ``(0..1, 3, 0)``              sticky pistons pushing
    (:attr:`PISTONS`)                                up; pushing down
    ``(-1..2, -1, -1..1)``, ``(-1..2, 2, -1..1)``    casing: the floor and
    less the homes                                   ceiling courses
    ``(-1, 0..1, -1..1)``, ``(2, 0..1, -1..1)``      casing: the passage's
                                                     walls, the button's
                                                     blocks among them
                                                     (:attr:`MOUNTS`)
    ``(0, 1, -1)``, ``(0, 1, 1)`` (:attr:`BUTTONS`)  stone buttons on the
                                                     west wall, ``near``
                                                     and ``far``
    ``(-2, 1, -1..1)``, ``(-3, 1, 0)``               dust: the buttons'
                                                     line and its branch
                                                     west (:attr:`LINE`)
    ``(-4, 1, 0)`` (:attr:`BULB`)                    a waxed copper bulb,
                                                     unlit: the toggle
    ``(-4, 1, -1)`` toward north, ``(-4, 1, 1)``     comparators reading
    toward south (:attr:`COMPARATORS`)               the bulb
    ``(-4, 1, -2)``, ``(-3, 0, -2)``,                dust: the way down to
    ``(-2, -1, -2)``, ``(-1..1, -2, -2)``            under the floor
    (:attr:`DOWN`)
    ``(0..1, -2, -1)`` toward south, delay 1         repeaters into the low
    (:attr:`REPEATERS`)                              pistons
    ``(-4, 1, 2)``, ``(-3, 2, 2)``, ``(-2, 3, 2)``,  dust: the way up and
    ``(-1, 4, 2..0)``, ``(0..1, 4, 0)`` (:attr:`UP`) over the high
                                                     pistons, the last two
                                                     standing on them
    one under each dust, comparator and repeater     casing
    but the two on the pistons
    ===============================================  ======================

    85 blocks -- 52 casing, 18 dust, 4 sticky pistons, 4 leaves, 2 stone
    buttons, 2 comparators, 2 repeaters and the bulb -- 7 across by 8 up by
    5 out. The floor and ceiling courses and the walls are marked
    ``casing="course"``, the blocks under the signal ``casing="line"``, and
    the leaves ``casing="leaf"``.

    **Volume.** The doorway, ``sweep``; the cells before and behind it,
    ``(0..1, 0..1, -1)`` and ``(0..1, 0..1, 1)`` less the two buttons'
    cells, ``access``; and six cells ``clear`` (:attr:`CLEAR`), over each
    step of the two dust stairs, where a conductor would cut the dust's
    climb or step -- the six found by standing stone in every empty cell of
    the box grown by one and reading each dust's shape again. Two ports,
    ``near`` and ``far``, each button worked by hand from the floor two out
    of the door, :attr:`NEAR` and :attr:`FAR`. One net, ``switch``, from
    both buttons to all four pistons, which the writer does not judge: no
    rule of the static model says what a hand does to a button, and past
    the buttons the net runs through the bulb's flip, which is play. So the
    rule is written only at ``run``. Four strokes (:attr:`PISTONS`), each
    pushing its one leaf from its home into the doorway and, declared to
    return, pulling it back.

    **The mechanism.** A press powers the button's wall block, the line
    beside it takes the power to the bulb, and a rising signal flips the
    bulb (``CopperBulbBlock.checkAndFlip``, javap 26.3): lit, both
    comparators read it at 15. The north comparator's dust steps down under
    the floor to the two repeaters behind the low pistons; the south
    comparator's dust climbs over the ceiling and runs along the high
    pistons' tops, powering each from above. The next press, from either
    side, flips the bulb dark, and every line falls. The bulb ignores the
    button's release, which only stores its ``powered``, and two buttons
    pressed together make one rising edge.

    **The arithmetic** (:meth:`arithmetic`): shut 6 ticks after a press,
    the high leaves in the doorway at 4 and the low ones at 6; open 6 ticks
    after the next, the doorway's upper cells air at 2 and its lower ones
    at 4 (``opened``), the high leaves home at 4 and the low ones at 6
    (``home``).

    **Chiral and positional**: the bulb and its lines stand on one side, so
    a mirror image is no turn of it and its eight turns are eight layouts;
    and it holds dust and pistons, so its verdicts cover the hash classes
    and seamed residues they ran at.

    **What it is honest about.** It is open at rest, since a piston is
    written retracted, and the bulb is written unlit. It wants a passage two
    high with floor and ceiling at least two thick, and its mechanism runs
    four blocks west of the passage, from three under the floor to four
    over it; a walk answers for the doorway's west column alone
    (:meth:`passage`), and the wall round it is the builder's. A press
    while it moves changes nothing: the stone button pressed first holds
    the line for 20 ticks, past the 6-tick stroke, so the bulb sees no
    rising edge. Another casing or leaf is ``static`` and refused at the
    default proof.

    **The twin** (:meth:`twin`) is the same 85 parts with ``low_west``'s
    piston not sticky. It shuts as the door does and, opened, leaves its
    low west leaf in the doorway (``PistonBaseBlock.triggerEvent``: only a
    sticky piston pulls; javap 26.3), so the writer's motion check refuses
    it -- ``low_west`` does not come back as declared -- and the game fails
    it at ``opened``.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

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

    #: The button on each side.
    BUTTON = _BUTTON
    #: The doorway's four cells, local (across, up, out), designed facing
    #: south: the west column low and high, then the east.
    DOORWAY = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
    #: Each stroke's piston, by the stroke's name, in the order the strokes
    #: and the net's sinks are declared.
    PISTONS = MappingProxyType({
        "low_west": (0, -2, 0), "low_east": (1, -2, 0),
        "high_west": (0, 3, 0), "high_east": (1, 3, 0)})
    #: Each stroke's leaf, where it rests, by the stroke's name.
    HOMES = MappingProxyType({
        "low_west": (0, -1, 0), "low_east": (1, -1, 0),
        "high_west": (0, 2, 0), "high_east": (1, 2, 0)})
    #: Each leaf's cell with the door shut, by the stroke's name.
    SHUT = MappingProxyType({
        "low_west": (0, 0, 0), "low_east": (1, 0, 0),
        "high_west": (0, 1, 0), "high_east": (1, 1, 0)})
    #: The buttons, by port name, and the wall block each hangs on.
    BUTTONS = MappingProxyType({"near": (0, 1, -1), "far": (0, 1, 1)})
    MOUNTS = MappingProxyType({"near": (-1, 1, -1), "far": (-1, 1, 1)})
    #: The bulb, the toggle.
    BULB = (-4, 1, 0)
    #: The comparators reading the bulb: ``{cell: toward}``, the way down
    #: first.
    COMPARATORS = MappingProxyType({(-4, 1, -1): "north",
                                    (-4, 1, 1): "south"})
    #: The repeaters into the low pistons, toward south, delay 1.
    REPEATERS = ((0, -2, -1), (1, -2, -1))
    #: The buttons' line, joined at both wall blocks, and its branch west
    #: into the bulb.
    LINE = ((-2, 1, -1), (-2, 1, 0), (-2, 1, 1), (-3, 1, 0))
    #: The way down, from the north comparator to the repeaters.
    DOWN = ((-4, 1, -2), (-3, 0, -2), (-2, -1, -2), (-1, -2, -2),
            (0, -2, -2), (1, -2, -2))
    #: The way up, from the south comparator over the high pistons.
    UP = ((-4, 1, 2), (-3, 2, 2), (-2, 3, 2), (-1, 4, 2), (-1, 4, 1),
          (-1, 4, 0), (0, 4, 0), (1, 4, 0))
    #: The ``clear`` cells: over each step of the way down, then of the way
    #: up.
    CLEAR = ((-3, 1, -2), (-2, 0, -2), (-1, -1, -2),
             (-4, 2, 2), (-3, 3, 2), (-2, 4, 2))
    #: The floor blocks a player stands on to press each button, which
    #: :meth:`passage` walks from and to: two before the door and two
    #: behind it.
    NEAR = (0, -1, -2)
    FAR = (0, -1, 2)

    __slots__ = ("_casing", "_leaf", "_memo")

    def __init__(self, *, casing, leaf):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_leaf", _kept_leaf(leaf))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a JebDoor is immutable")

    def __delattr__(self, name):
        raise AttributeError("a JebDoor is immutable")

    # A value copies as itself, and pickles through its constructor, as the
    # piston door does.
    def __copy__(self) -> "JebDoor":
        return self

    def __deepcopy__(self, memo) -> "JebDoor":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._leaf)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The block of the casing cells: its canonical state less the
        properties a block update derives."""
        return self._casing

    @property
    def leaf(self) -> BlockState:
        """The block of the four leaves: its canonical state less the
        properties a block update derives."""
        return self._leaf

    def _key(self) -> tuple:
        return tuple((state.name, tuple(sorted(state.properties.items())))
                     for state in (self._casing, self._leaf))

    def __eq__(self, other) -> bool:
        if not isinstance(other, JebDoor):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((JebDoor, self._key()))

    def __repr__(self) -> str:
        return f"<JebDoor casing={self._casing} leaf={self._leaf}>"

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """The door's arithmetic (:func:`_arithmetic`): ``shutting`` and
        ``opening``, each ``(tick, what happens)`` from the press, and
        ``measures``, ``shut`` 6, ``opened`` 4 and ``home`` 6."""
        return _ARITHMETIC

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, low_west_sticky: bool) -> Circuit:
        """The door of :class:`JebDoor`'s docstring, ``low_west``'s piston
        sticky or not."""
        parts = []
        taken = set()

        def put(part):
            taken.add(part.at)
            parts.append(part)

        for stroke, piston in self.PISTONS.items():
            low = stroke.startswith("low")
            put(Part.piston(piston, pushing="up" if low else "down",
                            sticky=low_west_sticky or stroke != "low_west"))
            put(Part.block(self.HOMES[stroke], self._leaf,
                           casing=_LEAF_ROLE))
        for across in range(-1, 3):
            for up in (-1, 2):
                for out in (-1, 0, 1):
                    if (across, up, out) not in taken:
                        put(Part.block((across, up, out), self._casing,
                                       casing=_COURSE_ROLE))
        for across in (-1, 2):
            for up in (0, 1):
                for out in (-1, 0, 1):
                    put(Part.block((across, up, out), self._casing,
                                   casing=_COURSE_ROLE))
        for cell in self.BUTTONS.values():
            put(Part.button(cell, on="west", block=_BUTTON))
        for cell in self.LINE + self.DOWN + self.UP:
            put(Part.dust(cell))
        put(Part.bulb(self.BULB))
        for cell, toward in self.COMPARATORS.items():
            put(Part.comparator(cell, toward=toward))
        for cell in self.REPEATERS:
            put(Part.repeater(cell, toward="south", delay=1))
        for across, up, out in (self.LINE + self.DOWN + self.UP
                                + tuple(self.COMPARATORS) + self.REPEATERS):
            under = (across, up - 1, out)
            if under not in taken:
                put(Part.block(under, self._casing, casing=_LINE_ROLE))
        volume = dict.fromkeys(self.DOORWAY, "sweep")
        buttons = set(self.BUTTONS.values())
        for across, up, _ in self.DOORWAY:
            for out in (-1, 1):
                if (across, up, out) not in buttons:
                    volume[(across, up, out)] = "access"
        volume.update(dict.fromkeys(self.CLEAR, "clear"))
        return Circuit(
            parts, name=name, volume=volume,
            ports=[Port(port, cell, "east", HAND,
                        stand=self.NEAR if port == "near" else self.FAR)
                   for port, cell in self.BUTTONS.items()],
            nets=[Net("switch", tuple(self.BUTTONS.values()),
                      tuple(self.PISTONS.values()))],
            strokes=[Stroke(stroke, piston, (self.HOMES[stroke],))
                     for stroke, piston in self.PISTONS.items()])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The Jeb door, unplaced, named ``"jeb door"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"jeb door, a piston
        not sticky"``: the same parts and strokes with ``low_west``'s
        piston not sticky, which pushes its leaf into the doorway and
        leaves it there. It differs from :meth:`circuit` in that piston's
        block alone."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame. A
        button releases on a tick of its own 20 ticks after a press
        (``ButtonBlock``, javap 26.3), and a :class:`~.scenario.Still`
        waits on it, so every measure is a named
        :class:`~.scenario.Expect` with a window, met before the ``Still``:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the door is written at rest, open, the bulb unlit;
        2. the near button is pressed, and 3 ticks on ``Snapshot("mid")``
           records the box -- by the arithmetic the high leaves moving
           pistons in the doorway's upper cells and the low pistons not yet
           started -- which nothing holds;
        3. each doorway cell holds the leaf block within 12 ticks of the
           press, the high cells first and the low west one measured as
           ``shut`` (6 by :meth:`arithmetic`); the box goes still within 40
           ticks of the press, past the button's release; each piston is
           extended, and ``Snapshot("shut")`` records the door shut, a
           pose;
        4. the far button is pressed, and each doorway cell is air within
           12 ticks, the high cells first and the low west one measured as
           ``opened`` (4), and the low west leaf home in the floor, measured
           as ``home`` (6); the box goes still within 40 ticks; each home
           holds its leaf, every state of the box stands as it did at rest,
           and ``Snapshot("back")`` records it, a pose.

        Each window counts from the press before it, and no step needs a
        player, the sky or a dimension. Built for the leaf's id, which its
        steps name."""
        return (_toggle(self._leaf.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame. No cross
        case: a door of other blocks is ``static``."""
        scenarios = self.scenarios()
        return (("jeb_door", self.circuit(), scenarios, "pass"),
                ("jeb_door_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned: the
        low west leaf's home, under the doorway's low west cell, at ``(x,
        y, z)`` itself -- the floor course is ``up=-1``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The door placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the doorway's low west
        cell: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this door or its twin, laid over the world -- its cells, its volume
        as air -- so it reads the same before the machine is written and
        after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`NEAR`'s world cell, in the box of the doorway's west
        column alone -- ``across`` 0, ``out`` -2 to 2, ``up`` -1 to
        ``HEAD_ROOM`` -- since the rule answers for its doorway: the walls
        round the passage are the builder's.

        1. at rest, with no jump, :attr:`FAR` must be reached and the walk
           come back, else ``"with the door open nobody walks through from
           <near> to <far> and back"``;
        2. with all four strokes out (``placed.world_pose(...)`` laid too),
           with a jump allowed, :attr:`FAR` must not be reached, else
           ``"with the door shut a walk passes from <near> to <far>"``.

        Where nobody can stand on :attr:`NEAR`, the first walk has nowhere
        to start, and its fault is the answer.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one."""
        from ...survey import StepSpace, reachable
        from .._common import AIR as _AIR, HEAD_ROOM

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        near = placed.world_cell(self.NEAR)
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((0, up, out))
                   for up in (-1, HEAD_ROOM) for out in (-2, 2)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), _AIR)
        rest.update(placed.world_cells())
        shut = dict(rest)
        shut.update(placed.world_pose(*self.PISTONS))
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
        # walk could start the shut one can. A jump allowed is the stricter
        # claim: the high leaves over the low ones leave no room to rise
        # onto either.
        space = StepSpace(save, overlay=shut, dimension=dimension)
        walked = reachable(space, near, low, high, allow_jump=True)
        if far in walked.reached:
            faults.append(f"with the door shut a walk passes from {near} to "
                          f"{far}")
        return faults


_ARITHMETIC = _arithmetic()


def _kept_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), the strictest it
    plays, then to the door's own row, that it conducts, since each button
    hangs on a casing cell."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE_ROLE, rule=_RULE,
                stands="its buttons, its dust, its comparators and its "
                       "repeaters stand on",
                probe=JebDoor.MOUNTS["near"])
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
                probe=JebDoor.HOMES["low_west"], argument="leaf")
    written = _written(leaf)
    if not facts(written.name, written.properties).holds("up"):
        raise NBTError(f"{_RULE} refuses leaf={written}: {_NO_FULL_TOP}")
    return kept


@lru_cache(maxsize=None)
def _toggle(leaf: str) -> Scenario:
    """JebDoor's one scenario (:meth:`JebDoor.scenarios`) for leaves of the
    block ``leaf``, built once a block."""
    door = JebDoor
    high = (door.SHUT["high_west"], door.SHUT["high_east"])
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Press(door.BUTTONS["near"]),
        Wait(3),
        Snapshot("mid"),
        *(Expect(cell, block=leaf, within=12) for cell in high),
        Expect(door.SHUT["low_west"], block=leaf, within=12, name="shut"),
        Expect(door.SHUT["low_east"], block=leaf, within=12),
        Still(timeout=40),
        *(Expect(piston, {"extended": "true"})
          for piston in door.PISTONS.values()),
        Snapshot("shut"),
        Press(door.BUTTONS["far"]),
        *(Expect(cell, block=AIR, within=12) for cell in high),
        Expect(door.SHUT["low_west"], block=AIR, within=12, name="opened"),
        Expect(door.SHUT["low_east"], block=AIR, within=12),
        Expect(door.HOMES["low_west"], block=leaf, within=12, name="home"),
        Still(timeout=40),
        *(Expect(home, block=leaf) for home in door.HOMES.values()),
        Unchanged("rest", name="restored"),
        Snapshot("back"),
    ))


def _rebuilt(casing, leaf) -> JebDoor:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return JebDoor(casing=casing, leaf=leaf)
