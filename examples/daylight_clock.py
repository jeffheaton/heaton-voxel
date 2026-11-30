"""Lay a daylight clock -- an inverted daylight detector, a repeater and an
observer blinking a lamp once at dusk and once at dawn -- the guarded way.

    python examples/daylight_clock.py <world> --at X Z            # a dry run
    python examples/daylight_clock.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> daylight-clock

``--at X Z`` is the column of the daylight detector, and ``--y`` the floor
block under it, by default the ground there. ``--facing`` and
``--mirrored`` turn the clock as a ``Frame`` does: designed facing south,
the detector, the repeater reading it, the observer watching the repeater
and the lamp behind the observer stand in a row running east, on a course
of casing. ``--casing`` names the block of that course, ``minecraft:stone``
by default, the one the game has run; any other is refused by the default
proof, and one the rule cannot stand on -- sand, which falls -- in the
rule's words. It has no size. Nothing of it is worked by hand, so there
is no doorstep to walk from: the sky works it.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the clock and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the sky over the detector among them: every cell over it to the
world's top empty, in the overworld -- the aftercare, the checks, and only
then the save. A dry run keeps even its snapshot out of the world, and a
write that saves nothing takes back the snapshot it took. ``--name`` is
the worksite's directory under the world's ``worksites`` and the
machine's name, ``daylight-clock`` by default, refused where it would not
be one plain name on every system.

Right after its result the session says where the lamp, the detector and
the repeater are and what to expect in game ticks, from the rule's own
arithmetic (``DaylightClock.BEAT``, ``REPEATER_AFTER_BEAT``,
``LIT_AFTER_BEAT`` and ``DARK_AFTER_BEAT``): the detector turns within 20
ticks of the sky's change, the repeater 2 ticks after it, the lamp lit 4
ticks after it and dark again at 10. Then what it keeps -- no items -- and
what it is honest about: the sky over the detector must stay open, and the
writer is stricter than the game, which lets the sky through glass;
"night" is the sky, not the clock, so it blinks as a storm starts and as
it ends; one lamp marks both dusk and dawn, which one the repeater says;
and, where its result names a chunk border the clock crosses, that line
too.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the rule cannot stand on,
or a site with something over the detector, among them -- with the reason
on stderr.

The clock holds no dust and no piston, so a verdict of it covers every
site, and the first line says so.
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

from heaton_voxel.craft.build.machines.timing import (  # noqa: E402
    DaylightClock)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "daylight clock"


def use(placed, rule, result) -> str:
    """How the placed clock is used, said right after ``result``, the
    writer's: where the lamp, the detector and the repeater of ``rule`` --
    the :class:`DaylightClock` that ``placed`` is a turn of -- are, what to
    expect in game ticks by the rule's own arithmetic, that it keeps no
    items, and what it is honest about, each chunk border ``result`` names
    among it."""
    clock = DaylightClock
    lamp = placed.world_cell(clock.LAMP)
    detector = placed.world_cell(clock.DETECTOR)
    repeater = placed.world_cell(clock.REPEATER)
    said = (f"nothing to pull: the lamp at {lamp} blinks once at dusk and "
            f"once at dawn, when the daylight detector at {detector} turns -- "
            f"within {clock.BEAT} game ticks of the sky's change, since the "
            f"detector reads the sky once every {clock.BEAT}; the repeater at "
            f"{repeater} turns {clock.REPEATER_AFTER_BEAT} ticks after the "
            f"detector, and the lamp is lit {clock.LIT_AFTER_BEAT} ticks "
            f"after it and dark again at {clock.DARK_AFTER_BEAT}; the repeater "
            f"stands powered by night and unpowered by day, which says which "
            f"blink was which; it keeps no items; keep every cell over the "
            f"detector to the world's top empty -- the writer refuses glass "
            f"there, which the game lets the sky through; night is the sky, "
            f"not the clock: rain and thunder darken the sky toward night, so "
            f"it blinks as a storm starts and as it ends")
    return "; ".join([said] + crossings(result))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        casing: str = "minecraft:stone", write: bool = False,
        name: str = "daylight-clock", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a daylight clock on ``casing``, its detector in
    the column ``(x, z)``: ``lamp_switch.lay`` with
    ``DaylightClock(casing=casing)``, made once the world and the name are
    checked, the label ``"daylight clock"``, no doorstep -- nothing of it
    is worked by hand -- and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> DaylightClock:
        made.append(DaylightClock(casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the daylight detector")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the clock faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the row runs the other way")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the course it stands on")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
