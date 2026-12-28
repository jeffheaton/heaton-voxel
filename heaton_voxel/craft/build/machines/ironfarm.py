"""Ironfarm: three villagers a zombie frightens into summoning iron golems
onto water that carries them into lava.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule IronFarm``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`IronFarm`, of the family ``ironworks``, which answers the catalog's
request "iron farm".

**Where the design came from.** Villagers frightened by a zombie they can
see, summoning golems onto a floor that takes them away, is the mechanism of
every survival iron farm since 1.14 (the Minecraft Wiki's
"Tutorials/Iron golem farming" names it; no grid was copied from there).
This layout is the later track's group 17 design's
(``later/group17/DESIGN.md`` 4.1), drawn from the game's own
``VillagerPanicTrigger``, ``Villager.spawnGolemIfNeeded``, ``SpawnUtil``,
``IronGolem.checkSpawnObstruction``, ``VillagerCalmDown``, ``SleepInBed``
and ``LavaFluid`` and its data files (javap and ``loot_table/entities/``,
26.4.1), and laid as its development runs of 2026-12-27 laid it (``i1b``,
the review's ``R1`` and the revision's ``R4``, whose layout is
``later/group17/proto/cases/i1.py``'s with its beds in it). Ours: the single
room under a platform of four lanes, the slot, the lava held on dead coral
fans, and the two glass lanes.

**The floor is the rule's to state.** A golem is summoned onto the first
floor the game finds in a column within 8 blocks of the villager and 6 up or
down, whoever built it, and nothing asks whether the golem has room beside
it: in ``i1a``, whose roof left the tops of its walls bare, golems came to
stand on those. So the roof is glass over the walls too, the two side lanes
run over glass, and the farm names the 16 cells that are left
(:attr:`~.circuit.Circuit.summons`), to which it is held as it is made and
again over the world (:func:`~.ecology.golem_floors`).

**The water is the game's, never worked out here.** The platform's 28 flows
are one captured unit, the **sluice**: the platform's floor, its walls one
high and its four sources, laid alone on stone (:meth:`IronFarm.sluice`),
which ``python tools/probe_machines.py --version 26.4.1 --family captures``
lets the game settle. The farm and its twin name that one unit, whatever the
casing. Until the captured table holds it, a farm builds no circuit and says
so.

**Every wake over the farm settles 40 ticks.** A neighbor update makes lava
schedule its fluid tick, 30 ticks on in the overworld, whether or not it
then moves, and a wake that ends with a scheduled tick pending fails.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, classes_of, facts, mechanics
from ...contents import profession_id
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Net, Port
from .ecology import GOLEM_REFUSES
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    AwaitClock,
    Holds,
    Place,
    Plan,
    Present,
    Scenario,
    SetTime,
    Snapshot,
    Spawn,
    Unchanged,
    Wake,
)
from .stock import IRON, IRON_GOLEM, ITEM_ENTITY, VILLAGER, ZOMBIE

__all__ = ["IronFarm"]

#: The rule's name, as its refusals say it.
_RULE = "IronFarm"

#: The circuit's name, its twin's and its sluice's.
_NAME = "iron farm"
_TWIN_NAME = "iron farm, its slot shut"
_SLUICE_NAME = "iron farm, its sluice"

#: The casing role of every casing cell (``casing.ROLES``).
_COURSE = "course"

#: The blocks of the mechanism, never the caller's.
_GLASS = "minecraft:glass"
_GLOWSTONE = "minecraft:glowstone"
_FAN = "minecraft:dead_tube_coral_wall_fan"
_BLUE_ICE = "minecraft:blue_ice"
#: The casing the sluice is laid in, whatever a farm's own: its water is the
#: same over any casing the rule keeps, so one unit serves them all.
_STONE = "minecraft:stone"

#: The lanes, across, and how many cells of flow each holds.
_LANES = (0, 1, 2, 3)
_RUN = 7
#: The lanes laid over glass, on which no golem is summoned.
_GLASS_LANES = (0, 3)
#: The up of the platform's floor, of its water, and of the roof.
_FLOOR = 10
_WATER = 11
_ROOF = 14
#: The two rows of the drop, over the hoppers, out.
_DROP_ROWS = (8, 9)

#: Every wake's settle, game ticks: more than lava's fluid tick, 30 ticks
#: after a neighbor update in the overworld.
_SETTLE = 40
#: The capture's first settle: water moves a cell each 5 ticks and a lane is
#: seven cells of flow, so it is at rest long before.
_CAPTURE_SETTLE = 120

#: The scenarios' windows, game ticks (DESIGN.md 4.1).
_MADE_WITHIN = 2000
_FIRST_WITHIN = 4000
_SECOND_WITHIN = 8000
_DAY3_WITHIN = 60000
_IRON_WITHIN = 2400

#: The path a villager's last sleep is stored at, a game time.
_MEMORY = "last_slept"
_SLEPT = f"Brain.memories.minecraft:{_MEMORY}.value"
#: The tag of a villager with no work, and of one that has just slept: the
#: 0 is made the game time as it is spawned.
_VILLAGER_DATA = ('VillagerData:{profession:"%s",level:1,'
                  'type:"minecraft:plains"}' % profession_id("none"))
_PLAIN = "{%s}" % _VILLAGER_DATA
_RESTED = ('{%s,Brain:{memories:{"minecraft:%s":{value:0L}}}}'
           % (_VILLAGER_DATA, _MEMORY))
#: The tag of the zombie: grown, so its head is at the slot; with no AI, so
#: it never leaves its cell; kept, and picking nothing up.
_STILL = "{NoAI:1b,PersistenceRequired:1b,IsBaby:0b,CanPickUpLoot:0b}"

#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and the platform's sources stand "
    "on the casing: the game turns a water source over such a block into a "
    "bubble column (LiquidBlock.tryScheduleBubbleBlockColumn, "
    "BubbleColumnBlock.updateColumn)")
#: Why a casing that is no whole solid block is refused.
_NOT_WHOLE = (
    "it is no full solid block: the casing holds the farm's water and lava "
    "in, and a golem is summoned only onto a solid block whose top is full "
    "(IronGolem.checkSpawnObstruction), which the platform's two middle "
    "lanes are floored with")
#: Why a casing no golem is summoned on is refused.
_NO_GOLEM = (
    "no golem is summoned onto it (SpawnUtil.Strategy.LEGACY_IRON_GOLEM), "
    "and the platform's two middle lanes, the farm's one floor for them, "
    "are the casing")
#: Why a casing lava lights is refused.
_BURNS = (
    "lava lights it (ignitedByLava), and eight lava sources stand against "
    "the casing")
#: Why blue ice is refused.
_BRITTLE = (
    "the platform's water runs beside its walls, and beside blue ice the "
    "game turns water to brittle ice (LiquidBlock.shouldSpreadLiquid, "
    "26.4.1), which would close the lanes")
#: Why a casing a footstep lights is refused.
_LIGHTS_UP = (
    "whatever steps on it lights it (RedStoneOreBlock.stepOn), and the "
    "villagers walk on the casing and the golems are summoned onto it, so "
    "the farm at work would no longer stand as it was laid")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the farm keeps it: refused as a Mix or a Material, then
    held to the role ``course`` (:func:`.casing.keep`), which every casing
    cell plays and which no block that falls does, then to the farm's own
    rows, each in its own words: no block of either bubble column tag, a
    full solid block, one a golem is summoned on, one lava does not light,
    not blue ice, and no redstone ore, which a footstep lights."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _COURSE, rule=_RULE,
                stands="its water runs over and its lava stands against",
                probe=(1, _FLOOR, 0))
    written = _written(casing)
    found = facts(written.name, written.properties)
    why = None
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        why = _RAISES_A_COLUMN
    elif found.collision != FULL_FACES or not found.solid:
        why = _NOT_WHOLE
    elif written.name in GOLEM_REFUSES:
        why = _NO_GOLEM
    elif mechanics(written.name, written.properties).ignited_by_lava:
        why = _BURNS
    elif written.name == _BLUE_ICE:
        why = _BRITTLE
    elif "RedStoneOreBlock" in classes_of(written.name):
        why = _LIGHTS_UP
    if why is not None:
        raise NBTError(f"{_RULE} refuses casing={written}: {why}")
    return kept


def _box(low, high) -> frozenset:
    """Every cell between two corners, both included."""
    return frozenset((x, y, z) for x in range(low[0], high[0] + 1)
                     for y in range(low[1], high[1] + 1)
                     for z in range(low[2], high[2] + 1))


def _beside(cell) -> tuple:
    """The six cells beside ``cell``."""
    x, y, z = cell
    return ((x - 1, y, z), (x + 1, y, z), (x, y - 1, z), (x, y + 1, z),
            (x, y, z - 1), (x, y, z + 1))


def _sources() -> tuple:
    """The four sources, one a lane, at its north end."""
    return tuple((x, _WATER, 0) for x in _LANES)


def _flows() -> tuple:
    """The 28 cells the sources' water runs into, seven down each lane."""
    return tuple((x, _WATER, z) for z in range(1, _RUN + 1) for x in _LANES)


