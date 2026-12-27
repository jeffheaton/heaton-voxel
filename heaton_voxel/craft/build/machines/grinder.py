"""Grinder: a dungeon's spawner whose mobs a sweep of water drops to within
a blow of death, at a slit the owner hits them through.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule SpawnerGrinder``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`SpawnerGrinder`, of the family ``grinders``, which answers
the catalog's request "spawner XP farm".

**Where the design came from.** A water sweep over a dungeon spawner into a
measured drop is a standard mechanism (the Minecraft Wiki's mob-farm pages
name it; no grid was copied from there). This layout is the later track's
group 16 design's (``later/group16/DESIGN.md`` 4.1), drawn from the game's
own ``BaseSpawner``, ``LivingEntity.causeFallDamage``, ``FlowingFluid``,
``HopperBlockEntity`` and ``Player.isWithinEntityInteractionRange`` (javap
26.4.1), and laid as its development runs of 2026-12-24 laid it
(``later/group16/proto/cases/g2.py``, five copies of each case in each of
the eight frames, every one as expected). Ours: the trench that feeds a
hole one cell wide, the slit over the chest, the post halfway up the ladder
and the alcove off it.

**The drop is measured.** Fall damage is the floor of the distance less 3,
and armor points do not count against it. What the trench brings falls
21.31 blocks into the hopper's bowl and keeps 2 of its 20 health; what the
sweep carries straight off its edge falls 22.31 and keeps 1. Two courses
higher nothing lives, which is the twin.

**The spawner is the world's.** The rule neither lays, clears nor claims
its cell: it needs a zombie's or a skeleton's spawner there
(``Circuit.spawners``), and the writer refuses any other by name.

**Its water is the game's.** The sweep's and the trench's 70 flows are one
captured unit, the **sump**: the room's floor, its walls one high and its
ten sources, laid alone on stone (:meth:`SpawnerGrinder.sources`), which
``python tools/probe_machines.py --version 26.4.1 --family captures`` lets
the game settle. The rule and its twin name that one unit whatever the
drop. Until the captured table holds it, a grinder builds no circuit and
says so.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import product
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts
from ...block_registry import properties_of
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Port
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    Holds,
    Hurt,
    Place,
    Plan,
    Present,
    Scenario,
    Snapshot,
    Spawn,
    Stand,
    Unchanged,
    UseItem,
    Wait,
    Wake,
)
from .stock import (
    ARROW,
    BONE,
    EXPERIENCE_ORB,
    HEN,
    ITEM_ENTITY,
    ROTTEN_FLESH,
    SKELETON,
    SKELETON_SPAWN_EGG,
    ZOMBIE,
    ZOMBIE_SPAWN_EGG,
    ZOMBIE_VILLAGER,
)

__all__ = ["SpawnerGrinder"]

#: The rule's name, as its refusals say it.
_RULE = "SpawnerGrinder"

#: The circuit's name, its twin's and its sump's.
_NAME = "spawner grinder"
_TWIN_NAME = "spawner grinder, its drop two blocks deeper"
_SUMP_NAME = "spawner grinder, its sump"

#: The casing role of every casing cell (``casing.ROLES``).
_COURSE = "course"

#: The blocks of the mechanism, never the caller's.
_GLOWSTONE = "minecraft:glowstone"
_LADDER = "minecraft:ladder[facing=west,waterlogged=false]"
_SLAB = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
_SPAWNER_BLOCK = "minecraft:spawner"
_BLUE_ICE = "minecraft:blue_ice"
_BRITTLE_ICE = "minecraft:brittle_ice"
#: The casing the sump is laid in, whatever a grinder's own: its water is
#: the same over any casing the rule keeps, so one unit serves them all.
_STONE = "minecraft:stone"

#: Block light no state passes: ``block_facts``' dampening of a whole
#: opaque block.
_OPAQUE = 15

#: The up of the trench's water, which is how far the hole is over the
#: hopper: the rule's, and the twin's, where nothing lives.
_DROP = 22
_TWIN_DROP = 24

#: How far across from itself a spawner puts a mob, and how far up and
#: down (``BaseSpawner.serverTick``: its ``SpawnRange``, 4 unless stored
#: otherwise, and one).
_SPAWN_ACROSS = 4
_SPAWN_UP = 1

#: The capture's first settle, game ticks: water moves a cell each 5, and
#: the sweep and the trench are eight cells long, so it is at rest long
#: before; the design's runs settled the same water in it.
_CAPTURE_SETTLE = 120
#: How many flows the sources make: seven down each of the sweep's nine
#: columns, and seven along the trench.
_FLOWS = 70

#: Every other wake's settle, game ticks: the flows' own ticks, 5 after a
#: neighbor update, are over.
_SETTLE = 40

#: The scenarios' waits and windows, game ticks (DESIGN.md 4.1).
_LAND_WITHIN = 600
_FALLING = 20
_DYING = 30
_FILL_WITHIN = 12000
_ORBS_AFTER = 5
_LOOT_AFTER = 395
_KEPT = 2000

#: What the player's blow does in a scenario: more than a mob that fell
#: has left.
_BLOW = 4

#: How many mobs ``grinds_zombie`` and ``grinds_skeleton`` wait for.
_FILLED = 12

#: What ``kept`` drops: babies, and babies riding chickens.
_BABIES = 12
_JOCKEYS = 4

#: The mob category every count of the window asks.
_MONSTER = "category:monster"

#: What the game gave, game ticks from the last spawn to the tenth mob in
#: the window, in every copy of every frame of the design's runs, over the
#: flows laid by hand as over the sources: development runs, which the
#: family's run repeats.
_MEASURED = {"falls": {"landed": 260}}

#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and the sweep's sources and the "
    "trench's stand on the casing: the game turns a water source over such a "
    "block into a bubble column "
    "(LiquidBlock.tryScheduleBubbleBlockColumn, "
    "BubbleColumnBlock.updateColumn)")
#: Why a casing whose collision does not close every face is refused.
_NOT_WHOLE = (
    "its collision shape does not close every face, and the water runs over "
    "it and beside it: water passes a face that is not closed "
    "(FlowingFluid.canPassThroughWall)")
#: Why a casing with a ``waterlogged`` property is refused.
_TAKES_WATER = (
    "it has a waterlogged property, so water can stand in it: the casing "
    "keeps the grinder's water in, and no cell of it holds any")
#: Why blue ice is refused.
_BRITTLE = (
    "the sweep and the trench run beside their walls, and beside blue ice "
    "the game turns water to brittle ice (LiquidBlock.shouldSpreadLiquid, "
    "26.4.1), which would close them")
#: Why brittle ice is refused.
_CRACKS = (
    "brittle ice cracks under a player or a mob that stands on it and breaks "
    "to air (BrittleIceBlock.stepOn), and what the spawner makes stands on "
    "the sweep's floor")
#: Why a casing that gives light is refused.
_GIVES_LIGHT = (
    "it gives light, and a zombie and a skeleton come from their spawner "
    "only in the dark (Monster.checkMonsterSpawnRules)")
#: Why a casing that gives light in another of its states is refused.
_LIGHTS_UP = (
    "it gives light in another of its states, {state}, and a zombie and a "
    "skeleton come from their spawner only in the dark "
    "(Monster.checkMonsterSpawnRules): redstone ore lights under whatever "
    "steps on it (RedStoneOreBlock.stepOn), and every mob the spawner makes "
    "comes down on the casing")
#: Why a casing that lets light through is refused.
_PASSES_LIGHT = (
    "it lets light through, and a zombie and a skeleton come from their "
    "spawner only in the dark (Monster.checkMonsterSpawnRules)")


def _lit_state(name: str) -> BlockState | None:
    """The first state of the block ``name`` that gives light, ``None``
    where none does. :class:`~.mobtower.MobTower` holds its own casing to it
    too and imports it by this name."""
    takes = properties_of(name) or {}
    for values in product(*takes.values()):
        state = BlockState(name, dict(zip(takes, values)))
        if facts(state.name, state.properties).emission:
            return state
    return None


def _kept_casing(casing) -> BlockState:
    """``casing`` as the grinder keeps it: refused as a Mix or a Material,
    then held to the role ``course`` (:func:`.casing.keep`), which every
    casing cell plays, then to the grinder's own rows, each in its own
    words: no block of either bubble column tag, a collision that closes
    every face, no ``waterlogged`` property, not blue ice, not brittle ice,
    and one that gives light in none of its states and lets none
    through."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _COURSE, rule=_RULE,
                stands="its water runs over", probe=SpawnerGrinder.FLOOR)
    written = _written(casing)
    found = facts(written.name, written.properties)
    why = None
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        why = _RAISES_A_COLUMN
    elif found.collision != FULL_FACES:
        why = _NOT_WHOLE
    elif "waterlogged" in (properties_of(written.name) or {}):
        why = _TAKES_WATER
    elif written.name == _BLUE_ICE:
        why = _BRITTLE
    elif written.name == _BRITTLE_ICE:
        why = _CRACKS
    elif found.emission:
        why = _GIVES_LIGHT
    elif found.dampening < _OPAQUE:
        why = _PASSES_LIGHT
    elif (lit := _lit_state(written.name)) is not None:
        why = _LIGHTS_UP.format(state=lit)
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


