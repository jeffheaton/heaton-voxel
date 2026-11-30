"""Lay a hopper clock -- two hoppers passing items back and forth, one
locked at a time, a lamp lit while they cross one way -- the guarded way.

    python examples/hopper_clock.py <world> --at X Z            # a dry run
    python examples/hopper_clock.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> hopper-clock

``--at X Z`` is the column of hopper A, the west hopper, which holds the
items at rest, and ``--y`` the floor block under it, by default the ground
there. ``--facing`` and ``--mirrored`` turn the clock as a ``Frame`` does:
designed facing south, the two hoppers stand side by side, A west of B,
each read by a comparator beside it, B's lock line runs along the north
side with the lamp at its west end, and A's along the south side, where
the lever hangs, five blocks south of A, behind the hold's torch.
``--items`` is how many items cross, 5 by default: the game has run 1 and
5, and any other count from 1 to 64 is refused by the default proof, a
count past 64 in the rule's words. They are iron nuggets
(``stock.COUNTER``), written into hopper A with the clock. ``--casing``
names the block of every casing cell and the lever's block,
``minecraft:stone`` by default; it must carry a signal. A player pulls
the lever from the floor block in front of it, and comes to it from the
block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the clock and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves; the static checks find a loop through both comparators and do not
judge its net, and its result says so -- the aftercare, the checks, and
only then the save. A dry run keeps even its snapshot out of the world,
and a write that saves nothing takes back the snapshot it took. ``--name``
is the worksite's directory under the world's ``worksites`` and the
machine's name, ``hopper-clock`` by default, refused where it would not be
one plain name on every system.

Right after its result the session says where the lever, the lamp and the
two hoppers are and what to expect in game ticks, from the rule's own
arithmetic (``HopperClock.FIRST_LIT``, ``period``, ``lit``, ``dark`` and
``settle``): at 5 items the lamp lights 6 ticks after the pull and every
84 after, lit 42 and dark 42, and pushed back in any phase every item is
home in A and nothing moves within 150. Then what it keeps -- the items in
hopper A, written with it, to be left there -- and what it is honest
about: a clock missing items keeps a shorter period, and empty never
lights; the game has run no restart within the settling ticks; and,
where its result names a chunk border the clock crosses, that line too.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk, read
back block by block and with what its hoppers hold, is not what was
built, a save left unaccepted beside its snapshot; 2 when the writer
refused or something failed -- a casing that carries no signal, or a count
the rule does not build, among them -- with the reason on stderr.

The clock holds dust, whose updates the game takes in an order the site's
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

from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    HopperClock)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "hopper clock"

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (1, -1, 7)

def use(placed, rule, result) -> str:
    """How the placed clock is used, said right after ``result``, the
    writer's: where the lever, its stand, the lamp and the two hoppers of
    ``rule`` -- the :class:`HopperClock` that ``placed`` is a turn of --
    are, what to expect in game ticks by the rule's own arithmetic, what it
    keeps -- its items, read off hopper A as the rule writes it -- and what
    it is honest about, each chunk border ``result`` names among it."""
    lever = placed.world_cell(HopperClock.LEVER)
    stand = placed.world_ports()["enable"].stand
    lamp = placed.world_cell(HopperClock.LAMP)
    a = placed.world_cell(HopperClock.A)
    b = placed.world_cell(HopperClock.B)
    (_, stack), = placed.block_entities[HopperClock.A].items
    said = (f"pull the lever at {lever}, standing on {stand}, and the lamp at "
            f"{lamp} lights {HopperClock.FIRST_LIT} game ticks later and "
            f"every {rule.period} after, lit {rule.lit} and dark {rule.dark}, "
            f"while {stack.count} {stack.item} cross between the hoppers at "
            f"{a} and {b}; push it back at any moment and within "
            f"{rule.settle} ticks all {stack.count} are home in the hopper at "
            f"{a} and nothing moves; it keeps {stack.count} {stack.item} in "
            f"the hopper at {a}, written with it: leave them there -- a clock "
            f"missing items keeps a shorter period, and empty never lights; "
            f"wait {rule.settle} ticks after pushing it back before pulling "
            f"it again: the game has run no restart sooner")
    return "; ".join([said] + crossings(result))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", items: int = 5,
        write: bool = False, name: str = "hopper-clock",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a hopper clock of ``items`` iron nuggets on
    ``casing``, its hopper A in the column ``(x, z)``: ``lamp_switch.lay``
    with ``HopperClock(items, casing=casing)``, made once the world and the
    name are checked, the label ``"hopper clock"``, the player's
    :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> HopperClock:
        made.append(HopperClock(items, casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of hopper A, which holds the items "
                             "at rest")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the clock faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: B stands on the other side "
                             "of A")
    parser.add_argument("--items", type=int, default=5,
                        help="how many iron nuggets cross, 1 to 64; 5 by "
                             "default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell and the "
                             "lever's")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, items=args.items,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
