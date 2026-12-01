"""Lay a smelter array -- a row of furnaces, each fed at its own two
hoppers, whose output one line of hoppers carries to a chest at the row's
end -- the guarded way.

    python examples/smelter_array.py <world> --at X Z            # a dry run
    python examples/smelter_array.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> smelter-array

``--at X Z`` is the column of the first furnace, and ``--y`` the floor
block there, by default the ground there: the array stands on the ground
as it is, the first furnace's collecting hopper in the cell over that
block. Once the array stands, the ground there is its top, so a second
session over an array laid before names ``--y``. ``--facing`` and ``--mirrored`` turn the array as a ``Frame`` does:
designed facing south, its furnaces' fronts face south, the row runs east
to the chest at its end, and the fuel hoppers stand behind the furnaces,
on the north side. ``--count`` is how many furnaces, 1 to 25, 3 by
default: the game ran 1, 2 and 3, and a longer row is written at
``tiled``, its proof saying so. ``--ore`` is what it is fed, one of the
three raw ores whose recipes were read off the game -- raw iron, raw gold
or raw copper -- raw iron by default; the array is the same blocks
whatever it is fed, and the ore is only what the session tells you to put
in. ``--casing`` names the block under each fuel hopper,
``minecraft:stone`` by default. A player takes the ingots from the chest,
standing on the floor block in front of it, and comes to it from the
block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the array and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves; the static checks do not judge the route from a furnace to the
chest, and its result says so -- the aftercare, the checks, and only then
the save. A dry run keeps even its snapshot out of the world, and a write
that saves nothing takes back the snapshot it took. ``--name`` is the
worksite's directory under the world's ``worksites`` and the machine's
name, ``smelter-array`` by default, refused where it would not be one
plain name on every system. This example offers no ``proof="static"``.

Right after its result the session says where each furnace's two hoppers
and the chest are, and then the rule's own words for what is by hand and
what is not (``SmelterArray.describe``): each furnace is fed and fueled
by hand at its own two hoppers, the ingots are taken from the chest by
hand, and an item a furnace cannot smelt stops it until it is taken out.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the array cannot be made of
or one the game's verdicts do not cover, a count past 25 or an ore it
does not smelt among them -- with the reason on stderr.

The array holds no dust and no piston, so a verdict of it covers every
site, and the first line says so.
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

from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines.smelters import (  # noqa: E402
    SmelterArray)
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "smelter array"


def doorstep(count: int) -> tuple:
    """The doorstep of an array of ``count`` furnaces: the floor block one
    beyond the chest's stand, local (across, up, out), designed facing
    south -- the chest stands at across ``count``, the stand in front of
    it."""
    return (count, -1, 2)


def _span(cells) -> str:
    """World ``cells`` in row order, said as the first and the last, or the
    one: ``(x0, y0, z0)..(x1, y1, z1)``."""
    if len(cells) == 1:
        return str(cells[0])
    return f"{cells[0]}..{cells[-1]}"


def use(placed, rule) -> str:
    """How the placed array is used, said right after its result: where
    the ore hoppers, the fuel hoppers and the chest of ``rule`` -- the
    :class:`SmelterArray` that ``placed`` is a turn of -- stand in the
    world, then the rule's own words for what is by hand and what is not,
    :meth:`SmelterArray.describe` in ``placed``'s frame."""
    cell = placed.world_cell
    ores = _span([cell(hopper) for hopper in rule.ore_hoppers])
    fuels = _span([cell(hopper) for hopper in rule.fuel_hoppers])
    out = placed.world_ports()["out"]
    if rule.count == 1:
        top, behind = "the hopper on top of the furnace", "the hopper behind it"
    else:
        top, behind = ("the hoppers on top of the furnaces",
                       "the hoppers behind them")
    return (f"feed {_bare(rule.ore)} into {top} at {ores} and "
            f"{_bare(stock.FUEL)} into {behind} at {fuels}; the "
            f"{_bare(rule.ingot)} comes out in the chest at "
            f"{out.cell}, taken from it standing on {out.stand}. "
            f"{rule.describe(placed.frame)}")


def _bare(item: str) -> str:
    """An id as the words say it: its name less the namespace, each
    underscore a space."""
    return item.split(":", 1)[-1].replace("_", " ")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 3,
        ore: str = stock.SMELTABLE, casing: str = "minecraft:stone",
        write: bool = False, name: str = "smelter-array",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a smelter array of ``count`` furnaces on
    ``casing``, told to be fed ``ore``, its first furnace in the column
    ``(x, z)``: ``lamp_switch.lay`` with ``SmelterArray(count,
    casing=casing, ore=ore)``, made once the world and the name are
    checked, the label ``"smelter array"``, the player's
    :func:`doorstep` for ``count`` and, right after its result is
    described, :func:`use`'s line, every other argument handed on. What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or the writer's own ``Refused`` -- or
    the rule's own refusal of its arguments -- with nothing written."""
    made = []

    def rule() -> SmelterArray:
        made.append(SmelterArray(count, casing=casing, ore=ore))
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
                        help="the column of the first furnace")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the way the furnaces' fronts face; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the row runs the other way")
    parser.add_argument("--count", type=int, default=3,
                        help="how many furnaces, 1 to 25; 3 by default")
    parser.add_argument("--ore", default=stock.SMELTABLE,
                        help="what it is fed: raw iron, raw gold or raw "
                             "copper; raw iron by default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block under each fuel hopper")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, count=args.count, ore=args.ore,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
