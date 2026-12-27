"""Mob tower: two dark platforms in the air, flushed by dispensers on a
hopper clock into a drop that kills, over a row of hoppers and a chest.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule MobTower``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`MobTower`, of the family ``towers``, which answers the catalog's
request "dark-room platforms".

**Where the design came from.** Dark platforms flushed by dispensers on a
timer are a long-standing mob farm (the Minecraft Wiki's mob farming
tutorials name the mechanism; no grid was copied). This layout is the later
track's group 16 design's (``later/group16/DESIGN.md`` 4.2), drawn from the
game's own ``NaturalSpawner``, ``Monster.isDarkEnoughToSpawn``,
``DispenserBlock``, ``FlowingFluid``, ``LivingEntity.calculateFallDamage``
and ``Mob.checkDespawn`` (javap 26.4.1), and changed by its development runs
of 2026-12-24 (``t1`` to ``t7``, ``y1`` and ``y7``). Ours: lanes two wide
and eight long, since water runs eight cells and a spider, 1.4 wide, has no
room in one; and the circuit that fires the dispensers at both edges of the
clock.

**Both edges, so it rests dry.** A dispenser holding a water bucket lays its
water at one shot and takes it back at the next, so a tower whose shots stop
at an odd one stands flooded. The clock's lamp line is high 514 ticks and
low 514, and each edge of it is one shot: laid at a rise, taken back at the
next fall. Pushed back at any tick, the lever lets the clock drain home and
its line end low, so the last edge is a fall. That holds at every tick only
because the line leaves the clock by a repeater of delay 4, which stretches
a pulse to 8 ticks or more and swallows a shorter gap, so two edges never
merge into one shot: before it, one tick in the 22 tried left a flood
(``t3``).

**What powers a dispenser is checked as the circuit is made.** A dispenser
reads the signals at its own cell and at the cell over it
(``DispenserBlock.neighborChanged``, javap 26.4.1), so a line that powers a
block touching either holds it on, and it never hears its own line fall.
In ``t1`` the clock stood one cell back, dust of it lay on four roof blocks
that touch the cells over four dispensers, and those four never took their
water back. Conductors stand round every dispenser here, so the check is by
power (:func:`_overheard`): nothing but the dispensers' own feed may give a
signal toward either cell, or into a conductor beside either.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import math
from functools import lru_cache
from types import MappingProxyType
from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts, mechanics
from ...block_registry import properties_of
from ...contents import Stack
from ...geometry import OPPOSITE, Frame
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .._common import AIR, HEAD_ROOM, _empty
from .casing import keep
from .circuit import HAND, Circuit, Port
from .grinder import _lit_state
from .itemways import HopperClock
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    FRAMES,
    AwaitClock,
    Biome,
    Expect,
    Holds,
    Plan,
    Present,
    Scenario,
    SetTime,
    Snapshot,
    Spawn,
    Stand,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from .stock import (
    ARROW,
    BAT,
    EXPERIENCE_ORB,
    HEN,
    ITEM_ENTITY,
    ROTTEN_FLESH,
    WATER_BUCKET,
    ZOMBIE,
)

__all__ = ["Competition", "MobTower"]

#: The rule's name, as its refusals say it.
_RULE = "MobTower"

#: The circuit's name, and its twin's.
_NAME = "mob tower"
_TWIN_NAME = "mob tower, its falling comparator turned round"

#: The casing role of every casing cell (``casing.ROLES``).
_LINE = "line"

#: The blocks of the mechanism, never the caller's.
_GLASS = "minecraft:glass"
_GLOWSTONE = "minecraft:glowstone"
_SLIT = "minecraft:smooth_stone_slab[type=top,waterlogged=false]"
_RUNG = "minecraft:ladder[facing=south,waterlogged=false]"

_AIR = "minecraft:air"
_WATER = "minecraft:water"
_DUST = "minecraft:redstone_wire"
_DISPENSER = "minecraft:dispenser"
#: The sources whose one signal leaves by the side opposite their
#: ``facing``: a diode's input, and the side an observer watches.
_DIRECTED = frozenset(("minecraft:repeater", "minecraft:comparator",
                       "minecraft:observer"))
_BLUE_ICE = "minecraft:blue_ice"
_BRITTLE_ICE = "minecraft:brittle_ice"

#: The lower platform's floor, and the upper's.
_FLOORS = (30, 33)
#: The lanes, by across, and the walls between them.
_LANES = (0, 1, 3, 4, 6, 7)
_LANE_WALLS = (2, 5)
#: A lane's cells out: water runs eight from its source, the source among
#: them.
_DEEP = 8
#: The across a platform and the drop are inside.
_WIDE = 8
#: The roof's course, and the one the edge circuit stands in.
_ROOF = 36
_EDGE = 35

#: The clock's items, and how far its own cells are moved onto the roof.
_ITEMS = 64
_CLOCK = (4, 37, 2)

#: The dust the last repeater gives into, where the feed begins, and how
#: many dusts the feed is.
_FEED = (8, 35, -2)
_FEED_DUSTS = 21

_FACING = MappingProxyType({
    "down": (0, -1, 0), "up": (0, 1, 0),
    "north": (0, 0, -1), "south": (0, 0, 1),
    "west": (-1, 0, 0), "east": (1, 0, 0),
})

#: How near a player nothing spawns
#: (``NaturalSpawner.isRightDistanceToPlayerAndSpawnPoint``), and how far off
#: a monster is gone at once (``MobCategory.MONSTER``'s despawn distance;
#: javap 26.4.1).
_NEAREST, _FARTHEST = 24, 128
#: Every monster, as a step and a plan name the category.
_MONSTER = "category:monster"

#: The windows and waits of the scenarios (DESIGN.md 4.2), and the hours two
#: of them set: ``flushes``' the one its environment starts at, ``sweeps``'
#: the bench's noon. Nothing in the tower reads either.
_FLUSHES_AT = 12000
_SWEEPS_AT = 6000
_FLOOD_WITHIN = 60
_FAR_WITHIN = 140
_BACK_WITHIN = 700
_DRY_WITHIN = 800
_AGAIN_WITHIN = 1200
_AGAIN_FOR = 200
_STOPPED_WITHIN = 60
_SETTLED = 1200
_DEAD_WITHIN = 600
_CARRIED = 700
_NIGHT = 12000
_MORE = 12000

#: Where ``sweeps`` stands its zombies on each platform, ``(across, out)``:
#: corners among them.
_STOOD = ((0, 0), (1, 7), (0, 4), (3, 0), (4, 3), (3, 7), (4, 5), (6, 0),
          (7, 7), (6, 4))

#: What the game gave in the family's run of 2026-12-24, game ticks after the
#: lever, in every copy of each of eight frames: ``flushes`` 2,720 a frame,
#: ``sweeps`` 10 (``fixtures/machines/towers.json``). The design's
#: development run ``t7`` had given the same ticks first.
_MEASURED = {
    "flushes": {"flood": 24, "far": 59, "back": 536, "dry": 571,
                "again": 1052, "stopped": 26},
    "sweeps": {"dead": 177},
}

#: Why a casing that carries no signal is refused.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and the edge circuit's two blocks and the casing "
    "behind each dispenser pass the clock's signal on")
#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and each dispenser lays its source "
    "on a platform's floor: the game turns a water source over such a block "
    "into a bubble column (LiquidBlock.tryScheduleBubbleBlockColumn, "
    "BubbleColumnBlock.updateColumn), which no empty bucket takes back as "
    "the source it was")
#: Why a casing whose collision does not close every face is refused.
_NOT_WHOLE = (
    "its collision shape does not close every face, and the floors and the "
    "walls round each platform hold its water in: water passes a face that "
    "is not closed (FlowingFluid.canPassThroughWall)")
#: Why a casing with a ``waterlogged`` property is refused.
_TAKES_WATER = (
    "it has a waterlogged property, so water can stand in it: the platforms' "
    "floors and walls keep the water between them, and no cell of them holds "
    "any")
#: Why blue ice and brittle ice are refused.
_TURNS_BRITTLE = (
    "blue ice turns water beside it to brittle ice "
    "(LiquidBlock.shouldSpreadLiquid, 26.4.1), and each flood runs beside "
    "the lanes' walls: what a dispenser laid would no longer be water it "
    "can take back")
_CRACKS = (
    "brittle ice cracks under a mob that stands on it and breaks to air "
    "(BrittleIceBlock.stepOn), and monsters stand on the platforms")
#: Why a casing that light crosses or that gives light is refused.
_LETS_LIGHT = (
    "it lets light through (block_facts.facts' dampening is {found}, under "
    "15), and the platforms are dark only while their walls and roof stop "
    "all of it")
_GIVES_LIGHT = (
    "it gives light of its own, {found}, and a monster spawns only at block "
    "light 0 (Monster.isDarkEnoughToSpawn)")
#: Why a casing that gives light in another of its states is refused.
_LIGHTS_UP = (
    "it gives light in another of its states, {state}, and a monster spawns "
    "only at block light 0 (Monster.isDarkEnoughToSpawn): redstone ore "
    "lights under whatever steps on it (RedStoneOreBlock.stepOn), and "
    "monsters stand on the platforms")
#: Why a casing no monster spawns on is refused.
_NO_FLOOR = (
    "no monster spawns on it (block_facts.facts' spawn_floor), and the "
    "platforms' floors are the casing")


class Competition(NamedTuple):
    """What :meth:`MobTower.competition` finds round a post: the cells a
    monster may spawn in there that are not the tower's, each taking a
    share of the tries the game makes."""

    #: How many there are.
    count: int
    #: The highest of them, a :class:`~heaton_voxel.craft.survey.SpawnCell`
    #: -- the first in ``(z, x)`` order of those at its height -- or None
    #: where there is none.
    highest: object
    #: The chunks within reach that say nothing, ``(chunk x, chunk z)``:
    #: never generated, or only partly. What will spawn there is not
    #: counted, and not known.
    unread: tuple


def _kept_casing(casing) -> BlockState:
    """``casing`` as the tower keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which every
    casing cell plays, then to the tower's own rows, each in its own
    words: that it conducts; no block of either bubble column tag; not blue
    ice; a collision that closes every face; no ``waterlogged`` property;
    not brittle ice; that it gives light in none of its states and lets
    none through; and that a monster spawns on it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its clock's dust and diodes stand on",
                probe=(1, _EDGE - 1, -7))
    written = _written(casing)
    found = facts(written.name, written.properties)
    why = None
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        why = _RAISES_A_COLUMN
    elif written.name == _BLUE_ICE:
        why = _TURNS_BRITTLE
    elif written.name == _BRITTLE_ICE:
        why = _CRACKS
    elif found.collision != FULL_FACES:
        why = _NOT_WHOLE
    elif "waterlogged" in (properties_of(written.name) or {}):
        why = _TAKES_WATER
    elif not found.conductor:
        why = _NOT_A_CONDUCTOR
    elif found.emission:
        why = _GIVES_LIGHT.format(found=found.emission)
    elif found.dampening < 15:
        why = _LETS_LIGHT.format(found=found.dampening)
    elif not found.spawn_floor:
        why = _NO_FLOOR
    elif (lit := _lit_state(written.name)) is not None:
        why = _LIGHTS_UP.format(state=lit)
    if why is not None:
        raise NBTError(f"{_RULE} refuses casing={written}: {why}")
    return kept


