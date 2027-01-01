"""Lay an arithmetic unit -- two rows of levers setting two numbers, four
levers saying what is done with them, and a row of redstone lamps showing the
answer -- the guarded way.

    python examples/alu.py <world> --at X Z            # a dry run
    python examples/alu.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> alu

``--at X Z`` is the column of the rule's local ``(0, 0, 0)``, the back west
corner of its box, and ``--y`` the floor block under it, by default the ground
there. ``--bits`` is how wide each number is, 1 to ``Alu.MOST``, 8, and 8 by
default. ``--facing`` turns the unit as a ``Frame`` does: designed facing
south, everything a player uses or reads is along its south edge, bit 0 at
the east, the player's right. There is no ``--mirrored``: mirrored, its
numbers read backward. ``--casing`` names the block of every casing cell,
``minecraft:stone`` by default, which must carry a signal. On stone the unit
is written at the writer's default proof; any other casing is a layout the
game has not run, so it is written at ``proof="static"``, on the writer's
static checks, and the first line says so. There is no ``--proof``.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the take-out
and the exit status are that example's. Besides the writer's own walk to every
lever, the session walks ``Alu.passage`` over a fresh read of the world with
the unit laid on it before anything is saved, and refuses where it does not
hold. A dry run keeps even its snapshot out of the world, and a write that
saves nothing takes back the snapshot it took. ``--name`` is the worksite's
directory under the world's ``worksites`` and the machine's name, ``alu`` by
default, refused where it would not be one plain name on every system.

Right after its result the session says, by world cells, where the upper row
of levers is and the lower one, that each lower lever is used from in front of
the upper one of its own bit, the four function levers from the numbers
outward -- ``sub``, ``and``, ``xor``, ``carry`` -- and the lamps; then the
rule's own words, the function table, the settle and the caution about a lever
worked too fast among them; then what a second session names.

A second session over a unit laid before names the same ``--at``, the unit's
own ``--bits``, ``--facing`` and ``--casing``, and another ``--name``, since
under the first one's it finds its own saved build as drift and is refused; it
then writes nothing over the unit that stands. Its levers stand as they were
laid for it, ``carry`` and ``xor`` on and every other off: the writer judges a
standing unit's nets from how its levers stand, and from most other settings
one or two of them show nothing at a lamp, which it would call a fault of the
wiring. So a session over a unit with any other lever setting is refused before
anything is opened, naming each lever to turn back, the wait after it, and that
it is no fault of the unit's. Its ``--y`` is the low corner of
the box the first line printed. No block of the unit stands in the column
``--at`` names, so the ground there is the floor still and a second session may
leave ``--y`` out. One that would lay a unit into the one that stands --
another width, turn or casing, or another floor -- is refused in the session's
own words before anything is opened, naming the ``--y``, ``--bits``,
``--facing`` and ``--casing`` of the unit that stands: the writer would offer
``overwrite=True`` for the first two, and lay every casing cell again for the
third. With no ``--y`` any other unit at that ``--at`` is refused so; with one,
a unit that shares no cell with the one that stands is the writer's to judge,
as one behind it, facing away, is.

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not what
was built, a save left unaccepted beside its snapshot; 2 when the session or
the writer refused or something failed, with the reason on stderr.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter

# Make the modules importable when run from anywhere, and lamp_switch.py,
# beside this file, with them.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

from heaton_voxel.craft.build.machines.alu import Alu  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.craft.geometry import (  # noqa: E402
    COMPASS, Frame, heading_of)
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import exit_status, lay  # noqa: E402

#: The session's label, and so the worksite's default name.
LABEL = "alu"

#: The casing the game runs.
STONE = "minecraft:stone"

#: What the first line ends with on any other casing.
STATIC = ("a casing other than minecraft:stone is a layout the game has not "
          "run, so it is written at proof='static', on the writer's static "
          "checks")

#: The function levers in the order they stand, from the numbers outward.
FUNCTION_LEVERS = ("sub", "and", "xor", "carry")

#: The function levers a unit is laid with on, every other lever off: adding.
LAID_ON = frozenset(("carry", "xor"))

#: How far over and under the ground at ``--at`` a session with no ``--y``
#: looks for the floor of a unit laid before: a unit's six rows, and the two
#: clear blocks the writer wants between it and another.
REACH = 8


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def _slice_cells(rule) -> dict:
    """The lamp and the two levers of ``rule``'s highest bit, and the two
    flags, local cells with their blocks' ids. They stand in the same cells
    at every width, since the unit grows from them toward bit 0."""
    top = rule.bits - 1
    lever, lamp = "minecraft:lever", "minecraft:redstone_lamp"
    return {rule.lamps[f"r{top}"]: lamp, rule.levers[f"a{top}"]: lever,
            rule.levers[f"b{top}"]: lever, rule.lamps["carry"]: lamp,
            rule.lamps["zero"]: lamp}


def _casing_cells() -> tuple:
    """The casing cells a unit of any width has, local: the highest bit's
    slice's and those at its west end, which the unit grows from."""
    one = Alu(1).circuit()
    everywhere = {*one.tiles.unit, *one.tiles.tail}
    return tuple(sorted(cell for cell in one.roles if cell in everywhere))


