"""Lay a spawner grinder round a dungeon's spawner -- water that sweeps what
it makes into a drop, which leaves each mob a blow or two from death at a
slit you hit it through -- the guarded way: the dungeon taken down, its
chests moved unopened, and a ladder hung to the surface.

    python examples/spawner_grinder.py <world> --spawner X Y Z      # a dry run
    python examples/spawner_grinder.py <world> --spawner X Y Z --write
    python -m heaton_voxel worksite rollback <world> spawner-grinder

``--spawner X Y Z`` is the dungeon's spawner, a zombie's or a skeleton's:
where the grinder stands follows from it, so there is no ``--at`` and no
``--y``. ``--facing`` and ``--mirrored`` turn it as a ``Frame`` does:
designed facing south, the drop is east and south of the spawner, the window
chamber south of the drop's foot, 25 blocks under the spawner, and the
ladder on the chamber's east side. ``--casing`` names the block of its walls,
``minecraft:stone`` by default, the casing the game ran it in; any other is
written at ``proof='static'``, the first line saying so.

Before anything is opened the world is read where the grinder would stand,
in the alcove off its landing and up the ladder's shaft, and the session
refuses in its own words, by name and cell, nothing written:

* no spawner at ``--spawner``, or one of another mob;
* a spawner whose stored ``SpawnRange`` or ``RequiredPlayerRange`` is not the
  game's own 4 or 16, which every dungeon's is: the grinder's room is closed
  round the first, and its landing stands within the second;
* anything somebody built but the dungeon itself -- its cobblestone and mossy
  cobblestone within the four blocks round the spawner a dungeon reaches,
  its spawner, and its chests, two at the most -- and, where a grinder stands
  already, the grinder and whatever its alcove holds;
* any water or lava but the grinder's own water in its own cells;
* a surface the ladder cannot come out on.

Then, inside the worksite and before the machine, it does four things in
this order, and says what it takes: digs the alcove off the landing and moves
the dungeon's chests into it, single and facing the landing, each copied
whole, loot table and seed, never opened; takes the old chests out with what
was stored in their cells; sets to air the dungeon's cobblestone and mossy
cobblestone that stand in the grinder's cells and are not what it lays there,
and nothing else; and hangs rungs from the ladder's top to the surface,
walling the shaft with the casing wherever it runs through the open. The
machine is written after that with ``dig=True`` alone, so stone and ore are
taken as every machine takes them and anything built is still refused.

You come to it at the top of that ladder: the doorstep is the ground beside
the top rung, level with it, and the session walks from there to the landing,
to each floor block of the window chamber and home again, with no jump,
before anything is saved.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the take-out
and the exit status are that example's; the alcove, the chests' old cells and
the shaft are audited, and read back from the disk, as the machine is. A dry
run keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory under
the world's ``worksites`` and the machine's name, ``spawner-grinder`` by
default, refused where it would not be one plain name on every system.

A second session over a grinder laid before, however it has been used, names
the same ``--spawner`` and another ``--name``, since under the first one's it
finds its own saved build as drift and is refused. It has nothing to take
down, leaves the loot in the chest, the hopper and the alcove, the mobs in
the window and what lies about, and writes nothing.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not what
was built, a save left unaccepted beside its snapshot; 2 when the session or
the writer refused or something failed, with the reason on stderr.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import NamedTuple

# Make the modules importable when run from anywhere, and lamp_switch.py,
# beside this file, with them.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    facts, holds_fluid)
from heaton_voxel.craft.blockinfo import is_air  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build._common import _takes  # noqa: E402
from heaton_voxel.craft.build.machines.ecology import (  # noqa: E402
    spawner_at)
from heaton_voxel.craft.build.machines.grinder import (  # noqa: E402
    SpawnerGrinder)
from heaton_voxel.craft.errors import NoSurface, Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.survey import StepSpace, reachable  # noqa: E402
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import (  # noqa: E402
    as_laid, exit_status, lay, stored_block_entities)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "spawner grinder"

#: The casing the game ran it in.
STONE = "minecraft:stone"

AIR = "minecraft:air"
CHEST = "minecraft:chest"

#: What a dungeon's walls and floor are.
DUNGEON = ("minecraft:cobblestone", "minecraft:mossy_cobblestone")

#: How far a dungeon reaches from its spawner: its walls four blocks out at
#: the most, its floor one under it, its walls' top three over it
#: (``MonsterRoomFeature``, javap 26.4.1).
_ACROSS, _UNDER, _OVER = 4, 1, 3

#: How far across from itself a dungeon's spawner puts a mob, and how near a
#: player must be for it to try: what the game reads where it stores neither,
#: and what a new one stores (``BaseSpawner.load`` and ``save``, javap
#: 26.4.1). The rule closes its room round the first, and stands its landing
#: within the second and its chamber past it.
_REACH, _PLAYER = 4, 16

#: How many chests a dungeon has at the most, the alcove's two floor cells.
_CHESTS = 2

#: The cells that say a grinder stands here already, local, each held to its
#: block.
MARKERS = (SpawnerGrinder.HOPPER, SpawnerGrinder.CHEST, SpawnerGrinder.SLIT,
           SpawnerGrinder.LADDER[0], SpawnerGrinder.LAMPS[1])

#: Where the chests go: the alcove's floor cells, the first of the dungeon's
#: in cell order to the first.
SHELVES = SpawnerGrinder.ALCOVE[:_CHESTS]

#: The sides of the ladder's column, as local steps: toward the landing, the
#: two beside it, and the wall it hangs on. A doorstep is looked for in this
#: order.
_SIDES = ((-1, 0), (0, 1), (0, -1), (1, 0))

#: How many faults a refusal names one by one.
LISTED = 6

#: What the first line says of a grinder in any other casing than stone.
STATIC = ("a casing other than minecraft:stone is a layout the game has not "
          "run, so it is written at proof='static', on the writer's static "
          "checks: its water at rest is judged, and the ride, the drop and "
          "what is left alive at its foot are not")

#: The lines of ``SpawnerGrinder.describe`` the ``use`` line does not repeat,
#: by how each begins: those it says itself, with world cells.
_NOT_SAID = ("A spawner grinder:", "Wait on the landing", "Then climb down",
             "The experience comes to you", "Go back up to the landing",
             "The spawner is the dungeon's")


class Shaft(NamedTuple):
    """The ladder's way from the grinder's own top rung to the surface."""

    #: The world cell of the top rung.
    top: tuple
    #: The block a player stands on beside it, level with it.
    doorstep: tuple
    #: ``{cell: BlockState}``, what is written for it, in the order written:
    #: its walls, its rungs, then air over the top one.
    writes: dict
    #: Its box, two corners.
    box: tuple


class Site(NamedTuple):
    """What :func:`read_site` found where a grinder would stand."""

    #: Whether one stands there already.
    standing: bool
    #: ``{block id: [cell, ...]}``, the dungeon's stone in the grinder's
    #: cells, to be set to air.
    stone: dict
    #: The dungeon's chests, in cell order.
    chests: list
    shaft: Shaft


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


#: What to do about what a refusal names.
_ADVICE = ("this session takes down a dungeon's cobblestone, mossy "
           "cobblestone and two chests, and ground nobody built, and nothing "
           "else: move what is yours and drain what is wet first")


def _refused(faults, *, what: str = "", advice: str = ""):
    """The session's own refusal, naming the first :data:`LISTED` of
    ``faults`` after ``what`` and before ``advice``: raised before anything
    is written."""
    said = what + ", ".join(faults[:LISTED])
    if len(faults) > LISTED:
        said += f" and {len(faults) - LISTED:,} more"
    if advice:
        said += f"; {advice}"
    return Refused(f"{said}. Nothing was written", faults=faults)


def _span(cells) -> tuple:
    """``cells``' box, two corners."""
    return (tuple(min(cell[i] for cell in cells) for i in range(3)),
            tuple(max(cell[i] for cell in cells) for i in range(3)))


