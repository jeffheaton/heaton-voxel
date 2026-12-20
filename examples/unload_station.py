"""Lay an unload station -- a cart station whose far stop empties its chest
minecart into a chest and sends it home once it is empty -- the guarded
way.

    python examples/unload_station.py <world> --at X Z            # a dry run
    python examples/unload_station.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> unload-station

``--at X Z`` is the column of the home end block, the block of casing the
home stop's button stands on, and ``--y`` the floor block under it, by
default the ground there: the station's floor course is laid there, under
the end blocks, the stops and every rail, and its detector in a trench one
block under that, beneath the far stop. ``--facing`` and ``--mirrored``
turn the station as a ``Frame`` does: designed facing south, the rails run
east from the home stop to the far stop, the hopper the far stop's rail
lies on empties the cart into a chest south of it, and the floor block
north of the home stop and south of the far end block are where a player
stands to press each button. ``--count`` is how many units of five rails
stand between the stops, 1 to 12, 3 by default: the game ran 1, 2, 3 and
12, and 4 to 11 are written at ``tiled``, their proof saying so. A count
above 12 is refused in the rule's own words. ``--casing`` names the block
of every casing cell, ``minecraft:stone`` by default; it must carry a
signal, since each button powers its stop through the block it stands on
and the detector powers the far end block through its torch. Only stone
has been run in the game, so any other casing is refused here until a
verdict for it is recorded: the writer's refusal offers
``proof="static"``, which this example does not pass, and which writes no
station -- a button is a source no rule throws, so neither of its nets is
judged statically. A casing of one's own is earned by recording its
verdict with ``tools/bench_machine.py --record`` and writing the station
through ``Builder(verdicts=)`` in a session of one's own.

The cart is written loaded, holding 16, 8 and 3 of the sorter's three
kinds, and with that load only: another would be a layout with no verdict.
What is put in it afterwards is the owner's.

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
the machine's name, ``unload-station`` by default, refused where it would
not be one plain name on every system.

Right after its result the session says, by their world cells, where the
two stops, the hopper and the chest are, which button sends the cart from
each stop and where to stand to press it; that an empty cart sent out
stays at the far stop until its button is pressed; what a full cart did in
a development run, never a verdict; the floor a second session names as
``--y``; each chunk border the track crosses, which the writer names as
not judged; and then the rule's own words on working it
(``UnloadStation.use``).

A second session over a station laid before names ``--y``, one above the
low corner of the box the first session's first line printed: the box
begins at the detector's trench, a block under the floor course, and once
the station stands the ground at ``--at`` is its home end block. It finds
every cell standing and the cart resting in either stop, wherever in the
stop's cell, and writes none; what the chest and the cart hold by then is
play, left as it stands.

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

from heaton_voxel.craft.build.machines.unload import (  # noqa: E402
    UnloadStation)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "unload station"

#: The casing a station is laid on unless ``--casing`` says otherwise.
CASING = "minecraft:stone"

#: How many units of five rails unless ``--count`` says otherwise.
COUNT = 3

#: The doorstep: the ground one out of the floor course's corner beside the
#: home end, local (across, up, out), designed facing south -- the walk to
#: both buttons' stands starts there.
DOORSTEP = (-1, -1, -1)

#: How far the floor course stands over the low corner of the station's
#: box: the detector's trench is one block under it.
TRENCH = 1


def full_cart(rule) -> str:
    """What the full cart's development run showed, in the rule's own words
    (:meth:`UnloadStation.describe`'s line on it): no verdict."""
    return next(line for line in rule.describe().splitlines()
                if line.startswith("A full cart"))


def use(placed, rule, result) -> str:
    """How the placed station is worked, said right after ``result``, the
    writer's: where ``rule``'s home stop and far stop are -- the
    :class:`UnloadStation` that ``placed`` is a turn of -- by their world
    cells, the hopper under the far stop and the chest it empties the cart
    into, which button sends the cart from each stop and where to stand to
    press it (each port's stand); that an empty cart sent out stays at the
    far stop until its button is pressed; what the full cart's development
    run showed (:func:`full_cart`); the floor a second session names as
    ``--y``, :data:`TRENCH` over the low y of the box; each chunk border
    ``result`` names, the track's crossings in the writer's own words; then
    :meth:`UnloadStation.use`."""
    cell = placed.world_cell
    ports = placed.world_ports()
    away, home = ports["send_away"], ports["send_home"]
    floor = placed.box()[0][1] + TRENCH
    said = (f"the cart rests loaded at the home stop, {cell(rule.HOME)}, and "
            f"the far stop is {cell(rule.away)}, {rule.rails} rails along, "
            f"its rail on the hopper at {cell(rule.hopper)}, which empties "
            f"the cart into the chest at {cell(rule.chest)}: standing on "
            f"{away.stand}, press the button at {away.cell} to send it away, "
            f"and it comes home on its own once the hopper has passed the "
            f"last of its load; an empty cart sent out stays at the far "
            f"stop, and standing on {home.stand}, the button at {home.cell} "
            f"sends it home; a second session over this station names --y "
            f"{floor}, one above the low corner of the box the first line "
            f"printed, since its detector's trench is a block under its "
            f"floor course and once it stands the ground here is its home "
            f"end block")
    return ("; ".join([said] + crossings(result)) + ". " + full_cart(rule)
            + " " + rule.use())


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = COUNT,
        casing: str = CASING, write: bool = False,
        name: str = "unload-station", dimension: str | None = None,
        out=print) -> dict:
    """One session laying an unload station of ``count`` units on
    ``casing``, its home end block in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``UnloadStation(count, casing=casing)``, made
    once the world and the name are checked, the label ``"unload
    station"``, the :data:`DOORSTEP` and, right after its result is
    described, :func:`use`'s line of the placed station and the writer's
    result, every other argument handed on. What it says, returns and
    raises is ``lay``'s: ``{"result", "report", "problems", "saved",
    "diff"}``, or the writer's own ``Refused`` -- or the rule's own refusal
    of its arguments, a count above 12 among them -- with nothing
    written."""
    made = []

    def rule() -> UnloadStation:
        made.append(UnloadStation(count, casing=casing))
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
