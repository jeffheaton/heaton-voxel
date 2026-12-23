"""Lay an item stream -- a channel of flowing water stepping down from one
source to a hopper and a chest, which carries what is dropped into it --
the guarded way.

    python examples/item_stream.py <world> --at X Z            # a dry run
    python examples/item_stream.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> item-stream

``--at X Z`` is the column of the hopper under the stream's last fall, and
``--y`` the floor block under it, by default the ground there: nothing is
written in the floor course, so the stream stands on the ground as it is
and its box begins at the hopper's level. Once the stream stands, the
column reader at ``--at`` stands in its water over the hopper, so a second
session over a stream laid before names ``--y``: one under the low corner
of the box the first session's first line printed. ``--facing`` turns the
stream as a ``Frame`` does: designed facing south, its rows step up
eastward from the hopper, the chest stands south of the hopper, and the
source is lidded at the east end. ``--count`` is how many units of seven
flows and a fall, 1 to 16, 3 by default: the game ran 1, 2 and 3, and 4 to
16 are written at ``tiled``, their proof saying so. A count outside 1 to
16 is refused in the rule's own words. ``--casing`` names the block of the
bed the water runs over, ``minecraft:stone`` by default, which is the bed
the game ran; any other bed the rule takes is a layout the game has not
run, so it is written at ``proof="static"``, on the writer's static
checks, and the first line says so -- the catch from the hopper to the
chest is judged there, and what the water carries from the inlet to the
hopper is named not judged. A bed the rule refuses is refused in its own
words. A player comes to the chest standing on the floor block south of
it.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the stream and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the water's among them: the stream's water is the game's own, read
from the captured table, and the writer refuses to write it where water
already stands in a cell of the stream's -- the aftercare, the checks,
and only then the save. A dry run keeps even its snapshot out of the
world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites``
and the machine's name, ``item-stream`` by default, refused where it
would not be one plain name on every system.

Right after its result the session says, by its world cell, where the
inlet is -- the open cell over the top row's first flow, beside the
lidded source -- and how far over the ground; that the stream is fed from
above, since nothing thrown from the ground clears its walls; the chest,
the floor block it is opened from and how long the ride takes; the floor a
second session names as ``--y``; each chunk border the writer names; and
then the rule's own words for the rest (``ItemStream.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a count or a bed the rule refuses
among them -- with the reason on stderr.

The stream holds no dust and no piston, the blocks whose updates the game
takes in an order the site's position fixes, so a verdict of it covers
every site: the first line names the site's hash class all the same, and
says so.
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

from heaton_voxel.craft.build.machines.streams import (  # noqa: E402
    ItemStream)
from heaton_voxel.nbt import NBTError  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "item stream"

#: The bed the game ran.
STONE = "minecraft:stone"

#: The doorstep: the floor block south of the chest, where a player stands
#: to open it, local (across, up, out), designed facing south.
DOORSTEP = ItemStream.STAND

#: The ticks a second.
TICKS_A_SECOND = 20

#: What the first line says of a stream on any other bed than stone.
STATIC = ("a bed other than minecraft:stone is a layout the game has not "
          "run, so it is written at proof='static', on the writer's static "
          "checks: the catch from the hopper to the chest is judged, and "
          "the ride from the inlet to the hopper is not")

#: The lines of ``ItemStream.describe`` the ``use`` line does not repeat,
#: by how each begins: what it is and how it is fed, which the line says
#: itself with world cells.
_NOT_SAID = ("An item stream of", "It is fed from above")


def sample(rule) -> bool:
    """Whether ``rule`` stands on the bed the game ran: stone, at any
    count."""
    return rule == ItemStream(rule.count, casing=STONE)


#: How ``ItemStream.describe``'s line of the game's ticks begins at a
#: count the game did not run, which says a bound as this stream's and so
#: is left out for any bed but stone, where the ride is not judged. At a
#: count the game ran, the line on another bed begins "The game was asked
#: the stone stream" and says the stone stream's ticks as stone's measure
#: and no measure of this bed, and it is kept.
_TIMING = ("The game was asked 1, 2 and 3 units",)


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`ItemStream.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names, and, for a stream on any bed but stone
    (:func:`sample`) at a count the game did not run, less its line of the
    game's bound (:data:`_TIMING`), which would say a bound as this
    stream's where the ride is not judged. On another bed at a count the
    game ran, its line of the stone stream's ticks, said as stone's
    measure and no measure of this bed, is kept."""
    skipped = _NOT_SAID if sample(rule) else _NOT_SAID + _TIMING
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(skipped))