def _plus(cell, step) -> tuple:
    return (cell[0] + step[0], cell[1] + step[1], cell[2] + step[2])


# --------------------------------------------------------------------------
# What powers a dispenser
# --------------------------------------------------------------------------

def _feed(states, start=_FEED) -> frozenset:
    """The dust at ``start`` and every dust joined to it: a step to a side,
    level, one up or one down. ``states`` is ``{cell: BlockState}``."""
    found, todo = {start}, [start]
    while todo:
        cell = todo.pop()
        for side in ("north", "south", "west", "east"):
            for climb in (0, 1, -1):
                near = _plus(_plus(cell, _FACING[side]), (0, climb, 0))
                state = states.get(near)
                if (near not in found and state is not None
                        and state.name == _DUST):
                    found.add(near)
                    todo.append(near)
    return frozenset(found)


def _gives(states, cell, side, feed) -> bool:
    """Whether what stands at ``cell`` may give a signal out of its side
    ``side``, the ``feed``'s dust left out. By what it is and not by what it
    gives at rest, since a line at rest is dark: dust may out of every side
    but its top, a repeater, a comparator or an observer out of the side
    opposite its ``facing`` alone, and any other signal source out of every
    side."""
    state = states.get(cell)
    if state is None or not mechanics(state.name, state.properties).source:
        return False
    if state.name == _DUST:
        return cell not in feed and side != "up"
    if state.name in _DIRECTED:
        return OPPOSITE[state.properties["facing"]] == side
    return True


