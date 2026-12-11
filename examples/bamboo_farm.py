"""Lay a bamboo farm -- a row of bamboo capped two high behind glass, every
upper piece cut at once by a row of pistons on one floor lever's line, the
harvest carried by hoppers to a chest -- the guarded way.

    python examples/bamboo_farm.py <world> --at X Z            # a dry run
    python examples/bamboo_farm.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> bamboo-farm

``--at X Z`` is the column of the first column's east hopper, under its
mud and its base, and ``--y`` the floor block there, by default the ground
there: the farm stands on the ground as it is, six blocks high with its
lever. Once the farm stands, the ground there is its top, so a second
session over a farm laid before names ``--y``.
``--facing`` and ``--mirrored`` turn the farm as a ``Frame`` does:
designed facing south, its columns run south from the end wall to the
chest at the row's end, the drop shaft and the chest on the west side,
the lamps and the pistons on the east, and the lever on the roof over the
row's end. ``--count`` is how many columns of bamboo, 1 to 7, 3 by
default: the game ran 1, 2, 3 and 7, and 4, 5 and 6 are written at
``tiled``, their proof saying so. A count above 7 is refused in the
rule's own words: one lever's dust line carries seven units, and column
0's piston would never fire past them. ``--casing`` names the block of
every casing cell, ``minecraft:stone`` by default; the line's bed is
glass whatever it names. Only stone has been run in the game, so any other
casing is refused here until a verdict for it is recorded: the writer's
refusal offers ``proof="static"``, which this example does not pass. A
casing of one's own is
earned by recording its verdict with ``tools/bench_machine.py --record``
and writing the farm through ``Builder(verdicts=)`` in a session of one's
own. The mud, the glowstone lamps and each column's
base are the farm's own: nothing is planted by hand. A player takes the
bamboo from the chest, standing in the cell before its front, and comes
to it from the floor block one further: the doorstep. The lever is
reached by climbing onto the farm's glass roof.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the farm and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. The farm is
written where the game has run its layout, or a tiling of it: this
example offers no ``proof="static"``. A piece of bamboo grown in a cut
cell of a farm laid before is the farm's own, and a second session over
it leaves it standing. A dry run keeps even its snapshot out of the
world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites``
and the machine's name, ``bamboo-farm`` by default, refused where it
would not be one plain name on every system.

Right after its result the session says where the bases, their lamps,
the lever and the chest stand, that the lever stands on the farm's roof,
five blocks up, with nothing a player walks to beside it -- its port,
``cut``, is ``walked=False``, so the writer names the walk to it not
judged -- the floor a second session names as ``--y``, and then the
rule's own words for how the farm is worked (wait for every stalk to
stand two high, pull the lever, push it back) and for what is by hand and
what is not, and what a later earthwork takes (``BambooFarm.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a count the rule refuses, a casing
the farm cannot be made of or one the game's verdicts do not cover, or a
site they do not cover, among them -- with the reason on stderr.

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

from heaton_voxel.craft.build.machines.bamboo import BambooFarm  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "bamboo farm"

#: The lines of ``BambooFarm.describe`` the ``use`` line does not repeat,
#: by how each begins: the lever's, which the line says itself with the
#: lever's world cell. Its later earthwork's line is said: craft reads
#: bamboo as built, neither vegetation nor a tree, so a grade over it is
#: refused and ``clear_vegetation`` leaves it, while its mud is natural
#: ground, which an earthwork takes (``build._common._takes``).
_NOT_SAID = ("The lever stands on top of the farm",)


def doorstep(count: int) -> tuple:
    """The doorstep of a farm of ``count`` units: the floor block one
    beyond the chest's stand, local (across, up, out), designed facing
    south -- the chest stands at ``(-1, 0, 2 count)`` with its front west,
    its stand the cell before that front, ``(-2, 0, 2 count)``, on the
    floor block ``(-2, -1, 2 count)``."""
    return (-3, -1, 2 * count)


def _span(cells) -> str:
    """World ``cells`` in row order, said as the first and the last, or the
    one: ``(x0, y0, z0)..(x1, y1, z1)``."""
    if len(cells) == 1:
        return str(cells[0])
    return f"{cells[0]}..{cells[-1]}"


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`BambooFarm.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def use(placed, rule) -> str:
    """How the placed farm is used, said right after its result: where the
    bases of ``rule`` -- the :class:`BambooFarm` that ``placed`` is a turn
    of -- the lamps beside them, the lever and the chest stand in the
    world; that the lever stands on the farm's roof, five blocks up, its
    port ``cut`` walked to by nobody (``walked=False``), so the writer
    names the walk to it not judged; the floor a second session names as
    ``--y``; then :func:`described`, which says how it is worked."""
    cell = placed.world_cell
    t = rule.tail
    bases = _span([cell(base) for base in rule.bases])
    lamps = _span([cell((1, 2, 2 * j)) for j in range(rule.count)])
    lever = placed.world_ports()["cut"].cell
    chest, stand = cell(rule.chest), cell((-2, 0, t))
    floor = placed.world_cell((0, -1, 0))[1]
    if rule.count == 1:
        first = "the base stands"
        lit = "the glowstone lamp beside it"
        light = "lights its cut cell and keeps"
        leave = "leave the lamp where it is"
    else:
        first = "the bases stand"
        lit = "the glowstone lamps beside them"
        light = "light their cut cells and keep"
        leave = "leave the lamps where they are"
    return (f"{first} at {bases}, behind glass, and {lit} at {lamps} "
            f"{light} monsters off the mud: {leave}; the lever "
            f"stands at {lever}, on the farm's glass roof, five blocks up, "
            f"with nothing to stand on beside it: climb onto the roof to "
            f"reach it -- its port, cut, is walked=False, so the writer "
            f"names the walk to it not judged; the pieces it cuts come out "
            f"in the chest at {chest}, taken from it standing at "
            f"{stand}; a second session over this farm names --y {floor}, "
            f"since once it stands the ground here is its roof. "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 3,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "bamboo-farm", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a bamboo farm of ``count`` units on ``casing``,
    its first column's east hopper in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``BambooFarm(count, casing=casing)``, made
    once the world and the name are checked, the label ``"bamboo farm"``,
    the player's :func:`doorstep` for ``count`` and, right after its
    result is described, :func:`use`'s line, every other argument handed
    on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or the writer's own
    ``Refused`` -- or the rule's own refusal of its arguments, a count
    above 7 among them -- with nothing written."""
    made = []

    def rule() -> BambooFarm:
        made.append(BambooFarm(count, casing=casing))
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
                        help="the column of the first column's east hopper")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default, so name it on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the farm faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the shaft on the other side")
    parser.add_argument("--count", type=int, default=3,
                        help="how many columns of bamboo, 1 to 7; 3 by "
                             "default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell; only "
                             "minecraft:stone has been run in the game, and "
                             "any other is refused until a verdict for it is "
                             "recorded (tools/bench_machine.py --record) and "
                             "the farm written through Builder(verdicts=)")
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
