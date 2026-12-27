"""What a machine asks of the lava and the mobs round it: the box rule for
a :meth:`~.parts.Part.lava` source, :func:`lava_faults`; the spawner a
circuit needs where it stands, :func:`spawner_at`; and the entity types a
farm's catches may hold, :data:`MONSTERS`, and leaves about,
:data:`LEAVINGS`.

**Lava.** :func:`lava_faults` is the writer's box rule, judged over the plan
laid over the world. A circuit holds lava only as one still source,
``Part.lava``, and needs ``("box", cell)`` where it stands
(:attr:`~.circuit.Circuit.needs`). The machine writer judges that need at its
check 11, over the whole plan with its volume emptied, before anything is
written, and ``finish()`` judges it again over the world as it then stands; a
fault refuses the write whatever the proof, since what lava does is no signal a
verdict reads. The rule is group 14's facts 5 and 12 (javap 26.4.1):

* **closed.** Lava runs into a cell any fluid may enter that is no
  container (``block_facts``' ``enters``, a container taking water alone),
  so each of its four sides and the cell under it must be one lava cannot
  enter, and no cell over, beside or under it may hold water, which turns
  it to obsidian or cobblestone where they meet, and lava falling onto
  water makes stone (``LiquidBlock.shouldSpreadLiquid``). Over it lava
  does not run, so that cell is asked only whether it holds water. And
  where the cell under it is soul soil, no cell over it or on its four
  sides may be blue ice, which turns it to basalt (the same method): soul
  soil alone and blue ice alone are walls like any other.
* **nothing to light.** At its random tick (``LavaFluid.randomTick``, past
  ``canSpreadFireAround``) lava walks one or two steps, each a cell up and
  -1 to 1 across, and lights the first air it meets with a neighbor lava
  lights (``ignitedByLava``), the walk stopped by a block that blocks
  motion; or it tries three cells beside it at its own level, lighting the
  air over one that lava lights. Read here conservatively: every cell one
  up within one across and two up within two is taken as reached, whatever
  stands between, so the box asked is three across each way and three up
  -- each such cell that is air may have no neighbor lava lights. A block
  lava lights beside it at its own level with air over it, which the
  tick's other branch lights, is that: the air over it is one up within
  one across, a cell the walk is taken to reach.

Each cell is read as the game loads it, through the view handed in; one
that cannot be read is a fault, never taken for air or for a wall.

**A spawner.** A circuit names the cell a spawner must already stand in and
the kinds it may be of (:attr:`~.circuit.Circuit.spawners`), and needs
``("spawner", cell)`` there. No part lays one and nothing here writes one,
so a spawner is the world's: :func:`spawner_at` knows it by its block, off
a save or a plan laid over one, and says what mob it will try next, where
every try will be of that mob by that mob's own rule, or why that cannot be
said.

**Mobs.** The types are :mod:`.stock`'s, which spells every entity id a
machine file names. A circuit's catches (:attr:`~.circuit.Circuit.catches`)
are where its work brings monsters: one of :data:`MONSTERS` standing in a
catch, and one of :data:`LEAVINGS` about the machine, are a farm at work.

Reads only, and imports nothing of the writer.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from typing import NamedTuple

from ....nbt import NBTError, TagCompound, TagList, TagString
from ..._plan import PlanView
from ...block_facts import (block_entity_of, facts, holds_fluid, holds_water,
                            mechanics)
from ...errors import Refused
from ...iteminfo import check_entity
from .._common import _empty
from .stock import (ARROW, BAT, BOGGED, CAVE_SPIDER, CREEPER, DROWNED,
                    ENDERMAN, EXPERIENCE_ORB, FROSTBITE, HEN, HUSK,
                    ITEM_ENTITY, PARCHED, SKELETON, SLIME, SPIDER,
                    STRAY_SKELETON, SULFUR_CUBE, WITCH, ZOMBIE, ZOMBIE_HORSE,
                    ZOMBIE_VILLAGER)

__all__ = ["LEAVINGS", "MONSTERS", "Spawner", "lava_faults", "spawner_at",
           "unwalled"]

#: The entity types that may stand in a catch of a machine at work: what a
#: zombie's or a skeleton's spawner, or the overworld's dark, brings there,
#: and the chicken a baby zombie rides. They are every ``monster`` entry of
#: the overworld's biomes (26.4.1's ``worldgen/biome/``) but one, the
#: jungle's ocelot, which spawns on grass and leaves alone
#: (``Ocelot.checkSpawnObstruction``, javap 26.4.1). The camel a husk may
#: ride is left out too, since it wants 2.375 blocks of height, and so are
#: the mobs only a structure's own ground spawns, an outpost's pillagers
#: and a monument's guardians.
MONSTERS = (ZOMBIE, ZOMBIE_VILLAGER, HUSK, DROWNED, SKELETON, STRAY_SKELETON,
            BOGGED, PARCHED, CREEPER, SPIDER, CAVE_SPIDER, WITCH, ENDERMAN,
            SLIME, SULFUR_CUBE, FROSTBITE, ZOMBIE_HORSE, HEN)

#: The entity types a worked farm leaves about it: an item lying loose, an
#: arrow, an orb of experience, and the bat the dark brings.
LEAVINGS = (ITEM_ENTITY, ARROW, EXPERIENCE_ORB, BAT)

#: A mob spawner, by its block: the one name it is known by here, its block
#: entity's type being the generated facts' to say.
_SPAWNER = "minecraft:spawner"

#: How far across from itself a spawner that stores no ``SpawnRange`` puts
#: a mob (``BaseSpawner.load``, javap 26.4.1).
_SPAWN_RANGE = 4

#: The sides of a lava cell it runs into, as steps, in the order a fault
#: names them: its four sides, then under it.
_RUNS = (("north", (0, 0, -1)), ("south", (0, 0, 1)), ("west", (-1, 0, 0)),
         ("east", (1, 0, 0)), ("under", (0, -1, 0)))

#: The cells round a lava cell water may not stand in, as steps: over it,
#: its four sides and under it.
_WET = (("over", (0, 1, 0)),) + _RUNS

#: The cells round a lava cell blue ice may not stand in where soul soil
#: is under it, as steps: over it and its four sides, the cells
#: ``shouldSpreadLiquid`` reads as each of ``POSSIBLE_FLOW_DIRECTIONS``
#: turned round.
_ICED = (("over", (0, 1, 0)),) + _RUNS[:4]

_SOUL_SOIL = "minecraft:soul_soil"
_BLUE_ICE = "minecraft:blue_ice"

#: The six steps to a cell's neighbors, in the game's ``Direction`` order:
#: down, up, north, south, west, east.
_NEIGHBORS = ((0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (-1, 0, 0),
              (1, 0, 0))

#: The cells the random tick's walk reaches, as steps from the lava, taken
#: as reached whatever stands between (the conservative walk): one up
#: within one across, and two up within two, in ``(y, z, x)`` order.
_WALKED = tuple(sorted(
    [(dx, 1, dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)]
    + [(dx, 2, dz) for dx in range(-2, 3) for dz in range(-2, 3)],
    key=lambda step: (step[1], step[2], step[0])))

def _plus(cell, step) -> tuple:
    return (cell[0] + step[0], cell[1] + step[1], cell[2] + step[2])


def _yzx(cell) -> tuple:
    return (cell[1], cell[2], cell[0])


def _enters(state) -> bool:
    """Whether lava runs into a cell holding ``state`` as the game loads
    it: one any fluid may enter that is no container, which takes water
    alone -- but a lava source, which lava meets as itself."""
    if (holds_fluid(state.name, state.properties)
            and not holds_water(state.name, state.properties)
            and state.properties.get("level", "0") == "0"):
        return False
    found = facts(state.name, state.properties)
    return found.enters and not found.container


def _lit(state) -> bool:
    """Whether lava sets ``state`` alight (``ignitedByLava``)."""
    return mechanics(state.name, state.properties).ignited_by_lava


def unwalled(planned: dict, cell) -> list:
    """The sides of the lava source at ``cell`` that the circuit's own
    cells ``planned`` (``{world cell: BlockState}``, its ``world_cells()``)
    leave open: ``[(side, near cell, state or None), ...]`` in
    :data:`_RUNS` order -- north, south, west, east, under -- each a side
    holding no cell of the circuit (None), or one lava runs into. Empty
    where the circuit walls its lava in itself on its four sides and under
    it, which is the one lava a machine is written with: its box is its
    own, never the world's, and :func:`lava_faults` then judges the rest
    of it over the plan laid over the world."""
    found = []
    for side, step in _RUNS:
        near = _plus(cell, step)
        state = planned.get(near)
        if state is None or _enters(state):
            found.append((side, near, state))
    return found


def lava_faults(view, cells) -> list:
    """Every fault of the lava box rule over ``view`` -- a
    :class:`~heaton_voxel.craft._plan.PlanView` of the plan laid over the
    world, or of a plan alone -- for each lava source at ``cells`` (world
    cells, each a ``("box", cell)`` need), as strings in a total order: the
    lava cells sorted, and for each its open sides and the cell under it
    (north, south, west, east, under), then the water round it (over, the
    four sides, under), then blue ice over soul soil (over, the four
    sides), then what fire may take, each cell named once in
    ``(y, z, x)`` order. Empty where every box is closed and holds nothing
    lava lights within its reach. A cell that cannot be read is a fault
    naming why; reads only."""
    faults: list = []
    for cell in sorted(set(cells), key=_yzx):
        faults += _box_faults(view, cell)
    return faults


def _box_faults(view, cell) -> list:
    """:func:`lava_faults` for the one lava source at ``cell``."""
    faults: list = []
    unread: dict = {}

    def read(at):
        found = view.state(at)
        if found is None and at not in unread:
            unread[at] = (f"the lava at {cell}: nothing can be said of {at}, "
                          f"within its box -- "
                          f"{view.why(at) or 'it could not be read'}")
        return found

    for side, step in _RUNS:
        near = _plus(cell, step)
        found = read(near)
        if found is not None and _enters(found):
            where = "under it" if side == "under" else f"on its {side} side"
            faults.append(f"the lava at {cell} is open {where}: {found} at "
                          f"{near} is a cell lava runs into -- wall it in "
                          f"with a block lava cannot enter")
    for side, step in _WET:
        near = _plus(cell, step)
        found = read(near)
        if found is not None and holds_water(found.name, found.properties):
            where = (f"{side} it" if side in ("over", "under")
                     else f"on its {side} side")
            faults.append(f"the lava at {cell} has water {where}, {found} at "
                          f"{near}, which turns it to obsidian or cobblestone "
                          f"where they meet (LiquidBlock.shouldSpreadLiquid)")
    under = read(_plus(cell, (0, -1, 0)))
    if under is not None and under.name == _SOUL_SOIL:
        for side, step in _ICED:
            near = _plus(cell, step)
            found = read(near)
            if found is not None and found.name == _BLUE_ICE:
                where = "over it" if side == "over" else f"on its {side} side"
                faults.append(f"the lava at {cell} stands on {under} with "
                              f"{found} {where}, at {near}, which turns it "
                              f"to basalt (LiquidBlock.shouldSpreadLiquid)")
    lit: dict = {}
    for step in _WALKED:
        air = _plus(cell, step)
        found = read(air)
        if found is None or not _empty(found):
            continue
        for toward in _NEIGHBORS:
            near = _plus(air, toward)
            if near == cell:
                continue
            there = read(near)
            if there is not None and _lit(there) and near not in lit:
                lit[near] = (f"the lava at {cell} can set fire beside {there} "
                             f"at {near}: its random tick reaches the air at "
                             f"{air} (LavaFluid.randomTick) -- keep what lava "
                             f"lights out of the box three across and three "
                             f"up of it")
    faults += [lit[near] for near in sorted(lit, key=_yzx)]
    faults += [unread[at] for at in sorted(unread, key=_yzx)]
    return faults


class Spawner(NamedTuple):
    """What a cell holds of a mob spawner, as :func:`spawner_at` reads it.

    ``mob`` is the entity type every try of it will be of, whole, and
    ``range`` how many blocks across from it a mob is put, its
    ``SpawnRange``; ``why`` is None. Where that cannot be said -- no spawner
    stands there, or one whose next mob is not the last one read -- ``mob``
    and ``range`` are None and ``why`` says so, naming the cell. A value
    here is never false: ask ``mob`` or ``why``."""

    mob: str | None
    range: int | None
    why: str | None


def spawner_at(save, cell, *, dimension: str | None = None) -> Spawner:
    """The mob spawner standing at the world cell ``cell`` of ``save``, in
    ``dimension`` (by default the one ``save.dimension(None)`` answers), as
    a :class:`Spawner`.

    ``save`` may be a :class:`~heaton_voxel.craft._plan.PlanView` instead,
    of a plan laid over a world or of a plan alone: the spawner is then the
    one standing there once that plan is written, the plan's where it lays
    the cell -- with the block entity the plan gives it, and by the paste's
    rule none where it gives none -- and the world's elsewhere. A view reads
    the dimension it was made over, so ``dimension`` beside one is an
    ``NBTError``. Whether a plan may lay a spawner there is not judged here.

    A spawner is known by its block, and its mob read off the ``id`` of its
    ``SpawnData``'s ``entity``, whole, as the game reads it. Every other try
    it may make must be that one: ``SpawnPotentials``, which it draws its
    next ``SpawnData`` from after each batch (``BaseSpawner.delay``, javap
    26.4.1), may name that mob alone, and neither may carry
    ``custom_spawn_rules``, which take the place of the mob's own rule of
    where and in what light it spawns. Nor may either's ``entity`` carry a
    ``Pos``, where every try would then be put whatever the range, or
    ``Passengers``, which would come with it (``BaseSpawner.serverTick``).
    What else ``entity`` holds -- a name, a health, what it wears -- is not
    judged, and nor is when it tries: its delays and how near a player must
    be.

    ``why`` is said, and nothing else, where the cell cannot be read, holds
    another block, or holds no block entity of a spawner's; where its
    ``SpawnData`` names no mob or one the game at that chunk's DataVersion
    lacks; where a potential or a rule is not the one read, or a mob comes
    with a place or riders of its own; and where its ``SpawnRange`` is no
    whole number from 0. A malformed ``cell`` is an ``NBTError``. Reads
    only."""
    if isinstance(save, PlanView):
        if dimension is not None:
            raise NBTError(f"dimension={dimension!r} beside a PlanView: a "
                           f"view reads the dimension it was made over")
        view = save
    else:
        view = PlanView.over(save, dimension=dimension)
    state = view.state(cell)
    cell = tuple(cell)

    def unread(why: str) -> Spawner:
        return Spawner(None, None, why)

    if state is None:
        return unread(f"nothing can be said of a spawner at {cell}: "
                      f"{view.why(cell) or 'it could not be read'}")
    if state.name != _SPAWNER:
        return unread(f"no spawner stands at {cell}: {state} does")
    try:
        stored = view.block_entity(cell)
    except NBTError as error:
        return unread(f"the spawner at {cell} cannot be read: {error}")
    if stored is None:
        why = view.block_entity_why(cell)
        if why is not None:
            return unread(f"the spawner at {cell} cannot be read: {why}")
        return unread(f"the spawner at {cell} stores no block entity, so it "
                      f"names no mob")
    kind = _whole(stored.get("id"))
    if kind != block_entity_of(_SPAWNER)[0]:
        said = "no type" if kind is None else f"type {kind}"
        return unread(f"the spawner at {cell} stores a block entity of "
                      f"{said}, which the game drops when it loads the "
                      f"chunk, so it names no mob")
    mob, why = _tried(stored.get("SpawnData"), "SpawnData")
    if why is None:
        try:
            mob = check_entity(mob, data_version=view.chunk_version(cell))
        except Refused as error:
            why = f"its SpawnData names a mob the game lacks: {error}"
    if why is None:
        why = _others(stored.get("SpawnPotentials"), mob)
    reach = stored.get("SpawnRange")
    if not isinstance(reach, (int, float)):
        reach = _SPAWN_RANGE            # none stored, or no number at all
    elif why is None and (isinstance(reach, float) or reach < 0):
        why = f"its SpawnRange is {reach}, no whole number from 0"
    if why is not None:
        return unread(f"the spawner at {cell} cannot be read: {why}")
    return Spawner(mob, int(reach), None)


def _whole(tag) -> str | None:
    """An id a tag names, with its namespace, or None where it names
    none."""
    if not isinstance(tag, TagString) or not str(tag):
        return None
    return str(tag) if ":" in tag else f"minecraft:{tag}"


def _tried(data, what: str) -> tuple:
    """``(mob, None)`` for a ``SpawnData`` compound naming a mob by its own
    rule, alone and at a place of the spawner's choosing, ``(None, why)``
    for any other: ``what`` is what it is called."""
    if not isinstance(data, TagCompound):
        return None, f"it has no {what}"
    if data.get("custom_spawn_rules") is not None:
        return None, (f"its {what} carries custom_spawn_rules, which take "
                      f"the place of the mob's own rule of where it spawns")
    entity = data.get("entity")
    mob = _whole(entity.get("id")) if isinstance(entity, TagCompound) else None
    if mob is None:
        return None, f"its {what} names no mob"
    if entity.get("Pos") is not None:
        return None, (f"its {what} gives its mob a Pos of its own, where "
                      f"every try is put whatever its SpawnRange")
    riders = entity.get("Passengers")
    if riders is not None and not (isinstance(riders, TagList)
                                   and not riders):
        return None, (f"its {what} gives its mob Passengers, so others come "
                      f"with it")
    return mob, None


def _others(potentials, mob: str) -> str | None:
    """Why a spawner's ``SpawnPotentials`` let a later try be other than
    ``mob`` by its own rule, or None where they do not: none stored, none
    listed, or each naming it."""
    if potentials is None:
        return None
    if not isinstance(potentials, TagList):
        return "its SpawnPotentials are no list"
    for index, entry in enumerate(potentials, 1):
        what = f"SpawnPotentials entry {index}"
        if not isinstance(entry, TagCompound):
            return f"its {what} is no compound"
        named, why = _tried(entry.get("data"), what)
        if why is not None:
            return why
        if named != mob:
            return (f"its next mob is {mob} and its {what} names {named}, so "
                    f"a later one would not be the one read")
    return None