def _side_floor() -> frozenset:
    """The platform's floor under the two side lanes, which is glass."""
    return frozenset((x, _FLOOR, z) for x in _GLASS_LANES
                     for z in range(_RUN + 1))


@lru_cache(maxsize=None)
def _unit() -> str:
    """The captured unit every flow names: the layout digest of the sluice
    on stone (:meth:`IronFarm.sluice`), built from nothing captured."""
    return _sluice().layout_digest()


@lru_cache(maxsize=None)
def _sluice() -> Circuit:
    """The platform as a player lays it, every flow's cell left air, a
    ``flow`` of its volume: what the family ``captures`` settles."""
    casing = _kept_casing(_STONE)
    floor = _box((0, _FLOOR, 0), (3, _FLOOR, _RUN))
    walls = (_box((-1, _WATER, 0), (-1, _WATER, _RUN))
             | _box((4, _WATER, 0), (4, _WATER, _RUN))
             | _box((0, _WATER, -1), (3, _WATER, -1)))
    sides = _side_floor()
    parts = [Part.block(cell, _GLASS) if cell in sides
             else Part.block(cell, casing, casing=_COURSE)
             for cell in sorted(floor | walls)]
    parts += [Part.water(cell) for cell in _sources()]
    volume = dict.fromkeys(_flows(), "flow")
    # The lip of the drop, and the cells under it: the way down that draws
    # each lane's water south (FlowingFluid.getSlopeDistance).
    for x in _LANES:
        volume[(x, _WATER, _RUN + 1)] = "clear"
        volume[(x, _FLOOR, _RUN + 1)] = "clear"
    return Circuit(parts, name=_SLUICE_NAME, volume=volume)