def _stood_on(save, there, *, dimension: str | None = None):
    """The casing of the unit standing at ``there``, in the rule's own terms:
    what most of its casing cells hold, so that a block somebody swapped in
    one of them is not read as the casing."""
    held_by = Counter()
    for across, up, out in _casing_cells():
        state = save.get_block(*there.cell(across, up + 1, out),
                               dimension=dimension)
        if state is not None:
            held_by[there.unstate(state)] += 1
    (state, _), = held_by.most_common(1)
    try:
        return Alu(1, state).casing
    except (NBTError, TypeError, ValueError):
        return state    # no casing of this rule's: said as it stands


def laid_before(save, frame, *, dimension: str | None = None):
    """The unit that stands at ``frame``'s column already, whatever its
    floor, width, turn and casing: ``(its Frame, its bits, its casing)``, or
    None. Each floor within :data:`REACH` of ``frame``'s is tried, the nearest
    first and ``frame``'s own turn before the others, and a unit known by its
    lamps and its number levers, each by its block alone, since play moves
    their states."""
    x, ground, z = frame.origin

    def stands(there, rule) -> bool:
        for (across, up, out), name in _slice_cells(rule).items():
            # A Frame's origin is the floor block under the local (0, 0, 0).
            state = save.get_block(*there.cell(across, up + 1, out),
                                   dimension=dimension)
            if state is None or state.name != name:
                return False
        return True

    def has(there, rule, bit: int) -> bool:
        across, up, out = rule.lamps[f"r{bit}"]
        state = save.get_block(*there.cell(across, up + 1, out),
                               dimension=dimension)
        return state is not None and state.name == "minecraft:redstone_lamp"

    turns = sorted(COMPASS, key=lambda facing: facing != frame.facing)
    for off in sorted(range(-REACH, REACH + 1), key=abs):
        for facing in turns:
            there = Frame((x, ground + off, z), facing)
            if not stands(there, Alu(1)):
                continue
            # The widest unit every answer lamp of which is there.
            bits = next(bits for bits in range(Alu.MOST, 0, -1)
                        if all(has(there, Alu(bits), bit)
                               for bit in range(bits)))
            return there, bits, _stood_on(save, there, dimension=dimension)
    return None


