"""Lay night lights -- redstone lamps round an inverted daylight detector,
lit whenever the sky over it is darker than full day -- the guarded way.

    python examples/night_lights.py <world> --at X Z            # a dry run
    python examples/night_lights.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> night-lights

``--at X Z`` is the column of the lamp under the detector, and ``--y`` the
floor block under that lamp, by default the ground there. ``--facing``
and ``--mirrored`` turn the lights as a ``Frame`` does; five lamps are a
cross round the detector, so a turn moves nothing but where the session
says each one is. ``--lamps`` is 1, the lamp under the detector, or 5, the
four beside the detector as well, 5 by default: the two sizes the game has
run (``NightLights.SIZES``); any other is refused in the rule's words. It
has no casing -- every lamp stands on what the world puts under it -- so
it takes no ``--casing``, and its first line names none. Nothing of it is
worked by hand, so there is no doorstep to walk from: the sky works it.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the lights and four blocks
round them, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the sky over the detector among them: every cell over it to the
world's top empty, in the overworld -- the aftercare, the checks, and only
then the save. A dry run keeps even its snapshot out of the world, and a
write that saves nothing takes back the snapshot it took. ``--name`` is
the worksite's directory under the world's ``worksites`` and the
machine's name, ``night-lights`` by default, refused where it would not be
one plain name on every system.

Right after its result the session says where the lamps and the detector
are and what to expect of them in game ticks, from the game's arithmetic
the rule's docstring gives: the detector reads the sky once every 20 game
ticks, a lamp lights the moment it is powered and holds 4 ticks after its
power goes, so the lamps light within 20 ticks of the sky darkening and go
dark within 24 of it brightening; the detector reads 6 at the game's
``night`` marker, 13000, and 11 at midnight, 18000 (``NightLights.NIGHT``
and ``MIDNIGHT``). Then what it keeps -- no items -- and what it is honest
about: the sky over the detector must stay open, and the writer is
stricter than the game, which lets the sky through glass; "night" is the
sky, not the clock, so rain and thunder light the lamps by day; and where
its result names a chunk border the lights cross -- a machine holding a
daylight detector is a clock to the writer -- that line too.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a size the rule is not built at, or
a site with something over the detector, among them -- with the reason on
stderr.

The lights hold no dust and no piston, so a verdict of them covers every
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

from heaton_voxel.craft.build.machines.amenities import (  # noqa: E402
    NightLights)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "night lights"

#: The most game ticks between the sky's change and the detector's: its
#: block entity reads the sky only on a game tick that is a multiple of 20
#: (``DaylightDetectorBlock.tickEntity``, javap 26.3).
BEAT = 20

#: Game ticks a lamp stays lit after its power goes
#: (``RedstoneLampBlock``, javap 26.3).
LAMP_HOLD = 4


def use(placed, rule, result) -> str:
    """How the placed lights are used, said right after ``result``, the
    writer's: where the lamps and the detector of ``rule`` -- the
    :class:`NightLights` that ``placed`` is a turn of -- stand, what to
    expect of them in game ticks, that they keep no items, and what they
    are honest about, each chunk border ``result`` names among it."""
    lamps = ", ".join(str(placed.world_cell(cell)) for cell in rule.lamp_cells)
    detector = placed.world_cell(NightLights.DETECTOR)
    night, night_power = NightLights.NIGHT
    midnight, midnight_power = NightLights.MIDNIGHT
    said = (f"nothing to pull: the {'lamp' if rule.lamps == 1 else 'lamps'} "
            f"at {lamps} light whenever the sky over the daylight detector at "
            f"{detector} is darker than full day -- within {BEAT} game ticks "
            f"of it darkening, since the detector reads the sky once every "
            f"{BEAT}, and dark within {BEAT + LAMP_HOLD} of it brightening, "
            f"{LAMP_HOLD} more for a lamp's own hold; the detector reads "
            f"{night_power} at the game's night, {night}, and "
            f"{midnight_power} at midnight, {midnight}; it keeps no items; "
            f"keep every cell over the detector to the world's top empty -- "
            f"the writer refuses glass there, which the game lets the sky "
            f"through; night is the sky, not the clock: rain and thunder "
            f"darken the sky toward night, so the lamps light in a storm")
    return "; ".join([said] + crossings(result))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, lamps: int = 5,
        write: bool = False, name: str = "night-lights",
        dimension: str | None = None, out=print) -> dict:
    """One session laying night lights of ``lamps`` lamps, the lamp under
    the detector in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``NightLights(lamps)``, made once the world and the name are checked,
    the label ``"night lights"``, no doorstep -- nothing of it is worked by
    hand -- and, right after its result is described, :func:`use`'s line,
    every other argument handed on. What it says, returns and raises is
    ``lay``'s: ``{"result", "report", "problems", "saved", "diff"}``, or a
    refusal with nothing saved."""
    made = []

    def rule() -> NightLights:
        made.append(NightLights(lamps))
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
                        help="the column of the lamp under the detector")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under that lamp; the ground "
                             "there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the lights face; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand")
    parser.add_argument("--lamps", type=int, default=5,
                        help="1, the lamp under the detector, or 5, the four "
                             "beside it as well; 5 by default")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, lamps=args.lamps, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