def _fans() -> dict:
    """The eight fans that hold the lava up, each on the wall behind it,
    ``{cell: the side it faces}``."""
    found = {}
    for z in _DROP_ROWS:
        found[(0, 2, z)] = "east"
        found[(3, 2, z)] = "west"
        for x in (1, 2):
            found[(x, 2, z)] = "south" if z == 8 else "north"
    return found


def _made(casing: BlockState, shut: bool, name: str) -> Circuit:
    """The layout of :class:`IronFarm`'s table on ``casing``, the slot's
    first cell casing too where ``shut``."""
    c = IronFarm
    fans, lava = _fans(), frozenset(c.LAVA)
    beds = {cell for bed in c.BEDS for cell in bed}
    water = frozenset(_sources() + _flows())
    chamber = _box((0, _WATER, 0), (3, 13, _RUN))
    kill = _box((0, 1, 8), (3, 1, 9))
    drop = _box((0, 4, 8), (3, 13, 9))
    slot = frozenset(c.SLOT)
    zombie, room = frozenset(c.ZOMBIE_CELLS), frozenset(c.ROOM)
    # Every cell the shell closes, and what of the farm stands in it.
    held = (chamber | kill | drop | slot | zombie | room | set(fans) | lava
            | set(c.HOPPERS))
    shell = {near for cell in held for near in _beside(cell)}
    shell -= held | {c.CHEST}
    if shut:
        shell.add(c.SLOT[0])
        slot -= {c.SLOT[0]}
    # The roof lies over the walls as well: no golem is summoned on glass,
    # and one stood on every bare wall top of the design's first run.
    glass = (_box((-1, _ROOF, -1), (4, _ROOF, 10)) | {c.CHEST_LID}
             | _side_floor())
    parts = []
    for cell in sorted(shell | glass):
        if cell in c.LAMPS:
            parts.append(Part.block(cell, _GLOWSTONE))
        elif cell in glass:
            parts.append(Part.block(cell, _GLASS))
        else:
            parts.append(Part.block(cell, casing, casing=_COURSE))
    parts += [Part.hopper(cell, into=into)
              for cell, into in c.HOPPERS.items()]
    parts.append(Part.chest(c.CHEST, front="west"))
    parts += [Part.block(cell, f"{_FAN}[facing={side},waterlogged=false]")
              for cell, side in fans.items()]
    parts += [Part.lava(cell) for cell in c.LAVA]
    for foot, head in c.BEDS:
        parts.append(Part.bed(foot, head="north", half="foot"))
        parts.append(Part.bed(head, head="north", half="head"))
    parts += [Part.water(cell) for cell in _sources()]
    parts += [Part.stream(cell, unit=_unit(), cell=cell)
              for cell in _flows()]
    clear = (chamber - water) | kill | drop | slot | zombie | (room - beds)
    pens = dict.fromkeys(c.ROOM, VILLAGER)
    pens.update(dict.fromkeys(c.ZOMBIE_CELLS, ZOMBIE))
    return Circuit(
        parts, name=name,
        ports=[Port("iron", c.CHEST, "west", HAND, stand=c.CHEST_STAND)],
        nets=[Net("iron", tuple(c.HOPPERS), (c.CHEST,), kind="items")],
        volume=dict.fromkeys(sorted(clear), "clear"),
        pens=pens, catches=chamber | kill | drop, quarry=(IRON_GOLEM,),
        summons=c.SUMMONS)


