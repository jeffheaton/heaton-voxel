"""Lay a combination lock -- a dial frame on the front, a key frame on the
back, and a lamp lit where the two stand at the same turn -- the guarded
way.

    python examples/combination_lock.py <world> --at X Z            # a dry run
    python examples/combination_lock.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> combination-lock

``--at X Z`` is the column of the lock's middle, under its lamp, and
``--y`` the floor block there, by default the ground there: the lock
stands on it, its frames at eye level. ``--facing`` and ``--mirrored``
turn the lock as a ``Frame`` does: designed facing south, the dial hangs
on the north end, five blocks from the middle, facing north, and the key
on the south end, five blocks the other way, facing south, each read by a
comparator through a block of casing. ``--dial`` and ``--key`` are the
eighth turns each frame is written at, 0 to 7, both 0 by default: the
game's verdicts cover a lock written with the two equal at 0, 3 or 7, or
one turn apart either way, and any other pair is ``static``, which the
writer refuses. ``--casing`` names the block of its twenty-one casing
cells, ``minecraft:stone`` by default. A player turns the dial from the
floor block north of it, and comes to the lock from the block one further
north: the doorstep; the key is turned from the floor block south of it,
round the lock.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the lock and four blocks
round it, a protected ring three to four blocks out, the machine written by
``Builder.machine`` -- every check it makes before the first block moves,
the walk from the doorstep to both frames and back among them -- the
aftercare, the checks, and only then the save. Each comparator reading a
frame reads an entity, which the static checks leave unjudged, so the lock
is written only where the game has run its layout, at ``run``. A dry run
keeps even its snapshot out of the world, and a write that saves nothing
takes back the snapshot it took. ``--name`` is the worksite's directory
under the world's ``worksites`` and the machine's name,
``combination-lock`` by default, refused where it would not be one plain
name on every system.

Right after its result the session says where the lamp, the dial and the
key are, how they stand, and how to set the code -- turn the key, then the
dial the same number of clicks -- and what the lock is honest about: it is
written lit where its dial and key agree, as they do by default; the lamp
follows the frames about 14 game ticks behind by the arithmetic, which no
run shows, since no step of the game's test server turns a frame; it is
one tumbler of eight combinations and a lamp, with power out at the lamp,
not a door, and no try lever; and ``verify`` names a frame turned since it
was written. A lock has no passage, so nothing is walked but the writer's
walk to its frames.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a turn that is no whole number from
0 to 7, a pair the game has not run, or a casing the lock cannot be made
of, among them -- with the reason on stderr.

The lock holds no dust and no piston, so a verdict of it covers every site,
and its first line says so.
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

from heaton_voxel.craft.build.machines.locks import (  # noqa: E402
    CombinationLock)
from lamp_switch import exit_status, lay  # noqa: E402

#: The doorstep: the floor block one beyond the dial's stand, local
#: (across, up, out), designed facing south.
DOORSTEP = (0, -1, -7)

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "combination lock"

#: How far behind the frames the lamp follows, in game ticks, by the
#: arithmetic: six comparators and a torch (``CombinationLock``'s
#: docstring).
LAG = 14


def _turns(count: int) -> str:
    return f"{count} turn" if count == 1 else f"{count} turns"


def use(placed, rule) -> str:
    """How the placed lock is used, said right after its result: where its
    lamp, dial and key are and how they stand, how to set the code, and
    what the lock is honest about. ``rule`` is the
    :class:`CombinationLock` that ``placed`` is a turn of."""
    lamp = placed.world_cell(CombinationLock.LAMP)
    dial = placed.world_cell(CombinationLock.DIAL)
    key = placed.world_cell(CombinationLock.KEY)
    dial_stand = placed.world_cell(CombinationLock.DIAL_STAND)
    key_stand = placed.world_cell(CombinationLock.KEY_STAND)
    follows = (f"the lamp follows the frames about {LAG} game ticks behind "
               f"by the arithmetic, which no run shows, since no step of the "
               f"game's test server turns a frame")
    if rule.opens:
        stands = (f"the lamp at {lamp} is lit: the dial at {dial} and the key "
                  f"at {key} both stand at {_turns(rule.dial)}; to set the "
                  f"code, turn the key frame, standing on {key_stand}, and "
                  f"the lamp goes dark; then turn the dial frame, standing on "
                  f"{dial_stand}, the same number of clicks, and it lights "
                  f"again; every other dial position leaves it dark; it is "
                  f"written lit, its dial and key at one turn")
    else:
        clicks = (rule.key - rule.dial) % 8
        stands = (f"the lamp at {lamp} is dark: the dial at {dial} stands at "
                  f"{_turns(rule.dial)} and the key at {key} at "
                  f"{_turns(rule.key)}; turn the dial frame, standing on "
                  f"{dial_stand}, {clicks} "
                  f"{'click' if clicks == 1 else 'clicks'} and it lights; "
                  f"every other dial position leaves it dark; to set another "
                  f"code, turn the key frame, standing on {key_stand}; it is "
                  f"written dark, its dial and key apart")
    return (f"{stands}; {follows}; it is one tumbler of eight combinations "
            f"and a lamp, with power out at the lamp's cell, not a door, and "
            f"no try lever; verify names a frame turned since it was "
            f"written")


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, dial: int = 0,
        key: int = 0, casing: str = "minecraft:stone", write: bool = False,
        name: str = "combination-lock", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a combination lock of ``casing``, its dial at
    ``dial`` turns and its key at ``key``, its middle in the column ``(x,
    z)``: ``lamp_switch.lay`` with ``CombinationLock(dial, key,
    casing=casing)``, made once the world and the name are checked, the
    label ``"combination lock"``, the player's :data:`DOORSTEP` and, right
    after its result is described, :func:`use`'s line, every other
    argument handed on. What it says, returns and raises is ``lay``'s."""
    made = []

    def rule() -> CombinationLock:
        made.append(CombinationLock(dial, key, casing=casing))
        return made[-1]

    return lay(world, rule, x, z, label=LABEL, doorstep=DOORSTEP, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out,
               then=lambda placed: use(placed, made[-1]))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the lock's middle, under its "
                             "lamp")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block there; the ground there by "
                             "default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side the key is on; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: each frame's signal goes the "
                             "other way round")
    parser.add_argument("--dial", type=int, default=0,
                        help="the dial frame's turns, 0 to 7; 0 by default")
    parser.add_argument("--key", type=int, default=0,
                        help="the key frame's turns, 0 to 7; 0 by default")
    parser.add_argument("--casing", default="minecraft:stone",
                        help="the block the comparators and the torch stand "
                             "on")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, dial=args.dial, key=args.key,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