_SIX = MappingProxyType({**OPPOSITE, "up": "down", "down": "up"})


def _overheard(states) -> list:
    """Every way a dispenser of ``states`` could hear a signal that is not
    its feed's, one sentence each in cell order, ``[]`` for none.

    A dispenser is powered at its own cell or at the cell over it, so for
    each of the two: whatever stands beside it and gives a signal toward it
    (:func:`_gives`), and, for every conductor beside it -- the cell over
    the dispenser among them, where it is one -- whatever gives one into
    that conductor, dust lying on it included. The feed is every dust
    joined to :data:`_FEED`."""
    feed = _feed(states)

    def conducts(cell) -> bool:
        state = states.get(cell)
        return (state is not None
                and facts(state.name, state.properties).conductor)

    faults = []
    for at in sorted(cell for cell, state in states.items()
                     if state.name == _DISPENSER):
        over = _plus(at, _FACING["up"])
        seen = set()
        for cell in (at, over):
            for way, step in _FACING.items():
                near = _plus(cell, step)
                if near == at:
                    continue
                if _gives(states, near, _SIX[way], feed) and not (
                        cell == over and conducts(over)):
                    faults.append(
                        f"the dispenser at {at} is powered at {cell} by "
                        f"{states[near].name} at {near}")
                if near in seen or not conducts(near):
                    continue
                seen.add(near)
                for toward, onward in _FACING.items():
                    giver = _plus(near, onward)
                    if giver != at and _gives(states, giver, _SIX[toward],
                                              feed):
                        faults.append(
                            f"the dispenser at {at} is powered through "
                            f"{states[near].name} at {near} by "
                            f"{states[giver].name} at {giver}")
    return faults


def _hold_dispensers(states) -> None:
    """The ``NBTError`` naming every fault of :func:`_overheard`."""
    faults = _overheard(states)
    if faults:
        raise NBTError(
            f"{_RULE}'s dispensers hear a signal beside their feed, which "
            f"would hold them on as their line falls, so they would keep "
            f"their water laid: {'; '.join(faults)}")


# --------------------------------------------------------------------------
# The layout
# --------------------------------------------------------------------------

def _box(low, high):
    """Every cell from ``low`` to ``high``, in cell order."""
    return ((x, y, z) for x in range(low[0], high[0] + 1)
            for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1))


def _layout(casing: BlockState, twin: bool, clock=_CLOCK) -> dict:
    """The parts of :class:`MobTower`'s table on ``casing``, ``{cell:
    Part}``, its falling comparator turned round where ``twin`` and its
    clock moved by ``clock``, whose cells are laid over all the rest's."""
    parts: dict = {}

    def course(cells):
        for cell in cells:
            if cell not in parts:
                parts[cell] = Part.block(cell, casing, casing=_LINE)

    def fixed(cell, block):
        parts[cell] = Part.block(cell, block)

    def stand(part):
        parts[part.at] = part
        under.append(_plus(part.at, _FACING["down"]))

    under: list = []

    # The hoppers, the chest and its glass, the slit.
    for across in range(_WIDE):
        parts[(across, 0, 8)] = Part.hopper((across, 0, 8), into="east")
        fixed((across, 1, 9), _SLIT)
    parts[MobTower.CHEST] = Part.chest(MobTower.CHEST, front="east")
    fixed(_plus(MobTower.CHEST, _FACING["up"]), _GLASS)
    # The deck, its lamp and its rung, and the ladder over it.
    fixed((3, -1, 12), _GLOWSTONE)
    for up in range(-1, _ROOF + 1):
        fixed((8, up, 10), _RUNG)
    course(_box((-1, -1, 9), (8, -1, 12)))
    # The dispensers, the casing behind them and the dust on it.
    for floor in _FLOORS:
        for across in _LANES:
            at = (across, floor + 1, -1)
            parts[at] = Part.dispenser(
                at, firing="south", items={0: Stack(WATER_BUCKET, 1)})
        for across in range(_WIDE):
            stand(Part.dust((across, floor + 2, -2)))
    # The edge circuit: early block A and late block B, a subtracting
    # comparator each way across them, their outputs joined.
    stand(Part.repeater((0, 37, -1), toward="north", delay=4))
    for cell in ((0, 37, -2), (0, 37, -3), (0, 36, -4), (0, _EDGE, -5),
                 (0, _EDGE, -6), (0, _EDGE, -7)):
        stand(Part.dust(cell))
    stand(Part.repeater((1, _EDGE, -7), toward="east"))
    stand(Part.repeater((3, _EDGE, -7), toward="east", delay=3))
    course((MobTower.EARLY, MobTower.LATE))
    stand(Part.comparator(MobTower.RISING, toward="south", mode="subtract"))
    stand(Part.repeater((3, _EDGE, -6), toward="west"))
    stand(Part.dust((4, _EDGE, -6)))
    stand(Part.comparator(MobTower.FALLING,
                          toward="south" if twin else "north",
                          mode="subtract"))
    stand(Part.repeater((3, _EDGE, -8), toward="east"))
    stand(Part.dust((2, _EDGE, -8)))
    stand(Part.dust((2, _EDGE, -5)))
    for cell in (*_box((2, _EDGE, -4), (8, _EDGE, -4)),
                 *_box((4, _EDGE, -9), (6, _EDGE, -9)),
                 *_box((6, _EDGE, -8), (6, _EDGE, -5))):
        stand(Part.dust(cell))
    stand(Part.repeater((8, _EDGE, -3), toward="south"))
    for cell in (_FEED, (9, 34, -2), (9, 33, -3), (8, 32, -3), (8, 32, -2)):
        stand(Part.dust(cell))
    fixed((5, _EDGE, -7), _GLOWSTONE)
    fixed((0, 37, 8), _GLOWSTONE)
    course(under)
    # The platforms: floors, and round the lanes two courses of wall.
    lanes = set()
    for floor in _FLOORS:
        lanes.update(MobTower._platform(floor))
        course(_box((-1, floor, -1), (8, floor, 7)))
        course(_box((0, floor, -2), (8, floor, -2)))
        course(cell for cell in _box((-1, floor + 1, -1), (8, floor + 2, 7))
               if cell not in lanes)
    # The drop's walls, and the roof.
    course(((-1, 0, 7), (8, 0, 7)))
    course(_box((-1, 1, 7), (8, _FLOORS[0] - 1, 7)))
    course(_box((-1, 0, 8), (-1, _ROOF - 1, 8)))
    course(_box((8, 0, 8), (8, _ROOF - 1, 8)))
    course(_box((-1, 0, 9), (8, _ROOF - 1, 9)))
    course(_box((-1, _ROOF, -1), (8, _ROOF, 9)))
    # The clock, on the roof and over whatever stood in its cells.
    for part in HopperClock(_ITEMS, casing=casing).circuit().moved(
            *clock).parts:
        parts[part.at] = part
    return parts


