"""Lay a water harvest field -- an 8 by 8 bed of ripe crops between glass
walls, harvested by the water eight dispensers lay at one floor lever's
pull and take back at the next, the drops floated onto a row of hoppers
into a chest -- the guarded way.

    python examples/water_harvest_field.py <world> --at X Z        # a dry run
    python examples/water_harvest_field.py <world> --at X Z --write
    python -m heaton_voxel worksite rollback <world> water-harvest-field

``--at X Z`` is the column of the bed's first farmland, the corner beside
the lever's row of dispensers, and ``--y`` the ground block under it, by
default the ground there: the bed stands one block over the ground, and
the casing under its two sources is written in the floor course, so the
box's low corner is ``--y`` itself. Once the field stands, the ground at
``--at`` is its farmland, so a second session over a field laid before
names ``--y``: the low corner of the box the first session's first line
printed -- and another ``--name``, since a second session under the first
one's name finds its own saved build as drift and is refused.
``--facing`` and ``--mirrored`` turn the field as a ``Frame`` does:
designed facing south, the dispensers stand along the north edge of the
bed firing south, the lever at their west end, the hoppers along the south
edge into the chest at their east end, and the glass step south of the
south wall. ``--crop`` is what the bed grows, ``wheat`` by default,
``carrots`` or ``potatoes``: the game ran all three on stone. ``--casing``
names the block of every casing cell -- the lever's block, the line's
course, the floor under the dispensers and the side strips --
``minecraft:stone`` by default; the farmland, the crops, the glass, the
dispensers and their buckets, the hoppers and the chest are the field's
own whatever it names. Stone is the casing the game's verdicts cover, and
any other is written at ``proof='static'``, the first line saying so.

The session is ``examples/lamp_switch.py``'s ``lay``, imported from beside
this file, so the worksite, the protected ring, the name guards, the
take-out and the exit status are that example's, one implementation for
every machine an example lays: a worksite over the field and four blocks
round it, a protected ring three to four blocks out, the machine written
by ``Builder.machine`` -- every check it makes before the first block
moves, the walk from the doorstep west of the lever's stand to the lever
and the chest among them -- the aftercare, the checks, and only then the
save. The session walks the field's own way in itself
(``WaterHarvestField.passage``) over a fresh read of the world with the
plan laid over it, before anything is saved: from the ground beyond the
glass step, over the step and the low wall behind it, onto the bed and
back, or the field is refused in the walk's words and nothing is saved.

Before anything is opened it reads the world where the field would
stand, as it stands before the session, and refuses in its own words,
nothing written:

* a site in a biome the game freezes water in, by the biome's name
  (``craft.biomes.freezes``), which is all that table knows;
* a bed found flooded -- a crop cell of the field holding water -- which
  the lever drains, never earthwork: the writer's own refusal of those
  cells offers ``grade(drain=True)``, so the session says its own;
* a dispenser found holding anything but one water bucket, over a dry
  bed, naming the cell and what it holds: the writer keeps a dispenser as
  it stands, so a field whose water went some way but back into its
  dispensers would be laid again with empty buckets in them;
* a session with no ``--y`` where a field laid before stands under the
  plan -- farmland in any cell under its bed, or a dispenser in any cell
  under its dispensers, so a trampled corner does not hide it -- and the
  session names the ``--y`` of the floor that field stands on.

A second session over a field laid before replants what a harvest cut --
the writer plants the bed ripe wherever a crop cell is empty -- and keeps
what the chest holds. A dry run keeps even its snapshot out of the world,
and a write that saves nothing takes back the snapshot it took. ``--name``
is the worksite's directory under the world's ``worksites`` and the
machine's name, ``water-harvest-field`` by default, refused where it
would not be one plain name on every system.

Right after its result the session says, by their world cells, where the
lever and its stand, the dispensers, the hoppers, the chest and the step
are; the four throws of the lever -- pull, wait until nothing floats, push
back, pull, push back; that the chest fills over about two minutes; not
to jump on the bed; never to leave it flooded, and why where it is cold:
the freeze check is by the biome's name alone, while the game freezes by
the temperature at the cell's height, so high in a cold biome the table
does not name a bed left flooded can freeze, and a block light of 10 or
more in row 0's own cells, where the eight sources stand and the game
reads it, stops it; each chunk border the writer names; the second
session's ``--y`` and ``--name``; and then the rule's own words for the
rest (``WaterHarvestField.describe``).

Exit 0 when it saved, or when a dry run found nothing; 1 when a check found
something, and nothing was saved -- unless what reached the disk is not
what was built, a save left unaccepted beside its snapshot; 2 when the
writer refused or something failed -- a casing the rule refuses, a site
the session or the writer refuses, or a way in that does not hold, among
them -- with the reason on stderr.

The field holds dust, whose updates the game takes in an order the site's
position fixes, so the first line names the site's hash class and, at a
site whose footprint crosses a hash seam, how far to move it onto one a
verdict can cover, and the writer's refusal of such a site names the same
shifts.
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

from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.biomes import freezes  # noqa: E402
from heaton_voxel.craft.block_facts import holds_water  # noqa: E402
from heaton_voxel.craft.build.machines.fields import (  # noqa: E402
    WaterHarvestField)
from heaton_voxel.craft.build.machines.stock import (  # noqa: E402
    BUCKET, WATER_BUCKET)
from heaton_voxel.craft.contents import Contents  # noqa: E402
from heaton_voxel.craft.geometry import heading_of  # noqa: E402
from heaton_voxel.craft.errors import Refused  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402
from heaton_voxel.world import MinecraftSave  # noqa: E402
from lamp_switch import crossings, exit_status, lay  # noqa: E402

#: The session's label, and so -- hyphenated -- the worksite's default name.
LABEL = "water harvest field"

#: The casing the game ran.
STONE = "minecraft:stone"

#: The crops ``--crop`` names, each the game ran on stone.
CROPS = ("wheat", "carrots", "potatoes")

#: The bed's soil: what the ground at ``--at`` is over a field laid before.
FARMLAND = "minecraft:farmland"

#: The block a dispenser is, read in the world.
DISPENSER = "minecraft:dispenser"

#: What the first line says of a field on any other casing than stone.
STATIC = ("a casing other than minecraft:stone is a layout the game has not "
          "run, so it is written at proof='static', on the writer's static "
          "checks: the lever's line to the dispensers is judged, and the "
          "flood is not")

#: The lines of ``WaterHarvestField.describe`` the ``use`` line does not
#: repeat, by how each begins: how it is worked, how the chest fills, the
#: flood and the cold, the way in and the replanting, which the line says
#: itself with world cells.
_NOT_SAID = ("A water harvest field of", "The chest fills",
             "Never leave the bed flooded", "Climb in by the glass step",
             "A harvest leaves every crop cell empty")


def sample(rule) -> bool:
    """Whether ``rule`` stands on the casing the game ran, stone, in a crop
    the game ran."""
    return (rule.plant in WaterHarvestField.SAMPLES
            and rule == WaterHarvestField(rule.plant, casing=STONE))


def described(rule) -> str:
    """The rule's own words as the ``use`` line ends with them:
    :meth:`WaterHarvestField.describe`'s sentences on one line, less those
    :data:`_NOT_SAID` names."""
    return " ".join(line for line in rule.describe().splitlines()
                    if not line.startswith(_NOT_SAID))


def _span(cells) -> str:
    """World ``cells`` said as the low corner and the high one,
    ``(x0, y0, z0)..(x1, y1, z1)``."""
    low = tuple(min(cell[i] for cell in cells) for i in range(3))
    high = tuple(max(cell[i] for cell in cells) for i in range(3))
    return f"{low}..{high}"


def _refused(fault: str):
    """The session's own refusal of the site, ``fault`` its reason: a
    :class:`~heaton_voxel.craft.errors.Refused`, raised before anything is
    opened, so nothing is written."""
    return Refused(f"{fault}. Nothing was written", faults=[fault])


def _load(world):
    return MinecraftSave.load(
        os.path.abspath(os.path.expanduser(os.fspath(world))))


def read_site(placed, world, rule, *, y_given: bool,
                dimension: str | None = None) -> dict:
    """Refuse the site of ``placed``, a turn of ``rule``'s circuit, read
    from the world at ``world`` as it stands before the session, in the
    session's own words -- a :class:`~heaton_voxel.craft.errors.Refused`,
    the first of these that holds:

    1. where no ``--y`` was given (``y_given`` false) and a field laid
       before stands a course under the plan, the frame's origin taken on
       its farmland: farmland in any of the 64 cells under the bed, or a
       dispenser in any of the 8 under the dispensers, so a corner
       trampled to dirt does not hide it; the floor that field stands on
       is the ``--y`` to name;
    2. a crop cell of the field, or one of its two sources, in a biome the
       game freezes water in (:func:`~heaton_voxel.craft.biomes.freezes`),
       by the biome's name;
    3. a crop cell holding water: the bed is flooded, which the lever
       drains -- the writer's own refusal of those cells offers
       ``grade(drain=True)``, earthwork, which is wrong of a machine whose
       lever drains it;
    4. over a dry bed, a dispenser found in one of the field's dispenser
       cells holding anything but exactly one water bucket, read with
       :meth:`~heaton_voxel.craft.contents.Contents.read` at its chunk's
       DataVersion, naming the cell and what it holds: the writer keeps a
       dispenser as it stands.

    Returns ``{"biomes": [...]}``, the biomes the bed stands in, sorted,
    for the ``use`` line to name."""
    save = _load(world)
    if not y_given:
        found = _field_below(save, placed, rule, dimension)
        if found is not None:
            cell, kind = found
            n = placed.world_cell((0, -1, 0))[1]
            raise _refused(f"a field laid before stands at --at, {kind} "
                           f"at {cell}, its farmland at y {n}; name --y "
                           f"{n - 1}, the floor it stands on")
    crops = [placed.world_cell(cell) for cell in rule.crops]
    watered = crops + [placed.world_cell(cell) for cell in rule.SOURCES]
    biomes = {}
    for cell in watered:
        biome = save.get_biome(*cell, dimension=dimension)
        if biome is not None:
            biomes.setdefault(biome, cell)
    cold = sorted(biome for biome in biomes if freezes(biome))
    if cold:
        raise _refused(
            f"the field would stand in {', '.join(cold)}, at "
            f"{biomes[cold[0]]}, a biome the game freezes water in "
            f"(craft.biomes.freezes): a bed left flooded there freezes, "
            f"and a dispenser cannot take ice back; lay it in a biome that "
            f"does not freeze")
    lever = placed.world_cell(rule.LEVER)
    wet = []
    for cell in crops:
        state = save.get_block(*cell, dimension=dimension)
        if state is not None and holds_water(state.name, state.properties):
            wet.append(cell)
    if wet:
        raise _refused(
            f"the bed is flooded, {len(wet)} of its cells holding water, "
            f"the first at {wet[0]}: push the lever at {lever} back and "
            f"pull it once more, and the dispensers take their water back; "
            f"the bed is dry two seconds later; push back, then run this "
            f"again")
    view = PlanView.over(save, dimension=dimension)
    for local in rule.dispensers:
        cell = placed.world_cell(local)
        state = save.get_block(*cell, dimension=dimension)
        if state is None or state.name != DISPENSER:
            continue
        found = _dispenser_holds(view, cell)
        if found is None:
            continue
        holds, kind = found
        if kind == "emptied":
            raise _refused(
                f"the dispenser at {cell} holds {holds}, where the rule "
                f"keeps one water bucket: its water went some way but back "
                f"into it; put a water bucket back in each such dispenser "
                f"and run this again")
        if kind == "unread":
            raise _refused(
                f"what the dispenser at {cell} holds does not read here, "
                f"where the rule keeps one water bucket; empty it, leave "
                f"exactly one water bucket in it and run this again")
        raise _refused(
            f"the dispenser at {cell} holds {holds}, where the rule keeps "
            f"one water bucket; leave exactly one water bucket in it and "
            f"run this again")
    return {"biomes": sorted(biomes)}


def _field_below(save, placed, rule, dimension):
    """Where ``placed`` stands a course over a field laid before, its
    origin taken on that field's farmland: ``(cell, what)`` for the first
    of the 64 cells under the bed holding farmland, or of the 8 under the
    dispensers holding a dispenser; None where neither is found."""
    for across, _, out in rule.bed:
        cell = placed.world_cell((across, -1, out))
        state = save.get_block(*cell, dimension=dimension)
        if state is not None and state.name == FARMLAND:
            return cell, "farmland"
    for across, _, out in rule.dispensers:
        cell = placed.world_cell((across, 0, out))
        state = save.get_block(*cell, dimension=dimension)
        if state is not None and state.name == DISPENSER:
            return cell, "a dispenser"
    return None


def _dispenser_holds(view, cell):
    """What the dispenser at ``cell`` holds, where it is anything but
    exactly one water bucket: ``(said, kind)``, ``kind`` ``"emptied"``
    where it holds exactly one empty bucket, the water it laid taken back
    no further, ``"unread"`` where what it holds does not read here, and
    ``"other"`` otherwise; None where it holds one water bucket."""
    tag = view.block_entity(cell)
    if tag is None:
        return "nothing, no block entity being stored with it", "other"
    version = view.chunk_version(cell)
    try:
        held = Contents.read(tag, version)
    except NBTError:
        return "a block entity that does not read", "unread"
    if held.raw:
        return held.describe(), "unread"
    if held.count() == 1 and held.count(WATER_BUCKET) == 1:
        return None
    if held.count() == 1 and held.count(BUCKET) == 1:
        return held.describe(), "emptied"
    return held.describe(), "other"


class Laid:
    """The rule as ``lamp_switch.lay`` lays it: a :class:`WaterHarvestField`
    whose ``turned`` it hands on once :func:`read_site` has read the
    world where the turn stands, and its ``casing``. ``rule`` is the field
    itself; ``found`` what :func:`read_site` returned, once ``turned``
    has run."""

    def __init__(self, rule: WaterHarvestField, world, *, y_given: bool,
                 dimension: str | None = None):
        self.rule = rule
        self.found: dict = {}
        self._world = world
        self._y_given = y_given
        self._dimension = dimension

    @property
    def casing(self):
        return self.rule.casing

    def turned(self, frame):
        placed = self.rule.turned(frame)
        self.found = read_site(placed, self._world, self.rule,
                                 y_given=self._y_given,
                                 dimension=self._dimension)
        return placed


def held(placed, world, rule, *, name: str | None = None,
         dimension: str | None = None) -> None:
    """Refuse the placed field where the way in ``rule`` states does not
    hold: :meth:`WaterHarvestField.passage` over a fresh read of the world
    at ``world`` with the plan laid over it, so it reads the same before
    the field is saved and after. Where it does not hold, a
    :class:`~heaton_voxel.craft.errors.Refused` naming the machine --
    ``name``, the session's, or the circuit's own -- and every reason,
    which ``lay`` takes for the writer's own: nothing is saved."""
    faults = rule.passage(placed, _load(world), dimension=dimension)
    if faults:
        raise Refused(f"machine {name or placed.name!r}: the passage it is "
                      f"laid for does not hold -- {'; '.join(faults)}. "
                      f"Nothing was saved", faults)


