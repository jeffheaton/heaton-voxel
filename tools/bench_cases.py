"""The harness's own cases for what format 5 adds: carts, entities, mobs
and TNT, then the player, the world, the environments and the clock (the
H1 design's section 3, every row from ``entity_identity`` to
``format4_entities``, in the table's order: 38 rules and 33 twins).

:func:`builds` gives ``probe_machines._self_test_builds`` its
``(rule, frames, build)`` tuples, each made by the ``plain`` it is handed,
so a layout is made only when its rule is built. Every case faces south
alone: what each holds is the driver's arithmetic and the game's, never a
turn of a layout, and the committed bench rules already turn.

Each rule is a layout of its own, since a verdict is pinned to its layout.
Where a twin differs from its rule only in its scenario, or two rules share
a layout (``entity_identity`` and ``entity_sample``, ``discard`` and
``fuse_guard``), the later one swaps a named inert cell, :data:`MARKER`'s,
from stone to polished andesite. An obsidian shell has no floor of
stone, so its marker stands inside the shell at :data:`SHELL_MARKER`.

What each case asks:

* every mob comes from a ``Spawn``, a spawner or the game's own spawning,
  since a layout holds no entity but the ones a contents value writes (a
  cart, a frame, a painting); every monster a ``Spawn`` makes is spawned
  ``PersistenceRequired:1b`` and stands under a roof, but ``mob_alone``'s,
  which is not persistent on purpose (the design's 1.3);
* a layout holds no block entity a contents value does not write, so
  ``player_near``'s spawner is placed by a ``Place`` and given its zombie
  by a spawn egg the player uses on it, as a player sets one;
* what a case's machine makes and the sweep may find fresh -- a spawner's
  zombies, orbs, a raid's raiders, the monsters the game spawns -- is
  named in its plan's ``leaves``;
* every explosive case is planned explosive and walled in obsidian on all
  six faces, and ``tnt_duplication`` is never woken, since a wake would
  prime its TNT, which stands beside a block of redstone;
* only ``count_range`` and ``tnt_duplication`` and their twins hold a
  piston, so only they are positional; no other layout holds dust or a
  piston.

:data:`HELD` names the rows :func:`builds` leaves out for now, and why
(none at present); :func:`held_builds` still makes them.

Nothing here imports the game or writes a file; ``probe_machines`` is
imported only inside the functions that read it.
"""
from __future__ import annotations

from functools import partial

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft.build.machines.scenario import (
    AwaitClock, Biome, Discard, Effect, Entities, Expect, Follow, Grow, Holds, Hurt,
    Place, Plan, Present, Press, Put, Raid, Read, Ride, Scenario, SetTime, Snapshot,
    Spawn, Stand, Still, Structure, Unchanged, Use, UseItem, Wait, Wake)
from heaton_voxel.craft.contents import Contents, Occupant, Stack
from heaton_voxel.schem import Schematic

#: The frames every case of this module runs in: south, unmirrored.
SOUTH = (("south", False),)

STONE = "minecraft:stone"
OBSIDIAN = "minecraft:obsidian"
GLASS = "minecraft:glass"
BRICKS = "minecraft:stone_bricks"
REDSTONE = "minecraft:redstone_block"
SOUL_SAND = "minecraft:soul_sand"
#: The inert cell a layout swaps to tell itself from another it would
#: otherwise equal, and what it holds in each: the floor under the low
#: corner.
MARKER = (0, 0, 0)
#: The marker of a layout walled in obsidian, whose corner is shell.
SHELL_MARKER = (1, 1, 1)
MARKED = "minecraft:polished_andesite"
#: The marker's second and third blocks, for a layout two or three more
#: rules would otherwise share (``mob_alone`` beside ``spawn``'s room, and
#: the four cases on the daylight detector).
MARKED_2 = "minecraft:polished_diorite"
MARKED_3 = "minecraft:polished_granite"

BUTTON = "minecraft:stone_button[face=floor,facing=east,powered=false]"
LEVER = "minecraft:lever[face=floor,facing=east,powered=false]"
#: A powered rail written off, where a cart rests and a press sends it.
STOP = "minecraft:powered_rail[powered=false,shape=east_west,waterlogged=false]"
#: A powered rail written on, over a block of redstone.
BOOST = "minecraft:powered_rail[powered=true,shape=east_west,waterlogged=false]"
RAIL_X = "minecraft:rail[shape=east_west,waterlogged=false]"
HOPPER_SOUTH = "minecraft:hopper[enabled=true,facing=south]"
HOPPER_EAST = "minecraft:hopper[enabled=true,facing=east]"
CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
PISTON_EAST = "minecraft:piston[extended=false,facing=east]"
TNT = "minecraft:tnt[unstable=false]"
SLIME = "minecraft:slime_block"
FAN = "minecraft:dead_tube_coral_fan[waterlogged=false]"

INGOT = "minecraft:iron_ingot"
WART = "minecraft:nether_wart"
MINECART = "minecraft:minecart"
CHEST_MINECART = "minecraft:chest_minecart"

#: The UUID every layout entity is written with, its last int its index:
#: what the circuit writer stands in for one, so a layout's bytes are the
#: same every time it is made (the digest reads no UUID).
_PLACEHOLDER = (1752592248, 1701604705, 1667760128)

#: Every rule of this module, in the design's table order, and whether it
#: has a twin: ``fuse_guard``, ``discard_reach``, ``player_ride``,
#: ``long_step`` and ``format4_entities`` have none in the game (the twins
#: of ``discard_reach`` and ``long_step`` are parser tests, ``player_ride``
#: holds its other half, and ``format4_entities`` is compared with the
#: pristine driver's record).
ROWS = (
    ("entity_identity", True), ("entities_snapshot", True), ("entity_count", True),
    ("free_will", True), ("entity_holds", True), ("count_range", True),
    ("grow_until_state", True), ("still_entities", True), ("spawn", True),
    ("spawn_rebase", True), ("brain_read", True), ("entity_sample", True),
    ("window", True), ("discard", True), ("fuse_guard", False), ("escape", True),
    ("discard_reach", False), ("tnt_duplication", True),
    ("player_near", True), ("mob_alone", True), ("player_hurt", True),
    ("player_use", True), ("player_bucket", True), ("player_ride", False),
    ("player_effect", True), ("raid", True), ("place", True), ("place_fluid", True),
    ("env_no_conversion", True), ("biome", True), ("biome_box", True),
    ("nether_copy", True), ("env_night_spawn", True), ("env_turning", True),
    ("clock_wait", True), ("long_step", False), ("structure", True),
    ("format4_entities", False),
)
#: The rules whose layouts hold a piston, and so are positional, twins too.
POSITIONAL = ("count_range", "tnt_duplication")
#: The rules planned explosive, twins too.
EXPLOSIVE = ("discard", "fuse_guard", "tnt_duplication")
#: The rules held out of :func:`builds`, rule and twin, each with why:
#: :func:`held_builds` still makes them, so their layouts are checked.
#: None is held now: ``brain_read`` was, until ``Follow`` judged what it
#: records (its ``expect``), since its glazed twin held as the rule did.
HELD: dict = {}


def _data_version(data_version) -> int:
    """The DataVersion a layout is made at: ``probe_machines``' rule."""
    import probe_machines
    return probe_machines._data_version(data_version)


def _layout(size, cells, data_version=None, *, floor=STONE, shell=None, marker=None,
            block_entities=None, entities=None) -> Schematic:
    """A layout of ``size``: ``floor`` under every column at y 0 (or, with
    ``shell``, that block on all six outer faces instead), the marker block
    ``marker`` at :data:`MARKER` (at :data:`SHELL_MARKER` in a shell), the
    states ``cells`` gives, each block entity of ``block_entities`` (``{cell:
    Contents}``) and each entity of ``entities`` (``{cell: Occupant}``), as
    the game stores them at the layout's DataVersion."""
    width, height, length = size
    version = _data_version(data_version)
    layout = Schematic.new(width, height, length, version)
    if shell is not None:
        wall = BlockState(shell)
        for x in range(width):
            for y in range(height):
                for z in range(length):
                    if (x in (0, width - 1) or y in (0, height - 1)
                            or z in (0, length - 1)):
                        layout.set_block(x, y, z, wall)
    elif floor is not None:
        ground = BlockState(floor)
        for x in range(width):
            for z in range(length):
                layout.set_block(x, 0, z, ground)
    if marker is not None:
        layout.set_block(*(SHELL_MARKER if shell is not None else MARKER),
                         BlockState(marker))
    for cell, text in sorted(cells.items()):
        layout.set_block(*cell, BlockState.parse(text))
    for cell, held in sorted((block_entities or {}).items()):
        layout.set_block_entity(*cell, held.nbt(version))
    for index, (cell, occupant) in enumerate(sorted((entities or {}).items())):
        layout.entities.append(occupant.nbt(version, cell=cell,
                                            uuid=(*_PLACEHOLDER, index)))
    return layout


