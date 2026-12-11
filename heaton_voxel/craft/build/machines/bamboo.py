"""Bamboo: the farm of a plant cut by a lever, a row of pistons at once.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenario the game's test server is asked,
so the probe (``tools/probe_machines.py --rule BambooFarm``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`BambooFarm`, which answers the catalog's request "sugar cane,
bamboo" for bamboo, beside :class:`~.canes.CaneFarm` and not inside it.

**Where the design came from.** A row of pistons over a row of plants over
hoppers is the common shape of any player's crop farm; this layout is the
later track's group 8 design's (``later/group8/DESIGN.md`` 4.3), grown by
its development runs of 2026-12-11 from the parts' code and the game's own
``BambooStalkBlock``, ``PistonBaseBlock``, ``RedstoneWireBlock`` and
``HopperBlockEntity`` (javap 26.4). No grid was consulted. Every column's
bamboo stands two high under a glass cap, so one piece a column grows; one
floor lever's dust line runs over every piston, and the arms pop each upper
piece in the tick the stroke starts and push it west into a drop shaft over
one serpentine line of hoppers to one chest.

**Why it is cut by a lever and not by observers.** The farm the catalog's
row first called for fires each piston from an observer watching its own
stalk. The group's prototype of it lost a piece about once in 1,940
harvests -- 19 of 36,864 over 12,288 copies of three harvests, a piece left
on the stalk, high in the shaft, outside every named region or gone -- since
an observer cannot watch the cell its own arm cuts, so it always cuts two
pieces and the second falls onto the arm. No vendoring run at 2,720 copies
a frame passes that. The lever farm caps the stalk two high, so there is no
second piece: 10,752 column harvests at 1 to 3 units with none lost
(``bamboo_lever`` 2, ``--quick``), and 272 of 272 copies in all 24 frames
at every hash class and residue once (``lever_cause``, below). The observer
trigger is not built.

**A dust line and the pistons under it** (the design's section 2). The
dust line lies on glass, so it powers no block: each piston is powered by
quasi-connectivity, from what would power the cell over it
(``PistonBaseBlock.getNeighborSignal``) -- the dust on top of that cell, and
any conductor beside it at its own level that dust standing on it powers.
But a piston hears of a change only from the cells that update it: a dust
that changes updates its own neighbors and theirs, so the dust over the
piston's own quasi cell reaches it and the dust one cell along the line
does not. And dust depowers through the default evaluator's ``HashSet``, in
an order the site fixes. So where a conductor stands beside a quasi cell,
the piston's last update can come while the next dust along is still above
0, reading that conductor powered, and the piston is left out, armed, with
nothing to update it again. The review's isolating run of 2026-12-11
(``later/group8/review-design/lever_cause.py``, ``--launches 1 --repeats
1``, every class and residue once, 272 copies a frame) shows exactly that
split: the glass farm at 1, 2 and 3 units (``glass_1`` to ``glass_3``) held
in 272 of 272 copies in all 24 frames; two units with stone under the stalk
columns' dust alone, directly over each piston (``stone_k_2``), held in
272 of 272 in all 8; two units with stone under the dividers' dust alone,
beside each quasi cell (``stone_d_2``), failed in every frame, 49, 98, 98,
50, 50, 98, 98 and 50 of 272 holding, by hash class, the farm's first
prototype with stone under the whole line having held in no frame. So every
cell of the line's bed is glass, the casing never reaches it, and the
constructor holds every cell horizontally beside a quasi cell to
``block_facts``' conduction, refusing naming the cell.

**Seven units at most.** The lever gives the dust beside it 15 and every
dust one less a cell, so column 0's dust has ``16 - 2 count``: 2 at 7 units
and 0 at 8, where column 0's piston never fires (``lever_long``, ``--quick``:
7 units held in 32 of 32 copies in all 8 frames, 8 units in none, the chest
never reaching its count). Nothing else stops a longer row: from 2 units the
static check calls every piston's net not judged, which passes at
``tiled``. So :attr:`BambooFarm.MOST` is 7, and a count above it is refused
by name.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from .casing import keep, unfit
from .circuit import HAND, Circuit, Net, Port, Stroke, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Grow,
    Holds,
    Lying,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from .stock import BAMBOO

__all__ = ["BambooFarm"]

#: The rule's name, as its refusals say it.
_RULE = "BambooFarm"

#: The circuit's name, and its twin's.
_NAME = "bamboo farm"
_TWIN_NAME = "bamboo farm, its line one dust short of the lever"

#: The casing role of the block the lever stands on, and of every other
#: casing cell (``casing.ROLES``).
_LINE = "line"
_COURSE = "course"

_GLASS = "minecraft:glass"
_MUD = "minecraft:mud"
_AIR = "minecraft:air"
#: Each column's base, which the writer lays and which stays when the
#: piece over it is cut.
_STALK = "minecraft:bamboo"
#: The bed every dust of the line lies on, the piston's quasi cell and the
#: cells beside it: the mechanism's, never the caller's, since a conductor
#: beside a quasi cell leaves its piston out and armed (the module's
#: docstring).
_BED = _GLASS

#: The most units one lever's dust line carries: column 0's dust has
#: ``16 - 2 count``, 2 at 7 units and 0 at 8.
_MOST = 7

#: The ticks each ``Grow`` of the scenario runs, and the wait after it.
_GROW = 120
#: The ticks a ``Still`` after a throw of the lever waits at most.
_SETTLE = 20
#: The ticks a stroke takes from the throw, out or back, as the runs
#: measured it in every copy.
_STROKE = 3
#: The harvest window: ``60 + 32 count`` ticks after the push back.
_WINDOW = 60
_WINDOW_PER_UNIT = 32
#: How many rounds of growing and cutting ``harvest`` asks.
_ROUNDS = 3


def _counted(count) -> int:
    """``count`` as a :class:`BambooFarm` keeps it, or the refusal saying
    why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of units, 1 to "
                        f"{_MOST}, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} grows 1 unit or more, not {count}")
    if count > _MOST:
        raise NBTError(
            f"{_RULE} lays {_MOST} units at most, not {count}: its lever "
            f"gives the dust beside it 15 and every dust one less a cell, "
            f"so column 0's dust has 16 - 2 count, {16 - 2 * count} at "
            f"{count} units, and its piston needs 1 or more; a row of "
            f"{_MOST} leaves it 2. Lay two rows, each with its lever and "
            f"chest")
    return count


