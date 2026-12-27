"""Lay a mob tower in the sky -- monsters spawn on two dark platforms, a
clock's floods sweep them off the edge, the fall kills them, and what they
drop comes to a chest on the deck -- the guarded way: what it competes with
said first, and a ladder hung up to it from what stands under its deck.

    python examples/mob_tower.py <world> --at X Z --y Y          # a dry run
    python examples/mob_tower.py <world> --at X Z --y Y --write
    python -m heaton_voxel worksite rollback <world> mob-tower

``--at X Z`` is the column of its low corner's hopper, turned by ``--facing``
and ``--mirrored`` as a ``Frame`` does. ``--y`` is the height of its deck,
the floor you stand on, and is required: how high it hangs is the choice
that makes it work, since its 96 cells share the game's tries with every
other dark cell within 128 blocks of you, and once a tower stands the ground
at ``--at`` is its own roof. The session says how many such cells there are
round the post you stand at (:func:`competing`), and past a thousand the
lowest ``--y`` that has none: a finding, never a refusal, read off the world
as it stands, which takes some seconds.

There is no ``--casing``: the static checks judge neither its clock nor its
spawning, so a tower is written only as the game ran it, on stone and at
an interior site; the first line names the site's hash class and, at a
seamed one, how far to move.

Before anything is opened the world is read where the tower would stand, and
where one stands already the session refuses, in its own words, nothing
written:

* its lever on, its clock still running down, or water on a platform or in
  the drop: push the lever back, wait half a minute for the platforms to dry,
  and run it again -- never earthwork, which is what the writer's refusal of
  a wet cell would offer;
* a dispenser holding anything but one water bucket, naming each and what to
  put right: the writer keeps a dispenser as it stands.

It refuses too anything somebody built, or any water, in the ladder's way
up to the deck. Then, inside the worksite and before the machine, it hangs
that ladder on a pier of stone, one block wide, from the first surface under
the deck's own rung; the doorstep is the surface beside its foot, and the
session walks from there up to the deck and back before anything is saved,
and from the deck to the lever and back. That surface is the ground, unless
something stands over the ground there: over a building the ladder comes down
on its roof, and the session says so by block and cell, a finding and never a
refusal, since how you get up there is not walked.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the take-out
and the exit status are that example's; the ladder and its pier are audited,
and read back from the disk, as the machine is. A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes back the
snapshot it took. ``--name`` is the worksite's directory under the world's
``worksites`` and the machine's name, ``mob-tower`` by default, refused where
it would not be one plain name on every system.

A second session over a tower at rest names the same ``--at`` and ``--y`` and
another ``--name``, since under the first one's it finds its own saved build
as drift and is refused; it writes nothing, and leaves the chest and the
hoppers what they hold.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not what
was built, a save left unaccepted beside its snapshot; 2 when the session or
the writer refused or something failed, with the reason on stderr.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import NamedTuple

# Make the modules importable when run from anywhere, and lamp_switch.py,
# beside this file, with them.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import (  # noqa: E402
    facts, holds_fluid, holds_water)
from heaton_voxel.craft.blockinfo import is_natural_ground  # noqa: E402
from heaton_voxel.craft.build import Builder  # noqa: E402
from heaton_voxel.craft.build._common import _takes  # noqa: E402
from heaton_voxel.craft.build.machines.mobtower import MobTower  # noqa: E402
from heaton_voxel.craft.build.machines.standing import played  # noqa: E402
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    BUCKET, WATER_BUCKET)
from heaton_voxel.craft.contents import Contents  # noqa: E402
from heaton_voxel.craft.errors import NoSurface, Refused  # noqa: E402
from heaton_voxel.craft.survey import StepSpace, reachable  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import as_laid, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "mob tower"

#: How many competing cells make a site a poor one: past it the lowest
#: ``--y`` with none is worked out and said, which reads the site again.
POOR = 1000

#: How many of the chunks that could not be read are named one by one.
LISTED = 3

#: The deck's own rung, and the deck block behind it, local: the ladder hangs
#: under the one and its pier stands under the other.
RUNG = (8, -1, 10)
PIER = (8, -1, 9)

#: The columns beside the ladder a doorstep is looked for in, in this order:
#: in front of it, then either side of it, local (across, out).
_BESIDE = ((8, 11), (9, 10), (7, 10))

#: What puts right a tower found at work.
STOP = ("push the lever back, wait half a minute for the platforms to dry, "
        "and run it again")

#: The lines of ``MobTower.describe`` the ``use`` line does not repeat, by how
#: each begins.
_NOT_SAID = ("A mob tower:", "The lever is on the roof", "A flood comes")


class Ladder(NamedTuple):
    """The way up to the deck from the first surface under it."""

    #: ``{cell: BlockState}``, what is written for it, its pier first; empty
    #: where it hangs there already.
    writes: dict
    #: The block it stands over, and its world cell.
    under: str
    foot: tuple
    #: The surface beside its foot, a world cell.
    doorstep: tuple
    #: Whether the step from there onto it is a jump: the ground beside it
    #: stands a block under its foot.
    jump: bool


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def _refused(fault: str, faults=None):
    """The session's own refusal: raised before anything is written."""
    return Refused(f"{fault}. Nothing was written", faults=faults or [fault])