def moved_levers(save, placed, rule, *, dimension: str | None = None) -> list:
    """The levers of the placed unit that do not stand as they were laid,
    ``[(port, world cell, whether it stands on)]`` in the order
    ``rule.levers`` has them. A cell that holds no lever is the writer's to
    judge and not listed."""
    found = []
    for port, at in rule.levers.items():
        cell = placed.world_cell(at)
        state = save.get_block(*cell, dimension=dimension)
        if state is None or state.name != "minecraft:lever":
            continue
        on = state.properties.get("powered") == "true"
        if on != (port in LAID_ON):
            found.append((port, cell, on))
    return found


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: an :class:`Alu`, its
    ``casing``, and its ``turned``, which refuses a unit that
    :func:`laid_before` finds standing at the turn's column and that is not
    the one this session lays: any, where no ``--y`` was given (``y_given``
    false), and one sharing a cell with this session's, where one was. The
    one it lays is refused where :func:`moved_levers` finds a lever of it
    that somebody left as it was not laid."""

    def __init__(self, rule: Alu, world, *, y_given: bool,
                 dimension: str | None = None):
        self.rule = rule
        self._world = world
        self._y_given = y_given
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        placed = self.rule.turned(frame)
        save = _load(self._world)
        found = laid_before(save, frame, dimension=self._dimension)
        if found is None:
            return placed
        if found == (frame, self.rule.bits, self.rule.casing):
            self._refuse_in_use(save, placed)
            return placed
        there, bits, casing = found
        # Its cells are its width's and its turn's, on whatever casing.
        stood = Alu(bits, self.rule.casing).turned(there).world_cells()
        if self._y_given and stood.keys().isdisjoint(placed.world_cells()):
            return placed
        floor = there.origin[1]
        fault = (f"an arithmetic unit laid before stands at --at, {bits} "
                 f"bit{'' if bits == 1 else 's'} wide, facing "
                 f"{there.facing}, on {casing}, its floor at y {floor}; to "
                 f"lay it over itself name --y {floor} --bits {bits} "
                 f"--facing {there.facing} --casing {casing}, under a --name "
                 f"no session over it has used; for another unit name "
                 f"another --at")
        raise Refused(f"{fault}. Nothing was written", faults=[fault])

    def _refuse_in_use(self, save, placed) -> None:
        """Refuse a session over its own unit while a lever of it is not as
        it was laid."""
        moved = moved_levers(save, placed, self.rule,
                             dimension=self._dimension)
        if not moved:
            return
        back = ", ".join(f"{port} at {cell} {'off' if on else 'on'}"
                         for port, cell, on in moved)
        ticks = self.rule.settle(self.rule.bits)
        fault = (f"the arithmetic unit that stands at --at has been used: a "
                 f"second session must find its levers as they were laid, "
                 f"carry and xor alone on, since the writer judges its "
                 f"wiring from how they stand; that is no fault of the "
                 f"unit's -- in the game turn {back}, wait {ticks} game "
                 f"ticks, {-(-ticks // 20)} seconds, leave the world and run "
                 f"this again")
        raise Refused(f"{fault}. Nothing was written", faults=[fault])


def held(placed, world, rule, *, name: str = LABEL,
         dimension: str | None = None) -> None:
    """Refuse, with nothing saved, where ``rule``'s own walk does not hold:
    ``Alu.passage`` over a fresh read of ``world`` with ``placed`` laid on
    it, every lever's stand reached from the doorstep and back."""
    faults = rule.passage(placed, _load(world), dimension=dimension)
    if faults:
        raise Refused(f"machine {name!r}: the walk to its levers does not "
                      f"hold: {'; '.join(faults)}. Nothing was written",
                      faults=faults)


def again(placed, rule) -> str:
    """What a second session over the placed unit names of it: its ``--y``,
    the low corner of its box, and its width, turn and casing where they are
    not the defaults."""
    named = f"--y {placed.box()[0][1]}"
    if rule.bits != Alu().bits:
        named += f" --bits {rule.bits}"
    if placed.frame.facing != "south":
        named += f" --facing {placed.frame.facing}"
    if rule.casing != Alu(1, STONE).casing:
        named += f" --casing {rule.casing}"
    return named