def use(placed, rule, result, *, name: str = "water-harvest-field",
        biomes=()) -> str:
    """How the placed field is worked, said right after ``result``, the
    writer's: by their world cells, the lever of ``rule`` -- the
    :class:`WaterHarvestField` that ``placed`` is a turn of -- and its
    stand, the dispensers, the hoppers, the chest and its stand, and the
    glass step and the ground beyond it, and the low wall behind the step
    by the compass word turned with the field; the four throws of the lever;
    that the chest fills over about two minutes; not to jump on the bed;
    never to leave it flooded, the freeze check being by the biome's name
    alone -- ``biomes``, the ones the bed stands in, named -- with a block
    light of 10 or more in row 0's own cells, where the sources stand, for
    the cold the table does not name; each
    chunk border ``result`` names; the second session, ``--y`` the low
    corner of the box and ``--name`` ``name`` with ``-again``, which
    replants what was cut and keeps the chest; then :func:`described`."""
    cell = placed.world_cell
    lever, stand = cell(rule.LEVER), cell(rule.FLOOD_STAND)
    dispensers = _span([cell(one) for one in rule.dispensers])
    hoppers = _span([cell(one) for one in rule.hoppers])
    chest, opened = cell(rule.CHEST), cell(rule.OUT_STAND)
    step, ground = cell(rule.STEP), cell(rule.GROUND)
    side = heading_of(ground[0] - step[0], ground[2] - step[2])
    row = _span([cell((across, 1, 0)) for across in range(8)])
    floor = placed.box()[0][1]
    named = (f" -- {', '.join(biomes)} here --" if biomes else "")
    said = (f"pull the lever at {lever}, standing on {stand}: the eight "
            f"dispensers at {dispensers} lay their water 4 ticks after the "
            f"pull, it runs to the far row, breaks every crop and floats "
            f"what drops onto the hoppers at {hoppers}; wait until nothing "
            f"floats, push it back, pull it again -- the dispensers take "
            f"their water back and the bed is dry two seconds later -- and "
            f"push it back: four throws in all; the chest at {chest}, "
            f"opened standing on {opened}, fills over about two minutes; "
            f"climb in from {ground} by the glass step at {step}: the step, "
            f"the {side} wall, down onto the hoppers, onto the bed -- never "
            f"jump on the bed, since a landing body tramples farmland; "
            f"never leave the bed flooded: in the cold its eight sources "
            f"freeze, and a dispenser cannot take ice back; this session's "
            f"freeze check is by the biome's name alone{named} while the "
            f"game freezes by the temperature at the cell's height, so high "
            f"in a cold biome the table does not name a bed left flooded "
            f"can freeze, and a block light of 10 or more in row 0's own "
            f"cells, at {row}, where its sources stand and the game reads "
            f"it, stops it")
    second = (f"a second session over this field, --y {floor} --name "
              f"{name}-again -- --y the low corner of the box the first "
              f"line printed, since once it stands the ground here is its "
              f"farmland, and another name, since under {name} it finds its "
              f"own saved build as drift and is refused -- replants what "
              f"was cut and keeps the chest")
    return ("; ".join([said] + crossings(result) + [second]) + ". "
            + described(rule))


