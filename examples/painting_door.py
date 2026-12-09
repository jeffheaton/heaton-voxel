"""Lay a painting door -- a doorway one wide and two high in a wall one
thick, hidden by two paintings one block square on each face, which a
walker passes through -- the guarded way.

    python examples/painting_door.py <world> --at X Z            # a dry run
    python examples/painting_door.py <world> --at X Z --write
    python examples/painting_door.py <world> --at X Z --low bomb --high plant
    python -m heaton_voxel worksite rollback <world> painting-door

``--at X Z`` is the column of the doorway, and ``--y`` the floor block
there, by default the ground there -- which, once the door stands, is its
sill, so a second session over a door laid before names its floor with
``--y``. ``--facing`` and ``--mirrored`` turn the door as a ``Frame``
does: designed facing south, its wall runs east and west and a walker
passes through it north and south; mirrored, the fans hang on the east
jamb. ``--casing`` names the block of the floor, the jambs and the lintel,
``minecraft:stone`` by default. ``--fan`` names the dead coral wall fan the
doorway is hung with, ``minecraft:dead_tube_coral_wall_fan`` by default.
``--low`` and ``--high`` name the variant of the lower and the upper
painting on each face, ``kebab`` and ``aztec`` by default, each one of the
paintings one block square: alban, aztec, aztec2, bomb, kebab, meditative,
plant and wasteland.

What the game has run is the sample: ``kebab`` under ``aztec``, on dead
tube coral wall fans, on stone. That door is written at ``run``. What keeps
a painting hung -- nothing colliding in its own cell, and a solid block
behind it -- is a static check the writer makes over the plan laid on the
world, so any other pair of variants, fan or casing, each a layout of its
own since the variants are in its digest, is written at
``proof="static"``, and the session's first line says so.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
the painting check among them -- the aftercare, the checks, and only then
the save. The door has no control, so nothing walks from a doorstep. A dry
run keeps even its snapshot out of the world, and a write that saves
nothing takes back the snapshot it took. ``--name`` is the worksite's
directory under the world's ``worksites`` and the machine's name,
``painting-door`` by default, refused where it would not be one plain name
on every system.

Right after its result the session walks the passage the door is laid for
(``PaintingDoor.passage``) over a fresh read of the world with the plan
laid over it, in the doorway's one column alone: a walk from two blocks
before the near face must reach two blocks before the far one and come
back with no jump. Where it does not hold the session is refused as the
writer refuses one, nothing saved; where it holds, the session says where
the paintings hang and what the door is honest about: the walk reads
blocks alone, so that a body passes through a painting is the community's
door and the owner's hand test; a painting comes down to a hand, an arrow
or an explosion; and the doorway shows from the side.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing, a fan or a variant the
door cannot be made of, or a passage that does not hold, among them --
with the reason on stderr.

The door holds no dust and no piston, so a verdict of it covers every
site, and its first line says so.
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

from heaton_voxel.craft.build.machines.gallery import (  # noqa: E402
    PaintingDoor)
from heaton_voxel.craft.contents import PAINTING_VARIANTS  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The door has no control worked by hand, so no doorstep.
DOORSTEP = None

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "painting door"

#: The sample's casing, fan and variants: what the game has run.
STONE = "minecraft:stone"
TUBE = "minecraft:dead_tube_coral_wall_fan"
LOW = "kebab"
HIGH = "aztec"

#: The variants ``--low`` and ``--high`` take, by bare name.
VARIANTS = tuple(variant.split(":", 1)[-1] for variant in PAINTING_VARIANTS)

#: What the first line says of a door other than the sample.
STATIC = ("another pair of variants, fan or casing than the sample's -- "
          "kebab under aztec on dead tube coral wall fans, on stone -- is a "
          "layout the game has not run, so it is written at "
          "proof='static', on the writer's check of what keeps a painting "
          "hung")


def sample(rule) -> bool:
    """Whether ``rule`` is the door the game has run: the sample's casing,
    fan and variants."""
    return rule == PaintingDoor(casing=STONE)


def _bare(variant: str) -> str:
    return variant.split(":", 1)[-1]


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed door is used, said right after its result: the
    passage it is laid for, then where the paintings hang and what the door
    is honest about.

    ``rule`` is the :class:`PaintingDoor` that ``placed`` is a turn of,
    whose :meth:`~PaintingDoor.passage` walks it over a fresh read of the
    world at ``world`` with the plan laid over it, so it reads the same
    before the door is saved and after. Where the passage does not hold, a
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
    cell = placed.world_cell
    paintings = PaintingDoor.PAINTINGS
    low, high = _bare(rule.low), _bare(rule.high)
    fan = rule.fan.name.split(":", 1)[-1].replace("_", " ")
    return (f"walk through the paintings: from {cell(PaintingDoor.NEAR)}, "
            f"before the near face, where {low} hangs at "
            f"{cell(paintings['near_low'])} under {high} at "
            f"{cell(paintings['near_high'])}, through the doorway at "
            f"{cell(PaintingDoor.DOORWAY[0])}..{cell(PaintingDoor.DOORWAY[1])}"
            f" to {cell(PaintingDoor.FAR)}, before the far face, where the "
            f"same pair hangs at {cell(paintings['far_low'])} and "
            f"{cell(paintings['far_high'])}, and back with no jump; each "
            f"painting hangs on the {fan} in the doorway behind it, which a "
            f"body passes through as through the painting; there is no "
            f"redstone and nothing moves; the walk reads blocks alone, so "
            f"that a body passes through a painting is the community's door "
            f"and your hand test, which no run walks; a painting comes down "
            f"to a hand, an arrow or an explosion and drops as an item, and "
            f"nothing puts it back; the doorway shows from the side, and the "
            f"wall it stands in is the builder's")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, casing: str = STONE,
        fan: str = TUBE, low: str = LOW, high: str = HIGH,
        write: bool = False, name: str = "painting-door",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a painting door of ``casing``, its doorway hung
    with ``fan`` and each face with ``low`` under ``high``, its doorway in
    the column ``(x, z)``: ``lamp_switch.lay`` with
    ``PaintingDoor(casing=casing, fan=fan, low=low, high=high)``, made once
    the world and the name are checked, the label ``"painting door"``, no
    doorstep and, right after its result is described, :func:`use`'s line
    -- the passage walked -- every other argument handed on. The sample
    (:func:`sample`) is written at the writer's default proof, which is
    ``run`` once the game has run it; any other door at
    ``proof="static"``, the first line saying so (:data:`STATIC`). What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or a ``Refused`` -- the writer's, or
    :func:`use`'s for a passage that does not hold -- with nothing
    saved."""
    made = []

    def rule() -> PaintingDoor:
        made.append(PaintingDoor(casing=casing, fan=fan, low=low, high=high))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the door stands; a door other
        # than the sample says there that it is written at static. Which it
        # is is known once the rule is made, before that line.
        if not said:
            said.append(line)
            if made and not sample(made[-1]):
                line = f"{line}; {STATIC}"
        out(line)

    def proof() -> dict:
        # The rule is made inside lay, after the world and the name are
        # checked; a door that is not the sample is static whatever its
        # cells, so the keyword is decided from the arguments alone, by the
        # same value the rule will be.
        try:
            given = PaintingDoor(casing=casing, fan=fan, low=low, high=high)
        except (TypeError, ValueError, NBTError):
            return {}   # the rule refuses it inside lay, in its own words
        return {} if sample(given) else {"proof": "static"}

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then=lambda placed: use(placed, world, made[-1], name=name,
                                       dimension=dimension),
               **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the doorway")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the way a walker passes from the near face; "
                             "south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the fans hung on the other "
                             "jamb")
    parser.add_argument("--casing", default=STONE,
                        help="the block of the floor, the jambs and the "
                             "lintel")
    parser.add_argument("--fan", default=TUBE,
                        help="the dead coral wall fan the doorway is hung "
                             "with")
    parser.add_argument("--low", default=LOW, choices=VARIANTS,
                        help="the lower painting on each face; kebab by "
                             "default")
    parser.add_argument("--high", default=HIGH, choices=VARIANTS,
                        help="the upper painting on each face; aztec by "
                             "default")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, casing=args.casing, fan=args.fan,
        low=args.low, high=args.high, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
