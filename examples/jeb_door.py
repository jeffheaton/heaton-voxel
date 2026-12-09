"""Lay a Jeb door -- a flush door two wide and two high across a passage,
its leaves drawn into the floor and the ceiling by four sticky pistons
hidden under the one and over the other, toggled by a stone button on
either side -- the guarded way.

    python examples/jeb_door.py <world> --at X Z            # a dry run
    python examples/jeb_door.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> jeb-door

``--at X Z`` is the column of the doorway's low west cell, and ``--y`` the
floor block there, by default the ground there -- which, once the door
stands, is the low west leaf at home in the floor, so a second session
over a door laid before names its floor with ``--y``, or it plans a second
door on top of the first. ``--facing`` and ``--mirrored`` turn the door as
a ``Frame`` does: designed facing south, the passage runs north and south,
the door plane crosses it, and the bulb, the comparators and their dust
stand four blocks west of the passage, from three under its floor to four
over it. ``--casing`` names the block of the passage's floor, ceiling and
walls and of the blocks the signal stands on, ``minecraft:stone`` by
default, and ``--leaf`` the block of the four leaves,
``minecraft:smooth_stone`` by default. A player presses the near button
from the floor block two before the door, and comes to it from the block
one further: the doorstep; the far button is pressed from the floor block
two behind it, through the open door.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` with ``dig=True`` -- the pistons and the dust are
buried, so the stone or earth in their cells is taken out and named --
every check it makes before the first block moves among them, the motion
check following each piston's stroke out and back over the plan laid on
the world; the aftercare, the checks, and only then the save. The writer
does not judge the net from the buttons to the four pistons, which runs
through the bulb's flip, so the door is written only where the game has
run its layout, at ``run``: this example offers no other proof. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name, ``jeb-door`` by
default, refused where it would not be one plain name on every system.

Right after its result the session walks the passage the door is laid for
(``JebDoor.passage``) over a fresh read of the world with the plan laid
over it, in the doorway's west column alone: open, a walk from two blocks
before the door must reach two blocks behind it and come back with no
jump, and shut it must not, jump or not. Where it does not hold the
session is refused as the writer refuses one, nothing saved; where it
holds, the session says where the buttons are, what they do and when --
the door shut 6 game ticks after a press, by the rule's arithmetic
(``JebDoor.arithmetic``) -- and what the door is honest about.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing or a leaf the door cannot
be made of, one the game has not run, or a passage that does not hold,
among them -- with the reason on stderr.

The door holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so the first line names the site's hash class
and, at a site whose footprint crosses a hash seam, how far to move it
onto one a verdict can cover; the writer's refusal of such a site names
the same shifts.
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

from heaton_voxel.craft.build.machines.flush import JebDoor  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the near button's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (0, -1, -3)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "jeb door"

#: The sample's casing and leaf.
STONE = "minecraft:stone"
SMOOTH = "minecraft:smooth_stone"


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed door is used, said right after its result: the
    passage it is laid for, then where the buttons are, what they do and
    when, and what the door is honest about.

    ``rule`` is the :class:`JebDoor` that ``placed`` is a turn of, whose
    :meth:`~JebDoor.passage` walks it over a fresh read of the world at
    ``world`` with the plan laid over it, so it reads the same before the
    door is saved and after. Where the passage does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved. The ticks
    it names are the rule's arithmetic (:meth:`JebDoor.arithmetic`)."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    ticks = JebDoor.arithmetic()["measures"]
    cell = placed.world_cell
    near = cell(JebDoor.BUTTONS["near"])
    far = cell(JebDoor.BUTTONS["far"])
    low = _span([cell(JebDoor.PISTONS[side])
                 for side in ("low_west", "low_east")])
    high = _span([cell(JebDoor.PISTONS[side])
                  for side in ("high_west", "high_east")])
    doorway = _span([cell(local) for local in JebDoor.DOORWAY])
    return (f"the door stands open: press either button -- the near one at "
            f"{near}, standing on {cell(JebDoor.NEAR)}, or the far one at "
            f"{far}, standing on {cell(JebDoor.FAR)} -- and four sticky "
            f"pistons, two buried under the floor at {low} and two over the "
            f"ceiling at {high}, push its leaves into the doorway at "
            f"{doorway}, shut flush {ticks['shut']} game ticks after the "
            f"press; press either again and the doorway is clear "
            f"{ticks['opened']} ticks later, every leaf home in the floor and "
            f"the ceiling at {ticks['home']}; the waxed copper bulb at "
            f"{cell(JebDoor.BULB)} keeps which it is, so the two buttons are "
            f"one toggle, and two pressed together are one press; open, a "
            f"walk passes from {cell(JebDoor.NEAR)} to {cell(JebDoor.FAR)} "
            f"and back with no jump; shut, it does not pass, jump or not; it "
            f"stands open at rest, since a piston is written retracted and "
            f"the bulb unlit; a press while it moves changes nothing, since "
            f"the stone button pressed first holds the line for 20 ticks; it "
            f"walks the doorway's west column alone, and the passage's walls "
            f"round it are the builder's")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, casing: str = STONE,
        leaf: str = SMOOTH, write: bool = False, name: str = "jeb-door",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a Jeb door of ``casing`` and ``leaf``, the
    doorway's low west cell in the column ``(x, z)``: ``lamp_switch.lay``
    with ``JebDoor(casing=casing, leaf=leaf)``, made once the world and the
    name are checked, the label ``"jeb door"``, the player's
    :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line -- the passage walked -- every other argument handed
    on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or a ``Refused`` -- the
    writer's, or :func:`use`'s for a passage that does not hold -- with
    nothing saved."""
    made = []

    def rule() -> JebDoor:
        made.append(JebDoor(casing=casing, leaf=leaf))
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
                        help="the way the passage runs from the near button; "
                             "south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the bulb and its dust on the "
                             "other side of the passage")
    parser.add_argument("--casing", default=STONE,
                        help="the block of the passage's floor, ceiling and "
                             "walls, and of the blocks the signal stands on")
    parser.add_argument("--leaf", default=SMOOTH,
                        help="the block of the four leaves")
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
