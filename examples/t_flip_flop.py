"""Lay a T flip-flop -- a stone button on a block, a waxed copper bulb
beside the block, a comparator reading the bulb and a redstone lamp: press
the button and the lamp comes on, press it again and it goes off -- the
guarded way.

    python examples/t_flip_flop.py <world> --at X Z            # a dry run
    python examples/t_flip_flop.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> t-flip-flop

``--at X Z`` is the column of the button's block, and ``--y`` the floor
block under it, by default the ground there. ``--facing`` and
``--mirrored`` turn the flip-flop as a ``Frame`` does: designed facing
south, the button hangs on the north face of its block, and the bulb, the
comparator and the lamp stand in a row east of the block. ``--no-lamp``
leaves the comparator, the block under it and the lamp out, and the bulb,
which shines at 15, is the read-out: the game has run both. ``--casing``
names the block the button hangs on and the comparator stands on,
``minecraft:stone`` by default, which must carry a signal. A player
presses the button from the floor block two north of its block, and comes
to it from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the flip-flop and four
blocks round it, a protected ring three to four blocks out, the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves -- the aftercare, the checks, and only then the save. The
writer does not judge the net from the button to the lamp, which runs
through the bulb's flip, so the flip-flop is written only where the game
has run its layout, at ``run``: this example offers no other proof, and
in another casing it is the writer's refusal. A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes back the
snapshot it took. ``--name`` is the worksite's directory under the world's
``worksites`` and the machine's name, ``t-flip-flop`` by default, refused
where it would not be one plain name on every system.

Right after its result the session says where the button is and the floor
block it is pressed from, where the bulb and the lamp are, what a press
does and when, and what the flip-flop is honest about: a second press
within the button's 20 game ticks does nothing, and anything else that
powers the button's block flips it too.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the flip-flop cannot be
made of, or one the game has not run, among them -- with the reason on
stderr.

The flip-flop holds no dust and no piston, so a verdict of it covers every
site, and the first line says so.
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

from heaton_voxel.craft.build.machines.flipflops import (  # noqa: E402
    TFlipFlop)
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the button's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (0, -1, -3)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "t flip-flop"

#: The sample's casing.
STONE = "minecraft:stone"

#: Game ticks a stone button holds, from a press to the lamp lighting, and
#: from the press that puts the bulb out to the lamp going dark: the
#: rule's arithmetic, which the game's run of it holds.
HELD, LIT, DARK = 20, 2, 6


def use(placed, rule) -> str:
    """How the placed flip-flop is used, said right after its result: the
    button by its world cell and the floor block it is pressed from, the
    bulb and the lamp, what a press does and when, and what it is honest
    about. ``rule`` is the :class:`TFlipFlop` that ``placed`` is a turn
    of."""
    cell = placed.world_cell
    button = (f"press the stone button at {cell(TFlipFlop.BUTTON)}, standing "
              f"on {cell(TFlipFlop.STAND)}")
    bulb = cell(TFlipFlop.BULB)
    if rule.lamp:
        does = (f"{button}, and the waxed copper bulb at {bulb} lights in the "
                f"tick of the press and the lamp at {cell(TFlipFlop.LAMP)} "
                f"{LIT} game ticks after it; press it again and the bulb goes "
                f"out at once and the lamp {DARK} ticks after the press")
    else:
        does = (f"{button}, and the waxed copper bulb at {bulb} lights in the "
                f"tick of the press, shining at 15, and stays lit; press it "
                f"again and it goes out at once")
    return (f"{does}; a second press within the button's {HELD} game ticks "
            f"of the last does nothing, and anything else that powers the "
            f"button's block at {cell(TFlipFlop.MOUNT)} flips it too; it is "
            f"laid with the bulb dark, and which way it stands is play, kept "
            f"in the world like a lever's position")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, casing: str = STONE,
        lamp: bool = True, write: bool = False, name: str = "t-flip-flop",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a T flip-flop on ``casing``, the button's block
    in the column ``(x, z)``: ``lamp_switch.lay`` with ``TFlipFlop(casing,
    lamp=lamp)``, made once the world and the name are checked, the label
    ``"t flip-flop"``, the player's :data:`DOORSTEP` and, right after its
    result is described, :func:`use`'s line, every other argument handed
    on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or a refusal with nothing
    saved."""
    made = []

    def rule() -> TFlipFlop:
        made.append(TFlipFlop(casing, lamp=lamp))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the button's block")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the way it is turned; south by default, the "
                             "player standing north of the button and the "
                             "row running east")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the bulb and the lamp on the "
                             "other side of the button's block")
    parser.add_argument("--no-lamp", action="store_true",
                        help="leave the comparator and the lamp out: the "
                             "bulb is the read-out")
    parser.add_argument("--casing", default=STONE,
                        help="the block the button hangs on and the "
                             "comparator stands on, which must conduct")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, lamp=not args.no_lamp,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