class MobTower:
    """Two dark platforms of three lanes, flushed by dispensers on a hopper
    clock into a drop of 29 blocks or more, hoppers and a chest at its foot
    and a deck to stand and hit from: the catalog's "dark-room platforms".
    Fixed size, no tiling.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line``, but
    the clock's lever block, which is the casing's block and plays none. The
    glass, the slit, the ladder, the lamps, the dispensers and their
    buckets, the hoppers and the chest are the mechanism's, never the
    caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the block of the deck's course
    under ``(0, 0, 0)``:

    ================================================  =====================
    cells                                             part
    ================================================  =====================
    lanes ``across`` 0..1, 3..4, 6..7, ``out`` 0..7,  the platforms, kept
    over floors at ``up`` 30 and 33                   clear, two cells high
    ``across`` 2 and 5; -1 and 8                      the lanes' walls; the
                                                      side walls
    ``(lane, 31, -1)``, ``(lane, 34, -1)``            twelve dispensers
                                                      firing south, a water
                                                      bucket each
    ``(0..7, 31, -2)``, ``(0..7, 34, -2)``; one up    casing behind them;
                                                      dust over it
    ``(0..7, 1..35, 8)``                              the drop, open to both
                                                      platforms, walled at
                                                      ``out`` 9 and 7
    ``(0..7, 0, 8)``; ``(8, 0, 8)``; ``(8, 1, 8)``    hoppers in a line east;
                                                      the chest; glass
    ``(0..7, 1, 9)``                                  the slit, smooth stone
                                                      slabs, top
    ``(-1..8, -1, 9..12)``                            the deck; glowstone at
                                                      ``(3, -1, 12)``, a rung
                                                      at ``(8, -1, 10)``
    ``(8, 0..36, 10)``                                the ladder to the roof
    ``up`` 36                                         the roof, and on it
                                                      ``HopperClock(64)``,
                                                      its cells moved by
                                                      ``(4, 37, 2)``
    ``(0, 37, -1)``                                   the line off the
                                                      clock's lamp: a
                                                      repeater toward north,
                                                      delay 4
    ``(0, 37, -2)``, ``(0, 37, -3)``,                 dust down to the edge
    ``(0, 36, -4)``, ``(0, 35, -5..-7)``              circuit
    ``(1, 35, -7)``; ``(2, 35, -7)``;                 a repeater toward east;
    ``(3, 35, -7)``; ``(4, 35, -7)``                  block A; a repeater
                                                      toward east, delay 3;
                                                      block B
    ``(2, 35, -6)``; ``(3, 35, -6)``;                 the rising comparator
    ``(4, 35, -6)``                                   toward south, A less B:
                                                      its side's repeater
                                                      toward west, and dust
    ``(4, 35, -8)``; ``(3, 35, -8)``;                 the falling comparator
    ``(2, 35, -8)``                                   toward north, B less A:
                                                      its side's repeater
                                                      toward east, and dust
    ``(2, 35, -5)``, ``(2..8, 35, -4)``,              their outputs joined,
    ``(4..6, 35, -9)``, ``(6, 35, -8..-5)``           dust
    ``(8, 35, -3)``; ``(8, 35, -2)``,                 the last repeater,
    ``(9, 34, -2)``, ``(9, 33, -3)``,                 toward south; dust down
    ``(8, 32, -3)``, ``(8, 32, -2)``                  to both platforms'
                                                      lines
    ``(5, 35, -7)``, ``(0, 37, 8)``                   lamps, glowstone
    ================================================  =====================

    Every part of the line stands on casing. 1,419 blocks and 27 block
    entities in a box 11 by 39 by 22, ``(-1, -1, -9)`` to ``(9, 37, 12)``.
    Volume: the 192 cells of the platforms ``spawn``, the 280 of the drop
    ``drop``.

    **The mechanism.** The clock's lamp line is high 514 ticks and low 514.
    Block A follows it and block B a little later, so A less B is one pulse
    at each rise and B less A one at each fall, 8 ticks and 4 by the
    arithmetic; either fires all twelve dispensers, which lay their water
    at a rise and take it back at the next fall. A flood runs a lane's
    eight cells and sweeps whatever stands there over the edge, 29 blocks or
    more down onto the hoppers, more than a witch lives through. See the
    module docstring for why the last edge is always a fall, and for what
    may power a dispenser.

    **Ports.** ``enable``, the lever on the roof, from its stand
    :attr:`LEVER_STAND`; ``loot``, the chest behind the wall's east end,
    opened round that end from :attr:`LOOT_STAND`, the deck's corner.
    **Catches**: the platforms, the drop and the hoppers, in whose bowls
    stands a mob that lived. No net is declared: the clock's loop is not
    judged statically, so the tower is written at ``run`` on stone alone.
    **Post**: a player on the deck, feet at ``up`` 0, stands more than 24
    under every platform cell and less than 40 from the farthest, so a
    monster may spawn in any of them and none there is gone for being too
    far off. One may go by chance: more than 32 blocks from the player, as
    in 73 of the 96 cells, the game takes 1 in 800 a tick of the monsters
    idle more than 600 ticks (``Mob.checkDespawn``, javap 26.4.1). The
    yields the game gave include that.

    **The twin** (:meth:`twin`) is the falling comparator turned round: the
    water is laid at one rise and not taken back until the next, so it
    stands through the fall between them. No static check refuses it; it
    fails ``flushes`` at ``back``, asked before that next rise.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`) or is no plain block, one of either
    bubble column tag, blue ice, brittle ice, one whose collision does not
    close every face, one with a ``waterlogged`` property, one that carries
    no signal, one that gives light in any of its states, as redstone ore
    does once stepped on, or lets any through, and one no monster spawns on
    (bedrock).

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: The two platforms' floors, by ``up``.
    FLOORS = _FLOORS
    #: The lever on the clock, and the roof block a player stands on to
    #: work it.
    LEVER = (5, 37, 7)
    LEVER_STAND = (5, _ROOF, 8)
    #: The chest the hoppers fill, and the deck block a player opens it
    #: from, sneaking out past the end of the wall: its front is flush with
    #: that end, so from the deck's middle it is out of sight.
    CHEST = (8, 0, 8)
    LOOT_STAND = (8, -1, 11)
    #: The cell a player's feet stand in on the deck, before the slit's
    #: middle: where a yield is measured from, and :meth:`competition`.
    POST = (3, 0, 11)
    #: The edge circuit's early block A and late block B, and its two
    #: comparators.
    EARLY = (2, _EDGE, -7)
    LATE = (4, _EDGE, -7)
    RISING = (2, _EDGE, -6)
    FALLING = (4, _EDGE, -8)

    __slots__ = ("_casing", "_memo")

    def __init__(self, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a MobTower is immutable")

    def __delattr__(self, name):
        raise AttributeError("a MobTower is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "MobTower":
        return self

    def __deepcopy__(self, memo) -> "MobTower":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing,)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @staticmethod
    def _platform(floor: int) -> tuple:
        """The cells kept clear over the platform whose floor is ``floor``:
        two high in every lane."""
        return tuple((across, floor + rise, out) for across in _LANES
                     for rise in (1, 2) for out in range(_DEEP))

    @property
    def spawn_cells(self) -> tuple:
        """The 96 cells a monster's feet may spawn in, local, in cell
        order: every lane's, one over each floor."""
        return tuple(sorted((across, floor + 1, out) for floor in _FLOORS
                            for across in _LANES for out in range(_DEEP)))

    @property
    def dispensers(self) -> tuple:
        """The twelve dispensers, local, in cell order."""
        return tuple(sorted((across, floor + 1, -1) for floor in _FLOORS
                            for across in _LANES))

    @property
    def hoppers(self) -> tuple:
        """The eight hoppers, local, across 0 first, in the order an item
        passes them on its way to the chest."""
        return tuple((across, 0, 8) for across in range(_WIDE))

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, MobTower):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((MobTower, self._key()))

    def __repr__(self) -> str:
        return f"<MobTower casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool, clock=_CLOCK) -> Circuit:
        """The layout of :class:`MobTower`'s docstring, its dispensers held
        to their feed first (:func:`_hold_dispensers`); ``clock``, where
        the clock stands, is given elsewhere only to show that check
        refusing."""
        parts = _layout(self._casing, twin, clock)
        _hold_dispensers({cell: part.cells[cell]
                          for cell, part in parts.items()})
        volume = {cell: "spawn" for floor in _FLOORS
                  for cell in self._platform(floor)}
        volume.update(dict.fromkeys(_box((0, 1, 8), (7, _ROOF - 1, 8)),
                                    "drop"))
        return Circuit(
            parts.values(), name=name,
            ports=[Port("enable", self.LEVER, "south", HAND,
                        stand=self.LEVER_STAND),
                   Port("loot", self.CHEST, "east", HAND,
                        stand=self.LOOT_STAND)],
            volume=volume, catches=[*volume, *self.hoppers])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The tower, unplaced, named ``"mob tower"``: what a session places
        and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"mob tower, its falling
        comparator turned round"``: the same parts with the comparator at
        :attr:`FALLING` toward south, so nothing is fired as the line
        falls. It differs from :meth:`circuit` in that cell alone."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{scenario: {measure: ticks}}``, each
        counted from the lever's last use before it: ``flushes``'
        ``flood`` 24, ``far`` 59, ``back`` 536, ``dry`` 571, ``again`` 1,052
        -- a clock period, 1,028, after ``flood`` -- and ``stopped`` 26, and
        ``sweeps``' ``dead`` 177, in every copy of every frame of the
        family's run of 2026-12-24 (``fixtures/machines/towers.json``), as
        the design's development run ``t7`` had given them first."""
        return MappingProxyType({
            name: MappingProxyType(dict(found))
            for name, found in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: :meth:`arithmetic`'s. ``noon`` and ``midnight`` measure
        nothing exactly, since when a monster spawns is chance."""
        return {name: dict(found) for name, found in _MEASURED.items()}

    def stages(self) -> dict:
        """The scenarios its mobs and its player need, each declared a
        stage, ``{name: (the steps its mobs stand for, ...)}``: ``sweeps``,
        ``noon`` and ``midnight`` stand for nothing, and the lever each
        uses is ``flushes``' own."""
        return {"sweeps": (), "noon": (), "midnight": ()}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(flushes,
        sweeps, noon, midnight)``, each read at rest before the lever:
        ``Snapshot("rest")``, ``Wake()`` and ``Unchanged("rest",
        name="at_rest")``.

        ``flushes``, signal, at every class: ``SetTime(12000)`` under the
        ``turning`` environment, so the case stands alone in its batch and
        its executions take turns -- two cases of twelve dispensers in one
        batch left fluid ticks overdue (``t1``). It awaits no clock: the
        driver writes the game time into a clock wait's own event, which
        gave each execution a trace of its own, and a signal scenario with
        stages beside it must leave one (the probe's gate 11). The lever; a
        source on each platform (``flood``), each platform's far cell at
        level 7 (``far``); both air again (``back``, ``dry``); the next
        flood (``again``); 200 ticks into it the lever back, the water taken
        back at once (``stopped``); 1,200 on, everything as at rest.

        ``sweeps``, a stage, which is held to no one trace: ``SetTime(6000)``
        and ``AwaitClock(6000, 0)``, met at once, to the same end; ten
        zombies with no goals on each platform, corners among them; the
        lever; no monster alive in the box (``dead``); the lever back; 700
        on, flesh in the chest, and everything as at rest.

        ``noon`` and ``midnight``, stages under ``noon_spawn`` and
        ``night_spawn`` at reach 128: the surface round the copy filled to
        ``mushroom_fields``, which spawns no monster, and a player stood at
        :attr:`POST`; the lever, 12,000 ticks and a snapshot ``yield``; and
        one item or more of any kind in the chest by 12,000 more
        (``gathered``). One item and no more, since 20 copies held 21 to 56
        by 12,000 ticks and a floor near that would fail by chance."""
        return (_flushes(), _sweeps(), _yields("noon", "noon_spawn"),
                _yields("midnight", "night_spawn"))

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(flushes,)``, which it fails at
        ``back``."""
        return (_flushes(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: ``mob_tower``,
        which must pass in every frame; and ``mob_tower_twin``, its twin,
        asked :meth:`twin_scenarios`, which must fail."""
        return (("mob_tower", self.circuit(), self.scenarios(), "pass"),
                ("mob_tower_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the tower asks of whoever keeps it, one sentence a line."""
        return "\n".join((
            "A mob tower: monsters spawn on two dark platforms, water "
            "sweeps them off the edge, the fall kills them, and what they "
            "drop comes to the chest. The monsters are real, and the deck "
            "is open at night.",
            "Hang it 128 blocks above every dark place, or expect little: "
            "its 96 cells share the game's tries with every other dark cell "
            "within 128 blocks of you.",
            "The lever is on the roof, up the ladder from the deck. Pull it "
            "and leave it on.",
            "Pushed back at any moment, the platforms are dry a few seconds "
            "later; leave the clock its 64 iron nuggets, and each dispenser "
            "its one water bucket.",
            "A flood comes every 51 seconds and runs for half of them.",
            "Stand on the deck and stay there, neither lower nor away: "
            "within 24 blocks of a platform nothing spawns on it, and past "
            "128 every monster is gone.",
            "The fall takes 27 health: a mob with more waits in the "
            "hoppers, and you hit it through the slit.",
            "The chest stands behind the end of the wall by the ladder, its "
            "front out over the open side: from the corner of the deck there, "
            "sneak out past the end of the wall and open it round the "
            "corner.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Climb the ladder to the roof, pull the lever and leave it on, "
            "then come down and stand on the deck: a flood sweeps both "
            "platforms every 51 seconds, and what the monsters drop comes "
            "to the chest round the end of the wall by the ladder.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The tower with its deck's course at ``y``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The tower placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        block under ``(0, 0, 0)``, level with the deck:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the way this rule states, from the deck to the lever
        and back, does not hold over ``save``, ``[]`` where it does:
        ``placed``, a placed circuit of this tower or its twin, laid over
        the world -- its cells, its volume as air -- so it reads the same
        before the machine is written and after.

        Three walks by :func:`~heaton_voxel.craft.survey.reachable` with no
        jump, each there and back, each in its own box: along the deck from
        under :attr:`POST` to :attr:`LOOT_STAND`; from there up the ladder's
        own column to the roof; and over the roof to :attr:`LEVER_STAND`.
        Apart, since the roof has no rail and a walk that counts a fall
        would come home off its edge, and the way home this rule states is
        the ladder: the open column before the rungs is read as solid from
        over the deck's head room up, so no fall down it stands in for one.
        Each that fails is ``"nobody walks from <cell> to
        <cell> and back"``, world cells, and one that has nowhere to start
        is the same fault.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one, as
        :meth:`~.pistons.PistonDoor.passage` refuses them."""
        from ...survey import StepSpace, reachable

        self._hold_placed(placed, "passage")
        roof = (8, _ROOF, 9)
        under = _plus(self.POST, _FACING["down"])
        walks = ((under, self.LOOT_STAND, (-1, -1, 9), (8, 2, 12)),
                 (self.LOOT_STAND, roof, (8, -1, 9), (8, _ROOF + 3, 12)),
                 (roof, self.LEVER_STAND, (0, _ROOF, 8), (8, _ROOF + 3, 9)))
        spans = []
        for start, goal, low, high in walks:
            corners = (placed.world_cell(low), placed.world_cell(high))
            spans.append((placed.world_cell(start), placed.world_cell(goal),
                          tuple(map(min, *corners)),
                          tuple(map(max, *corners))))
        _refuse_unready(save, dimension,
                        tuple(map(min, *(span[2] for span in spans))),
                        tuple(map(max, *(span[3] for span in spans))),
                        walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        rest.update(dict.fromkeys(
            map(placed.world_cell, _box((8, HEAD_ROOM, 11),
                                        (8, _ROOF + 3, 12))),
            self._casing))
        space = StepSpace(save, overlay=rest, dimension=dimension)
        faults = []
        for start, goal, low, high in spans:
            if space.stand_top(*start) is not None:
                walked = reachable(space, start, low, high, allow_jump=False)
                if goal in walked.reached and goal not in walked.stranded:
                    continue
            faults.append(f"nobody walks from {start} to {goal} and back")
        return faults

    def _hold_placed(self, placed, what: str) -> None:
        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"{what} reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")

    # -- what else is dark ---------------------------------------------------

    def competition(self, save, post, *, dimension=None) -> Competition:
        """What else could spawn a monster while a player stands at
        ``post``, the world cell of a player's feet
        (``placed.world_cell(MobTower.POST)``): every cell
        :func:`~heaton_voxel.craft.survey.spawnable` names more than 24
        blocks from it and within 128, by the straight line, less the
        tower's own 96 where a tower of this casing or another stands with
        its post there, known by its twelve dispensers. A finding, never a
        refusal: a :class:`Competition`, which says too what chunks within
        reach could not be read, since what spawns in one that is not there
        yet is not nothing.

        By the light that lasts, as ``spawnable`` reads it, so the open
        ground counts: at night it is dark. Every solid cell is read, so a
        site takes seconds. A malformed ``post`` is an ``NBTError``."""
        post = _whole_cell(post)
        own = self._standing_cells(save, post, dimension)
        found, unread = _dark(save, post, post[1] - _FARTHEST,
                              post[1] + _FARTHEST, dimension)
        near = [cell for cell in found
                if _NEAREST ** 2 < _apart(cell, post) <= _FARTHEST ** 2
                and cell[:3] not in own]
        return Competition(
            len(near),
            min(near, key=lambda cell: (-cell.y, cell.z, cell.x),
                default=None),
            unread)

    def clear_height(self, save, post, *, dimension=None):
        """The lowest ``y`` a player's feet could stand at over ``post``'s
        column with :meth:`competition` finding nothing there or anywhere
        higher: over 128 above every dark cell under it, as far out as each
        lies. None where no chunk within reach holds one. A tower standing
        at ``post`` is left out, as there; ``post``'s own height says only
        that, and the answer may be under it or past the world's top."""
        post = _whole_cell(post)
        own = self._standing_cells(save, post, dimension)
        found, _ = _dark(save, post, None, None, dimension)
        least = None
        for cell in found:
            flat = (cell.x - post[0]) ** 2 + (cell.z - post[2]) ** 2
            if flat > _FARTHEST ** 2 or cell[:3] in own:
                continue
            over = cell.y + math.isqrt(_FARTHEST ** 2 - flat) + 1
            if least is None or over > least:
                least = over
        return least

    def _standing_cells(self, save, post, dimension) -> frozenset:
        """The world cells of the 96 of a tower standing with its
        :attr:`POST` at ``post``, in whichever of the eight frames its
        twelve dispensers are found firing the way they are laid; none where
        no tower stands so."""
        for south, dispensers, spawns in _stood():
            if all(state is not None and state.name == _DISPENSER
                   and state.properties.get("facing") == south
                   for state in (
                       save.get_block(*_plus(post, step), dimension=dimension)
                       for step in dispensers)):
                return frozenset(_plus(post, step) for step in spawns)
        return frozenset()


@lru_cache(maxsize=None)
def _stood() -> tuple:
    """For each of the eight frames, the world side a dispenser of the
    tower fires out of, and the steps from its post to each dispenser and
    to each of its 96 cells."""
    rule = MobTower()
    found = []
    for facing, mirrored in FRAMES:
        frame = Frame((0, 0, 0), facing, mirrored=mirrored)
        back = tuple(-value for value in frame.cell(*MobTower.POST))
        found.append((frame.heading("south"),
                      tuple(_plus(frame.cell(*cell), back)
                            for cell in rule.dispensers),
                      tuple(_plus(frame.cell(*cell), back)
                            for cell in rule.spawn_cells)))
    return tuple(found)


def _whole_cell(cell) -> tuple:
    """``cell`` as three whole numbers, or the ``NBTError``."""
    try:
        found = tuple(cell)
    except TypeError:
        found = ()
    if len(found) != 3 or not all(
            isinstance(value, int) and not isinstance(value, bool)
            for value in found):
        raise NBTError(f"a post is the world cell a player's feet stand in, "
                       f"(x, y, z) whole numbers, not {cell!r}")
    return found


def _apart(cell, post) -> int:
    """The square of the distance between two cells' middles."""
    return sum((a - b) ** 2 for a, b in zip(cell, post))


def _dark(save, post, low, high, dimension) -> tuple:
    """``(cells, unread)``: every cell ``spawnable`` names from ``low`` to
    ``high`` (the world's own where None) in the finished chunks within 128
    of ``post`` across, and the chunks there that are not finished. The
    finished chunks are read in rectangles, as few as the holes between them
    allow, and none higher than one over its highest block, since a monster
    stands on something."""
    from ...survey import spawnable

    dim = save.dimension(dimension)
    x0, x1 = post[0] - _FARTHEST, post[0] + _FARTHEST
    z0, z1 = post[2] - _FARTHEST, post[2] + _FARTHEST
    bottom, top = dim.section_range()
    low = bottom * 16 if low is None else max(low, bottom * 16)
    high = top * 16 + 15 if high is None else min(high, top * 16 + 15)
    tops: dict = {}
    unread = []
    for chunk_x in range(x0 >> 4, (x1 >> 4) + 1):
        for chunk_z in range(z0 >> 4, (z1 >> 4) + 1):
            accessor = dim.blocks(chunk_x, chunk_z)     # raises if unreadable
            if accessor is None or not accessor.finished:
                unread.append((chunk_x, chunk_z))
                continue
            tops[chunk_x, chunk_z] = max(
                (section_y * 16 + 16
                 for section_y, section in accessor.sections.items()
                 if section.blocks is not None
                 and not all(map(_empty, section.blocks.palette))),
                default=low - 1)
    found = []
    for (west, north), (east, south) in _rectangles(tops):
        reach = min(high, max(tops[x, z] for x in range(west, east + 1)
                              for z in range(north, south + 1)))
        if reach < low:
            continue
        found += spawnable(
            save, (max(x0, west * 16), low, max(z0, north * 16)),
            (min(x1, east * 16 + 15), reach, min(z1, south * 16 + 15)),
            dimension=dimension)
    return found, tuple(unread)


def _rectangles(chunks) -> list:
    """``chunks``, ``(x, z)`` keys, as rectangles ``((x0, z0), (x1, z1))``
    that cover each once: the runs along x of every row, each joined to the
    same run of the row before."""
    rows: dict = {}
    for x, z in sorted(chunks):
        runs = rows.setdefault(z, [])
        if runs and runs[-1][1] == x - 1:
            runs[-1][1] = x
        else:
            runs.append([x, x])
    found, open_ = [], {}
    for z in sorted(rows):
        going = {}
        for x0, x1 in rows[z]:
            began, last = open_.get((x0, x1), (z, z - 1))
            going[x0, x1] = (began if last == z - 1 else z, z)
        found += [((x0, began), (x1, last))
                  for (x0, x1), (began, last) in open_.items()
                  if going.get((x0, x1), (None, None))[0] != began]
        open_ = going
    found += [((x0, began), (x1, last))
              for (x0, x1), (began, last) in open_.items()]
    return sorted(found)


# --------------------------------------------------------------------------
# The scenarios
# --------------------------------------------------------------------------

#: The tower's box, unplaced.
_LOW, _HIGH = (-1, -1, -9), (9, 37, 12)


def _at_rest() -> tuple:
    return (Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"))


@lru_cache(maxsize=None)
def _flushes() -> Scenario:
    lever = MobTower.LEVER
    near = tuple((0, floor + 1, 0) for floor in _FLOORS)
    far = tuple((7, floor + 1, 7) for floor in _FLOORS)

    def wet(cells, level, within, name):
        return (Expect(cells[0], {"level": level}, block=_WATER,
                       within=within, name=name),
                Expect(cells[1], {"level": level}, block=_WATER,
                       within=within))

    def dry(cells, within, name):
        return (Expect(cells[0], block=_AIR, within=within, name=name),
                Expect(cells[1], block=_AIR, within=within))

    # A running clock, and never an AwaitClock, is what has its executions
    # take turns: a clock wait's event holds the game time, one trace an
    # execution, and gate 11 asks a staged frame's signal scenario for one.
    return Scenario("flushes", (SetTime(_FLUSHES_AT),) + _at_rest()
                    + (Use(lever),)
                    + wet(near, "0", _FLOOD_WITHIN, "flood")
                    + wet(far, "7", _FAR_WITHIN, "far")
                    + dry(near, _BACK_WITHIN, "back")
                    + dry(far, _DRY_WITHIN, "dry")
                    + wet(near, "0", _AGAIN_WITHIN, "again")
                    + (Wait(_AGAIN_FOR), Use(lever))
                    + dry(near, _STOPPED_WITHIN, "stopped")
                    + (Wait(_SETTLED), Unchanged("rest", name="home")),
                    plan=Plan(environment="turning"))


@lru_cache(maxsize=None)
def _sweeps() -> Scenario:
    zombie = f'{{id:"{ZOMBIE}",PersistenceRequired:1b}}'
    stood = tuple(
        Spawn(f"{word}_{index}", (across, floor + 1, out), zombie,
              free_will=False)
        for word, floor in zip(("low", "high"), _FLOORS)
        for index, (across, out) in enumerate(_STOOD))
    return Scenario("sweeps", (
        SetTime(_SWEEPS_AT), AwaitClock(_SWEEPS_AT, 0),
    ) + _at_rest() + stood + (
        Use(MobTower.LEVER),
        Present(_MONSTER, _LOW, _HIGH, count=0, within=_DEAD_WITHIN,
                name="dead"),
        Use(MobTower.LEVER), Wait(_CARRIED),
        Holds(MobTower.CHEST, ROTTEN_FLESH, at_least=1, name="flesh"),
        Unchanged("rest", name="home"),
    ), plan=Plan(leaves=(_MONSTER, ITEM_ENTITY, EXPERIENCE_ORB)))


@lru_cache(maxsize=None)
def _yields(name: str, environment: str) -> Scenario:
    far = _FARTHEST
    return Scenario(name, (
        Biome("minecraft:mushroom_fields",
              (_LOW[0] - far, -3, _LOW[2] - far),
              (_HIGH[0] + far, 4, _HIGH[2] + far)),
        Stand(MobTower.POST)) + _at_rest() + (
        Use(MobTower.LEVER), Wait(_NIGHT), Snapshot("yield"),
        Holds(MobTower.CHEST, None, at_least=1, within=_NIGHT + _MORE,
              name="gathered"),
    ), plan=Plan(environment=environment, reach=far,
                 leaves=(_MONSTER, HEN, ARROW, BAT, ITEM_ENTITY,
                         EXPERIENCE_ORB)))


def _rebuilt(casing) -> MobTower:
    """A tower rebuilt through its constructor, which is how one
    unpickles."""
    return MobTower(casing=casing)
