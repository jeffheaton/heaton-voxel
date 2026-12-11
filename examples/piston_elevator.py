"""Lay a piston elevator -- a deck carried between two floors on an
upright slime engine, sent up and down by stone buttons, two at each
floor -- the guarded way.

    python examples/piston_elevator.py <world> --at X Z            # a dry run
    python examples/piston_elevator.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> piston-elevator

``--at X Z`` is the column of the engine's lowest slime, and ``--y`` the
floor block there -- the slime is the floor course, beside the deck, which
stands one block out with its top flush with the lower floor -- by default
the ground there. Once the elevator stands, the ground there is the top of
its high trigger, ``rise + 4`` blocks over the floor, so a session over an
elevator laid before names its floor: the low y of the box its first
session's first line printed, plus 2. ``--rise`` is how many blocks the
deck climbs, 3 by default: the game ran 1, 2 and 3, and any other rise is
written at ``tiled``, by the proof built for a rule of repeated slices.
``--casing``
names the block under every dust and button and of the two landings,
``minecraft:stone`` by default, and ``--deck`` the block the rider stands
on, ``minecraft:smooth_stone`` by default -- never slime or honey, which
the rule refuses by name. ``--facing`` and ``--mirrored`` turn it as a
``Frame`` does: designed facing south, a rider steps off the deck south
onto the landing, the open shaft at the upper floor is east of the deck
and the upper floor's ceiling button west of it. A player comes to the
lower floor's buttons from the floor block one beyond the lower landing:
the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the elevator and four
blocks round it, a protected ring three to four blocks out, the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves, among them the motion check, which replays both flights up
and down over the plan laid on the world, and refuses anything built that
is left in its shaft; natural ground and cover in its cells and the shaft
it keeps clear -- the pit under the lower floor its dock and triggers
stand in among them -- are taken out of its way and listed, as every
example's session does -- the aftercare, the checks, and only then the
save. The elevator moves itself, so it is written only with
``allow_destruction=True`` and only from a worksite's builder, which this
session passes and is. What starts each leg is an observer's pulse, which
the static model does not follow, so it is written only where the game
has run its layout, at ``run`` or ``tiled``: this example offers no other
proof. A dry run keeps even its snapshot out of the world, and a write
that saves nothing takes back the snapshot it took. ``--name`` is the
worksite's directory under the world's ``worksites`` and the machine's
name, ``piston-elevator`` by default, refused where it would not be one
plain name on every system.

Right after its result the session says how to ride and call it by its
world cells: the deck and the floor button that sends it up, the ceiling
button at the upper floor that sends it down, the wall buttons that call
it to each floor -- and that a call from the floor it stands at does
nothing -- what the game's runs found of a press while it moves, the open
shaft beside the deck at the upper floor and that the upper landing
floats until a story is built to it, and that a player's ride is not
judged; then the rule's own words, and each chunk border its shaft
crosses, which the writer names as not judged.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a rise, casing or deck the rule
refuses, a block in its shaft, or a site the game's verdicts do not cover,
among them -- with the reason on stderr.

The elevator holds dust and pistons, whose updates the game takes in an
order the site's position fixes, so the first line names the site's hash
class and, at a site whose footprint crosses a seam, how far to move it
onto one a verdict can cover, and the writer's refusal of such a site
names the same shifts.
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

from heaton_voxel.craft.build.machines.lifts import (  # noqa: E402
    PistonElevator)
from heaton_voxel.craft.geometry import Frame, heading_of  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "piston elevator"


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def _toward(frame, local) -> str:
    """The compass word the local horizontal step ``local`` points to once
    turned by ``frame``."""
    turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
    dx, _, dz = turned.cell(*local)
    return heading_of(dx, dz)


def use(placed, rule, result) -> str:
    """How the placed elevator is used, said right after ``result``, the
    writer's: the deck and the floor button that sends it up, how many
    ticks the ride takes, the landing a rider steps off onto, the ceiling
    button that sends it down, the wall buttons that call it -- each by
    its world cell, and the walked ones by their stands -- the open shaft
    beside the deck at the upper floor by its cell, where the rule keeps
    that cell clear (from a rise of 2), and otherwise, at a rise of 1, the
    step off the deck that way and the cell over the lower floor it drops
    into, and that the upper landing and buttons float, so the writer walks
    to neither upper button; then the rule's own words,
    :meth:`PistonElevator.describe` of the frame it is placed by, which say
    the rest -- that a call from the floor it stands at does nothing, what
    the game's runs found of a press while it moves
    (:attr:`PistonElevator.PRESS_WHILE_MOVING`) and that a player's ride
    is not judged -- each once; and each chunk border ``result`` names its
    flight crossing (``lamp_switch.crossings``). ``rule`` is the
    :class:`PistonElevator` that ``placed`` is a turn of; the ticks are its
    arithmetic (:meth:`PistonElevator.arithmetic`), which the game's
    verdicts measured."""
    ports = placed.world_ports()
    go_low, call_low = ports["go_low"], ports["call_low"]
    go_high, call_high = ports["go_high"], ports["call_high"]
    d = rule.rise
    blocks = "1 block" if d == 1 else f"{d} blocks"
    ticks = rule.arithmetic()
    deck = placed.world_cell(rule.DECK)
    top = placed.world_cell(rule.deck_at(d))
    upper = _span([placed.world_cell((x, d - 1, 2)) for x in (-1, 0, 1)])
    shaft = placed.world_cell((1, d - 1, 1))
    frame = placed.frame
    off = _toward(frame, (0, 0, 1))
    side = _toward(frame, (1, 0, 0))
    # The cell beside the deck at the upper floor is shaft only where the
    # rule keeps it clear; at a rise of 1 it is the air over the lower
    # floor that a rider boards from, so the line names the step instead.
    if placed.world_volume().get(shaft) == "clear":
        fall = (f"at the upper floor the cell {shaft}, {side} of the deck, "
                f"is open shaft down to the lower floor, a fall of {blocks}")
    else:
        fall = (f"at the upper floor a step {side} off the deck is a drop "
                f"of {blocks} into {shaft}, over the lower floor")
    said = (f"stand on the deck at {deck} and press the floor button at "
            f"{go_low.cell} to ride up {blocks}: the deck stands at {top}, "
            f"still, {ticks['go_up']} game ticks after the press, and a "
            f"rider steps off {off} onto the upper landing at {upper}; there "
            f"the ceiling button at {go_high.cell} sends it down, still "
            f"{ticks['go_down']} ticks after the press; the wall buttons "
            f"call it to their floor -- the lower one at {call_low.cell}, "
            f"standing on {call_low.stand}, the upper one at "
            f"{call_high.cell}; {fall}; the upper landing and the upper "
            f"buttons float until a story is built up to them, so the "
            f"writer walks to neither upper button")
    words = " ".join(rule.describe(frame).splitlines())
    borders = [entry[0].upper() + entry[1:] + "."
               for entry in crossings(result)]
    return " ".join([said + ".", words] + borders)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, rise: int = 3,
        casing: str = "minecraft:stone",
        deck: str = "minecraft:smooth_stone", write: bool = False,
        name: str = "piston-elevator", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a piston elevator of ``rise`` blocks, cased in
    ``casing`` with a deck of ``deck``, its lowest slime in the column
    ``(x, z)``: ``lamp_switch.lay`` with ``PistonElevator(rise,
    casing=casing, deck=deck)``, made once the world and the name are
    checked, the label ``"piston elevator"``, the rule's own doorstep
    (:attr:`PistonElevator.doorstep`), ``allow_destruction=True`` and,
    right after its result is described, :func:`use`'s line, every other
    argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a refusal
    with nothing saved."""
    made = []

    def rule() -> PistonElevator:
        made.append(PistonElevator(rise, casing=casing, deck=deck))
        return made[-1]

    # The rule's doorstep is its own: the rule is made here once for it,
    # and again by lay once the world and the name are checked, so that a
    # refusal of either comes first.
    try:
        doorstep = PistonElevator(rise, casing=casing, deck=deck).doorstep
    except (TypeError, ValueError, NBTError):
        doorstep = None     # lay makes the rule, and says its refusal
    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out, allow_destruction=True,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the engine's lowest slime")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there, the lowest slime; the "
                             "ground there by default, so a session over an "
                             "elevator laid before names it")
    parser.add_argument("--rise", type=int, default=3,
                        help="the blocks between its floors, 1 or more; 3 "
                             "by default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block under its dust and buttons and of "
                             "its landings")
    parser.add_argument("--deck", default="minecraft:smooth_stone",
                        help="the block the rider stands on; never slime or "
                             "honey")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side a rider steps off by; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the open shaft on the other "
                             "side of the deck")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, rise=args.rise, casing=args.casing,
        deck=args.deck, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
