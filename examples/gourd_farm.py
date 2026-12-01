"""Lay a gourd farm -- a row of grown pumpkin or melon stems, an observer
on each stem and a piston beyond each fruit, over a line of hoppers into a
chest -- the guarded way.

    python examples/gourd_farm.py <world> --at X Z            # a dry run
    python examples/gourd_farm.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> gourd-farm

``--at X Z`` is the column of the first stem, over its farmland and the
first hopper, and ``--y`` the floor block there, by default the ground
there: the farm stands on the ground as it is -- and once it stands, the
ground there is its top, so a second session over a farm laid before
names ``--y``. ``--facing`` and ``--mirrored`` turn the farm as a
``Frame`` does: designed facing south, its units run east from the first
stem to the chest at the row's end, each stem's fruit grows east of it,
and the glass beside each fruit faces north and south. ``--count`` is how many stems, 1 or more, 3 by default:
the game ran 1, 2 and 3, and a longer row is written at ``tiled``, its
proof saying so. ``--gourd`` is ``pumpkin``, the default, or ``melon``.
``--casing`` names the block of every casing cell, ``minecraft:stone`` by
default. The farmland, the mud, the water, the glowstone lamps and the
stems, grown, are the farm's own: nothing is planted by hand. A player
takes the harvest from the chest, standing on the floor block in front of
it, and comes to it from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the farm and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. The static
checks do not judge an observer's pulse, so the farm is written only
where the game has run its layout, or a tiling of it: this example offers
no ``proof="static"``. A fruit grown beside a stem of a farm laid before,
and the stem attached to it, are the farm's own, and a second session over
it leaves them standing. A dry run keeps even its snapshot out of the
world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites``
and the machine's name, ``gourd-farm`` by default, refused where it would
not be one plain name on every system.

Right after its result the session says where the stems, the lamps beside
them and the chest stand; that ``random_tick_speed`` is not to be set far
past 100, the one fault the farm's design knows of; and then the rule's
own words for what is by hand and what is not (``GourdFarm.describe``):
nothing is planted by hand, the harvest is taken from the chest, and a
broken stem is replanted by hand.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the farm cannot be made of
or one the game's verdicts do not cover, a gourd it does not grow, or a
site the verdicts do not cover, among them -- with the reason on stderr.

The farm holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so the first line names the site's hash class
and, at a site whose footprint crosses a hash seam, how far to move it
onto one a verdict can cover.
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

from heaton_voxel.craft.build.machines.gourds import GourdFarm  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "gourd farm"

#: What each gourd's fruit drops into the chest, as the line says it.
HARVEST = {"pumpkin": "pumpkins", "melon": "melon slices"}


def doorstep(count: int) -> tuple:
    """The doorstep of a farm of ``count`` stems: the floor block one
    beyond the chest's stand, local (across, up, out), designed facing
    south -- the chest stands at across ``3 count``, the stand in front of
    it."""
    return (3 * count, -1, 2)


def _span(cells) -> str:
    """World ``cells`` in row order, said as the first and the last, or the
    one: ``(x0, y0, z0)..(x1, y1, z1)``."""
    if len(cells) == 1:
        return str(cells[0])
    return f"{cells[0]}..{cells[-1]}"


def use(placed, rule) -> str:
    """How the placed farm is used, said right after its result: where the
    stems of ``rule`` -- the :class:`GourdFarm` that ``placed`` is a turn
    of -- the lamps beside them and the chest stand in the world, the
    caution on ``random_tick_speed``, then the rule's own words for what is
    by hand and what is not, :meth:`GourdFarm.describe` in ``placed``'s
    frame."""
    cell = placed.world_cell
    stems = _span([cell(stem) for stem in rule.stems])
    lamps = _span([cell(lamp) for lamp in rule.lamps])
    out = placed.world_ports()["out"]
    if rule.count == 1:
        first, lit = "the stem stands", "the glowstone lamp beside it"
        leave = "leave the lamp where it is"
    else:
        first, lit = "the stems stand", "the glowstone lamps beside them"
        leave = "leave the lamps where they are"
    return (f"{first} at {stems}, grown, lit by {lit} at {lamps}, so that "
            f"a stem grows under a roof and no monster spawns in the farm: "
            f"{leave}; each fruit is cut as it grows "
            f"and the {HARVEST[rule.gourd]} come out in the chest at "
            f"{out.cell}, taken from it standing on {out.stand}; do not set "
            f"random_tick_speed far past 100: at 1,000 a stem fruits again "
            f"about six seconds after it is cut, and well past that one can "
            f"fruit over what the last fruit dropped before the hoppers have "
            f"taken it, which then rises out of the farm and is lost. "
            f"{rule.describe(placed.frame)}")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 3,
        gourd: str = "pumpkin", casing: str = "minecraft:stone",
        write: bool = False, name: str = "gourd-farm",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a ``gourd`` farm of ``count`` stems on
    ``casing``, its first stem in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``GourdFarm(count, gourd=gourd,
    casing=casing)``, made once the world and the name are checked, the
    label ``"gourd farm"``, the player's :func:`doorstep` for ``count``
    and, right after its result is described, :func:`use`'s line, every
    other argument handed on. What it says, returns and raises is
    ``lay``'s: ``{"result", "report", "problems", "saved", "diff"}``, or
    the writer's own ``Refused`` -- or the rule's own refusal of its
    arguments -- with nothing written."""
    made = []

    def rule() -> GourdFarm:
        made.append(GourdFarm(count, gourd=gourd, casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep(count),
               y=y, facing=facing, mirrored=mirrored, write=write,
               name=name, dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the first stem")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the farm faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the row runs the other way")
    parser.add_argument("--count", type=int, default=3,
                        help="how many stems, 1 or more; 3 by default")
    parser.add_argument("--gourd", default="pumpkin",
                        choices=GourdFarm.GOURDS,
                        help="what it grows; pumpkin by default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, count=args.count, gourd=args.gourd,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