def competing(save, rule: MobTower, placed, *,
              dimension: str | None = None) -> list[str]:
    """What else is dark round the post of ``placed``, a turn of ``rule``,
    in ``save``, as lines to print, a finding and never a refusal:

    * how many cells ``rule.competition`` counts and the highest of them;
    * past :data:`POOR`, that the site is a poor one and the lowest
      ``--y`` with none: one under ``rule.clear_height``, the height of a
      player's feet, since they stand on the deck, which is the floor
      ``--y`` names -- or that the tower does not fit under the world's top
      there;
    * where any chunk round the post could not be read, how many and the
      first :data:`LISTED`, since what spawns there is not counted, and so
      a count of none, or a lowest ``--y``, is only of the chunks read."""
    post = placed.world_cell(rule.POST)
    found = rule.competition(save, post, dimension=dimension)
    said = (f"competition: {found.count:,} other "
            f"{'cell' if found.count == 1 else 'cells'} a monster may spawn "
            f"in within 128 blocks of the post at {post}")
    if found.highest is not None:
        said += f", the highest at {tuple(found.highest[:3])}"
    lines = [said]
    if found.count > POOR:
        floor = rule.clear_height(save, post, dimension=dimension) - 1
        top = placed.box()[1][1] + floor - (post[1] - 1)
        ceiling = save.dimension(dimension).section_range()[1] * 16 + 15
        poor = (f"a poor site: over {POOR:,} cells take most of the tries "
                f"the game makes")
        if top > ceiling:
            lines.append(f"{poor}, and no --y here has none: it would be "
                         f"{floor}, the tower's top then at y {top}, over "
                         f"the world's at {ceiling}; try another --at")
        else:
            lines.append(f"{poor}; the lowest --y here with none is {floor}")
    if found.unread:
        named = ", ".join(map(str, found.unread[:LISTED]))
        more = len(found.unread) - LISTED
        if more > 0:
            named += f" and {more:,} more"
        lines.append(f"not counted: {len(found.unread):,} "
                     f"{'chunk' if len(found.unread) == 1 else 'chunks'} "
                     f"round the post never generated, or only partly, and "
                     f"what will spawn there is not known: {named}")
    return lines


