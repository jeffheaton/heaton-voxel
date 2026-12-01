"""Lay a hidden door -- an opening one wide and two high in a wall face,
shut from behind by two sticky pistons at the pull of a lever and opened
by its push back -- the guarded way.

    python examples/hidden_door.py <world> --at X Z            # a dry run
    python examples/hidden_door.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> hidden-door

``--at X Z`` is the column of the opening, and ``--y`` the floor block
there, by default the ground there -- which, once the door stands, is its
sill, so a dry run that looks at a door laid before names its floor.
``--facing`` and ``--mirrored`` turn the door as a ``Frame`` does: designed
facing south, its face runs east and west, the room is on its north side,
a walker passes through it north and south, and the lever hangs on the
room side of the face, two blocks west of the opening, in front of the
upper piston. ``--face`` names the block of the face's ten cells and
``--leaf`` the block of the two leaves the pistons push across the back of
the opening, ``minecraft:bookshelf`` both by default; ``--casing`` names
the block of its sill, ``minecraft:stone`` by default. A player pulls the
lever from the floor block two north of the face, and comes to it from the
block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
among them the motion check, which follows each piston's stroke out and
back over the plan laid on the world -- the aftercare, the checks, and only
then the save. The writer does not judge the net from the lever to the two
pistons, each of which may travel as the other's circuit settles, so the
door is written only where the game has run its layout, at ``run``: this
example offers no other proof. A dry run keeps even its snapshot out of
the world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites`` and
the machine's name, ``hidden-door`` by default, refused where it would not
be one plain name on every system.

Right after its result the session walks the passage the door is laid for
(``HiddenDoor.passage``) over a fresh read of the world with the plan laid
over it, in the opening's one column alone: open, a walk from two blocks
before the face must reach the block behind the leaves' cells and come back
with no jump, and shut it must not reach it with a jump. Where it does not
hold the session is refused as the writer refuses one, nothing saved; where
it holds, the session says where the lever is and what it does, and what
the door is honest about: it is open at rest and the lever hides it, since
a piston is written retracted; shut, it is a niche one block deep in the
face, not flush; and its one lever is on the room side, in sight, so nobody
behind the face can work it. The face seals its own opening and nothing
round it -- the wall it stands in is the builder's.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a face, a leaf or a casing the door
cannot be made of, one the game has not run, or a passage that does not
hold, among them -- with the reason on stderr.

The door holds pistons, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover; the writer's refusal of such a site names the same
shifts.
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

from heaton_voxel.craft.build.machines.hidden import (  # noqa: E402
    HiddenDoor)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (-2, -1, -3)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "hidden door"

#: The sample's face and leaf.
BOOKSHELF = "minecraft:bookshelf"


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed door is used, said right after its result: the
    passage it is laid for, then where the lever is, what it does and what
    the door is honest about.

    ``rule`` is the :class:`HiddenDoor` that ``placed`` is a turn of, whose
    :meth:`~HiddenDoor.passage` walks it over a fresh read of the world at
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
    lever = placed.world_cell(HiddenDoor.LEVER)
    stand = placed.world_cell(HiddenDoor.STAND)
    homes = _span([placed.world_cell(cell)
                   for cell in HiddenDoor.HOMES.values()])
    opening = _span([placed.world_cell(cell) for cell in HiddenDoor.OPENING])
    sweep = _span([placed.world_cell(cell) for cell in HiddenDoor.SWEEP])
    near = placed.world_cell(HiddenDoor.NEAR)
    far = placed.world_cell(HiddenDoor.FAR)
    return (f"the door stands open: pull the lever at {lever}, standing on "
            f"{stand}, and two sticky pistons push its leaves from {homes} "
            f"into {sweep}, across the back of the opening at {opening}, "
            f"shutting it; pull it again and they pull them home, opening "
            f"it; open, a walk passes from {near} to {far} and back with no "
            f"jump; shut, it does not pass, jump or not; it stands open at "
            f"rest and the lever hides it, since a piston is written "
            f"retracted; shut, it is a niche one block deep in the face, not "
            f"flush; its one lever is on the room side, in sight, and nobody "
            f"behind the face can work it")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        face: str = BOOKSHELF, leaf: str = BOOKSHELF,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "hidden-door", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a hidden door of ``face``, ``leaf`` and
    ``casing``, its opening in the column ``(x, z)``: ``lamp_switch.lay``
    with ``HiddenDoor(face=face, leaf=leaf, casing=casing)``, made once the
    world and the name are checked, the label ``"hidden door"``, the
    player's :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line -- the passage walked -- every other argument
    handed on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or a ``Refused`` -- the
    writer's, or :func:`use`'s for a passage that does not hold -- with
    nothing saved."""
    made = []

    def rule() -> HiddenDoor:
        made.append(HiddenDoor(face=face, leaf=leaf, casing=casing))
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
                        help="the column of the opening")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side away from the room; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the pistons and the lever on "
                             "the other side of the opening")
    parser.add_argument("--face", default=BOOKSHELF,
                        help="the block of the face round the opening")
    parser.add_argument("--leaf", default=BOOKSHELF,
                        help="the block the pistons push behind the opening")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the sill")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, face=args.face, leaf=args.leaf,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
