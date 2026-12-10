"""Lay a RAM -- four words of four bits, two address levers, four data
levers, a write button and four lamps showing the word the address levers
name -- the guarded way.

    python examples/ram.py <world> --at X Z            # a dry run
    python examples/ram.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> ram

``--at X Z`` is the column of the rule's local ``(0, 0, 0)``, the back end
of the high bit's data bus, nine blocks east of the address strip and two
south of the back of the box, and ``--y`` the floor block under it, by
default the ground there. ``--facing`` and ``--mirrored`` turn the RAM as
a ``Frame`` does: designed facing south, the levers, the button and the
lamps stand along its south edge, the address levers ``a0`` and ``a1`` and
the write button to the west, the data levers ``d3`` to ``d0`` east of
them, and the lamps ``q3`` to ``q0`` one row further south, over the
torches that light them; the words, their latches and their lines fill the
32 by 28 blocks north of them. ``--casing`` names the block of every
casing cell -- the floor course, what the dust lies on, what the
repeaters, the torches and the button stand or hang on, and the blocks the
torches read -- ``minecraft:stone`` by default, which must carry a signal.
A player works each lever and the button from the floor block south of
it, and comes to them from the block one beyond the data levers' stands,
south of ``d3``: the doorstep.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the RAM and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. The writer
does not judge the net from the write button to the lamps -- the button's
pulse, and a lock that moves -- so the RAM is written only where the game
has run its layout, at ``run``: this example offers no other proof, and in
another casing it is the writer's refusal. A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes back the
snapshot it took. ``--name`` is the worksite's directory under the world's
``worksites`` and the machine's name, ``ram`` by default, refused where it
would not be one plain name on every system.

Right after its result the session says where each lever and the button
are and the floor blocks they are worked from, where the lamps are, that
the address and data levers must be held still for two seconds after the
write button is pressed -- ``Ram.WRITE``, the wait every run in the game
read after -- and then the rule's own words, which give the arithmetic's
figure once: every word is locked again a second and a half after the
press.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the RAM cannot be made of,
or a site no verdict covers, among them -- with the reason on stderr.

The RAM holds dust, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover; the writer's refusal of such a site names the same
shifts. Nearly half of all sites are seamed.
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

from heaton_voxel.craft.build.machines.ram import Ram  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "ram"

#: The sample's casing.
STONE = "minecraft:stone"

#: The levers in the order the session names them: the address levers,
#: high bit first, then the data levers, high bit first.
ADDRESS = ("a1", "a0")
DATA = ("d3", "d2", "d1", "d0")


def use(placed, rule) -> str:
    """How the placed RAM is used, said right after its result: each lever
    and the write button by its world cell and the floor block it is
    worked from, the lamps, that the address and data levers must stand
    still for two seconds after the press -- ``Ram.WRITE`` ticks, the wait
    the game ran every read after -- and then the rule's own words, which
    say once when every word is locked again by the arithmetic,
    ``Ram.HOLD`` and its ``relock`` ticks after the press. ``rule`` is the
    :class:`Ram` that ``placed`` is a turn of."""
    ports = placed.world_ports()

    def at(names) -> str:
        return "; ".join(f"{name} at {ports[name].cell}, standing on "
                         f"{ports[name].stand}" for name in names)

    lamps = "; ".join(f"{name} at {placed.world_cell(cell)}"
                      for name, cell in rule.LAMPS.items())
    button = ports["write"]
    words = " ".join(rule.describe().splitlines())
    return (f"the address levers -- {at(ADDRESS)} -- name a word, and the "
            f"lamps -- {lamps} -- show it; the data levers -- {at(DATA)} -- "
            f"set a word, and the write button at {button.cell}, standing "
            f"on {button.stand}, stores it at the address named; hold the "
            f"address and data levers still from a press of the write "
            f"button until the lamps show what was stored, {rule.WRITE} "
            f"game ticks -- two seconds -- after it, or what is stored is "
            f"not what was set. {words}")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, casing: str = STONE,
        write: bool = False, name: str = "ram",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a RAM on ``casing``, its local ``(0, 0, 0)`` in
    the column ``(x, z)``: ``lamp_switch.lay`` with ``Ram(casing=casing)``,
    made once the world and the name are checked, the label ``"ram"``, the
    rule's :attr:`~Ram.DOORSTEP` and, right after its result is described,
    :func:`use`'s line, every other argument handed on. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal with nothing saved."""
    made = []

    def rule() -> Ram:
        made.append(Ram(casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=Ram.DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the rule's local (0, 0, 0), the "
                             "back end of the high bit's data bus")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side the player stands on; south by "
                             "default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the address strip on the "
                             "other side")
    parser.add_argument("--casing", default=STONE,
                        help="the block of every casing cell, which must "
                             "conduct")
    parser.add_argument("--name", default=LABEL,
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
