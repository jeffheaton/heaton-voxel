"""Lay an iron farm -- three villagers whom a zombie frightens into
summoning iron golems, a platform of water that carries the golems into
lava, and a chest for what they drop -- and bring in its villagers and its
zombie, the guarded way.

    python examples/iron_farm.py <world> --at X Z            # a dry run
    python examples/iron_farm.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> iron-farm

``--at X Z`` is the column of the farm's local ``(0, 0, 0)``, and ``--y`` the
floor block under it, by default the ground there: the farm's box begins one
block west and north of it and in the floor course itself. ``--facing`` and
``--mirrored`` turn the farm as a ``Frame`` does: designed facing south, the
chest stands at its south-west corner, opened from the floor west of it.
``--casing`` names the block of its walls, ``minecraft:stone`` by default. On
any other casing it is a layout the game has not run, so it is written at
``proof="static"``, on the writer's static checks, and the first line says
so.

**Who lives in it.** The rule lays no mob; the session brings them, unless
``--empty``: three villagers with no work into the room of beds and a zombie
with no AI into the cell behind the slot (``IronFarm.stock``), as many of
each as its pens are short of. Each villager is of the type the game gives
one in the biome at its feet, and stored as having just slept, at the save's
own game time -- ``Data.Time`` of its ``level.dat`` -- since a villager that
has not slept within a day summons nothing: so the farm may give iron the
first time it is loaded, where one laid ``--empty`` waits for its villagers'
first night. The first line says whether the farm is stocked or empty, and
that the zombie is real.

Before anything is opened the world is read as it stands, and the session
refuses, in its own words, nothing written:

* with no ``--y``, a farm laid before standing at ``--at``, whichever way it
  was turned, naming the floor it stands on;
* unless ``--empty``, a ``level.dat`` that does not read or holds no
  ``Time``, since what the villagers' last sleep is counted from cannot be
  said;
* a bed, a bell or a villager of the world's within 64 blocks of the farm's
  box, or inside it and no part of the farm -- under its room, say, or a
  villager there in none of its pens -- naming each: the farm's villagers may
  take that bed or that bell for theirs, or that villager one of theirs, and
  a farm whose three do not all sleep in it stops. A straw bed is no
  villager's. A chunk
  of that reach the game never generated holds none, and how many there are
  is said, since what it puts there is not known; one that is there and
  cannot be read refuses the session.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's. The villagers and the
zombie are brought once the machine is written and before the aftercare, so
the farm is checked again with them in it, and they are saved, or not, with
it. A dry run keeps even its snapshot out of the world, and a write that
saves nothing takes back the snapshot it took. ``--name`` is the worksite's
directory under the world's ``worksites`` and the machine's name,
``iron-farm`` by default, refused where it would not be one plain name on
every system.

A second session over a farm laid before names ``--y``, the low corner of
the box the first line printed, and another ``--name``, since under the first
one's it finds its own saved build as drift and is refused. It writes nothing
over a farm that stands, leaves whoever lives in it, and brings only who is
missing.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not what
was built, a save left unaccepted beside its snapshot; 2 when the session or
the writer refused or something failed, with the reason on stderr.
"""

from __future__ import annotations

import argparse
import math
import os
import sys

# Make the modules importable when run from anywhere, and lamp_switch.py,
# beside this file, with them.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from heaton_voxel.craft.biomes import villager_type  # noqa: E402
from heaton_voxel.craft.block_facts import classes_of  # noqa: E402
from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build.machines.ironfarm import (  # noqa: E402
    IronFarm)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    VILLAGER, ZOMBIE)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import COMPASS, Frame  # noqa: E402
from heaton_voxel.nbt import (  # noqa: E402
    NBT, NBTError, TagCompound, TagLong, TagString)
from heaton_voxel.snbt import parse_snbt  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "iron farm"

#: The casing the game ran.
STONE = "minecraft:stone"

#: What the first line ends with, stocked and ``--empty``.
STOCKED = ("it is laid stocked: the session brings in what its pens lack of "
           "three villagers and a zombie with no AI, and the zombie is real: "
           "never open its cell")
EMPTY = ("it is laid empty, no villager and no zombie brought: run it again "
         "without --empty, as the last line says a second session is run, and "
         "they are, and the zombie is real: never open its cell then")

