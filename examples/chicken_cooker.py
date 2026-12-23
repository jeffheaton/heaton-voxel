"""Lay a chicken cooker -- hens over a hopper, a dispenser under it throwing
their eggs down into a run of water, and lava over a slab that cooks what
the eggs hatch once it has grown, a hopper cart under the slab gathering
the meat into a chest -- the guarded way.

    python examples/chicken_cooker.py <world> --at X Z            # a dry run
    python examples/chicken_cooker.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> chicken-cooker

``--at X Z`` is the column of the cooker's local ``(0, 0, 0)``, under its
first repeater, and ``--y`` the floor block under it, by default the ground
there: nothing is written in the floor course, so the box's low corner is
one over ``--y``. ``--facing`` and ``--mirrored`` turn the cooker as a
``Frame`` does: designed facing south, the clock stands at the north, the
lava south of the dispenser, and the chest east of the hopper under the
slab, opened from the floor south of it. There is no ``--casing``: the game
ran the cooker on stone, and a cooker in another casing is a layout it has
not run, which the static checks do not judge (its clock reads a
container), so the writer would write it at no proof.

**It is laid empty.** No hen is written: the owner brings the hens, by lead,
from above into the glass cell over the top hopper, or drops eggs in
there, which the dispenser throws as it throws a laid one -- and the first
line the session says ends saying so,
and that **the lava is real**: it is boxed in glass, and breaking a wall
of its box lets it out. Hens, chicks or chickens found standing in the
cooker's pens -- the hen cell and its hopper, the two water cells and the
slab -- when it is laid again are the owner's: the writer leaves them as
they stand and counts them.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the cooker and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the lava's box, the water's capture and the walk from the chest's
stand among them -- the aftercare, the checks, and only then the save. A
dry run keeps even its snapshot out of the world, and a write that saves
nothing takes back the snapshot it took. ``--name`` is the worksite's
directory under the world's ``worksites`` and the machine's name,
``chicken-cooker`` by default, refused where it would not be one plain
name on every system.

Once the cooker stands the ground at ``--at`` is its own casing, three
blocks over its floor, so a second session over a cooker laid before names
``--y``: one under the low corner of the box the first session's first
line printed -- and another ``--name``, since a second session under the
first one's name finds its own saved build as drift and is refused. A
session with no ``--y`` that finds a cooker laid before standing at
``--at`` -- its dispenser, hen hopper and comparator where a cooker in the
session's frame on a floor at or under the ground there would have them --
is refused in the session's own words before anything is opened, naming
that floor as the ``--y``: the writer's own refusal there names the
first cooker's lava the plan would stand in and says nothing of the floor,
so the session names the ``--y`` itself.

Right after its result the session says, by their world cells, where the
hens come in, the dispenser and the water it throws into, the slab and the
lava over it, the cart, and the chest and the floor it is opened from;
each chunk border the writer names; the ``--y`` a second session names,
under another ``--name``; and then the rule's own words for the rest
(``ChickenCooker.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed, with the reason on stderr.

The cooker holds dust, whose updates the game takes in an order the site's
position fixes, so its verdicts cover the 256 hash classes and the 16
seamed residues the game ran it at, its signal scenarios at every one and
the scenarios its mobs need as declared stages (``run, staged``): a site
whose footprint crosses a hash seam at another residue is refused by the
writer, and the first line names the shifts onto an interior site.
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

from heaton_voxel.craft.build.machines.cooker import (  # noqa: E402
    ChickenCooker)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "chicken cooker"

#: What the first line ends with: the cooker is laid empty, how the hens
#: come in, and that the lava is real.
EMPTY = ("it is laid empty, no hen written: bring hens in from above, into "
         "the glass cell over its top hopper, by lead, or drop eggs in there, "
         "which the dispenser throws as it throws a laid one; the lava is "
         "real, boxed in glass, and breaking a wall of its box lets it out")

#: The cells of a cooker laid before that a session with no ``--y`` looks
#: for, local: the dispenser, the hen hopper and the comparator, each by its
#: block alone, since play moves their states.
MARKERS = (ChickenCooker.DISPENSER, ChickenCooker.HEN_HOPPER,
           ChickenCooker.COMPARATOR)

#: The lines of ``ChickenCooker.describe`` the ``use`` line does not
#: repeat, by how each begins: how the hens come in, the lava, and the
#: chest and the cart, which the line says itself with world cells.
_NOT_SAID = ("Bring hens in from above", "The lava is real",
             "Open the chest from the floor")


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`ChickenCooker.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def laid_before(save, rule, frame, *, dimension: str | None = None):
    """Where a cooker laid before stands at ``frame``'s column: the first
    floor, from ``frame``'s own down to one under the cooker's top, on
    which ``rule`` turned as ``frame`` turns it has every cell of
    :data:`MARKERS` holding its block in ``save``. ``(floor, cells)``, the
    world cells found; None where none is."""
    x, top, z = frame.origin
    for floor in range(top, top - ChickenCooker.HIGH[1] - 2, -1):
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
    """The rule as ``lamp_switch.lay`` lays it: a :class:`ChickenCooker`
    whose ``turned`` it hands on, once -- where no ``--y`` was given
    (``y_given`` false) -- :func:`laid_before` has found no cooker laid
    before at the turn's column, and its ``casing``."""

    def __init__(self, rule: ChickenCooker, world, *, y_given: bool,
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
                floor, (dispenser, hopper, comparator) = found
                fault = (f"a chicken cooker laid before stands at --at, its "
                         f"dispenser at {dispenser}, its hen hopper at "
                         f"{hopper} and its comparator at {comparator}, on "
                         f"the floor at y {floor}; name --y {floor}, the "
                         f"floor it stands on, under a --name no session "
                         f"over it has used")
                raise Refused(f"{fault}. Nothing was written",
                              faults=[fault])
        return self.rule.turned(frame)


def use(placed, rule, result, *, name: str = "chicken-cooker") -> str:
    """How the placed cooker is kept, said right after ``result``, the
    writer's: by their world cells, the hen cell of ``rule`` -- the
    :class:`ChickenCooker` that ``placed`` is a turn of -- and the hopper
    under it, the dispenser and the water it throws into, the slab and
    the lava over it, the cart under the slab, the chest and the floor
    block it is opened from; each chunk border ``result`` names; the
    ``--y`` a second session names, one under the low corner of the box,
    under another ``--name`` than ``name``, the session's, which a second
    session would find as drift; then :func:`described`."""
    cell = placed.world_cell
    floor = cell((0, -1, 0))[1]
    said = (f"bring hens in from above into the glass cell at "
            f"{cell(rule.HEN_CELL)}, over the hopper at "
            f"{cell(rule.HEN_HOPPER)}, by lead, or drop eggs in there, which "
            f"the dispenser throws as it throws a laid one: each egg goes "
            f"into the dispenser at {cell(rule.DISPENSER)}, "
            f"which throws it down into the water at {cell(rule.FLOW)}, and "
            f"what hatches rides onto the slab at {cell(rule.SLAB)}, under "
            f"the lava at {cell(rule.LAVA)}; the lava is real, boxed in "
            f"glass: never break a wall of its box, which lets it out, and "
            f"stand nothing lava lights within three blocks of it; the cart "
            f"at {cell(rule.BIN)}, under the slab, is the machine's: leave "
            f"it on its rail; open the chest at {cell(rule.CHEST)} standing "
            f"on {cell(rule.CHEST_STAND)}")
    second = (f"a second session over this cooker names --y {floor}, one "
              f"under the low corner of the box the first line printed, "
              f"since once it stands the ground here is its own casing, and "
              f"another --name -- {name}-again, say -- since under {name} it "
              f"finds its own saved build as drift and is refused")
    return ("; ".join([said] + crossings(result) + [second]) + ". "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, write: bool = False,
        name: str = "chicken-cooker", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a chicken cooker, its local ``(0, 0, 0)`` in the
    column ``(x, z)``: ``lamp_switch.lay`` with ``ChickenCooker()``, made
    once the world and the name are checked and handed to ``lay`` as
    :class:`Laid`, whose turn refuses a session with no ``y`` over a
    cooker laid before; the label ``"chicken cooker"``, the chest's stand
    as the doorstep, its first line ending with :data:`EMPTY`, and, right
    after its result is described, :func:`use`'s line of the placed cooker
    and the writer's result, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a ``Refused`` -- the writer's, or the session's
    own -- with nothing written."""
    made = []

    def rule() -> Laid:
        made.append(Laid(ChickenCooker(), world, y_given=y is not None,
                         dimension=dimension))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the cooker stands; it ends
        # saying the cooker is laid empty and the lava is real.
        if not said:
            line = f"{line}; {EMPTY}"
        said.append(line)
        out(line)

    return lay(world, rule, x, z, label=LABEL,
               doorstep=ChickenCooker.CHEST_STAND, y=y, facing=facing,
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
                        help="the column of the cooker's local (0, 0, 0), "
                             "under its first repeater")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default, so name it, with another --name, on a "
                             "second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the cooker faces; south by default, "
                             "its clock then at the north")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the clock and the chest on "
                             "the other side")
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
