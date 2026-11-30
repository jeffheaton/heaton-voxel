"""Lay a repeater clock -- a torch and two repeaters in a ring of dust,
blinking a lamp while a lever is on -- the guarded way.

    python examples/repeater_clock.py <world> --at X Z            # a dry run
    python examples/repeater_clock.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> repeater-clock

``--at X Z`` is the column of the loop block, the block the loop's torch
hangs on, and ``--y`` the floor block under it, by default the ground
there. ``--facing`` and ``--mirrored`` turn the clock as a ``Frame`` does:
designed facing south, the ring runs east and south of the loop block, the
lamp stands five blocks east of it, and the lever hangs four blocks north
of it, on the north side of its own block, behind the hold's torch.
``--delays D1 D2`` are the two repeaters' delays, each 1 to 4 repeater
steps, ``4 4`` by default: the game has run ``1 1`` and ``4 4``, and any
other pair is refused by the default proof, a delay past 4 in the rule's
words. ``--casing`` names the block of every casing cell, the loop block
and the lever's block, ``minecraft:stone`` by default; it must carry a
signal. A player pulls the lever from the floor block in front of it, and
comes to it from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the clock and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves; the static checks find a loop through its ring and do not judge its
net, and its result says so -- the aftercare, the checks, and only then
the save. A dry run keeps even its snapshot out of the world, and a write
that saves nothing takes back the snapshot it took. ``--name`` is the
worksite's directory under the world's ``worksites`` and the machine's
name, ``repeater-clock`` by default, refused where it would not be one
plain name on every system.

Right after its result the session says where the lever and the lamp are
and what to expect in game ticks, from the rule's own arithmetic
(``RepeaterClock.first_lit``, ``period``, ``lit``, ``dark`` and
``settle``): at ``4 4`` the lamp lights 12 ticks after the pull and every
36 after, lit 22 and dark 14, and pushed back in any phase the clock
stands dark and at rest within 48. Then what it keeps -- no items -- and
what it is honest about: the loop's torch goes out once a period, under
the eight in sixty ticks at which a torch burns out; and, where its result
names a chunk border the clock crosses, that line too: the game's test
server force-loads the chunks it runs a clock in, and a world stops
ticking a chunk nobody is near.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing that carries no signal, or
a delay no repeater takes, among them -- with the reason on stderr.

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

from heaton_voxel.craft.build.machines.timing import (  # noqa: E402
    RepeaterClock)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "repeater clock"

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (0, -1, -6)


def use(placed, rule, result) -> str:
    """How the placed clock is used, said right after ``result``, the
    writer's: where the lever, its stand and the lamp of ``rule`` -- the
    :class:`RepeaterClock` that ``placed`` is a turn of -- are, what to
    expect in game ticks by the rule's own arithmetic, that it keeps no
    items, and what it is honest about, each chunk border ``result`` names
    among it."""
    lever = placed.world_cell(RepeaterClock.LEVER)
    stand = placed.world_cell(RepeaterClock.STAND)
    lamp = placed.world_cell(RepeaterClock.LAMP)
    said = (f"pull the lever at {lever}, standing on {stand}, and the lamp at "
            f"{lamp} lights {rule.first_lit()} game ticks later and every "
            f"{rule.period()} after, lit {rule.lit()} and dark {rule.dark()}; "
            f"push it back at any moment and within {rule.settle()} ticks it "
            f"stands dark and at rest; it keeps no items; the loop's torch "
            f"goes out once a period, under the eight in sixty ticks at "
            f"which a torch burns out")
    return "; ".join([said] + crossings(result))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", delays=(4, 4),
        write: bool = False, name: str = "repeater-clock",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a repeater clock of ``delays`` on ``casing``,
    its loop block in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``RepeaterClock(delays, casing=casing)``, made once the world and the
    name are checked, the label ``"repeater clock"``, the player's
    :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> RepeaterClock:
        made.append(RepeaterClock(delays, casing=casing))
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
                        help="the column of the loop block")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the clock faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the ring runs the other way")
    parser.add_argument("--delays", nargs=2, type=int, default=[4, 4],
                        metavar=("D1", "D2"),
                        help="the two repeaters' delays, 1 to 4 each; 4 4 by "
                             "default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell, the loop block "
                             "and the lever's")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing,
        delays=tuple(args.delays), write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