def _kept_casing(casing) -> BlockState:
    """``casing`` as the farm keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which the block
    the lever stands on plays, and to the role ``course``
    (:func:`.casing.unfit`), which every other casing cell plays."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE, stands="its lever stands on",
                probe=BambooFarm.LEVER_BLOCK)
    why = unfit(kept, _COURSE)
    if why is not None:
        raise NBTError(f"{_RULE} refuses casing={_written(casing)}: {why}")
    return kept


def _beside(cell) -> tuple:
    """The four cells horizontally beside ``cell``, in ``(across, out)``
    order."""
    x, y, z = cell
    return ((x - 1, y, z), (x, y, z - 1), (x, y, z + 1), (x + 1, y, z))


def _quasi_checked(parts, n: int) -> None:
    """The rule the farm stands on: no block that conducts stands
    horizontally beside a piston's quasi cell ``(1, 4, k)``. Refused as an
    ``NBTError`` naming the first such cell, in ``(across, out)`` order,
    column 0's first."""
    states = {cell: state for part in parts
              for cell, state in part.cells.items()}
    for j in range(n):
        quasi = (1, 4, 2 * j)
        for cell in _beside(quasi):
            state = states.get(cell)
            if state is None or not facts(state.name,
                                          state.properties).conductor:
                continue
            raise NBTError(
                f"{_RULE} refuses its layout: {state} at {cell} conducts, "
                f"and it stands beside {quasi}, the cell over the piston at "
                f"(1, 3, {2 * j}), which reads it by quasi-connectivity "
                f"while only its own column's dust updates the piston, so "
                f"as the line depowers the piston can be left out, armed")


