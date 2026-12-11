"""Canes: the farms of a plant that grows up out of its own block.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`CaneFarm`, which answers the catalog's request "sugar cane,
bamboo" (``catalog.RULES``) for sugar cane; its bamboo is
``BambooFarm``'s (:mod:`.bamboo`).

**Where the design came from.** The core is the arrangement any player
would call the standard sugar cane farm: an observer watching the third
cell of each cane over a piston, dust behind the observer feeding the
block beside the piston, and the cane on a block beside water over hoppers
that carry the harvest to a chest -- the game's own ``SugarCaneBlock``
(``randomTick``, ``canSurvive``), ``ObserverBlock``, ``PistonBaseBlock``
and ``HopperBlockEntity`` (javap 26.3), and the Minecraft Wiki's
"Tutorials/Sugar cane farming". No grid was consulted: the layout was grown
by the runs of the group's design from the parts' code. Ours: the empty
buffer column at each end of the row, the lamp over each column's water,
the levels -- everything on the ground as it is, the hoppers at the feet
-- and the tiling.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts
from .casing import keep, unfit
from .circuit import Circuit, HAND, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Grow,
    Holds,
    Lying,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)

__all__ = ["CaneFarm"]

#: The circuit's name, and its twin's.
_NAME = "cane farm"
_TWIN_NAME = "cane farm, observers turned away"

#: The rule's name, as its refusals say it.
_RULE = "CaneFarm"

#: The casing role of the block under each column's dust, which the dust
#: lies on and which powers the piston beside it; and of every other
#: casing cell (``casing.ROLES``).
_LINE = "line"
_COURSE = "course"

_CANE = "minecraft:sugar_cane"
_MUD = "minecraft:mud"
_AIR = "minecraft:air"

#: The farm's own rows for its casing, beyond the roles ``line`` and
#: ``course``.
_NOT_A_CONDUCTOR = ("it carries no signal, and the observer's pulse must "
                    "pass from the dust lying on it to the piston beside "
                    "it")
_CASING_NOT_WHOLE = ("its collision shape does not close every face, and "
                     "it stands under and behind each column's water and "
                     "at each end of it: water passes a face that is not "
                     "closed (FlowingFluid.canPassThroughWall)")

#: The blocks that raise a bubble column in the water over them -- the
#: game's ``enables_bubble_column_push_up`` and
#: ``enables_bubble_column_drag_down`` tags, held to the vendored tags by
#: ``tests/test_cane_farm.py`` -- and the farm's row against them: each
#: column's water stands on a casing cell, and ``LiquidBlock``'s
#: ``onPlace``, ``updateShape`` and ``neighborChanged`` schedule
#: ``BubbleColumnBlock.updateColumn`` for a source over one, which turns
#: the source into a ``bubble_column`` at its first block update (javap
#: 26.3).
_BUBBLE_COLUMN_FLOORS = frozenset({"minecraft:soul_sand",
                                   "minecraft:magma_block"})
_RAISES_A_BUBBLE_COLUMN = ("it stands under each column's water, and the "
                           "game turns a water source over it into a "
                           "bubble column at its first block update "
                           "(LiquidBlock, BubbleColumnBlock.updateColumn)")

#: The farm's own rows for its wall.
_WALL_CONDUCTS = ("it conducts power, and the end wall stands over the "
                  "chest: the game opens no chest under a block that "
                  "conducts power (survey.unsupported)")
_WALL_NOT_WHOLE = ("its collision shape does not close every face, and a "
                   "cut cane caught against the wall must find no way out "
                   "of its column but down")

#: Game ticks from a Grow over a column whose every cell is ticked each
#: game tick until its third cell holds cane: 16 random ticks a block (an
#: age of 15, then the cane above), less one, since the cane set in the
#: second cell is ticked in the tick it is set (the box is ticked upward).
_GROWN = 31
#: How many ticks ahead ``staggered`` puts column 0: a ``Grow`` of 8 then
#: a ``Wait(8)`` hands its column seven random ticks.
_AHEAD = 7
#: The windows of the two ``grown`` readings, a few ticks past each.
_GROWN_WITHIN = 36
_STAGGERED_WITHIN = 30
#: The ticks each ``Grow`` of a scenario runs.
_GROW = 40


def _count(count) -> int:
    """``count`` as a :class:`CaneFarm` keeps it, or the refusal."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of columns of "
                        f"cane, 1 or more, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} grows 1 or more columns of cane, not "
                       f"{count}")
    return count