def _within(box):
    """Every cell of ``box``, in cell order."""
    (x0, y0, z0), (x1, y1, z1) = box
    return ((x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
            for z in range(z0, z1 + 1))


def _whole(state) -> bool:
    """Whether ``state`` walls a shaft and holds a rung: a block sturdy on
    every face."""
    return facts(state.name, state.properties).sturdy == 0b111111


def origin_of(spawner, facing: str = "south", mirrored: bool = False) -> tuple:
    """The floor block the grinder's frame stands on for its spawner's cell
    to be ``spawner``, the world cell of the dungeon's."""
    across, up, out = SpawnerGrinder.SPAWNER
    dx, _, dz = Frame((0, 0, 0), facing, mirrored=mirrored).cell(
        across, 0, out)
    x, y, z = spawner
    return (x - dx, y - up - 1, z - dz)


def read_site(save, placed, rule, *, dimension: str | None = None) -> Site:
    """What stands where ``placed``, a turn of ``rule``'s circuit, would, as
    a :class:`Site`, read off ``save`` before anything is opened; or a
    :class:`~heaton_voxel.craft.errors.Refused` in the session's own words,
    naming each fault by its block and its cell:

    1. the spawner's cell holds none, or one whose mob is not of
       ``rule.KINDS``, or one that tries farther or nearer than the rule was
       laid out for (:func:`_ranges`);
    2. a cell the grinder, its alcove or its shaft needs cannot be read;
    3. in the machine's whole box and the alcove, a fluid that is not the
       rule's own water where the rule has it; and a block somebody built --
       one ``dig=True`` would not take -- that is not the rule's where the
       rule has it, nor of the dungeon: its :data:`DUNGEON` stone and its
       chests, two at the most, within its reach of the spawner. Where a
       grinder stands already there is no dungeon left to allow, and what
       its alcove holds is the owner's and not read;
    4. what :func:`_shaft` refuses of the way up."""
    cell = placed.world_cell
    spot = cell(rule.SPAWNER)
    found = spawner_at(save, spot, dimension=dimension)
    kinds = " or a ".join(kind.partition(":")[2] for kind in rule.KINDS)
    if found.mob not in rule.KINDS:
        why = found.why or f"the spawner at {spot} makes {found.mob}"
        raise _refused([f"{why} -- --spawner names a dungeon's spawner, of "
                        f"a {kinds}"])
    faults = _ranges(save, spot, found.range, dimension)
    if faults:
        raise _refused(faults, advice=(
            "the grinder is laid out for the ranges a dungeon's own spawner "
            "stores"))
    planned = placed.world_cells()
    claim = placed.claim()
    alcove = [cell(local) for local in rule.ALCOVE]

    def at(where):
        return save.get_block(*where, dimension=dimension)

    standing = all(as_laid(at(cell(local)), planned[cell(local)])
                   for local in MARKERS)
    x, y, z = spot
    dungeon = ((x - _ACROSS, y - _UNDER, z - _ACROSS),
               (x + _ACROSS, y + _OVER, z + _ACROSS))
    shaft_own = set(_column(placed, rule))
    faults, unread, stone, chests = [], [], {}, []
    for where in _within(_span([*placed.box(), *alcove])):
        if where == spot or (standing and where in alcove):
            continue
        state = at(where)
        if state is None:
            unread.append(where)
        elif as_laid(state, planned.get(where)) or where in shaft_own:
            continue                    # the shaft is read by its own rule
        elif holds_fluid(state.name, state.properties):
            faults.append(f"{state.name} at {where}")
        elif _takes(state):
            continue
        elif not standing and _inside(where, dungeon) and (
                state.name in DUNGEON):
            if where in claim:
                stone.setdefault(state.name, []).append(where)
        elif not standing and _inside(where, dungeon) and (
                state.name == CHEST):
            chests.append(where)
        else:
            faults.append(f"{state.name} at {where}")
    if unread:
        raise _refused([
            f"the grinder would reach {unread[0]}, which cannot be read: a "
            f"chunk never generated, or past the world's floor, and its foot "
            f"is {spot[1] - placed.box()[0][1]} blocks under the spawner"])
    if len(chests) > _CHESTS:
        faults.append(f"{len(chests)} chests, at "
                      f"{', '.join(map(str, chests))}, where a dungeon has "
                      f"{_CHESTS} at the most")
    if faults:
        raise _refused(faults, what="where the grinder would stand is ",
                       advice=_ADVICE)
    return Site(standing, stone, chests,
                _shaft(save, placed, rule, standing, dimension))


def _ranges(save, spot, reach: int, dimension) -> list:
    """Every range of the spawner at ``spot`` that is not a dungeon's, as
    faults: ``reach``, how far across it tries, as ``spawner_at`` read it,
    and its ``RequiredPlayerRange``, which nothing else reads -- 16 where it
    stores none, or no number, as the game takes it."""
    faults = []
    if reach != _REACH:
        faults.append(f"the spawner at {spot} tries within {reach} blocks "
                      f"across of it, its SpawnRange, where a dungeon's "
                      f"tries within {_REACH}")
    near = PlanView.over(save, dimension=dimension).block_entity(spot).get(
        "RequiredPlayerRange")
    if isinstance(near, (int, float)) and near != _PLAYER:
        faults.append(f"the spawner at {spot} works with a player within "
                      f"{near} blocks, its RequiredPlayerRange, where a "
                      f"dungeon's works within {_PLAYER}")
    return faults


def _inside(cell, box) -> bool:
    return all(low <= value <= high
               for low, value, high in zip(box[0], cell, box[1]))


def _column(placed, rule) -> list:
    """The cells of the ladder's column inside the machine's own box, from
    its way out up: the shaft's, and never the rule's."""
    across, up, out = rule.EXIT
    return [placed.world_cell((across, level, out))
            for level in range(up, rule.HIGH[1] + 1)]


def _shaft(save, placed, rule, standing: bool, dimension) -> Shaft:
    """The way from the ladder's own top to the surface, planned and not
    written, or a refusal naming what is in it.

    Where rungs hang from ``rule.EXIT`` up already they are the way, and
    nothing is written: what is over the top one is the owner's. Elsewhere
    the top rung hangs level with the ground beside it that is nearest the
    column's own height, so the step off it is no jump, and the shaft is
    walled in the rule's casing wherever a side of it is no whole block. Over
    the top rung the column is cleared to its own surface, two cells at the
    least, and the box handed to ``lay`` reaches the highest of them. Only
    what nobody built is taken; a fluid in the column, beside it at any of
    those heights or over it is refused, and so is an outcome with nobody
    able to stand beside the top rung."""
    foot = placed.world_cell(rule.EXIT)
    across, _, out = rule.EXIT
    x, low, z = foot
    planned = placed.world_cells()
    rung = planned[placed.world_cell(rule.LADDER[-1])]
    sides = []
    for right, on in _SIDES:
        beside = placed.world_cell((across + right, 0, out + on))
        sides.append((beside[0], beside[2]))

    def at(where):
        return save.get_block(*where, dimension=dimension)

    def box(highest: int) -> tuple:
        return _span([(sx, y, sz) for sx, sz in sides
                      for y in (low, highest)])

    space = StepSpace(save, dimension=dimension)
    if standing and as_laid(at(foot), rung):
        top = low
        while as_laid(at((x, top + 1, z)), rung):
            top += 1
        for sx, sz in sides:
            if space.stand_top(sx, top, sz) is not None:
                return Shaft((x, top, z), (sx, top, sz), {},
                             box(top + 2))
        raise _refused([f"the ladder's top rung is at {(x, top, z)}, and "
                        f"nobody can stand beside it, level with it: clear "
                        f"one side of it"])

    reader = Builder(save, dimension=dimension)

    def ground(column):
        try:
            found = reader.probe(*column)
        except NoSurface:
            return None
        # The column reader stands on lava, as on any surface.
        molten = holds_fluid(found.block.name, found.block.properties)
        return None if found.wet or molten else found.waterline

    heights = [ground(column) for column in sides]
    own = ground((x, z))
    known = [height for height in heights if height is not None]
    if not known:
        raise _refused([f"the ladder would come out at x {x}, z {z}, with no "
                        f"dry ground beside it"])
    if own is None or own < low - 1:
        own = min(known)
    # The nearest of them to the column's own height, the lower of two as
    # near, then in _SIDES' order.
    *_, step, top = min(
        (abs(height - own), height > own, index, height)
        for index, height in enumerate(heights) if height is not None)
    if top < low - 1:
        raise _refused([f"the ground beside the ladder, at x {x}, z {z}, is "
                        f"at y {top}, under the way out of the grinder at "
                        f"{foot}: this spawner is too near the surface"])
    doorstep = (sides[step][0], top, sides[step][1])
    walls, rungs, opened, faults = {}, {}, {}, []

    def taken(where, state, whole_stays: bool) -> bool:
        """Whether ``where`` is to be written; a fault where it cannot
        be."""
        if state is None:
            faults.append(f"{where}, which cannot be read")
        elif holds_fluid(state.name, state.properties):
            faults.append(f"{state.name} at {where}")
        elif whole_stays and _whole(state):
            return False
        elif _takes(state):
            return True
        else:
            faults.append(f"{state.name} at {where}")
        return False

    for y in range(low, top + 1):
        for sx, sz in sides:
            where = (sx, y, sz)
            if where in planned or (where == doorstep
                                    and (sx, sz) != sides[-1]):
                continue                # the wall it hangs on is held whole
            if taken(where, at(where), True):
                walls[where] = rule.casing
        where = (x, y, z)
        if not as_laid(at(where), rung) and taken(where, at(where), False):
            rungs[where] = rung
    # A ledge or a rim over the column stands higher than the side it comes
    # out on, and what is cleared of it could open a pond behind it.
    highest = max(own, top + 2)
    for y in range(top + 1, highest + 1):
        where = (x, y, z)
        state = at(where)
        if state is None or not is_air(state.name):
            if taken(where, state, False):
                opened[where] = BlockState(AIR)
    for where in [*((sx, y, sz) for y in range(top + 1, highest + 1)
                    for sx, sz in sides), (x, highest + 1, z)]:
        state = at(where)
        if state is not None and holds_fluid(state.name, state.properties):
            faults.append(f"{state.name} at {where}")
    if faults:
        raise _refused(faults, advice=_ADVICE, what=(
            f"in the ladder's way up to {(x, top, z)} is "))
    return Shaft((x, top, z), doorstep, {**walls, **rungs, **opened},
                 box(highest))


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`SpawnerGrinder`
    whose ``turned`` it hands on once :func:`read_site` has read the world
    where the turn stands, and its ``casing``. ``site`` is what that found,
    once ``turned`` has run."""

    def __init__(self, rule: SpawnerGrinder, world, *,
                 dimension: str | None = None):
        self.rule = rule
        self.site: Site | None = None
        self._world = world
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        placed = self.rule.turned(frame)
        self.site = read_site(_load(self._world), placed, self.rule,
                              dimension=self._dimension)
        return placed


def clear_dungeon(b, placed, rule, site: Site, *,
                  dimension: str | None = None, out=print) -> tuple:
    """What ``lay`` runs before the machine: the alcove dug and the
    dungeon's chests moved into it, their old cells emptied, the dungeon's
    stone taken out of the grinder's cells, and the ladder hung to the
    surface, in that order, each written through ``b`` alone; and one line
    said through ``out`` of what it took. The boxes it worked in, for ``lay``
    to audit and to read back: none, and nothing said, over a grinder that
    stands."""
    boxes, said = [], []
    if not site.standing:
        alcove = [placed.world_cell(local) for local in rule.ALCOVE]
        for cell in alcove:
            if not is_air(b.save.get_block(*cell, dimension=dimension).name):
                b.set(*cell, AIR)
        boxes.append(_span(alcove))
        shelves = [placed.world_cell(local) for local in SHELVES]
        for cell, shelf in zip(site.chests, shelves):
            move_chest(b, cell, shelf, placed.world_face("east"),
                       dimension=dimension)
            boxes.append((cell, cell))
        for name in DUNGEON:
            cells = site.stone.get(name, ())
            for cell in cells:
                b.set(*cell, AIR)
            if cells:
                said.append(f"{len(cells):,} {name}")
        if site.chests:
            moved = ", ".join(
                f"{cell} to {shelf}"
                for cell, shelf in zip(site.chests, shelves))
            said.append(f"its chests, moved unopened, {moved}")
    if site.shaft.writes:
        for cell, state in site.shaft.writes.items():
            b.set(*cell, state)
        boxes.append(site.shaft.box)
    if said:
        out(f"taken of the dungeon round {placed.world_cell(rule.SPAWNER)}: "
            f"{'; '.join(said)}")
    if site.shaft.writes:
        out(f"a ladder hung from {placed.world_cell(rule.EXIT)} to the "
            f"surface, its top rung at {site.shaft.top}")
    return tuple(boxes)


def move_chest(b, cell, shelf, front: str, *,
               dimension: str | None = None) -> None:
    """The chest at ``cell`` moved to ``shelf``, single, its front toward
    ``front``: a one-cell schematic stamped, which carries its block entity
    whole, a loot table and its seed never rolled, and then plain air stamped
    where it stood, since a block set there would leave that block entity
    stored in an empty cell. A ``Refused`` where the copy is not the chest's
    own, or anything stays stored in the old cell."""
    def held(where):
        # A paste marks what it writes keepPacked, which says nothing of
        # what the chest holds.
        return stored_block_entities(
            b.save, (where, where), dimension=dimension,
            less=("x", "y", "z", "keepPacked")).get(where, [])

    was = held(cell)
    one = Schematic.from_save(b.save, cell, cell, dimension=dimension,
                              keep_loaded=True)
    one.set_block(0, 0, 0, BlockState(CHEST, {
        "facing": front, "type": "single", "waterlogged": "false"}))
    b.stamp(one, shelf)
    b.stamp(Schematic.new(1, 1, 1, one.data_version), cell)
    if held(shelf) != was or held(cell):
        fault = (f"the chest at {cell} did not come whole to {shelf}, or "
                 f"left something stored behind it")
        raise Refused(f"{fault}. Nothing was saved", faults=[fault])


def climbed(save, placed, rule, shaft: Shaft, *,
            dimension: str | None = None) -> list:
    """Every reason the way in does not hold over ``save``, with the machine
    and its ladder standing in it, ``[]`` where it does: one walk with no
    jump from the doorstep down the ladder to the landing and to each floor
    block of the window chamber, each of which must be reached and have a way
    home. In the ladder's own columns and the chamber's, so no way round over
    the ground stands in for the ladder."""
    across, _, out = rule.EXIT
    low, high = _span([placed.world_cell((across - 2, -1, out - 1)),
                       placed.world_cell((across, 0, out + 1)),
                       shaft.doorstep, shaft.top])
    high = (high[0], high[1] + 3, high[2])
    walked = reachable(StepSpace(save, dimension=dimension), shaft.doorstep,
                       low, high, allow_jump=False)
    faults = []
    for goal in (rule.LANDING_FLOOR, *rule.CHAMBER_FLOOR):
        cell = placed.world_cell(goal)
        if cell not in walked.reached:
            faults.append(f"nobody climbs down from {shaft.doorstep} to "
                          f"{cell}")
        elif cell in walked.stranded:
            faults.append(f"nobody climbs home from {cell} to "
                          f"{shaft.doorstep}")
    return faults


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`SpawnerGrinder.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def use(placed, rule, site: Site, *, name: str = "spawner-grinder") -> str:
    """How the placed grinder is worked, said right after the writer's
    result: by their world cells, the way in, the landing to wait on, the
    chests this session moved, the floor blocks to hit from and the chest;
    how a second session is asked for; then :func:`described`."""
    cell = placed.world_cell
    shaft = site.shaft
    x, y, z = cell(rule.SPAWNER)
    near, next_, far = (cell(local) for local in rule.CHAMBER_FLOOR)
    shelves = [str(cell(local)) for local in SHELVES[:len(site.chests)]]
    moved = ("" if not shelves else
             f"the dungeon's {'chest' if len(shelves) == 1 else 'chests'}, "
             f"unopened, {'is' if len(shelves) == 1 else 'are'} in the alcove "
             f"off it, at {' and '.join(shelves)}; ")
    return (
        f"come in at {shaft.doorstep}, beside the ladder's top rung at "
        f"{shaft.top}, and climb down to the landing at "
        f"{cell(rule.LANDING_FLOOR)}: wait there, since the spawner at "
        f"{(x, y, z)} works only with a player within 16 blocks, two to four "
        f"minutes for a full window; {moved}then climb down to the lit "
        f"chamber, stand against the slit on {near}, or on {next_} behind "
        f"it, and hit through the slit, looking a little down -- from {far} "
        f"a survival player reaches nothing; the experience comes to you "
        f"there, and what they drop is in the chest at {cell(rule.CHEST)}, "
        f"under the slit; go back up to the landing for more; a second "
        f"session over this grinder names --spawner {x} {y} {z} and another "
        f"--name -- {name}-again, say -- since under {name} it finds its own "
        f"saved build as drift and is refused, and it leaves every chest "
        f"what it holds. " + described(rule))


def run(world, spawner, *, facing: str = "south", mirrored: bool = False,
        casing: str = STONE, write: bool = False,
        name: str = "spawner-grinder", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a spawner grinder round the dungeon spawner at
    ``spawner``, a world cell: ``lamp_switch.lay`` with ``SpawnerGrinder(
    casing=casing)``, made once the world and the name are checked and
    handed to it as :class:`Laid`, whose turn refuses the site where
    :func:`read_site` does; :func:`clear_dungeon` its ``before``; the
    doorstep the ground beside the ladder's top; and, right after its result
    is described, :func:`use`'s line, once the way in has been walked
    (:func:`climbed`) and the rule's own ``passage`` holds. A grinder on
    stone is written at the writer's default proof, one in any other casing
    at ``proof="static"``, the first line saying so (:data:`STATIC`). What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or a ``Refused`` with nothing
    written."""
    spawner = tuple(spawner)
    x, y, z = origin_of(spawner, facing, mirrored)
    made: list = []
    builders: list = []

    def rule() -> Laid:
        made.append(Laid(SpawnerGrinder(casing=casing), world,
                         dimension=dimension))
        return made[-1]

    def static() -> bool:
        return bool(made) and made[-1].rule != SpawnerGrinder(casing=STONE)

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the grinder stands; one in
        # another casing says there that it is written at static.
        if not said:
            said.append(line)
            if static():
                line = f"{line}; {STATIC}"
        out(line)

    def before(b, placed) -> tuple:
        builders.append(b)
        laid = made[-1]
        return clear_dungeon(b, placed, laid.rule, laid.site,
                             dimension=dimension, out=out)

    def doorstep(placed) -> tuple:
        # Worked back to a local cell: placed.world_cell lays a local cell
        # one row over what its frame does.
        across, up, on = placed.frame.local(*made[-1].site.shaft.doorstep)
        return (across, up - 1, on)

    def then(placed) -> str:
        laid, save = made[-1], builders[-1].save
        faults = (climbed(save, placed, laid.rule, laid.site.shaft,
                          dimension=dimension)
                  + laid.rule.passage(placed, save, dimension=dimension))
        if faults:
            raise Refused(f"machine {name!r}: the way in it is laid for does "
                          f"not hold -- {'; '.join(faults)}. Nothing was "
                          f"saved", faults)
        return use(placed, laid.rule, laid.site, name=name)

    def proof() -> dict:
        # Decided from the arguments alone, by the same value the rule will
        # be; a casing refused is refused inside lay, in the rule's words.
        try:
            given = SpawnerGrinder(casing=casing)
        except (TypeError, ValueError):
            return {}
        return ({} if given == SpawnerGrinder(casing=STONE)
                else {"proof": "static"})

    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first, then=then, before=before,
               **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--spawner", nargs=3, type=int, required=True,
                        metavar=("X", "Y", "Z"),
                        help="the dungeon's spawner, a zombie's or a "
                             "skeleton's")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the grinder faces; south by default, "
                             "its window chamber then south of the drop")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the drop and the ladder on the "
                             "other side")
    parser.add_argument("--casing", default=STONE,
                        help="the block of its walls; minecraft:stone is the "
                             "casing the game's verdicts cover, and any other "
                             "is written at proof='static'")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, args.spawner, facing=args.facing, mirrored=args.mirrored,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
