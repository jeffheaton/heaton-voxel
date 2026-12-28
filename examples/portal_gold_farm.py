"""Lay a portal gold farm -- a lit nether portal in a closed tower, whose
zombified piglins walk off its beam after a turtle egg, fall and die, and
leave gold nuggets in a chest -- the guarded way.

    python examples/portal_gold_farm.py <world> --at X Z            # a dry run
    python examples/portal_gold_farm.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> portal-gold-farm

``--at X Z`` is the column of the farm's local ``(0, 0, 0)``, and ``--y`` the
floor block under it, by default the ground there: the farm's box begins one
block west and north of it and in the floor course itself, and stands 50
high. ``--width`` is how many blocks wide the portal is, 2 to 21, 21 by
default, the widest the game keeps; it is always 21 high. ``--facing`` and
``--mirrored`` turn the farm as a ``Frame`` does: designed facing south, the
chest stands at its east end, opened from the floor east of it. ``--casing``
names the block of its walls, ``minecraft:stone`` by default. On stone the
game ran the farm 2, 3, 4 and 21 wide, and the widths between are written at
``tiled``, on those runs; on any other casing it is a layout the game has not
run, so it is written at ``proof="static"``, on the writer's static checks,
and the first line says so.

**The portal is real.** The first line says so, and that it is sealed in: a
player who breaks into the tower and stands in it goes to the nether.
Nothing else is: no mob is written, since the portal makes its own.

How often one comes is the world's to say, by its game rule
``random_tick_speed`` and its difficulty. Right after its result the session
gives a ``/summon`` command for a zombified piglin in the portal's bottom
cell furthest from the egg, so that the walk, the fall and the chest can be
tried without waiting on chance -- its ``PortalCooldown`` keeps it from going
through -- then the figure the writer reads off the two, which is arithmetic
and never a promise, and how near a player must stay. The session never
writes a game rule: raising ``random_tick_speed`` hurries every crop, sapling
and lava in the chunks round a player too.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's. A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes back the
snapshot it took. ``--name`` is the worksite's directory under the world's
``worksites`` and the machine's name, ``portal-gold-farm`` by default,
refused where it would not be one plain name on every system.

A second session over a farm laid before names ``--y``, the low corner of
the box the first line printed, the ``--width`` it was laid at, and another
``--name``, since under the first one's it finds its own saved build as
drift and is refused; it writes nothing over a farm that stands. One with no
``--y`` that finds a farm at ``--at``, of any width and whichever way it was
turned, is refused in the session's own words before anything is opened,
naming that floor, since the ground it would read is the farm's own top.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not what
was built, a save left unaccepted beside its snapshot; 2 when the session or
the writer refused or something failed, with the reason on stderr.
"""

from __future__ import annotations

import argparse
import os
import sys

# Make the modules importable when run from anywhere, and lamp_switch.py,
# beside this file, with them.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from heaton_voxel.craft.build.machines.goldfarm import (  # noqa: E402
    PortalGoldFarm)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    ZOMBIFIED_PIGLIN)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import COMPASS, Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "portal gold farm"

#: The casing the game ran.
STONE = "minecraft:stone"

#: What the first line ends with.
REAL = ("its portal is real, and sealed in: whoever breaks into the tower "
        "and stands in it goes to the nether")

#: What it says besides of a farm on any other casing than stone.
STATIC = ("a casing other than minecraft:stone is a layout the game has not "
          "run, so it is written at proof='static', on the writer's static "
          "checks: its water, its frame and its hoppers are judged, and what "
          "the portal makes, the walk and the fall are not")

#: The game rule how often a piglin comes turns on, as the writer's line of
#: it names it, and the ticks a summoned one is kept from going through.
TICKS = "random_tick_speed"
COOLDOWN = 300

#: The up of the farm's top course, the frame's.
TOP = PortalGoldFarm.DROP + 2 + PortalGoldFarm.HEIGHT

#: The cells of a farm laid before that a session with no ``--y`` looks for,
#: local, the same at any width: two of the hoppers, and the beam and the
#: frame's top over ``--at``, each by its block alone. Its chest, one past
#: the last hopper, says how wide it is (:func:`laid_before`).
MARKERS = ((0, 0, 9), (1, 0, 9), (0, PortalGoldFarm.DROP + 1, 0),
           (0, TOP, 0))

