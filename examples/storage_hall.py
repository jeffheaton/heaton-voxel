"""Lay a storage hall -- a chest minecart run along a raised track onto an
item sorter's intake, its load sorted into a chest a kind and the rest into
an overflow chest, the cart coming home once it is empty -- the guarded
way.

    python examples/storage_hall.py <world> --at X Z            # a dry run
    python examples/storage_hall.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> storage-hall

``--at X Z`` is the column of the first bay's filter hopper, the sorter's
``(0, 0, 0)``, and ``--y`` the floor block there, by default the ground
there. ``--facing`` and ``--mirrored`` turn the hall as a ``Frame`` does:
designed facing south, its stream runs east from the intake over each
bay's filter to the overflow chest, its chests stand on the north side
under an item frame showing each bay's kind, and its track runs north
from the intake on a deck four over the floor, a stone button on each end
block's outer face. ``--kinds`` names the item each bay sorts, one bay a
kind, in stream order: the three the catalog's samples sort
(``ItemSorter.SAMPLE``) by default. The game ran halls of the first one,
two and three of them; any other hall of kinds that stack to 64 is written
at ``equivalent`` where it is one, two or three bays of other kinds -- a
single bay of diamonds, or the sample's three in another order -- and at
``tiled`` where it is longer, its proof saying which. ``--casing`` names
the block of every casing cell, ``minecraft:stone`` by default; it must
carry a signal and hold a wall torch, and only stone has been run in the
game, so any other casing is refused here until a verdict for it is
recorded: the writer's refusal offers ``proof="static"``, which this
example does not pass, and which writes no hall -- a button is a source no
rule throws.

The cart is written loaded, holding 16, 8 and 3 of the sorter's three
sample kinds and 3 strays, whatever the bays: a load item with no bay goes
to the overflow chest, and a bay whose kind is not in the load gains
nothing from it. What is put in the cart afterwards is the owner's.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the hall and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, a cart found resting in either stop left as it stands and one
written at the home stop where the track holds none -- the aftercare, the
checks, and only then the save. A dry run keeps even its snapshot out of
the world, and a write that saves nothing takes back the snapshot it took.
``--name`` is the worksite's directory under the world's ``worksites`` and
the machine's name, ``storage-hall`` by default, refused where it would not
be one plain name on every system. A player comes to the buttons from the
floor block one beyond the home button's stand: the doorstep.

Right after its result the session says, by their world cells, each bay's
chest and the kind it takes, the overflow chest, both stops, which button
sends the cart from each and where to stand to press it; what each bay
keeps, written with it, to be left there -- 42 of its kind, 41 in its
filter hopper and one in the locked gate hopper under it, and four sticks
named ``filter`` in its filter; the floor a second session names as
``--y``; each chunk border the result names; and then the rule's own words
on working it (``StorageHall.use``).

A second session over a hall laid before names ``--y``, the low corner of
the box the first session's first line printed: once the hall stands, the
ground at ``--at`` is the top of its first bay. It finds every cell standing
and the cart resting in either stop and writes none; what the chests and
the cart hold by then is play, left as it stands.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a kind the sorter cannot sort, a
casing the hall cannot be made of or one the game's verdicts do not cover,
a cart found mid-trip, among them -- with the reason on stderr.

The hall holds dust, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover. Nothing here spells an entity's id: the cart is the
rule's.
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

from heaton_voxel.craft.build.machines import stock  # noqa: E402
from heaton_voxel.craft.build.machines.itemways import (  # noqa: E402
    ItemSorter)
from heaton_voxel.craft.build.machines.storage import (  # noqa: E402
    StorageHall)
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "storage hall"

#: The casing a hall is laid on unless ``--casing`` says otherwise.
CASING = "minecraft:stone"

#: The kinds its bays sort unless ``--kinds`` says otherwise: the sorter's
#: sample's three.
KINDS = ItemSorter.SAMPLE

#: The doorstep: the floor block one beyond the home button's stand, local
#: (across, up, out), designed facing south -- the walk to both buttons'
#: stands starts there.
DOORSTEP = (StorageHall.HOME_STAND[0], StorageHall.HOME_STAND[1],
            StorageHall.HOME_STAND[2] - 1)


def kept(placed, rule) -> tuple:
    """``(kind, gate, sticks)`` a bay keeps, read off its first bay's filter
    and gate as the rule writes them: how many of its kind its filter
    holds, how many its gate holds, and how many sticks named ``filter``
    the filter holds."""
    held = placed.block_entities
    kind, *rest = (stack for _, stack in held[rule.filters[0]].items)
    sticks = sum(stack.count for stack in rest
                 if stack.item == stock.FILTER
                 and stack.name == ItemSorter.FILTER_NAME)
    gate = sum(stack.count for _, stack in held[rule.gates[0]].items)
    return kind.count, gate, sticks


def use(placed, rule, result) -> str:
    """How the placed hall is worked, said right after ``result``, the
    writer's: each bay's chest and the kind it takes, and the overflow
    chest, by their world cells; both stops, which button sends the cart
    from each and where to stand to press it (each port's stand); what
    each bay keeps, read off its first bay (:func:`kept`), to be left
    there; the floor a second session names as ``--y``, the low y of the
    box; each chunk border ``result`` names, in the writer's own words;
    then :meth:`StorageHall.use`. ``rule`` is the :class:`StorageHall`
    that ``placed`` is a turn of."""
    cell = placed.world_cell
    ports = placed.world_ports()
    away, home = ports["send_away"], ports["send_home"]
    bays = ", ".join(f"{kind} into the chest at {cell(chest)}"
                     for kind, chest in zip(rule.kinds, rule.chests))
    held, gate, sticks = kept(placed, rule)
    floor = placed.box()[0][1]
    said = (f"the cart rests loaded at the home stop, {cell(rule.HOME)}, and "
            f"the far stop is {cell(rule.FAR)}, its rail on the sorter's "
            f"intake: standing on {away.stand}, press the button at "
            f"{away.cell} to send it away, and it comes home on its own once "
            f"the intake has passed the last of its load; an empty cart sent "
            f"out stays at the far stop, and standing on {home.stand}, the "
            f"button at {home.cell} sends it home; its bays sort {bays}, and "
            f"everything else goes into the overflow chest at "
            f"{cell(rule.overflow)}; each bay keeps {held + gate} of its "
            f"kind, {held} in its filter hopper and {gate} in the locked gate "
            f"hopper under it, and {sticks} {stock.FILTER} named "
            f"{ItemSorter.FILTER_NAME!r} in its filter, all written with it: "
            f"leave them there; a second session over this hall names --y "
            f"{floor}, the low corner of the box the first line printed, "
            f"since once it stands the ground here is the top of its first "
            f"bay")
    return "; ".join([said] + crossings(result)) + ". " + rule.use()


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, kinds=KINDS,
        casing: str = CASING, write: bool = False,
        name: str = "storage-hall", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a storage hall of ``kinds`` on ``casing``, its
    first bay's filter in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``StorageHall(kinds, casing=casing)``, made once the world and the name
    are checked, the label ``"storage hall"``, the :data:`DOORSTEP` and,
    right after its result is described, :func:`use`'s line of the placed
    hall and the writer's result, every other argument handed on. What it
    says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or the writer's own ``Refused`` -- or
    the rule's own refusal of its arguments -- with nothing written."""
    made = []

    def rule() -> StorageHall:
        made.append(StorageHall(tuple(kinds), casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then_result=lambda placed, result: use(placed, made[-1],
                                                      result))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the first bay's filter hopper")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default, so name it on a second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the hall faces; south by default, "
                             "the stream running east")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the stream runs the other way")
    parser.add_argument("--kinds", nargs="+", default=list(KINDS),
                        metavar="ITEM",
                        help="the item each bay sorts, in stream order; the "
                             "sorter's sample's three by default")
    parser.add_argument("--casing", default=CASING,
                        help="the block of every casing cell, one that "
                             "carries a signal and holds a wall torch; only "
                             "minecraft:stone has been run in the game")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, kinds=args.kinds, casing=args.casing,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