def refuse_at_work(save, placed, rule, *, dimension: str | None = None
                   ) -> bool:
    """Whether a tower stands where ``placed``, a turn of ``rule``, would --
    any of its dispensers or its lever in its cell -- once it is known to be
    at rest; a :class:`~heaton_voxel.craft.errors.Refused` in the session's
    own words where it is not: its lever on, water in the platforms or the
    drop, or its clock not yet run down, all put right one way
    (:data:`STOP`); and, over a dry tower, each dispenser that holds anything
    but one water bucket."""
    planned = placed.world_cells()
    lever = placed.world_cell(rule.LEVER)

    def at(cell):
        return save.get_block(*cell, dimension=dimension)

    dispensers = [cell for cell in map(placed.world_cell, rule.dispensers)
                  if as_laid(at(cell), planned[cell])]
    on = at(lever)
    levered = as_laid(on, planned[lever])
    if not dispensers and not levered:
        return False
    if levered and on.canonical().properties["powered"] == "true":
        raise _refused(f"the lever at {lever} is on: {STOP}")
    for cell in placed.world_volume():
        state = at(cell)
        if state is not None and holds_water(state.name, state.properties):
            raise _refused(f"water stands at {cell}, where this tower's "
                           f"platforms and its drop are dry at rest: {STOP}")
    for cell, want in planned.items():
        found = at(cell)
        if as_laid(found, want) and any(
                found.canonical().properties.get(key)
                != want.canonical().properties.get(key)
                for key in played(want.name)):
            raise _refused(f"{want.name} at {cell} is not at rest, so the "
                           f"tower's clock is still running down: {STOP}")
    view = PlanView.over(save, dimension=dimension)
    wrong = [f"the dispenser at {cell} holds {holds}" for cell, holds in
             ((cell, _held(view, cell)) for cell in dispensers)
             if holds is not None]
    if wrong:
        raise _refused(f"{', '.join(wrong)}, where the rule keeps one water "
                       f"bucket: leave exactly one water bucket in each and "
                       f"run it again", wrong)
    return True


def _held(view, cell) -> str | None:
    """What the dispenser at ``cell`` holds, said, where it is anything but
    exactly one water bucket; None where it is that."""
    tag = view.block_entity(cell)
    if tag is None:
        return "nothing, no block entity being stored with it"
    try:
        held = Contents.read(tag, view.chunk_version(cell))
    except NBTError:
        return "what does not read here"
    if held.raw:
        return "what does not read here"
    if held.count() == 1 and held.count(WATER_BUCKET) == 1:
        return None
    if held.count() == 1 and held.count(BUCKET) == 1:
        return "an empty bucket, its water gone"
    return "nothing" if not held.count() else held.describe()


def _molten(found) -> bool:
    """Whether a column's probe stands on lava, which the column reader
    reads as a surface."""
    return holds_fluid(found.block.name, found.block.properties)


