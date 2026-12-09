"""Lay a book key -- a bookshelf door that stands open only while the
lectern in the room is open at its key page, the key a second lectern
hidden behind the face -- the guarded way.

    python examples/book_key.py <world> --at X Z            # a dry run
    python examples/book_key.py <world> --at X Z --write
    python examples/book_key.py <world> --at X Z --lamp     # the lock alone
    python -m heaton_voxel worksite rollback <world> book-key

``--at X Z`` is the column of the door's opening, and ``--y`` the floor
block there, by default the ground there -- which, once the door stands, is
its sill, so a second session over a door laid before names its floor with
``--y``. ``--facing`` and ``--mirrored`` turn the door as a ``Frame`` does:
designed facing south, the face runs east and west with the room on its
north side, the dial lectern stands in the room five blocks west of the
opening, read through the face, and the lock's comparators and the key
lectern run south behind the face. ``--face`` names the block of the face,
``--leaf`` the block of the two leaves its pistons push across the back of
the opening, ``minecraft:bookshelf`` both by default, and ``--casing`` the
block of the lock, its floor and the sill, ``minecraft:stone`` by default.
A player turns the dial's page from the floor block in front of it, and
comes to it from the block one further: the doorstep.

``--lamp`` lays the lock alone, a torch and a lamp on its output lit only
at the key page, in the same frame: ``--at`` is then where the door's
opening would stand, three blocks east of the lock. There is no ``--key``:
the book holds 15 pages, the key is page 8 of them as the book's screen
shows it, and that door -- the key in its layout -- is the one door the
game has run, at every hash class and seamed residue since it holds dust
and pistons; another key waits on a run of its own. The dial is written open at
the key page, so the door is written open and the lamp lit, at rest.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the door and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
the walk from the doorstep to the dial and back among them -- the
aftercare, the checks, and only then the save. The writer does not judge
the net from the dial to the door's two pistons, either of which may
travel as the circuit settles, so the door is written only where the game
has run its layout, at ``run``; the lamp's net it judges, and the lamp at
the key page is the game's too. A dry run keeps even its snapshot out of
the world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites`` and
the machine's name, ``book-key`` by default, refused where it would not be
one plain name on every system.

Right after its result the session walks the passage the door is laid for
(``BookKey.passage``) over a fresh read of the world with the plan laid
over it, in the opening's one column alone: open, a walk from two blocks
before the face must reach the block behind the leaves' cells and come
back with no jump, and shut it must not, jump or not. Where it does not
hold the session is refused as the writer refuses one, nothing saved;
where it holds, the session says where the dial is, what turning its page
does and when -- by the arithmetic, the door shut 8 game ticks after a page
turned up past the key and 16 after one turned down, which no run shows,
since no step of the game's test server turns a page -- and what the door
is honest about. A lamp has no passage, so nothing is walked but the
writer's walk to its dial.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a face, a leaf or a casing the door
cannot be made of, one the game has not run, or a passage that does not
hold, among them -- with the reason on stderr.

The door holds dust and pistons, whose updates the game takes in an order
the site's position fixes, so the first line names the site's hash class
and, at a site whose footprint crosses a hash seam, how far to move it
onto one a verdict can cover; the writer's refusal of such a site names
the same shifts. The lamp holds neither, and its first line says a verdict
of it covers every site.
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

from heaton_voxel.craft.build.machines.bookkey import BookKey  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the dial's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (-5, -1, -3)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "book key"

#: The sample's face, leaf and casing.
BOOKSHELF = "minecraft:bookshelf"
STONE = "minecraft:stone"

#: How long after a page turn the door shuts, in game ticks, by the
#: arithmetic (``BookKey``'s docstring): the output block X lights 4 ticks
#: after a page turned up past the key, through the dial's reader and the
#: subtracting comparator, and 12 after one turned down, round the four
#: relays of the west; the door is shut 4 ticks after X. Turned back to the
#: key, it opens as long after.
UP, DOWN = 8, 16
#: How long after a page turn X is powered, which puts out the lamp's
#: torch and so its lamp.
X_UP, X_DOWN = 4, 12


def _span(cells) -> str:
    """The box of world ``cells``, ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def _key_page(rule) -> str:
    """The key as the book's own screen shows it: ``page 8 of 15``."""
    return f"page {rule.key + 1} of {rule.pages}"