def _raised(cell, drop: int) -> tuple:
    """A cell of the rule's room, sweep or trench at a drop of ``drop``."""
    return (cell[0], cell[1] + drop - _DROP, cell[2])


def _sources() -> tuple:
    """The ten sources, at the rule's own drop: the sweep's nine along its
    north edge, then the trench's one."""
    return tuple((x, _DROP + 1, 0) for x in range(9)) + ((0, _DROP, 8),)


def _flows() -> tuple:
    """The seventy cells the sources' water runs into, at the rule's own
    drop: the sweep's, then the trench's."""
    return (tuple((x, _DROP + 1, z) for z in range(1, 8) for x in range(9))
            + tuple((x, _DROP, 8) for x in range(1, 8)))


def _room(drop: int) -> frozenset:
    """The spawner's room at a drop of ``drop``, water and all: five high
    over the sweep's floor, and over the trench."""
    return (_box((0, drop + 1, 0), (8, drop + 5, 7))
            | _box((0, drop, 8), (8, drop + 5, 8)))


def _spawner(drop: int) -> tuple:
    """The spawner's cell at a drop of ``drop``."""
    return _raised(SpawnerGrinder.SPAWNER, drop)


@lru_cache(maxsize=None)
def _unit() -> str:
    """The captured unit every flow names: the layout digest of the sump on
    stone (:meth:`SpawnerGrinder.sources`), built from nothing
    captured."""
    return _sump().layout_digest()


