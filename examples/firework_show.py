"""Lay a firework show -- a floor lever and one line of repeaters in which
every dispenser, firing up, is a block of the line, each volley fired at its
tick -- the guarded way.

    python examples/firework_show.py <world> --at X Z            # a dry run
    python examples/firework_show.py <world> --at X Z --write
    python examples/firework_show.py <world> --at X Z \\
        --show "2:1/small_ball/red 3:2/burst/orange+3/star/yellow"
    python -m heaton_voxel worksite rollback <world> firework-show

``--at X Z`` is the lever's column and ``--y`` the floor block under it, by
default the ground there: the show stands on the ground as it is, its
lever, repeaters and dispensers a block high. ``--facing`` and
``--mirrored`` turn the show as a ``Frame`` does: designed facing south,
the line runs east from the lever, a volley's second dispenser south of
the line and its third north, and the player stands west of the lever.

``--show`` is the show, a line of volleys, each ``after:load`` or
``after:load+load`` or ``after:load+load+load`` -- ``after`` the redstone
ticks since the volley before (since the lever, for the first), 1 or more,
and each load ``flight/shape/color``, sixteen rockets of flight 1 to 3
whose one star bursts in that shape (``small_ball``, ``large_ball``,
``star``, ``creeper`` or ``burst``) and that dye's color (``red``,
``light_blue``, ...), one dispenser each. Left out, the show is the
rule's sample (``FireworkShow.SAMPLE``): five volleys of ten dispensers,
the show the game has run, written at the writer's default proof. Any
other show is a layout the game has not run, so this example passes
``proof="static"`` for it itself, and its first line says so: written on
the static signal model alone, no tick counted. A volley 1 or 2 redstone
ticks behind the one before is written and its rockets counted, but
carries no measure of when it arms, which the rule's own words after the
result say of such a show.

**The sky.** A rocket bursts on the first block it meets, so before the
session opens anything for writing it reads the column over every
dispenser from the fourth cell up to the world's top, and refuses the site
where anything but air stands in one -- a roof, a tree, a ledge -- naming
the block and its cell. The three cells right over each dispenser are the
show's own, kept clear by the writer, which takes natural ground and cover
out of them and refuses what somebody built there. Nothing keeps the sky
open after the session: what is built over the show later takes the
bursts against it.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the show and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name, ``firework-show``
by default, refused where it would not be one plain name on every system.

Right after its result the session says where the lever stands, at which
end of the line in the compass words of the show as it is placed, where
to stand to pull it and where the dispensers stand, that the sky over
them was read open, and then the rule's own words for how the show is
worked and what it does (``FireworkShow.describe``, less its sky line,
which the session has said for the site it read): the burst heights and
the harm a burst does, read off the game's bytecode, the pulls a load
holds, what no run has seen, the gaps that carry no measure, and what a
sculk sensor hears.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a show that does not parse or that
the rule refuses, a site under anything, or a site the verdicts do not
cover, among them -- with the reason on stderr.

The show holds neither dust nor a piston, so a verdict of it covers every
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

from heaton_voxel.craft.blockinfo import is_air  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build.machines.fireworks import (  # noqa: E402
    FireworkShow, Volley)
from heaton_voxel.craft.build.machines.stock import ROCKET  # noqa: E402
from heaton_voxel.craft.contents import Fireworks, Stack, Star  # noqa: E402
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "firework show"

#: How many rockets each load of a ``--show`` holds: the sample's, and so
#: as many pulls as the sample holds.
LOAD = 16

#: What the first line says of a show other than the sample.
STATIC = ("a show other than the sample is a layout the game has not run, "
          "so it is written at proof='static', on the static signal model "
          "alone: no tick is counted")

#: The lines of ``FireworkShow.describe`` the ``use`` line does not repeat,
#: by how each begins: the sky's, which the line says itself for the site
#: the session read.
_NOT_SAID = ("The sky must be open over every dispenser",)


def parse_show(text: str) -> tuple:
    """``text``, a ``--show`` line, as the volleys it names: a tuple of
    :class:`Volley`, each load :data:`LOAD` rockets of
    :data:`~heaton_voxel.craft.build.machines.stock.ROCKET` carrying one
    star. Volleys are separated by white space; a volley is
    ``after:load[+load[+load]]`` and a load ``flight/shape/color``.

    Refused (a ``ValueError`` naming the volley) where a volley or a load
    is not of that form or its ``after`` or flight is no whole number; what
    the values themselves may be -- a flight of 1 to 3, a shape and a dye
    the codec names, an ``after`` of 1 or more, one to three loads -- is
    the rule's and the contents values' to refuse, in their own words."""
    beats = text.split()
    if not beats:
        raise ValueError("--show names no volley: give one or more "
                         "after:flight/shape/color[+flight/shape/color]")
    volleys = []
    for k, beat in enumerate(beats):
        what = f"--show's volley {k}, {beat!r}"
        after, colon, loads = beat.partition(":")
        if not colon or not loads:
            raise ValueError(f"{what} is after:flight/shape/color"
                             f"[+flight/shape/color], as 3:2/burst/orange")
        try:
            after = int(after)
        except ValueError:
            raise ValueError(f"{what}: its after is a whole number of "
                             f"redstone ticks, not {after!r}") from None
        stacks = []
        for load in loads.split("+"):
            fields = load.split("/")
            if len(fields) != 3:
                raise ValueError(f"{what}: each load is flight/shape/color, "
                                 f"as 2/large_ball/blue, not {load!r}")
            flight, shape, color = fields
            try:
                flight = int(flight)
            except ValueError:
                raise ValueError(f"{what}: a load's flight is 1, 2 or 3, "
                                 f"not {flight!r}") from None
            stacks.append(Stack(ROCKET, LOAD, fireworks=Fireworks(
                flight=flight, stars=(Star(shape, (color,)),))))
        volleys.append(Volley(after, tuple(stacks)))
    return tuple(volleys)


def make(show: str | None = None) -> FireworkShow:
    """The rule a session lays: :attr:`FireworkShow.SAMPLE` where
    ``show`` is None, and otherwise the show :func:`parse_show` reads off
    it, on stone either way."""
    if show is None:
        return FireworkShow(FireworkShow.SAMPLE)
    return FireworkShow(parse_show(show))


def sample(rule) -> bool:
    """Whether ``rule`` is the show the game has run: the sample on
    stone."""
    return rule == FireworkShow(FireworkShow.SAMPLE)


def dispensers(rule) -> tuple:
    """Every dispenser of ``rule``, local, volley 0's first, each volley's
    in the line, then out +1, then out -1."""
    return tuple(cell for cells in rule.dispensers for cell in cells)


def sky_faults(save, placed, rule, *, dimension: str | None = None) -> list:
    """What stands over the dispensers of ``placed`` -- ``rule`` turned --
    in ``save`` as it stands: for each dispenser, the first cell from the
    fourth over it up to its chunk's top that holds anything but air, or
    that its chunk is not generated; empty where every column is open. The
    three cells right over a dispenser are the show's own volume, which the
    writer keeps clear itself."""
    dim = save.dimension(dimension)
    faults = []
    for local in dispensers(rule):
        x, y, z = placed.world_cell(local)
        accessor = dim.blocks(x >> 4, z >> 4)   # an unreadable chunk raises
        if accessor is None:
            faults.append(f"the sky over the dispenser at {(x, y, z)} cannot "
                          f"be read: its chunk is not generated")
            continue
        for above in range(y + FireworkShow.CLEAR + 1, accessor.max_y + 1):
            state = accessor.get(x & 15, above, z & 15)
            if not is_air(state.name):
                faults.append(f"{state} stands over the dispenser at "
                              f"{(x, y, z)}, at {(x, above, z)}")
                break
    return faults


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`FireworkShow.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names -- its sculk line among those kept."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def use(placed, rule) -> str:
    """How the placed show is used, said right after its result: where the
    lever of ``rule`` -- the :class:`FireworkShow` that ``placed`` is a
    turn of -- stands and at which end of the line, in the compass words
    of the show as placed (``describe`` names none, since they are the
    frame's), where to stand to pull it, where the first volley's and the
    last volley's dispensers in the line stand, and that the sky over
    every dispenser was read open; then :func:`described`, which says how
    it is worked, what a burst does and what a sculk sensor hears."""
    port = placed.world_ports()["start"]
    side = port.face
    line = [placed.world_cell(cells[0]) for cells in rule.dispensers]
    if len(line) == 1:
        where = f"the volley's dispenser in the line stands at {line[0]}"
    else:
        where = (f"the first volley's dispenser in the line stands at "
                 f"{line[0]} and the last volley's at {line[-1]}, the line "
                 f"running away from the lever")
    return (f"the lever stands at {port.cell}, at the {side} end of the "
            f"line: stand on {port.stand}, {side} of it, to pull it; "
            f"{where}; the sky over every dispenser was "
            f"read open to the world's top when this session began -- keep "
            f"it so: a rocket bursts on the first block it meets, so a "
            f"roof, a tree or a ledge built over the show later takes its "
            f"bursts against it. " + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False,
        show: str | None = None, write: bool = False,
        name: str = "firework-show", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a firework show, its lever in the column ``(x,
    z)``: ``lamp_switch.lay`` with :func:`make` of ``show``, made once the
    world and the name are checked and its sky read (:func:`sky_faults`,
    refused naming every column that is not open), the label ``"firework
    show"``, the rule's doorstep and, right after its result is described,
    :func:`use`'s line, every other argument handed on. The sample
    (:func:`sample`) is written at the writer's default proof, which is
    ``run`` where the game has run it; any other show at
    ``proof="static"``, the first line saying so (:data:`STATIC`). What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or a refusal -- the writer's, the
    rule's, :func:`parse_show`'s or the sky's -- with nothing written."""
    made = []

    def rule() -> FireworkShow:
        made.append(make(show))
        # The sky is read off the world as it stands, before the first line
        # is said and anything is opened for writing, at the floor lay
        # will take: the ground under the lever unless y names one.
        save = MinecraftSave.load(
            os.path.abspath(os.path.expanduser(os.fspath(world))))
        floor = (Builder(save, dimension=dimension).ground(x, z)
                 if y is None else y)
        placed = made[-1].turned(Frame((x, floor, z), facing,
                                       mirrored=mirrored))
        faults = sky_faults(save, placed, made[-1], dimension=dimension)
        if faults:
            raise NBTError(
                f"a firework show needs open sky over every dispenser, all "
                f"the way up, since a rocket bursts on the first block it "
                f"meets, and here {'; '.join(faults)}: stand the show "
                f"elsewhere, or clear the sky over it")
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the show stands; a show other
        # than the sample says there that it is written at static.
        if not said:
            said.append(line)
            if made and not sample(made[-1]):
                line = f"{line}; {STATIC}"
        out(line)

    def proof() -> dict:
        # The rule is made inside lay, after the world and the name are
        # checked; whether it is the sample is decided here from the
        # arguments alone, by the same value the rule will be.
        try:
            given = make(show)
        except (TypeError, ValueError, NBTError):
            return {}   # refused inside lay, in its own words
        return {} if sample(given) else {"proof": "static"}

    return lay(world, rule, x, z, label=LABEL,
               doorstep=FireworkShow.DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then=lambda placed: use(placed, made[-1]), **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"), help="the lever's column")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under the lever; the ground "
                             "there by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the show faces; south by default, "
                             "the line running east from the lever")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the line running the other "
                             "way from the lever")
    parser.add_argument("--show", nargs="+", default=None,
                        metavar="AFTER:FLIGHT/SHAPE/COLOR[+...]",
                        help="the volleys, the sample by default; any "
                             "other show is written at proof='static'")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    show = None if args.show is None else " ".join(args.show)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, show=show, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