#: What it says besides of a farm on any other casing than stone.
STATIC = ("a casing other than minecraft:stone is a layout the game has not "
          "run, so it is written at proof='static', on the writer's static "
          "checks: its water, its lava, its hoppers and the floors a golem "
          "may take are judged, and the summoning is not")

#: How far from the farm's box the world's beds, bells and villagers are
#: looked for, in blocks.
REACH = 64
#: What a villager may take there for its own: the beds it may call home,
#: which the game counts by their head halves alone, and the bell
#: (``PoiTypes``, javap 26.4.1). A straw bed is no villager's.
BEDS = tuple(sorted(name for name in BLOCK_IDS
                    if "BedBlock" in classes_of(name)))
BELL = "minecraft:bell"
#: How many of what is found there are named one by one.
LISTED = 6

#: The cells of a farm laid before that a session with no ``--y`` looks for,
#: local: the chest, two of the hoppers and the glass over ``--at``, each by
#: its block alone, since play moves the hoppers' states.
MARKERS = (IronFarm.CHEST, (0, 0, 8), (3, 0, 9), (0, IronFarm.HIGH[1], 0))

#: The lines of ``IronFarm.describe`` the ``use`` line does not repeat, by
#: how each begins: who lives in it is the session's own to say.
_NOT_SAID = ("It is laid empty",)


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def _refused(fault: str, faults=None):
    """The session's own refusal: raised with nothing written."""
    return Refused(f"{fault}. Nothing was written", faults=faults or [fault])


def _counted(number: int, one: str, many: str) -> str:
    return f"{number:,} {one if number == 1 else many}"


def laid_before(save, rule, frame, *, dimension: str | None = None):
    """Where a farm laid before stands at ``frame``'s column, whichever way
    it was turned: ``(found, cells)``, the :class:`Frame` it has there and
    the world cells of :data:`MARKERS`, each holding ``rule``'s block of it
    in ``save``; None where none stands. ``frame``'s own turn is tried first,
    then the seven others, each on every floor from ``frame``'s own down to
    one under the farm's roof."""
    x, top, z = frame.origin
    blocks = rule.circuit().blocks
    names = [blocks[local].name for local in MARKERS]
    turns = sorted(((facing, mirrored) for facing in COMPASS
                    for mirrored in (False, True)),
                   key=lambda turn: turn != (frame.facing, frame.mirrored))
    for facing, mirrored in turns:
        for floor in range(top, top - IronFarm.HIGH[1] - 2, -1):
            there = Frame((x, floor, z), facing, mirrored=mirrored)
            # A machine's frame has its origin at the floor block under the
            # rule's (0, 0, 0).
            cells = [there.cell(across, up + 1, out)
                     for across, up, out in MARKERS]
            found = [save.get_block(*cell, dimension=dimension)
                     for cell in cells]
            if all(state is not None and state.name == name
                   for name, state in zip(names, found)):
                return there, cells
    return None


def game_time(save) -> int:
    """The save's own game time, ``Data.Time`` of its ``level.dat`` read
    with the lower tier's NBT reader: what a villager's last sleep is counted
    from. A file that does not read, a ``Data`` that is no compound and a
    ``Time`` that is absent or no long are each refused, naming which: no
    time is made up in its place."""
    what = "so when the farm's villagers last slept cannot be said"
    try:
        loaded = NBT.load(os.path.join(save.path, "level.dat"))
    except Exception as exc:
        # Whatever the reader raises on a damaged file -- a short payload
        # gives struct.error or IndexError, not only NBTError -- is a file
        # that does not read.
        raise _refused(f"level.dat does not read, {what}: "
                       f"{type(exc).__name__}: {exc}") from exc
    data = (loaded.root.get("Data")
            if isinstance(loaded.root, TagCompound) else None)
    if not isinstance(data, TagCompound):
        raise _refused(f"level.dat holds no compound Data, {what}")
    time = data.get("Time")
    if time is None:
        raise _refused(f"level.dat's Data holds no Time, {what}")
    if not isinstance(time, TagLong):
        raise _refused(f"level.dat's Data.Time is {time!r}, no long, {what}")
    return int(time)


def _beings(tag):
    """``tag``, an entity's compound, and whoever rides it."""
    yield tag
    for rider in tag.get("Passengers") or ():
        yield from _beings(rider)