def use(placed, world, rule, *, name: str | None = None,
        dimension: str | None = None) -> str:
    """How the placed rule is used, said right after its result: for a
    door, the passage it is laid for, then where the dial is, what turning
    its page does and when, and what the door is honest about; for a lamp,
    where its lamp and its lecterns are and what turning the page does.

    ``rule`` is the :class:`BookKey` that ``placed`` is a turn of. A door's
    :meth:`~BookKey.passage` walks it over a fresh read of the world at
    ``world`` with the plan laid over it, so it reads the same before the
    door is saved and after. Where the passage does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved. A lamp
    reads no world. The ticks it names are the arithmetic's
    (:data:`UP`, :data:`DOWN`, :data:`X_UP`, :data:`X_DOWN`)."""
    cell = placed.world_cell
    dial = cell(BookKey.DIAL)
    stand = cell(BookKey.DIAL_STAND)
    key = cell(BookKey.KEY)
    page = _key_page(rule)
    waits = ("another key waits on a run of its own, since the key is in "
             "the layout and the game has run this one alone")
    if rule.opens == "lamp":
        return (f"the lamp at {cell(BookKey.LAMP)} is lit: the dial lectern "
                f"at {dial} and the key lectern at {key} are both open at "
                f"{page}, as the book's screen shows it; turn the dial's "
                f"page, standing on {stand}, and the lamp goes dark; turn it "
                f"back to page {rule.key + 1} and it lights again; by the "
                f"arithmetic the block under the torch is powered {X_UP} game "
                f"ticks after a page turned up past the key and {X_DOWN} "
                f"after one turned down, and the torch and the lamp go out "
                f"after it, which no run shows, since no step of the game's "
                f"test server turns a page; it is the lock and a lamp, with "
                f"power out at the lamp's cell, not a door; {waits}")
    save = MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))
    faults = rule.passage(placed, save, dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)
    homes = _span([cell(local) for local in BookKey.HOMES.values()])
    sweep = _span([cell(local) for local in BookKey.SWEEP])
    opening = _span([cell(local) for local in BookKey.OPENING])
    return (f"the door stands open: its dial lectern at {dial} is open at "
            f"its key, {page} as the book's screen shows it; turn the page, "
            f"standing on {stand}, and two sticky pistons push its leaves "
            f"from {homes} into {sweep}, across the back of the opening at "
            f"{opening}, shutting it, {UP} game ticks after a page turned up "
            f"past the key and {DOWN} after one turned down, by the "
            f"arithmetic, which no run shows, since no step of the game's "
            f"test server turns a page; turn it back to page {rule.key + 1} "
            f"and it opens as long after; open, a walk passes from "
            f"{cell(BookKey.NEAR)} to {cell(BookKey.FAR)} and back with no "
            f"jump; shut, it does not pass, jump or not; the key is a second "
            f"lectern at {key}, behind the face, holding the same book open "
            f"at {page}: any book that reads the same as the key opens the "
            f"door, and taking the dial's book out shuts it; {waits}; shut, "
            f"it is a niche one block deep in the face, not flush")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, lamp: bool = False,
        casing: str = STONE, face: str = BOOKSHELF, leaf: str = BOOKSHELF,
        write: bool = False, name: str = "book-key",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a book key of ``face`` and ``casing`` -- a door
    whose leaves are ``leaf``, or with ``lamp`` the lock and a lamp, which
    has no leaf -- its opening in the column ``(x, z)``:
    ``lamp_switch.lay`` with ``BookKey("door", casing=casing, face=face,
    leaf=leaf)`` or ``BookKey("lamp", casing=casing, face=face)``, 15 pages
    and the key at page 7 as the game counts them, made once the world and
    the name are checked, the label ``"book key"``, the player's
    :data:`DOORSTEP` and, right after its result is described,
    :func:`use`'s line -- the door's passage walked -- every other
    argument handed on. What it says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a
    ``Refused`` -- the writer's, or :func:`use`'s for a passage that does
    not hold -- with nothing saved."""
    made = []

    def rule() -> BookKey:
        if lamp:
            made.append(BookKey("lamp", casing=casing, face=face))
        else:
            made.append(BookKey("door", casing=casing, face=face, leaf=leaf))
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
                        help="the column of the door's opening")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side away from the room; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the dial and the lock on the "
                             "other side of the opening")
    parser.add_argument("--lamp", action="store_true",
                        help="lay the lock alone, a lamp lit only at the key "
                             "page, not the door")
    parser.add_argument("--face", default=BOOKSHELF,
                        help="the block of the face round the opening")
    parser.add_argument("--leaf", default=BOOKSHELF,
                        help="the block the pistons push behind the opening")
    parser.add_argument("--casing", default=STONE,
                        help="the block of the lock, its floor and the sill")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, lamp=args.lamp, casing=args.casing,
        face=args.face, leaf=args.leaf, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
