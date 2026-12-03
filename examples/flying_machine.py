"""Lay a flying machine -- an engine of eight blocks that flies itself
between two docks of obsidian, a lever at each dock sending it to the
other -- the guarded way.

    python examples/flying_machine.py <world> --at X Z            # a dry run
    python examples/flying_machine.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> flying-machine

``--at X Z`` is the column of the near dock's obsidian -- for a machine
flying up or down, the bottom dock's -- and ``--y`` the floor block
there, by default the ground there. ``--distance`` is how many blocks it
flies, 8 by default: the game ran 1, 2 and 3, and any other distance is
written at ``tiled``, by the proof built for a rule of repeated slices.
``--heading`` is ``level`` (the default), flying out along the floor;
``up``, resting at its bottom dock and flying up; or ``down``, the same
layout resting at its top dock. ``--sticky`` is ``slime`` (the default)
or ``honey``, all four sticky blocks the same. ``--facing`` and
``--mirrored`` turn it as a ``Frame`` does: designed facing south, a level
machine flies out east from the launch lever on its south side, so a
level machine's eight frames are the four compass headings in both hands.
It has no casing: its docks are obsidian. A player pulls the walked lever
from the floor block beside it, and comes to it from the block one
further: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the machine and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, among them the motion check, which replays each flight out and
back over the plan laid on the world, and refuses anything built that
is left in its corridor or against its slime; natural ground and cover
there are taken out of its way and listed, as every example's session
does -- the aftercare, the checks, and only then the save. A flying machine moves itself, so it is written only with
``allow_destruction=True`` and only from a worksite's builder, which this
session passes and is. A dry run keeps even its snapshot out of the
world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites``
and the machine's name, ``flying-machine`` by default, refused where it
would not be one plain name on every system.

Its first line says, beside where it stands and its site's hash class,
the compass heading it flies. Right after its result the session says
which lever starts it and which sends it back, by their world cells; for
an upright machine, that the top lever has no stand and is reached from
the air or by the owner's own way up, clear of the cells the machine
keeps -- resting high, that lever is the launch lever; that its corridor
is kept empty, and what a block left there does; then the rule's own
words, and each chunk border its flight crosses, which the writer names as
not judged.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a distance, heading or sticky block
the rule refuses, or a block in its corridor, among them -- with the
reason on stderr.

The machine holds pistons, whose updates the game takes in an order the
site's position fixes, so the first line names the site's hash class and,
at a site whose footprint crosses a hash seam, how far to move it onto
one a verdict can cover. A level flight of 62 blocks or more heading north
or south is seamed at every site, and the shipped table cannot write it.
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

from heaton_voxel.craft.build.machines.flying import (  # noqa: E402
    FlyingMachine)
from heaton_voxel.craft.geometry import (  # noqa: E402
    OPPOSITE, Frame, heading_of)
from heaton_voxel.nbt import NBTError  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "flying machine"

#: Up and down, each the other's way back.
OPPOSITE_WAY = {"up": "down", "down": "up"}


def outward(rule, facing: str = "south", mirrored: bool = False) -> str:
    """The compass word a level ``rule``, a :class:`FlyingMachine`, flies
    out toward when placed facing ``facing``, mirrored or not: local east
    turned by the frame. ``"up"`` or ``"down"`` for an upright one, the way
    its flight ``out`` goes."""
    if rule.upright:
        return rule.heading
    dx, _, dz = Frame((0, 0, 0), facing, mirrored=mirrored).cell(1, 0, 0)
    return heading_of(dx, dz)


def flies(rule, facing: str = "south", mirrored: bool = False) -> str:
    """The compass heading ``rule``, a :class:`FlyingMachine`, flies when
    placed facing ``facing``, mirrored or not, in words: level, ``"it flies
    out south and back north"``; upright, ``"it flies straight up and back
    down"`` resting low and ``"it flies straight down and back up"``
    resting high."""
    way = outward(rule, facing, mirrored)
    if rule.upright:
        return f"it flies straight {way} and back {OPPOSITE_WAY[way]}"
    return f"it flies out {way} and back {OPPOSITE[way]}"



def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def use(placed, rule, result) -> str:
    """How the placed machine is used, said right after ``result``, the
    writer's: which lever starts it and which sends it back, by their world
    cells and stands; for an upright machine, that its top lever has no
    stand -- reached from the air or by the owner's own way up, clear of
    the cells the machine keeps -- and, resting high, that it is the launch
    lever; that its corridor is kept empty, and what a block left there
    does; then the rule's own words, :meth:`FlyingMachine.describe` of the
    frame it is placed by, and each chunk border ``result`` names its
    flight crossing (``lamp_switch.crossings``). ``rule`` is the
    :class:`FlyingMachine` that ``placed`` is a turn of."""
    ports = placed.world_ports()
    launch, recall = ports["launch"], ports["recall"]
    d = rule.distance
    blocks = "1 block" if d == 1 else f"{d} blocks"
    ticks = rule.arithmetic()
    corridor = _span([cell for cell, role in placed.world_volume().items()
                      if role == "flight"])
    if not rule.upright:
        way = outward(rule, placed.frame.facing, placed.frame.mirrored)
        back = OPPOSITE[way]
        said = (f"pull the launch lever at {launch.cell}, standing on "
                f"{launch.stand}, and the engine flies {blocks} {way} to the "
                f"far dock, standing still {ticks['out_1']} game ticks later; "
                f"pull the recall lever at {recall.cell}, standing on "
                f"{recall.stand}, and it flies back {back} to the near dock")
    else:
        lamp = placed.world_cell((0, d + 5, 0))
        top, bottom = ((recall, launch) if rule.heading == "up"
                       else (launch, recall))
        unwalked = (f"the {top.name} lever at {top.cell}, over the lamp at "
                    f"{lamp}, hangs {d + 6} blocks up with no stand: reach "
                    f"it from the air or by your own way up, clear of the "
                    f"cells the machine keeps")
        if rule.heading == "up":
            said = (f"pull the launch lever at {bottom.cell}, standing on "
                    f"{bottom.stand}, and the engine climbs {blocks} to the "
                    f"top dock, standing still {ticks['out_1']} game ticks "
                    f"later; {unwalked}, and pulled it sends the engine back "
                    f"down")
        else:
            said = (f"the engine rests at the top dock, so it is started "
                    f"from the top: {unwalked}, and pulled it sends the "
                    f"engine down {blocks} to the bottom dock, standing still "
                    f"{ticks['out_1']} game ticks later; pull the recall "
                    f"lever at {bottom.cell}, standing on {bottom.stand}, "
                    f"and it climbs back")
    said += (f"; keep its corridor, {corridor}, empty: a block left there "
             f"is not pushed along -- it strands the engine one block short "
             f"of the far dock, where neither lever reaches it, or knocks "
             f"the far lever off")
    words = " ".join(rule.describe(placed.frame).splitlines())
    borders = [entry[0].upper() + entry[1:] + "."
               for entry in crossings(result)]
    return " ".join([said + ".", words] + borders)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, distance: int = 8,
        heading: str = "level", sticky: str = "slime", write: bool = False,
        name: str = "flying-machine", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a flying machine of ``distance`` blocks,
    ``heading`` and ``sticky``, its near or bottom dock's obsidian in the
    column ``(x, z)``: ``lamp_switch.lay`` with ``FlyingMachine(distance,
    heading=heading, sticky=sticky)``, made once the world and the name
    are checked, the label ``"flying machine"``, the rule's own doorstep,
    ``allow_destruction=True``, its first line ending with the compass
    heading it flies (:func:`flies`) and, right after its result is
    described, :func:`use`'s line, every other argument handed on. What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> FlyingMachine:
        made.append(FlyingMachine(distance, heading=heading, sticky=sticky))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where it stands and its site's class:
        # the compass heading goes on its end, once the rule is made.
        if not said:
            line = f"{line}; {flies(made[-1], facing, mirrored)}"
        said.append(line)
        out(line)

    # The rule's doorstep is its own, upright or level: the rule is made
    # here once for it, and again by lay once the world and the name are
    # checked, so that a refusal of either comes first.
    try:
        doorstep = FlyingMachine(distance, heading=heading,
                                 sticky=sticky).doorstep
    except (TypeError, NBTError):
        doorstep = None     # lay makes the rule, and says its refusal
    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first, allow_destruction=True,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the near or bottom dock's "
                             "obsidian")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--distance", type=int, default=8,
                        help="the blocks it flies, 1 or more; 8 by default")
    parser.add_argument("--heading", default="level",
                        choices=FlyingMachine.HEADINGS,
                        help="level, or up or down; level by default")
    parser.add_argument("--sticky", default="slime",
                        choices=FlyingMachine.STICKIES,
                        help="its four sticky blocks; slime by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way it faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: it flies out the other way")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, distance=args.distance,
        heading=args.heading, sticky=args.sticky, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