def placed_key(cell, kind) -> str:
    """The key the driver binds a layout's entity to: its cell and type."""
    return f"placed:{cell[0]},{cell[1]},{cell[2]}:{kind}"


def _box(lay_size):
    """A layout's own box, low and high corners."""
    width, height, length = lay_size
    return (0, 0, 0), (width - 1, height - 1, length - 1)


# --------------------------------------------------------------- carts

#: The start of every cart line: a stone at (0, 1, 1) with a button on
#: top, and the cart's cell, (1, 1, 1).
START = (1, 1, 1)
BUTTON_AT = (0, 2, 1)


def _line(length, *, start=STOP, boosts=(), far_stop=None, end=True, under_button=STONE):
    """A cart line along x at z 1, y 1, ``length`` long: ``under_button``
    at (0, 1, 1) with the button on it, ``start`` at (1, 1, 1), plain rail
    on to the last rail, each of ``boosts`` a powered rail written on over a
    block of redstone, ``far_stop`` (a cell's x) an unpowered powered rail,
    and with ``end`` a stone past the last rail, which is otherwise the
    layout's edge."""
    cells = {(0, 1, 1): under_button, BUTTON_AT: BUTTON, START: start}
    last = length - 3 if end else length - 1
    for x in range(2, last + 1):
        cells[(x, 1, 1)] = RAIL_X
    for x in boosts:
        cells[(x, 1, 1)] = BOOST
        cells[(x, 0, 1)] = REDSTONE
    if far_stop is not None:
        cells[(far_stop, 1, 1)] = STOP
    if end:
        cells[(last + 1, 1, 1)] = STONE
    return cells


def _cart():
    return {START: Occupant.minecart()}


#: entity_identity's line, the spike's X7 ``line``: 20 by 4 by 3, boosters
#: at x 6 and 11, the far stop at x 17 against a stone at x 18.
IDENTITY_SIZE = (20, 4, 3)
FAR_STOP = (17, 1, 1)
CART = placed_key(START, MINECART)


def _identity_layout(data_version, *, unpowered=False, marker=None):
    cells = _line(IDENTITY_SIZE[0], boosts=(6, 11), far_stop=FAR_STOP[0],
                  under_button=GLASS if unpowered else STONE)
    return _layout(IDENTITY_SIZE, cells, data_version, marker=marker, entities=_cart())


def entity_identity() -> Scenario:
    """A press sends the cart; it rests at the far stop, found by its key."""
    return Scenario("identity", (
        Press(BUTTON_AT),
        Present(MINECART, (16, 1, 1), (19, 1, 1), {"key": CART, "resting": True},
                count=1, within=300, name="at_far_stop"),
    ), Plan(reach=2))


def entity_sample() -> Scenario:
    """The leaving cart followed: its rows hold more than one cell."""
    return Scenario("sample", (
        Press(BUTTON_AT),
        Follow("ride", CART, 5, 120, moved=True),
    ), Plan(reach=2))


SNAPSHOT_SIZE = (8, 4, 3)
FRAME_AT = (0, 2, 1)


def _snapshot_layout(data_version, *, live=False):
    """A cart resting on plain rail at (1, 1, 1) against a stone, and a
    framed ingot on top of that stone; ``live``, the cart's rail a powered
    rail written on over redstone, which sends it east at once."""
    cells = _line(SNAPSHOT_SIZE[0], start=BOOST if live else RAIL_X, far_stop=5)
    del cells[BUTTON_AT]
    if live:
        cells[(1, 0, 1)] = REDSTONE
    occupants = {**_cart(), FRAME_AT: Occupant.item_frame(Stack(INGOT), on="down")}
    return _layout(SNAPSHOT_SIZE, cells, data_version, entities=occupants)


def entities_snapshot() -> Scenario:
    return Scenario("snapshot", (
        Snapshot("rest", entities=True),
        Wait(100),
        Unchanged("rest", entities=True, name="held"),
    ))


HOLDS_SIZE = (3, 3, 4)
HOLDS_HOPPER = (1, 0, 1)
HOLDS_CHEST = (1, 0, 2)
CHEST_CART = placed_key(START, CHEST_MINECART)


def _holds_layout(data_version, *, hopper=True):
    """A chest cart of five ingots resting on a rail over a hopper that
    feeds a chest; with no ``hopper``, stone in its place."""
    cells = {(0, 1, 1): STONE, START: RAIL_X, (2, 1, 1): STONE, HOLDS_CHEST: CHEST}
    held = {HOLDS_CHEST: Contents.chest()}
    if hopper:
        cells[HOLDS_HOPPER] = HOPPER_SOUTH
        held[HOLDS_HOPPER] = Contents.hopper(cooldown=0)
    return _layout(HOLDS_SIZE, cells, data_version, block_entities=held,
                   entities={START: Occupant.minecart("chest", (Stack(INGOT, 5),))})


def entity_holds() -> Scenario:
    return Scenario("holds", (
        Holds(HOLDS_CHEST, INGOT, 5, within=200, since="step", name="in_chest"),
        Holds(None, INGOT, 0, entity=CHEST_CART),
    ))


#: A coasting cart: the spike's X10 ``coast`` cut to 24, boosters at x 3
#: and 4, plain rail to x 21 and a stone at x 22; the cart stops near x 17.
COAST_SIZE = (24, 4, 3)
#: The twin: every rail a booster between two stones, so the cart runs to
#: and fro and never reads still twice running.
SHUTTLE_SIZE = (10, 4, 3)


def _coast_layout(data_version):
    return _layout(COAST_SIZE, _line(COAST_SIZE[0], boosts=(3, 4)), data_version,
                   entities=_cart())


def _shuttle_layout(data_version):
    cells = _line(SHUTTLE_SIZE[0], start=BOOST, boosts=range(2, SHUTTLE_SIZE[0] - 2))
    cells[(1, 0, 1)] = REDSTONE
    return _layout(SHUTTLE_SIZE, cells, data_version, entities=_cart())


def still_entities() -> Scenario:
    """A plain still holds at once, while the cart coasts; a still over
    carts only once it rests."""
    return Scenario("still", (
        Press(BUTTON_AT),
        Still(timeout=40, name="blocks"),
        Still(timeout=600, name="cart", entities=(MINECART,)),
    ))


#: escape: a line ending against a stone inside the box; its twin runs off
#: the box's east edge at speed.
ESCAPE_SIZE = (14, 4, 3)


def _escape_layout(data_version, *, leaves=False):
    if leaves:
        cells = _line(ESCAPE_SIZE[0], boosts=(3, 10, 11), end=False)
    else:
        cells = _line(ESCAPE_SIZE[0], boosts=(3,))
    return _layout(ESCAPE_SIZE, cells, data_version, entities=_cart())


#: Where escape's cart comes to rest: the far end of its line, x 4 on,
#: which it cannot be in at the press. A box round the start would hold at
#: once, in the press's own call, before the cart had moved.
ESCAPE_END = ((4, 0, 0), (ESCAPE_SIZE[0] - 1, ESCAPE_SIZE[1] - 1, ESCAPE_SIZE[2] - 1))


def escape() -> Scenario:
    """The cart rides its line and rests at the far end. The wait comes
    first, so the cart is asked once it has ridden, never at the press."""
    return Scenario("escape", (
        Press(BUTTON_AT),
        Wait(200),
        Present(MINECART, *ESCAPE_END, {"key": CART, "resting": True}, count=1,
                within=400, name="rests"),
    ))


def escape_twin() -> Scenario:
    """What every copy passes but gate 9: the cart left the claim."""
    low, high = _box(ESCAPE_SIZE)
    return Scenario("escape", (
        Press(BUTTON_AT),
        Wait(200),
        Entities("left", MINECART, low, high),
    ), Plan(trips=("escaped",)))


#: discard_reach: a line that leaves the box slowly, its cart resting on
#: the ground within the reach east of it.
REACH_SIZE = (14, 4, 3)
REACH = 8
#: The box past the layout the cart comes to rest in: from x 10 to the
#: reach, down to the ground one under the layout's floor.
REACH_LOW = (10, -1, 0)
REACH_HIGH = (REACH_SIZE[0] + REACH, 2, 2)


def _reach_layout(data_version):
    return _layout(REACH_SIZE, _line(REACH_SIZE[0], boosts=(3, 4), end=False),
                   data_version, entities=_cart())


