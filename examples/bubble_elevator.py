"""Lay a bubble elevator -- two glass shafts of bubble columns side by side,
one over soul sand that carries a body up, one over a magma block that
takes it down again -- the guarded way.

    python examples/bubble_elevator.py <world> --at X Z            # a dry run
    python examples/bubble_elevator.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> bubble-elevator

``--at X Z`` is the column of the up shaft, and ``--y`` the floor course
its soul sand is laid in, by default the ground there: the soul sand, the
magma block and the glass thresholds are written in the floor course, so
the box's low corner is ``--y`` itself. Once the elevator stands, the column
reader at ``--at`` stands on its glass ceiling, so a second session over an
elevator laid before names ``--y``: the low corner of the box the first
session's first line printed -- and another ``--name``, since a second
session under the first one's name finds its own saved build as drift and
is refused. ``--facing`` and ``--mirrored`` turn the elevator as a
``Frame`` does: designed facing south, both foot openings face south, the
down shaft stands two cells east of the up shaft, and the landing runs
south from the top openings. ``--rise`` is how far the upper floor stands
over the lower, 3 to 32, 3 by default: the game ran 3, 4 and 5, and 6 to
32 are written at ``tiled``, their proof saying so. A rise outside 3 to 32
is refused in the rule's own words. The elevator has no casing: the soul
sand, the magma block, the glass, the ladders and the water are the
mechanism's.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the elevator and four
blocks round it, a protected ring three to four blocks out, the machine
written by ``Builder.machine`` -- every check it makes before the first
block moves, the water's among them -- the aftercare, the checks, and
only then the save. The elevator has no hand port, so the writer walks to
nothing; the session walks the elevator's own passage itself
(``BubbleElevator.passage``) over a fresh read of the world with the plan
laid over it, before anything is saved: from the floor block before the
up shaft's foot opening, in the rule's own columns, the landing must be
reached and every cell reached must come home, or the elevator is refused
in the walk's words and nothing is saved. A session with no ``--y`` whose
ground at ``--at`` is glass -- an elevator laid before, its ceiling the
ground there -- is refused in the session's own words before anything is
opened, naming ``--y``, since the writer's refusal of the cell its soul
sand would stand in offers to write over the first one's ceiling. A dry
run keeps even its snapshot out of the world, and a
write that saves nothing takes back the snapshot it took. ``--name`` is
the worksite's directory under the world's ``worksites`` and the
machine's name, ``bubble-elevator`` by default, refused where it would not
be one plain name on every system.

Right after its result the session says, by their world cells, where the
two foot openings are, the landing and the way home -- in at the up
shaft's foot, out onto the landing, along it to the down shaft's top
opening and down onto the magma block -- to hold sneak on the way down,
since the magma burns what stands on it; that the landing has no rail and
its edge is a drop of ``rise`` blocks; each chunk border the writer names;
the ``--y`` a second session names, under another ``--name``; and then the
rule's own words for the rest (``BubbleElevator.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a rise the rule refuses, or a
passage that does not hold, among them -- with the reason on stderr.

The elevator holds no dust and no piston, the blocks whose updates the
game takes in an order the site's position fixes, so a verdict of it
covers every site: the first line names the site's hash class all the
same, and says so.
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

from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.shafts import (  # noqa: E402
    BubbleElevator)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import heading_of  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "bubble elevator"

#: The block of an elevator's ceiling: the ground a session with no ``--y``
#: reads over an elevator laid before.
CEILING = "minecraft:glass"

#: The lines of ``BubbleElevator.describe`` the ``use`` line does not
#: repeat, by how each begins: how it is ridden, the landing's drop and the
#: magma at the foot, which the line says itself with world cells.
_NOT_SAID = ("A bubble elevator of rise", "The landing is the stub",
             "You land on the magma block")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`BubbleElevator.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _span(cells) -> str:
    """World ``cells`` said as the low corner and the high one,
    ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def held(placed, world, rule, *, name: str | None = None,
         dimension: str | None = None) -> None:
    """Refuse the placed elevator where the walk ``rule`` states does not
    hold: :meth:`BubbleElevator.passage` over a fresh read of the world at
    ``world`` with the plan laid over it, so it reads the same before the
    elevator is saved and after. Where it does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)


def on_a_ceiling(world, x: int, z: int, *,
                 dimension: str | None = None) -> None:
    """Refuse a session that names no ``--y`` where the ground at ``(x,
    z)`` -- read as ``lamp_switch.lay`` reads it, ``Builder.ground`` over
    the world as it stands -- is :data:`CEILING`, the block of an
    elevator's ceiling: an elevator laid before stands here, perhaps, and
    a second laid on its ceiling would stand its soul sand in the glass.
    The writer's own refusal of that cell offers ``overwrite=True``, which
    would cut the first elevator's ceiling out, so the session says its
    own: name ``--y``, the low corner of the box the first session's first
    line printed, under a ``--name`` no session over it has used. A
    :class:`~heaton_voxel.craft.errors.Refused`, raised before anything is
    opened, so nothing is written."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    ground = Builder(save, dimension=dimension).ground(x, z)
    block = save.get_block(x, ground, z, dimension=dimension)
    if block is None or block.name != CEILING:
        return
    fault = (f"the ground at --at is {CEILING} at y {ground}: an elevator "
             f"laid before stands here, perhaps, its glass ceiling the "
             f"ground there; name --y, the low corner of the box the first "
             f"session's first line printed, under a --name no session "
             f"over it has used")
    raise Refused(f"{fault}. Nothing was written", faults=[fault])