@lru_cache(maxsize=None)
def _sump() -> Circuit:
    """The sump as a player lays it, every flow's cell left air, a ``flow``
    of its volume: what the family ``captures`` settles."""
    drop = _DROP
    laid = (_box((0, drop, 0), (8, drop, 7))            # the sweep's floor
            | _box((0, drop - 1, 8), (7, drop - 1, 8))  # the trench's
            | _box((-1, drop + 1, 0), (-1, drop + 1, 7))
            | _box((9, drop + 1, 0), (9, drop + 1, 7))
            | _box((0, drop + 1, -1), (8, drop + 1, -1))
            | _box((0, drop, 9), (8, drop, 9))
            | {(-1, drop, 8), (9, drop, 8)})
    casing = _kept_casing(_STONE)
    parts = [Part.block(cell, casing, casing=_COURSE)
             for cell in sorted(laid)]
    parts += [Part.water(cell) for cell in _sources()]
    volume = dict.fromkeys(_flows(), "flow")
    # The hole's mouth and the cell under it: air there is what draws the
    # trench's water east (FlowingFluid.getSlopeDistance).
    volume[(8, drop, 8)] = volume[(8, drop - 1, 8)] = "clear"
    return Circuit(parts, name=_SUMP_NAME, volume=volume)


def _refuse_exposed(circuit: Circuit, spawner) -> None:
    """Refuse a grinder whose spawner may put a mob's feet anywhere but in
    the room over its water: every cell of the spawner's reach, 9 by 3 by
    9, but its own must be one ``circuit`` keeps clear, and the first cell
    under it that the circuit lays must be water -- or, in the one column
    over the hole, the hopper at the foot of the drop."""
    x, y, z = spawner
    reach = _box((x - _SPAWN_ACROSS, y - _SPAWN_UP, z - _SPAWN_ACROSS),
                 (x + _SPAWN_ACROSS, y + _SPAWN_UP, z + _SPAWN_ACROSS))
    water = {part.at for part in circuit.parts
             if part.kind in ("water", "stream")}
    for cell in sorted(reach - {spawner}):
        if circuit.volume.get(cell) != "clear":
            raise NBTError(f"{_RULE}: the spawner at {spawner} may put a mob "
                           f"at {cell}, which is no cell of its room kept "
                           f"clear")
        under = (cell[0], cell[1] - 1, cell[2])
        while under not in circuit.blocks and (under in circuit.volume
                                               or under == spawner):
            under = (under[0], under[1] - 1, under[2])
        if under not in water and under != SpawnerGrinder.HOPPER:
            raise NBTError(f"{_RULE}: the spawner at {spawner} may put a mob "
                           f"at {cell}, and it would fall to {under}, which "
                           f"is no water of the sweep or the trench")