class IronFarm:
    """Three villagers in a closed room of three beds, a zombie behind a
    slot one cell high that frightens them, a platform of water over the
    room for the golems they summon, and a drop past lava into hoppers and a
    chest: the catalog's "iron farm". Fixed size, no tiling.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``course``. The
    glass, the lamps, the beds, the fans, the water, the lava, the hoppers
    and the chest are the mechanism's, never the caller's.

    **The mechanism.** A villager that sees the zombie panics, and at each
    100th game tick of its panic asks for a golem
    (``VillagerPanicTrigger``); three of them that have slept within the
    last 24,000 ticks, none having had a golem of late, are given one
    (``Villager.spawnGolemIfNeeded``): ten columns within 8 blocks are
    tried, and only the platform's two middle lanes, 16 of 289, can take it.
    The water carries it south off the platform, it falls onto the hoppers
    and stands there with the lava, held up on dead coral fans no golem
    collides with, about its body, and what it drops, 3 to 5 iron ingots and
    0 to 2 poppies (``loot_table/entities/iron_golem.json``), goes through
    the hoppers into the chest.

    **Nobody is held in sight.** A villager within 6 blocks of the zombie it
    sees never stops panicking, and one that never stops never sleeps
    (``VillagerCalmDown``; the design's run ``pen``), so the villagers walk
    their room, out of the slot's line as much as in it, and sleep each
    night. That is what makes the iron go on, and what makes it chance.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``, with ``up=-1`` the floor course, which a machine may write:

    ==========================================  ===========================
    cells                                       part
    ==========================================  ===========================
    ``(0..3, 0, 8)``; ``(3..0, 0, 9)``          hoppers, one line: east,
                                                east, east, south; west
    ``(-1, 0, 9)``; ``(-1, 1, 9)``              the chest, its front west;
                                                glass over it
    ``(0..3, 1, 8..9)``                         where a golem stands, kept
                                                clear
    ``(0..3, 2, 8..9)``                         dead tube coral wall fans,
                                                each on the wall behind it
    ``(0..3, 3, 8..9)``                         lava (``Part.lava``)
    ``(0..3, 4..13, 8..9)``                     the drop, kept clear
    ``(1, 8..9, 0)``                            the zombie's cell
    ``(1, 9, 1..2)``                            the slot
    ``(0..3, 8..9, 3..6)``                      the villagers' room
    ``(0, 8, 4)``, ``(0, 8, 6)``,               the beds' feet, their heads
    ``(3, 8, 4)``                               one north (``Part.bed``)
    ``(-1, 9, 3)``, ``(-1, 9, 5)``,             glowstone, the room's lamps
    ``(4, 9, 3)``, ``(4, 9, 5)``
    ``(0..3, 10, 0..7)``                        the platform's floor: casing
                                                under lanes 1 and 2, glass
                                                under 0 and 3
    ``(0..3, 11, 0)``; ``(0..3, 11, 1..7)``     sources; flows south
                                                (``Part.stream``)
    ``(0..3, 11..13, 0..7)``                    the chamber, kept clear over
                                                its water
    ``(-1..4, 14, -1..10)``                     glass, the roof, over the
                                                walls too
    every other cell beside one above, but      casing
    the chest's
    ==========================================  ===========================

    435 blocks, 28 of them flows and 6 the halves of beds, in a box ``(-1,
    -1, -1)`` to ``(4, 14, 10)``. No redstone.

    **Pens**: the room's 32 cells for villagers, the zombie's two for a
    zombie. The layout holds neither: the owner brings them (:meth:`stock`).
    **Summons**: the 16 cells ``(1..2, 11, 0..7)``, exactly the floors the
    game's rule finds over the farm alone, and ``("golems", cell)`` needed
    at each of the room's cells, since a bank or a roof of the world's as
    near is a floor too. The two cells over each summons are the chamber's,
    claimed ``clear`` with the glass roof over them, so nothing of the
    world's covers one at the write: the writer refuses what stands there,
    or takes it out where it is told to, and a farm as written has all 16.
    **Catches**: the chamber, the drop and the cells over the hoppers, whose
    ``quarry`` is the iron golem alone; the lava's cells and the fans' are
    none, since a golem's feet pass them in two or three ticks. **Needs**
    besides: ``("box", cell)`` for each lava. **Net** ``iron``, items, from
    the hoppers to the chest. **Port** ``iron``, the chest by hand from the
    floor block ``(-2, -1, 9)``.

    **The twin** (:meth:`twin`) has its slot's first cell casing, so no
    villager sees the zombie: no static check reads a line of sight, and the
    game fails it at ``made``.

    **Proof.** It holds no dust and no piston, so each case runs one copy an
    execution and a verdict covers every site. Another casing is written at
    ``proof="static"``, the summoning the game's to answer.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``course`` (:func:`.casing.unfit`), one that falls among them, or is no
    plain block, a block of either bubble column tag, one that is no full
    solid block, one no golem is summoned on
    (:data:`~.ecology.GOLEM_REFUSES`), one lava lights, and blue ice.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: The hoppers under the drop, one line into the chest, each with the
    #: side it sends to.
    HOPPERS = MappingProxyType({
        (0, 0, 8): "east", (1, 0, 8): "east", (2, 0, 8): "east",
        (3, 0, 8): "south", (3, 0, 9): "west", (2, 0, 9): "west",
        (1, 0, 9): "west", (0, 0, 9): "west"})
    #: The chest, the glass over it, and the floor block a player opens it
    #: from.
    CHEST = (-1, 0, 9)
    CHEST_LID = (-1, 1, 9)
    CHEST_STAND = (-2, -1, 9)
    #: The eight lava sources, over the golem's feet.
    LAVA = tuple((x, 3, z) for z in _DROP_ROWS for x in _LANES)
    #: The zombie's cell, its feet's first, and the slot it is seen through,
    #: the cell beside it first.
    ZOMBIE_CELLS = ((1, 8, 0), (1, 9, 0))
    SLOT = ((1, 9, 1), (1, 9, 2))
    #: The villagers' room, both rows of it.
    ROOM = tuple((x, y, z) for y in (8, 9) for z in range(3, 7)
                 for x in _LANES)
    #: The beds, each ``(foot, head)``, their heads north.
    BEDS = (((0, 8, 4), (0, 8, 3)), ((0, 8, 6), (0, 8, 5)),
            ((3, 8, 4), (3, 8, 3)))
    #: The room's lamps, in its two side walls.
    LAMPS = ((-1, 9, 3), (-1, 9, 5), (4, 9, 3), (4, 9, 5))
    #: The feet cells a golem may be summoned into: lanes 1 and 2.
    SUMMONS = tuple((x, _WATER, z) for x in (1, 2) for z in range(_RUN + 1))
    #: Where :meth:`stock` stands the three villagers.
    KEPT_AT = ((1, 8, 3), (2, 8, 5), (2, 8, 6))
    #: The three cells ``golems`` puts glass in, which the farm never holds:
    #: at head height round the first villager, in the slot's line.
    WATCH = ((0, 9, 3), (2, 9, 3), (1, 9, 4))
    #: The path of a villager's tag its last sleep is kept at, a game time:
    #: what a session gives the villagers it brings, so that they count from
    #: the first load.
    LAST_SLEPT = _SLEPT
    #: The farm's box, unplaced.
    LOW = (-1, -1, -1)
    HIGH = (4, _ROOF, 10)

    __slots__ = ("_casing", "_memo")

    def __init__(self, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("an IronFarm is immutable")

    def __delattr__(self, name):
        raise AttributeError("an IronFarm is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "IronFarm":
        return self

    def __deepcopy__(self, memo) -> "IronFarm":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing,)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, IronFarm):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((IronFarm, self._key()))

    def __repr__(self) -> str:
        return f"<IronFarm casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The farm, unplaced, named ``"iron farm"``: what a session places
        and what the game runs (:meth:`cases`). Its flows are read from the
        captured table, so it is refused, naming the run that settles them,
        until the table holds the sluice's unit."""
        return self._memoized("circuit",
                              lambda: _made(self._casing, False, _NAME))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"iron farm, its slot
        shut"``: the slot's first cell casing, everything else the
        farm's."""
        return self._memoized(
            "twin", lambda: _made(self._casing, True, _TWIN_NAME))

    @classmethod
    def sluice(cls) -> Circuit:
        """The sluice, named ``"iron farm, its sluice"``: the platform's
        floor, its walls one high and its four sources, in the farm's own
        cells, on stone and glass, every flow's cell left air (a ``flow`` of
        its volume), and the lip of the drop and the cells under it kept
        clear. It names nothing captured, so it builds with any table. The
        game settles it in the family ``captures`` (:meth:`captures`). A
        classmethod, since the sluice is the same whatever a farm's
        casing."""
        return _sluice()

    @classmethod
    def capture_scenario(cls) -> Scenario:
        """The scenario the family ``captures`` asks the sluice: a wake that
        settles 120 ticks and changes exactly 28 cells, the flows made; a
        snapshot ``settled``; a second wake of 40; and the snapshot again
        (``rewoken``), since what the game settled is at rest."""
        return _capture()

    @classmethod
    def captures(cls) -> tuple:
        """What the family ``captures`` runs, each ``(case id, sources
        circuit, scenarios, expect)``: ``iron_farm_capture``, the sluice
        (:meth:`sluice`), asked :meth:`capture_scenario` and to pass. A
        classmethod, since no catalog sample builds the instance: the probe
        asks it of the class."""
        return (("iron_farm_capture", cls.sluice(), (_capture(),), "pass"),)

    @classmethod
    def unit(cls) -> str:
        """The captured unit every flow names, the farm's and the twin's:
        the layout digest of :meth:`sluice`."""
        return _unit()

    # -- who lives in it -----------------------------------------------------

    @classmethod
    def stock(cls) -> tuple:
        """Who the owner brings, for a session that brings them, each
        ``(local cell, entity type, SNBT)``: three villagers with no work in
        the room (:attr:`KEPT_AT`) and the zombie in its cell, with no AI,
        since one that walks would leave the slot. The SNBT is the entity's
        tag without its type, what the scenarios' ``Spawn`` steps make each
        from. The villagers have never slept: they count from their first
        night, or at once where a session gives them
        :attr:`LAST_SLEPT`."""
        return (tuple((cell, VILLAGER, _PLAIN) for cell in cls.KEPT_AT)
                + ((cls.ZOMBIE_CELLS[0], ZOMBIE, _STILL),))

    # -- what the game is asked ----------------------------------------------

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(golems,
        nights)``, both judged on their assertions, since when a golem comes
        is chance. Each opens with ``Wake(settle=40)``, which changes
        nothing, and ends with a snapshot of the box and its entities,
        ``end``, which says where any golem stands.

        ``golems``, by day: the zombie, three villagers stored as having
        just slept, and three blocks of glass at head height that hold the
        first in the slot's line (:attr:`WATCH`), which the farm never lays;
        a golem within 2,000 ticks (``made``), 3 iron in the chest within
        4,000 (``first``) and 6 within 8,000 (``second``), and three
        villagers (``kept``) and the zombie (``kept_zombie``) still there.
        It asks the summoning, the water and the kill.

        ``nights``, the farm as it is laid, the clock running from 12000,
        its step 0: the zombie and three villagers that have never slept; a
        snapshot at clock 18000 (``night``), their beds taken; by 24000 all
        three have slept (``slept``); from 48600, when no sleep of the first
        night counts any more and no golem of it is left, a golem within
        60,000 ticks (``day3``), which only a later night's sleep gives, and
        3 iron in the chest within 2,400 of that (``iron``); and all four
        still there. ``day3``'s window is two days and a half long, since
        about one day in forty gives no golem at all."""
        return (_golems(), _nights())

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(golems,)``, which it fails at
        ``made``."""
        return (_golems(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: ``iron_farm``,
        which must pass in every frame; and ``iron_farm_twin``, its twin,
        asked :meth:`twin_scenarios`, which must fail."""
        return (("iron_farm", self.circuit(), self.scenarios(), "pass"),
                ("iron_farm_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the farm asks of whoever keeps it, one sentence a line: who
        lives in it, what it gives and how unevenly, what keeps it going,
        and what is judged."""
        return "\n".join((
            "An iron farm: three villagers who see a zombie through a slot "
            "summon iron golems onto water that carries them into lava, and "
            "what they drop comes out in the chest.",
            "It is laid empty: it wants three villagers in the room of beds "
            "and a zombie with no AI in the cell behind the slot.",
            "The zombie and the lava are real: never open their walls.",
            "It gives iron only while all three have slept within the last "
            "day, so they must sleep each night, and nobody may hold one in "
            "the zombie's sight: a villager that sees it from within six "
            "blocks does not calm down, and does not sleep.",
            "The room and its beds must stay theirs: a fourth bed or a job "
            "site within 48 blocks may draw one away.",
            "How much comes is chance: in development runs of the pod as "
            "laid, by day with its villagers just rested, the first three "
            "ingots came half a minute after them at the median and six and "
            "a half minutes at the slowest, and six ingots in about four "
            "minutes at the median and ten at the slowest.",
            "Through a night mostly nothing comes, and in the development "
            "runs that went through whole days, their villagers sleeping in "
            "the beds, about one day in forty, 3 of 120, gave no golem at "
            "all; the next day gives iron again.",
            "Three beds for three villagers breed nobody.",
            "Claimed beds are a village, so a siege or a raid may come for "
            "it, and nothing here is built against either.",
            "It gives iron in the overworld alone, by whose day the "
            "villagers sleep, and on peaceful the zombie is gone and the "
            "iron with it.",
            "A golem may be summoned onto any solid floor within 8 blocks "
            "of the room and 6 up or down, so keep the ground round it as "
            "it was when it was laid.",
            "No redstone: its water, its lava, its hoppers and the floors a "
            "golem may take are judged here, and the summoning is the "
            "game's to answer, at run.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Leave the villagers to their beds and the zombie to its cell, "
            "and open the chest from the floor west of it: in development "
            "runs the first three ingots came half a minute after three "
            "rested villagers at the median and six and a half minutes at "
            "the slowest, and about one day in forty gave no golem; only "
            "the overworld gives any; what keeps it going is that all three "
            "sleep each night, so bring no fourth bed or job site within 48 "
            "blocks.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The farm stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The farm placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


#: What the end sweep may find arrived in either case.
_LEAVES = (IRON_GOLEM, ITEM_ENTITY, VILLAGER, ZOMBIE)


def _whole(kind: str, snbt: str) -> str:
    """The tag ``snbt`` with its entity type among it, as a ``Spawn``
    takes one."""
    return '{id:"%s",%s' % (kind, snbt[1:])


def _brought(rested: bool) -> tuple:
    """The steps that bring :meth:`IronFarm.stock` in, the zombie first; the
    villagers stored as having slept at that very tick where ``rested``."""
    c = IronFarm
    steps = [Spawn("zombie", c.ZOMBIE_CELLS[0], _whole(ZOMBIE, _STILL))]
    for index, cell in enumerate(c.KEPT_AT):
        steps.append(
            Spawn(f"v{index}", cell, _whole(VILLAGER, _RESTED),
                  rebase={"time": [_SLEPT]}) if rested
            else Spawn(f"v{index}", cell, _whole(VILLAGER, _PLAIN)))
    return tuple(steps)


def _still_there() -> tuple:
    """The last steps of either scenario: the villagers and the zombie
    counted, and the box and all that stands in it kept."""
    c = IronFarm
    return (Present(VILLAGER, c.LOW, c.HIGH, count=len(c.KEPT_AT),
                    name="kept"),
            Present(ZOMBIE, c.LOW, c.HIGH, count=1, name="kept_zombie"),
            Snapshot("end", entities=True))


@lru_cache(maxsize=None)
def _golems() -> Scenario:
    """``golems`` (:meth:`IronFarm.scenarios`), built once."""
    c = IronFarm
    return Scenario("golems", (
        Wake(settle=_SETTLE),
        *_brought(True),
        *(Place(cell, _GLASS) for cell in c.WATCH),
        Present(IRON_GOLEM, c.LOW, c.HIGH, at_least=1, within=_MADE_WITHIN,
                name="made"),
        Holds(c.CHEST, IRON, at_least=3, within=_FIRST_WITHIN, name="first"),
        Holds(c.CHEST, IRON, at_least=6, within=_SECOND_WITHIN,
              name="second"),
        *_still_there()), plan=Plan(leaves=_LEAVES))


@lru_cache(maxsize=None)
def _nights() -> Scenario:
    """``nights`` (:meth:`IronFarm.scenarios`), built once."""
    c = IronFarm
    return Scenario("nights", (
        SetTime(12000), Wake(settle=_SETTLE),
        *_brought(False),
        AwaitClock(18000, 6100), Snapshot("night"),
        AwaitClock(24000, 6100),
        Present(VILLAGER, c.LOW, c.HIGH,
                {"nbt": {_SLEPT: {"at_least": 1}}}, count=len(c.KEPT_AT),
                name="slept"),
        AwaitClock(48600, 24700),
        Present(IRON_GOLEM, c.LOW, c.HIGH, at_least=1, within=_DAY3_WITHIN,
                name="day3"),
        Holds(c.CHEST, IRON, at_least=3, within=_IRON_WITHIN, since="step",
              name="iron"),
        *_still_there()), plan=Plan(environment="turning", leaves=_LEAVES))


@lru_cache(maxsize=None)
def _capture() -> Scenario:
    """The family ``captures``' scenario
    (:meth:`IronFarm.capture_scenario`)."""
    return Scenario("capture", (
        Wake(settle=_CAPTURE_SETTLE, changes=len(_flows())),
        Snapshot("settled"), Wake(settle=_SETTLE),
        Unchanged("settled", name="rewoken")))


def _rebuilt(casing) -> IronFarm:
    """A farm rebuilt through its constructor, which is how one
    unpickles."""
    return IronFarm(casing=casing)