def use(placed, rule, *, name: str = LABEL) -> str:
    """How the placed unit is worked, said right after its result, one line a
    row of controls, each by its world cells: the upper levers and the lower
    ones, the function levers, the lamps; then the rule's own words and what
    a second session names (:func:`again`). ``rule`` is the :class:`Alu` that
    ``placed`` is a turn of."""
    cell = placed.world_cell
    levers = {port: cell(at) for port, at in rule.levers.items()}
    stands = {port: cell(at) for port, at in rule.stands.items()}
    lamps = {lamp: cell(at) for lamp, at in rule.lamps.items()}
    # Two function levers a cell apart along the front, outward.
    (x0, _, z0), (x1, _, z1) = levers["xor"], levers["carry"]
    right = heading_of(x1 - x0, z1 - z0, ties="x")
    bits = range(rule.bits - 1, -1, -1)

    def row(letter: str) -> str:
        return "; ".join(f"{letter}{bit} at {levers[f'{letter}{bit}']} is "
                         f"{1 << bit}" for bit in bits)

    fronts = "; ".join(f"a{bit} and b{bit} from {stands[f'a{bit}']}"
                       for bit in bits)
    functions = "; ".join(
        f"{lever} at {levers[lever]}, standing on {stands[lever]}"
        for lever in FUNCTION_LEVERS)
    answer = "; ".join(f"r{bit} at {lamps[f'r{bit}']} is {1 << bit}"
                       for bit in bits)
    return "\n".join((
        "it is laid adding, with the carry and xor levers on",
        f"the upper levers, the first number, bit 0 at the {right} end: "
        f"{row('a')}",
        f"the lower levers, the second number, bit 0 at the {right} end: "
        f"{row('b')}",
        f"each lower lever belongs with the upper one to its left, and both "
        f"are used from the floor block in front of the upper one, since "
        f"from straight in front of a lower lever a block hides it: {fronts}",
        f"the function levers, from the numbers outward, {right}ward: "
        f"{functions}",
        f"the lamps, over the upper levers: {answer}; the carry lamp at "
        f"{lamps['carry']}, and the zero lamp under it at {lamps['zero']}",
        *rule.describe().splitlines(),
        f"a second session over this unit names the same --at, "
        f"{again(placed, rule)}, its floor the low corner of the box the "
        f"first line printed, and another --name -- {name}-again, say -- "
        f"since under {name} it finds its own saved build as drift and is "
        f"refused -- and first turn its levers back as they were laid, carry "
        f"and xor alone on, and wait for the lamps"))


def run(world, x: int, z: int, *, y: int | None = None, bits: int = 8,
        facing: str = "south", casing: str = STONE, write: bool = False,
        name: str = LABEL, dimension: str | None = None, out=print) -> dict:
    """One session laying an arithmetic unit ``bits`` wide on ``casing``, its
    local ``(0, 0, 0)`` in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``Alu(bits, casing)``, made once the world and the name are checked and
    handed to it as a :class:`Laid`, whose turn refuses a unit that would be
    laid into another that stands; the label ``"alu"``, the rule's own
    doorstep, ``proof="static"`` on any casing but stone, its first line then
    ending with :data:`STATIC`, and, right after its result is described,
    :func:`use`'s lines, once :func:`held` has walked its passage. What it
    says, returns and raises is ``lay``'s:
    ``{"result", "report", "problems", "saved", "diff"}``, or a refusal with
    nothing written."""
    made: list = []
    said: list = []
    # Read for its proof alone; a casing the rule refuses is refused by
    # lay's own call below, once the world and the name are checked.
    try:
        static = Alu(1, casing).casing != Alu(1, STONE).casing
    except (NBTError, TypeError, ValueError):
        static = True

    def rule() -> Laid:
        made.append(Alu(bits, casing))
        return Laid(made[-1], world, y_given=y is not None,
                    dimension=dimension)

    def first(line: str) -> None:
        # The first line lay says is where the unit stands.
        if not said and static:
            line = f"{line}; {STATIC}"
        said.append(line)
        out(line)

    def then(placed) -> str:
        held(placed, world, made[-1], name=name, dimension=dimension)
        return use(placed, made[-1], name=name)

    return lay(world, rule, x, z, label=LABEL,
               doorstep=lambda placed: made[-1].doorstep, y=y, facing=facing,
               write=write, name=name, dimension=dimension, out=first,
               then=then, proof="static" if static else None)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the rule's local (0, 0, 0), the "
                             "back west corner of its box")
    parser.add_argument("--y", type=int, default=None,
                        help="the floor block under it, the low corner of "
                             "its box; the ground there by default, so name "
                             "it over a unit that was laid on another floor")
    parser.add_argument("--bits", type=int, default=8,
                        help=f"how many bits each number has, 1 to "
                             f"{Alu.MOST}; 8 by default")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="the side the player stands on; south by "
                             "default")
    parser.add_argument("--casing", default=STONE,
                        help="the block of every casing cell, which must "
                             "carry a signal; any but minecraft:stone is "
                             "written on the static checks alone")
    parser.add_argument("--name", default=LABEL,
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, bits=args.bits, facing=args.facing,
        casing=args.casing, write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
