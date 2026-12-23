"""Lay a bubble lift -- a glass shaft of bubble columns over soul sand that
carries what is thrown in at its foot up to a chest -- the guarded way.

    python examples/bubble_lift.py <world> --at X Z            # a dry run
    python examples/bubble_lift.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> bubble-lift

``--at X Z`` is the column of the shaft, and ``--y`` the ground block
under its soul sand, by default the ground there: nothing is written in
the floor course, so the lift stands on the ground as it is and its box
begins at the soul sand's level. Once the lift stands, the column reader
at ``--at`` stands on its glass ceiling, so a second session over a lift
laid before names ``--y``: one under the low corner of the box the first
session's first line printed. ``--facing`` turns the lift as a ``Frame``
does: designed facing south, its sill -- an iron trapdoor shut at the
bottom of the cell north of the foot of the shaft -- faces north, and the
hopper and the chest stand east of the top of the shaft, the chest south
of the hopper. ``--rise`` is how far over the ground the chest stands,
and the count of the shaft's cells, 3 to 48, 3 by default: the game ran 3,
4 and 5, and 6 to 48 are written at ``tiled``, their proof saying so. A
rise outside 3 to 48 is refused in the rule's own words. The lift has no
casing: the soul sand, the glass, the trapdoor, the water, the hopper and
the chest are the mechanism's.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the lift and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the water's among them: the head's flow is the game's own, read
from the captured table, and the writer refuses to write the lift where
water already stands in a cell of it -- the aftercare, the checks, and
only then the save. Nothing of it is worked by a hand on the ground: the
chest is a hand port nobody walks to, reached from the floor at its own
level, so there is no doorstep to walk from, and the writer walks to
nothing. What a thrower needs the session asks itself: the floor block
before the sill must be one a player stands on with room over it, or the
lift is refused, nothing saved -- a second lift laid on the first one's
ceiling, which a second session with no ``--y`` would lay, is refused
so. A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes back the
snapshot it took. ``--name`` is the worksite's directory under the
world's ``worksites`` and the machine's name, ``bubble-lift`` by default,
refused where it would not be one plain name on every system.

Right after its result the session says, by their world cells, where the
sill is and where to stand to throw -- on the floor block before the
sill, facing it, a stack thrown level or a little up -- that an item left
lying on the sill may stay there, to be picked up and thrown again; the
chest and the floor it serves, ``rise`` blocks over the ground; how long
the ride takes; the floor a second session names as ``--y``; each chunk
border the writer names; and then the rule's own words for the rest
(``BubbleLift.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a rise the rule refuses among them
-- with the reason on stderr.

The lift holds no dust and no piston, the blocks whose updates the game
takes in an order the site's position fixes, so a verdict of it covers
every site: the first line names the site's hash class all the same, and
says so.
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

from heaton_voxel.craft.build.machines.bubbles import (  # noqa: E402
    BubbleLift)
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import heading_of  # noqa: E402
from heaton_voxel.craft.survey import StepSpace  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "bubble lift"

#: The ticks a second.
TICKS_A_SECOND = 20

#: The lines of ``BubbleLift.describe`` the ``use`` line does not repeat,
#: by how each begins: what it is, where to throw from, the sill and the
#: chest, which the line says itself with world cells.
_NOT_SAID = ("A bubble lift of", "Throw from the floor",
             "An item that stops on the sill", "The chest stands")


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`BubbleLift`,
    whose ``turned`` it hands on, and a ``casing`` of None, since the lift
    has none and ``lay``'s first line says a rule's casing where it has
    one. ``rule`` is the lift itself."""

    casing = None

    def __init__(self, rule: BubbleLift):
        self.rule = rule

    def turned(self, frame):
        return self.rule.turned(frame)


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`BubbleLift.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def throwable(placed, world, rule, *, name: str | None = None,
              dimension: str | None = None) -> None:
    """Refuse the placed lift where nobody can stand to throw into it: the
    floor block before the sill, ``rule``'s :attr:`~BubbleLift.THROW_STAND`
    turned with the lift, must be a block a player stands on with room over
    it (``StepSpace.stand_top``), read from the world at ``world`` with the
    lift laid over it -- every cell of ``placed`` as it is written, and
    every cell it keeps clear as air, the cell before the sill among them,
    since the writer, which has written it by now, took out whatever
    natural cover stood there (``dig=True``) and refused anything built
    there. A lift whose throw stand is air, a fence or no room -- a second
    lift laid on the first one's ceiling, which a session with no ``--y``
    would lay, since the ground at ``--at`` is then that ceiling -- has an
    inlet nobody reaches, and the writer judges no walk to it, the lift
    having no control a player walks to; so it is refused here, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- which ``lay`` takes
    for the writer's own: nothing is saved."""
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    overlay = dict(placed.world_cells())
    overlay.update((cell, "minecraft:air")
                   for cell, kind in placed.world_volume().items()
                   if kind == "clear")
    space = StepSpace(save, overlay=overlay, dimension=dimension)
    stand = placed.world_cell(rule.THROW_STAND)
    if space.stand_top(*stand) is not None:
        return
    if space.kind(*stand) == "air":
        why = ("there is nothing under a thrower there -- a lift laid "
               "before stands here, perhaps, the ground at --at its "
               "ceiling: name --y, the ground the lift stands on")
    else:
        why = (f"it is no block a player stands on with room over it, "
               f"{space.block(*stand).name} with "
               f"{space.block(stand[0], stand[1] + 1, stand[2]).name} and "
               f"{space.block(stand[0], stand[1] + 2, stand[2]).name} over "
               f"it")
    fault = (f"nobody can stand at {stand}, the floor block before the sill "
             f"at {placed.world_cell(rule.SILL)}, to throw a stack in: "
             f"{why}")
    raise Refused(f"machine {name or placed.name!r} cannot be used as laid: "
                  f"{fault}. Nothing was saved", faults=[fault])


def use(placed, rule, result) -> str:
    """How the placed lift is used, said right after ``result``, the
    writer's: the sill of ``rule`` -- the :class:`BubbleLift` that
    ``placed`` is a turn of -- by its world cell, and where to stand to
    throw, the floor block before it, facing it by the compass word turned
    with the lift; that an item left lying on the sill may stay there, to
    be picked up and thrown again; the chest, beside the top of the
    shaft, ``rise`` blocks over the ground, and the floor it serves, the
    block under the chest's level; how long the ride takes, a measure at
    a rise the game ran and a bound past them; the floor a second session
    names as ``--y``, one under the low corner of the box, since the
    column reader at the shaft's column stands on the lift's ceiling once
    it stands; each chunk border ``result`` names; then
    :func:`described`."""
    cell = placed.world_cell
    sill, foot = cell(rule.SILL), cell(rule.FOOT)
    stand, chest = cell(rule.THROW_STAND), cell(rule.chest)
    floor = placed.box()[0][1] - 1
    # The way a thrower faces: from the stand toward the sill.
    facing = heading_of(foot[0] - sill[0], foot[2] - sill[2])
    measured = rule.measures().get("rise")
    if measured:
        whole = measured["all"]
        timing = (f"the first item {measured['first']} ticks after it goes "
                  f"in and all {rule.DROPPED} of a stack in {whole} ticks, "
                  f"about {round(whole / TICKS_A_SECOND)} seconds")
    else:
        timing = (f"the first item within {rule.bound()} ticks of going in, "
                  f"a bound and no measure, and each next one 8 ticks "
                  f"behind it")
    said = (f"the sill is the iron trapdoor at {sill}, one block over the "
            f"ground at the foot of the shaft at {foot}: stand on {stand}, "
            f"before the sill, face {facing} toward it and throw a stack "
            f"level or a little up, and it goes in over the sill -- nothing "
            f"dropped at your feet reaches it; an item left lying on the "
            f"sill may stay there: pick it up and throw it again; the "
            f"stack comes up {rule.rise} blocks into the chest at {chest}, "
            f"beside the top of the shaft, which serves the floor whose "
            f"blocks are at y {chest[1] - 1}, {rule.rise} blocks over the "
            f"ground, and is "
            f"reached from it and never from below, {timing}; a second "
            f"session over this lift names --y {floor}, one under the low "
            f"corner of the box the first line printed, since once it "
            f"stands the ground here is the lift's ceiling")
    return "; ".join([said] + crossings(result)) + ". " + described(rule)


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, rise: int = 3,
        write: bool = False, name: str = "bubble-lift",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a bubble lift of ``rise``, its shaft in the
    column ``(x, z)``: ``lamp_switch.lay`` with ``BubbleLift(rise)``, made
    once the world and the name are checked and handed to ``lay`` as
    :class:`Laid`, the label ``"bubble lift"``, no doorstep -- nothing of
    it is worked by a hand on the ground -- and, right after its result is
    described, :func:`use`'s line of the placed lift and the writer's
    result, every other argument handed on -- once :func:`throwable` has
    found a floor block to throw from before the sill. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a ``Refused`` -- the writer's, or
    :func:`throwable`'s -- or the rule's own refusal of its arguments, a
    rise outside 3 to 48 among them, with nothing written."""
    made = []

    def rule() -> Laid:
        made.append(BubbleLift(rise))
        return Laid(made[-1])

    def then(placed, result) -> str:
        throwable(placed, world, made[-1], name=name, dimension=dimension)
        return use(placed, made[-1], result)

    return lay(world, rule, x, z, label=LABEL, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out, then_result=then)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the shaft")
    parser.add_argument("--y", type=int, default=None,
                        help="the ground block under the soul sand; the "
                             "ground there by default, so name it on a "
                             "second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the lift faces; south by default, "
                             "its sill then on the north")
    parser.add_argument("--rise", type=int, default=3,
                        help="how far over the ground the chest stands, 3 "
                             "to 48; 3 by default")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing, rise=args.rise,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