def _kept_casing(casing) -> BlockState:
    """``casing`` as the farm keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`) and to the role
    ``course`` (:func:`.casing.unfit`), then to the farm's own rows, that
    it raises no bubble column in the water over it, that it conducts and
    that its collision closes every face."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its dust lies on, and its water stands beside",
                probe=CaneFarm.LINE)
    written = _written(casing)
    why = unfit(kept, _COURSE)
    if why is not None:
        raise NBTError(f"{_RULE} refuses casing={written}: {why}")
    if written.name in _BUBBLE_COLUMN_FLOORS:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_RAISES_A_BUBBLE_COLUMN}")
    found = facts(written.name, written.properties)
    if not found.conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if found.collision != FULL_FACES:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_CASING_NOT_WHOLE}")
    return kept


def _kept_wall(wall) -> BlockState:
    """``wall`` as the farm keeps it: refused as a Mix or a Material, then
    held to the role ``course`` (:func:`.casing.keep`), since it stands by
    itself and changes by nothing round it, then to the farm's own rows,
    that it conducts nothing and that its collision closes every face."""
    _one_block(wall, "wall", _RULE)
    kept = keep(wall, _COURSE, rule=_RULE,
                stands="that closes each column of cane and caps it",
                probe=CaneFarm.WALL, argument="wall")
    written = _written(wall)
    found = facts(written.name, written.properties)
    if found.conductor:
        raise NBTError(f"{_RULE} refuses wall={written}: {_WALL_CONDUCTS}")
    if found.collision != FULL_FACES:
        raise NBTError(f"{_RULE} refuses wall={written}: {_WALL_NOT_WHOLE}")
    return kept


class CaneFarm:
    """A row of ``count`` columns of sugar cane, each cut by its own piston
    as it grows three high, the harvest carried by hoppers to a chest: the
    catalog's "sugar cane, bamboo", for sugar cane. Nothing is planted by
    hand: the writer lays each column's first cane, which stays when the
    two above it are cut and grows again.

    ``count`` is how many columns, 1 or more (:attr:`UNITS`, 1 to 3, are
    what the game ran; a longer row is ``tiled``). ``casing`` is the one
    block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default; ``wall``, the
    glass the columns are closed and capped with, ``minecraft:glass``
    unless said. Both are kept as their canonical state less what a block
    update derives. The mud, the water, the lamps (:attr:`LAMP`) and the
    cane are the mechanism's, never the caller's.

    **The mechanism.** Each column's cane stands on mud with a water source
    beside the mud. An observer watches the column's third cell; when a
    cane grows into it, its pulse runs through one dust into the block
    beside the piston at the second cell, which pushes its arm through the
    cane: the second cane breaks, the third follows a tick later, and the
    first stays and grows again. The canes fall onto the mud, and the
    hopper under it, which picks up what lies over mud (14/16 high, no full
    collision), hands them south along the row into the chest.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: nothing is written at
    ``up=-1``, so it stands on the ground as it is. Columns stand at out
    ``k`` for ``k`` in ``-1 .. n``: ``0 .. n-1`` the units, ``-1`` and
    ``n`` the buffers; the end walls at out ``-2`` and ``n+1``.

    ================================================  ======================
    cells                                             part
    ================================================  ======================
    every column: ``(0, 0, k)``                       a hopper into south
    ``(0, 1, k)``; ``(-1, 1, k)``                     mud; still water
                                                      (``Part.water``)
    ``(-1, 0, k)``, ``(-2, 1, k)``, ``(1, 1, k)``     casing under and
                                                      behind the water and
                                                      beside the mud
                                                      (``course``)
    ``(-1, 2, k)``                                    the lamp,
                                                      :attr:`LAMP`, over the
                                                      water and under the
                                                      piston
    ``(1, 2..4, k)``; ``(0, 5, k)``                   wall; wall, the cap
    unit: ``(0, 2, k)``                               sugar cane, ``age`` 0
    unit: ``(-1, 3, k)``; ``(-1, 4, k)``              a piston pushing
                                                      east; an observer
                                                      watching east
    unit: ``(-2, 3, k)``; ``(-2, 4, k)``              casing (``line``: the
                                                      dust lies on it and it
                                                      powers the piston);
                                                      dust
    buffer: ``(-1, 3, k)``, ``(-1, 4, k)``            casing (``course``)
    ends ``z = -2, n+1``: ``(0, 2..4, z)``;           wall; casing; casing
    ``(-1, 1, z)``; ``(0, 1, z)``                     at ``-2``, **wall** at
                                                      ``n+1``, over the
                                                      chest, which must not
                                                      conduct
    tail: ``(0, 0, n+1)``                             a chest, its front
                                                      east
    ================================================  ======================

    ``16 n + 37`` blocks, across ``-2..1``, up ``0..5`` -- six high -- and
    out ``-2..n+1``. Nothing stands at ``(-2, 2, k)``: the line block has
    air under it, as in every run. Volume: each unit's ``(0, 3, k)``
    ``sweep`` and ``(0, 4, k)`` ``clear``, both growing sugar cane
    (``grows``); each buffer's ``(0, 2..4, k)`` ``clear``; ``(1, 0..1,
    n+1)`` ``access``, in front of the chest. Port ``out``, a hand port at
    the chest met from the east, a player standing on ``(1, -1, n+1)``. No
    net: the observer's pulse is unjudged by the static checks, so the farm
    is written at ``run`` and ``tiled`` only. No strokes: a two-tick pulse
    leaves no still pose with the arm out, so the motion check names each
    piston not judged. Tiles: step ``(0, 0, 1)``, the unit column 0, the
    tail the far buffer, the end wall and the chest. Positional: it holds
    dust and pistons.

    **Why the buffers.** A cane popped in the arm's path is squeezed
    against the wall beyond it. With an open cell beside it along the row
    it slips there and falls to the mud. With a wall on both sides -- one
    column, or the end column against an end wall -- its box can overlap
    that wall, it has no side to leave by (``Entity.moveTowardsClosestSpace``
    goes up where none is open), and it rises through the cap and lies on
    the roof: the group's design runs lost one in 1 to 4 of 32 copies at
    one column with walls at both ends. The buffers are those open cells:
    mud and a hopper under them, no cane, no piston. So every cane cell has
    an open cell on both sides along the row.

    **Why the lamps.** Every column's floor is mud, a spawn floor, and the
    cells over it are air or cane, so with no light a monster spawns in any
    column by night, and all day under a roof. The lamp over each water
    source gives each first cane cell block light 14. It conducts nothing
    and nothing powers it, so no signal moves.

    **The twin** (:meth:`twin`) is the same parts with every observer
    watching west, away from the cane: nothing is cut. It declares no
    tiles: a twin is a rule's fault, not a tiling of another unit.

    **What it is honest about.** One cane a column. The dust behind the
    observers is one line, so a cane grown in one column fires every piston
    within 15 dust of it, cutting its neighbors at two high: they yield one
    cane each (``staggered``). A row longer than three is ``tiled``. Bamboo
    is not built. The farm is six high and the cane shows through the wall.
    Break a column's first cane or its mud and that column grows nothing
    until a cane is planted on the mud by hand. :meth:`describe` says it in
    words.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them) or less than 1 (an
    ``NBTError``). For ``casing`` and ``wall``: ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why: a casing that cannot play the role
    ``line`` or ``course`` (:func:`.casing.unfit`), that is no plain block,
    that raises a bubble column in the water over it -- magma, soul sand --
    that is no conductor -- glass -- or whose collision does not close
    every face; a wall that cannot play the role ``course``, that is no
    plain block, that conducts -- stone -- or whose collision does not
    close every face -- a pane. Stone, smooth stone, stone bricks and
    planks carry the casing; glass and tinted glass the wall.

    Immutable and hashable: equal to another when its count, casing and
    wall are. A copy is the value itself, and a pickle rebuilds it through
    its constructor.
    """

    #: The counts the catalog samples, which the game runs.
    UNITS = (1, 2, 3)
    #: The lamp over each column's water: the mechanism's, never the
    #: caller's.
    LAMP = "minecraft:glowstone"
    #: Column 0's first cane, its piston, its observer and its line block,
    #: local (across, up, out), designed facing south; column ``k`` is
    #: each moved ``k`` out.
    CANE = (0, 2, 0)
    PISTON = (-1, 3, 0)
    OBSERVER = (-1, 4, 0)
    LINE = (-2, 3, 0)
    #: Column 0's third cell, which its observer watches.
    TOP = (0, 4, 0)
    #: A wall cell of column 0.
    WALL = (1, 2, 0)
    #: The step from one column to the next.
    STEP = (0, 0, 1)

    __slots__ = ("_count", "_casing", "_wall", "_memo")

    def __init__(self, count, *, casing, wall="minecraft:glass"):
        set_ = object.__setattr__
        set_(self, "_count", _count(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_wall", _kept_wall(wall))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a CaneFarm is immutable")

    def __delattr__(self, name):
        raise AttributeError("a CaneFarm is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "CaneFarm":
        return self

    def __deepcopy__(self, memo) -> "CaneFarm":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing, self._wall)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many columns of cane, 1 or more."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def wall(self) -> BlockState:
        """The wall block, likewise."""
        return self._wall

    @property
    def chest(self) -> tuple:
        """The chest's local cell, ``(0, 0, count + 1)``."""
        return (0, 0, self._count + 1)

    @property
    def canes(self) -> tuple:
        """Each column's first cane, local, column 0 first."""
        return tuple((0, 2, k) for k in range(self._count))

    def _key(self) -> tuple:
        return (self._count,) + tuple(
            (state.name, tuple(sorted(state.properties.items())))
            for state in (self._casing, self._wall))

    def __eq__(self, other) -> bool:
        if not isinstance(other, CaneFarm):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((CaneFarm, self._key()))

    def __repr__(self) -> str:
        return (f"<CaneFarm count={self._count} casing={self._casing} "
                f"wall={self._wall}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, watching: str, tiled: bool) -> Circuit:
        """The layout of :class:`CaneFarm`'s docstring, every observer
        watching ``watching``; with its tiles where ``tiled``."""
        n, casing, wall = self._count, self._casing, self._wall
        parts: list = []
        volume: dict = {}
        grows: dict = {}

        def course(cell):
            parts.append(Part.block(cell, casing, casing=_COURSE))

        def walled(cell):
            parts.append(Part.block(cell, wall))

        for k in range(-1, n + 1):
            parts += [Part.hopper((0, 0, k), into="south"),
                      Part.block((0, 1, k), _MUD),
                      Part.water((-1, 1, k)),
                      Part.block((-1, 2, k), self.LAMP)]
            for cell in ((-1, 0, k), (-2, 1, k), (1, 1, k)):
                course(cell)
            for up in (2, 3, 4):
                walled((1, up, k))
            walled((0, 5, k))
            if 0 <= k < n:
                parts += [Part.block((0, 2, k), _CANE),
                          Part.piston((-1, 3, k), pushing="east"),
                          Part.observer((-1, 4, k), watching=watching),
                          Part.block((-2, 3, k), casing, casing=_LINE),
                          Part.dust((-2, 4, k))]
                volume[(0, 3, k)] = "sweep"
                volume[(0, 4, k)] = "clear"
                grows[(0, 3, k)] = (_CANE,)
                grows[(0, 4, k)] = (_CANE,)
            else:
                course((-1, 3, k))
                course((-1, 4, k))
                for up in (2, 3, 4):
                    volume[(0, up, k)] = "clear"
        for z in (-2, n + 1):
            for up in (2, 3, 4):
                walled((0, up, z))
            course((-1, 1, z))
            if z < 0:
                course((0, 1, z))
            else:
                walled((0, 1, z))
        chest = self.chest
        parts.append(Part.chest(chest, front="east"))
        volume[(1, 0, n + 1)] = "access"
        volume[(1, 1, n + 1)] = "access"
        tiles = None
        if tiled:
            cells = {part.at for part in parts} | set(volume)
            tiles = Tiles(n, self.STEP,
                          unit=tuple(sorted(c for c in cells if c[2] == 0)),
                          tail=tuple(sorted(c for c in cells if c[2] >= n)))
        return Circuit(
            parts, name=name,
            ports=[Port("out", chest, "east", HAND, stand=(1, -1, n + 1))],
            volume=volume, grows=grows, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The farm, unplaced, named ``"cane farm"``: what a session places
        and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_NAME, "east", True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"cane farm, observers
        turned away"``: the same parts with every observer watching west,
        away from the cane, so that nothing is cut. It differs from
        :meth:`circuit` in the observers' cells alone, and declares no
        tiles."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, "west", False))

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: ``grown``, column 0's third cell holding cane, 31 game
        ticks after the ``Grow`` in ``harvest`` -- 16 random ticks a block,
        less the tick the second cane is ticked in as it is set -- and 24 in
        ``staggered``, whose column 0 is seven random ticks ahead. The
        harvest counts are spreads, since each cane's path to the hopper
        differs copy to copy, and no measure here."""
        found = {"harvest": {"grown": _GROWN}}
        if self._count >= 2:
            found["staggered"] = {"grown": _GROWN - _AHEAD}
        return found

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame as it turns the
        circuit: ``(harvest,)`` for one column, ``(harvest, staggered)``
        from two.

        ``harvest``: ``Snapshot("rest")``, a ``Wake()`` and
        ``Unchanged("rest")``; a ``Grow`` of 40 over every column's three
        cells; column 0's third cell holding cane within 36 (``grown``),
        read on column 0 alone, since a windowed step is one a tick and a
        fourth column's reading would come after its cut; ``2 n`` cane in
        the chest within ``220 + 24 n`` (``first_harvest``); every second
        cell air and every first cell cane; the same ``Grow`` again and
        ``4 n`` cane in the chest (``second_harvest``) -- nothing was
        replanted; 40 ticks more; nothing loose in the box grown by one
        (``none_loose``); and the chest holding ``4 n`` and nothing else.

        ``staggered``: after the same rest, a ``Grow`` of 8 over column 0
        and a ``Wait(8)``, then a ``Grow`` of 40 over the row; column 0's
        third cell holding cane within 30 (``grown``); ``n + 1`` cane in
        the chest within ``220 + 24 n`` (``harvest``) -- column 0's harvest
        fires the row while the others stand two high, and they yield one
        each; every second cell air and every first cell cane; 60 ticks
        more; nothing loose; and the chest holding ``n + 1`` and nothing
        else.

        No step needs a player, the sky or a dimension: the lamps light
        nothing the scenarios read."""
        found = (_harvest(self._count),)
        if self._count >= 2:
            found += (_staggered(self._count),)
        return found

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``cane_farm_<n>``, which must pass in every frame; and, for one
        column only, ``cane_farm_1_twin``, its twin, asked ``harvest``,
        which must fail. Both scenarios are of the one case: a layout is
        pinned under one rule name. No cross-run."""
        n = self._count
        scenarios = self.scenarios()
        found = ((f"cane_farm_{n}", self.circuit(), scenarios, "pass"),)
        if n == 1:
            found += ((f"cane_farm_{n}_twin", self.twin(), scenarios[:1],
                       "fail"),)
        return found

    def describe(self) -> str:
        """What the farm asks of whoever keeps it, one sentence a line:
        what is by hand and what is not, what kills a column, what one
        cane does to its neighbors, and what a later earthwork takes."""
        n = self._count
        columns = "1 column" if n == 1 else f"{n} columns"
        return "\n".join((
            f"A cane farm of {columns}: nothing is planted by hand -- each "
            f"column's first cane is written with the farm, stays when the "
            f"two above it are cut, and grows again; the harvest is taken "
            f"from the chest.",
            "Break a column's first cane or the mud under it and that "
            "column grows nothing until a cane is planted on its mud by "
            "hand.",
            "The observers feed one line of dust, so a cane grown in one "
            "column fires every piston within 15 dust of it: its "
            "neighbors are cut at two high and yield one cane each.",
            "A later earthwork takes it without overwrite=: mud is natural "
            "ground and sugar cane is vegetation, so a grade or "
            "clear_vegetation over the farm removes them.",
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The farm stood on the ground block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, column 0's hopper at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The farm placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        ground block under column 0's hopper:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _harvest(n: int) -> Scenario:
    """CaneFarm's ``harvest`` (:meth:`CaneFarm.scenarios`) at ``n``
    columns, built once a count."""
    chest = (0, 0, n + 1)
    low, high = (0, 2, 0), (0, 4, n - 1)
    window = 220 + 24 * n
    steps = [Snapshot("rest"), Wake(), Unchanged("rest"),
             Grow(low, high, _GROW),
             Expect(CaneFarm.TOP, block=_CANE, within=_GROWN_WITHIN,
                    name="grown"),
             Holds(chest, _CANE, 2 * n, within=window, name="first_harvest")]
    steps += [Expect((0, 3, k), block=_AIR) for k in range(n)]
    steps += [Expect((0, 2, k), block=_CANE) for k in range(n)]
    steps += [Grow(low, high, _GROW),
              Holds(chest, _CANE, 4 * n, within=window,
                    name="second_harvest"),
              Wait(40),
              Lying((-3, -1, -3), (2, 6, n + 2), None, 0, name="none_loose"),
              Holds(chest, None, 4 * n)]
    return Scenario("harvest", tuple(steps))


@lru_cache(maxsize=None)
def _staggered(n: int) -> Scenario:
    """CaneFarm's ``staggered`` (:meth:`CaneFarm.scenarios`) at ``n``
    columns, two or more, built once a count."""
    chest = (0, 0, n + 1)
    steps = [Snapshot("rest"), Wake(), Unchanged("rest"),
             Grow((0, 2, 0), (0, 4, 0), _AHEAD + 1), Wait(_AHEAD + 1),
             Grow((0, 2, 0), (0, 4, n - 1), _GROW),
             Expect(CaneFarm.TOP, block=_CANE, within=_STAGGERED_WITHIN,
                    name="grown"),
             Holds(chest, _CANE, n + 1, within=220 + 24 * n, name="harvest")]
    steps += [Expect((0, 3, k), block=_AIR) for k in range(n)]
    steps += [Expect((0, 2, k), block=_CANE) for k in range(n)]
    steps += [Wait(60),
              Lying((-3, -1, -3), (2, 6, n + 2), None, 0, name="none_loose"),
              Holds(chest, None, n + 1)]
    return Scenario("staggered", tuple(steps))


def _rebuilt(count, casing, wall) -> CaneFarm:
    """A farm rebuilt through its constructor, which is how one
    unpickles."""
    return CaneFarm(count, casing=casing, wall=wall)
