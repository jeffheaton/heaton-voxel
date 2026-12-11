"""Lay a 4x4 piston door -- a doorway four wide and four high, shut by
sixteen sticky pistons at the pull of a lever and opened again by its push
back -- the guarded way.

    python examples/piston_door_4x4.py <world> --at X Z            # a dry run
    python examples/piston_door_4x4.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> piston-door-4x4

``--at X Z`` is the column of the doorway's low west cell, and ``--y`` the
floor block there, by default the ground there -- which, once the door
stands, is the casing block over its west anchors, seven blocks over the
floor, so a session over a door laid before names its floor: the low y
of the box its first session's first line printed, plus 5. ``--facing`` and
``--mirrored`` turn the door as a ``Frame`` does: designed facing south,
its doorway runs east and west, a walker passes through it north and
south, its side pistons stand two blocks west and two east of the doorway,
its upper works over the doorway and its lower works in a pit five blocks
under the floor block, and the lever stands on the floor behind the door, four
blocks west of the doorway and two south. ``--casing`` names the block of
its fifty-three casing cells, ``minecraft:stone`` by default, and
``--leaf`` the block of the twelve leaves the pistons push into the
doorway, ``minecraft:smooth_stone`` by default; the two honey and two
slime carriers, the twenty-six obsidian cells -- the anchors, the
threshold under the doorway's middle columns, the face over them and the
blocks under the bottom back pistons -- and the glass the risers' dust
climbs are the mechanism's own. A player pulls the lever from the floor
block west of it, and comes to it from the block one further: the
doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves;
natural ground in its cells and the space it keeps clear, its pit among
them, is taken out of its way and listed, as every example's session does
-- the aftercare, the checks, and only then the save. The writer does not
judge the net from the lever to the sixteen pistons, any of which may
travel as the circuit settles, and each front piston's second feed is an
observer's pulse, so the door is written only where the game has run its
layout, at ``run``: this example offers no other proof. A dry run keeps
even its snapshot out of the world, and a write that saves nothing takes
back the snapshot it took. ``--name`` is the worksite's directory under
the world's ``worksites`` and the machine's name, ``piston-door-4x4`` by
default, refused where it would not be one plain name on every system.

Right after its result the session walks the passage the door is laid for
(``PistonDoor4.passage``) over a fresh read of the world with the plan laid
over it, in the doorway's four columns alone: open, a walk from two blocks
before the doorway must reach two blocks behind it over the obsidian
threshold and come back with no jump, and shut -- laid by the rule's own
shut pose -- it must not reach it with a jump. Where it does not hold the
session is refused as the writer refuses one, nothing saved; where it
holds, the session says where the lever is and what it does, and what the
door is honest about: it is open at rest and the lever shuts it, since a
piston is written retracted; the lever stands behind the door, so set in a
wall the door is worked from its far side; four of the sixteen cells shut
are sticky blocks, two honey and two slime; the threshold under the
doorway's middle columns and the face over them are obsidian whatever the
casing, since honey and slime drag any block they can move; and the motion
model replays none of its strokes, each front piston's second travel
starting where its first ended, so the game's run is all that speaks for
them, and ``verify`` reads it as its rule only open.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing or a leaf the door cannot be
made of, a site the game's verdicts do not cover, or a passage that does
not hold, among them -- with the reason on stderr.

The door holds dust and pistons, whose updates the game takes in an order
the site's position fixes, and its box is eleven by fifteen by five, so
more sites cross a hash seam than for a small machine: the first line names
the site's hash class and, at a site whose footprint crosses a seam, how
far to move it onto one a verdict can cover, and the writer's refusal of
such a site names the same shifts.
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

from heaton_voxel.craft.build.machines.door4 import (  # noqa: E402
    PistonDoor4)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (-6, -1, 2)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "piston door 4x4"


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

    ``rule`` is the :class:`PistonDoor4` that ``placed`` is a turn of,
    whose :meth:`~PistonDoor4.passage` walks it over a fresh read of the
    world at ``world`` with the plan laid over it, so it reads the same
    before the door is saved and after. Where the passage does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved. The ticks
    it names are the rule's arithmetic (:meth:`PistonDoor4.arithmetic`),
    which the game's verdicts measured."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    ticks = PistonDoor4.arithmetic()
    lever = placed.world_cell(PistonDoor4.LEVER)
    stand = placed.world_cell(PistonDoor4.STAND)
    doorway = _span([placed.world_cell(cell) for cell in PistonDoor4.DOORWAY])
    carriers = "; ".join(
        f"{block.split(':')[1].replace('_', ' ')} at "
        f"{placed.world_cell(PistonDoor4.CARRIED[home])}"
        for home, block in sorted(PistonDoor4.CARRIERS.items(),
                                  key=lambda item: (-item[0][1],
                                                    item[0][0])))
    threshold = _span([placed.world_cell(cell)
                       for cell in PistonDoor4.THRESHOLD])
    face = _span([placed.world_cell(cell) for cell in PistonDoor4.FACE])
    near = placed.world_cell(PistonDoor4.NEAR)
    far = placed.world_cell(PistonDoor4.FAR)
    return (f"the door stands open: pull the lever at {lever}, standing on "
            f"{stand}, and sixteen sticky pistons shut the doorway at "
            f"{doorway} {ticks['closed']} game ticks later -- the side "
            f"columns first, then the middle ones, each filled from over the "
            f"doorway and from under it by a carrier pushing a leaf; push it "
            f"back and it opens {ticks['opened']} ticks later; open, a walk "
            f"passes from {near} to {far} and back with no jump; shut, it "
            f"does not pass, jump or not; it stands open at rest and the "
            f"lever shuts it, since a piston is written retracted; the lever "
            f"stands behind the door, so set in a wall the door is worked "
            f"from its far side, and the lever is reached from the front "
            f"only through the open doorway; shut, its face shows four "
            f"sticky blocks among its leaves -- {carriers}; the threshold "
            f"under the doorway's middle columns, {threshold}, and the face "
            f"over them, {face}, are obsidian whatever the casing, since "
            f"honey and slime drag any block they can move and would drag "
            f"the floor a walker steps on and the wall over the doorway; the "
            f"motion model replays none of its strokes -- each front "
            f"piston's second travel starts where its first ended -- so the "
            f"game's run is all that speaks for them, and verify reads it as "
            f"its rule only open")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", leaf: str = "minecraft:smooth_stone",
        write: bool = False, name: str = "piston-door-4x4",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a 4x4 piston door of ``casing`` and ``leaf``,
    the doorway's low west cell in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``PistonDoor4(casing=casing, leaf=leaf)``,
    made once the world and the name are checked, the label ``"piston door
    4x4"``, the player's :data:`DOORSTEP` and, right after its result is
    described, :func:`use`'s line -- the passage walked -- every other
    argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a
    ``Refused`` -- the writer's, or :func:`use`'s for a passage that does
    not hold -- with nothing saved."""
    made = []

    def rule() -> PistonDoor4:
        made.append(PistonDoor4(casing=casing, leaf=leaf))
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
                        help="the side of the lever; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the lever on the other side "
                             "of the doorway")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the frame and the blocks the "
                             "dust and repeaters stand on")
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