def run(world, x: int, z: int, *, y: int | None = None,
        facing: str = "south", mirrored: bool = False, crop: str = "wheat",
        casing: str = STONE, write: bool = False,
        name: str = "water-harvest-field", dimension: str | None = None,
        out=print) -> dict:
    """One session laying a water harvest field of ``crop`` on ``casing``,
    its first farmland in the column ``(x, z)``: ``lamp_switch.lay`` with
    ``WaterHarvestField(crop, casing=casing)``, made once the world and the
    name are checked and handed to ``lay`` as :class:`Laid`, whose turn
    refuses the site where :func:`read_site` does; the label ``"water
    harvest field"``, the rule's ``DOORSTEP`` and, right after its result
    is described, :func:`use`'s line of the placed field and the writer's
    result, once :func:`held` has walked its way in, every other argument
    handed on. A field on stone (:func:`sample`) is written at the
    writer's default proof; one on any other casing at
    ``proof="static"``, the first line saying so (:data:`STATIC`). What
    it says, returns and raises is ``lay``'s: ``{"result", "report",
    "problems", "saved", "diff"}``, or a ``Refused`` -- the writer's, the
    site's or the way in's -- or the rule's own refusal of its arguments,
    with nothing written."""
    made = []

    def rule() -> Laid:
        made.append(Laid(WaterHarvestField(crop, casing=casing), world,
                         y_given=y is not None, dimension=dimension))
        return made[-1]

    said = []

    def first(line: str) -> None:
        # The first line lay says is where the field stands; a field on
        # another casing says there that it is written at static.
        if not said:
            said.append(line)
            if made and not sample(made[-1].rule):
                line = f"{line}; {STATIC}"
        out(line)

    def then(placed, result) -> str:
        laid = made[-1]
        held(placed, world, laid.rule, name=name, dimension=dimension)
        return use(placed, laid.rule, result, name=name,
                   biomes=laid.found.get("biomes", ()))

    def proof() -> dict:
        # Decided from the arguments alone, by the same value the rule
        # will be; a rule refused is refused inside lay, in its own words.
        try:
            given = WaterHarvestField(crop, casing=casing)
        except (TypeError, ValueError, NBTError):
            return {}
        return {} if sample(given) else {"proof": "static"}

    return lay(world, rule, x, z, label=LABEL,
               doorstep=WaterHarvestField.DOORSTEP, y=y, facing=facing,
               mirrored=mirrored, write=write, name=name,
               dimension=dimension, out=first, then_result=then, **proof())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=" ".join(__doc__.split("\n\n")[0].split()))
    parser.add_argument("world", help="path to the save directory")
    parser.add_argument("--at", nargs=2, type=int, required=True,
                        metavar=("X", "Z"),
                        help="the column of the bed's first farmland")
    parser.add_argument("--y", type=int, default=None,
                        help="the ground block under it; the ground there by "
                             "default, so name it, with another --name, on a "
                             "second session")
    parser.add_argument("--facing", default="south",
                        choices=("south", "west", "north", "east"),
                        help="which way the field faces; south by default, "
                             "its dispensers then on the north firing south")
    parser.add_argument("--mirrored", action="store_true",
                        help="the other hand: the lever and the chest on "
                             "the other sides")
    parser.add_argument("--crop", default="wheat", choices=CROPS,
                        help="what the bed grows; wheat by default")
    parser.add_argument("--casing", default=STONE,
                        help="the block of every casing cell; "
                             "minecraft:stone is the casing the game's "
                             "verdicts cover, and any other is written at "
                             "proof='static'")
    parser.add_argument("--name", default=LABEL.replace(" ", "-"),
                        help="the worksite's name, and the machine's")
    parser.add_argument("--write", action="store_true",
                        help="save it; a dry run saves nothing")
    args = parser.parse_args(argv)
    return exit_status(lambda: run(
        args.world, *args.at, y=args.y, facing=args.facing,
        mirrored=args.mirrored, crop=args.crop, casing=args.casing,
        write=args.write, name=args.name))


if __name__ == "__main__":
    raise SystemExit(main())
