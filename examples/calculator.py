"""Lay a calculator -- a four-bit adder, eight levers setting two numbers
from 0 to 15 and five redstone lamps showing their sum -- the guarded way.

    python examples/calculator.py <world> --at X Z            # a dry run
    python examples/calculator.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> calculator

``--at X Z`` is the column of the rule's local ``(0, 0, 0)``, the back
west corner of its box, three blocks north of lamp ``c``, and ``--y`` the
floor block under it, by default the ground there. ``--facing`` and
``--mirrored`` turn the calculator as a ``Frame`` does: designed facing
south, the levers stand in two rows along its south edge, ``a3`` to ``a0``
two rows from the front and ``b3`` to ``b0`` in the front row, each 8, 4,
2 and 1 from the west, and the lamps lie along its north edge, ``c`` to
``s0``, 16, 8, 4, 2 and 1 from the west; the comparators that add stand
between them, 42 blocks across and 15 deep. Mirrored, its bits run the
other way and its numbers read right to left. ``--casing`` names the block
of every casing cell -- the floor course, the blocks the levers stand on,
and the blocks the comparators and repeaters face -- ``minecraft:stone``
by default, which must carry a signal. A player pulls each lever from the
floor block south of it, and comes to the rows from the block one beyond
the front row's stands, in the middle: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the calculator and four
blocks round it, a protected ring three to four blocks out, the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves, among them the static checks over its eight nets, each lever
to the sum lamp it alone lights from rest -- the aftercare, the checks,
and only then the save. On stone the game has run it, and it is written at
``run``; in another casing it is the writer's refusal, which names
``proof='static'``: this example offers no other proof. A dry run keeps
even its snapshot out of the world, and a write that saves nothing takes
back the snapshot it took. ``--name`` is the worksite's directory under
the world's ``worksites`` and the machine's name, ``calculator`` by
default, refused where it would not be one plain name on every system.

Right after its result the session says where each lever is, by its world
cell and the floor block it is pulled from, and the value it stands for;
where each lamp is and the value it shows; then the rule's own words,
among them that a lamp may blink while a carry ripples, every lamp
settled a few seconds after a lever.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the calculator cannot be
made of, or a site no verdict covers, among them -- with the reason on
stderr.

The calculator holds dust, whose updates the game takes in an order the
site's position fixes, so the first line names the site's hash class and,
at a site whose footprint crosses a hash seam, how far to move it onto one
a verdict can cover; the writer's refusal of such a site names the same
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

from heaton_voxel.craft.build.machines.adders import Calculator  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "calculator"

#: The sample's casing.
STONE = "minecraft:stone"

#: What each lamp shows, in the order the session names them.
LAMP_VALUES = {"c": 16, "s3": 8, "s2": 4, "s1": 2, "s0": 1}


def use(placed, rule) -> str:
    """How the placed calculator is used, said right after its result: each
    lever by its world cell, the floor block it is pulled from and the
    value it stands for; each lamp by its world cell and the value it
    shows; then the rule's own words, which say that a lamp may blink while
    a carry ripples, every lamp settled :attr:`~Calculator.SETTLE` game
    ticks after a lever. ``rule`` is the :class:`Calculator` that
    ``placed`` is a turn of."""
    ports = placed.world_ports()

    def levers(row: str) -> str:
        return "; ".join(
            f"{name} at {ports[name].cell}, standing on {ports[name].stand}, "
            f"is {rule.VALUES[name]}"
            for name in sorted((n for n in rule.LEVERS if n[0] == row),
                               reverse=True))

    lamps = "; ".join(f"{name} at {placed.world_cell(rule.LAMPS[name])} "
                      f"is {value}" for name, value in LAMP_VALUES.items())
    return (f"the levers -- {levers('a')} -- set the first number, and "
            f"the levers -- {levers('b')} -- the second, each the sum of "
            f"its levers pulled; the lamps -- {lamps} -- show their sum, all "
            f"off showing 0. {rule.describe()}")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, casing: str = STONE,
        write: bool = False, name: str = "calculator",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a calculator on ``casing``, its local ``(0, 0,
    0)`` in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``Calculator(casing=casing)``, made once the world and the name are
    checked, the label ``"calculator"``, the rule's
    :attr:`~Calculator.DOORSTEP` and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> Calculator:
        made.append(Calculator(casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL,
               doorstep=Calculator.DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the rule's local (0, 0, 0), the "
                             "back west corner, three north of lamp c")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side the player stands on; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the bits run the other way")
    parser.add_argument("--casing", default=STONE,
                        help="the block of every casing cell, which must "
                             "conduct")
    parser.add_argument("--name", default=LABEL,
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
