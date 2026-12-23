"""Lay a shear station -- a sheep on a block of turf ringed by grass, an
observer watching the turf, and a dispenser of shears before the sheep that
it fires each time the sheep eats, a hopper cart under the turf taking the
wool into a chest -- the guarded way.

    python examples/shear_station.py <world> --at X Z            # a dry run
    python examples/shear_station.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> shear-station

``--at X Z`` is the column of the station's local ``(0, 0, 0)``, the
north-west corner of its box, and ``--y`` the floor block under it, by
default the ground there: nothing is written in the floor course, so the
box's low corner is one over ``--y``. ``--facing`` and ``--mirrored`` turn
the station as a ``Frame`` does: designed facing south, the dispenser
stands north of the sheep firing south, and the chest east of the hopper
under the turf, opened from the floor south of it. ``--shears`` is how many
pairs of shears the dispenser is laid holding, 1 by default: the game ran
the station with one pair, and with more it is a layout no run has made,
whose observer's pulse the static checks do not judge, so the writer would
write it by no proof -- the session refuses any other count in its own
words, naming the way to more: lay it with one pair and put more in the
dispenser by hand, up to nine. A count outside 1 to 9 is the rule's own
refusal. There is no ``--casing``, for the same reason: the game ran the
station on stone.

**It is laid empty.** No sheep is written: the owner leads one sheep in
from above into the glass cell -- and **takes the lead off**, since a
firing at a leashed sheep cuts it loose, costs the shears a use and shears
nothing -- and the first line the session says ends saying so. A sheep
found standing in the cell when the station is laid again is the owner's:
the writer leaves it as it stands and counts it. The world's game rule
``mob_griefing`` must be on: with it off the sheep's bite never turns its
turf to dirt, so the observer never fires, and the writer refuses such a
world.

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
the machine's name, ``shear-station`` by default, refused where it would
not be one plain name on every system.

A second session over a station laid before names ``--y``: one under the
low corner of the box the first session's first line printed -- and
another ``--name``, since a second session under the first one's name
finds its own saved build as drift and is refused. The column at ``--at``
holds no block of the station, so the ground there stays the floor, but
every machine example takes one rule for a second session, and a session
with no ``--y`` that finds a station laid before standing at ``--at`` --
its observer, dispenser and glowstone where a station in the session's
frame on a floor at or under the ground there would have them -- is
refused in the session's own words before anything is opened, naming that
floor as the ``--y``.

Right after its result the session says, by their world cells, where the
sheep comes in and stands, the turf, the dispenser and the cell it is
given more shears from, the cart, and the chest and the floor it is opened
from; each chunk border the writer names; the ``--y`` a second session
names, under another ``--name``; and then the rule's own words for the
rest (``ShearStation.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed, with the reason on stderr.

The station holds dust, whose updates the game takes in an order the
site's position fixes, so its verdicts cover the 256 hash classes and the
16 seamed residues the game ran it at, its signal scenario at every one
and the scenarios its sheep needs as declared stages (``run, staged``): a
site whose footprint crosses a hash seam at another residue is refused by
the writer, and the first line names the shifts onto an interior site.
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

from heaton_voxel.craft.build.machines.shears import (  # noqa: E402
    ShearStation)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "shear station"

#: How many pairs of shears the game ran the station holding.
SHEARS = 1

#: What the first line ends with: the station is laid empty, how the sheep
#: comes in, and to take the lead off.
EMPTY = ("it is laid empty, no sheep written: lead one sheep in from above "
         "into its glass cell, then take the lead off, since a firing at a "
         "leashed sheep cuts it loose, costs the shears a use and shears "
         "nothing")

#: The cells of a station laid before that a session with no ``--y`` looks
#: for, local: the observer, the dispenser and the glowstone, each by its
#: block alone, since play moves the first two's states.
MARKERS = (ShearStation.OBSERVER, ShearStation.DISPENSER,
           ShearStation.GLOWSTONE)

#: The lines of ``ShearStation.describe`` the ``use`` line does not repeat,
#: by how each begins: how the sheep comes in, the shears, and the chest
#: and the cart, which the line says itself with world cells.
_NOT_SAID = ("Bring the sheep in from above", "One pair of shears is",
             "Open the chest from the floor")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`ShearStation.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def made(shears) -> ShearStation:
    """``ShearStation(shears=shears)`` -- the rule's own refusal of a count
    outside 1 to 9 -- refused in the session's own words for any count but
    :data:`SHEARS`, the one the game ran: a ``Refused`` naming the way to
    more, raised with nothing written."""
    rule = ShearStation(shears=shears)
    if rule.shears != SHEARS:
        fault = (f"the game ran the shear station with {SHEARS} pair of "
                 f"shears in its dispenser; with {rule.shears} it is a "
                 f"layout no run has made, whose observer's pulse the "
                 f"static checks do not judge, so the writer would write it "
                 f"by no proof: lay it with --shears {SHEARS} and put more "
                 f"pairs into the dispenser by hand, up to nine")
        raise Refused(f"{fault}. Nothing was written", faults=[fault])
    return rule


def laid_before(save, rule, frame, *, dimension: str | None = None):
    """Where a station laid before stands at ``frame``'s column: the first
    floor, from ``frame``'s own down to one under the station's top, on
    which ``rule`` turned as ``frame`` turns it has every cell of
    :data:`MARKERS` holding its block in ``save``. ``(floor, cells)``, the
    world cells found; None where none is."""
    x, top, z = frame.origin
    for floor in range(top, top - ShearStation.HIGH[1] - 2, -1):
        placed = rule.turned(Frame((x, floor, z), frame.facing,
                                   mirrored=frame.mirrored))
        planned = placed.world_cells()
        cells = [placed.world_cell(local) for local in MARKERS]
        found = [save.get_block(*cell, dimension=dimension) for cell in cells]
        if all(state is not None and state.name == planned[cell].name
               for cell, state in zip(cells, found)):
            return floor, cells
    return None


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`ShearStation`
    whose ``turned`` it hands on, once -- where no ``--y`` was given
    (``y_given`` false) -- :func:`laid_before` has found no station laid
    before at the turn's column, and its ``casing``."""

    def __init__(self, rule: ShearStation, world, *, y_given: bool,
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
                floor, (observer, dispenser, _) = found
                fault = (f"a shear station laid before stands at --at, its "
                         f"observer at {observer} and its dispenser at "
                         f"{dispenser}, on the floor at y {floor}; name --y "
                         f"{floor}, the floor it stands on, under a --name "
                         f"no session over it has used")
                raise Refused(f"{fault}. Nothing was written",
                              faults=[fault])
        return self.rule.turned(frame)


def use(placed, rule, result, *, name: str = "shear-station") -> str:
    """How the placed station is kept, said right after ``result``, the
    writer's: by their world cells, the sheep cell of ``rule`` -- the
    :class:`ShearStation` that ``placed`` is a turn of -- and the turf it
    stands on, the dispenser and the cell beside it more shears are put in
    from, the cart under the turf, the chest and the floor block it is
    opened from; each chunk border ``result`` names; the ``--y`` a second
    session names, one under the low corner of the box, under another
    ``--name`` than ``name``, the session's, which a second session would
    find as drift; then :func:`described`."""
    cell = placed.world_cell
    floor = cell((0, -1, 0))[1]
    low, high = (cell(one) for one in rule.SHEEP_CELL)
    port = placed.world_ports()["shears"]
    beside = cell(rule.OVER_RING[2])
    said = (f"lead one sheep in from above into the glass cell at "
            f"{low}..{high}, onto the grass at {cell(rule.TURF)}, and take "
            f"the lead off: each time it eats that grass the dispenser at "
            f"{cell(rule.DISPENSER)} shears it; keep one sheep a station; "
            f"the dispenser is laid holding {rule.shears} pair of shears, "
            f"238 fleeces a pair: put more in by hand from {beside}, on its "
            f"{port.face} "
            f"side, up to nine pairs; a dyed sheep gives wool of its color; "
            f"the cart at {cell(rule.BIN)}, under the grass, is the "
            f"machine's: leave it on its rail; open the chest at "
            f"{cell(rule.CHEST)} standing on {cell(rule.CHEST_STAND)}")
    second = (f"a second session over this station names --y {floor}, one "
              f"under the low corner of the box the first line printed, and "
              f"another --name -- {name}-again, say -- since under {name} it "
              f"finds its own saved build as drift and is refused")
    return ("; ".join([said] + crossings(result) + [second]) + ". "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, shears: int = SHEARS,
        write: bool = False, name: str = "shear-station",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a shear station holding ``shears`` pairs, its
    local ``(0, 0, 0)`` in the column ``(x, z)``: ``lamp_switch.lay`` with
    :func:`made`'s ``ShearStation(shears=shears)``, made once the world and
    the name are checked and handed to ``lay`` as :class:`Laid`, whose turn
    refuses a session with no ``y`` over a station laid before; the label
    ``"shear station"``, the chest's stand as the doorstep, its first line
    ending with :data:`EMPTY`, and, right after its result is described,
    :func:`use`'s line of the placed station and the writer's result,
    every other argument handed on. What it says, returns and raises is
    ``lay``'s: ``{"result", "report", "problems", "saved", "diff"}``, or a
    ``Refused`` -- the writer's, or the session's own -- or the rule's own
    refusal of ``shears``, with nothing written."""
    laid = []

    def rule() -> Laid:
        laid.append(Laid(made(shears), world, y_given=y is not None,
                         dimension=dimension))
        return laid[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the station stands; it ends
        # saying the station is laid empty and the lead comes off.
        if not said:
            line = f"{line}; {EMPTY}"
        said.append(line)
        out(line)

    return lay(world, rule, x, z, label=LABEL,
               doorstep=ShearStation.CHEST_STAND, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then_result=lambda placed, result: use(
                   placed, laid[-1].rule, result, name=name))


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
                             "second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the station faces; south by "
                             "default, its dispenser then north of the sheep")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the chest on the other side")
    parser.add_argument("--shears", type=int, default=SHEARS,
                        help="pairs of shears the dispenser is laid holding; "
                             f"{SHEARS}, the count the game ran, by default "
                             "and the only one written: put more in by hand")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, shears=args.shears, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