def _made(casing: BlockState, drop: int, name: str) -> Circuit:
    """The layout of :class:`SpawnerGrinder`'s table on ``casing``, its
    trench ``drop`` blocks over the hopper."""
    c = SpawnerGrinder
    room, spawner = _room(drop), _spawner(drop)
    shaft = _box((8, 1, 8), (8, drop - 1, 8))
    ladder = frozenset(c.LADDER)
    owner = frozenset(c.CHAMBER + c.LANDING)
    # Every cell the casing closes, the alcove's among them: what stands
    # there is the owner's, and its walls are the rule's.
    held = room | shaft | owner | ladder | set(c.ALCOVE) | {c.HOPPER}
    apart = held | {c.CHEST, c.SLIT, c.EXIT}
    walls = {near for cell in held for near in _beside(cell)} - apart
    parts = [Part.block(cell, _GLOWSTONE) if cell in c.LAMPS
             else Part.block(cell, casing, casing=_COURSE)
             for cell in sorted(walls)]
    parts += [Part.hopper(c.HOPPER, into="south"),
              Part.chest(c.CHEST, front="south"),
              Part.block(c.SLIT, _SLAB)]
    parts += [Part.block(cell, _LADDER) for cell in c.LADDER]
    parts += [Part.water(_raised(cell, drop)) for cell in _sources()]
    parts += [Part.stream(_raised(cell, drop), unit=_unit(), cell=cell)
              for cell in _flows()]
    wet = {_raised(cell, drop) for cell in _sources() + _flows()}
    clear = (room - wet - {spawner}) | shaft | owner
    made = Circuit(
        parts, name=name,
        ports=[Port("loot", c.CHEST, "south", HAND, stand=c.CHEST_STAND)],
        volume=dict.fromkeys(sorted(clear), "clear"),
        spawners={spawner: c.KINDS},
        catches=(room - {spawner}) | shaft | {c.HOPPER})
    _refuse_exposed(made, spawner)
    return made


def _climb_faults(space, landing, chamber, box) -> list:
    """The reasons a walk over ``space``, a
    :class:`~heaton_voxel.craft.survey.StepSpace`, does not climb as
    :meth:`SpawnerGrinder.passage` states, ``[]`` where it does: one walk by
    :func:`~heaton_voxel.craft.survey.reachable` with no jump from
    ``landing``, the world cell of the landing's floor, in ``box``, ``(low,
    high)``, world corners.

    1. every cell of ``chamber``, the window chamber's floor, must be
       reached, else ``"nobody climbs down from <landing> to the window
       chamber's floor at <cell>"``, one a cell; where nobody can stand on
       ``landing`` that is the one fault;
    2. no cell reached may be stranded, else ``"whoever climbs down reaches
       <cell> and has no way back to the landing"``, the first in order.

    A module function, so a test hands it a space over any overlay."""
    from ...survey import reachable

    if space.stand_top(*landing) is None:
        return [f"nobody can stand on the landing's floor at {landing}"]
    low, high = box
    walked = reachable(space, landing, low, high, allow_jump=False)
    faults = [f"nobody climbs down from {landing} to the window chamber's "
              f"floor at {cell}" for cell in chamber
              if cell not in walked.reached]
    if walked.stranded:
        faults.append(f"whoever climbs down reaches {min(walked.stranded)} "
                      f"and has no way back to the landing")
    return faults


