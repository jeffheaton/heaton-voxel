"""Lay a memory array -- a row of one-bit cells, each a lamp that stays on
or off until it is changed, toggled by one button a cell or set and reset
by two -- the guarded way.

    python examples/memory_array.py <world> --at X Z            # a dry run
    python examples/memory_array.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> memory-array

``--at X Z`` is the column of cell 0's local ``(0, 0, 0)`` -- a toggle
cell's button block, a latch cell's first repeater -- and ``--y`` the floor
block under it, by default the ground there. ``--cell`` names the kind of
every cell, ``toggle`` by default or ``latch``, and ``--count`` how many,
3 by default: the game has run toggle rows of 1 (the T flip-flop's own
layout), 2 and 3 and latch rows of 1, 2 and 3, and a longer row of either
is a tiling of those, written at ``tiled``. ``--facing`` and
``--mirrored`` turn the row as a ``Frame`` does: designed facing south,
the cells run east, five blocks apart for a toggle row and seven for a
latch row; a toggle cell's button hangs on the north face of its block and
is pressed from the north, and a latch cell's two buttons hang on the
south faces of their blocks and are pressed from the south. ``--casing``
names the block the buttons hang on and the diodes stand on,
``minecraft:stone`` by default, which must carry a signal. A player comes
to the row from the doorstep, the floor block one beyond cell 0's stand
for a toggle row and one beyond its set button's for a latch row.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the row and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. The writer
does not judge a net that starts at a button, so the row is written only
where the game has run its layout or a tiling of it, at ``run`` or
``tiled``: this example offers no other proof, and in another casing it is
the writer's refusal. A dry run keeps even its snapshot out of the world,
and a write that saves nothing takes back the snapshot it took. ``--name``
is the worksite's directory under the world's ``worksites`` and the
machine's name, ``memory-array`` by default, refused where it would not be
one plain name on every system.

Right after its result the session says where each cell's buttons are and
the floor blocks they are pressed from, where its lamp is, and then the
rule's own words: what a press does, and what the row is honest about. For
a latch row it says first not to press a cell's set and reset buttons
together, which leaves its lamp lit on a pulse going round its ring, and
that one more press of reset clears it.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the row cannot be made of,
or one the game has not run, among them -- with the reason on stderr.

The row holds no dust and no piston, so a verdict of it covers every site,
and the first line says so.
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

from heaton_voxel.craft.build.machines.memory import (  # noqa: E402
    MemoryArray)
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep of each kind of row, local (across, up, out), designed
#: facing south: the floor block one beyond cell 0's stand -- north of a
#: toggle cell's button, south of a latch cell's set button.
DOORSTEPS = {"toggle": (0, -1, -3), "latch": (-1, -1, 3)}

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "memory array"

#: The sample's casing.
STONE = "minecraft:stone"

#: How many cells a row has unless told.
COUNT = 3


def use(placed, rule) -> str:
    """How the placed row is used, said right after its result: each
    cell's buttons by their world cells and the floor blocks they are
    pressed from, and its lamp; for a latch row, not to press a cell's set
    and reset together and how to clear one that was; then the rule's own
    words. ``rule`` is the :class:`MemoryArray` that ``placed`` is a turn
    of."""
    ports = placed.world_ports()
    lamps = [placed.world_cell(lamp) for lamp in rule.lamps]
    cells = []
    for k, lamp in enumerate(lamps):
        names = ([f"toggle_{k}"] if rule.cell == "toggle"
                 else [f"set_{k}", f"reset_{k}"])
        buttons = ", ".join(
            f"{name.split('_')[0]} at {ports[name].cell}, standing on "
            f"{ports[name].stand}" for name in names)
        cells.append(f"cell {k}: {buttons}, lamp at {lamp}")
    said = "the buttons -- " + "; ".join(cells) + " --"
    if rule.cell == "latch":
        said += (" set and reset a cell's lamp; do not press a cell's set "
                 "and reset buttons together, which leaves its lamp lit on "
                 "a pulse going round its ring for good; one more press of "
                 "its reset button clears it.")
    else:
        said += " each toggle its own cell's lamp."
    words = " ".join(rule.describe().splitlines())
    return f"{said} {words}"


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, cell: str = "toggle",
        count: int = COUNT, casing: str = STONE, write: bool = False,
        name: str = "memory-array", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a memory array of ``count`` ``cell`` cells on
    ``casing``, cell 0's local ``(0, 0, 0)`` in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``MemoryArray(count, casing, cell=cell)``,
    made once the world and the name are checked, the label ``"memory
    array"``, the kind's doorstep (:data:`DOORSTEPS`) and, right after its
    result is described, :func:`use`'s line, every other argument handed
    on. What it says, returns and raises is ``lay``'s: ``{"result",
    "report", "problems", "saved", "diff"}``, or a refusal with nothing
    saved -- a ``cell`` that is neither kind among them, in the rule's
    words, and a ``count`` under 1."""
    made = []

    def rule() -> MemoryArray:
        made.append(MemoryArray(count, casing, cell=cell))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL,
               doorstep=DOORSTEPS.get(cell), y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of cell 0's local (0, 0, 0)")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--cell", default="toggle",
                        choices=MemoryArray.KINDS,
                        help="the kind of every cell; toggle by default")
    parser.add_argument("--count", type=int, default=COUNT,
                        help=f"how many cells; {COUNT} by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the way it is turned; south by default, the "
                             "cells running east")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the cells running the other "
                             "way")
    parser.add_argument("--casing", default=STONE,
                        help="the block the buttons hang on and the diodes "
                             "stand on, which must conduct")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, cell=args.cell, count=args.count,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