#: The lines of ``PortalGoldFarm.describe`` the ``use`` line does not repeat,
#: by how each begins: the rate, which the writer reads off the world.
_NOT_SAID = ("One comes about every",)


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def laid_before(save, rule, frame, *, dimension: str | None = None):
    """Where a farm laid before stands at ``frame``'s column, whatever its
    width and whichever way it was turned: ``(found, width, chest)``, the
    :class:`Frame` it has there, how wide it is and its chest's world cell,
    each of :data:`MARKERS` holding ``rule``'s block of it in ``save``; None
    where none stands. ``frame``'s own turn is tried first, then the seven
    others, each on every floor from ``frame``'s own down to one under the
    farm's top."""
    x, top, z = frame.origin
    blocks = rule.circuit().blocks
    names = [blocks[local].name for local in MARKERS]
    chest = blocks[rule.chest].name
    turns = sorted(((facing, mirrored) for facing in COMPASS
                    for mirrored in (False, True)),
                   key=lambda turn: turn != (frame.facing, frame.mirrored))
    for facing, mirrored in turns:
        for floor in range(top, top - TOP - 2, -1):
            there = Frame((x, floor, z), facing, mirrored=mirrored)

            def holds(local, name) -> bool:
                # A machine's frame has its origin at the floor block under
                # the rule's (0, 0, 0).
                across, up, out = local
                state = save.get_block(*there.cell(across, up + 1, out),
                                       dimension=dimension)
                return state is not None and state.name == name

            if not all(map(holds, MARKERS, names)):
                continue
            for width in range(PortalGoldFarm.NARROWEST,
                               PortalGoldFarm.WIDEST + 1):
                if holds((width, 0, 9), chest):
                    return there, width, there.cell(width, 1, 9)
    return None


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`PortalGoldFarm`
    whose ``turned`` it hands on, once -- where no ``--y`` was given
    (``y_given`` false) -- :func:`laid_before` has found no farm laid before
    at the turn's column, and its ``casing``."""

    def __init__(self, rule: PortalGoldFarm, world, *, y_given: bool,
                 dimension: str | None = None):
        self.rule = rule
        self._world = world
        self._y_given = y_given
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        if not self._y_given:
            found = laid_before(_load(self._world), self.rule, frame,
                                dimension=self._dimension)
            if found is not None:
                there, width, chest = found
                floor = there.origin[1]
                laid = ""
                if width != self.rule.width:
                    laid += f", --width {width}"
                if (there.facing, there.mirrored) != (frame.facing,
                                                      frame.mirrored):
                    hand = "with" if there.mirrored else "without"
                    laid += f", --facing {there.facing}, {hand} --mirrored"
                if laid:
                    laid += ", as it was laid"
                fault = (f"a portal gold farm {width} wide laid before "
                         f"stands at --at, its chest at {chest}, on the "
                         f"floor at y {floor}; name --y {floor}, the floor "
                         f"it stands on{laid}, under a --name no session "
                         f"over it has used")
                raise Refused(f"{fault}. Nothing was written",
                              faults=[fault])
        return self.rule.turned(frame)


def summon(placed, rule) -> str:
    """The command that makes one zombified piglin in the portal's bottom
    cell furthest from the egg, in ``placed``, a turn of ``rule``: with the
    whole beam to walk, and kept from going through by its cooldown, which a
    mob keeps while it stands in a portal."""
    x, y, z = placed.world_cell(rule.far_corner)
    return (f"/summon {ZOMBIFIED_PIGLIN} {x} {y} {z} "
            f"{{PortalCooldown:{COOLDOWN}}}")


def rate(result) -> list:
    """What ``result``, the writer's, names of how often a piglin comes in
    this world, in its own words: its line of the world's
    ``random_tick_speed``."""
    return [entry for entry in result.unjudged if TICKS in entry]