def discard_reach() -> Scenario:
    return Scenario("reach", (
        Press(BUTTON_AT),
        Present(MINECART, REACH_LOW, REACH_HIGH, {"key": CART, "resting": True},
                count=1, within=400, name="rests"),
        Discard(MINECART, REACH_LOW, REACH_HIGH),
        Present(MINECART, REACH_LOW, REACH_HIGH, count=0),
    ), Plan(reach=REACH))


# --------------------------------------------------------------- mobs

PEN_SIZE = (5, 3, 5)
PEN_CELL = (2, 1, 2)
PIG = "minecraft:pig"
ZOMBIE = "minecraft:zombie"
#: A zombie the game finalizes (a spawner's, a natural one, a zombified
#: piglin) may come as a baby riding a chicken it makes for it
#: (``Zombie.finalizeSpawn``, offsets 208-290, javap 26.4: a baby at 0.05,
#: then 0.05 to ride a chicken near and 0.05 to make one), a fresh entity
#: no step keys, so each case that lets the game make zombies leaves it.
CHICKEN = "minecraft:chicken"
VILLAGER = "minecraft:villager"


def _ring(size, block, heights):
    """``block`` round the edge of a layout's plan at each of ``heights``."""
    width, _, length = size
    return {(x, y, z): block for y in heights for x in range(width) for z in range(length)
            if x in (0, width - 1) or z in (0, length - 1)}


def _pen_layout(data_version, *, marker=None):
    return _layout(PEN_SIZE, _ring(PEN_SIZE, BRICKS, (1, 2)), data_version, marker=marker)


def entity_count(*, pigs=3) -> Scenario:
    """Three pigs, one a piglet, with no goals: counted by id, by category
    and as babies."""
    low, high = (1, 1, 1), (3, 2, 3)
    return Scenario("count", (
        Spawn("pigs", PEN_CELL, '{id:"minecraft:pig"}', count=pigs - 1, free_will=False),
        Spawn("piglet", PEN_CELL, '{id:"minecraft:pig",Age:-24000}', free_will=False),
        Present(PIG, low, high, count=3, within=20, name="by_id"),
        Present("category:creature", low, high, count=3),
        Present(PIG, low, high, {"baby": True}, count=1),
    ))


HOVER_SIZE = (5, 6, 5)
FALLER, HOVERER = (1, 3, 2), (3, 3, 2)


def _hover_layout(data_version, *, marker=None):
    return _layout(HOVER_SIZE, {}, data_version, marker=marker)


def free_will(*, swapped=False) -> Scenario:
    """A pig with no goals falls to the floor; a pig with no AI hangs
    where it was made (X6). ``swapped``: each spawned as the other is."""
    goalless = ("faller", HOVERER if swapped else FALLER)
    frozen = ("hoverer", FALLER if swapped else HOVERER)
    floor = (FALLER[0], 1, FALLER[2])
    return Scenario("free_will", (
        Spawn(goalless[0], goalless[1], '{id:"minecraft:pig"}', free_will=False),
        Spawn(frozen[0], frozen[1], '{id:"minecraft:pig",NoAI:1b}'),
        Present(PIG, floor, floor, {"key": "spawned:faller"}, count=1, within=40,
                name="fell"),
        Wait(200),
        Present(PIG, HOVERER, HOVERER, {"key": "spawned:hoverer"}, count=1),
    ))


ROOM_SIZE = (5, 4, 5)
ROOM_CELL = (2, 1, 2)


def _room_layout(data_version, *, marker=None):
    """A closed cell of stone bricks two high under a roof, at (2, 1, 2)."""
    cells = {(x, y, z): BRICKS for x in range(1, 4) for y in range(1, 4)
             for z in range(1, 4)}
    cells[ROOM_CELL] = "minecraft:air"
    cells[(2, 2, 2)] = "minecraft:air"
    return _layout(ROOM_SIZE, cells, data_version, marker=marker)


def spawn(*, baby=True) -> Scenario:
    """A persistent baby zombie read back: found by a value, a bound and a
    tag it must not have."""
    tag = ("{id:\"minecraft:zombie\",IsBaby:1b,PersistenceRequired:1b}" if baby
           else "{id:\"minecraft:zombie\",PersistenceRequired:1b}")
    return Scenario("spawn", (
        Spawn("zombie", ROOM_CELL, tag, free_will=False),
        Present(ZOMBIE, ROOM_CELL, (2, 2, 2),
                {"key": "spawned:zombie",
                 "nbt": {"IsBaby": 1, "Health": {"at_least": 1},
                         "CustomName": {"present": False}}},
                count=1, within=20, name="read_back"),
    ))


STALL_SIZE = (3, 3, 3)
STALL_CELL = (1, 1, 1)
LAST_SLEPT = "Brain.memories.minecraft:last_slept.value"
_VILLAGER_TAG = ('{id:"minecraft:villager",VillagerData:{profession:"minecraft:none",'
                 'level:1,type:"minecraft:plains"},'
                 'Brain:{memories:{"minecraft:last_slept":{value:0L}}}}')


def _stall_layout(data_version, *, marker=None):
    return _layout(STALL_SIZE, _ring(STALL_SIZE, BRICKS, (1, 2)), data_version,
                   marker=marker)


def spawn_rebase(*, rebase=True) -> Scenario:
    """A villager whose ``last_slept`` is rebased reads the game time it
    was spawned at; with no rebase, the 0 it was written with."""
    return Scenario("rebase", (
        Spawn("villager", STALL_CELL, _VILLAGER_TAG, free_will=False,
              rebase={"time": [LAST_SLEPT]} if rebase else None),
        Present(VILLAGER, STALL_CELL, STALL_CELL,
                {"key": "spawned:villager", "nbt": {LAST_SLEPT: {"at_least": 1}}},
                count=1, within=20, name="rebased"),
    ))


#: brain_read: a villager penned at (2, 1, 1), a zombie with no AI in a
#: roofed cell at (2, 1, 4), and between them at eye height an open slot
#: one cell high and two long, (2, 2, 2) and (2, 2, 3) (X2: glass collides,
#: so the villager sees through air alone).
WATCH_SIZE = (5, 4, 7)
WATCHER, HOSTILE = (2, 1, 1), (2, 1, 4)
SLOT = ((2, 2, 2), (2, 2, 3))


def _watch_layout(data_version, *, glazed=False):
    cells = {(x, y, z): BRICKS for x in range(1, 4) for y in range(1, 4)
             for z in range(0, 6)}
    for cell in (WATCHER, (2, 2, 1), *SLOT, HOSTILE, (2, 2, 4)):
        cells[cell] = "minecraft:air"
    if glazed:
        cells[SLOT[0]] = GLASS
    return _layout(WATCH_SIZE, cells, data_version)


def brain_read() -> Scenario:
    """The villager's live brain followed: ``nearest_hostile`` and the
    ``panic`` flag, every 5 ticks for 100, each on in some row (X2: a
    villager that sees a hostile knows it and panics). The twin, the slot
    glazed, sees nothing, so neither comes on and its follow fails."""
    return Scenario("brain", (
        Spawn("zombie", HOSTILE, '{id:"minecraft:zombie",NoAI:1b,PersistenceRequired:1b}'),
        Spawn("villager", WATCHER, '{id:"minecraft:villager",VillagerData:{profession:'
                                   '"minecraft:none",level:1,type:"minecraft:plains"}}'),
        Follow("watch", "spawned:villager", 5, 100, brain=("minecraft:nearest_hostile",),
               flags=("panic",), expect={"minecraft:nearest_hostile": True, "panic": True}),
    ))


# --------------------------------------------------------------- blocks

#: count_range: nether wart on soul sand, a piston west of it fed by a
#: lever beside it, the arm carrying the drops into a gutter of soul sand,
#: and a hopper under each soul sand feeding one chest. Glass rings the
#: two cells and caps them: a drop pops up to about 0.4 over its cell's
#: top, which would let one come down on a ring's top, short of a hopper.
HARVEST_SIZE = (4, 5, 3)
HARVEST_LEVER = (0, 3, 0)
HARVEST_CHEST = (2, 1, 2)


