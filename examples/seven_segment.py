"""Lay a seven-segment display -- one digit, four floor levers setting a
code from 0 to 15 and seven redstone lamps flat on the floor showing it --
the guarded way.

    python examples/seven_segment.py <world> --at X Z            # a dry run
    python examples/seven_segment.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> seven-segment

``--at X Z`` is the column of lever ``d``, the 8, at the west end of the
row of levers, and ``--y`` the floor block under it, by default the
ground there. ``--facing`` and ``--mirrored`` turn the display as a
``Frame`` does: designed facing south, a player stands south of the
levers, ``d``, ``c``, ``b`` and ``a`` left to right; the lamps lie on the
floor west of them, the top lamp away from the player; and the logic
stands north of them, behind the levers. ``--casing`` names the block of
every casing cell -- what the dust lies on, the torches stand and hang on,
and the term and output blocks the torches read -- ``minecraft:stone`` by
default, which must conduct. A player pulls each lever from the floor
block south of it, and comes to the row from the block one further, south
of the middle: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the display and four
blocks round it, a protected ring three to four blocks out, the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves, among them the static checks over its four nets, each lever
to the lamps it alone changes from 0 -- the aftercare, the checks, and
only then the save. A dry run keeps even its snapshot out of the world,
and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites``
and the machine's name, ``seven-segment`` by default, refused where it
would not be one plain name on every system.

Right after its result the session says where each lever is, by its
world cell and the floor block it is pulled from, and the value it stands
for; where the lamps are; that codes 10 to 15 show 2 to 7; and that a
segment may blink for a fraction of a second while a lever changes, every
lamp settled a second later; then the rule's own words.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the display cannot be made
of, or a site no verdict covers, among them -- with the reason on stderr.

The display holds dust, whose updates the game takes in an order the
site's position fixes, so the first line names the site's hash class and,
at a site whose footprint crosses a hash seam, how far to move it onto one
a verdict can cover.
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

from heaton_voxel.craft.build.machines.displays import (  # noqa: E402
    LEVER_VALUES, SevenSegment)
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "seven segment"


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, rule) -> str:
    """How the placed display is used, said right after its result: each
    lever of ``rule`` -- the :class:`SevenSegment` that ``placed`` is a
    turn of -- by its world cell, the floor block it is pulled from and the
    value it stands for; where the lamps are and the top one; that codes 10
    to 15 show 2 to 7; that a segment may blink for a fraction of a second
    while a lever changes; then the rule's own words."""
    ports = placed.world_ports()
    levers = "; ".join(
        f"{name} at {ports[name].cell}, standing on {ports[name].stand}, is "
        f"{value}" for name, value in LEVER_VALUES.items())
    lamps = _span([placed.world_cell(cell) for cell in rule.LAMPS.values()])
    top = placed.world_cell(rule.LAMPS["a"])
    return (f"the levers -- {levers} -- set a code, the sum of the levers "
            f"pulled, and the seven lamps at {lamps}, the top one at {top}, "
            f"show it, all off showing 0; codes 10 to 15 show 2 to 7; a "
            f"segment may blink for a fraction of a second while a lever "
            f"changes, and every lamp has settled {rule.SETTLE} game ticks "
            f"after it. {rule.describe()}")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "seven-segment", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a seven-segment display on ``casing``, its lever
    ``d`` in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``SevenSegment(casing=casing)``, made once the world and the name are
    checked, the label ``"seven segment"``, the rule's
    :attr:`~SevenSegment.DOORSTEP` and, right after its result is
    described, :func:`use`'s line, every other argument handed on. What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> SevenSegment:
        made.append(SevenSegment(casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL,
               doorstep=SevenSegment.DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of lever d, the 8")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side the player stands on; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the lamps on the other side")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell, which must "
                             "conduct")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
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
