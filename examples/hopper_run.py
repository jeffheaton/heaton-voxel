"""Lay a hopper run -- five hoppers round a corner, carrying what is put in
the first into a chest -- the guarded way.

    python examples/hopper_run.py <world> --at X Z            # a dry run
    python examples/hopper_run.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> hopper-run

``--at X Z`` is the column of the intake, the hopper items are put in;
``--y`` the floor block under it, by default the ground there -- which,
once the run stands, is the intake itself, so a dry run that looks at a
run laid before names its floor. ``--facing`` and ``--mirrored`` turn the
run as a ``Frame`` does: designed facing south, its first arm runs south
from the intake and turns east into the chest. ``--casing`` names the
block it stands on, ``minecraft:stone`` by default, which on a stone
floor is already there. Nothing of it is worked by hand, so there is no
doorstep to walk from: items are put into the intake from above, by a
player or by whatever stands over it, and come out in the chest one each
8 game ticks, which the session says once its result is described.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
both: a worksite over the run and four blocks round it, a protected ring
three to four blocks out, the machine written by ``Builder.machine`` --
every check it makes before the first block moves, among them the static
check of the run's items net, which follows the hoppers from the intake to
the chest -- the aftercare, the checks, and only then the save. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name, refused where it
would not be one plain name on every system. Exit 0 when it saved, or when
a dry run found nothing; 1 when a check found something, and nothing was
saved -- unless what reached the disk, read back block by block and with
what its hoppers and its chest hold, is not what was built, a save left
unaccepted beside its snapshot; 2 when the writer refused or something
failed -- a casing the run cannot stand on among them -- with the reason
on stderr.

The run holds no dust and no piston, the blocks whose updates the game
takes in an order the site's position fixes, so a verdict of it covers
every site: the first line names the site's hash class all the same, as
the lamp switch's does, and says that a verdict of the run covers it,
interior or seamed.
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

from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    HopperRun)
from lamp_switch import exit_status, lay  # noqa: E402


def use(placed) -> str:
    """How the placed run is used, said right after its result: where
    items go in, where they come out, and how often, the game's
    ``HopperBlockEntity.MOVE_ITEM_SPEED`` (:attr:`HopperRun.PERIOD`)."""
    intake = placed.world_cell(HopperRun.INTAKE)
    chest = placed.world_cell(HopperRun.CHEST)
    return (f"put items in the hopper at {intake} from above: they come out "
            f"in the chest at {chest}, one each {HopperRun.PERIOD} game "
            f"ticks")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "hopper-run", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a hopper run on ``casing``, its intake in the
    column ``(x, z)``: ``lamp_switch.lay`` with ``HopperRun(casing=casing)``,
    made once the world and the name are checked, the label ``"hopper
    run"``, no doorstep -- nothing of it is worked by hand -- and, right
    after its result is described, :func:`use`'s line, every other
    argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or the writer's
    own ``Refused`` with nothing written."""
    return lay(world, lambda: HopperRun(casing=casing), x, z,
               label="hopper run", y=y, facing=facing, mirrored=mirrored,
               write=write, name=name, dimension=dimension, out=out,
               then=use)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"), help="the intake's column")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the intake; the ground "
                             "there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the run faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the run turns the other way")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block the run stands on")
    parser.add_argument("--name", default="hopper-run",
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