def use(placed, rule, result, *, name: str = "bubble-elevator") -> str:
    """How the placed elevator is ridden, said right after ``result``, the
    writer's: by their world cells, the foot opening of the up shaft of
    ``rule`` -- the :class:`BubbleElevator` that ``placed`` is a turn of --
    and the floor block before it, the soul sand under it, the top opening
    the bubbles stop a rider in, the landing, the way along it by the
    compass word turned with the elevator to the down shaft's top opening,
    the magma block a rider lands on, holding sneak, and the foot opening
    out; that the landing has no rail and its edge is a drop of ``rise``
    blocks; each chunk border ``result`` names; the ``--y`` a second
    session names, the low corner of the box, since the column reader at
    the up shaft's column stands on the elevator's glass ceiling once it
    stands, and under another ``--name`` than ``name``, the session's,
    which a second session would find as drift; then :func:`described`."""
    cell = placed.world_cell
    rise = rule.rise
    entry, out = cell(rule.UP_ENTRY), cell(rule.DOWN_EXIT)
    before = cell(rule.DOORSTEP)
    soul, magma = cell((0, -1, 0)), cell((2, -1, 0))
    top, down = cell((0, rise, 1)), cell((2, rise, 1))
    landing = _span([cell((across, rise - 1, out_))
                     for across in range(3) for out_ in (2, 3)])
    along = heading_of(down[0] - top[0], down[2] - top[2])
    floor = placed.box()[0][1]
    said = (f"walk in at the up shaft's foot opening at {entry}, from "
            f"{before} before it, over the soul sand at {soul}: the bubbles "
            f"carry you up {rise} blocks to stop under the glass in its top "
            f"opening at {top}; step out over the sill onto the landing at "
            f"{landing}, which has no rail: its edges -- beside each top "
            f"opening on the side away from the other, and along its front "
            f"-- are a drop of {rise} blocks to the ground the elevator "
            f"stands on; the way home is {along} two cells along the "
            f"landing to the down shaft's top opening at {down}: step in, "
            f"hold sneak on the way down, and the bubbles set you on the "
            f"magma block at {magma}, which burns what stands on it unless "
            f"it sneaks; walk out of the down shaft's foot opening at {out}")
    second = (f"a second session over this elevator names --y {floor}, the "
              f"low corner of the box the first line printed, since once it "
              f"stands the ground here is its glass ceiling, and another "
              f"--name -- {name}-again, say -- since under {name} it finds "
              f"its own saved build as drift and is refused")
    return ("; ".join([said] + crossings(result) + [second]) + ". "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, rise: int = 3,
        write: bool = False, name: str = "bubble-elevator",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a bubble elevator of ``rise``, its up shaft in
    the column ``(x, z)``: ``lamp_switch.lay`` with ``BubbleElevator(rise)``,
    made once the world and the name are checked, the label ``"bubble
    elevator"``, no doorstep -- it has no hand port -- and, right after its
    result is described, :func:`use`'s line of the placed elevator and the
    writer's result, once :func:`held` has walked its passage, every other
    argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a
    ``Refused`` -- the writer's, or :func:`held`'s for a passage that does
    not hold -- or the rule's own refusal of its arguments, a rise outside
    3 to 32 among them, with nothing written."""
    made = []

    def rule() -> BubbleElevator:
        made.append(BubbleElevator(rise))
        if y is None:
            on_a_ceiling(world, x, z, dimension=dimension)
        return made[-1]

    def then(placed, result) -> str:
        held(placed, world, made[-1], name=name, dimension=dimension)
        return use(placed, made[-1], result, name=name)

    return lay(world, rule, x, z, label=LABEL, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out, then_result=then)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the up shaft")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor course the soul sand is laid in; the "
                             "ground there by default, so name it, with "
                             "another --name, on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the foot openings face; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the down shaft on the other "
                             "side of the up shaft")
    parser.add_argument("--rise", type=int, default=3,
                        help="how far the upper floor stands over the lower, "
                             "3 to 32; 3 by default")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, rise=args.rise, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
