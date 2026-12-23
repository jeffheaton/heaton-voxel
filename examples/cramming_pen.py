"""Lay a cramming pen -- a cell one wide and two high of glass, open above,
over a hopper into a chest, where cows are kept and the game culls the
25th -- the guarded way.

    python examples/cramming_pen.py <world> --at X Z            # a dry run
    python examples/cramming_pen.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> cramming-pen

``--at X Z`` is the column of the pen's cell and its hopper, and ``--y`` the
floor block under the hopper, by default the ground there: nothing is
written in the floor course, so the box's low corner is one over ``--y``.
``--facing`` and ``--mirrored`` turn the pen as a ``Frame`` does: designed
facing south, the chest stands east of the hopper, opened from the floor
south of it. The pen takes nothing else: every block is the mechanism's,
and how many cows it keeps is the world's game rule
``max_entity_cramming``, 24 by default, which the writer reads -- at 0 the
pen is refused, since nothing is ever culled.

**It is laid empty.** No cow is written: the owner lets cows down into the
cell from above, by lead or by breeding, and the first line the session
says ends saying so. Cows found standing in the pen when it is laid again
are the owner's: the writer leaves them as they stand and counts them.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the pen and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the hopper's route to the chest and the walk from the chest's stand
among them -- the aftercare, the checks, and only then the save. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name, ``cramming-pen`` by
default, refused where it would not be one plain name on every system.

Once the pen stands the ground at ``--at`` is its hopper, so a second
session over a pen laid before names ``--y``: one under the low corner of
the box the first session's first line printed -- and another ``--name``,
since a second session under the first one's name finds its own saved build
as drift and is refused. A session with no ``--y`` that finds a pen laid
before standing at ``--at`` -- its hopper, its chest and the four glass
walls of its cell's lower course where a pen in the session's frame on a
floor at or under the ground there would have them -- is refused in the
session's own words before anything is opened, naming that floor as the
``--y``: the writer's own refusal of the cells such a plan would stand in
offers to write over the first pen's glass.

Right after its result the session says, by their world cells, where the
cows come in, the cell over the pen to keep open, and the chest and the
floor it is opened from; the ``--y`` a second session names, under
another ``--name``; and then the rule's own words for the rest
(``CrammingPen.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed, with the reason on stderr.

The pen holds no dust and no piston, the blocks whose updates the game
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

from heaton_voxel.craft.build.machines.pens import CrammingPen  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "cramming pen"

#: What the first line ends with: the pen is laid empty, and how the cows
#: come in.
EMPTY = ("it is laid empty, no cow written: let cows down into its glass cell "
         "from above, by lead or by breeding, and past the world's "
         "max_entity_cramming, 24 by default, the game culls one")

#: The cells of a pen laid before that a session with no ``--y`` looks
#: for, local: the hopper, the chest and the four glass walls of the
#: cell's lower course, each by its block alone, since play moves the
#: hopper's state.
MARKERS = (CrammingPen.HOPPER, CrammingPen.CHEST, (-1, 1, 0), (1, 1, 0),
           (0, 1, -1), (0, 1, 1))

#: The lines of ``CrammingPen.describe`` the ``use`` line does not repeat,
#: by how each begins: how the cows come in, the cell over the pen, and the
#: chest, which the line says itself with world cells.
_NOT_SAID = ("Bring cows in from above", "Keep the cell over the pen open",
             "Open the chest from the floor")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`CrammingPen.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def laid_before(save, rule, frame, *, dimension: str | None = None):
    """Where a pen laid before stands at ``frame``'s column: the first
    floor, from ``frame``'s own down to one under the pen's top, on which
    ``rule`` turned as ``frame`` turns it has every cell of
    :data:`MARKERS` holding its block in ``save``. ``(floor, cells)``, the
    world cells found; None where none is."""
    x, top, z = frame.origin
    for floor in range(top, top - CrammingPen.HIGH[1] - 2, -1):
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
    """The rule as ``lamp_switch.lay`` lays it: a :class:`CrammingPen`
    whose ``turned`` it hands on, once -- where no ``--y`` was given
    (``y_given`` false) -- :func:`laid_before` has found no pen laid before
    at the turn's column, and its ``casing``, None."""

    def __init__(self, rule: CrammingPen, world, *, y_given: bool,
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
                floor, (hopper, chest, *_) = found
                fault = (f"a cramming pen laid before stands at --at, its "
                         f"hopper at {hopper} and its chest at {chest} under "
                         f"its glass cell, on the floor at y {floor}; name "
                         f"--y {floor}, the floor it stands on, under a "
                         f"--name no session over it has used")
                raise Refused(f"{fault}. Nothing was written",
                              faults=[fault])
        return self.rule.turned(frame)


def use(placed, rule, result, *, name: str = "cramming-pen") -> str:
    """How the placed pen is kept, said right after ``result``, the
    writer's: by their world cells, the cell of ``rule`` -- the
    :class:`CrammingPen` that ``placed`` is a turn of -- the cows come in
    by and the hopper under it, the cell over it to keep open, the chest
    and the floor block it is opened from; each chunk border ``result``
    names; the ``--y`` a second session names, one under the low corner of
    the box, under another ``--name`` than ``name``, the session's, which a
    second session would find as drift; then :func:`described`."""
    cell = placed.world_cell
    floor = cell((0, -1, 0))[1]
    low, high = (cell(one) for one in rule.CELL)
    said = (f"let cows down from above through {cell(rule.OVER)} into the "
            f"glass cell at {low}..{high}, over the hopper at "
            f"{cell(rule.HOPPER)}, and breed them there by hand with wheat "
            f"from above; keep {cell(rule.OVER)} open, the way in, which "
            f"the writer refuses a block in; open the chest at "
            f"{cell(rule.CHEST)} standing on {cell(rule.CHEST_STAND)}")
    second = (f"a second session over this pen names --y {floor}, one under "
              f"the low corner of the box the first line printed, since once "
              f"it stands the ground here is its hopper, and another --name "
              f"-- {name}-again, say -- since under {name} it finds its own "
              f"saved build as drift and is refused")
    return ("; ".join([said] + crossings(result) + [second]) + ". "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, write: bool = False,
        name: str = "cramming-pen", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a cramming pen, its cell and its hopper in the
    column ``(x, z)``: ``lamp_switch.lay`` with ``CrammingPen()``, made
    once the world and the name are checked and handed to ``lay`` as
    :class:`Laid`, whose turn refuses a session with no ``y`` over a pen
    laid before; the label ``"cramming pen"``, the chest's stand as the
    doorstep, its first line ending with :data:`EMPTY`, and, right after
    its result is described, :func:`use`'s line of the placed pen and the
    writer's result, every other argument handed on. What it says, returns
    and raises is ``lay``'s: ``{"result", "report", "problems", "saved",
    "diff"}``, or a ``Refused`` -- the writer's, or the session's own --
    with nothing written."""
    made = []

    def rule() -> Laid:
        made.append(Laid(CrammingPen(), world, y_given=y is not None,
                         dimension=dimension))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the pen stands; it ends saying
        # the pen is laid empty.
        if not said:
            line = f"{line}; {EMPTY}"
        said.append(line)
        out(line)

    return lay(world, rule, x, z, label=LABEL,
               doorstep=CrammingPen.CHEST_STAND, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then_result=lambda placed, result: use(
                   placed, made[-1].rule, result, name=name))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the pen's cell and its hopper")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the hopper; the ground "
                             "there by default, so name it, with another "
                             "--name, on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the pen faces; south by default, "
                             "its chest then east of the hopper")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the chest on the other side")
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
