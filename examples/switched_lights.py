"""Lay switched lights -- a row of ceiling lamps a lever on a wall lights,
with no dust in the room -- the guarded way.

    python examples/switched_lights.py <world> --at X Z            # a dry run
    python examples/switched_lights.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> switched-lights

``--at X Z`` is the column of the wall the lever hangs on, and ``--y`` the
floor block under the wall's foot, by default the ground there.
``--facing`` and ``--mirrored`` turn the lights as a ``Frame`` does:
designed facing south, the wall stands four blocks high with the lever on
its south side, the row of lamps runs south from it set in the ceiling,
three blocks of room under them and their dust lying on top of it, and the
two torches that carry the lever's signal up stand on the wall's north
side.
``--lamps`` is how many lamps the row holds, 4 by default, the size the
game has run; 1 to 14 are built, any other is refused in the rule's words,
and a size the game has not run is refused by the default proof.
``--casing`` names the block of the wall and the other casing cells,
``minecraft:stone`` by default; it must carry a signal. A player pulls the
lever from the floor block two south of the wall, under the row, and
comes to it from the block one further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the lights and four blocks
round them, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name,
``switched-lights`` by default, refused where it would not be one plain
name on every system.

Right after its result the session says where the lever and the lamps are
and what to expect in game ticks, from the game's arithmetic the rule's
docstring gives: the lamps light 4 ticks after the pull, two torches of 2
each, and go dark 8 ticks after the push back, the torches' 4 and a
lamp's own hold of 4. Then what it keeps -- no items -- and what it is
honest about: no dust is in sight from under the lamps, since it lies on
top of the ceiling; it is the ceiling setting alone; and it holds no
observer, though the catalog's row names one, since an observer gives a
pulse and never a level.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing that carries no signal, or
a row the rule does not build, among them -- with the reason on stderr.

The lights hold dust, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover.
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

from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    SwitchedLights)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "switched lights"

#: The doorstep: the floor block one beyond the lever's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (0, -1, 3)

#: Game ticks from the pull to the lamps lit: the two torches' 2 each
#: (``RedstoneTorchBlock``, javap 26.3), as ``SwitchedLights`` says.
LIT_AFTER = 4

#: Game ticks from the push back to the lamps dark: the torches' 4 and a
#: lamp's own hold of 4 (``RedstoneLampBlock``, javap 26.3).
DARK_AFTER = 8


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, rule, result) -> str:
    """How the placed lights are used, said right after ``result``, the
    writer's: where the lever, its stand, the lamps of ``rule`` -- the
    :class:`SwitchedLights` that ``placed`` is a turn of -- and their dust
    are, what to expect in game ticks, that they keep no items, and what
    they are honest about, each chunk border ``result`` names among it."""
    lever = placed.world_cell(SwitchedLights.LEVER)
    stand = placed.world_cell(SwitchedLights.STAND)
    lamps = _span([placed.world_cell(cell) for cell in rule.lamp_cells])
    dust = _span([placed.world_cell((0, 4, k))
                  for k in range(rule.lamps + 1)])
    many = "the lamp" if rule.lamps == 1 else f"the {rule.lamps} lamps"
    said = (f"pull the lever at {lever}, standing on {stand}, and {many} in "
            f"the ceiling at {lamps} light {LIT_AFTER} game ticks later; push "
            f"it back and they go dark {DARK_AFTER} ticks later; it keeps no "
            f"items; no dust is in sight from under them -- it lies on top "
            f"of the ceiling at {dust}; it is the ceiling setting alone, and "
            f"holds no observer, whose output is a pulse and never a level")
    return "; ".join([said] + crossings(result))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", lamps: int = 4,
        write: bool = False, name: str = "switched-lights",
        dimension: str | None = None, out=print) -> dict:
    """One session laying switched lights of ``lamps`` lamps on
    ``casing``, the wall in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``SwitchedLights(lamps, casing=casing)``, made once the world and the
    name are checked, the label ``"switched lights"``, the player's
    :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> SwitchedLights:
        made.append(SwitchedLights(lamps, casing=casing))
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
                        help="the column of the wall the lever hangs on")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the wall's foot; the "
                             "ground there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the lights face; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand")
    parser.add_argument("--lamps", type=int, default=4,
                        help="how many lamps the row holds, 1 to 14; 4 by "
                             "default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the wall and the other casing "
                             "cells")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, lamps=args.lamps,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
