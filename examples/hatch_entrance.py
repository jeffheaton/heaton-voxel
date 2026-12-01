"""Lay a hatch entrance -- a trapdoor in a floor over a ladder shaft, opened
at the pull of a lever beside it and shut by its push back -- the guarded
way.

    python examples/hatch_entrance.py <world> --at X Z            # a dry run
    python examples/hatch_entrance.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> hatch-entrance

``--at X Z`` is the column of the hatch's trapdoor -- at ``--width 2`` the
east one of the two -- and ``--y`` the floor block there, by default the
ground there: the trapdoor is set into it, flush with the floor, over a
shaft three blocks deep. ``--facing`` and ``--mirrored`` turn the hatch as
a ``Frame`` does: designed facing south, its ladder hangs on the north wall
of the shaft, a player comes to it from the south, and the lever stands on
the floor east of the hatch -- at width 2 at the east end of the dust along
its north rim. ``--width`` is the hatch's, 1 or 2, 1 by default;
``--trapdoor`` names the trapdoor, ``minecraft:iron_trapdoor`` by default;
``--casing`` names the block of its shaft's wall and foot, its rims and
the blocks that carry the lever's power, ``minecraft:stone`` by default. A
player works the lever standing on the floor block south of the hatch, and
comes to it from the block one further south: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the hatch and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, among them the static checks' judgment of the net from the lever to
every trapdoor, which the hatch alone of the doors and the lock is judged
by -- the aftercare, the checks, and only then the save. A dry run keeps
even its snapshot out of the world, and a write that saves nothing takes
back the snapshot it took. ``--name`` is the worksite's directory under
the world's ``worksites`` and the machine's name, ``hatch-entrance`` by
default, refused where it would not be one plain name on every system.

Right after its result the session walks the passage the hatch is laid for
(``HatchEntrance.passage``) over a fresh read of the world with the plan
laid over it, in the hatch's columns and the near rim alone: open -- each
open trapdoor climbed as the ladder under it, the game's own rule -- a
climb from the floor south of the hatch must reach the shaft's foot and
come back with no jump, and shut it must not reach it with a jump. Where
it does not hold the session is refused as the writer refuses one, nothing
saved; where it holds, the session says where the lever is and what it
does, and what the hatch is honest about: an iron trapdoor opens to the
lever alone, while a wooden one also opens to a hand, which no run has
shown; the game's verdicts are of iron and oak trapdoors, and a trapdoor
of another kind is ``static`` and, once opened, reads as off its rule to
``verify`` until a run records it; a sculk sensor hears it open and shut,
which the writer does not count; and nobody below can work the lever.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a width, a trapdoor or a casing the
hatch cannot be made of, or a passage that does not hold, among them --
with the reason on stderr.

At width 1 the hatch holds no dust and no piston, so a verdict of it covers
every site and the first line says so; at width 2 it holds dust, whose
updates the game takes in an order the site's position fixes, so the first
line names the site's hash class and, at a site whose footprint crosses a
hash seam, how far to move it onto one a verdict can cover.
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

from heaton_voxel.craft.build.machines.hatches import (  # noqa: E402
    HatchEntrance)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the lever's stand, south of
#: the near rim, local (across, up, out), designed facing south.
DOORSTEP = (0, -1, 2)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "hatch entrance"

#: The trapdoor a hand cannot open: every other ``TrapDoorBlock`` opens to
#: a hand as well as to the lever.
IRON = "minecraft:iron_trapdoor"


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed hatch is used, said right after its result: the
    passage it is laid for, then where the lever is, what it does and what
    the hatch is honest about.

    ``rule`` is the :class:`HatchEntrance` that ``placed`` is a turn of,
    whose :meth:`~HatchEntrance.passage` walks it over a fresh read of the
    world at ``world`` with the plan laid over it, so it reads the same
    before the hatch is saved and after. Where the passage does not hold,
    a :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    lever = placed.world_cell(rule.lever)
    stand = placed.world_cell(HatchEntrance.STAND)
    near = placed.world_cell(HatchEntrance.NEAR)
    foot = placed.world_cell(HatchEntrance.FOOT)
    if rule.width == 1:
        doors = f"the trapdoor at {placed.world_cell(rule.trapdoors[0])} opens"
        shut = "it shuts"
    else:
        doors = (f"the trapdoors at "
                 f"{_span([placed.world_cell(c) for c in rule.trapdoors])} "
                 f"open")
        shut = "they shut"
    if rule.trapdoor.name == IRON:
        hand = "an iron trapdoor opens to the lever alone, never to a hand"
    else:
        hand = ("a hand opens it too, which no run has shown -- the game's "
                "bytecode says so, and the lever's next throw sets it again")
    return (f"pull the lever at {lever}, standing on {stand}, and {doors} "
            f"in the same game tick; push it back and {shut}; open, a climb "
            f"passes from {near} down the ladder to {foot} and back with no "
            f"jump; shut, nothing passes, jump or not; {hand}; the game's "
            f"verdicts are of iron and oak trapdoors, and a trapdoor of "
            f"another kind is static and, once opened, reads as off its "
            f"rule to verify until a run records it; a sculk sensor hears it "
            f"open and shut, which the writer does not count; nobody below "
            f"can work the lever")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, width: int = 1,
        trapdoor: str = IRON, casing: str = "minecraft:stone",
        write: bool = False, name: str = "hatch-entrance",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a hatch entrance ``width`` wide of ``trapdoor``
    and ``casing``, the trapdoor of its column 0 in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``HatchEntrance(width, trapdoor=trapdoor,
    casing=casing)``, made once the world and the name are checked, the
    label ``"hatch entrance"``, the player's :data:`DOORSTEP` and, right
    after its result is described, :func:`use`'s line -- the passage
    walked -- every other argument handed on. What it says, returns and
    raises is ``lay``'s: ``{"result", "report", "problems", "saved",
    "diff"}``, or a ``Refused`` -- the writer's, or :func:`use`'s for a
    passage that does not hold -- with nothing saved."""
    made = []

    def rule() -> HatchEntrance:
        made.append(HatchEntrance(width, trapdoor=trapdoor, casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, world, made[-1], name=name,
                                       dimension=dimension))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the hatch's trapdoor, the east "
                             "one at width 2")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side a player comes to it from; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the lever on the other side")
    parser.add_argument("--width", type=int, default=1,
                        help="the hatch's width, 1 or 2; 1 by default")
    parser.add_argument("--trapdoor", default=IRON,
                        help="the trapdoor; minecraft:iron_trapdoor by "
                             "default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block of the shaft, the rims and the "
                             "lever's block")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, width=args.width, trapdoor=args.trapdoor,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
