"""Say whether the redstone in a box of a world sits at rest, reading only.

    python examples/redstone_rest.py <world> --box X0 Y0 Z0 X1 Y1 Z1
    python examples/redstone_rest.py <world> --box ... --dimension minecraft:the_nether

Every cell of the box is read as the game would load it and handed to
``craft.redstone.rest_state``. Dust, repeaters, redstone torches, lamps,
levers, comparators, hoppers, dispensers, droppers, pistons, trapdoors,
note blocks, powered rails and rails are judged by the game's own rules for
one round of block updates -- would the dust take another power or another
shape, a torch go dark, a lamp light, a repeater or a hopper lock or unlock,
a comparator turn on or set another output from what it reads of a
container, a dispenser or a dropper fire, a piston extend or retract, a
trapdoor open or shut, a note block take another instrument or set its
``powered``, a powered or an activator rail take or lose its ``powered``
from a signal or from its chain of up to eight rails of its own block in
line, a rail be removed where its footing goes, anything break -- with no
stimulus, which is what "at rest" means for a machine written into a
world. A trapdoor rests whenever its ``powered`` is what reaches it, so a
wooden one a hand opened rests open; a waterlogged one, and the copper ones
that are not waxed, are named as not judged. A note block rests whenever
its ``powered`` is what reaches it and its ``instrument`` is the one the
blocks above and below give it, whatever pitch it is tuned to; the note it
sounds is not followed. A waterlogged rail of either kind, and a detector
rail, are named as not judged, and so is a plain rail with three rails
beside it and a signal source within two blocks of it, which may turn by
the rail's own rule. A dry single
chest, a barrel, and a furnace, a smoker or a blast furnace standing unlit,
with no burn or cook time left and its input or its fuel slot empty, are
judged too: no update changes one, but for the shape update that pairs a
single chest with a half of its own block, facing its way, that points back
at it, which the report names. So are a piston's arm, which breaks without
its own extended piston behind it, and a moving piston, a travel in
progress, which is never at rest; a piston extended with no arm before it
is named as a fault, and a powered piston held back by what stands before
it is named as jammed: at rest by the game, it extends at its next update
once what holds it has gone. What a piston's travel would move is not
followed. An observer is judged too, at rest whatever stands round it but
for one stored powered, which nothing clears once written into a chunk
(only the game's own placing of it over another block does) and the report
names as a fault; what it would do once the cell it watches changes is a
pulse, which is not followed. A daylight detector is read and named as not judged: no
update changes it, and its power is the sky's and the clock's, which the
report takes as the world's. A TNT is judged by a rule of its own: at rest
where no neighbor signal reaches it, and named as primed where one does,
since its next update takes the block away for a primed TNT, which is not
followed (nor is the world's ``tnt_explodes``, which decides whether it
primes at all), and a signal is all it reads: fire beside it, an
explosion or a burning projectile primes one too, and a TNT beside fire or
lava reads at rest. Every other
signal source, reader or block a comparator reads (a button, a trapped
chest, a double chest, a lit furnace, a shulker box) is named as not
judged, with why, and so is every cell that could not be read. Where the box
holds hoppers the report says the one thing rest excepts: a hopper's block
entity moves items on its own, and what it moves is not judged. The report
ends by saying what it is: a reading of the blocks as they stand, which
nothing here has run in the game.

It writes nothing. A world the game has open can change under the read, so
close it first if the answer matters. Every cell of the box is read, so a
box of a million cells takes a while.

Exit codes: 0, the report printed; 1, the world could not be read; 3, the
world runs the experimental redstone (level.dat enables
``redstone_experiments``), whose dust settles by rules the model does not
follow.
"""

from __future__ import annotations

import argparse
import os
import sys

# Make the modules importable when run from anywhere.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.redstone import rest_state  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402


def box_cells(corner1, corner2) -> list:
    """Every cell of the box two corners span, in ``(y, z, x)`` order."""
    low = tuple(min(a, b) for a, b in zip(corner1, corner2))
    high = tuple(max(a, b) for a, b in zip(corner1, corner2))
    return [(x, y, z)
            for y in range(low[1], high[1] + 1)
            for z in range(low[2], high[2] + 1)
            for x in range(low[0], high[0] + 1)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("world", help="path to the save directory (holds level.dat)")
    parser.add_argument("--box", nargs=6, type=int, required=True,
                        metavar=("X0", "Y0", "Z0", "X1", "Y1", "Z1"),
                        help="two opposite corners of the box to read")
    parser.add_argument("--dimension", default=None,
                        help="the dimension to read, as its id (default: the "
                             "overworld)")
    args = parser.parse_args(argv)

    corner1, corner2 = tuple(args.box[:3]), tuple(args.box[3:])
    cells = box_cells(corner1, corner2)
    try:
        save = MinecraftSave.load(os.path.expanduser(args.world))
        view = PlanView.over(save, dimension=args.dimension)
        report = rest_state(view, cells)
    except Refused as refused:
        print(f"refused: {refused}", file=sys.stderr)
        return 3
    except (NBTError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    low = tuple(min(a, b) for a, b in zip(corner1, corner2))
    high = tuple(max(a, b) for a, b in zip(corner1, corner2))
    print(f"{view.dimension}, the box {low} to {high}:")
    print(report.text())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