def read_ladder(save, placed, rule, *, dimension: str | None = None
                ) -> Ladder:
    """The ladder up to the deck of ``placed``, a turn of ``rule``, planned
    over ``save`` and not written.

    Its ground is the first surface under the deck's own rung, read down from
    it past whatever rungs hang there, so it is the same before the tower
    stands and after -- a roof as much as a hill, which :func:`stands_on`
    says. Rungs that hang already and pier blocks sturdy on every side
    are left; every other cell is written only where nobody built in it, or a
    ``Refused`` names each that somebody did, and any fluid. So is a foot
    with no dry ground beside it within a block of its height."""
    reader = Builder(save, dimension=dimension)
    rung = placed.world_cells()[placed.world_cell(RUNG)]
    x, deck, z = placed.world_cell(RUNG)
    back_x, _, back_z = placed.world_cell(PIER)

    def at(cell):
        return save.get_block(*cell, dimension=dimension)

    foot = deck
    while as_laid(at((x, foot - 1, z)), rung):
        foot -= 1
    try:
        under = reader.probe(x, z, below=foot - 1)
    except NoSurface as why:
        raise _refused(f"no ground to hang the tower's ladder over at x {x}, "
                       f"z {z}: {why}") from why
    if under.wet or _molten(under):
        raise _refused(f"the ladder would stand in "
                       f"{'water' if under.wet else 'lava'}, at "
                       f"{(x, under.waterline, z)}: try another --at")
    ground = under.y
    pier, rungs, faults = {}, {}, []
    for y in range(ground + 1, deck):
        for cell, want, into in (((back_x, y, back_z), rule.casing, pier),
                                 ((x, y, z), rung, rungs)):
            state = at(cell)
            if as_laid(state, want) or (
                    into is pier and state is not None
                    and facts(state.name, state.properties).sturdy == 63):
                continue
            if state is None:
                faults.append(f"{cell}, which cannot be read")
            elif holds_fluid(state.name, state.properties) or (
                    not _takes(state)):
                faults.append(f"{state.name} at {cell}")
            else:
                into[cell] = want
    if faults:
        more = len(faults) - 6
        raise _refused(
            f"in the ladder's way from the ground at {(x, ground, z)} to the "
            f"deck is {', '.join(faults[:6])}"
            f"{f' and {more:,} more' if more > 0 else ''}: move what is "
            f"yours, or try another --at", faults)
    beside = []
    for index, (across, out) in enumerate(_BESIDE):
        side_x, _, side_z = placed.world_cell((across, 0, out))
        try:
            found = reader.probe(side_x, side_z,
                                 below=min(ground + 1, deck - 1))
        except NoSurface:
            continue
        off = found.y - ground
        if not (found.wet or _molten(found)) and abs(off) <= 1:
            # Level first, then a block up, then a block down, a jump.
            beside.append(((0, 1, -1).index(off), index,
                           (side_x, found.y, side_z), off < 0))
    if not beside:
        raise _refused(f"nobody can step onto the tower's ladder at "
                       f"{(x, ground + 1, z)}: no dry ground beside its foot "
                       f"within a block of its height; try another --at")
    _, _, doorstep, jump = min(beside)
    return Ladder({**pier, **rungs}, under.block.name, (x, ground, z),
                  doorstep, jump)


def stands_on(ladder: Ladder) -> str | None:
    """That the ladder comes down on something other than natural ground, by
    its block and cell, a line to print; None where it is ground nobody
    built."""
    if is_natural_ground(ladder.under):
        return None
    return (f"the ladder comes down on {ladder.under} at {ladder.foot}, "
            f"which is not natural ground: on a roof or a platform, the way "
            f"up to it is yours to make, and nothing here walked it")


def climbed(save, placed, rule, ladder: Ladder, *,
            dimension: str | None = None) -> list:
    """Every reason the way up does not hold over ``save``, with the tower
    and its ladder standing in it, ``[]`` where it does: from the doorstep up
    the ladder to the deck where the chest is opened from, and home, in the
    ladder's own columns; with no jump, but for the first step up where the
    ground beside the foot stands under it."""
    corners = [placed.world_cell((8, -1, 9)), placed.world_cell((8, 2, 11)),
               ladder.doorstep]
    low = tuple(min(cell[i] for cell in corners) for i in range(3))
    high = tuple(max(cell[i] for cell in corners) for i in range(3))
    walked = reachable(StepSpace(save, dimension=dimension), ladder.doorstep,
                       low, high, allow_jump=ladder.jump)
    goal = placed.world_cell(rule.LOOT_STAND)
    if goal not in walked.reached:
        return [f"nobody climbs from {ladder.doorstep} to {goal}"]
    if goal in walked.stranded:
        return [f"nobody climbs home from {goal} to {ladder.doorstep}"]
    return []


