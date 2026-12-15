"""Lay a piston harvester -- a row of nether wart on soul sand, every plant
cut at once by a row of plain pistons on one floor lever's line, each piece
pushed into a gutter over one line of hoppers to a chest -- the guarded way.

    python examples/piston_harvester.py <world> --at X Z            # a dry run
    python examples/piston_harvester.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> piston-harvester

``--at X Z`` is the column of the first plant's soul sand, and ``--y`` the
ground block under it, by default the ground there: the row stands on the
ground as it is, its box beginning one block over it, four blocks high
with its lever. Once the row stands, the ground there is its top, so a
second session over a row laid before names ``--y``: one under the low y
of the box the first session's first line printed. ``--facing`` and
``--mirrored`` turn the row as a ``Frame`` does: designed facing south,
its plants run south from the row's head to the chest at its end, the
gutter and the hoppers on the west side, the pistons on the east, and the
lever three blocks up at the row's end. ``--count`` is how many plants, 1
to 14, 6 by default: the game ran 1, 2, 3 and 14, and 4 to 13 are written
at ``tiled``, their proof saying so. A count above 14 is refused in the
rule's own words: one lever's dust line carries fourteen plants, and plant
0's piston would never fire past them. ``--crop`` names the crop,
``minecraft:nether_wart`` by default and the one the rule cuts: a farmland
crop -- wheat, carrots, potatoes, beetroots -- is refused in the rule's
own words, since the arm stands over its farmland and turns it to dirt.
``--casing`` names the block of every casing cell, ``minecraft:stone`` by
default; the soul sand, the glass, the glowstone over each plant and the
line's bed are the row's own whatever it names. Only stone has been run in
the game, so any other casing is refused here until a verdict for it is
recorded: the writer's refusal offers ``proof="static"``, which this
example does not pass. A casing of one's own is earned by recording its
verdict with ``tools/bench_machine.py --record`` and writing the row
through ``Builder(verdicts=)`` in a session of one's own. A player takes
the wart from the chest, standing in the cell before its front, and comes
to it from the floor block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the row and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the motion check among them, which replays each piston's cut and
its return -- the aftercare, the checks, and only then the save. The row
is written where the game has run its layout, or a tiling of it: this
example offers no other proof. The writer plants the row ripe. A plant
cell a cut left empty is planted again by a second session over the row,
and a plant growing there is left as it stands. A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes back the
snapshot it took. ``--name`` is the worksite's directory under the
world's ``worksites`` and the machine's name, ``piston-harvester`` by
default, refused where it would not be one plain name on every system.

Right after its result the session says, by their world cells, where the
plants, the lever and the chest stand: that the row is planted ripe, to
pull the lever and push it back, to take the wart from the chest, to
replant by hand on the soul sand from the gutter side, and that laying it
again with ``--y`` -- one under the low corner of the box the first line
printed -- replants what was cut and keeps what is growing; that the
lever's port, ``harvest``, is ``walked=False``, so the writer names the
walk to it not judged; and then the rule's own words for the rest
(``PistonHarvester.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a count or a crop the rule refuses,
a casing the row cannot be made of or one the game's verdicts do not
cover, or a site they do not cover, among them -- with the reason on
stderr.

The row holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so the first line names the site's hash class
and, at a site whose footprint crosses a hash seam, how far to move it
onto one a verdict can cover, and the writer's refusal of such a site
names the same shifts.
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

from heaton_voxel.craft.build.machines.harvester import (  # noqa: E402
    PistonHarvester)
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "piston harvester"

#: The lines of ``PistonHarvester.describe`` the ``use`` line does not
#: repeat, by how each begins: how a cut row is replanted, and where the
#: lever stands, which the line says itself with world cells.
_NOT_SAID = ("A cut leaves each plant's cell empty",
             "The lever stands three blocks up")


def doorstep(count: int) -> tuple:
    """The doorstep of a row of ``count`` plants: the floor block one
    beyond the chest's stand, local (across, up, out), designed facing
    south -- the chest stands at ``(-1, 0, count)`` with its front west,
    its stand the cell before that front, ``(-2, 0, count)``, on the
    ground block ``(-2, -1, count)``."""
    return (-3, -1, count)


def _span(cells) -> str:
    """World ``cells`` in row order, said as the first and the last, or the
    one: ``(x0, y0, z0)..(x1, y1, z1)``."""
    if len(cells) == 1:
        return str(cells[0])
    return f"{cells[0]}..{cells[-1]}"


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`PistonHarvester.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def use(placed, rule) -> str:
    """How the placed row is used, said right after its result: where the
    plants of ``rule`` -- the :class:`PistonHarvester` that ``placed`` is a
    turn of -- the gutter's glass wall beside them, the lever and the chest
    stand in the world; that the row is planted ripe, to pull the lever and
    push it back, to take the wart from the chest, to replant by hand on
    the soul sand from the gutter side, and the floor a second session
    names as ``--y``, one under the low corner of the box, which replants
    what was cut and keeps what is growing; that the lever's port,
    ``harvest``, is walked to by nobody (``walked=False``), so the writer
    names the walk to it not judged; then :func:`described`."""
    cell = placed.world_cell
    n = rule.count
    plants = _span([cell(plant) for plant in rule.plants])
    walls = _span([cell((-2, 1, k)) for k in range(n)])
    lever = placed.world_ports()["harvest"].cell
    chest, stand = cell(rule.chest), cell((-2, 0, n))
    floor = placed.box()[0][1] - 1
    if n == 1:
        first = "the plant stands"
        wall = "the gutter's glass wall beside it"
    else:
        first = "the plants stand"
        wall = "the gutter's glass wall beside them"
    return (f"{first} at {plants}, on soul sand under glowstone, planted "
            f"ripe; the lever stands at {lever}, three blocks up at the "
            f"row's end, with nothing to stand on beside it: reach it from "
            f"the ground beside the chest -- its port, harvest, is "
            f"walked=False, so the writer names the walk to it not judged; "
            f"pull it, push it back, and take the wart from the chest at "
            f"{chest}, standing at {stand}; a cut leaves each plant's cell "
            f"empty: replant by hand on the soul sand from the gutter side, "
            f"breaking {wall}, at {walls}, planting through the gutter and "
            f"putting the glass back, or lay the row again with --y {floor}, "
            f"one under the low corner of the box the first line printed, "
            f"which replants what was cut and keeps what is growing. "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 6,
        casing: str = "minecraft:stone", crop: str = "minecraft:nether_wart",
        write: bool = False, name: str = "piston-harvester",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a piston harvester of ``count`` plants of
    ``crop`` on ``casing``, its first plant's soul sand in the column
    ``(x, z)``: ``lamp_switch.lay`` with ``PistonHarvester(count,
    casing=casing, crop=crop)``, made once the world and the name are
    checked, the label ``"piston harvester"``, the player's
    :func:`doorstep` for ``count`` and, right after its result is
    described, :func:`use`'s line, every other argument handed on. What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or the writer's own ``Refused`` -- or
    the rule's own refusal of its arguments, a count above 14 or a
    farmland crop among them -- with nothing written."""
    made = []

    def rule() -> PistonHarvester:
        made.append(PistonHarvester(count, casing=casing, crop=crop))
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
                        help="the column of the first plant's soul sand")
    parser.add_argument("--y", type=int, default=None,
                        help="the ground block under it; the ground there by "
                             "default, so name it on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the row faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the gutter on the other side")
    parser.add_argument("--count", type=int, default=6,
                        help="how many plants, 1 to 14; 6 by default")
    parser.add_argument("--crop", default="minecraft:nether_wart",
                        help="the crop it cuts: minecraft:nether_wart, the "
                             "default and the only one; a farmland crop is "
                             "refused")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell; only "
                             "minecraft:stone has been run in the game, and "
                             "any other is refused until a verdict for it is "
                             "recorded (tools/bench_machine.py --record) and "
                             "the row written through Builder(verdicts=)")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, count=args.count, casing=args.casing,
        crop=args.crop, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
