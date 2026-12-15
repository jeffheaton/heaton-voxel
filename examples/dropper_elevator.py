"""Lay a dropper elevator -- a column of droppers that lifts a stack of items
up into a chest, fed by a held repeater clock's wave climbing round it --
the guarded way.

    python examples/dropper_elevator.py <world> --at X Z            # a dry run
    python examples/dropper_elevator.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> dropper-elevator

``--at X Z`` is the column of the bottom dropper, and ``--y`` its floor
block, by default the ground there: the lift's floor course is laid there,
under the bottom dropper, the clock and the chain's lowest level, so its
box begins at its floor course. Once the lift stands, the ground there is
its chest, ``3 count`` blocks up, so a second session over a lift laid
before names ``--y``: the low y of the box the first session's first line
printed. ``--facing`` and ``--mirrored`` turn the lift as a ``Frame``
does: designed facing south, the clock stands ten blocks west of the
column, its lever on its north side, and the bottom dropper is filled from
its south face. ``--count`` is how many units of three droppers, 1 to 20,
2 by default: the game ran 1, 2 and 3, and 4 to 20 are written at
``tiled``, their proof saying so. A count above 20 is refused in the
rule's own words. ``--casing`` names the block of every casing cell, the
clock's and the taps beside the droppers alike, ``minecraft:stone`` by
default. Only stone has been run in the game, so any other casing is
refused here until a verdict for it is recorded: the writer's refusal
offers ``proof="static"``, which this example does not pass, and which
writes no lift. A casing of one's own is earned by recording its verdict
with ``tools/bench_machine.py --record`` and writing the lift through
``Builder(verdicts=)`` in a session of one's own. A player comes to the
clock's lever standing on the floor block north of it: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the lift and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. The lift's
wave runs through the clock's loop and its items through droppers,
neither of which the static checks follow, so it is written only where the
game has run its layout, or a tiling of it: this example offers no other
proof. A dry run keeps even its snapshot out of the world, and a write
that saves nothing takes back the snapshot it took. ``--name`` is the
worksite's directory under the world's ``worksites`` and the machine's
name, ``dropper-elevator`` by default, refused where it would not be one
plain name on every system.

Right after its result the session says, by their world cells, how the
bottom dropper is reached -- designed facing south, from the north,
between the clock and the column, over the feed dust or the repeater just
west of the column, which walking breaks neither of, into the pocket south
of the dropper, whose south face is the only one a player can stand at,
the compass words turned with the lift as its cells are -- to put a stack in
it, pull the clock's lever, find the stack in the chest ``3 count`` blocks
up, the first item and all 64 in the rule's own ticks, and push the lever
back; the floor a second session names as ``--y``; each chunk border the
clock's box crosses, which the writer names as not judged; and then the
rule's own words for the rest (``DropperElevator.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a count the rule refuses, a casing
the lift cannot be made of or one the game's verdicts do not cover, or a
site they do not cover, among them -- with the reason on stderr.

The lift holds dust, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover, and the writer's refusal of such a site names the same
shifts. The writer reads the chunks sixteen blocks round the clock's
lever, ten blocks west and four north of ``--at``: every one of them must
be generated.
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

from heaton_voxel.craft.build.machines.droppers import (  # noqa: E402
    DropperElevator)
from heaton_voxel.craft.geometry import OPPOSITE, heading_of  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "dropper elevator"

#: The doorstep: the clock's stand, the floor block north of its lever,
#: local (across, up, out), designed facing south.
DOORSTEP = DropperElevator.STAND

#: The feed dust and the chain's first repeater, just west of the column,
#: which a player steps over into the pocket: local (across, up, out).
FEED_DUST = (-3, 0, 0)
FIRST_R = (-2, 0, 0)
#: The pocket's cell before the bottom dropper's south face.
POCKET = (0, 0, 1)

#: A stack, and the ticks a second.
STACK = 64
#: The ticks between one item and the next: the clock's period.
PERIOD = 12
TICKS_A_SECOND = 20

#: The lines of ``DropperElevator.describe`` the ``use`` line does not
#: repeat, by how each begins: how it is worked, and how the bottom
#: dropper is reached, which the line says itself with world cells.
_NOT_SAID = ("A dropper elevator of", "The bottom dropper is reached")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`DropperElevator.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def use(placed, rule, result) -> str:
    """How the placed lift is used, said right after ``result``, the
    writer's: how the bottom dropper of ``rule`` -- the
    :class:`DropperElevator` that ``placed`` is a turn of -- is reached,
    by the world cells of the feed dust, the first repeater and the pocket
    and by compass words turned with the lift (the dropper's open face its
    world port's, the side one comes in from opposite it, and the side of
    the column the feed dust lies on read off their world cells);
    to put a stack in it, pull the clock's lever, standing on its stand,
    find the stack in the chest, the first item and all 64 in the rule's
    own ticks, and push the lever back; the floor a second session names
    as ``--y``, the low y of the box, since the box begins at the floor
    course; each chunk border ``result`` names; then :func:`described`."""
    cell = placed.world_cell
    bottom, chest = cell(rule.BOTTOM), cell(rule.chest)
    dust, repeater, pocket = cell(FEED_DUST), cell(FIRST_R), cell(POCKET)
    ports = placed.world_ports()
    enable = ports["enable"]
    # The compass words, turned with the lift: the dropper's open face,
    # which the pocket is on, the side one comes in from, opposite it, and
    # the side of the column the feed dust lies on.
    face = ports["in"].face
    beside = heading_of(dust[0] - bottom[0], dust[2] - bottom[2])
    floor = placed.box()[0][1]
    ticks = rule.arithmetic()
    whole = ticks["first"] + PERIOD * (STACK - 1)
    seconds = round(whole / TICKS_A_SECOND)
    said = (f"the bottom dropper at {bottom} is filled from the pocket "
            f"{face} of it, at {pocket}: come in from the {OPPOSITE[face]} "
            f"between the clock and the column, step over the feed dust at "
            f"{dust} or the repeater at {repeater} just {beside} of the "
            f"column, which walking breaks neither of, into the pocket, and "
            f"open the dropper's {face} face -- its other faces cannot be "
            f"stood at; put a stack "
            f"in it, pull the lever at {enable.cell}, standing on "
            f"{enable.stand}, and find the stack in the chest at {chest}, "
            f"{rule.height} blocks up, the first item {ticks['first']} ticks "
            f"after the pull and all {STACK} in {whole} ticks, about "
            f"{seconds} seconds; then push the lever back; a second session "
            f"over this lift names --y {floor}, the low corner of the box "
            f"the first line printed, since its box begins at its floor "
            f"course and once it stands the ground here is its chest")
    return "; ".join([said] + crossings(result)) + ". " + described(rule)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 2,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "dropper-elevator", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a dropper elevator of ``count`` units on
    ``casing``, its bottom dropper in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``DropperElevator(count, casing=casing)``,
    made once the world and the name are checked, the label ``"dropper
    elevator"``, the player's :data:`DOORSTEP` and, right after its result
    is described, :func:`use`'s line of the placed lift and the writer's
    result, every other argument handed on. What it says, returns and
    raises is ``lay``'s: ``{"result", "report", "problems", "saved",
    "diff"}``, or the writer's own ``Refused`` -- or the rule's own refusal
    of its arguments, a count above 20 among them -- with nothing
    written."""
    made = []

    def rule() -> DropperElevator:
        made.append(DropperElevator(count, casing=casing))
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
                        help="the column of the bottom dropper")
    parser.add_argument("--y", type=int, default=None,
                        help="its floor block; the ground there by default, "
                             "so name it on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the lift faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the chain climbs the other way")
    parser.add_argument("--count", type=int, default=2,
                        help="how many units of three droppers, 1 to 20; 2 "
                             "by default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of every casing cell; only "
                             "minecraft:stone has been run in the game, and "
                             "any other is refused until a verdict for it is "
                             "recorded (tools/bench_machine.py --record) and "
                             "the lift written through Builder(verdicts=)")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, count=args.count, casing=args.casing,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
