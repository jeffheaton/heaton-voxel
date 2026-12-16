"""Lay a minecart station -- a straight, level line of rails between two
dead-end stops, its cart sent from one stop to the other by a press of the
stone button at the stop it rests at -- the guarded way.

    python examples/cart_station.py <world> --at X Z            # a dry run
    python examples/cart_station.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> cart-station

``--at X Z`` is the column of the home end block, the block of casing the
home stop's button stands on, and ``--y`` the floor block under it, by
default the ground there: the station's floor course is laid there, under
the end blocks, the stops and every rail, so its box begins at its floor
course. ``--facing`` and ``--mirrored`` turn the station as a ``Frame``
does: designed facing south, the rails run east from the home stop to the
away stop, and the floor block north of each stop is where a player stands
to press its button. ``--count`` is how many units of five rails stand
between the stops, 1 to 12, 3 by default: the game ran 1, 2, 3 and 12, and
4 to 11 are written at ``tiled``, their proof saying so. A count above 12
is refused in the rule's own words: an unridden cart travels only through
chunks that tick. ``--casing`` names the block of every casing cell, the
floor course and the two end blocks, ``minecraft:stone`` by default; it
must carry a signal, since each button powers its stop through the block
it stands on. Only stone has been run in the game, so any other casing is
refused here until a verdict for it is recorded: the writer's refusal
offers ``proof="static"``, which this example does not pass, and which
writes no station -- a button is a source no rule throws, so neither of
its nets is judged statically. A casing of one's own is earned by
recording its verdict with ``tools/bench_machine.py --record`` and writing
the station through ``Builder(verdicts=)`` in a session of one's own.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the station and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, a cart found resting in either stop left as it stands and one
written at the home stop where the track holds none -- the aftercare, the
checks, and only then the save. A dry run keeps even its snapshot out of
the world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites`` and
the machine's name, ``cart-station`` by default, refused where it would not
be one plain name on every system.

Right after its result the session says, by their world cells, where the
home stop and the away stop are, which button sends the cart from each and
where to stand to press it; the floor a second session names as ``--y``;
each chunk border the track crosses, which the writer names as not judged
-- an unridden cart stops where a chunk nobody is near is not ticking; and
then the rule's own words on riding it (``CartStation.use``).

A second session over a station laid before names ``--y``, the low corner
of the box the first session's first line printed: once the station
stands, the ground at ``--at`` is its home end block. It finds every cell
standing and the cart resting in either stop, wherever in the stop's cell,
and writes none. Never lay it again while logged out riding its cart: the
game saves that cart with the player, so the writer finds the track empty
and writes a second.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a count the rule refuses, a casing
the station cannot be made of or one the game's verdicts do not cover, a
cart found mid-trip, among them -- with the reason on stderr.

The station holds neither dust nor a piston, so a verdict of it covers
every site, and the first line says so. Nothing here spells an entity's
id: the cart is the rule's.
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

from heaton_voxel.craft.build.machines.stations import (  # noqa: E402
    CartStation)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "cart station"

#: The casing a station is laid on unless ``--casing`` says otherwise.
CASING = "minecraft:stone"

#: How many units of five rails unless ``--count`` says otherwise.
COUNT = 3

#: The doorstep: the ground one out of the floor course's corner beside the
#: home end, local (across, up, out), designed facing south -- the walk to
#: both buttons' stands starts there.
DOORSTEP = (-1, -1, -1)


def use(placed, rule, result) -> str:
    """How the placed station is ridden, said right after ``result``, the
    writer's: where ``rule``'s home stop and away stop are -- the
    :class:`CartStation` that ``placed`` is a turn of -- by their world
    cells, which button sends the cart from each and where to stand to
    press it (each port's stand); the floor a second session names as
    ``--y``, the low y of the box, since the box begins at the floor course
    and once the station stands the ground at ``--at`` is its home end
    block; each chunk border ``result`` names, the track's crossings in the
    writer's own words; then :meth:`CartStation.use`."""
    cell = placed.world_cell
    ports = placed.world_ports()
    away, home = ports["send_away"], ports["send_home"]
    floor = placed.box()[0][1]
    said = (f"the cart rests at the home stop, {cell(rule.HOME)}, and the "
            f"away stop is {cell(rule.away)}, {rule.rails} rails along: "
            f"standing on {away.stand}, press the button at {away.cell} to "
            f"send it away, and standing on {home.stand}, the button at "
            f"{home.cell} to send it home; a second session over this "
            f"station names --y {floor}, the low corner of the box the first "
            f"line printed, since its box begins at its floor course and "
            f"once it stands the ground here is its home end block")
    return "; ".join([said] + crossings(result)) + ". " + rule.use()


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = COUNT,
        casing: str = CASING, write: bool = False,
        name: str = "cart-station", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a cart station of ``count`` units on ``casing``,
    its home end block in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``CartStation(count, casing=casing)``, made once the world and the name
    are checked, the label ``"cart station"``, the :data:`DOORSTEP` and,
    right after its result is described, :func:`use`'s line of the placed
    station and the writer's result, every other argument handed on. What
    it says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or the writer's own ``Refused`` -- or
    the rule's own refusal of its arguments, a count above 12 among them --
    with nothing written."""
    made = []

    def rule() -> CartStation:
        made.append(CartStation(count, casing=casing))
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
                        help="the column of the home end block")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default, so name it on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the station faces; south by "
                             "default, the rails running east")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the rails running the other "
                             "way")
    parser.add_argument("--count", type=int, default=COUNT,
                        help="how many units of five rails, 1 to 12; 3 by "
                             "default")
    parser.add_argument("--casing", default=CASING,
                        help="the block of every casing cell, one that "
                             "carries a signal; only minecraft:stone has "
                             "been run in the game, and any other is "
                             "refused until a verdict for it is recorded "
                             "(tools/bench_machine.py --record) and the "
                             "station written through Builder(verdicts=)")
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