def _harvest_layout(data_version, *, age=3):
    cells = {(0, 1, 0): STONE, (0, 2, 0): STONE, HARVEST_LEVER: LEVER,
             (0, 1, 1): STONE, (0, 2, 1): STONE, (0, 3, 1): PISTON_EAST,
             (1, 1, 1): HOPPER_EAST, (2, 1, 1): HOPPER_SOUTH, HARVEST_CHEST: CHEST,
             (1, 2, 1): SOUL_SAND, (2, 2, 1): SOUL_SAND,
             (1, 3, 1): f"minecraft:nether_wart[age={age}]",
             (1, 3, 0): GLASS, (2, 3, 0): GLASS, (1, 3, 2): GLASS, (2, 3, 2): GLASS,
             (3, 3, 1): GLASS, (1, 4, 1): GLASS, (2, 4, 1): GLASS}
    held = {(1, 1, 1): Contents.hopper(cooldown=0), (2, 1, 1): Contents.hopper(cooldown=0),
            HARVEST_CHEST: Contents.chest()}
    return _layout(HARVEST_SIZE, cells, data_version, block_entities=held)


def count_range() -> Scenario:
    """Ripe wart drops 2 to 4: the chest is held to that range."""
    return Scenario("harvest", (
        Wake(),
        Use(HARVEST_LEVER),
        Holds(HARVEST_CHEST, WART, at_least=2, at_most=4, within=200, name="in_chest"),
    ))


GROW_SIZE = (3, 2, 3)
WART_AT = (1, 1, 1)


def _grow_layout(data_version, *, marker=None):
    return _layout(GROW_SIZE, {(1, 0, 1): SOUL_SAND, WART_AT: "minecraft:nether_wart[age=0]"},
                   data_version, marker=marker)


def grow_until_state(*, until=3) -> Scenario:
    """Wart grown until it reads ``age=until``, then left 40 ticks: it is
    ripe and does not move (the twin stops at 2 and expects 3).

    The ripe wart is asked within the growth's 1200 ticks, as
    ``bench.random_tick`` asks its stem: a ``Grow`` ticks its box only from
    the tick after its step, so an ``Expect`` with no window, read in that
    step's own tick, finds the wart as laid, at age 0 (the pilot's
    ``P-bench``, where the case failed so in every copy). The twin's growth
    stops at 2, and the bench's ``random_tick_speed`` is 0, so it stands at
    2 past the window."""
    return Scenario("grow", (
        Wake(),
        Grow(WART_AT, WART_AT, 1200, until=(WART_AT, WART, {"age": str(until)})),
        Expect(WART_AT, {"age": "3"}, block=WART, within=1200, name="ripe"),
        Snapshot("grown"),
        Wait(40),
        Unchanged("grown"),
    ))


#: window: five hoppers in a line east into a chest; 64 ingots put into
#: the first reach the chest about 533 ticks after the put.
WINDOW_SIZE = (6, 2, 3)
WINDOW_FIRST = (0, 1, 1)
WINDOW_CHEST = (5, 1, 1)


def _window_layout(data_version, *, marker=None):
    cells = {(x, 1, 1): HOPPER_EAST for x in range(5)}
    cells[WINDOW_CHEST] = CHEST
    held = {(x, 1, 1): Contents.hopper(cooldown=0) for x in range(5)}
    held[WINDOW_CHEST] = Contents.chest()
    return _layout(WINDOW_SIZE, cells, data_version, marker=marker, block_entities=held)


def window(*, since="step") -> Scenario:
    """A window counted from its own step: 60 ticks from the step, 500
    after the put; counted from the put (the twin) it was over 440 ago."""
    return Scenario("window", (
        Wake(),
        Put(WINDOW_FIRST, INGOT, 64),
        Wait(500),
        Holds(WINDOW_CHEST, INGOT, 64, within=60, since=since, name="all_in"),
    ))


# --------------------------------------------------------------- TNT

#: discard and fuse_guard: a TNT block and a floor lever beside it in a
#: shell of obsidian 5 by 4 by 5 (X8 a, b).
CHARGE_SIZE = (5, 4, 5)
CHARGE_TNT = (2, 1, 2)
CHARGE_LEVER = (2, 1, 1)
INSIDE = ((1, 1, 1), (3, 2, 3))
PRIMED = "minecraft:tnt"


def _charge_layout(data_version, *, charge=True, marker=STONE):
    cells = {CHARGE_LEVER: LEVER, CHARGE_TNT: TNT if charge else STONE}
    return _layout(CHARGE_SIZE, cells, data_version, shell=OBSIDIAN, marker=marker)


def _primed_steps():
    return (Use(CHARGE_LEVER),
            Present(PRIMED, *INSIDE, {"nbt": {"fuse": {"at_most": 79}}}, count=1,
                    within=5, name="primed"),
            Snapshot("primed"))


def discard() -> Scenario:
    """The lever primes the charge: one primed TNT, its fuse under 80,
    discarded at once, and the box unchanged 200 ticks on (X8 a)."""
    return Scenario("discard", (
        *_primed_steps(),
        Wait(10),
        Discard(PRIMED, *INSIDE),
        Present(PRIMED, *INSIDE, count=0),
        Wait(190),
        Unchanged("primed", name="standing"),
    ), Plan(explosive=True))


def fuse_guard() -> Scenario:
    """The same, never discarded: the driver's fuse guard takes the TNT at
    fuse 10 and every block stands. It fails by gate 9 alone (X8 b)."""
    return Scenario("fuse_guard", (
        *_primed_steps(),
        Wait(200),
        Unchanged("primed", name="standing"),
    ), Plan(explosive=True, trips=("fuse_guard",)))


#: tnt_duplication: the spike's ``dup.floor_fan`` (X8 d), moved one cell
#: east and south into a shell of obsidian 8 by 6 by 6.
DUP_SIZE = (8, 6, 6)
DUP_LEVER = (1, 1, 3)
DUP_TNT = (4, 2, 2)
DUP_MOVED = (5, 2, 2)
DUP_INSIDE = ((1, 1, 1), (6, 4, 4))


def _dup_layout(data_version, *, charge=True):
    cells = {DUP_LEVER: LEVER, (2, 1, 3): PISTON_EAST, (3, 1, 3): STONE,
             (4, 1, 3): SLIME, (4, 1, 2): SLIME, DUP_TNT: TNT if charge else STONE,
             (4, 2, 3): FAN, (4, 3, 2): REDSTONE}
    return _layout(DUP_SIZE, cells, data_version, shell=OBSIDIAN)


def tnt_duplication() -> Scenario:
    """One stroke: one primed TNT, the block still aboard the slime a cell
    east; the primed one discarded. Never woken: the TNT stands beside a
    block of redstone, and a wake would prime it."""
    return Scenario("duplicate", (
        Use(DUP_LEVER),
        Wait(6),
        Present(PRIMED, *DUP_INSIDE, count=1, name="primed"),
        Expect(DUP_MOVED, block="minecraft:tnt"),
        Wait(4),
        Discard(PRIMED, *DUP_INSIDE),
        Present(PRIMED, *DUP_INSIDE, count=0),
        Still(timeout=40),
    ), Plan(explosive=True))


# --------------------------------------------------------------- the player

#: player_near: a cage of stone 9 by 6 by 9, hollow from (1, 1, 1) to (7,
#: 4, 7), roofed and dark, on a floor that runs on east to where the player
#: stands. The spawner is placed at (4, 1, 4) and handed its zombie by a
#: spawn egg used on its top from the floor under it: a layout cannot hold
#: a spawner's block entity, which no contents value writes, and a fresh
#: spawner spawns nothing. Its defaults are X3's (a first spawn 20 ticks
#: on, four a time, six at most, a player within 16).
SPAWNER_AT = (4, 1, 4)
CAGE_INSIDE = ((1, 1, 1), (7, 4, 7))
#: Where the player stands: 8 east of the spawner, and in the twin 20, past
#: the spawner's 16.
NEAR_STAND, FAR_STAND = (12, 1, 4), (24, 1, 4)
ZOMBIE_EGG = "minecraft:zombie_spawn_egg"


def _cage_layout(data_version, *, far=False):
    width = FAR_STAND[0] + 1 if far else NEAR_STAND[0] + 1
    cells = {(x, y, z): STONE for x in range(9) for y in range(1, 6) for z in range(9)
             if not (1 <= x <= 7 and 1 <= y <= 4 and 1 <= z <= 7)}
    return _layout((width, 6, 9), cells, data_version)


def player_near(*, stand=NEAR_STAND) -> Scenario:
    """A zombie spawner runs only within 16 of a player (X3): with the
    player 8 off, a zombie within 400 ticks; 20 off (the twin), none."""
    return Scenario("near", (
        Stand(stand),
        Place(SPAWNER_AT, "minecraft:spawner"),
        UseItem((SPAWNER_AT[0], 0, SPAWNER_AT[2]), ZOMBIE_EGG, face="up"),
        Present(ZOMBIE, *CAGE_INSIDE, at_least=1, within=400, name="spawned"),
    ), Plan(leaves=(ZOMBIE, CHICKEN)))