def use(placed, rule, result) -> str:
    """How the placed stream is used, said right after ``result``, the
    writer's: the inlet of ``rule`` -- the :class:`ItemStream` that
    ``placed`` is a turn of -- by its world cell, over the top row's first
    flow and beside the lidded source, and how far over the ground it
    stands; that the stream is fed from above, since nothing thrown from
    the ground clears its walls; the chest, the floor block it is opened
    from and how long the ride takes, a measure at a count the game ran
    on stone and a bound past them -- on any other bed, which the game
    never ran, that the ride is not judged, with the stone stream's
    ticks said as the stone stream's; the floor a second session names
    as ``--y``, one under the low corner of the box, since the column
    reader at the hopper's column stands in the water over it once the
    stream stands; each chunk border ``result`` names; then
    :func:`described`."""
    cell = placed.world_cell
    inlet, flow = cell(rule.inlet), cell(rule.first_flow)
    source = cell(rule.source)
    chest, stand = cell(rule.CHEST), cell(rule.STAND)
    floor = placed.box()[0][1] - 1
    height = rule.inlet[1]
    measured = rule.measures().get("ride")
    if not sample(rule):
        # The game ran the stream on stone alone: on any other bed the ride
        # is not judged, and the stone stream's ticks are said as its own.
        timing = (f"how long the ride takes is not judged on a bed of "
                  f"{rule.casing.name}, which the game was never given: "
                  f"its verdicts are of the stream on {STONE} alone")
        if measured:
            timing += (f", where at this count it gave the first item "
                       f"{measured['first']} ticks after the drop and all "
                       f"{rule.DROPPED} of a stack in {measured['all']}")
    elif measured:
        whole = measured["all"]
        timing = (f"the first item {measured['first']} ticks after the drop "
                  f"and all {rule.DROPPED} of a stack in {whole} ticks, "
                  f"about {round(whole / TICKS_A_SECOND)} seconds")
    else:
        timing = (f"the first item within {rule.bound()} ticks of the drop, "
                  f"a bound and no measure, and each next one "
                  f"{rule.PERIOD} ticks behind it")
    said = (f"the inlet is the open cell at {inlet}, {height} blocks over "
            f"the ground, over the top row's first flow at {flow} beside "
            f"the lidded source at {source}; the stream is fed from above "
            f"-- drop items into the open channel there, from a dropper or "
            f"a floor at the inlet's level, or from over the channel; a "
            f"hopper beside it feeds nothing, since a hopper passes items "
            f"only into a container; nothing thrown from the ground clears "
            f"its walls -- "
            f"and they ride the water down into the chest at {chest}, "
            f"opened standing on {stand}, {timing}; a second session over "
            f"this stream names --y {floor}, one under the low corner of "
            f"the box the first line printed, since once it stands the "
            f"ground here is the water over its hopper")
    return "; ".join([said] + crossings(result)) + ". " + described(rule)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, count: int = 3,
        casing: str = STONE, write: bool = False, name: str = "item-stream",
        dimension: str | None = None, out=print) -> dict:
    """One session laying an item stream of ``count`` units on a bed of
    ``casing``, its hopper in the column ``(x, z)``: ``lamp_switch.lay``
    with ``ItemStream(count, casing=casing)``, made once the world and the
    name are checked, the label ``"item stream"``, the player's
    :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line of the placed stream and the writer's result, every
    other argument handed on. A stream on stone (:func:`sample`) is
    written at the writer's default proof, ``run`` or ``tiled`` by its
    count; one on any other bed at ``proof="static"``, the first line
    saying so (:data:`STATIC`). What it says, returns and raises is
    ``lay``'s: ``{"result", "report", "problems", "saved", "diff"}``, or
    the writer's own ``Refused`` -- or the rule's own refusal of its
    arguments, a count outside 1 to 16 or a bed it cannot keep among them
    -- with nothing written."""
    made = []

    def rule() -> ItemStream:
        made.append(ItemStream(count, casing=casing))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the stream stands; a stream on
        # another bed says there that it is written at static. Which it is
        # is known once the rule is made, before that line.
        if not said:
            said.append(line)
            if made and not sample(made[-1]):
                line = f"{line}; {STATIC}"
        out(line)

    def proof() -> dict:
        # The rule is made inside lay, after the world and the name are
        # checked; a stream on another bed is static whatever its count, so
        # the keyword is decided from the arguments alone, by the same
        # value the rule will be.
        try:
            given = ItemStream(count, casing=casing)
        except (TypeError, ValueError, NBTError):
            return {}   # the rule refuses it inside lay, in its own words
        return {} if sample(given) else {"proof": "static"}

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result),
               **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the hopper under the last fall")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the hopper; the ground "
                             "there by default, so name it on a second "
                             "session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the stream faces; south by default")
    parser.add_argument("--count", type=int, default=3,
                        help="how many units of seven flows and a fall, 1 "
                             "to 16; 3 by default")
    parser.add_argument("--casing", default=STONE,
                        help="the block of the bed the water runs over; "
                             "minecraft:stone is the bed the game's "
                             "verdicts cover, and any other is written at "
                             "proof='static'")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        count=args.count, casing=args.casing, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