def _stood(entities) -> list:
    """``(cell, entity type)`` of everything of ``entities``, a report of
    ``entities_in``, whoever rides counted where what it rides stands."""
    return [(tuple(map(math.floor, at)), str(being.get("id")))
            for _, *at, tag in entities.entities
            for being in _beings(tag)]


def neighbors(save, placed, *, dimension: str | None = None) -> tuple:
    """``(found, unread, missing)`` within :data:`REACH` blocks of the box of
    ``placed`` in ``save``: each bed, by its head, bell and villager that is
    none of the farm's as ``(blocks from the box, cell, name)``, 0 inside it,
    the nearest first, a villager riding something counted where that stands;
    each chunk of that reach whose blocks or entities are there and cannot be
    read, ``(chunk, why)``; and the chunks the game never generated, which
    hold none. The farm's own are the beds in the cells it lays them in and
    whoever stands in its villagers' pens; anything else inside its box, in a
    cell it neither lays nor claims, is the world's. A chunk generated in
    part is read as it stands."""
    low, high = placed.box()
    corner1 = tuple(side - REACH for side in low)
    corner2 = tuple(side + REACH for side in high)
    blocks = save.find_blocks(corner1, corner2, (*BEDS, BELL),
                              dimension=dimension)
    entities = save.entities_in(corner1, corner2, dimension=dimension)
    lays = placed.world_cells()
    pens = placed.world_pens()
    seen = [((x, y, z), state.name) for x, y, z, state in blocks.matches
            if state.canonical().properties.get("part") != "foot"
            and ((x, y, z) not in lays
                 or lays[(x, y, z)].name != state.name)]
    seen += [(cell, kind) for cell, kind in _stood(entities)
             if kind == VILLAGER and pens.get(cell) != VILLAGER]
    found = []
    for cell, name in seen:
        away = math.dist(cell, tuple(
            min(max(side, bottom), top)
            for side, bottom, top in zip(cell, low, high)))
        if away <= REACH:
            found.append((away, cell, name))
    unread = sorted({chunk: why for chunk, why in (
        *entities.unreadable_chunks, *blocks.unreadable_chunks)}.items())
    return sorted(found), unread, blocks.missing_chunks


def refuse_neighbors(save, placed, *, dimension: str | None = None) -> int:
    """Refuse the site of ``placed`` where a bed, a bell or a villager of the
    world's is in reach of it, or a chunk in reach cannot be read, naming
    each (:func:`neighbors`); otherwise how many chunks in reach the game
    never generated."""
    found, unread, missing = neighbors(save, placed, dimension=dimension)
    if unread:
        faults = [f"chunk {chunk} cannot be read ({why})"
                  for chunk, why in unread]
        raise _refused(
            f"whether a bed, a bell or a villager stands within {REACH} "
            f"blocks of the farm cannot be said: {_some(faults)}", faults)
    if found:
        faults = [f"{name} at {cell}, " + (
                      _counted(math.ceil(away), "block", "blocks") + " off"
                      if away else
                      "inside the farm's own box and no part of it")
                  for away, cell, name in found]
        raise _refused(
            f"within {REACH} blocks of the farm "
            f"{'is' if len(faults) == 1 else 'are'} {_some(faults)}: its "
            f"villagers may take a bed or a bell there for theirs, or a "
            f"villager there one of their beds, and a farm whose three do "
            f"not all sleep in it gives no iron; move what is yours, or try "
            f"another --at", faults)
    return len(missing)


def _some(faults) -> str:
    """The first :data:`LISTED` of ``faults``, and how many more."""
    more = len(faults) - LISTED
    return ", ".join(faults[:LISTED]) + (
        f" and {more:,} more" if more > 0 else "")


def penned(save, placed, *, dimension: str | None = None) -> dict:
    """``{entity type: [world cell, ...]}`` of who stands in the pens of
    ``placed`` in ``save``, each in a pen of its own kind."""
    pens = placed.world_pens()
    held: dict = {VILLAGER: [], ZOMBIE: []}
    for cell, kind in _stood(save.entities_in(*placed.box(),
                                              dimension=dimension)):
        if pens.get(cell) == kind:
            held[kind].append(cell)
    return held