#: mob_alone: spawn's room (a closed cell two high at (2, 1, 2)), marked
#: apart from it; in the twin a player stands 140 east of the zombie.
ALONE_REACH = 144
ALONE_STAND = (ROOM_CELL[0] + 140, 1, ROOM_CELL[2])
_ALONE_TAG = '{id:"minecraft:zombie",NoAI:1b}'


def mob_alone() -> Scenario:
    """A plain zombie, NoAI and not persistent, in a case that stands no
    player: still there 200 ticks on. It holds only while the planner
    keeps it out of every batch that stands a player (the design's 1.3)."""
    return Scenario("alone", (
        Spawn("zombie", ROOM_CELL, _ALONE_TAG),
        Wait(200),
        Present(ZOMBIE, ROOM_CELL, (2, 2, 2), {"key": "spawned:zombie"}, count=1,
                name="at_200"),
    ))


def mob_alone_twin() -> Scenario:
    """The game's rule the batching guards against: a player 140 off, past
    a monster's 128, and the zombie is discarded within 5 ticks, so it is
    not there at 200."""
    return Scenario("alone", (
        Stand(ALONE_STAND),
        Spawn("zombie", ROOM_CELL, _ALONE_TAG),
        Present(ZOMBIE, ROOM_CELL, (2, 2, 2), count=0, within=5, name="gone"),
        Wait(200),
        Present(ZOMBIE, ROOM_CELL, (2, 2, 2), {"key": "spawned:zombie"}, count=1,
                name="at_200"),
    ), Plan(reach=ALONE_REACH))


#: player_hurt: X3's pen, 7 by 5 by 7 of stone hollow from (1, 1, 1) to (5,
#: 3, 5) and roofed, on a floor 9 long; the player stands outside it at (3,
#: 1, 8).
HURT_SIZE = (7, 5, 9)
PEN_INSIDE = ((1, 1, 1), (5, 3, 5))
PEN_BOX = ((0, 0, 0), (6, 4, 6))
HURT_STAND = (3, 1, 8)
ORB = "minecraft:experience_orb"
ITEM = "minecraft:item"


def _hurt_layout(data_version, *, marker=None):
    cells = {(x, y, z): STONE for x in range(7) for y in range(1, 5) for z in range(7)
             if not (1 <= x <= 5 and 1 <= y <= 3 and 1 <= z <= 5)}
    return _layout(HURT_SIZE, cells, data_version, marker=marker)


def player_hurt(*, by="player") -> Scenario:
    """A zombie killed by the player drops experience (X3: 5 a zombie); one
    killed by a fall (the twin) drops none."""
    return Scenario("hurt", (
        Stand(HURT_STAND),
        Spawn("zombie", (3, 1, 3), '{id:"minecraft:zombie",PersistenceRequired:1b}',
              free_will=False),
        Hurt(ZOMBIE, *PEN_INSIDE, 100, by=by),
        Present(ORB, *PEN_BOX, at_least=1, within=60, name="orbs"),
    ), Plan(leaves=(ITEM, ORB)))


#: player_use and player_bucket: X10's ``bench3``, cut in two. A sapling is
#: used on the dirt at (1, 0, 2), and a minecart on the rail at (4, 1, 2)
#: from the floor under it; the clicked cell is ``at`` moved one by the
#: face (X10). The twin: stone for the dirt, and no rail.
USE_SIZE = (6, 3, 5)
SAPLING_AT = (1, 1, 2)
RAIL_AT = (4, 1, 2)
RAIL_Z = "minecraft:rail[shape=north_south,waterlogged=false]"


def _use_layout(data_version, *, bare=False):
    cells = {} if bare else {(1, 0, 2): "minecraft:dirt", RAIL_AT: RAIL_Z}
    return _layout(USE_SIZE, cells, data_version)


def player_use() -> Scenario:
    """A sapling used on dirt stands; a minecart used on a rail is there."""
    return Scenario("use", (
        Stand((3, 1, 4)),
        UseItem((SAPLING_AT[0], 0, SAPLING_AT[2]), "minecraft:oak_sapling", face="up"),
        UseItem((RAIL_AT[0], 0, RAIL_AT[2]), MINECART, face="up"),
        Expect(SAPLING_AT, block="minecraft:oak_sapling", name="sapling"),
        Present(MINECART, RAIL_AT, RAIL_AT, count=1, name="cart"),
    ))


#: player_bucket: a stone cup round (2, 1, 2), its floor the stone course;
#: the bucket used with no face, the player stood at the floor cell under
#: the cup and looking at it (X10).
BUCKET_SIZE = (5, 3, 5)
CUP = (2, 1, 2)


def _bucket_layout(data_version, *, marker=None):
    cells = {(1, 1, 2): STONE, (3, 1, 2): STONE, (2, 1, 1): STONE, (2, 1, 3): STONE}
    return _layout(BUCKET_SIZE, cells, data_version, marker=marker)


def player_bucket(*, item="minecraft:water_bucket") -> Scenario:
    """A water bucket used at the cup leaves a source in it; an empty
    bucket (the twin's empty hand) leaves none."""
    return Scenario("bucket", (
        Stand((4, 1, 4)),
        UseItem((CUP[0], 0, CUP[2]), item),
        Read("water", CUP, fluid=True, expect={"fluid.source": True}),
    ))


#: player_ride: two of X10's coast lines side by side, z 1 and z 3, each
#: from a button and a stop rail at x 1 by boosters at x 3 and 4 to a stone
#: at x 46. The player rides the cart on z 1; the cart on z 3 runs empty.
#: Ridden, a cart loses 0.3% a tick on plain rail; empty, 4% (X10).
RIDE_SIZE = (48, 4, 5)
RIDE_REACH = 8
RIDDEN, EMPTY = placed_key((1, 1, 1), MINECART), placed_key((1, 1, 3), MINECART)


def _ride_layout(data_version):
    cells = {}
    for z in (1, 3):
        cells.update({(0, 1, z): STONE, (0, 2, z): BUTTON, (1, 1, z): STOP,
                      (46, 1, z): STONE})
        for x in range(2, 46):
            cells[(x, 1, z)] = RAIL_X
        for x in (3, 4):
            cells[(x, 1, z)] = BOOST
            cells[(x, 0, z)] = REDSTONE
    return _layout(RIDE_SIZE, cells, data_version,
                   entities={(1, 1, 1): Occupant.minecart(), (1, 1, 3): Occupant.minecart()})


def player_ride() -> Scenario:
    """Both carts sent at once: the ridden one rests at the far end, the
    empty one well short of it (X10: x 45 against x 17)."""
    return Scenario("ride", (
        Stand((1, 1, 2)),
        Ride(RIDDEN),
        Press((0, 2, 1)),
        Press((0, 2, 3)),
        Present(MINECART, (30, 1, 1), (47, 2, 1), {"key": RIDDEN, "resting": True},
                count=1, within=600, name="ridden_rests"),
        Present(MINECART, (6, 1, 3), (29, 2, 3), {"key": EMPTY, "resting": True},
                count=1, within=600, name="empty_rests"),
    ), Plan(reach=RIDE_REACH))


#: player_effect: an effect given the player, read at once and 100 ticks
#: on, its duration the same: a stood player is never ticked.
EFFECT = "minecraft:speed"
_EFFECT_READ = {f"player.effects.{EFFECT}.amplifier": 1,
                f"player.effects.{EFFECT}.duration": 1000}


def _plain_layout(size, data_version, *, marker=None):
    """A bare floor of ``size``: what a case that builds nothing stands on."""
    return _layout(size, {}, data_version, marker=marker)


def player_effect(*, given=True) -> Scenario:
    steps = [Stand((1, 1, 1))]
    if given:
        steps.append(Effect(EFFECT, 1000, amplifier=1))
    steps += [Read("given", player=True, expect=_EFFECT_READ),
              Wait(100),
              Read("later", player=True, expect=_EFFECT_READ)]
    return Scenario("effect", tuple(steps))


#: raid: X13's hamlet, a room of stone bricks 9 by 4 by 7 with three beds
#: facing north, heads at z 1; the villagers spawned at z 4 claim them. The
#: player stands south of it, the raid begun at the middle bed.
RAID_SIZE = (9, 5, 10)
#: The most a raid's wave cooldown runs (``Raid``'s constructor and the
#: wave's own, ``sipush 300``, javap 26.4).
RAID_COOLDOWN = 300
#: How far inside its claim the farthest spawn a raid can choose stays, a
#: step's room for the wave's first moves.
RAID_ROOM = 8
#: The reach that holds every spawn a raid can choose for its wave
#: (:func:`raid_spawn_offsets`) round any cell of the hamlet's floor, the
#: center wherever it settles, :data:`RAID_ROOM` inside the box
#: ``Present`` counts in, which is the claim less its margin. P-spike ran
#: at 96: the wave was put 98 blocks out with room for 6 more, in the
#: copy's forced chunks past its claim, so the raiders' wait was met six
#: ticks late with one of them, and the sweep, reading the claim alone,
#: took two and saw none of the rest.
RAID_REACH = 110