def _layout(n: int, casing: BlockState, short: bool) -> tuple:
    """The parts, volume and growth of :class:`BambooFarm`'s table at ``n``
    units, and the tiles' unit and tail; with the line's last dust left out
    where ``short``."""
    parts: list = []
    volume: dict = {}
    grows: dict = {}
    t = 2 * n

    def course(cell):
        parts.append(Part.block(cell, casing, casing=_COURSE))

    def glass(cell):
        parts.append(Part.block(cell, _GLASS))

    for j in range(n):
        k, d = 2 * j, 2 * j + 1
        parts += [Part.hopper((-1, 0, k), into="east"),
                  Part.hopper((0, 0, k), into="south"),
                  Part.hopper((0, 0, d), into="west"),
                  Part.hopper((-1, 0, d), into="south"),
                  Part.block((0, 1, k), _MUD),
                  Part.block((0, 2, k), _STALK)]
        glass((0, 4, k))
        course((1, 1, k))
        parts += [Part.block((1, 2, k), BambooFarm.LAMP),
                  Part.piston((1, 3, k), pushing="west")]
        for cell in ((-2, 0, k), (1, 0, k), (-2, 0, d), (1, 0, d)):
            course(cell)
        volume[(0, 3, k)] = "sweep"
        grows[(0, 3, k)] = (_STALK,)
        for up in (1, 2, 3):
            volume[(-1, up, k)] = "clear"
        course((0, 1, d))
        for up in (2, 3, 4):
            glass((0, up, d))
        for up in (1, 2, 3):
            glass((-1, up, d))
        for up in (1, 2, 3):
            glass((1, up, d))
        for c in (k, d):
            for up in (1, 2, 3):
                glass((-2, up, c))
            glass((-1, 4, c))
            parts.append(Part.block((1, 4, c), _BED))
            if not (short and c == t - 1):
                parts.append(Part.dust((1, 5, c)))
    # The end wall.
    for up in (1, 2, 3):
        glass((0, up, -1))
    for up in (0, 1, 2, 3):
        glass((-1, up, -1))
    course((0, 0, -1))
    # The tail.
    parts.append(Part.chest((-1, 0, t), front="west"))
    course((0, 0, t))
    volume[(-2, 0, t)] = "access"
    volume[(-2, 1, t)] = "access"
    for up in (1, 2, 3):
        glass((0, up, t))
    for up in (1, 2, 3):
        glass((-1, up, t))
    parts += [Part.block((1, 4, t), casing, casing=_LINE),
              Part.lever((1, 5, t), on="down")]
    cells = {part.at for part in parts} | set(volume)
    unit = tuple(sorted(c for c in cells if c[2] in (0, 1)))
    tail = tuple(sorted(c for c in cells if c[2] >= t))
    return parts, volume, grows, unit, tail


