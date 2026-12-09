"""Lay a vault door -- a doorway two leaves deep in a wall three thick,
shut and opened in stages by one lever, the inner layer first and the
outer last shutting, the outer first and the inner last opening -- the
guarded way.

    python examples/vault_door.py <world> --at X Z            # a dry run
    python examples/vault_door.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> vault-door

``--at X Z`` is the column of the outer doorway's low west cell, and
``--y`` the floor block there, by default the ground there -- which, once
the door stands, is its sill, so a second session over a door laid before
names its floor with ``--y``. ``--facing`` and ``--mirrored`` turn the door
as a ``Frame`` does: designed facing south, the outer layer stands in the
wall's north face, the inner one in its south face, two blocks behind it,
and the walker passes through the vestibule between them north and south;
the lever hangs on the near side, six blocks west of the doorway, the
repeaters and the node's dust beside it. ``--casing`` names the block of
the sill, the vestibule, the posts, the lintels and the blocks the signal
stands on, ``minecraft:stone`` by default, and ``--leaf`` the block of the
eight leaves, ``minecraft:smooth_stone`` by default. A player pulls the
lever from the floor block under it two out from the wall, and comes to it
from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
among them the motion check, which follows each of the eight pistons'
strokes out and back over the plan laid on the world -- the aftercare, the
checks, and only then the save. The writer does not judge the net from the
lever to the eight pistons, either of a layer's of which may travel as the
circuit settles, so the door is written only where the game has run its
layout, at ``run``: this example offers no other proof. A dry run keeps
even its snapshot out of the world, and a write that saves nothing takes
back the snapshot it took. ``--name`` is the worksite's directory under
the world's ``worksites`` and the machine's name, ``vault-door`` by
default, refused where it would not be one plain name on every system.

Right after its result the session walks the passage the door is laid for
(``VaultDoor.passage``) over a fresh read of the world with the plan laid
over it, in the doorway's west column alone: open, a walk from two blocks
before the outer layer must reach two blocks behind the inner one and come
back with no jump, and shut it must not, jump or not. Where it does not
hold the session is refused as the writer refuses one, nothing saved;
where it holds, the session says where the lever is, the four stages it
works and the tick of each, by the rule's arithmetic
(``VaultDoor.arithmetic``) -- the inner layer shut 4 game ticks after the
pull and the outer at 10, the outer open 10 after the push back and the
inner at 18 -- and what the door is honest about.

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

from heaton_voxel.craft.build.machines.staged import VaultDoor  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (-6, -1, -4)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "vault door"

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
    passage it is laid for, then where the lever is, the stages it works
    and when, and what the door is honest about.

    ``rule`` is the :class:`VaultDoor` that ``placed`` is a turn of, whose
    :meth:`~VaultDoor.passage` walks it over a fresh read of the world at
    ``world`` with the plan laid over it, so it reads the same before the
    door is saved and after. Where the passage does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved. The ticks
    it names are the rule's arithmetic (:meth:`VaultDoor.arithmetic`)."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    stages = VaultDoor.arithmetic()["stages"]
    cell = placed.world_cell
    outer = _span([cell(local) for local in VaultDoor.DOORWAYS["outer"]])
    inner = _span([cell(local) for local in VaultDoor.DOORWAYS["inner"]])
    return (f"the door stands open: pull the lever at "
            f"{cell(VaultDoor.LEVER)}, standing on {cell(VaultDoor.STAND)}, "
            f"and it shuts in two stages -- the inner layer at {inner} "
            f"{stages['inner_shut']} game ticks after the pull, then the "
            f"outer layer at {outer} at {stages['outer_shut']}; push it back "
            f"and it opens the other way round -- the outer layer "
            f"{stages['outer_open']} ticks after the push, then the inner "
            f"one last, at {stages['inner_open']}; open, a walk passes from "
            f"{cell(VaultDoor.NEAR)} through the vestibule to "
            f"{cell(VaultDoor.FAR)} and back with no jump; shut, it does not "
            f"pass, jump or not; it stands open at rest and the lever shuts "
            f"it, since a piston is written retracted; its one lever is on "
            f"the near side, and nobody behind the door can work it; it "
            f"walks the doorway's west column alone, and the wall round it "
            f"is the builder's")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, casing: str = STONE,
        leaf: str = SMOOTH, write: bool = False, name: str = "vault-door",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a vault door of ``casing`` and ``leaf``, the
    outer doorway's low west cell in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``VaultDoor(casing=casing, leaf=leaf)``, two
    layers, made once the world and the name are checked, the label
    ``"vault door"``, the player's :data:`DOORSTEP` and, right after its
    result is described, :func:`use`'s line -- the passage walked -- every
    other argument handed on. What it says, returns and raises is
    ``lay``'s: ``{"result", "report", "problems", "saved", "diff"}``, or a
    ``Refused`` -- the writer's, or :func:`use`'s for a passage that does
    not hold -- with nothing saved."""
    made = []

    def rule() -> VaultDoor:
        made.append(VaultDoor(casing=casing, leaf=leaf))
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
                        help="the column of the outer doorway's low west "
                             "cell")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the way a walker passes from the lever's side; "
                             "south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the lever and the repeaters on "
                             "the other side of the doorway")
    parser.add_argument("--casing", default=STONE,
                        help="the block of the sill, the vestibule, the "
                             "posts and lintels, and of the blocks the signal "
                             "stands on")
    parser.add_argument("--leaf", default=SMOOTH,
                        help="the block of the eight leaves")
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