class SpawnerGrinder:
    """Water over a dungeon spawner's room that sweeps what spawns into a
    hole one cell wide, a drop that leaves each mob 1 or 2 health, and a
    slit at its foot the owner hits them through, over a chest: the
    catalog's "spawner XP farm". Fixed size, no tiling.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``course``.
    The water, the hopper, the chest, the slab, the ladder and the lamps
    are the mechanism's, never the caller's.

    **The mechanism.** The spawner tries with a player within 16 blocks of
    it and puts a zombie or a skeleton within 4 across and 1 up or down
    (``BaseSpawner``), always over the sweep. The sweep carries it south
    into the trench, or straight off the sweep's last column into the hole;
    the trench carries it east to the hole. The trench's last flow, level
    7, ends there, so no water falls and nobody's fall is broken. It lands
    on the hopper with 1 or 2 health, behind a top slab whose half-block
    gap lets the owner's blows through and lets nothing out, a baby or a
    chicken included. The slab conducts nothing, so the chest under it
    opens (``ChestBlock.isChestBlockedAt``). What a dead mob drops goes
    through the hopper into the chest, and its experience out by the slit.

    **The post and the window are two places.** The window is 24 blocks
    under the spawner, too far for it to work, so the owner waits on the
    landing halfway up the ladder, 14.9 from the spawner's center and 12
    over the window, where the spawner works and nothing despawns, and
    climbs down to hit.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``, with ``up=-1`` the floor course, which a machine may write:

    ===========================================  ==========================
    cells                                        part
    ===========================================  ==========================
    ``(4, 25, 4)``                               the spawner's cell, a need
    ``(0..8, 23..27, 0..7)``,                    the room, kept clear over
    ``(0..8, 22..27, 8)``                        its water
    ``(0..8, 23, 0)``; ``(0..8, 23, 1..7)``      the sweep: sources; flows
                                                 south (``Part.stream``)
    ``(0, 22, 8)``; ``(1..7, 22, 8)``            the trench: a source;
                                                 flows east
    ``(8, 1..22, 8)``                            the hole and the drop,
                                                 kept clear
    ``(8, 0, 8)``; ``(8, 0, 9)``                 a hopper into south; the
                                                 chest, its front south
    ``(8, 1, 9)``                                the slit, a top smooth
                                                 stone slab
    ``(8, 0..1, 10..12)``                        the window chamber, kept
                                                 clear
    ``(7..8, 13..14, 10..11)``                   the landing, kept clear
    ``(6, 13..14, 10..11)``                      the alcove beside it, not
                                                 claimed, its walls laid
    ``(9, 0..14, 11)``                           a ladder on the east wall,
                                                 facing west
    ``(9, 15, 11)``                              the way out over it, not
                                                 claimed and never laid
    ``(8, 2, 11)``, ``(7, 15, 11)``              glowstone, the lamps
    every other cell beside one above, but       casing
    beside ``(9, 15, 11)``, the chest's and
    the slit's
    ===========================================  ==========================

    561 blocks, 531 of them casing, and 70 flows, in a box ``(-1, -1, -1)``
    to ``(10, 28, 13)``. :attr:`ALCOVE` and :attr:`EXIT` are the owner's: in
    neither the circuit's blocks nor its volume, so what stands there is
    never written, cleared or read.

    **Needs.** ``("spawner", (4, 25, 4))``: a zombie's or a skeleton's
    (:attr:`KINDS`). **Catches**, where its own work brings monsters: the
    room, its water, the drop and the hopper's cell. **Ports.** ``loot``,
    the chest by hand from the floor block ``(8, -1, 10)``. No net and no
    stroke. **Checked as made**: every cell the spawner may put a mob's
    feet in, 9 by 3 by 9 round it, is one of the room kept clear, over the
    water but for the one column over the hole, where a mob falls 23 or
    more and dies of it.

    **Light.** The room and the trench are dark, and the drop from ``up``
    12. The foot of the drop is not: the chamber's lamp shines in by the
    slit, 11 at ``up`` 1 and 1 at ``up`` 11.

    **The twin** (:meth:`twin`) is the same water two courses higher, a
    drop of 24: nothing that falls lives, so nothing is ever counted in the
    window. No static check refuses it; it fails ``falls`` at ``landed``.

    **Proof.** It holds no dust and no piston, so each case runs ten copies
    a frame and a verdict covers every site. Another casing is written at
    ``proof="static"``, the ride and the drop the game's to answer.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``course`` (:func:`.casing.unfit`) or is no plain block, a block of
    either bubble column tag, one whose collision does not close every
    face, one with a ``waterlogged`` property, blue ice, brittle ice, and
    one that gives light in any of its states, as redstone ore does once
    stepped on, or lets any through.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: How far the hole is over the hopper, and the twin's.
    DROP = _DROP
    TWIN_DROP = _TWIN_DROP
    #: The spawner's cell, which the rule needs and never lays, and the
    #: kinds it may be of.
    SPAWNER = (4, 25, 4)
    KINDS = (ZOMBIE, SKELETON)
    #: The block of the sweep's floor under the spawner, a casing cell.
    FLOOR = (4, 22, 4)
    #: The foot of the drop: the hopper, in whose bowl the mobs stand, the
    #: chest it fills, and the slab whose gap is the slit.
    HOPPER = (8, 0, 8)
    CHEST = (8, 0, 9)
    SLIT = (8, 1, 9)
    #: The box the mobs waiting at the slit are counted in, two corners.
    WINDOW = ((8, 0, 8), (8, 2, 8))
    #: The window chamber, and the floor blocks the owner stands on in it,
    #: the nearest to the slit first. A survival player hits within 3
    #: blocks of the eye: from the first everything in the window, from the
    #: second what stands near, from the third nothing.
    CHAMBER = tuple((8, up, out) for up in (0, 1) for out in (10, 11, 12))
    CHAMBER_FLOOR = ((8, -1, 10), (8, -1, 11), (8, -1, 12))
    #: Where to stand to hit and to open the chest: against the slit.
    CHEST_STAND = (8, -1, 10)
    #: The landing, and the floor block a wait at the post stands on.
    LANDING = tuple((across, up, out) for across in (7, 8)
                    for up in (13, 14) for out in (10, 11))
    LANDING_FLOOR = (8, 12, 11)
    #: The alcove off the landing, walled by the rule and otherwise the
    #: owner's: in neither its blocks nor its volume.
    ALCOVE = tuple((6, up, out) for up in (13, 14) for out in (10, 11))
    #: The ladder, bottom up, and the cell over it: the way out, the
    #: owner's as the alcove is.
    LADDER = tuple((9, up, 11) for up in range(15))
    EXIT = (9, 15, 11)
    #: The lamps, in the chamber's ceiling and the landing's.
    LAMPS = ((8, 2, 11), (7, 15, 11))
    #: The grinder's box, unplaced.
    LOW = (-1, -1, -1)
    HIGH = (10, 28, 13)

    __slots__ = ("_casing", "_memo")

    def __init__(self, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a SpawnerGrinder is immutable")

    def __delattr__(self, name):
        raise AttributeError("a SpawnerGrinder is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "SpawnerGrinder":
        return self

    def __deepcopy__(self, memo) -> "SpawnerGrinder":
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
        if not isinstance(other, SpawnerGrinder):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((SpawnerGrinder, self._key()))

    def __repr__(self) -> str:
        return f"<SpawnerGrinder casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The grinder, unplaced, named ``"spawner grinder"``: what a
        session places and what the game runs (:meth:`cases`). Its flows
        are read from the captured table, so it is refused, naming the run
        that settles them, until the table holds the sump's unit."""
        return self._memoized("circuit",
                              lambda: _made(self._casing, _DROP, _NAME))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"spawner grinder, its
        drop two blocks deeper"``: the rule's water, its captured unit and
        its room at a drop of :attr:`TWIN_DROP`, and the spawner it needs
        two higher."""
        return self._memoized(
            "twin", lambda: _made(self._casing, _TWIN_DROP, _TWIN_NAME))

    @classmethod
    def sources(cls) -> Circuit:
        """The sump, named ``"spawner grinder, its sump"``: the sweep's and
        the trench's floors, their walls one high and their ten sources, in
        the rule's own cells, on stone, every flow's cell left air (a
        ``flow`` of its volume), and the hole's mouth and the cell under it
        kept clear. It names nothing captured, so it builds with any table.
        The game settles it in the family ``captures`` (:meth:`captures`).
        A classmethod, since the sump is the same whatever a grinder's
        casing or drop."""
        return _sump()

    @classmethod
    def capture_scenario(cls) -> Scenario:
        """The scenario the family ``captures`` asks the sump: a wake that
        settles 120 ticks and changes exactly 70 cells, the flows made; a
        snapshot ``settled``; a second wake of 40; and the snapshot again
        (``rewoken``), since what the game settled is at rest."""
        return _capture()

    @classmethod
    def captures(cls) -> tuple:
        """What the family ``captures`` runs, each ``(case id, sources
        circuit, scenarios, expect)``: ``spawner_grinder_capture``, the
        sump (:meth:`sources`), asked :meth:`capture_scenario` and to pass.
        A classmethod, since no catalog sample builds the instance: the
        probe asks it of the class."""
        return (("spawner_grinder_capture", cls.sources(), (_capture(),),
                 "pass"),)

    @classmethod
    def unit(cls) -> str:
        """The captured unit every flow names, the rule's and the twin's:
        the layout digest of :meth:`sources`."""
        return _unit()

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{scenario: {measure: ticks}}``: ``falls``'
        ``landed`` 260, from the last spawn to the tenth mob in the window,
        in every copy of every frame of the design's development runs.
        Measured, never argued; the family's run repeats it. How long
        ``grinds_zombie`` and ``grinds_skeleton`` take to fill the window
        is chance, 723 to 2,914 ticks over the 160 copies of the family's
        run, and no measure."""
        return MappingProxyType({
            name: MappingProxyType(dict(found))
            for name, found in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: :meth:`arithmetic`'s."""
        return {name: dict(found) for name, found in _MEASURED.items()}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(falls,
        grinds_zombie, grinds_skeleton, kept)``, each standing its player
        before ``Snapshot("rest")``, ``Wake(settle=40)`` and
        ``Unchanged("rest", name="at_rest")``. No stage: it holds no dust,
        so each runs ten copies a frame.

        ``falls``, a player in the chamber: ten zombies and skeletons by
        turns, spawned with no goals over the sweep's edges and corners and
        in the trench; ten in the window within 600 (``landed``); 20 on,
        since the last is counted while it still falls, each hurt by 4; 30
        on, no monster in the box (``alive``) and an orb of experience at
        least (``orbs``). ``grinds_zombie`` and ``grinds_skeleton``, a
        player at the post: a spawner placed and set by an egg; 12 or more
        in the window within 12,000 (``filled``); 20 on, each hurt by 4; an
        orb at least; and 400 on, rotten flesh or a bone in the chest
        (``loot``), which twelve mobs leave empty one time in 500,000.
        ``kept``, a player in the chamber: 12 baby zombies and 4 more on
        chickens let down the drop with their goals; 2,000 on, all 16 in
        the window (``in``), and nothing in the chamber, on the ladder or
        on the landing (``out``)."""
        return (_falls(_DROP), _grinds("zombie", ZOMBIE_SPAWN_EGG,
                                       ROTTEN_FLESH),
                _grinds("skeleton", SKELETON_SPAWN_EGG, BONE), _keeps())

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(falls,)``, its mobs two courses
        higher, which it fails at ``landed``."""
        return (_falls(_TWIN_DROP),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``spawner_grinder``, which must pass in every frame; and
        ``spawner_grinder_twin``, its twin, asked :meth:`twin_scenarios`,
        which must fail."""
        return (("spawner_grinder", self.circuit(), self.scenarios(),
                 "pass"),
                ("spawner_grinder_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the grinder asks of whoever keeps it, one sentence a line:
        where to wait and where to stand, what a mob takes, and what is
        judged."""
        return "\n".join((
            f"A spawner grinder: water sweeps what the dungeon's spawner "
            f"makes into a hole and drops it {_DROP} blocks onto a hopper, "
            f"which leaves it 1 or 2 health, behind a slit you hit it "
            f"through.",
            "The mobs are real: never open the walls while any are alive.",
            "Wait on the landing halfway up the ladder: the spawner brings "
            "mobs only with a player within 16 blocks, and the chamber at "
            "the foot is too far below it.",
            f"Then climb down and stand against the slit, on the floor "
            f"block {self.CHAMBER_FLOOR[0]} of the grinder's own cells or "
            f"the one behind it, {self.CHAMBER_FLOOR[1]}, and hit through "
            f"it, looking a little down; from the chamber's far cell a "
            f"survival player reaches nothing.",
            "One or two hits of any weapon kill each, more for a baby that "
            "rode a chicken down, which takes no fall, or for a leader "
            "zombie, which has more health.",
            "Past 24 waiting, some die by crowding and give no experience, "
            "so hit before then.",
            "The experience comes to you there, with whatever flies out of "
            "the slit, and the rest is in the chest under it.",
            "Go back up to the landing for more: a full window takes about "
            "two to four minutes.",
            "The spawner is the dungeon's and never touched, a zombie's or "
            "a skeleton's; the alcove off the landing and the cell over the "
            "ladder are yours.",
            "No redstone: its water and its walk are judged here, and the "
            "ride and the drop are the game's to answer, at run.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Wait on the landing, two to four minutes for a full window, "
            "then climb down, stand against the slit and hit the mobs "
            "through it: one or two blows each, the experience comes to "
            "you, and what they drop is in the chest under the slit.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The grinder stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the spawner's cell at ``(x + 4, y +
        26, z + 4)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The grinder placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this grinder or its twin, laid over the world -- its cells, its
        volume as air -- so it reads the same before the machine is written
        and after. One walk by
        :func:`~heaton_voxel.craft.survey.reachable` with no jump from the
        landing's floor (:attr:`LANDING_FLOOR`) down the ladder to each of
        the chamber's three floor blocks (:attr:`CHAMBER_FLOOR`), and home
        again (:func:`_climb_faults`), in the box of the rule's own columns,
        ``(7, -1, 10)`` to ``(9, 14, 12)``. The way from the surface to the
        landing is the owner's, and not walked here.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one, as
        :meth:`.hidden.HiddenDoor.passage` refuses them."""
        from ...survey import StepSpace
        from .._common import AIR

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        corners = (placed.world_cell((7, -1, 10)),
                   placed.world_cell((9, 14, 12)))
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        space = StepSpace(save, overlay=rest, dimension=dimension)
        return _climb_faults(
            space, placed.world_cell(self.LANDING_FLOOR),
            [placed.world_cell(cell) for cell in self.CHAMBER_FLOOR],
            (low, high))


#: What the end sweep may find arrived in any case: the spawner's mobs and
#: what they come as, and what a grinder at work leaves about.
_LEAVES = (ZOMBIE, ZOMBIE_VILLAGER, SKELETON, HEN, ARROW, EXPERIENCE_ORB,
           ITEM_ENTITY)


def _asked(name: str, stand, steps) -> Scenario:
    """A scenario of the grinder's: its player stood at ``stand``, the
    machine held at rest, then ``steps``."""
    return Scenario(name, (
        Stand(stand), Snapshot("rest"), Wake(settle=_SETTLE),
        Unchanged("rest", name="at_rest"), *steps),
        plan=Plan(leaves=_LEAVES))


@lru_cache(maxsize=None)
def _falls(drop: int) -> Scenario:
    """``falls`` (:meth:`SpawnerGrinder.scenarios`) at a drop of ``drop``,
    built once a drop."""
    c = SpawnerGrinder
    low, high = c.LOW, (c.HIGH[0], c.HIGH[1] + drop - _DROP, c.HIGH[2])
    spots = tuple((x, drop + 1, z) for x, z in (
        (0, 0), (4, 0), (8, 0), (0, 4), (8, 4), (0, 7), (4, 7), (8, 7)))
    spots += ((0, drop, 8), (4, drop, 8))
    spawns = tuple(
        Spawn(f"m{i}", cell,
              f'{{id:"{c.KINDS[i % 2]}",PersistenceRequired:1b}}',
              free_will=False) for i, cell in enumerate(spots))
    return _asked("falls", (8, 0, 11), spawns + (
        Present(_MONSTER, *c.WINDOW, count=len(spots), within=_LAND_WITHIN,
                name="landed"),
        Wait(_FALLING), Hurt(_MONSTER, *c.WINDOW, _BLOW), Wait(_DYING),
        Present(_MONSTER, low, high, count=0, name="alive"),
        Present(EXPERIENCE_ORB, low, high, at_least=1, name="orbs")))


@lru_cache(maxsize=None)
def _grinds(kind: str, egg: str, drops: str) -> Scenario:
    """``grinds_<kind>`` (:meth:`SpawnerGrinder.scenarios`): the spawner
    set by ``egg``, and ``drops`` in the chest."""
    c = SpawnerGrinder
    x, y, z = c.SPAWNER
    return _asked(f"grinds_{kind}", (8, 13, 11), (
        Place(c.SPAWNER, _SPAWNER_BLOCK),
        # The egg is used on the spawner's underside, from the cell under
        # it.
        UseItem((x, y - 1, z), egg, face="up"),
        Present(_MONSTER, *c.WINDOW, at_least=_FILLED, within=_FILL_WITHIN,
                name="filled"),
        Wait(_FALLING), Hurt(_MONSTER, *c.WINDOW, _BLOW), Wait(_ORBS_AFTER),
        Present(EXPERIENCE_ORB, c.LOW, c.HIGH, at_least=1, name="orbs"),
        Wait(_LOOT_AFTER),
        Holds(c.CHEST, drops, at_least=1, name="loot")))


@lru_cache(maxsize=None)
def _keeps() -> Scenario:
    """``kept`` (:meth:`SpawnerGrinder.scenarios`)."""
    baby = f'{{id:"{ZOMBIE}",PersistenceRequired:1b,IsBaby:1b}}'
    jockey = f'{{id:"{HEN}",IsChickenJockey:1b,Passengers:[{baby}]}}'
    return _asked("kept", (8, 0, 11), (
        Spawn("babies", (8, 12, 8), baby, count=_BABIES),
        Spawn("jockeys", (8, 15, 8), jockey, count=_JOCKEYS),
        Wait(_KEPT),
        Present(ZOMBIE, *SpawnerGrinder.WINDOW, count=_BABIES + _JOCKEYS,
                name="in"),
        Present("*", (6, 0, 10), (9, 14, 12), count=0, name="out")))


@lru_cache(maxsize=None)
def _capture() -> Scenario:
    """The family ``captures``' scenario
    (:meth:`SpawnerGrinder.capture_scenario`)."""
    return Scenario("capture", (
        Wake(settle=_CAPTURE_SETTLE, changes=_FLOWS),
        Snapshot("settled"), Wake(settle=_SETTLE),
        Unchanged("settled", name="rewoken")))


def _rebuilt(casing) -> SpawnerGrinder:
    """A grinder rebuilt through its constructor, which is how one
    unpickles."""
    return SpawnerGrinder(casing=casing)
