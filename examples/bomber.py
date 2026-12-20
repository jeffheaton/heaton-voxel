"""Lay a bomber -- a slime flying machine that carries one charge of TNT to
a far dock, where a powered obsidian fuse primes it and it falls away, and
comes home without it -- the guarded way.

    python examples/bomber.py <world> --at X Z            # a dry run
    python examples/bomber.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> bomber

**The charge is real.** Once primed it blows 80 game ticks later, at power
4, wherever it has fallen to: the writer bounds where by rule S, below,
and its worksite's snapshot holds every region file the blast box reaches,
so a rollback takes the blast back with the build.

``--at X Z`` is the column of the near dock's obsidian and ``--y`` the
floor block there, by default the ground there. ``--distance`` is how many
blocks it flies, 6 by default: the game ran 2, 3 and 4, and any other
distance of 2 or more is written at ``tiled``, by the proof built for a
rule of repeated slices. ``--facing`` and ``--mirrored`` turn it as a
``Frame`` does: designed facing south, it flies out east from the launch
lever on its south side, the charge hung under its lead slime, so its
eight frames are the four compass headings in both hands. It has no
casing: its docks and its fuse are obsidian. A player pulls the launch
lever from the floor block beside it, and comes to it from the block one
further: the doorstep.

Where the charge falls and what its blast reaches are rule S, a static rule
on the game's own numbers, never run: the writer refuses a site unless the
9 cells under the cell the charge is primed in, in each of the nine
columns round it, are empty, so it falls more than 8 blocks clear of the
engine and both docks; and it bounds the blast by the box 8 round where
the charge bursts -- the first block under it, or 80 cells down -- and
refuses a box that leaves the worksite's snapshot or meets the protected
ring round the bomber or another worksite. The world's ``tnt_explodes``
must be on, or the writer refuses it: nothing would be primed.

**So the drop must be 14 deep, not 9.** This session's protected ring
reaches four blocks under the floor block -- five under the cell the
charge is primed in -- and lies inside the blast box across, so through
this example a drop with a floor must hold 14 or more empty cells under
the priming cell in every one of the nine columns (:data:`DROP`): with 13
the charge bursts 13 down, its box reaches 8 up from there, and the writer
refuses it as meeting the ring, ``beside the bomber, <side>``, naming the
strip. A drop with no floor within 80 -- open to the void -- bursts 80
down, clear of everything.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the bomber and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, among them rule S, the blast, and the motion check, which replays
each flight out and back over the plan laid on the world, primes the
charge where its flight says and nowhere earlier, and refuses anything
built that is left in its corridor -- the aftercare, the checks, and only
then the save. A bomber moves itself and destroys what it reaches, so it
is written only with ``allow_destruction=True`` and only from a
worksite's builder, which this session passes and is. A dry run keeps even
its snapshot out of the world, and a write that saves nothing takes back
the snapshot it took. ``--name`` is the worksite's directory under the
world's ``worksites`` and the machine's name, ``bomber`` by default,
refused where it would not be one plain name on every system.

Its first line says where it stands, the hash class of its obsidian
shell's site -- the box the game ran it in, and so the site its proof is
read at, never its bare box's -- and, at a seamed site, the shifts that
stand the shell on an interior one, which are the shifts the writer's
refusal names; and that the charge is real. Right after its result the
session says which lever sends it out, by its world cell and stand; the
cell the charge is primed in; how far it falls at this site and where it
bursts; the blast box; that the recall lever, over the drop, is reached
by flying; that it flies again by running this example again; then the
rule's own words, and each chunk border its flight crosses, which the
writer names as not judged.

**To fly again**, once the engine is home: the writer refuses a blast box
that meets another worksite's box, since a restore of one would undo the
other, and the worksite this session leaves is such a box. So first retire
it -- ``python -m heaton_voxel worksite retire <world> bomber --delete``,
which removes the way back to before this build and touches no file of the
world -- then run this example again over it, naming ``--y`` the low
corner of the box the first line printed: the writer finds the engine home
with its charge spent and lays it again at rest, its levers off and a new
charge hung -- the layout the game ran. Hanging a charge by hand and
pushing the levers back is a second sortie, which no run has made.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a distance the rule refuses, a site
rule S refuses, a blast box the session may not meet, a block in its
corridor or a world whose ``tnt_explodes`` is off, among them -- with the
reason on stderr.

The bomber holds pistons, whose updates the game takes in an order the
site's position fixes, so the first line names a hash class. The game ran
it inside an obsidian shell, a block or more round it, so the site a
verdict must cover is that shell's, and the class the first line names is
the shell's, as the proof line's is: a bare box at class 8 can be a shell
across a seam (``--at 8 -1`` in a scene at y=63), and a site the shell's
footprint puts across a hash seam is the writer's refusal, naming the same
shifts the first line did.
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

from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.bomber import Bomber  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    proof_subject)
from heaton_voxel.craft.build.machines.scenario import (  # noqa: E402
    hash_class, nearest_interior)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "bomber"

#: How many blocks it flies unless ``--distance`` says otherwise.
DISTANCE = 6

#: How far round a burst point the blast box reaches (rule S).
REACH = 8

#: How many empty cells, at least, a finite drop must hold under the
#: priming cell in each of the nine columns round it, through this example:
#: the burst's blast box reaches :data:`REACH` up, and the session's
#: protected ring reaches four under the floor block, one under the priming
#: cell, and lies within the blast box across, so a shallower drop is
#: refused as meeting the ring. Rule S alone asks 9.
DROP = 14

#: What the first line says of the charge.
REAL = ("the charge is real: once primed it blows 80 game ticks later, at "
        "power 4")


def fall(placed, rule, result) -> str:
    """How far the charge falls at this site and where it bursts, read off
    ``result.blast`` as the writer bounds it by rule S: the box
    :data:`REACH` round the highest and the lowest of the nine burst
    points."""
    top_y = placed.world_cell(rule.landing)[1]
    (_, low, _), (_, high, _) = result.blast
    lowest, highest = low + REACH, high - REACH
    if lowest == highest:
        return (f"falls {top_y - lowest} blocks and bursts at y={lowest}")
    return (f"falls {top_y - highest} to {top_y - lowest} blocks and bursts "
            f"between y={lowest} and y={highest}")


def shell_site(placed) -> str:
    """Where ``placed``'s proof is read, in the words of ``lay``'s first
    line: the hash class of its obsidian shell's site
    (:func:`~heaton_voxel.craft.build.machines.proof.proof_subject`), the
    box the game ran it in, which is the site the writer judges -- and, at
    a seamed site, the shifts that stand that shell on an interior one,
    as the writer's refusal names them. The bare box's class, which
    ``lay`` prints for any other machine, says nothing of a bomber's
    proof."""
    subject, _ = proof_subject(placed)
    low, high = subject.box(volume=False)
    size = tuple(top - bottom + 1 for bottom, top in zip(low, high))
    site = hash_class(low, size)
    said = (f"hash {site} at its obsidian shell's site, the box the game "
            f"ran it in and its proof is read at")
    if site.interior:
        return said
    return (f"{said}; moved by any of {list(nearest_interior(low, size))} "
            f"the shell stands on an interior site, which a verdict can "
            f"cover")


def use(placed, rule, result) -> str:
    """How the placed bomber is used, said right after ``result``, the
    writer's: which lever sends it out, by its world cell and stand; the
    cell its charge is primed in; how far it falls and where it bursts
    (:func:`fall`) and the blast box, both by rule S; that the recall lever
    stands over the drop and is reached by flying; that it flies again by
    running this example again, naming ``--y``, once this session's
    worksite, whose box the blast box meets, is retired; then the rule's
    own words, :meth:`Bomber.describe` of the frame it is placed by, and
    each chunk border ``result`` names its flight crossing. ``rule`` is the
    :class:`Bomber` that ``placed`` is a turn of."""
    ports = placed.world_ports()
    launch, recall = ports["launch"], ports["recall"]
    primed = placed.world_cell(rule.landing)
    low, high = result.blast
    floor = placed.box()[0][1]
    said = (f"pull the launch lever at {launch.cell}, standing on "
            f"{launch.stand}, and the engine flies {rule.distance} blocks "
            f"out with its charge; the charge is primed in {primed} as it "
            f"lands beside the fuse at the far dock, and here it "
            f"{fall(placed, rule, result)}: S, a static rule, never run, "
            f"bounds the blast by the box {low}..{high}; the recall lever at "
            f"{recall.cell} stands over the drop with nothing to stand on, "
            f"so reach it by flying, and pulled it brings the engine home "
            f"empty; to fly again once it is home, first retire this "
            f"session's worksite -- python -m heaton_voxel worksite retire "
            f"<world> {result.name} --delete, which removes the way back to "
            f"before this build -- since the writer refuses a blast box that "
            f"meets another worksite's box, then run this example again with "
            f"--y {floor}, the low corner of the box the first line printed, "
            f"and the writer lays it again at rest, its levers off and a new "
            f"charge hung")
    words = " ".join(rule.describe(placed.frame).splitlines())
    borders = [entry[0].upper() + entry[1:] + "."
               for entry in crossings(result)]
    return " ".join([said + ".", words] + borders)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        distance: int = DISTANCE, write: bool = False, name: str = "bomber",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a bomber of ``distance`` blocks, its near dock's
    obsidian in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``Bomber(distance)``, made once the world and the name are checked,
    the label ``"bomber"``, the rule's own doorstep,
    ``allow_destruction=True``, its first line ending with :data:`REAL`
    and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> Bomber:
        made.append(Bomber(distance))
        return made[-1]

    said = []

    def placed_now():
        # The bomber as lay placed it: its floor --y, or the ground at
        # (x, z) read as lay read it, the world unchanged since.
        floor = y
        if floor is None:
            floor = Builder(MinecraftSave.load(world),
                            dimension=dimension).ground(x, z)
        return made[-1].turned(Frame((x, floor, z), facing,
                                     mirrored=mirrored))

    def first(line: str) -> None:
        # The first line lay says is where it stands and its bare box's
        # hash class: the class is said again as its shell's, where its
        # proof is read, and the charge's warning goes on its end.
        if not said:
            head, hashed, _ = line.partition(": hash ")
            if hashed and made:
                line = f"{head}: {shell_site(placed_now())}"
            line = f"{line}; {REAL}"
        said.append(line)
        out(line)

    # The rule's doorstep: made here once for it, and again by lay once the
    # world and the name are checked, so that a refusal of either comes
    # first.
    try:
        doorstep = Bomber(distance).doorstep
    except (TypeError, NBTError):
        doorstep = None     # lay makes the rule, and says its refusal
    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep,
               y=y, facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first, allow_destruction=True,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the near dock's obsidian; a "
                             "drop with a floor under its landing must hold "
                             f"{DROP} or more empty cells in each of the "
                             "nine columns, or it is refused")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default, so name it on a second session")
    parser.add_argument("--distance", type=int, default=DISTANCE,
                        help="the blocks it flies, 2 or more; 6 by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way it faces; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: it flies out the other way")
    parser.add_argument("--name", default=LABEL,
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, distance=args.distance, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