class BambooFarm:
    """A row of ``count`` units of bamboo, each a stalk capped two high,
    every upper piece cut at once by one floor lever's line of pistons,
    pushed into a drop shaft and carried by one serpentine line of hoppers
    to a chest: the catalog's "sugar cane, bamboo", for bamboo. Nothing is
    planted by hand: the writer lays each column's base, which stays when
    the piece over it is cut and grows again.

    ``count`` is how many units, 1 to :attr:`MOST`, 7 (:attr:`UNITS` are
    what the game runs; 4, 5 and 6 are ``tiled``). ``casing`` names the
    block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what a
    block update derives: the lever's block plays the role ``line`` and
    every other casing cell ``course``. The mud, the bamboo, the glass, the
    lamps (:attr:`LAMP`) and the line's bed are the mechanism's, never the
    caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: nothing is written at
    ``up=-1``, so it stands on the ground as it is. Unit ``j`` is two
    columns along out, a stalk column ``k = 2 j`` and a divider ``d = 2 j +
    1``; the tail starts at ``t = 2 count``.

    ===========================  ======================  =================
    cells                        stalk column ``k``      divider ``d``
    ===========================  ======================  =================
    ``(-1, 0)``, ``(0, 0)``      hopper into east,       hopper into south,
                                 hopper into south       hopper into west:
                                                         one serpentine
                                                         line
    ``(0, 1)``                   mud                     casing
    ``(0, 2)``                   bamboo, the base        glass
    ``(0, 3)``                   the cut cell, sweep,    glass
                                 grows bamboo
    ``(0, 4)``                   glass, the cap          glass
    ``(-1, 1..3)``               the drop shaft, clear   glass
    ``(-1, 4)``, ``(-2, 1..3)``  glass lid, glass west   the same
                                 wall
    ``(1, 1..3)``                casing, the lamp, a     glass
                                 piston pushing west
    ``(1, 4)``                   glass, the line's bed,  glass, the line's
                                 the piston's quasi      bed, beside two
                                 cell                    quasi cells
    ``(1, 5)``                   dust                    dust
    ``(-2, 0)``, ``(1, 0)``      casing                  casing
    ===========================  ======================  =================

    The end wall closes the row at ``k = -1``: glass at ``(0, 1..3, -1)``
    and ``(-1, 0..3, -1)``, casing at ``(0, 0, -1)``. The tail: a chest at
    ``(-1, 0, t)``, its front west, two ``access`` cells before it at
    ``(-2, 0..1, t)``; casing at ``(0, 0, t)``; glass over both, three high;
    and the floor lever at :attr:`LEVER`, ``(1, 5, t)``, on casing at
    ``(1, 4, t)``, beside the line's last dust and two cells from the
    nearest quasi cell. ``36 count + 18`` blocks, across ``-2..1``, up
    ``0..5`` and out ``-1..t``.

    **How it cuts.** Each piston is powered from the cell over it by
    quasi-connectivity and updated by its own column's dust. Lever on:
    every arm goes out through its cut cell, pops the upper piece in the
    tick the stroke starts and carries it west into the shaft, where it
    falls onto the shaft's hopper. Lever off: the arms come back and the
    stalks grow again. The lamp beside each base gives the cut cell its
    light whatever stands over the farm, and keeps the mud from being a
    spawn floor.

    One port, ``cut``, the lever, worked by hand from above: it stands on
    top of the farm, five blocks over the ground, with nothing a player
    walks to beside it, so the port has no stand (``walked=False``) and the
    writer names the walk to it not judged. One net, ``cut``, the lever to
    every piston. One stroke a piston, ``cut0`` to ``cut<count - 1>``,
    moving nothing and coming back; the scenario reads each out at the pose
    ``out_<r>`` and back at ``home_<r>``. Growth: each cut cell, bamboo.
    The hoppers at cooldown 0 and the chest, all empty. Tiles: step ``(0,
    0, 2)``, the unit the cells at out 0 and 1, the tail the chest, its
    casing and glass and the lever, the head the end wall. Positional: it
    holds dust and pistons.

    **The twin** (:meth:`twin`) is the farm with its line's last dust, the
    one beside the lever, left out: no piston moves. It declares no tiles.

    **Proof, by count.** On stone, ``run`` at 1, 2, 3 and 7 units where the
    game ran them, ``tiled`` at 4, 5 and 6. ``proof="static"`` writes the
    farm at 1 unit only, in any casing: there the net is judged and
    reached, and the twin is refused as unreached. From 2 units the static
    check cannot judge a net with another piston of the machine's in it,
    so the farm is not written at ``static`` in any casing, and a twin of
    2 or more is refused as not judged.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them), less than 1, or more than
    :attr:`MOST` (an ``NBTError`` saying ``16 - 2 count``). For
    ``casing``: ``FROM_PALETTE``, ``None``, a Mix, a Material or anything
    that is no block (a ``TypeError``); text that does not parse (the
    parser's ``ValueError``); a block, property or value the game does not
    have (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` or ``course`` (:func:`.casing.unfit`) or is no plain block.
    And the layout itself is held to the rule above, a conductor beside a
    quasi cell refused naming the cell, which no casing reaches.

    Immutable and hashable: equal to another when its count and casing are.
    A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The counts the catalog samples, which the game runs: the weak end
    #: of the line, 7, is run, not argued.
    UNITS = (1, 2, 3, 7)
    #: The most units one lever's line carries.
    MOST = _MOST
    #: The lamp beside each base: the mechanism's, never the caller's.
    LAMP = "minecraft:glowstone"
    #: Column 0's base, its cut cell, its piston and its quasi cell, local
    #: (across, up, out), designed facing south; unit ``j``'s are each
    #: moved ``2 j`` out.
    BASE = (0, 2, 0)
    CUT = (0, 3, 0)
    PISTON = (1, 3, 0)
    QUASI = (1, 4, 0)
    #: The step from one unit to the next.
    STEP = (0, 0, 2)
    #: The block the lever stands on at one unit, the cell ``keep`` holds
    #: the casing at; at ``count`` units it is ``(1, 4, 2 count)``.
    LEVER_BLOCK = (1, 4, 2)

    __slots__ = ("_count", "_casing", "_memo")

    def __init__(self, count, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})
        layout = _layout(self._count, self._casing, False)
        _quasi_checked(layout[0], self._count)
        self._memo["layout"] = layout

    def __setattr__(self, name, value):
        raise AttributeError("a BambooFarm is immutable")

    def __delattr__(self, name):
        raise AttributeError("a BambooFarm is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "BambooFarm":
        return self

    def __deepcopy__(self, memo) -> "BambooFarm":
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
    def tail(self) -> int:
        """Where the tail starts along out, ``2 count``."""
        return 2 * self._count

    @property
    def chest(self) -> tuple:
        """The chest's local cell, ``(-1, 0, 2 count)``."""
        return (-1, 0, self.tail)

    @property
    def lever(self) -> tuple:
        """The lever's local cell, ``(1, 5, 2 count)``: the port ``cut``."""
        return (1, 5, self.tail)

    @property
    def pistons(self) -> tuple:
        """Each unit's piston, local, unit 0's first."""
        return tuple((1, 3, 2 * j) for j in range(self._count))

    @property
    def cuts(self) -> tuple:
        """Each unit's cut cell, local, unit 0's first."""
        return tuple((0, 3, 2 * j) for j in range(self._count))

    @property
    def bases(self) -> tuple:
        """Each unit's base, local, unit 0's first."""
        return tuple((0, 2, 2 * j) for j in range(self._count))

    @property
    def hoppers(self) -> tuple:
        """Every hopper of the line, local, in the order an item passes
        them."""
        found = []
        for j in range(self._count):
            k, d = 2 * j, 2 * j + 1
            found += [(-1, 0, k), (0, 0, k), (0, 0, d), (-1, 0, d)]
        return tuple(found)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, BambooFarm):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((BambooFarm, self._key()))

    def __repr__(self) -> str:
        return f"<BambooFarm count={self._count} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, short: bool) -> Circuit:
        """The layout of :class:`BambooFarm`'s docstring, the line's last
        dust left out where ``short``, with its tiles where it is not."""
        if short:
            layout = _layout(self._count, self._casing, True)
        else:
            layout = self._memo["layout"]
        parts, volume, grows, unit, tail = layout
        n = self._count
        lever = self.lever
        pistons = self.pistons
        return Circuit(
            parts, name=name,
            ports=[Port("cut", lever, "up", HAND, walked=False)],
            nets=[Net("cut", (lever,), pistons)],
            volume=volume, grows=grows,
            strokes=[Stroke(f"cut{j}", piston)
                     for j, piston in enumerate(pistons)],
            tiles=None if short else Tiles(n, self.STEP, unit, tail=tail))

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The farm, unplaced, named ``"bamboo farm"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"bamboo farm, its line
        one dust short of the lever"``: the same parts less the dust at
        ``(1, 5, 2 count - 1)``, beside the lever, so that no piston moves.
        It declares no tiles. Only the twin of 1 unit is run
        (:meth:`cases`)."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: each round's ``cut_<r>`` and ``back_<r>``, the box still
        3 ticks after each throw of the lever, as the runs measured in every
        copy. When the pieces reach the chest (``loose_<r>``, ``11 + 28
        count`` ticks after the push back in the runs) rests on where each
        piece falls, which the scenario's ``Grow`` makes chance, and is no
        measure here."""
        found = {}
        for r in range(_ROUNDS):
            found[f"cut_{r}"] = _STROKE
            found[f"back_{r}"] = _STROKE
        return {"harvest": found}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(harvest,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``; then
        three rounds, each a ``Grow`` of 120 over every column's base and
        cut cell and a ``Wait(120)``; each cut cell bamboo; the lever used,
        a ``Still`` (``cut_<r>``) and the pose ``out_<r>``, each piston
        extended; the lever used again, a ``Still`` (``back_<r>``) and the
        pose ``home_<r>``, each cut cell air; ``count x (r + 1)`` bamboo in
        the chest within ``60 + 32 count`` (``chest_<r>``); every hopper
        empty; nothing loose in the box grown by one (``loose_<r>``); and
        the chest holding nothing else. Then ``Unchanged("rest",
        name="restored")``. A ``Grow`` makes the trace chance, so the case
        is judged on its assertions."""
        return (_harvest(self._count, True),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin, ``(harvest,)``: :meth:`scenarios`'
        steps less its six poses, ``out_<r>`` and ``home_<r>``. The poses
        are there so that gate 8 sees each declared stroke go out and come
        back; a twin's strokes are not asked of it, and its arms never move,
        so a pose would show the stalk's growth into the cut cell with no
        piston seen to travel, which gate 8 refuses. It fails as the rule's
        own would, at the first ``extended`` after ``cut_0``."""
        return (_harvest(self._count, False),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``bamboo_farm_<n>``, which must pass in every frame; and, for one
        unit only, ``bamboo_farm_1_twin``, its twin, asked
        :meth:`twin_scenarios`, which must fail at the first ``extended``
        after ``cut_0``."""
        n = self._count
        found = ((f"bamboo_farm_{n}", self.circuit(), self.scenarios(),
                  "pass"),)
        if n == 1:
            found += ((f"bamboo_farm_{n}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the farm asks of whoever keeps it, one sentence a line:
        how it is worked, what is by hand, what kills a column, how long a
        row goes, what it is proven by, and what a later earthwork
        takes."""
        n = self._count
        units = "1 unit" if n == 1 else f"{n} units"
        pieces = ("the 1 piece reaches" if n == 1
                  else f"the {n} pieces reach")
        return "\n".join((
            f"A bamboo farm of {units}: wait for every stalk to stand two "
            f"high, then pull the lever (cut) -- every piston goes out "
            f"{_STROKE} ticks after the pull and cuts one piece a column "
            f"into the drop shaft -- and push it back; {pieces} "
            f"the chest within {_WINDOW + _WINDOW_PER_UNIT * n} ticks of "
            f"the push back.",
            "Nothing is planted by hand: each column's base is written "
            "with the farm, stays when the piece over it is cut, and grows "
            "again. Break a base or the mud under it and that column grows "
            "nothing until bamboo is planted on its mud by hand.",
            "The lever stands on top of the farm, five blocks over the "
            "ground, with nothing to stand on beside it: climb onto the "
            "farm's glass roof to reach it. The writer names the walk to "
            "it not judged.",
            f"One lever's dust line carries {_MOST} units at most: column "
            f"0's dust has 16 - 2 count. A bigger farm is several rows, "
            f"each with its lever and chest.",
            "Leave the line's bed glass: a block that conducts beside the "
            "cell over a piston leaves that piston out and armed, by hash "
            "class, as the line depowers.",
            "proof='static' writes it at 1 unit only: from 2 units the "
            "static check cannot judge a piston's net with another piston "
            "of the machine's in it, so a longer row is written at run, "
            "where a verdict covers it, or at tiled.",
            "The observer-fired farm is not built: it lost about one piece "
            "in 1,940 harvests, which no vendoring run passes.",
            "A later earthwork does not take the bamboo without "
            "overwrite=: craft reads it as built, not as vegetation, so a "
            "grade over it is refused and clear_vegetation leaves it. Its "
            "mud is natural ground, which an earthwork takes, and a stalk "
            "whose mud is taken is gone.",
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The farm stood on the ground block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, column 0's east hopper at ``(x, y +
        1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The farm placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        ground block under column 0's east hopper:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _harvest(n: int, posed: bool) -> Scenario:
    """BambooFarm's ``harvest`` at ``n`` units, built once a count: the
    rule's (:meth:`BambooFarm.scenarios`) where ``posed``, the twin's
    (:meth:`BambooFarm.twin_scenarios`), with no pose, where not."""
    t = 2 * n
    chest, lever = (-1, 0, t), (1, 5, t)
    cuts = [(0, 3, 2 * j) for j in range(n)]
    pistons = [(1, 3, 2 * j) for j in range(n)]
    hoppers = [(x, 0, c) for c in range(t) for x in (-1, 0)]
    window = _WINDOW + _WINDOW_PER_UNIT * n
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    for r in range(_ROUNDS):
        steps += [Grow((0, 2, 0), (0, 3, t - 2), _GROW), Wait(_GROW)]
        steps += [Expect(cell, block=_STALK) for cell in cuts]
        steps += [Use(lever), Still(timeout=_SETTLE, name=f"cut_{r}")]
        if posed:
            steps.append(Snapshot(f"out_{r}"))
        steps += [Expect(cell, {"extended": "true"}) for cell in pistons]
        steps += [Use(lever), Still(timeout=_SETTLE, name=f"back_{r}")]
        if posed:
            steps.append(Snapshot(f"home_{r}"))
        steps += [Expect(cell, block=_AIR) for cell in cuts]
        steps += [Holds(chest, BAMBOO, n * (r + 1), within=window,
                        name=f"chest_{r}")]
        steps += [Holds(cell, None, 0) for cell in hoppers]
        steps += [Lying((-3, -1, -2), (2, 6, t + 1), None, 0,
                        name=f"loose_{r}"),
                  Holds(chest, None, n * (r + 1))]
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("harvest", tuple(steps))


def _rebuilt(count, casing) -> BambooFarm:
    """A farm rebuilt through its constructor, which is how one
    unpickles."""
    return BambooFarm(count, casing=casing)
