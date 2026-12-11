"""Lay a piston bolt -- a chest minecart holding one item pushed down a
diagonal staircase of plain pistons, a block a game tick, from one floor
lever, into a hopper under the last cell -- the guarded way.

    python examples/piston_bolt.py <world> --at X Z            # a dry run
    python examples/piston_bolt.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> piston-bolt

``--at X Z`` is the column of the cart's start cell, and ``--y`` the floor
block under the cart, by default the ground there -- which, once the bolt
stands, is the casing block on the observer over the start cell, three
above the floor, so a session over a bolt laid before names its floor: the
low y of the box its first session's first line printed.
``--length`` is how many blocks the cart is pushed, 8 by default: 8 or
more and a multiple of 4. The game ran 8, 12 and 16, and any other length
is written at ``tiled``, by the proof built for a rule of repeated slices.
``--facing`` and ``--mirrored`` turn it as a ``Frame`` does: designed
facing south, the cart is pushed a block east and a block south in turn,
and the lever stands on the floor four blocks west and three north of the
start cell. ``--casing`` names the block of the floor and of the
blocks that carry the observers' chains, ``minecraft:stone`` by default.
A player pulls the lever from the floor block west of it, and comes to it
from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the bolt and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves --
the aftercare, the checks, and only then the save. The writer judges no
pusher of its net from the lever, since each may travel as the circuit
settles, and every east pusher after the first is fired by an observer's
pulse, so the bolt is written only where the game has run its layout, at
``run`` or ``tiled``: this example offers no other proof. A dry run keeps
even its snapshot out of the world, and a write that saves nothing takes
back the snapshot it took. ``--name`` is the worksite's directory under the
world's ``worksites`` and the machine's name, ``piston-bolt`` by default,
refused where it would not be one plain name on every system.

It goes one way, once: a minecart is set down only on a rail, and the
start cell has none. So the bolt is sent again by laying it again over
itself: push the lever back, break the spent cart, and run this example
once more at the same ``--at``, ``--length``, ``--facing``,
``--mirrored`` and ``--casing``, with ``--y`` the floor it was laid on and
another ``--name`` -- the line after the result says that floor -- which
writes a fresh cart holding the item on the start cell and leaves the rest
as it stands, the hopper among it, holding what it took, which the writer
keeps and counts.

Right after its result the session says where the lever is and where the
hopper takes the item, how many ticks after the pull, the track to keep
empty, how to send it again with the ``--y`` to name, and then the rule's
own words (``PistonBolt.describe`` of the frame it is placed by): what
starts it and what stops it, what is left to a hand and what it is honest
about.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a length or a casing the bolt cannot
be made of, or a site the game's verdicts do not cover, among them -- with
the reason on stderr.

The bolt holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so the first line names the site's hash class
and, at a site whose footprint crosses a seam, how far to move it onto one
a verdict can cover, and the writer's refusal of such a site names the
same shifts.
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

from heaton_voxel.craft.build.machines.bolts import (  # noqa: E402
    PistonBolt)
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "piston bolt"


def use(placed, rule) -> str:
    """How the placed bolt is used, said right after its result: where the
    lever is and its stand, where the cart starts and the hopper that takes
    its item, how many ticks after the pull (the rule's arithmetic, which
    the game's verdicts measured), the track to keep empty, how to send it
    again -- by laying it again over itself with ``--y`` the floor it
    stands on, which the line names -- then the rule's own words,
    :meth:`PistonBolt.describe` of the frame it is placed by. ``rule`` is
    the :class:`PistonBolt` that ``placed`` is a turn of."""
    go = placed.world_ports()["go"]
    n = rule.steps
    start = placed.world_cell(PistonBolt.CART)
    hopper = placed.world_cell(rule.hopper)
    last = placed.world_cell((n, 0, n))
    floor = placed.frame.origin[1]
    ticks = rule.length + 1
    said = (f"pull the lever at {go.cell}, standing on {go.stand}, and the "
            f"cart at {start} is pushed {rule.length} blocks down the "
            f"staircase, the hopper at {hopper} taking its item {ticks} game "
            f"ticks after the pull; keep the track, the staircase of cells "
            f"from {start} to {last} over the hopper, empty; to send it "
            f"again, push the lever back, break the spent cart and run "
            f"this example again at the same --at, --length, --facing, "
            f"--mirrored and --casing with --y {floor} and another --name, "
            f"which writes a fresh cart on the start cell and leaves the "
            f"rest as it stands")
    words = " ".join(rule.describe(placed.frame).splitlines())
    return f"{said}. {words}"


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, length: int = 8,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "piston-bolt", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a piston bolt of ``length`` blocks on a floor of
    ``casing``, the cart's start cell in the column ``(x, z)`` and ``y``
    the floor block under it: ``lamp_switch.lay`` with
    ``PistonBolt(length, casing=casing)``, made once the world and the name
    are checked, the label ``"piston bolt"``, the rule's own doorstep
    (:attr:`PistonBolt.DOORSTEP`) and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> PistonBolt:
        made.append(PistonBolt(length, casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=PistonBolt.DOORSTEP,
               y=y, facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the cart's start cell")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the cart; the ground "
                             "there by default, so a session over a bolt "
                             "laid before names it")
    parser.add_argument("--length", type=int, default=8,
                        help="the blocks the cart is pushed, 8 or more and "
                             "a multiple of 4; 8 by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way it faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the staircase turns the other "
                             "way")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the floor and of the blocks the "
                             "observers' chains pass through")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, length=args.length, casing=args.casing,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