def raid_spawn_offsets(cooldown: int = RAID_COOLDOWN) -> tuple:
    """The least and the most a raid's wave spawn lies from its center on
    either horizontal axis, over every cooldown from ``cooldown`` down to 0,
    as ``Raid.findRandomSpawnPos`` works it (javap 26.4): ``f = 0.22 *
    (cooldown / 20) - 0.24`` in float, the integer division first, then
    ``floor(cos(a) * 32 * f) + nextInt(3) * floor(f)`` (``sin`` for z), so
    from ``floor(-32 |f|)`` to ``floor(32 |f|) + 2 floor(f)`` where ``f``
    is above 0, and ``-2`` more below where it is not. At 300 that is -98
    to 103: 97.92 blocks out, and 0, 3 or 6 more. The spot must only be
    entity-ticking with its chunks loaded 10 round, so with no player in
    the level any forced chunk will do."""
    import math
    import struct

    def f32(x):
        return struct.unpack("<f", struct.pack("<f", x))[0]

    low = high = 0
    for i in range(cooldown // 20 + 1):
        f = f32(f32(f32(0.22) * i) - f32(0.24))
        out = f32(32.0 * abs(f))
        step = math.floor(f)
        low = min(low, math.floor(-out) + min(0, 2 * step))
        high = max(high, math.floor(out) + max(0, 2 * step))
    return low, high
BED_HEADS = ((2, 1, 1), (4, 1, 1), (6, 1, 1))
HAMLET_VILLAGERS = ((2, 1, 4), (4, 1, 4), (6, 1, 4))
HOME = "Brain.memories.minecraft:home"
RAIDERS = "#minecraft:raiders"
_PLAIN_VILLAGER = ('{id:"minecraft:villager",VillagerData:{profession:"minecraft:none",'
                   'level:1,type:"minecraft:plains"}}')


def _hamlet_layout(data_version, *, marker=None):
    cells = {(x, y, z): BRICKS for x in range(9) for y in range(1, 5) for z in range(7)
             if not (1 <= x <= 7 and 1 <= y <= 3 and 1 <= z <= 5)}
    for x, y, z in BED_HEADS:
        cells[(x, y, z)] = "minecraft:red_bed[facing=north,occupied=false,part=head]"
        cells[(x, y, z + 1)] = "minecraft:red_bed[facing=north,occupied=false,part=foot]"
    return _layout(RAID_SIZE, cells, data_version, marker=marker)


def _reach_box(size, reach):
    """The box a plan's reach lets an entity step name round ``size``."""
    width, height, length = size
    return ((-reach, -min(reach, 4), -reach),
            (width - 1 + reach, height - 1 + reach, length - 1 + reach))


def raid(*, villagers=True) -> Scenario:
    """Three villagers claim the beds; the player, given the raid omen,
    starts a raid at the middle bed, and raiders come within 800 ticks
    (X13: from 400). Judged by the raiders, never by what ``raid``
    returned, which is a raid either way. The twin spawns no villager, so
    no bed is claimed, the beds are no village, and none come. The reach,
    :data:`RAID_REACH`, holds every spawn the wave can be given inside the
    box its raiders are counted in, so the whole wave is the sweep's."""
    steps = [Stand((4, 1, 12))]
    if villagers:
        steps += [Spawn(f"v{k}", cell, _PLAIN_VILLAGER)
                  for k, cell in enumerate(HAMLET_VILLAGERS)]
        steps.append(Present(VILLAGER, (1, 1, 1), (7, 3, 5),
                             {"nbt": {HOME: {"present": True}}}, at_least=3,
                             within=1200, name="homes"))
    steps += [Effect("minecraft:raid_omen", 12000),
              Raid((4, 1, 3)),
              # The rule's raid read finds the raid at once, active (X13:
              # an active raid, centered on the middle bed's head); the
              # twin's is recorded only, since a raid comes back with no
              # village too, and the row's twin fails on the raiders.
              Read("raid", (4, 1, 3), raid=True,
                   expect={"raid.active": True} if villagers else None),
              Present(RAIDERS, *_reach_box(RAID_SIZE, RAID_REACH), at_least=1,
                      within=800, name="raiders")]
    return Scenario("raid", tuple(steps), Plan(
        reach=RAID_REACH,
        leaves=(RAIDERS, "minecraft:arrow", "minecraft:iron_golem", ITEM)))


# --------------------------------------------------------------- the world

#: place: a lamp at (1, 1, 1), a block placed beside it at (2, 1, 1).
PLACE_SIZE = (4, 2, 3)
LAMP = "minecraft:redstone_lamp[lit=false]"


def _place_layout(data_version, *, marker=None):
    return _layout(PLACE_SIZE, {(1, 1, 1): LAMP}, data_version, marker=marker)


def place(*, state=REDSTONE) -> Scenario:
    """A block of redstone placed beside the lamp lights it; stone (the
    twin) does not."""
    return Scenario("place", (
        Place((2, 1, 1), state),
        Expect((1, 1, 1), {"lit": "true"}, within=4, name="lit"),
    ))


#: place_fluid: a channel one wide along x at z 1, walled at z 0 and z 2,
#: from its head at x 3 to a wall at x 12; behind the head wall, at x 2, a
#: pocket at x 1. Seven cells past the head, at x 10, the water is level 7,
#: and x 11 stays dry.
CHANNEL_SIZE = (13, 2, 3)
HEAD, POCKET = (3, 1, 1), (1, 1, 1)
SEVENTH = (10, 1, 1)
WATER = "minecraft:water[level=0]"


def _channel_layout(data_version, *, marker=None):
    cells = {(x, 1, z): STONE for x in range(13) for z in (0, 2)}
    cells.update({(0, 1, 1): STONE, (2, 1, 1): STONE, (12, 1, 1): STONE})
    return _layout(CHANNEL_SIZE, cells, data_version, marker=marker)


def place_fluid(*, at=HEAD) -> Scenario:
    """A source at the channel's head flows to level 7 at the seventh cell,
    and taken away leaves it dry. One source in a one-wide channel flows
    alike with conversion on or off, so this runs in ``bench``. The twin
    places the source in the pocket behind the head wall."""
    return Scenario("fluid", (
        Place(at, WATER),
        Still(timeout=200, name="flowed"),
        Expect(SEVENTH, {"level": "7"}, block="minecraft:water", name="seventh"),
        Read("seventh_fluid", SEVENTH, fluid=True,
             expect={"fluid.amount": 1, "fluid.source": False}),
        Place(at, "minecraft:air"),
        Still(timeout=200, name="dried"),
        Expect(SEVENTH, block="minecraft:air", name="dry"),
    ))


#: env_no_conversion: a trough of three cells over stone at z 1, x 1 to 3,
#: walled all round.
TROUGH_SIZE = (5, 2, 3)


def _trough_layout(data_version, *, marker=None):
    cells = {(x, 1, z): STONE for x in range(5) for z in (0, 2)}
    cells.update({(0, 1, 1): STONE, (4, 1, 1): STONE})
    return _layout(TROUGH_SIZE, cells, data_version, marker=marker)


def env_no_conversion(*, environment="no_conversion") -> Scenario:
    """A source placed at each end of the trough: with the game rule off
    the middle stays flowing; under the bench's own rules (the twin) two
    sources make a third there (``FlowingFluid.getNewLiquid``)."""
    return Scenario("conversion", (
        Place((1, 1, 1), WATER),
        Place((3, 1, 1), WATER),
        Still(timeout=100, name="settled"),
        Read("middle", (2, 1, 1), fluid=True, expect={"fluid.source": False}),
    ), Plan(environment=environment))


BIOME_SIZE = (4, 2, 4)
PLAINS = "minecraft:plains"


def biome(*, filled=True) -> Scenario:
    """The layout's box filled with plains reads plains; with no fill (the
    twin) it reads the bench world's desert."""
    steps = [Biome(PLAINS)] if filled else []
    steps.append(Read("biome", (1, 1, 1), biome=True, expect={"biome": PLAINS}))
    return Scenario("biome", tuple(steps))


#: biome_box: a fill over 63 by 10 by 63, 39,690 blocks, past the 32,768 a
#: fill may set at once, so the driver splits it; read at both ends.
BOX_SIZE = (6, 2, 6)
BOX_REACH = 32
BOX_LOW, BOX_HIGH = (-30, -4, -30), (32, 5, 32)


def biome_box(*, second=PLAINS) -> Scenario:
    """Each end of the box reads the fill; a second fill of the same biome
    sets nothing (``set: 0``, no fault) and both ends still read it. The
    twin's second fill is of another biome, which does set cells, so the
    ends read that."""
    return Scenario("box", (
        Biome(PLAINS, BOX_LOW, BOX_HIGH),
        Read("low_end", BOX_LOW, biome=True, expect={"biome": PLAINS}),
        Read("high_end", BOX_HIGH, biome=True, expect={"biome": PLAINS}),
        Biome(second, BOX_LOW, BOX_HIGH),
        Read("low_again", BOX_LOW, biome=True, expect={"biome": PLAINS}),
        Read("high_again", BOX_HIGH, biome=True, expect={"biome": PLAINS}),
    ), Plan(reach=BOX_REACH))


#: nether_copy: a floor lever at (0, 1, 1), a repeater at (1, 1, 1) and a
#: lamp at (2, 1, 1), on netherrack. No dust: a line holding dust is
#: positional, and only count_range and tnt_duplication are.
NETHER = "minecraft:the_nether"
NETHER_SIZE = (3, 2, 3)


def _nether_layout(data_version, *, turned=False):
    repeater = (f"minecraft:repeater[delay=1,facing={'east' if turned else 'west'},"
                f"locked=false,powered=false]")
    return _layout(NETHER_SIZE, {(0, 1, 1): LEVER, (1, 1, 1): repeater, (2, 1, 1): LAMP},
                   data_version, floor="minecraft:netherrack")


def nether_copy() -> Scenario:
    """The lamp line run in the nether: the lamp lit after the lever and
    dark after it is thrown back. The twin's repeater faces the lamp."""
    return Scenario("nether", (
        Wake(),
        Use((0, 1, 1)),
        Expect((2, 1, 1), {"lit": "true"}, within=8, name="lit"),
        Use((0, 1, 1)),
        Expect((2, 1, 1), {"lit": "false"}, within=12, name="dark"),
    ), Plan(dimension=NETHER))


# --------------------------------------------------------------- environments

#: env_night_spawn: X4's tower, 11 by 36 by 11: a dark room of stone from
#: (1, 32, 1) to (9, 34, 9), 31 over the player at (5, 1, 5); the surface
#: within the reach filled to mushroom_fields, which spawns no monster, and
#: the room left its own biome.
TOWER_SIZE = (11, 36, 11)
TOWER_ROOM = ((1, 32, 1), (9, 34, 9))
POST = (5, 1, 5)
NIGHT_REACH = 128
MONSTERS = "category:monster"
#: A bat, the ``ambient`` mob, spawns under ``night_spawn`` in the dark
#: within a copy's reach: the pilot's yields run, over ``_tower_layout``'s
#: tower at 6,000 ticks, tripped gate 9 on one (``left: minecraft:bat``) in
#: both its cases. The first monster ends this case, which may come before
#: any bat, but nothing makes a bat wait for it, so the case leaves one too.
BAT = "minecraft:bat"


def _tower_layout(data_version, *, marker=None):
    cells = {(x, y, z): STONE for x in range(11) for y in range(31, 36) for z in range(11)
             if not (1 <= x <= 9 and 32 <= y <= 34 and 1 <= z <= 9)}
    return _layout(TOWER_SIZE, cells, data_version, marker=marker)


def env_night_spawn(*, environment="night_spawn") -> Scenario:
    """A monster spawns in the dark room within 12,000 ticks at night (X4);
    under the bench's own rules (the twin), none. The wait for the first
    one is chance with a long tail: fifteen waits on H1 drivers ran 30 to
    1,212 ticks, mean 323, so 2,000 would lose about one copy in 500, and
    one vendoring run in fifty at that mean, while a case ends at its first
    monster and only the twin waits the window out."""
    width, _, length = TOWER_SIZE
    return Scenario("night", (
        Biome("minecraft:mushroom_fields", (-NIGHT_REACH, -3, -NIGHT_REACH),
              (width - 1 + NIGHT_REACH, 4, length - 1 + NIGHT_REACH)),
        Stand(POST),
        Present(MONSTERS, *TOWER_ROOM, at_least=1, within=12000, name="spawned"),
    ), Plan(environment=environment, reach=NIGHT_REACH, leaves=(MONSTERS, BAT, CHICKEN)))


#: env_turning and clock_wait: an inverted daylight detector at (1, 1, 1)
#: under the sky, a lamp beside it at (2, 1, 1). An inverted detector reads
#: above 0 from about 12040 to 23960, so the lamp is dark at 12000 and lit
#: by 18000.
CLOCK_SIZE = (4, 2, 3)
DETECTOR_AT, CLOCK_LAMP = (1, 1, 1), (2, 1, 1)
DETECTOR = "minecraft:daylight_detector[inverted=true,power=0]"


def _clock_layout(data_version, *, marker=None):
    return _layout(CLOCK_SIZE, {DETECTOR_AT: DETECTOR, CLOCK_LAMP: LAMP}, data_version,
                   marker=marker,
                   block_entities={DETECTOR_AT: Contents.empty("minecraft:daylight_detector")})


def env_turning(*, environment="turning") -> Scenario:
    """From 12000 a turning clock reaches night and the detector lights
    the lamp within 12,000 ticks; under the bench's own rules (the twin)
    the clock stands and the lamp stays dark."""
    return Scenario("turning", (
        SetTime(12000),
        Expect(CLOCK_LAMP, {"lit": "true"}, within=12000, name="lit"),
    ), Plan(environment=environment))


def clock_wait(*, environment="turning") -> Scenario:
    """From 12000, the wait for 18000 is not met at tick 0 (its measure
    none: X2 found a clock that ran on through the chunk wait meet every
    wait at once) and ends 6,000 ticks on, its event's detail stamped with
    the clock; the detector is then above 0, its lamp lit. Under the
    bench's own rules (the twin) the wait runs out and the lamp is dark."""
    return Scenario("clock", (
        SetTime(12000),
        AwaitClock(18000, 0, name="at_start"),
        AwaitClock(18000, 6200, name="dusk"),
        Expect(CLOCK_LAMP, {"lit": "true"}, name="lit"),
    ), Plan(environment=environment))


#: long_step: one wait of 100,000 ticks, the longest any committed bound
#: allowed was 72,000; 240,000 is the bound (the twin, a parser test).
LONG_SIZE = (2, 2, 2)
LONG_TICKS = 100000


def long_step() -> Scenario:
    return Scenario("long", (
        Wait(LONG_TICKS),
        Expect(MARKER, block=STONE, name="after"),
    ))


#: structure: X9's bridge, 9 by 6 by 9 on nether bricks, in the nether. The
#: biomes round it filled to the_void, which spawns nothing, so a monster
#: is the fortress start's; the player 30 south of the bridge.
BRIDGE_SIZE = (9, 6, 9)
BRIDGE_BOX = ((0, 0, 0), (8, 5, 8))
STRUCTURE_REACH = 176
STRUCTURE_STAND = (4, 1, 34)
WITHER_SKELETON = "minecraft:wither_skeleton"


def _bridge_layout(data_version, *, marker=None):
    return _layout(BRIDGE_SIZE, {}, data_version, floor="minecraft:nether_bricks",
                   marker=marker)


def structure(*, started=True) -> Scenario:
    """A fortress start laid over the bridge at run time: the monster list
    there names the fortress's mobs, and a wither skeleton spawns on it
    within 1,000 ticks (X9: in every window of 500). With no start (the
    twin), the void spawns nothing."""
    width, _, length = BRIDGE_SIZE
    steps = [Biome("minecraft:the_void", (-STRUCTURE_REACH, -5, -STRUCTURE_REACH),
                   (width - 1 + STRUCTURE_REACH, 13, length - 1 + STRUCTURE_REACH))]
    if started:
        steps.append(Structure("minecraft:fortress", *BRIDGE_BOX))
    # The rule's read holds the cell in the start's bounds (X9: true at the
    # bridge, false 16 off); the twin's is recorded only, so that the twin
    # fails where the row says, at the spawn.
    steps += [Read("mobs", (4, 1, 4), mobs="monster",
                   expect={"fortress_bounds": True} if started else None),
              Stand(STRUCTURE_STAND),
              Present(WITHER_SKELETON, *BRIDGE_BOX, at_least=1, within=1000,
                      name="wither_skeleton")]
    return Scenario("fortress", tuple(steps), Plan(
        environment="night_spawn", dimension=NETHER, reach=STRUCTURE_REACH,
        leaves=(MONSTERS, "minecraft:arrow", "minecraft:small_fireball", CHICKEN)))


#: format4_entities: a dispenser facing up at (1, 1, 1) holding four
#: rockets, a floor lever beside it at (0, 1, 1). The rocket it fires
#: leaves the box, an entity no step of format 4 names.
ROCKET = "minecraft:firework_rocket"
FIRING_SIZE = (3, 2, 3)
FIRING_AT, FIRING_LEVER = (1, 1, 1), (0, 1, 1)


def _firing_layout(data_version):
    return _layout(FIRING_SIZE, {FIRING_LEVER: LEVER,
                                 FIRING_AT: "minecraft:dispenser[facing=up,triggered=false]"},
                   data_version, block_entities={FIRING_AT: Contents.dispenser(
                       (Stack(ROCKET, 4),))})


def format4_entities() -> Scenario:
    """A scenario of format 4's steps and no plan, as FireworkShow's is: a
    snapshot at rest, the wake, the rest held; the lever fires one rocket
    out of the box; the lever back, and the blocks as at rest. It names no
    entity, so it derives none: gate 9's second clause is its check, and
    the pilot holds its record to the pristine driver's."""
    return Scenario("format4", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest", block_entities=True, name="awake"),
        Use(FIRING_LEVER),
        Expect(FIRING_AT, {"triggered": "true"}, within=2, name="armed"),
        Holds(FIRING_AT, ROCKET, 3, within=8, name="shot"),
        Wait(40),
        Use(FIRING_LEVER),
        Expect(FIRING_AT, {"triggered": "false"}, within=4, name="off"),
        Unchanged("rest", name="restored"),
    ))