def again(placed, rule) -> str:
    """What a second session over the placed farm names of it: its ``--y``,
    and its width, its turn and its casing where they are not the
    defaults."""
    named = f"--y {placed.world_cell((0, -1, 0))[1]}"
    if rule.width != PortalGoldFarm.WIDEST:
        named += f" --width {rule.width}"
    if placed.frame.facing != "south":
        named += f" --facing {placed.frame.facing}"
    if placed.frame.mirrored:
        named += " --mirrored"
    if rule != PortalGoldFarm(rule.width, STONE):
        named += f" --casing {rule.casing}"
    return named


def use(placed, rule, result, *, name: str = "portal-gold-farm") -> str:
    """How the placed farm is kept, said right after ``result``, the
    writer's: how often a piglin comes (:func:`rate`); by their world cells
    the chest and the floor it is opened from; what a second session names
    (:func:`again`); then the rule's own words, less those :data:`_NOT_SAID`
    names."""
    cell = placed.world_cell
    words = " ".join(line for line in rule.describe().splitlines()
                     if not line.startswith(_NOT_SAID))
    return "; ".join(rate(result) + [
        f"open the chest at {cell(rule.chest)} standing on "
        f"{cell(rule.chest_stand)}",
        f"a second session over this farm names {again(placed, rule)}, its "
        f"floor the low corner of the box the first line printed, since once "
        f"it stands the ground here is its own top, and another --name -- "
        f"{name}-again, say -- since under {name} it finds its own saved "
        f"build as drift and is refused"]) + ". " + words


def run(world, x: int, z: int, *, y: int | None = None, width: int = 21,
        facing: str = "south", mirrored: bool = False,
        casing: str = STONE, write: bool = False,
        name: str = "portal-gold-farm", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a portal gold farm ``width`` wide on ``casing``,
    its local ``(0, 0, 0)`` in the column ``(x, z)``: ``lamp_switch.lay``
    with ``PortalGoldFarm(width, casing)``, made once the world and the name
    are checked and handed to it as :class:`Laid`, whose turn refuses a
    session with no ``y`` over a farm laid before; the label ``"portal gold
    farm"``, the floor block east of the chest's stand as the doorstep,
    ``proof="static"`` on any casing but stone, its first line ending with
    :data:`REAL`, and, right after its result is described, the command of
    :func:`summon` on a line of its own, then :func:`use`'s line of the
    placed farm and the writer's result. What it says, returns
    and raises is ``lay``'s: ``{"result", "report", "problems", "saved",
    "diff"}``, or a ``Refused`` -- the writer's, or the session's own -- with
    nothing written."""
    made: list = []
    said: list = []
    # Read for its proof alone; a casing the rule refuses is refused by
    # lay's own call below, once the world and the name are checked.
    try:
        static = (PortalGoldFarm(2, casing).casing
                  != PortalGoldFarm(2, STONE).casing)
    except (NBTError, TypeError, ValueError):
        static = True

    def rule() -> Laid:
        made.append(Laid(PortalGoldFarm(width, casing), world,
                         y_given=y is not None, dimension=dimension))
        return made[-1]

    def first(line: str) -> None:
        # The first line lay says is where the farm stands; it ends saying
        # the portal is real, and what of it is not the game's word.
        if not said:
            line = "; ".join([line, REAL] + ([STATIC] if static else []))
        said.append(line)
        out(line)

    def doorstep(placed) -> tuple:
        across, up, on = made[-1].rule.chest_stand
        return (across + 1, up, on)

    def then(placed, result) -> str:
        farm = made[-1].rule
        # On a line of its own, the command last, to be copied whole.
        out(f"to try it without waiting on chance: a piglin made this way, in "
            f"the portal's corner furthest from the egg, walks off the beam, "
            f"falls and dies, and leaves a gold nugget half the time: "
            f"{summon(placed, farm)}")
        return use(placed, farm, result, name=name)

    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first, then_result=then,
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
    parser.add_argument("--width", type=int, default=PortalGoldFarm.WIDEST,
                        help="how many blocks wide the portal is, 2 to 21")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the farm faces; south by default, "
                             "the chest then at its east end")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the chest at the other end")
    parser.add_argument("--casing", default=STONE,
                        help="the block of its walls; any but "
                             "minecraft:stone is written on the static "
                             "checks alone")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, width=args.width,
        facing=args.facing, mirrored=args.mirrored, casing=args.casing,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
