"""Lay a honey station -- a beehive read by a comparator, and a dispenser
of shears that cuts the comb from it each time its bees have filled it, a
hopper under the hive taking the comb into a chest -- the guarded way.

    python examples/honey_station.py <world> --at X Z            # a dry run
    python examples/honey_station.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> honey-station

``--at X Z`` is the column of the station's local ``(0, 0, 0)``, the
north-west corner of its box, and ``--y`` the floor block under it, by
default the ground there: nothing is written in the floor course, so the
box's low corner is one over ``--y``. ``--facing`` and ``--mirrored`` turn
the station as a ``Frame`` does: designed facing south, the bees fly in and
out by the hive's south front, over the chest, which is opened from the
floor south of it. There is no ``--casing`` and no ``--shears``: the game
ran the station on stone with one pair of shears, and the static checks
judge no hive, so the writer would write any other by no proof. More pairs
go into the dispenser by hand, up to nine.

**It is laid empty.** No bee is written: the owner brings the bees and
plants flowers near them, and the first line the session says ends saying
so. What the game was asked is the honey, the hive set to each level by
hand; bees at work were not run. By the game's code they stay in at night
and while it rains anywhere in the overworld, a station in a desert
included, so an idle hive is no fault then.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the station and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the walk from the chest's stand among them -- the aftercare, the
checks, and only then the save. A dry run keeps even its snapshot out of
the world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites`` and
the machine's name, ``honey-station`` by default, refused where it would
not be one plain name on every system.

Once the station stands the ground at ``--at`` is its own casing, so a
second session over a station laid before names ``--y``: one under the low
corner of the box the first session's first line printed -- and another
``--name``, since a second session under the first one's name finds its own
saved build as drift and is refused. A session with no ``--y`` that finds a
station laid before standing at ``--at`` -- its hive, dispenser and
comparator where a station of any facing and either hand, on a floor at or
under the ground there, would have them -- is refused in the session's own
words before anything is opened, naming that floor as the ``--y`` and,
where the session was asked for another turn, the turn the station has.

**Run a second session at night.** It leaves the owner's bees, those in the
hive and those in the station's own open cells, which it counts. A bee
within a block of the hive outside those cells, or beside or under the
hopper, the chest or the dispenser, is refused by the writer, by name, with
nothing written, as anything standing there is; at night every bee is in.

Right after its result the session says, by their world cells, where the
bees go in, the dispenser and the cell it is given more shears from, and
the chest and the floor it is opened from; the ``--y`` a second session
names, under another ``--name`` and at night; and then the rule's own words
for the rest (``HoneyStation.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed, with the reason on stderr.

The station holds dust, whose updates the game takes in an order the
site's position fixes, so its verdicts cover the 256 hash classes and the
16 seamed residues the game ran it at: a site whose footprint crosses a
hash seam at another residue is refused by the writer, and the first line
names the shifts onto an interior site.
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

from heaton_voxel.craft.build.machines.apiary import (  # noqa: E402
    HoneyStation)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import COMPASS, Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "honey station"

#: What the first line ends with: the station is laid empty, and the bees
#: and their flowers are the owner's to bring.
EMPTY = ("it is laid empty, no bee written: bring up to three bees and let "
         "them in by the hive's front, and plant flowers near it")

#: The cells of a station laid before that a session with no ``--y`` looks
#: for, local: the hive, the dispenser and the comparator, each by its block
#: alone, since play moves their states.
MARKERS = (HoneyStation.HIVE, HoneyStation.DISPENSER,
           HoneyStation.COMPARATOR)

#: The lines of ``HoneyStation.describe`` the ``use`` line does not repeat,
#: by how each begins: the bees, the shears and the chest, which the line
#: says itself with world cells.
_NOT_SAID = ("The hive is laid empty", "One pair of shears is",
             "Open the chest from the floor")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`HoneyStation.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def laid_before(save, rule, frame, *, dimension: str | None = None):
    """Where a station laid before stands at ``frame``'s column, whichever
    way it was turned: ``(found, cells)``, the :class:`Frame` it has there
    and the world cells of :data:`MARKERS`, each holding ``rule``'s block of
    it in ``save``; None where none stands. ``frame``'s own turn is tried
    first, then the seven others, each on every floor from ``frame``'s own
    down to one under the station's top."""
    x, top, z = frame.origin
    blocks = rule.circuit().blocks
    names = [blocks[local].name for local in MARKERS]
    turns = sorted(((facing, mirrored) for facing in COMPASS
                    for mirrored in (False, True)),
                   key=lambda turn: turn != (frame.facing, frame.mirrored))
    for facing, mirrored in turns:
        for floor in range(top, top - HoneyStation.HIGH[1] - 2, -1):
            there = Frame((x, floor, z), facing, mirrored=mirrored)
            # A machine's frame has its origin at the floor block under the
            # rule's (0, 0, 0).
            cells = [there.cell(across, up + 1, out)
                     for across, up, out in MARKERS]
            found = [save.get_block(*cell, dimension=dimension)
                     for cell in cells]
            if all(state is not None and state.name == name
                   for name, state in zip(names, found)):
                return there, cells
    return None


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`HoneyStation`
    whose ``turned`` it hands on, once -- where no ``--y`` was given
    (``y_given`` false) -- :func:`laid_before` has found no station laid
    before at the turn's column, and its ``casing``."""

    def __init__(self, rule: HoneyStation, world, *, y_given: bool,
                 dimension: str | None = None):
        self.rule = rule
        self._world = world
        self._y_given = y_given
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        if not self._y_given:
            found = laid_before(_load(self._world), self.rule, frame,
                                dimension=self._dimension)
            if found is not None:
                there, (hive, dispenser, _) = found
                floor = there.origin[1]
                turn = ""
                if (there.facing, there.mirrored) != (frame.facing,
                                                      frame.mirrored):
                    hand = "with" if there.mirrored else "without"
                    turn = (f" and --facing {there.facing}, {hand} "
                            f"--mirrored, as it was laid")
                fault = (f"a honey station laid before stands at --at, its "
                         f"hive at {hive} and its dispenser at {dispenser}, "
                         f"on the floor at y {floor}; name --y {floor}, the "
                         f"floor it stands on{turn}, under a --name no "
                         f"session over it has used")
                raise Refused(f"{fault}. Nothing was written",
                              faults=[fault])
        return self.rule.turned(frame)


