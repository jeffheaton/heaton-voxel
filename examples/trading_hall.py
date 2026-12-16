"""Lay a villager trading hall -- a row of stalls one cell wide, each a
villager walled in behind its workstation, the cell over the workstation
open as its trading window -- the guarded way.

    python examples/trading_hall.py <world> --at X Z            # a dry run
    python examples/trading_hall.py <world> --at X Z --write
    python examples/trading_hall.py <world> --at X Z \\
        --professions librarian librarian librarian librarian librarian
    python -m heaton_voxel worksite rollback <world> trading-hall

``--at X Z`` is the column of the aisle's west end and ``--y`` the floor
block under it, by default the ground there: the hall stands on the ground
as it is, its floor course at ``--y``. ``--facing`` and ``--mirrored``
turn the hall as a ``Frame`` does: designed facing south, the aisle runs
east from ``--at`` and the stalls stand south of it, a player walking the
aisle and trading through each window.

``--professions`` names the stalls, one word a stall, west to east, each
one of the twelve ``TradingHall.PROFESSIONS`` (librarian, farmer,
fletcher, cartographer, toolsmith, mason, shepherd, weaponsmith,
leatherworker, fisherman, armorer, butcher), 24 at most; left out, the
twelve, one stall of each. No cleric: the rule refuses it. ``--casing`` is
the block every wall, roof and floor cell is, ``minecraft:stone`` by
default, and ``--type`` the villagers' type, one of the seven the game
gives a villager, ``plains`` by default.

Which proof it is written at is decided from the arguments, before
anything is laid:

* the halls the game has run, on stone with plains villagers -- librarian
  rows of 1, 2, 3 and 8, the mixed three (librarian, farmer, fletcher) and
  the twelve -- at the writer's default proof, which is ``run`` there;
* a librarian row of any other length, on stone with plains villagers, at
  the writer's default proof too, which is ``tiled`` there, on the row of
  one stall the game has run;
* any other hall, casing or type at ``proof="static"``, which this
  example passes itself and says in its first line: written on the static
  checks alone, whether each villager takes its stall's profession not
  judged -- **unless it holds a librarian, a farmer or a leatherworker**
  (``TradingHall.run_only``, which covers ``TradingHall.RUN_ONLY`` and
  ``TradingHall.NO_NET``). The writer refuses each such hall at
  ``proof="static"`` -- the signal model has no rest rule for a farmer's
  composter or a leatherworker's cauldron, and a librarian's lectern is a
  signal source in a hall that declares no net -- so this example refuses
  it first, before anything is laid, exit 2 and nothing written, in the
  rule's own words (``TradingHall.describe``), naming the halls written
  with what it holds in them. So another ``--casing`` or ``--type`` is
  written only for a hall holding none of the three: with the twelve, the
  default, either is refused.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the hall and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves -- the aftercare, the checks, and only then the save. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name, ``trading-hall``
by default, refused where it would not be one plain name on every system.

Right after its result the session says which way the aisle runs, in the
compass words of the hall as it is placed, and the floor cells walked from
its first end to its last, where to step into it, which side of it the
stalls stand on and where the first and the last window stand; and then the rule's own words (``TradingHall.describe``): trade
through the window over each workstation; each villager takes its job
within seconds of the chunk loading; a hall is a village to the game, so
light the ground round it and expect a siege or a raid; a baby zombie fits
through a trading window; there are no beds, so no golem and no children.

A second session over a hall laid before, at the same ``--at``, finds
every cell standing and every villager in its stall, and writes none: the
aisle is open to the sky, so the ground at its west end is still the
hall's floor. Name ``--y`` all the same -- the low corner of the box the
first session's first line printed -- wherever something has since been
built over that end of the aisle, since the column reader stands on a roof
as on a hill.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
example, the rule or the writer refused or something failed -- a word that
is none of the twelve, a casing or a type the rule refuses, a hall the
game has not run holding a librarian, a farmer or a leatherworker, or a
site the verdicts do not cover, among them -- with the reason on stderr.

The hall holds neither dust nor a piston, so a verdict of it covers every
site, and the first line says so. Nothing here spells an entity's or a
profession's id: a profession is its word, as the rule takes it.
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

from heaton_voxel.craft.build.machines.halls import TradingHall  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "trading hall"

#: The casing a hall is laid on unless ``--casing`` says otherwise.
CASING = "minecraft:stone"

#: The villagers' type unless ``--type`` says otherwise.
TYPE = "plains"

#: What the first line says of a hall written at ``proof="static"``.
STATIC = ("a hall, casing or type other than the samples is a layout the "
          "game has not run, so it is written at proof='static', on the "
          "static checks alone: whether each villager takes its stall's "
          "profession, what it offers and what comes for it are not judged")

#: What a compass step from the aisle to a window is called.
_COMPASS = {(0, -1): "north", (0, 1): "south", (-1, 0): "west",
            (1, 0): "east"}


def make(professions=None, casing: str = CASING,
         type: str = TYPE) -> TradingHall:  # noqa: A002 -- the game's word
    """The rule a session lays: a :class:`TradingHall` of ``professions``
    -- the twelve, one stall of each, where None -- on ``casing``, its
    villagers of ``type``. What the rule refuses it refuses, in its own
    words."""
    words = TradingHall.TWELVE if professions is None else professions
    return TradingHall(tuple(words), casing=casing, type=type)


def sample(rule: TradingHall) -> bool:
    """Whether ``rule`` is a hall the game has run: one of
    :attr:`TradingHall.SAMPLES` on stone with plains villagers."""
    return (rule.professions in TradingHall.SAMPLES
            and rule == TradingHall(rule.professions))


def tiled(rule: TradingHall) -> bool:
    """Whether ``rule`` is a librarian row the game has not run, on stone
    with plains villagers: written at the writer's default proof, which is
    ``tiled`` there, on the rows the game has run."""
    words = rule.professions
    return (set(words) == {"librarian"} and not sample(rule)
            and rule == TradingHall(words))


def trusted(rule: TradingHall) -> bool:
    """Whether ``rule`` is written at the writer's default proof: a sample
    (:func:`sample`) or a librarian row on stone with plains villagers
    (:func:`tiled`). Any other hall is written at ``proof="static"``, or
    refused by :func:`refusal`."""
    return sample(rule) or tiled(rule)


def refusal(rule: TradingHall) -> str | None:
    """Why ``rule`` is refused before anything is laid, or None: a hall
    that is not :func:`trusted` and holds a librarian, a farmer or a
    leatherworker (:attr:`TradingHall.run_only`), which the writer refuses
    at ``proof="static"`` every time. Said in the rule's own words -- the
    lines of :meth:`TradingHall.describe` that say why this hall's
    professions are held to what the game has run -- after the halls that
    are written with what it holds in them, each sample named only where
    it holds one of those words."""
    held = rule.run_only
    if trusted(rule) or not held:
        return None
    rows = _listed([str(n) for n in TradingHall.ROWS], "and")
    halls = []
    if "librarian" in held:
        halls.append(f"librarian rows of {rows} stalls, or of any other "
                     f"length at tiled")
    if any(word in TradingHall.MIXED for word in held):
        halls.append(f"the mixed three, {', '.join(TradingHall.MIXED)}")
    halls.append("the twelve, one stall of each")
    if len(halls) > 1:
        halls[-1] = "and " + halls[-1]
    why = [line for line in rule.describe().splitlines()
           if line.startswith("This hall holds")]
    kinds = [f"a {word}" for word in held]
    return (f"{LABEL} of {', '.join(rule.professions)} on {rule.casing} "
            f"with {_bare(rule.type)} villagers is none the game has run, "
            f"and it holds {_listed(kinds, 'and')}, which the writer "
            f"refuses at proof='static'. The halls written with "
            f"{_listed(kinds, 'or')} in them, on {CASING} with {TYPE} "
            f"villagers: {'; '.join(halls)}. " + " ".join(why))


def _listed(words, last: str) -> str:
    """``words`` joined with commas and one ``last`` before the last:
    ``a, b and c``."""
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} {last} {words[-1]}"


def _bare(name: str) -> str:
    """``name`` without its namespace, as the halls' own words say a
    type: ``minecraft:plains`` is ``plains``."""
    return name.split(":", 1)[-1]


def _side(placed, rule: TradingHall) -> str:
    """The compass side of the aisle the stalls stand on, in ``placed``'s
    frame."""
    x = rule.windows[0][0]
    window = placed.world_cell(rule.windows[0])
    aisle = placed.world_cell((x, 1, 0))
    return _COMPASS[(window[0] - aisle[0], window[2] - aisle[2])]


def _heading(start, end) -> str:
    """The compass word of the straight run from ``start`` to ``end``,
    two world cells on one row."""
    dx, dz = end[0] - start[0], end[2] - start[2]
    return _COMPASS[((dx > 0) - (dx < 0), (dz > 0) - (dz < 0))]


def use(placed, rule: TradingHall) -> str:
    """How the placed hall is worked, said right after its result: which
    way ``rule``'s aisle -- the :class:`TradingHall` that ``placed`` is a
    turn of -- runs and the floor cells walked from its first end to its
    last, the aisle two cells high, where to step into it, which side of
    it the stalls stand on, where the first and the last window stand, in
    the compass words of the hall as placed (``describe`` names none,
    since they are the frame's); then the rule's own words,
    :meth:`TradingHall.describe`'s sentences on one line."""
    first_end, last_end = rule.aisle
    low = placed.world_cell(first_end)
    high = placed.world_cell((last_end[0], first_end[1], last_end[2]))
    door = placed.world_cell(TradingHall.DOORSTEP)
    windows = [placed.world_cell(cell) for cell in rule.windows]
    if len(windows) == 1:
        where = f"its one window is at {windows[0]}"
    else:
        where = (f"the first window is at {windows[0]} and the last at "
                 f"{windows[-1]}")
    return (f"the aisle runs {_heading(low, high)} from {low} to {high}, "
            f"two cells high: step in from {door}, "
            f"the stalls standing {_side(placed, rule)} of it, and trade "
            f"through the window over each workstation; {where}. "
            + " ".join(rule.describe().splitlines()))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, professions=None,
        casing: str = CASING, type: str = TYPE,  # noqa: A002
        write: bool = False, name: str = "trading-hall",
        dimension: str | None = None, out=print) -> dict:
    """One session laying a trading hall, the aisle's west end in the
    column ``(x, z)``: ``lamp_switch.lay`` with :func:`make` of
    ``professions``, ``casing`` and ``type``, made once the world and the
    name are checked, the label ``"trading hall"``, the rule's doorstep
    and, right after its result is described, :func:`use`'s line, every
    other argument handed on. A hall :func:`trusted` is written at the
    writer's default proof, which is ``run`` for a sample and ``tiled`` for
    a librarian row of another length; any other at ``proof="static"``,
    the first line saying so (:data:`STATIC`) -- but a hall
    :func:`refusal` names is refused as it is made, before anything is
    opened, an ``NBTError`` naming why, and nothing written. What it says,
    returns and raises is ``lay``'s: ``{"result", "report", "problems",
    "saved", "diff"}``, or a refusal -- the writer's, the rule's or this
    example's -- with nothing written."""
    made = []

    def rule() -> TradingHall:
        hall = make(professions, casing, type)
        why = refusal(hall)
        if why is not None:
            raise NBTError(why)
        made.append(hall)
        return hall

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the hall stands; a hall written
        # at static says there that it is.
        if not said:
            said.append(line)
            if made and not trusted(made[-1]):
                line = f"{line}; {STATIC}"
        out(line)

    def proof() -> dict:
        # The rule is made inside lay, after the world and the name are
        # checked; which proof it is written at is decided here from the
        # arguments alone, by the same value the rule will be. A hall
        # refusal names never reaches the writer.
        try:
            given = make(professions, casing, type)
        except (TypeError, ValueError, NBTError):
            return {}   # refused inside lay, in its own words
        return {} if trusted(given) else {"proof": "static"}

    return lay(world, rule, x, z, label=LABEL,
               doorstep=TradingHall.DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first,
               then=lambda placed: use(placed, made[-1]), **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the aisle's west end")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the hall faces; south by default, "
                             "the aisle running east and the stalls south "
                             "of it")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the aisle running the other "
                             "way")
    parser.add_argument("--professions", nargs="+", default=None,
                        metavar="WORD",
                        help="one word a stall, west to east, each one of "
                             f"{', '.join(TradingHall.PROFESSIONS)}; the "
                             f"twelve by default")
    parser.add_argument("--casing", default=CASING,
                        help="the block the walls, roof and floor are; "
                             "minecraft:stone by default. Another is "
                             "written, at proof='static', only for a hall "
                             "holding no librarian, farmer or "
                             "leatherworker, so with the twelve it is "
                             "refused")
    parser.add_argument("--type", default=TYPE,
                        help="the villagers' type; plains by default. "
                             "Another is written, at proof='static', only "
                             "for a hall holding no librarian, farmer or "
                             "leatherworker, so with the twelve it is "
                             "refused")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, professions=args.professions,
        casing=args.casing, type=args.type, write=args.write,
        name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
