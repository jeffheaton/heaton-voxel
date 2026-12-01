"""Lay a cane farm -- a row of columns of sugar cane behind glass, each cut
by its own piston as it grows three high, the harvest carried by hoppers
to a chest -- the guarded way.

    python examples/cane_farm.py <world> --at X Z            # a dry run
    python examples/cane_farm.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> cane-farm

``--at X Z`` is the column of the first column's hopper, under its mud
and its first cane, and ``--y`` the floor block there, by default the
ground there: the farm stands on the ground as it is, six blocks high.
Once the farm stands, the ground there is its top, so a second session
over a farm laid before names ``--y``.
``--facing`` and ``--mirrored`` turn the farm as a ``Frame`` does:
designed facing south, its columns run south from the first to the chest
at the row's end, the glass that closes them is on the east side, and the
water, the lamps, the pistons and the observers on the west. ``--count``
is how many columns of cane, 1 or more, 3 by default: the game ran 1, 2
and 3, and a longer row is written at ``tiled``, its proof saying so.
``--casing`` names the block of every casing cell, ``minecraft:stone`` by
default. The mud, the water, the glowstone lamps and the first cane of
each column are the farm's own: nothing is planted by hand. A player
takes the cane from the chest, standing on the floor block east of it,
and comes to it from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the farm and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. The static
checks do not judge an observer's pulse, so the farm is written only
where the game has run its layout, or a tiling of it: this example offers
no ``proof="static"``. A cane grown in a column of a farm laid before is
the farm's own, and a second session over it leaves it standing. A dry
run keeps even its snapshot out of the world, and a write that saves
nothing takes back the snapshot it took. ``--name`` is the worksite's
directory under the world's ``worksites`` and the machine's name,
``cane-farm`` by default, refused where it would not be one plain name on
every system.

Right after its result the session says where the first canes, the lamps
over each column's water and the chest stand, and then the rule's own
words for what is by hand and what is not (``CaneFarm.describe``): nothing
is planted by hand, the harvest is taken from the chest, and a column
whose first cane or mud is broken grows nothing until a cane is planted
on its mud by hand.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the farm cannot be made of
or one the game's verdicts do not cover, or a site they do not cover,
among them -- with the reason on stderr.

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

from heaton_voxel.craft.build.machines.canes import CaneFarm  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "cane farm"


def doorstep(count: int) -> tuple:
    """The doorstep of a farm of ``count`` columns: the floor block one
    beyond the chest's stand, local (across, up, out), designed facing
    south -- the chest stands at out ``count + 1``, the stand east of
    it."""
    return (2, -1, count + 1)


def _span(cells) -> str:
    """World ``cells`` in row order, said as the first and the last, or the
    one: ``(x0, y0, z0)..(x1, y1, z1)``."""
    if len(cells) == 1:
        return str(cells[0])
    return f"{cells[0]}..{cells[-1]}"


def use(placed, rule) -> str:
    """How the placed farm is used, said right after its result: where the
    first canes of ``rule`` -- the :class:`CaneFarm` that ``placed`` is a
    turn of -- the lamps over their water and the chest stand in the
    world, then the rule's own words for what is by hand and what is not,
    :meth:`CaneFarm.describe`, its sentences said on one line."""
    cell = placed.world_cell
    canes = _span([cell(cane) for cane in rule.canes])
    # Each column's lamp stands over its water, beside and over the mud
    # its cane grows from: CaneFarm.LAMP at (-1, 2, k).
    lamps = _span([cell((-1, 2, k)) for k in range(rule.count)])
    out = placed.world_ports()["out"]
    if rule.count == 1:
        first = "the first cane stands"
        lit = "the glowstone lamp over its water"
        light, leave = "lights it", "leave the lamp where it is"
    else:
        first = "the first canes stand"
        lit = "the glowstone lamps over their water"
        light, leave = "light them", "leave the lamps where they are"
    return (f"{first} at {canes}, behind glass, and {lit} at {lamps} "
            f"{light}, so that no monster spawns in the farm: {leave}; "
            f"each cane is cut as it grows "
            f"three high and the cane comes out in the chest at {out.cell}, "
            f"taken from it standing on {out.stand}. "
            + " ".join(rule.describe().splitlines()))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 3,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "cane-farm", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a cane farm of ``count`` columns on ``casing``,
    its first column's hopper in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``CaneFarm(count, casing=casing)``, made once
    the world and the name are checked, the label ``"cane farm"``, the
    player's :func:`doorstep` for ``count`` and, right after its result is
    described, :func:`use`'s line, every other argument handed on. What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or the writer's own ``Refused`` -- or
    the rule's own refusal of its arguments -- with nothing written."""
    made = []

    def rule() -> CaneFarm:
        made.append(CaneFarm(count, casing=casing))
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
                        help="the column of the first column's hopper")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the farm faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the glass on the other side")
    parser.add_argument("--count", type=int, default=3,
                        help="how many columns of cane, 1 or more; 3 by "
                             "default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, count=args.count, casing=args.casing,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
