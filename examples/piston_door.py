"""Lay a piston door -- a doorway two wide and two high, shut by four sticky
pistons at the pull of a lever and opened again by its push back -- the
guarded way.

    python examples/piston_door.py <world> --at X Z            # a dry run
    python examples/piston_door.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> piston-door

``--at X Z`` is the column of the doorway's low west cell, and ``--y`` the
floor block there, by default the ground there -- which, once the door
stands, is its sill, so a dry run that looks at a door laid before names
its floor. ``--facing`` and ``--mirrored`` turn the door as a ``Frame``
does: designed facing south, its wall runs east and west, a walker passes
through it north and south, and the lever hangs on the south side of the
post at the west end. ``--casing`` names the block of its sill, its post
and its lintel, ``minecraft:stone`` by default, and ``--leaf`` the block of
the four leaves the pistons push into the doorway,
``minecraft:smooth_stone`` by default. A player pulls the lever from the
floor block two south of the post, and comes to it from the block one
further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
among them the motion check, which follows each piston's stroke out and
back over the plan laid on the world -- the aftercare, the checks, and only
then the save. A dry run keeps even its snapshot out of the world, and a
write that saves nothing takes back the snapshot it took. ``--name`` is the
worksite's directory under the world's ``worksites`` and the machine's
name, ``piston-door`` by default, refused where it would not be one plain
name on every system.

Right after its result the session walks the passage the door is laid for
(``PistonDoor.passage``) over a fresh read of the world with the plan laid
over it, in the doorway's two columns alone: open, a walk from two blocks
before the doorway must reach two blocks behind it and come back with no
jump, and shut it must not reach it with a jump. Where it does not hold
the session is refused as the writer refuses one, nothing saved; where it
holds, the session says where the lever is and what it does. The door is
honest about what it is: it is open at rest and the lever shuts it, since
a piston is written retracted; it has one lever, on one side; and it seals
its own doorway and nothing round it -- the wall it stands in is the
builder's.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing or a leaf the door cannot be
made of, or a passage that does not hold, among them -- with the reason on
stderr.

The door holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so the first line names the site's hash class
and, at a site whose footprint crosses a hash seam, how far to move it onto
one a verdict can cover.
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

from heaton_voxel.craft.build.machines.pistons import (  # noqa: E402
    PistonDoor)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (-3, -1, 3)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "piston door"


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed door is used, said right after its result: the
    passage it is laid for, then where the lever is and what it does.

    ``rule`` is the :class:`PistonDoor` that ``placed`` is a turn of, whose
    :meth:`~PistonDoor.passage` walks it over a fresh read of the world at
    ``world`` with the plan laid over it, so it reads the same before the
    door is saved and after. Where the passage does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    lever = placed.world_cell(PistonDoor.LEVER)
    stand = placed.world_cell(PistonDoor.STAND)
    doorway = _span([placed.world_cell(cell) for cell in PistonDoor.DOORWAY])
    homes = " and ".join(
        _span([placed.world_cell(PistonDoor.HOMES[stroke])
               for stroke in pair])
        for pair in (("low_left", "high_left"), ("low_right", "high_right")))
    near = placed.world_cell(PistonDoor.NEAR)
    far = placed.world_cell(PistonDoor.FAR)
    return (f"the door stands open: pull the lever at {lever}, standing on "
            f"{stand}, and four sticky pistons push its leaves from {homes} "
            f"into the doorway at {doorway}, shutting it; pull it again and "
            f"they pull them home, opening it; open, a walk passes from "
            f"{near} to {far} and back with no jump; shut, it does not pass, "
            f"jump or not")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", leaf: str = "minecraft:smooth_stone",
        write: bool = False, name: str = "piston-door",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a piston door of ``casing`` and ``leaf``, the
    doorway's low west cell in the column ``(x, z)``: ``lamp_switch.lay``
    with ``PistonDoor(2, 2, casing=casing, leaf=leaf)``, made once the
    world and the name are checked, the label ``"piston door"``, the
    player's :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line -- the passage walked -- every other argument handed
    on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or a ``Refused`` -- the
    writer's, or :func:`use`'s for a passage that does not hold -- with
    nothing saved."""
    made = []

    def rule() -> PistonDoor:
        made.append(PistonDoor(2, 2, casing=casing, leaf=leaf))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, world, made[-1], name=name,
                                       dimension=dimension))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the doorway's low west cell")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which side the lever hangs on; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the post at the other end")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the sill, the post and the lintel")
    parser.add_argument("--leaf", default="minecraft:smooth_stone",
                        help="the block the pistons push into the doorway")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, leaf=args.leaf,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
