"""Lay a tree farm -- a birch on one spot whose own trunk, once grown,
switches the bank of pistons beside it, which pushes the whole trunk into a
rack and goes home -- the guarded way.

    python examples/tree_farm.py <world> --at X Z            # a dry run
    python examples/tree_farm.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> tree-farm

``--at X Z`` is the sapling's column, and ``--y`` the floor block the farm's
coarse dirt takes the place of, by default the ground there: the farm's
floor course is written into the floor, so the box's low corner is ``--y``
itself. ``--facing`` and ``--mirrored`` turn the farm as a ``Frame`` does:
designed facing south, the rack runs west of the sapling, the bank stands
east of it, and a player plants from the corner north-west of it. There is
no ``--casing``: the game ran the farm on stone, and the static checks judge
neither what starts a piston nor a block of redstone, so the writer would
write any other by no proof.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the farm and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
the walk from the ground outside the farm to the planter's stand and back
among them -- the aftercare, the checks, and only then the save. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name, ``tree-farm`` by
default, refused where it would not be one plain name on every system.

A second session over a farm laid before plants a sapling where the spot is
empty and leaves everything that has grown as it stands: a tree standing,
its leaves, and the logs in the rack, or what is left of them. It wants
another ``--name``, since under the first one's it finds its own saved build
as drift and is refused, and nothing lying loose in the farm: the writer
lays no machine over an item, and a broken leaf drops a sapling now and
then, so pick those up first or wait five minutes for them to vanish.

It names ``--y`` too, the low corner of the box the first session's first
line printed. With the spot bare, or a sapling in it, the ground at
``--at`` is the farm's coarse dirt still; but with a tree standing it is the
top of the trunk, and a session with no ``--y`` is refused in its own words
before anything is opened, naming the floor under the trunk's lowest log.

Right after its result the session says, by their world cells, where the
sapling is and where to plant from, the rack a trunk is taken out of, how a
full rack is started again, to keep flowers away and to pick up loose
saplings, and the ``--y`` a second session names; and then the rule's own
words for the rest (``TreeFarm.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed, with the reason on stderr.

The farm holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so its verdicts cover the 256 hash classes and
the 16 seamed residues the game ran it at: a site whose footprint crosses a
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

from heaton_voxel.craft.blockinfo import is_air  # noqa: E402
from heaton_voxel.craft.build.machines.parts import SAPLINGS  # noqa: E402
from heaton_voxel.craft.build.machines.timber import TreeFarm  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "tree farm"

#: The tree the farm grows.
BIRCH = SAPLINGS["birch"]

#: The doorstep: the floor block one north of the farm's box, designed
#: facing south, in line with the planter's stand.
DOORSTEP = (-1, -1, -3)

#: The lines of ``TreeFarm.describe`` the ``use`` line does not repeat, by
#: how each begins: what the bank does, which that line says of the unturned
#: farm, planting, harvesting, the restart, the flowers and the second
#: session, which the line says itself with world cells.
_NOT_SAID = ("A birch farm:", "To plant,", "To harvest,", "With the rack full",
             "Keep flowers", "Before a second session")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`TreeFarm.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _span(cells) -> str:
    """World ``cells`` said as the low corner and the high one,
    ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def standing_trunk(save, x: int, top: int, z: int, *,
                   dimension: str | None = None):
    """``(lowest, floor)`` where a birch log stands at ``(x, top, z)`` in
    ``save``: the y of the lowest log under it with no gap between, and of
    the floor under that one -- the first block below it that is neither
    air nor a birch sapling, so a trunk whose lowest log was broken to
    start a full rack again still names its farm's floor. None where no
    birch log stands there."""
    def at(y):
        return save.get_block(x, y, z, dimension=dimension)

    def is_log(state) -> bool:
        return state is not None and state.name == BIRCH.log

    if not is_log(at(top)):
        return None
    lowest = top
    while is_log(at(lowest - 1)):
        lowest -= 1
    floor = lowest - 1
    while (state := at(floor)) is not None and (
            is_air(state.name) or state.name == BIRCH.sapling):
        floor -= 1
    return lowest, floor


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`TreeFarm` whose
    ``turned`` it hands on, once -- where no ``--y`` was given (``y_given``
    false) -- :func:`standing_trunk` has found no birch standing at the
    turn's column, and its ``casing``."""

    def __init__(self, rule: TreeFarm, world, *, y_given: bool,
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
            x, top, z = frame.origin
            found = standing_trunk(_load(self._world), x, top, z,
                                   dimension=self._dimension)
            if found is not None:
                lowest, floor = found
                fault = (f"a birch stands at --at, its lowest log at "
                         f"{(x, lowest, z)}, so the ground there is the top "
                         f"of its trunk, y {top}, and no floor; if it grew "
                         f"in a tree farm laid before, name --y {floor}, the "
                         f"floor under that log, under a --name no session "
                         f"over it has used, and if it is no farm's, fell it "
                         f"first")
                raise Refused(f"{fault}. Nothing was written",
                              faults=[fault])
        return self.rule.turned(frame)


def use(placed, rule, *, name: str = "tree-farm") -> str:
    """How the placed farm is worked, said right after the writer's result:
    by their world cells, the sapling of ``rule`` -- the :class:`TreeFarm`
    that ``placed`` is a turn of -- and the floor block it is planted from,
    the rack the trunks are taken out of, and the lowest log's cell, broken
    and set back to start a full rack again; the flowers to keep away and
    the loose saplings to pick up; the ``--y`` a second session names, the
    low corner of the box, under another ``--name`` than ``name``, the
    session's, which a second session would find as drift; then
    :func:`described`."""
    cell = placed.world_cell
    spot = cell(rule.SAPLING)
    rack = _span([cell(one) for column in rule.RACK for one in column])
    floor = placed.box()[0][1]
    return (
        f"use bone meal on the birch sapling at {spot}, or leave it about a "
        f"quarter of an hour at the game's own random tick speed of 3, three "
        f"times that at 1, and the grown trunk switches the bank beside it, "
        f"which pushes the whole trunk one block into the rack, in under "
        f"a second, and goes home; plant the next at {spot}, on the coarse "
        f"dirt, standing on {cell(rule.STAND)}, under the leaves; harvest "
        f"the logs "
        f"from the rack, {rack}, by its open sides: it holds three trunks, "
        f"and with it full the fourth tree stands, though the top logs of one "
        f"taller than those stored still go in; to start it again take "
        f"every log out of the rack, then break the standing trunk's lowest "
        f"log, at {spot}, and set a birch log back there; keep flowers at "
        f"least three blocks from the sapling, since one nearer can give the "
        f"tree a bee nest, which no piston moves; a second session over this "
        f"farm names --y {floor}, the low corner of the box the first line "
        f"printed, since with a tree standing the ground here is the top of "
        f"its trunk, and another --name -- {name}-again, say -- since under "
        f"{name} it finds its own saved build as drift and is refused; pick "
        f"up any loose sapling or log lying in the farm before it, or wait "
        f"five minutes for them to vanish. " + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, write: bool = False,
        name: str = "tree-farm", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a tree farm, its sapling in the column ``(x,
    z)``: ``lamp_switch.lay`` with ``TreeFarm()``, handed to it as a
    :class:`Laid`, whose turn refuses a session with no ``y`` where a birch
    stands; the label ``"tree farm"``, :data:`DOORSTEP`, and, right after
    its result is described, :func:`use`'s line of the placed farm, every
    other argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a ``Refused``
    -- the writer's, or the session's own -- with nothing written."""
    farm = TreeFarm()
    return lay(world,
               lambda: Laid(farm, world, y_given=y is not None,
                            dimension=dimension),
               x, z, label=LABEL, doorstep=DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, farm, name=name))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"), help="the sapling's column")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the sapling, which its "
                             "coarse dirt takes the place of; the ground "
                             "there by default, so name it, with another "
                             "--name, on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the farm faces; south by default, "
                             "the rack then west of the sapling")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the rack on the other side")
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
