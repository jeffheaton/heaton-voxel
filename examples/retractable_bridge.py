"""Lay a retractable bridge -- a sticky piston lifting one block into the gap
of a walkway at the pull of a lever, and lowering it again -- the guarded
way.

    python examples/retractable_bridge.py <world> --at X Z         # a dry run
    python examples/retractable_bridge.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> retractable-bridge

``--at X Z`` is the column of the deck, the gap in the walkway; ``--y`` the
walkway's floor block there, by default the ground there -- which, once
the bridge stands, is the deck block resting a block down, so a dry run
that looks at a bridge laid before names its floor. ``--facing`` and
``--mirrored`` turn the bridge as a ``Frame`` does: designed facing south,
its walkway runs south from the near bank, two blocks, over the gap to the
far bank, one block, with the lever beside the gap on the east. ``--casing``
names the block of its banks, its lever's block and the block that feeds
the piston, ``minecraft:stone`` by default, and ``--deck`` the block the
piston lifts, ``minecraft:smooth_stone`` by default. A player pulls the
lever from the near bank, and comes to it from the floor block before the
near bank: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the bridge and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
among them the motion check, which follows the piston's stroke out and
back over the plan laid on the world -- the aftercare, the checks, and only
then the save. A dry run keeps even its snapshot out of the world, and a
write that saves nothing takes back the snapshot it took. ``--name`` is the
worksite's directory under the world's ``worksites`` and the machine's
name, ``retractable-bridge`` by default, refused where it would not be one
plain name on every system.

Right after its result the session says where the lever is and what it
does, and walks the crossing the bridge is laid for
(``RetractableBridge.crossing``) over a fresh read of the world with the
plan laid over it: with the deck out a walk from the near bank must reach
the far bank and come back with no jump, and at rest it must not reach it.
The bridge is honest about what it is: at rest its gap is one block deep,
which stops a walk and not a jump. Where the ground beside the gap -- a
floor round it, a slab, the world's own blocks -- bridges it without the
deck, or where nobody can cross with the deck out, the crossing does not
hold, and the session is refused as the writer refuses one, nothing saved.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing or a deck the bridge cannot
be made of, or a crossing that does not hold, among them -- with the reason
on stderr.

The bridge holds dust and a piston, the blocks whose updates the game takes
in an order the site's position fixes, so the first line names the site's
hash class and, at a site whose footprint crosses a hash seam, how far to
move it onto one a verdict can cover.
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
    RetractableBridge)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block before the near bank, local (across, up,
#: out), designed facing south.
DOORSTEP = (0, -1, -3)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "retractable bridge"


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed bridge is used, said right after its result: where
    the lever is and what it does, then the crossing it is laid for.

    ``rule`` is the :class:`RetractableBridge` that ``placed`` is a turn
    of, whose :meth:`~RetractableBridge.crossing` walks it over a fresh
    read of the world at ``world`` with the plan laid over it, so it reads
    the same before the bridge is saved and after. Where the crossing does
    not hold, a :class:`~heaton_voxel.craft.errors.Refused` naming the
    machine -- ``name``, the session's, or the circuit's own -- and every
    reason, which ``lay`` takes for the writer's own: nothing is saved."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.crossing(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the crossing it "
                      f"is laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    lever = placed.world_cell(RetractableBridge.LEVER)
    near = placed.world_cell(RetractableBridge.STAND)
    far = placed.world_cell(RetractableBridge.FAR)
    deck = placed.world_cell(RetractableBridge.DECK)
    home = placed.world_cell(RetractableBridge.HOME)
    return (f"pull the lever at {lever} from the near bank and the piston "
            f"lifts the deck block from {home} into {deck}; pull it again "
            f"and it lowers it home; with the deck out a walk crosses from "
            f"{near} to {far} and back with no jump; at rest it stops at the "
            f"gap, one block deep")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", deck: str = "minecraft:smooth_stone",
        write: bool = False, name: str = "retractable-bridge",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a retractable bridge of ``casing`` and ``deck``,
    its deck in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``RetractableBridge(casing=casing, deck=deck)``, made once the world
    and the name are checked, the label ``"retractable bridge"``, the
    player's :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line -- the crossing walked -- every other argument
    handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a
    ``Refused`` -- the writer's, or :func:`use`'s for a crossing that does
    not hold -- with nothing saved."""
    made = []

    def rule() -> RetractableBridge:
        made.append(RetractableBridge(casing=casing, deck=deck))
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
                        metavar=("X", "Z"), help="the deck's column")
    parser.add_argument("--y", type=int, default=None,
                        help="the walkway's floor block at the deck; the "
                             "ground there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the walkway runs from the near bank; "
                             "south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the lever on the other side")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the banks, the lever's block and "
                             "the feed")
    parser.add_argument("--deck", default="minecraft:smooth_stone",
                        help="the block the piston lifts into the gap")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, deck=args.deck,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