def missing_stock(placed, held) -> list:
    """Who of ``IronFarm.stock`` the pens of ``placed`` are short of, holding
    ``held`` (:func:`penned`), each ``(world cell, entity type, SNBT)``: of
    each kind as many as its pens hold fewer than the stock has, at the
    stock's own cells, those nobody of the kind stands in first."""
    short = []
    for kind, stands in held.items():
        wanted = [(placed.world_cell(cell), kind, snbt)
                  for cell, of, snbt in IronFarm.stock() if of == kind]
        wanted.sort(key=lambda one: one[0] in stands)
        short += wanted[:max(0, len(wanted) - len(stands))]
    return short


def bring(b, placed, time: int, *, dimension: str | None = None) -> str:
    """Bring in, through the session's Builder ``b``, whoever
    :func:`missing_stock` names, and say who: each made of the tags the stock
    gives it, a villager typed by the biome at its feet and stored as having
    slept at ``time``, the save's own game time. A cell that records no biome
    is refused, since the type could not be the game's."""
    held = penned(b.save, placed, dimension=dimension)
    short = missing_stock(placed, held)
    if not short:
        stand = " and ".join((
            _counted(len(held[VILLAGER]), "villager", "villagers"),
            _counted(len(held[ZOMBIE]), "zombie", "zombies")))
        return (f"brought nobody: {stand} stand in its pens already, left as "
                f"they stand")
    said = []
    for cell, kind, snbt in short:
        tag = parse_snbt(snbt)
        name = kind.partition(":")[2]
        if kind == VILLAGER:
            biome = b.save.get_biome(*cell, dimension=dimension)
            if biome is None:
                raise _refused(f"no biome is recorded at {cell}, so the type "
                               f"of the villager brought there cannot be the "
                               f"game's")
            tag["VillagerData"]["type"] = TagString(villager_type(biome))
            *path, last = IronFarm.LAST_SLEPT.split(".")
            memory = tag
            for key in path:
                memory = memory.setdefault(key, TagCompound({}))
            memory[last] = TagLong(time)
            name = f"{villager_type(biome).partition(':')[2]} {name}"
        b.spawn(kind, *cell, yaw=0.0, extra=dict(tag))
        said.append(f"a {name} at {cell}")
    line = f"brought {', '.join(said)}"
    if any(kind == VILLAGER for _, kind, _ in short):
        line += (f"; each villager is stored as having slept at the save's "
                 f"own game time, {time:,}, so it may summon a golem from the "
                 f"first time the farm is loaded, within a day of play "
                 f"(24,000 ticks), and after that from its next night there")
    return line


def again(placed, rule) -> str:
    """What a second session over the placed farm names of it: its ``--y``,
    and its turn and its casing where they are not the defaults."""
    named = f"--y {placed.world_cell((0, -1, 0))[1]}"
    if placed.frame.facing != "south":
        named += f" --facing {placed.frame.facing}"
    if placed.frame.mirrored:
        named += " --mirrored"
    if rule != IronFarm(STONE):
        named += f" --casing {rule.casing}"
    return named


