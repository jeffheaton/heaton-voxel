"""Lay an item sorter -- a line of filter slices under a stream of hoppers,
each kind falling into its own chest and everything else passing on to an
overflow chest -- the guarded way.

    python examples/item_sorter.py <world> --at X Z            # a dry run
    python examples/item_sorter.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> item-sorter

``--at X Z`` is the column of the first kind's filter hopper, over the
locked hopper that drops into its chest a block north, and ``--y`` the
floor block there, by default the ground there. ``--facing`` and ``--mirrored`` turn the sorter as a ``Frame``
does: designed facing south, its stream runs east from the intake over
each kind's filter to the overflow chest, its chests stand on the north
side, where a player stands, and its torches and repeaters on the south.
``--kinds`` is how many kinds it sorts, 1 to 3, 3 by default: the first
that many of the kinds the catalog's samples sort
(``ItemSorter.SAMPLE``), in stream order. ``--casing`` names the block of
every casing cell, ``minecraft:stone`` by default. Nothing of it is worked
by hand, so there is no doorstep to walk from: items are put into the
intake from above, by a player or by whatever stands over it.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the sorter and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves; the static checks do not judge its items net, and its result says
so -- the aftercare, the checks, and only then the save. A dry run keeps
even its snapshot out of the world, and a write that saves nothing takes
back the snapshot it took. ``--name`` is the worksite's directory under
the world's ``worksites`` and the machine's name, ``item-sorter`` by
default, refused where it would not be one plain name on every system.

Right after its result the session says where the intake, each kind's
chest and the overflow chest are; that the sorter keeps 42 of each kind --
41 in its filter hopper and one in the locked hopper under it -- and four
sticks named ``filter`` in each filter, all written with it; and the first
two things it is honest about: it sorts while the line runs free, and
items go in at the intake only.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk, read
back block by block and with what its hoppers and chests hold, is not what
was built, a save left unaccepted beside its snapshot; 2 when the writer
refused or something failed -- a casing the sorter cannot be made of
among them -- with the reason on stderr.

The sorter holds dust, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover.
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
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    ItemSorter)
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "item sorter"


def use(placed, rule) -> str:
    """How the placed sorter is used, said right after its result: where
    items go in, where each kind of ``rule`` -- the :class:`ItemSorter`
    that ``placed`` is a turn of -- comes out and where everything else
    does; what it keeps, read off the filter and the locked hopper under it
    as the rule writes them; and the first two things it is honest about."""
    intake = placed.world_cell(ItemSorter.LEAD)
    chests = ", ".join(f"{item} into the chest at {placed.world_cell(chest)}"
                       for item, chest in zip(rule.items, rule.chests))
    overflow = placed.world_cell(rule.overflow)
    held = placed.block_entities
    kind, *rest = (stack for _, stack in held[rule.filters[0]].items)
    sticks = [stack for stack in rest if stack.item == stock.FILTER
              and stack.name == ItemSorter.FILTER_NAME]
    kept = kind.count + sum(stack.count
                            for _, stack in held[rule.gates[0]].items)
    return (f"put items in the hopper at {intake} from above: {chests}, and "
            f"everything else into the overflow chest at {overflow}; it keeps "
            f"{kept} of each kind it sorts, {kind.count} in its filter hopper "
            f"and {kept - kind.count} in the locked hopper under it, and "
            f"{len(sticks)} {stock.FILTER} named "
            f"{ItemSorter.FILTER_NAME!r} in each filter, all written with "
            f"it: leave them there; it sorts while the line runs free -- with "
            f"a full sort chest the locked hopper beside it takes that kind, "
            f"up to five stacks, and keeps them once the chest has room, and "
            f"with a full overflow chest the stream backs up and a kind can "
            f"slip past its filter; items go in at the intake only -- a stack "
            f"put straight into a stream hopper over a filter is half pushed "
            f"on, and which half the order the game ticks block entities in "
            f"decides")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", kinds: int = 3,
        write: bool = False, name: str = "item-sorter",
        dimension: str | None = None, out=print) -> dict:
    """One session laying an item sorter of ``kinds`` kinds on ``casing``,
    its first kind's filter in the column ``(x, z)``: ``lamp_switch.lay``
    with ``ItemSorter(ItemSorter.SAMPLE[:kinds], casing=casing)``, made
    once the world and the name are checked, the label ``"item sorter"``,
    no doorstep -- nothing of it is worked by hand -- and, right after its
    result is described, :func:`use`'s line, every other argument handed
    on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or the writer's own
    ``Refused`` with nothing written."""
    made = []

    def rule() -> ItemSorter:
        made.append(ItemSorter(ItemSorter.SAMPLE[:kinds], casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the first kind's filter")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the sorter faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the stream runs the other way")
    parser.add_argument("--kinds", type=int, default=3,
                        choices=ItemSorter.KINDS,
                        help="how many kinds it sorts; 3 by default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, kinds=args.kinds,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