def use(placed, rule, ladder: Ladder, *, name: str = "mob-tower") -> str:
    """How the placed tower is worked, said right after the writer's result:
    by their world cells the way up, the lever, where to stand and the chest;
    how a second session is asked for; then the rule's own words, less those
    :data:`_NOT_SAID` names."""
    cell = placed.world_cell
    x, deck, z = cell((0, -1, 0))
    under = (rule.POST[0], rule.POST[1] - 1, rule.POST[2])
    words = " ".join(line for line in rule.describe().splitlines()
                     if not line.startswith(_NOT_SAID))
    return (
        f"climb the ladder from {ladder.doorstep} to the deck, and on up it "
        f"to the roof; standing on {cell(rule.LEVER_STAND)}, pull the lever "
        f"at {cell(rule.LEVER)} and leave it on; come back down to the deck "
        f"and stay on {cell(under)}: a flood sweeps both platforms every "
        f"51 seconds, and what the monsters drop comes to the chest at "
        f"{cell(rule.CHEST)}, opened from {cell(rule.LOOT_STAND)} round the "
        f"end of the wall; a second session over this tower names --at {x} "
        f"{z} --y {deck} and another --name -- {name}-again, say -- since "
        f"under {name} it finds its own saved build as drift and is refused, "
        f"and it asks for the lever off and the platforms dry. " + words)


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`MobTower` whose
    ``turned`` it hands on once the world has been read where the turn
    stands, by :func:`refuse_at_work` and :func:`read_ladder`, and its
    ``casing``. ``ladder`` is the way up, once ``turned`` has run."""

    def __init__(self, world, *, dimension: str | None = None):
        self.rule = MobTower()
        self.ladder: Ladder | None = None
        self._world = world
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        placed = self.rule.turned(frame)
        save = _load(self._world)
        refuse_at_work(save, placed, self.rule, dimension=self._dimension)
        self.ladder = read_ladder(save, placed, self.rule,
                                  dimension=self._dimension)
        return placed


def run(world, x: int, z: int, *, y: int, facing: str = "south",
        mirrored: bool = False, write: bool = False,
        name: str = "mob-tower", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a mob tower, its deck at ``y``, its first hopper in
    the column ``(x, z)``: ``lamp_switch.lay`` with :class:`Laid`, whose turn
    refuses a tower at work and a ladder's way somebody built in; a
    ``before`` that says what the site competes with (:func:`competing`) and
    hangs the ladder, saying where it comes down on no natural ground
    (:func:`stands_on`); the doorstep the surface beside its foot; and, right
    after the writer's result, :func:`use`'s line, once :func:`climbed` and
    the rule's own ``passage`` hold. What it says, returns and raises is
    ``lay``'s."""
    made: list = []
    builders: list = []

    def rule() -> Laid:
        made.append(Laid(world, dimension=dimension))
        return made[-1]

    def before(b, placed) -> tuple:
        builders.append(b)
        laid = made[-1]
        for line in competing(b.save, laid.rule, placed,
                              dimension=dimension):
            out(line)
        landed = stands_on(laid.ladder)
        if landed is not None:
            out(landed)
        writes = laid.ladder.writes
        if not writes:
            return ()
        for cell, state in writes.items():
            b.set(*cell, state)
        out(f"a ladder hung from {laid.ladder.doorstep} to the deck at y "
            f"{placed.world_cell(RUNG)[1]}")
        return ((tuple(min(cell[i] for cell in writes) for i in range(3)),
                 tuple(max(cell[i] for cell in writes) for i in range(3))),)

    def doorstep(placed) -> tuple:
        # Worked back to a local cell: placed.world_cell lays a local cell
        # one row over what its frame does.
        across, up, on = placed.frame.local(*made[-1].ladder.doorstep)
        return (across, up - 1, on)

    def then(placed) -> str:
        laid, save = made[-1], builders[-1].save
        faults = (climbed(save, placed, laid.rule, laid.ladder,
                          dimension=dimension)
                  + laid.rule.passage(placed, save, dimension=dimension))
        if faults:
            raise Refused(f"machine {name!r}: the way up it is laid for does "
                          f"not hold -- {'; '.join(faults)}. Nothing was "
                          f"saved", faults)
        return use(placed, laid.rule, laid.ladder, name=name)

    return lay(world, rule, x, z, label=LABEL, doorstep=doorstep, y=y,
               facing=facing, mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=out, then=then, before=before)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the tower's first hopper")
    parser.add_argument("--y", type=int, required=True,
                        help="the height of its deck, the floor you stand "
                             "on: 128 blocks over every dark place, or as "
                             "near it as the site allows")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way its deck looks; south by default")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the ladder and the chest at "
                             "the other end")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