def use(placed, rule, *, name: str = "iron-farm") -> str:
    """How the placed farm is kept, said last after the writer's result: by
    their world cells the chest, the floor it is opened from and the roof the
    golems are seen through; what a second session names (:func:`again`);
    then the rule's own
    words, less those :data:`_NOT_SAID` names."""
    cell = placed.world_cell
    words = " ".join(line for line in rule.describe().splitlines()
                     if not line.startswith(_NOT_SAID))
    return (
        f"open the chest at {cell(rule.CHEST)} standing on "
        f"{cell(rule.CHEST_STAND)}; the golems are seen through the glass "
        f"roof at y {cell(rule.HIGH)[1]}; a second session over this farm "
        f"names {again(placed, rule)}, its floor the low corner of the box "
        f"the first line printed, since once it stands the ground here is "
        f"its own roof, and another --name -- {name}-again, say -- since "
        f"under {name} it finds its own saved build as drift and is refused; "
        f"it leaves whoever lives in it and brings who is missing. " + words)


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: an :class:`IronFarm` whose
    ``turned`` it hands on once the world has been read where the turn
    stands -- :func:`laid_before` where no ``--y`` was given (``y_given``
    false), :func:`game_time` unless ``empty``, and
    :func:`refuse_neighbors` -- and its ``casing``. ``time`` is the save's
    game time, None where ``empty``, and ``unseen`` how many chunks in reach
    were never generated, once ``turned`` has run."""

    def __init__(self, rule: IronFarm, world, *, y_given: bool, empty: bool,
                 dimension: str | None = None):
        self.rule = rule
        self.empty = empty
        self.time: int | None = None
        self.unseen = 0
        self._world = world
        self._y_given = y_given
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        save = _load(self._world)
        if not self._y_given:
            found = laid_before(save, self.rule, frame,
                                dimension=self._dimension)
            if found is not None:
                there, (chest, *_) = found
                floor = there.origin[1]
                turn = ""
                if (there.facing, there.mirrored) != (frame.facing,
                                                      frame.mirrored):
                    hand = "with" if there.mirrored else "without"
                    turn = (f" and --facing {there.facing}, {hand} "
                            f"--mirrored, as it was laid")
                raise _refused(
                    f"an iron farm laid before stands at --at, its chest at "
                    f"{chest}, on the floor at y {floor}; name --y {floor}, "
                    f"the floor it stands on{turn}, under a --name no session "
                    f"over it has used")
        placed = self.rule.turned(frame)
        if not self.empty:
            self.time = game_time(save)
        self.unseen = refuse_neighbors(save, placed,
                                       dimension=self._dimension)
        return placed


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = STONE, empty: bool = False, write: bool = False,
        name: str = "iron-farm", dimension: str | None = None,
        out=print) -> dict:
    """One session laying an iron farm on ``casing``, its local ``(0, 0, 0)``
    in the column ``(x, z)``: ``lamp_switch.lay`` with ``IronFarm(casing)``,
    made once the world and the name are checked and handed to it as
    :class:`Laid`, whose turn makes the session's own refusals; the label
    ``"iron farm"``, the floor block west of the chest's stand as the
    doorstep, ``proof="static"`` on any casing but stone, its first line
    ending with :data:`STOCKED` or :data:`EMPTY`, and, right after its result
    is described, unless ``empty``, :func:`bring`'s villagers and zombie,
    then :func:`use`'s line. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a ``Refused``
    -- the writer's, or the session's own -- with nothing written."""
    laid: list = []
    builders: list = []
    said: list = []
    # Read for its proof alone; a casing the rule refuses is refused by
    # lay's own call below, once the world and the name are checked.
    try:
        static = IronFarm(casing) != IronFarm(STONE)
    except (NBTError, TypeError, ValueError):
        static = True

    def rule() -> Laid:
        laid.append(Laid(IronFarm(casing), world, y_given=y is not None,
                         empty=empty, dimension=dimension))
        return laid[-1]

    def first(line: str) -> None:
        # The first line lay says is where the farm stands; it ends saying
        # who is brought into it, and what of it is not the game's word.
        if not said:
            line = "; ".join([line, EMPTY if empty else STOCKED]
                             + ([STATIC] if static else []))
        said.append(line)
        out(line)

    def before(b, placed) -> tuple:
        builders.append(b)
        return ()

    def then(placed) -> str:
        farm = laid[-1]
        if not farm.empty:
            out(bring(builders[-1], placed, farm.time, dimension=dimension))
        if farm.unseen:
            out(f"not looked at: {_counted(farm.unseen, 'chunk', 'chunks')} "
                f"in the {REACH} blocks round the farm the game never "
                f"generated, and a village it puts there may be in reach of "
                f"it")
        return use(placed, farm.rule, name=name)

    across, up, out_ = IronFarm.CHEST_STAND
    return lay(world, rule, x, z, label=LABEL,
               doorstep=(across - 1, up, out_), y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first, then=then, before=before,
               proof="static" if static else None)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the farm's local (0, 0, 0), one "
                             "in from the north-west corner of its box")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it, the lowest course of "
                             "its box; the ground there by default, so name "
                             "it, with another --name, on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the farm faces; south by default, "
                             "the chest then at its south-west corner")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the chest on the other side")
    parser.add_argument("--casing", default=STONE,
                        help="the block of its walls; any but "
                             "minecraft:stone is written on the static "
                             "checks alone")
    parser.add_argument("--empty", action="store_true",
                        help="bring no villager and no zombie")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, empty=args.empty,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