# --------------------------------------------------------------- builds

def builds(data_version, plain) -> tuple:
    """``(rule, frames, build)`` for each case of this module, in the
    design's table order, each rule followed by its twin, less the rules
    :data:`HELD` names: ``plain(rule, layout, scenario, *, expect=,
    frames=)`` is ``_self_test_builds``' own, and ``layout()`` makes the
    layout only when the rule is built."""
    return tuple(entry for entry in _every_build(data_version, plain)
                 if _row(entry[0]) not in HELD)


def held_builds(data_version, plain) -> tuple:
    """The tuples :func:`builds` leaves out, made as it would make them."""
    return tuple(entry for entry in _every_build(data_version, plain)
                 if _row(entry[0]) in HELD)


def _row(rule) -> str:
    """The table's row a rule is: ``bench.x_twin`` is ``x``'s."""
    name = rule[len("bench."):]
    return name[:-len("_twin")] if name.endswith("_twin") else name


def _every_build(data_version, plain) -> tuple:
    """Every case of the table, held or not, in its order."""
    dv = data_version

    def case(rule, layout, scenario, expect="pass"):
        return plain(f"bench.{rule}", partial(layout, dv), scenario, expect=expect,
                     frames=SOUTH)

    def twin(rule, layout, scenario, expect="fail"):
        return case(f"{rule}_twin", layout, scenario, expect)

    return (
        case("entity_identity", _identity_layout, entity_identity()),
        twin("entity_identity", partial(_identity_layout, unpowered=True),
             entity_identity()),
        case("entities_snapshot", _snapshot_layout, entities_snapshot()),
        twin("entities_snapshot", partial(_snapshot_layout, live=True),
             entities_snapshot()),
        case("entity_count", _pen_layout, entity_count()),
        twin("entity_count", partial(_pen_layout, marker=MARKED), entity_count(pigs=2)),
        case("free_will", _hover_layout, free_will()),
        twin("free_will", partial(_hover_layout, marker=MARKED), free_will(swapped=True)),
        case("entity_holds", _holds_layout, entity_holds()),
        twin("entity_holds", partial(_holds_layout, hopper=False), entity_holds()),
        case("count_range", _harvest_layout, count_range()),
        twin("count_range", partial(_harvest_layout, age=2), count_range()),
        case("grow_until_state", _grow_layout, grow_until_state()),
        twin("grow_until_state", partial(_grow_layout, marker=MARKED),
             grow_until_state(until=2)),
        case("still_entities", _coast_layout, still_entities()),
        twin("still_entities", _shuttle_layout, still_entities()),
        case("spawn", _room_layout, spawn()),
        twin("spawn", partial(_room_layout, marker=MARKED), spawn(baby=False)),
        case("spawn_rebase", _stall_layout, spawn_rebase()),
        twin("spawn_rebase", partial(_stall_layout, marker=MARKED),
             spawn_rebase(rebase=False)),
        case("brain_read", _watch_layout, brain_read()),
        twin("brain_read", partial(_watch_layout, glazed=True), brain_read()),
        case("entity_sample", partial(_identity_layout, marker=MARKED), entity_sample()),
        twin("entity_sample", partial(_identity_layout, unpowered=True, marker=MARKED),
             entity_sample()),
        case("window", _window_layout, window()),
        twin("window", partial(_window_layout, marker=MARKED), window(since="stimulus")),
        case("discard", _charge_layout, discard()),
        twin("discard", partial(_charge_layout, charge=False), discard()),
        case("fuse_guard", partial(_charge_layout, marker=MARKED), fuse_guard(),
             expect="fail"),
        case("escape", _escape_layout, escape()),
        twin("escape", partial(_escape_layout, leaves=True), escape_twin()),
        case("discard_reach", _reach_layout, discard_reach()),
        case("tnt_duplication", _dup_layout, tnt_duplication()),
        twin("tnt_duplication", partial(_dup_layout, charge=False), tnt_duplication()),
        # The player, the world, the environments and the clock.
        case("player_near", _cage_layout, player_near()),
        twin("player_near", partial(_cage_layout, far=True), player_near(stand=FAR_STAND)),
        case("mob_alone", partial(_room_layout, marker=MARKED_2), mob_alone()),
        twin("mob_alone", partial(_room_layout, marker=MARKED_3), mob_alone_twin()),
        case("player_hurt", _hurt_layout, player_hurt()),
        twin("player_hurt", partial(_hurt_layout, marker=MARKED), player_hurt(by="fall")),
        case("player_use", _use_layout, player_use()),
        twin("player_use", partial(_use_layout, bare=True), player_use()),
        case("player_bucket", _bucket_layout, player_bucket()),
        twin("player_bucket", partial(_bucket_layout, marker=MARKED),
             player_bucket(item="minecraft:bucket")),
        case("player_ride", _ride_layout, player_ride()),
        case("player_effect", partial(_plain_layout, (3, 3, 3)), player_effect()),
        twin("player_effect", partial(_plain_layout, (3, 3, 3), marker=MARKED),
             player_effect(given=False)),
        case("raid", _hamlet_layout, raid()),
        twin("raid", partial(_hamlet_layout, marker=MARKED), raid(villagers=False)),
        case("place", _place_layout, place()),
        twin("place", partial(_place_layout, marker=MARKED), place(state=STONE)),
        case("place_fluid", _channel_layout, place_fluid()),
        twin("place_fluid", partial(_channel_layout, marker=MARKED),
             place_fluid(at=POCKET)),
        case("env_no_conversion", _trough_layout, env_no_conversion()),
        twin("env_no_conversion", partial(_trough_layout, marker=MARKED),
             env_no_conversion(environment="bench")),
        case("biome", partial(_plain_layout, BIOME_SIZE), biome()),
        twin("biome", partial(_plain_layout, BIOME_SIZE, marker=MARKED), biome(filled=False)),
        case("biome_box", partial(_plain_layout, BOX_SIZE), biome_box()),
        twin("biome_box", partial(_plain_layout, BOX_SIZE, marker=MARKED),
             biome_box(second="minecraft:desert")),
        case("nether_copy", _nether_layout, nether_copy()),
        twin("nether_copy", partial(_nether_layout, turned=True), nether_copy()),
        case("env_night_spawn", _tower_layout, env_night_spawn()),
        twin("env_night_spawn", partial(_tower_layout, marker=MARKED),
             env_night_spawn(environment="bench")),
        case("env_turning", _clock_layout, env_turning()),
        twin("env_turning", partial(_clock_layout, marker=MARKED),
             env_turning(environment="bench")),
        case("clock_wait", partial(_clock_layout, marker=MARKED_2), clock_wait()),
        twin("clock_wait", partial(_clock_layout, marker=MARKED_3),
             clock_wait(environment="bench")),
        case("long_step", partial(_plain_layout, LONG_SIZE), long_step()),
        case("structure", _bridge_layout, structure()),
        twin("structure", partial(_bridge_layout, marker=MARKED), structure(started=False)),
        case("format4_entities", _firing_layout, format4_entities()),
    )
