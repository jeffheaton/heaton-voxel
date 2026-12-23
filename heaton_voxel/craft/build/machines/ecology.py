"""What a machine's lava asks of where it stands: :func:`lava_faults`, the
writer's box rule for a :meth:`~.parts.Part.lava` source, judged over the
plan laid over the world.

A circuit holds lava only as one still source, ``Part.lava``, and needs
``("box", cell)`` where it stands (:attr:`~.circuit.Circuit.needs`). The
machine writer judges that need at its check 11, over the whole plan with
its volume emptied, before anything is written, and ``finish()`` judges it
again over the world as it then stands; a fault refuses the write whatever
the proof, since what lava does is no signal a verdict reads. The rule is
group 14's facts 5 and 12 (javap 26.4.1):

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
that cannot be read is a fault, never taken for air or for a wall. Reads
only, and imports nothing of the writer.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from ...block_facts import facts, holds_fluid, holds_water, mechanics
from .._common import _empty

__all__ = ["lava_faults", "unwalled"]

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