def use(placed, rule, *, name: str = "honey-station") -> str:
    """How the placed station is kept, said right after the writer's
    result: by their world cells, the hive of ``rule`` -- the
    :class:`HoneyStation` that ``placed`` is a turn of -- and the cell
    before its front the bees come in by, the dispenser and the cell beside
    it more shears are put in from, the last dust of the line, broken and
    laid back to start a station that ran out of them, the chest and the
    floor block it is opened from; the ``--y`` a second session names, one
    under the low corner of the box, under another ``--name`` than
    ``name``, the session's, which a second session would find as drift,
    and at night; then :func:`described`."""
    cell = placed.world_cell
    floor = cell((0, -1, 0))[1]
    ports = placed.world_ports()
    across, up, out = rule.DISPENSER
    beside = cell((across, up, out + 1))
    return (
        f"bring bees, up to three, and let them into the hive at "
        f"{cell(rule.HIVE)} by its {ports['bees'].face} front, through "
        f"{cell(rule.DOOR)}, which must stay open, and plant flowers within "
        f"reach of them; each time they fill the hive the dispenser at "
        f"{cell(rule.DISPENSER)} cuts it and three honeycomb go into the "
        f"chest at {cell(rule.CHEST)}, opened standing on "
        f"{cell(rule.CHEST_STAND)}; no bee is angered; the dispenser is laid "
        f"holding {rule.shears} pair of shears, 238 cuts a pair: put more in "
        f"by hand from {beside}, on its {ports['shears'].face} side, up to "
        f"nine pairs, before the last one breaks: if the dispenser has run "
        f"out with the hive full, fresh shears alone do not start it again, "
        f"so put a pair in, then break the dust at {cell(rule.LAST)} and lay "
        f"it back; a second session over this station names --y {floor}, "
        f"one under the low corner of the box the first line printed, since "
        f"once it stands the ground here is its own casing, and another "
        f"--name -- {name}-again, say -- since under {name} it finds its own "
        f"saved build as drift and is refused, and is best run at night. "
        + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, write: bool = False,
        name: str = "honey-station", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a honey station, its local ``(0, 0, 0)`` in the
    column ``(x, z)``: ``lamp_switch.lay`` with ``HoneyStation()``, handed
    to it as a :class:`Laid`, whose turn refuses a session with no ``y`` over a
    station laid before; the label ``"honey station"``, the chest's stand as
    the doorstep, its first line ending with :data:`EMPTY`, and, right after
    its result is described, :func:`use`'s line of the placed station, every
    other argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a ``Refused`` --
    the writer's, or the session's own -- with nothing written."""
    station = HoneyStation()
    said = []

    def first(line: str) -> None:
        # The first line lay says is where the station stands; it ends
        # saying the station is laid empty and the bees are the owner's.
        if not said:
            line = f"{line}; {EMPTY}"
        said.append(line)
        out(line)

    return lay(world,
               lambda: Laid(station, world, y_given=y is not None,
                            dimension=dimension),
               x, z, label=LABEL, doorstep=HoneyStation.CHEST_STAND, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then=lambda placed: use(placed, station, name=name))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the station's local (0, 0, 0), "
                             "the north-west corner of its box")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default, so name it, with another --name, on a "
                             "second session, best run at night")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the station faces; south by "
                             "default, the hive's front and the chest then "
                             "to the south")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the dispenser on the other "
                             "side of the hive")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
