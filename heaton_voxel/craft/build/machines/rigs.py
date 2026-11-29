"""The part rigs: each part put to the game, beside a twin built to fail.

Every constructor of :class:`~.parts.Part` maps an intent -- ``toward=``,
``on=``, ``delay=``, ``dot=``, ``into=``, ``firing=``, a lamp's ``lit`` --
to a state, and the items a part holds or the entity it stands in its cell
to what the game is given, and the mapping is held three ways: to the
generated facts, to every frame a circuit is placed by, and to the game
itself, here. A **rig**
is the smallest circuit in which the part's intent decides what the game
does: a lever on a block of smooth stone (a conductor) powering a lamp
beyond it, a repeater fed from its input side lighting a lamp at its
output, a torch put out by the block it stands on, a hopper sending what is
put in it into the chest it faces. Its **twin** is the same rig with the
intent turned the other way -- the lever hung on glass, which conducts
nothing; the repeater facing back; the hopper facing away from its chest
-- which must fail in the game, in every copy of every run: a rig that
holds both ways proves nothing. A twin fails by what it does, never by a
container or a lever left out of it.

:func:`cases` gives the 146 cases. The first 54 are the parts that carry a
signal (lever 12, button 12, torch 10, repeater 8, delay 3, plate 4, lamp
2, dust 2, and the block's twin). The other 92 are the parts that hold or
carry items:

* a hopper sending one item into the chest it faces, each of its five
  sides, and its twin facing away from the chest (10); a hopper pulling
  what is put in the chest above it, its twin's chest beside it; and a
  hopper a powered lever locks, which drains into the chest below once the
  lever is thrown, its twin written unlocked (4);
* a dropper firing its item into a chest, each of its six sides, its twin's
  chest behind it (12); and one firing east over an open floor, whose item
  lies in the box it fires into, its twin firing west, out of the box (2);
* a dispenser placing the shulker box it holds in front of it, each of its
  six sides, its twin firing the other way (12);
* a chest and a barrel holding one item, which a comparator reads into a
  lamp written lit, each twin empty under the same declared rest values
  (4);
* a furnace and a blast furnace smelting raw iron, a hopper carrying the
  ingot into a chest, each twin a smoker, which has no recipe for it; and a
  furnace holding only fuel and one holding only raw iron, each still at
  rest after a wait longer than the recipe's cooking time, their twin
  holding both (7);
* a comparator toward each of the four sides, a lever behind it lighting
  the lamp in front of it two ticks later, its twin turned round (8); a
  comparator comparing a lever against a redstone block on its side, its
  twin subtracting (2); and a comparator reading a chest of stone one item
  short of a level, whose output rises with the one item put in it, at
  three fills (3);
* an item frame read by a comparator through a block of smooth stone, at
  each of its eight turns, its twin turned one eighth more than the
  comparator's declared output says (16); hung on each other side, its
  twin hung on the floor in the same cell (6); and the turns-0 rig's twin
  with the frame empty (1);
* a hopper minecart and a chest minecart standing on a hopper that carries
  their item into a chest, each twin standing on the casing beside the
  hopper; and a plain minecart on the hopper, which holds nothing and so
  fails as a twin does, the one case of the 146 that fails with no rig
  beside it (5).

:func:`motion_cases` gives the 50 motion rigs, family ``motion``, apart
from those 146 so that they stand as the game ran them: pistons pushing
and pulling each way, a line of twelve and one of thirteen, a piston held
back, slime and honey carrying what stands on them, quasi-connectivity, a
jammed piston at rest, and the pull's four outcomes. Their scenarios wait
on ``still`` and take a snapshot after it, a pose, so the game's own
travels are compared with the motion model; and since no rig declares a
stroke, three hand tables beside them say what each is built to show --
:data:`MOTION_TRAVELS`, the travels at each pose, :data:`MOTION_HELD`, the
travels the game refuses, and :data:`MOTION_TWIN_FAILS`, where each twin
first fails.

Each is a :class:`RigCase` whose circuit is built by the public
constructors, so a part's rig changes with the part and the digest its
verdict is pinned to fails by name. Each is unplaced and run in the
identity frame only: a rig turned is another heading's rig, which runs
anyway. No two cases, rigs and twins together, share a layout: a verdict is
keyed by a layout's digest and the frame, and every rig runs in one frame.
Where a part that holds or carries items stands on the ground, it stands
on smooth stone, as the rest of its rig does: a course of it under each
block whose cell below holds nothing else of the rig (:func:`_casing`).
The hoppers pulling and locked, the droppers spilling and the comparator
fills lay the few blocks they stand on one by one.

A case's ``steps`` are neutral tuples in :data:`STEP_VERBS`, cells local
to its circuit; ``tools/probe_machines.py`` compiles them into the
harness's own scenario language:

* ``("wake", n)`` -- every cell given one update; the case holds only if
  exactly ``n`` cells change, so a rig is written at rest. A cell counts
  when its state changes, or the saved data of a block entity that is
  neither a container nor ticked by its block: a comparator's output
  counts, a hopper's contents moving do not;
* ``("use", cell)`` -- the lever there pulled;
* ``("press", cell)`` -- the button there pressed;
* ``("drop", cell, item, count)`` -- ``count`` of ``item`` dropped into
  ``cell`` from above its center;
* ``("delay", cell_a, props_a, cell_b, props_b, ticks)`` -- after the
  stimulus before it, ``cell_b`` first shows ``props_b`` exactly ``ticks``
  after ``cell_a`` first shows ``props_a``;
* ``("expect", cell, props, within)`` -- within ``within`` game ticks of the
  stimulus before it, the state at ``cell`` has every property of
  ``props``; 0 means now;
* ``("put", cell, item, count, slot)`` -- ``count`` of ``item`` put into
  slot ``slot`` of the container at ``cell``, as a player puts it there;
* ``("holds", cell, item, count, within)`` -- within ``within`` ticks of
  the stimulus before it, the container at ``cell`` holds exactly
  ``count`` of ``item``, or of every item together where ``item`` is None;
* ``("block", cell, block, within)`` -- within ``within`` ticks of the
  stimulus before it, ``cell`` holds ``block``;
* ``("lies", low, high, item, count, within)`` -- within ``within`` ticks
  of the stimulus before it, the items lying loose in the box from ``low``
  to ``high`` hold exactly ``count`` of ``item``;
* ``("wait", ticks)`` -- nothing done for ``ticks`` ticks;
* ``("snapshot", name)`` -- every state and block entity, kept as ``name``;
* ``("unchanged", since)`` -- every state and every block entity's whole
  saved data as it was at the snapshot ``since``;
* ``("still", timeout)`` -- within ``timeout`` ticks of the stimulus before
  it, no cell of the box holds a moving piston and no scheduled tick is
  pending in it, on two readings running.

``expect``, ``holds``, ``block``, ``lies`` and ``still`` may name what they
measure, the name written last: the ticks from the stimulus before them to
what they watch for. Where no stimulus comes before such a step, its ticks
count from the scenario's start.

Importing this module builds nothing; it imports nothing of the harness.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import functools
from types import MappingProxyType
from typing import NamedTuple

from ...block_facts import FACES
from ...contents import Stack
from ...geometry import OPPOSITE
from ...iteminfo import stack_size
from . import stock
from .analog import level_of, slots_of
from .circuit import Circuit, Net
from .parts import Part

__all__ = ["MOTION_HELD", "MOTION_TRAVELS", "MOTION_TWIN_FAILS", "RigCase",
           "STEP_VERBS", "cases", "motion_cases"]

#: The verbs a rig's steps are written in, in the order the module
#: docstring gives them.
STEP_VERBS = ("wake", "use", "press", "drop", "delay", "expect", "put",
              "holds", "block", "lies", "wait", "snapshot", "unchanged", "still")

#: Where every rig's part under test stands.
_HERE = (0, 0, 0)

#: The unit step to each of the six faces: across +x, up +y, out +z.
_STEP = MappingProxyType({
    "down": (0, -1, 0), "up": (0, 1, 0),
    "north": (0, 0, -1), "south": (0, 0, 1),
    "west": (-1, 0, 0), "east": (1, 0, 0),
})

#: Each of the six faces' opposite.
_BACK = MappingProxyType({
    "down": "up", "up": "down", "north": "south", "south": "north",
    "west": "east", "east": "west",
})

#: The four sides, in the game's order.
_SIDES = tuple(face for face in FACES if face not in ("down", "up"))

#: The block a rig's part stands or hangs on: a conductor with full faces
#: and a rigid top. Its twin's glass has full faces and a rigid top too, and
#: conducts nothing. The casing every part that holds or carries items
#: stands on is the same block.
_STONE = "minecraft:smooth_stone"
_GLASS = "minecraft:glass"

#: The button every button rig is of; which button, within its class,
#: decides no signal.
_BUTTON = "minecraft:stone_button"

#: One plate of each class the game has: a wooden plate pressed by any
#: entity, and a weighted one pressed by its count.
_PLATES = ("minecraft:oak_pressure_plate",
           "minecraft:light_weighted_pressure_plate")

#: What a plate rig drops on its plate.
_DROPPED = "minecraft:stone"

#: A lamp's two rest values, as a state says them.
_LIT = MappingProxyType({"lit": "true"})
_DARK = MappingProxyType({"lit": "false"})

#: A lever pulled, as a state says it.
_PULLED = MappingProxyType({"powered": "true"})

#: A hopper unlocked and a dropper triggered, as a state says each.
_UNLOCKED = MappingProxyType({"enabled": "true"})
_TRIGGERED = MappingProxyType({"triggered": "true"})

#: Where a hopper rig's twin sends what it holds, turned from the chest the
#: rig feeds: the side opposite, and north for one sending down, whose
#: chest stays below it.
_TURNED_AWAY = MappingProxyType({
    "down": "north", "north": "south", "south": "north", "west": "east",
    "east": "west",
})

#: The side of a dropper or a dispenser its floor lever stands on: a
#: quarter turn clockwise, seen from above, from the side it fires out of,
#: or east for one firing up or down -- beside it and out of its line of
#: fire. Each side its own, so a twin firing the other way is never the
#: rig of the side it fires to.
_LEVER_SIDE = MappingProxyType({
    "down": "east", "up": "east", "north": "east", "east": "south",
    "south": "west", "west": "north",
})

#: The counts of stone at which what a comparator reads of a chest rises a
#: level -- to 2, 8 and 15 of its 27 slots of 64 -- one a fill rig: its
#: chest holds one stone fewer, and the one put in it raises the reading.
_FILLS = (124, 864, 1728)

#: How long a smelting rig gives its furnace, and how long a furnace at
#: rest is watched. A furnace smelts raw iron in the 200 ticks of its
#: recipe (``iron_ingot_from_smelting_raw_iron``), and a blast furnace in
#: 100: its recipe (``iron_ingot_from_blasting_raw_iron``) says 200 too,
#: which ``AbstractFurnaceBlockEntity.getTotalCookTime`` divides by the
#: speed the fuel's ``cooking/speed_default`` gives a smoker or a blast
#: furnace (``block/fast_cooking``), 2, and any other furnace, 1 (javap and
#: the jar's data, 26.3). So 260 is past both, with time to spare for a
#: hopper to carry the ingot on, and 220 is past the furnace's 200.
_SMELTING = 260
_RESTING = 220


class RigCase(NamedTuple):
    """One case put to the game: a part's rig, or its twin."""

    #: The harness's case id: lowercase letters, digits and underscores,
    #: ``"part_repeater_toward_east"``; a twin's ends ``"_twin"``.
    id: str
    #: The constructor under test: ``"repeater"``.
    part: str
    #: Its intent arguments in this case, as given and defaulted:
    #: ``(("toward", "east"), ("delay", 1), ...)``.
    intent: tuple
    #: The circuit, unplaced; run in the identity frame only.
    circuit: Circuit
    #: Its scenario, in :data:`STEP_VERBS`.
    steps: tuple
    #: ``"pass"`` for a rig, ``"fail"`` for its twin.
    outcome: str


def _away(face: str, count: int) -> tuple:
    """The cell ``count`` steps toward ``face`` from where the part stands."""
    return tuple(count * value for value in _STEP[face])


def _plus(cell, shift) -> tuple:
    return tuple(a + b for a, b in zip(cell, shift))


def _case(case_id: str, under: Part, parts: list, steps: list,
          outcome: str, *, nets=(), volume=None) -> RigCase:
    """A case of ``parts``, ``under`` the part it puts to the game among
    them, named ``case_id``, declaring ``nets`` and keeping ``volume``
    clear."""
    return RigCase(case_id, under.kind, tuple(under.intent.items()),
                   Circuit([under] + parts, name=case_id, nets=nets,
                           volume=volume),
                   tuple(steps), outcome)


def _casing(cells, *, empty=()) -> list:
    """The casing under a rig whose parts stand in ``cells``: a block of
    smooth stone under each cell whose cell below is none of them -- an
    item frame's cell among them, so a frame of the rig may hang on the
    floor under it -- and none of ``empty``, which the rig keeps empty.
    In the order ``cells`` are given."""
    taken = set(cells)
    floor = []
    for x, y, z in cells:
        below = (x, y - 1, z)
        if below not in taken and below not in empty:
            taken.add(below)
            floor.append(Part.block(below, _STONE))
    return floor


def _hung(kind: str, face: str, on: str, outcome: str) -> RigCase:
    """A lever or a button: hung ``on`` a face, the rig's ``face`` -- on the
    smooth stone toward it, which a lamp beyond reads; the twin's the other
    way, on the glass behind."""
    lamp = _away(face, 2)
    if kind == "lever":
        under = Part.lever(_HERE, on=on)
        steps = [("wake", 0), ("expect", lamp, _DARK, 0),
                 ("use", _HERE), ("expect", lamp, _LIT, 2),
                 ("use", _HERE), ("expect", lamp, _DARK, 6)]
    else:
        under = Part.button(_HERE, on=on, block=_BUTTON)
        steps = [("wake", 0), ("expect", lamp, _DARK, 0),
                 ("press", _HERE), ("expect", lamp, _LIT, 2),
                 ("expect", lamp, _DARK, 30)]
    case_id = f"part_{kind}_on_{face}" + ("" if outcome == "pass" else "_twin")
    return _case(case_id, under,
                 [Part.block(_away(face, 1), _STONE), Part.lamp(lamp),
                  Part.block(_away(face, -1), _GLASS)], steps, outcome)


def _torch(face: str, on: str, outcome: str) -> RigCase:
    """A torch on the smooth stone toward ``face``, lighting the lamp over
    it, put out by a lever on the stone's far side; the twin hangs on the
    glass behind it, which the lever never reaches."""
    lever = _away(face, 2)
    lamp = (0, 1, 0)
    glass = _away(face, -1) if face != "down" else _away("north", 1)
    steps = [("wake", 0), ("expect", lamp, _LIT, 0),
             ("use", lever), ("expect", lamp, _DARK, 8),
             ("use", lever), ("expect", lamp, _LIT, 4)]
    case_id = f"part_torch_on_{face}" + ("" if outcome == "pass" else "_twin")
    return _case(case_id, Part.torch(_HERE, on=on),
                 [Part.block(_away(face, 1), _STONE),
                  Part.lever(lever, on=_BACK[face]),
                  Part.lamp(lamp, lit=True), Part.block(glass, _GLASS)],
                 steps, outcome)


def _repeater_parts(feed: str) -> tuple:
    """A repeater's rig but the repeater: glass under it, smooth stone on
    its ``feed`` side with a floor lever on top, a lamp on the other side.
    Returns the parts, the lever's cell and the lamp's."""
    stone = _away(feed, 1)
    lever = _plus(stone, (0, 1, 0))
    lamp = _away(feed, -1)
    return ([Part.block((0, -1, 0), _GLASS), Part.block(stone, _STONE),
             Part.lever(lever, on="down"), Part.lamp(lamp)], lever, lamp)


def _repeater(toward: str, facing_back: bool) -> RigCase:
    """A repeater toward ``toward``, fed from behind, lighting the lamp
    ahead of it two ticks after the lever; the twin faces back, its input
    on the lamp's side."""
    parts, lever, lamp = _repeater_parts(OPPOSITE[toward])
    steps = [("wake", 0), ("expect", lamp, _DARK, 0),
             ("use", lever), ("delay", lever, _PULLED, lamp, _LIT, 2),
             ("expect", lamp, _LIT, 4),
             ("use", lever), ("expect", lamp, _DARK, 8)]
    if facing_back:
        return _case(f"part_repeater_toward_{toward}_twin",
                     Part.repeater(_HERE, toward=OPPOSITE[toward]), parts,
                     steps, "fail")
    return _case(f"part_repeater_toward_{toward}",
                 Part.repeater(_HERE, toward=toward), parts, steps, "pass")


def _delay(delay: int) -> RigCase:
    """The repeater toward east at ``delay``: the lamp lit ``2 * delay``
    ticks after the lever. The four delays are one another's twins, each
    expecting its own."""
    parts, lever, lamp = _repeater_parts("west")
    steps = [("wake", 0), ("use", lever),
             ("delay", lever, _PULLED, lamp, _LIT, 2 * delay)]
    return _case(f"part_repeater_delay_{delay}",
                 Part.repeater(_HERE, toward="east", delay=delay), parts,
                 steps, "pass")


def _plate(block: str, outcome: str) -> RigCase:
    """A plate on smooth stone, which it powers when an item lands on it,
    lighting the lamp under the stone; the twin's lamp is a cell further
    down, out of the stone's reach."""
    lamp = (0, -2, 0) if outcome == "pass" else (0, -3, 0)
    steps = [("wake", 0), ("expect", lamp, _DARK, 0),
             ("drop", _HERE, _DROPPED, 1), ("expect", lamp, _LIT, 20)]
    case_id = "part_plate_" + block.split(":", 1)[1] + (
        "" if outcome == "pass" else "_twin")
    return _case(case_id, Part.plate(_HERE, block=block),
                 [Part.block((0, -1, 0), _STONE), Part.lamp(lamp)], steps,
                 outcome)


def _lamp(lit: bool) -> RigCase:
    """An unlit lamp a wall lever beside it lights; the twin is written lit
    with nothing powering it, so the wake changes it."""
    steps = [("wake", 0), ("use", (1, 0, 0)),
             ("expect", _HERE, _LIT, 2)]
    return _case("part_lamp" + ("_twin" if lit else ""),
                 Part.lamp(_HERE, lit=lit),
                 [Part.lever((1, 0, 0), on="east"),
                  Part.block((2, 0, 0), _STONE)], steps,
                 "fail" if lit else "pass")


def _dust(dot: bool) -> RigCase:
    """A lone dust over smooth stone a ceiling lever powers, with a lamp on
    each of its four sides: a cross lights all four; the twin's dot lights
    none."""
    lever = (0, -2, 0)
    lamps = [_away(side, 1) for side in _SIDES]
    steps = ([("wake", 0), ("use", lever)]
             + [("expect", lamp, _LIT, 2) for lamp in lamps]
             + [("use", lever)]
             + [("expect", lamp, _DARK, 6) for lamp in lamps])
    return _case("part_dust" + ("_twin" if dot else ""),
                 Part.dust(_HERE, dot=dot),
                 [Part.block((0, -1, 0), _STONE),
                  Part.lever(lever, on="up")]
                 + [Part.lamp(lamp) for lamp in lamps], steps,
                 "fail" if dot else "pass")


def _block_twin() -> RigCase:
    """The plain block's twin: the lever rig toward east, whose block under
    test, smooth stone, becomes glass, which conducts nothing. Its rig is
    ``part_lever_on_east`` itself, which needs no second case."""
    rig = _hung("lever", "east", "east", "pass")
    under = Part.block(_away("east", 1), _GLASS)
    lever = Part.lever(_HERE, on="east")
    return RigCase("part_block_twin", under.kind, tuple(under.intent.items()),
                   Circuit([under, lever, Part.lamp(_away("east", 2)),
                            Part.block(_away("east", -1), _GLASS)],
                           name="part_block_twin"),
                   rig.steps, "fail")


def _twin_id(case_id: str, outcome: str) -> str:
    """``case_id``, a twin's ending ``"_twin"``."""
    return case_id if outcome == "pass" else case_id + "_twin"


def _hopper(into: str, outcome: str) -> RigCase:
    """An empty hopper sending ``into`` the chest on that side: one item
    put in it is in the chest within 16 ticks. It declares the items net
    from the hopper to the chest. The twin's hopper faces away from the
    chest -- north for one sending down, the chest still below it -- and
    the item stays in it."""
    chest = _away(into, 1)
    sends = into if outcome == "pass" else _TURNED_AWAY[into]
    steps = [("wake", 0), ("put", _HERE, stock.HELD, 1, 0),
             ("holds", chest, stock.HELD, 1, 16)]
    return _case(_twin_id(f"part_hopper_into_{into}", outcome),
                 Part.hopper(_HERE, into=sends),
                 [Part.chest(chest, front="north")]
                 + _casing((_HERE, chest)), steps, outcome,
                 nets=(Net("items", (_HERE,), (chest,), kind="items"),))


def _pulls(outcome: str) -> RigCase:
    """A hopper under a chest: one item put in the chest is in the hopper
    within 2 ticks, the hopper's pull at its next tick, and the chest is
    empty again. The twin's chest stands beside the hopper, which pulls
    nothing from it."""
    chest = (0, 1, 0) if outcome == "pass" else (1, 0, 0)
    steps = [("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"),
             ("holds", _HERE, None, 0, 0),
             ("put", chest, stock.HELD, 1, 0),
             ("holds", _HERE, stock.HELD, 1, 2, "pulled"),
             ("holds", chest, None, 0, 0), ("snapshot", "after")]
    return _case(_twin_id("part_hopper_pulls", outcome),
                 Part.hopper(_HERE, into="north"),
                 [Part.chest(chest, front="north")], steps, outcome)


def _locked(outcome: str) -> RigCase:
    """A hopper holding one item over a chest, locked by a floor lever
    beside it written thrown: it holds the item through a wait, and once
    the lever is thrown back it is unlocked within 2 ticks and the chest
    holds the item within 4. The twin is written unlocked with the lever
    off, so the item leaves the hopper while the rig is woken, and the rig
    is no longer as it was written."""
    locked = outcome == "pass"
    lever, chest = (1, 0, 0), (0, -1, 0)
    steps = [("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"),
             ("wait", 16), ("holds", chest, None, 0, 0), ("use", lever),
             ("expect", _HERE, _UNLOCKED, 2, "unlocked"),
             ("holds", chest, stock.HELD, 1, 4, "drained"),
             ("holds", _HERE, None, 0, 0), ("snapshot", "after")]
    return _case(_twin_id("part_hopper_locked", outcome),
                 Part.hopper(_HERE, into="down", items=[Stack(stock.HELD)],
                             enabled=not locked),
                 [Part.chest(chest, front="north"),
                  Part.lever(lever, on="down", powered=locked),
                  Part.block((1, -1, 0), _STONE)], steps, outcome)


def _dropper(firing: str, outcome: str) -> RigCase:
    """A dropper holding one item, a floor lever beside it: thrown, the
    lever fires it, and the chest it fires at holds the item within 10
    ticks. The twin's chest stands behind it, so the item flies out into
    the open."""
    lever = _away(_LEVER_SIDE[firing], 1)
    chest = _away(firing, 1 if outcome == "pass" else -1)
    steps = [("wake", 0), ("use", lever),
             ("holds", chest, stock.HELD, 1, 10)]
    return _case(_twin_id(f"part_dropper_firing_{firing}", outcome),
                 Part.dropper(_HERE, firing=firing,
                              items=[Stack(stock.HELD)]),
                 [Part.lever(lever, on="down"),
                  Part.chest(chest, front="north")]
                 + _casing((_HERE, lever, chest)), steps, outcome)


def _spills(outcome: str) -> RigCase:
    """A dropper holding one item, firing east over an open floor six
    cells long and five wide, the box above it kept clear: the button on
    it pressed, it is triggered at once, and the item lies in the box
    within 40 ticks, the dropper empty. The twin fires west, out of the
    box."""
    low, high = (1, 0, -2), (6, 1, 2)
    floor = [Part.block((x, -1, z), _STONE)
             for x in range(1, 7) for z in range(-2, 3)]
    volume = {(x, y, z): "drop" for x in range(1, 7) for y in (0, 1)
              for z in range(-2, 3)}
    steps = [("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"),
             ("lies", low, high, stock.HELD, 0, 0), ("press", (0, 1, 0)),
             ("expect", _HERE, _TRIGGERED, 0),
             ("lies", low, high, stock.HELD, 1, 40, "spilled"),
             ("holds", _HERE, None, 0, 0), ("snapshot", "after")]
    return _case(_twin_id("part_dropper_spills", outcome),
                 Part.dropper(_HERE,
                              firing="east" if outcome == "pass" else "west",
                              items=[Stack(stock.HELD)]),
                 [Part.button((0, 1, 0), on="down", block=_BUTTON)] + floor,
                 steps, outcome, volume=volume)


def _dispenser(firing: str, outcome: str) -> RigCase:
    """A dispenser holding a shulker box, a floor lever beside it: thrown,
    the lever fires it, and within 10 ticks the box stands in the cell in
    front of it, which the rig leaves empty -- no casing under one firing
    down. The twin fires out of the side behind it, its lever and casing
    the rig's."""
    lever = _away(_LEVER_SIDE[firing], 1)
    front = _away(firing, 1)
    steps = [("wake", 0), ("use", lever),
             ("block", front, stock.DISPENSED, 10)]
    return _case(_twin_id(f"part_dispenser_firing_{firing}", outcome),
                 Part.dispenser(_HERE, firing=firing if outcome == "pass"
                                else _BACK[firing],
                                items=[Stack(stock.DISPENSED)]),
                 [Part.lever(lever, on="down")]
                 + _casing((_HERE, lever), empty=(front,)), steps, outcome)


def _read(kind: str, outcome: str) -> RigCase:
    """A chest or a barrel (``kind``) holding one item, which a comparator
    behind it reads, written with the output one item reads and lighting
    the lamp in front of it: woken, nothing changes, the lamp lit. The
    twin holds nothing under the same declared rest values, so the wake
    changes the comparator and the lamp."""
    block = f"minecraft:{kind}"
    held = [Stack(stock.HELD)] if outcome == "pass" else ()
    under = (Part.chest(_HERE, front="north", items=held) if kind == "chest"
             else Part.barrel(_HERE, lid="up", items=held))
    comparator, lamp = (1, 0, 0), (2, 0, 0)
    steps = [("wake", 0), ("expect", lamp, _LIT, 0)]
    return _case(_twin_id(f"part_{kind}", outcome), under,
                 [Part.comparator(comparator, toward="east", powered=True,
                                  output=level_of(1, slots=slots_of(block))),
                  Part.lamp(lamp, lit=True)]
                 + _casing((_HERE, comparator, lamp)), steps, outcome)


def _smelts(kind: str, outcome: str) -> RigCase:
    """A furnace (``kind`` ``"furnace"``) or a blast furnace (``kind``
    ``"blast_furnace"``) given fuel and raw iron: within 260 ticks the
    chest the hopper under it carries the result into holds the ingot, the
    ticks it takes the rig's measure ``smelted``. The furnace's hopper turns
    east into a chest beside it, the blast furnace's sends down into a
    chest under it, so the two smokers of their twins -- a smoker has no
    recipe for raw iron, and smelts nothing -- stand in two layouts."""
    hopper = (0, -1, 0)
    chest = (1, -1, 0) if kind == "furnace" else (0, -2, 0)
    into = "east" if kind == "furnace" else "down"
    steps = [("wake", 0), ("put", _HERE, stock.FUEL, 1, 1),
             ("put", _HERE, stock.SMELTABLE, 1, 0),
             ("holds", chest, stock.SMELTED, 1, _SMELTING, "smelted")]
    return _case(_twin_id(f"part_{kind}_smelts", outcome),
                 Part.furnace(_HERE, front="north",
                              kind=kind if outcome == "pass" else "smoker"),
                 [Part.hopper(hopper, into=into),
                  Part.chest(chest, front="north")]
                 + _casing((_HERE, hopper, chest)), steps, outcome)


def _rests(held: str) -> RigCase:
    """An unlit furnace holding only fuel (``held`` ``"fuel"``) or only raw
    iron (``"input"``), which stays as it was written through a wait
    longer than the recipe's cooking time; the twin (``"both"``) holds
    both and is lit at its first tick."""
    items = {"fuel": {1: Stack(stock.FUEL)},
             "input": {0: Stack(stock.SMELTABLE)},
             "both": {0: Stack(stock.SMELTABLE), 1: Stack(stock.FUEL)}}[held]
    outcome = "fail" if held == "both" else "pass"
    steps = [("snapshot", "rest"), ("wake", 0), ("wait", _RESTING),
             ("unchanged", "rest")]
    return _case("part_furnace_rests_" + ("twin" if held == "both" else held),
                 Part.furnace(_HERE, front="north", items=items),
                 _casing((_HERE,)), steps, outcome)


def _comparator(toward: str, outcome: str) -> RigCase:
    """A comparator toward ``toward``, a floor lever behind it and a lamp
    in front of it, lit two ticks after the lever is thrown and dark again
    once it is thrown back; the twin is turned round, its input on the
    lamp's side."""
    lever, lamp = _away(toward, -1), _away(toward, 1)
    steps = [("wake", 0), ("expect", lamp, _DARK, 0),
             ("use", lever), ("delay", lever, _PULLED, lamp, _LIT, 2),
             ("expect", lamp, _LIT, 4),
             ("use", lever), ("expect", lamp, _DARK, 8)]
    return _case(_twin_id(f"part_comparator_toward_{toward}", outcome),
                 Part.comparator(_HERE, toward=toward if outcome == "pass"
                                 else OPPOSITE[toward]),
                 [Part.lever(lever, on="down"), Part.lamp(lamp)]
                 + _casing((lever, _HERE, lamp)), steps, outcome)


def _mode(outcome: str) -> RigCase:
    """A comparator toward east, a floor lever behind it, a lamp in front
    of it and a redstone block at its south side, a signal of 15 there:
    comparing, the lever's 15 against the side's 15 lights the lamp; the
    twin subtracts, 15 less 15, and the lamp stays dark."""
    lever, lamp, side = (-1, 0, 0), (1, 0, 0), (0, 0, 1)
    steps = [("wake", 0), ("expect", lamp, _DARK, 0), ("use", lever),
             ("expect", lamp, _LIT, 4)]
    return _case(_twin_id("part_comparator_mode", outcome),
                 Part.comparator(_HERE, toward="east",
                                 mode="compare" if outcome == "pass"
                                 else "subtract"),
                 [Part.lever(lever, on="down"), Part.lamp(lamp),
                  Part.block(side, "minecraft:redstone_block")]
                 + _casing((lever, _HERE, lamp, side)), steps, outcome)


def _fill(count: int) -> RigCase:
    """A chest holding ``count`` less one of stone, filled slot by slot,
    a comparator behind it written with the output it reads, the dust in
    front of it at that power: one stone put in, the dust comes to what
    ``count`` reads within 4 ticks, the rig's measure ``raised``. The
    three fills are one another's twins, each expecting its own levels."""
    slots = slots_of("minecraft:chest")
    stack = stack_size(stock.HELD)
    full, left = divmod(count - 1, stack)
    items = [Stack(stock.HELD, stack)] * full + (
        [Stack(stock.HELD, left)] if left else [])
    before = level_of(count - 1, slots=slots, stack=stack)
    after = level_of(count, slots=slots, stack=stack)
    comparator, dust = (1, 0, 0), (2, 0, 0)
    steps = [("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"),
             ("expect", dust, MappingProxyType({"power": str(before)}), 0),
             ("put", _HERE, stock.HELD, 1, (count - 1) // stack),
             ("expect", dust, MappingProxyType({"power": str(after)}), 4,
              "raised"), ("snapshot", "after")]
    return _case(f"part_comparator_fill_{count}",
                 Part.comparator(comparator, toward="east", powered=True,
                                 output=before),
                 [Part.chest(_HERE, front="north", items=items),
                  Part.dust(dust), Part.block((1, -1, 0), _STONE),
                  Part.block((2, -1, 0), _STONE)], steps, "pass")


def _framed(case_id: str, frame: Part, heading: str, output: int,
            outcome: str) -> RigCase:
    """``frame``, in its rig's first cell, read by a comparator toward
    ``heading`` through the block of smooth stone between them, written
    with ``output`` and powering the dust in front of it: woken, nothing
    changes, the dust at that power. A comparator reads through a conductor
    behind it only a frame two cells back that faces the way it reads
    (``ComparatorBlock.getInputSignal`` and the predicate of its
    ``getItemFrame``, javap 26.3), so a rig's frame hangs on the far side
    of the stone, facing away from it."""
    stone = _away(heading, 1)
    comparator, dust = _away(heading, 2), _away(heading, 3)
    steps = [("wake", 0),
             ("expect", dust, MappingProxyType({"power": str(output)}), 0)]
    return _case(case_id, frame,
                 [Part.block(stone, _STONE),
                  Part.comparator(comparator, toward=heading, powered=True,
                                  output=output),
                  Part.dust(dust)]
                 + _casing((_HERE, stone, comparator, dust)), steps, outcome)


def _turned(turns: int, outcome: str) -> RigCase:
    """An item frame holding a stick turned ``turns`` eighths, hung on the
    stone to its south, which the comparator reads as ``turns`` plus one;
    the twin's stick is turned one eighth more, and the comparator's
    declared output is wrong for it."""
    shown = turns if outcome == "pass" else (turns + 1) % 8
    return _framed(_twin_id(f"part_frame_turns_{turns}", outcome),
                   Part.frame(_HERE, on="south", item=Stack(stock.FRAMED),
                              turns=shown), "south", turns + 1, outcome)


def _faced(on: str, outcome: str) -> RigCase:
    """The turns-0 rig built hanging ``on`` its stone to that side; the
    twin's frame hangs on the floor in the same cell, facing up, which no
    comparator reads."""
    frame = Part.frame(_HERE, on=on if outcome == "pass" else "down",
                       item=Stack(stock.FRAMED))
    return _framed(_twin_id(f"part_frame_on_{on}", outcome), frame, on, 1,
                   outcome)


def _cart(kind: str, outcome: str) -> RigCase:
    """A minecart (``kind``) holding one item, standing on a hopper that
    sends east into a chest: the hopper takes the item from the cart above
    it, and the chest holds it within 40 ticks of the scenario's start,
    with nothing done to the rig. The twin's cart stands on the casing a
    cell beside the hopper, where the hopper takes nothing from it; and a
    plain minecart on the hopper holds nothing, so its case fails with no
    rig beside it."""
    hopper, chest, beside = (0, -1, 0), (1, -1, 0), (-1, -1, 0)
    items = () if kind == "plain" else [Stack(stock.HELD)]
    steps = [("wake", 0), ("holds", chest, stock.HELD, 1, 40)]
    stands = _HERE if outcome == "pass" or kind == "plain" else beside
    return _case(_twin_id(f"part_cart_{kind}",
                          "pass" if kind == "plain" else outcome),
                 Part.cart(stands, kind=kind, items=items),
                 [Part.hopper(hopper, into="east"),
                  Part.chest(chest, front="north")]
                 + _casing((hopper, chest, beside)), steps, outcome)


@functools.cache
def cases() -> tuple:
    """Every rig and twin, 146 :class:`RigCase` values, in a fixed order:
    the levers and buttons on each of the six faces, the torches on the
    block below and the four sides, the repeaters toward the four sides,
    each rig beside its twin; the repeater at delays 2 to 4; a plate of
    each class and its twin; the lamp, the dust and their twins; and the
    plain block's twin. Then the parts that hold or carry items, in the
    order the parts module names them, each rig beside its twin: the
    hoppers into each of their five sides, pulling and locked; the
    droppers firing each of the six sides, and spilling; the dispensers
    firing each of the six sides; the chest and the barrel read; the
    furnace and the blast furnace smelting, and the furnace at rest with
    fuel and with raw iron and their twin; the comparators toward the four
    sides, comparing, and reading three fills; the item frames at their
    eight turns, on three more sides, and the turns-0 rig's empty twin; and
    the hopper minecart, the chest minecart and the plain one. Built at the
    first call and kept."""
    found = []
    for kind in ("lever", "button"):
        for face in FACES:
            found.append(_hung(kind, face, face, "pass"))
            found.append(_hung(kind, face, _BACK[face], "fail"))
    for face in ("down",) + _SIDES:
        found.append(_torch(face, face, "pass"))
        found.append(_torch(face, "north" if face == "down"
                            else OPPOSITE[face], "fail"))
    for side in _SIDES:
        found.append(_repeater(side, False))
        found.append(_repeater(side, True))
    found.extend(_delay(delay) for delay in (2, 3, 4))
    for plate in _PLATES:
        found.append(_plate(plate, "pass"))
        found.append(_plate(plate, "fail"))
    found.extend((_lamp(False), _lamp(True), _dust(False), _dust(True),
                  _block_twin()))
    both = ("pass", "fail")
    for into in _TURNED_AWAY:
        found.extend(_hopper(into, outcome) for outcome in both)
    found.extend(_pulls(outcome) for outcome in both)
    found.extend(_locked(outcome) for outcome in both)
    for face in FACES:
        found.extend(_dropper(face, outcome) for outcome in both)
    found.extend(_spills(outcome) for outcome in both)
    for face in FACES:
        found.extend(_dispenser(face, outcome) for outcome in both)
    for kind in ("chest", "barrel"):
        found.extend(_read(kind, outcome) for outcome in both)
    for kind in ("furnace", "blast_furnace"):
        found.extend(_smelts(kind, outcome) for outcome in both)
    found.extend(_rests(held) for held in ("fuel", "input", "both"))
    for side in _SIDES:
        found.extend(_comparator(side, outcome) for outcome in both)
    found.extend(_mode(outcome) for outcome in both)
    found.extend(_fill(count) for count in _FILLS)
    for turns in range(8):
        found.extend(_turned(turns, outcome) for outcome in both)
    for side in _SIDES:
        if side != "south":
            found.extend(_faced(side, outcome) for outcome in both)
    found.append(_framed("part_frame_item_twin", Part.frame(_HERE, on="south"),
                         "south", 1, "fail"))
    for kind in ("hopper", "chest"):
        found.extend(_cart(kind, outcome) for outcome in both)
    found.append(_cart("plain", "fail"))
    return tuple(found)




# The motion rigs, family ``motion``.

#: Every still's timeout in a motion rig but the quasi rig's second: many
#: times the few ticks a travel shows as moving.
_STILL = 20

#: How long the quasi rig waits for the piston its second wake sets off.
_QUASI_STILL = 60

#: A piston's two rest values, as a state says them.
_OUT = MappingProxyType({"extended": "true"})
_IN = MappingProxyType({"extended": "false"})

#: Where a piston rig's twin turns its piston: a quarter turn clockwise,
#: seen from above, from the side its rig pushes out of, or north for one
#: pushing up or down -- so its arm goes out beside what the rig pushes.
_QUARTER = MappingProxyType({
    "down": "north", "up": "north", "north": "east", "east": "south",
    "south": "west", "west": "north",
})

_AIR = "minecraft:air"
_HEAD = "minecraft:piston_head"
_SLIME = "minecraft:slime_block"


def _feed(face: str) -> tuple:
    """A piston rig's feed toward ``face``: a block of smooth stone behind
    the piston and a lever hung on that stone's far side, ``on=face``,
    which powers the piston through the stone, and never hangs on the
    piston: a lever on its side pops when the base extends, the extended
    base's side being no full face (one on its back stayed through both
    travels when the game was asked, 2026-11-29, though the generated
    facts give a moving piston no sturdy face, asking it with no block
    entity). Returns the two parts and the lever's cell."""
    lever = _away(face, -2)
    return [Part.block(_away(face, -1), _STONE),
            Part.lever(lever, on=face)], lever


def _swept(*cells) -> dict:
    """The cells a rig keeps clear for what its piston moves."""
    return {cell: "sweep" for cell in cells}


def _pushed_out(face: str, lever, block: str) -> list:
    """The steps to a rig's pose ``out``: woken at rest, its lever pulled,
    the piston pushing ``face`` out, ``block`` two cells before it -- the
    step ``pushed`` -- and its head between."""
    return [("wake", 0), ("use", lever), ("still", _STILL, "extended"),
            ("expect", _HERE, _OUT, 0),
            ("block", _away(face, 2), block, 0, "pushed"),
            ("block", _away(face, 1), _HEAD, 0), ("snapshot", "out")]


def _back(lever, then: list) -> list:
    """The steps from a rig's pose ``out`` to its pose ``back``: the lever
    pulled back, the box still, ``then``, and the snapshot."""
    return ([("use", lever), ("still", _STILL, "retracted")] + then
            + [("snapshot", "back")])


def _pushing(face: str, outcome: str) -> RigCase:
    """A piston pushing ``face``, the granite before it pushed a cell on as
    its arm goes out and left there as the arm comes back. The twin's
    piston turned a quarter (:data:`_QUARTER`), its arm going out into the
    swept cell beside it, so the granite stays where it was."""
    feed, lever = _feed(face)
    u, u2 = _away(face, 1), _away(face, 2)
    pushing = face if outcome == "pass" else _QUARTER[face]
    granite = "minecraft:granite"
    steps = _pushed_out(face, lever, granite) + _back(lever, [
        ("expect", _HERE, _IN, 0), ("block", u2, granite, 0),
        ("block", u, _AIR, 0)])
    return _case(_twin_id(f"part_piston_pushing_{face}", outcome),
                 Part.piston(_HERE, pushing=pushing),
                 feed + [Part.block(u, granite)], steps, outcome,
                 volume=_swept(u2 if outcome == "pass"
                               else _away(_QUARTER[face], 1)))


def _sticky_pushing(face: str, outcome: str) -> RigCase:
    """A sticky piston pushing ``face``, the diorite before it pushed a cell
    on and pulled back as the arm comes back -- the step ``pulled``. The
    twin is the same rig with a plain piston, which leaves it."""
    feed, lever = _feed(face)
    u, u2 = _away(face, 1), _away(face, 2)
    diorite = "minecraft:diorite"
    steps = _pushed_out(face, lever, diorite) + _back(lever, [
        ("block", u, diorite, 0, "pulled"), ("block", u2, _AIR, 0)])
    return _case(_twin_id(f"part_sticky_pushing_{face}", outcome),
                 Part.piston(_HERE, pushing=face, sticky=outcome == "pass"),
                 feed + [Part.block(u, diorite)], steps, outcome,
                 volume=_swept(u2))


def _pushes_twelve(outcome: str) -> RigCase:
    """A piston pushing east a line of twelve andesite, the most a piston
    moves; the twin's line is thirteen, which holds it back, so its step
    ``went_out`` fails."""
    feed, lever = _feed("east")
    count = 12 if outcome == "pass" else 13
    andesite = "minecraft:andesite"
    steps = [("wake", 0), ("use", lever), ("still", _STILL, "extended"),
             ("expect", _HERE, _OUT, 0, "went_out"),
             ("block", _away("east", 13), andesite, 0), ("snapshot", "out")]
    return _case(_twin_id("part_piston_pushes_12", outcome),
                 Part.piston(_HERE, pushing="east"),
                 feed + [Part.block(_away("east", n), andesite)
                         for n in range(1, count + 1)], steps, outcome,
                 volume=_swept(_away("east", count + 1)))


def _blocked(what: str, outcome: str) -> RigCase:
    """A piston pushing east into what it cannot push (``what``
    ``"obsidian"`` or ``"chest"``), held back: its step ``held_back``. The
    twin's blackstone or bookshelf, in its place, is pushed."""
    feed, lever = _feed("east")
    u = _away("east", 1)
    if outcome == "pass":
        block = "minecraft:obsidian" if what == "obsidian" else "minecraft:chest"
        held = (Part.block(u, block) if what == "obsidian"
                else Part.chest(u, front="north"))
    else:
        block = ("minecraft:blackstone" if what == "obsidian"
                 else "minecraft:bookshelf")
        held = Part.block(u, block)
    steps = [("wake", 0), ("use", lever), ("still", _STILL, "held"),
             ("expect", _HERE, _IN, 0, "held_back"), ("block", u, block, 0),
             ("snapshot", "held")]
    return _case(_twin_id(f"part_piston_blocked_{what}", outcome),
                 Part.piston(_HERE, pushing="east"), feed + [held], steps,
                 outcome, volume=_swept(_away("east", 2)))


def _carries(rig: str, outcome: str) -> RigCase:
    """A piston pushing east a sticky carrier with a block on top of it:
    ``"slime_carries"`` slime carrying granite and ``"honey_carries"``
    honey carrying diorite, each block on top carried to the cell over the
    carrier's -- the step ``carried`` -- and ``"slime_leaves_honey"``
    slime leaving the honey on it, which sticks to no slime -- the step
    ``left``. Each twin: polished andesite for the slime, polished diorite
    for the honey, and slime for the honey on top."""
    feed, lever = _feed("east")
    u, u2 = _away("east", 1), _away("east", 2)
    up, up2 = _plus(u, (0, 1, 0)), _plus(u2, (0, 1, 0))
    passing = outcome == "pass"
    if rig == "slime_carries":
        carrier = (Part.slime(u) if passing
                   else Part.block(u, "minecraft:polished_andesite"))
        top = Part.block(up, "minecraft:granite")
        holds = [("block", up2, "minecraft:granite", 0, "carried")]
    elif rig == "honey_carries":
        carrier = (Part.honey(u) if passing
                   else Part.block(u, "minecraft:polished_diorite"))
        top = Part.block(up, "minecraft:diorite")
        holds = [("block", up2, "minecraft:diorite", 0, "carried")]
    else:
        carrier = Part.slime(u)
        top = Part.honey(up) if passing else Part.slime(up)
        holds = [("block", u2, _SLIME, 0), ("block", up2, _AIR, 0, "left")]
    steps = ([("wake", 0), ("use", lever), ("still", _STILL, "extended")]
             + holds + [("snapshot", "out")])
    case_id = _twin_id(f"part_{rig}", outcome)
    return RigCase(case_id, carrier.kind, tuple(carrier.intent.items()),
                   Circuit([carrier, Part.piston(_HERE, pushing="east"), top]
                           + feed, name=case_id,
                           volume=_swept(u2, up2)),
                   tuple(steps), outcome)


def _quasi(outcome: str) -> RigCase:
    """A piston pushing east whose lever powers the cell two above it,
    which the piston reads and no update of the lever reaches: it stands
    armed and goes out at the second wake, three cells changing. The twin's
    stone and lever stand one higher, out of its reach, so its second wake
    changes nothing."""
    up = 2 if outcome == "pass" else 3
    stone, lever = (0, up, 0), (0, up + 1, 0)
    u, u2 = _away("east", 1), _away("east", 2)
    steps = [("wake", 0), ("use", lever), ("still", _STILL, "armed"),
             ("expect", _HERE, _IN, 0), ("snapshot", "armed"), ("wake", 3),
             ("still", _QUASI_STILL), ("block", u2, "minecraft:tuff", 0),
             ("snapshot", "moved")]
    volume = _swept(u2)
    volume[(0, 1, 0)] = "clear"
    return _case(_twin_id("part_piston_quasi", outcome),
                 Part.piston(_HERE, pushing="east"),
                 [Part.block(u, "minecraft:tuff"), Part.block(stone, _STONE),
                  Part.lever(lever, on="down")], steps, outcome,
                 volume=volume)


def _jammed(outcome: str) -> RigCase:
    """A piston pushing east, powered by a block of redstone behind it,
    retracted and at rest against the obsidian it cannot push: the rest
    rule's exception, settled. The twin's cobbled deepslate, in its place,
    lets the wake push it out, three cells changing."""
    u = _away("east", 1)
    block = ("minecraft:obsidian" if outcome == "pass"
             else "minecraft:cobbled_deepslate")
    steps = [("snapshot", "rest"), ("wake", 0), ("unchanged", "rest"),
             ("still", _STILL, "settled"), ("snapshot", "after")]
    return _case(_twin_id("part_piston_jammed", outcome),
                 Part.piston(_HERE, pushing="east"),
                 [Part.block(_away("east", -1), "minecraft:redstone_block"),
                  Part.block(u, block)], steps, outcome,
                 volume=_swept(_away("east", 2)))


def _pull(rig: str, outcome: str) -> RigCase:
    """A sticky piston pushing east, fed as every piston rig is, at each of
    the pull's four outcomes:

    * ``"leaves_glazed"``: magenta glazed terracotta, pushed and never
      pulled -- the step ``left_out``; the twin's polished granite is
      pulled back;
    * ``"pulls_piston"``: a piston pushing up, pulled back whatever its
      push reaction -- the step ``pulled_piston``; the twin's pusher is not
      sticky;
    * ``"leaves_obsidian"``: obsidian two before it, which cannot be pushed
      toward it and so is not pulled -- the step ``left_ahead``; the twin's
      diorite is pulled in;
    * ``"pull_blocked"``: slime pushed out under a block of stone, left
      there with the arm gone, since the stone it would drag meets the
      obsidian the slime left behind -- the step ``left_slime``; the
      twin, with no obsidian, brings both back;
    * ``"pulls_nothing"``: nothing two before it, the arm gone -- the step
      ``arm_gone``; the twin's calcite is pulled in."""
    feed, lever = _feed("east")
    u, u2 = _away("east", 1), _away("east", 2)
    up, up2 = _plus(u, (0, 1, 0)), _plus(u2, (0, 1, 0))
    passing = outcome == "pass"
    sticky = True
    swept = [u2]
    if rig == "leaves_glazed":
        block = ("minecraft:magenta_glazed_terracotta" if passing
                 else "minecraft:polished_granite")
        parts = [Part.block(u, block)]
        steps = _pushed_out("east", lever, block) + _back(lever, [
            ("block", u2, block, 0, "left_out"), ("block", u, _AIR, 0)])
    elif rig == "pulls_piston":
        sticky = passing
        parts = [Part.piston(u, pushing="up")]
        steps = _pushed_out("east", lever, "minecraft:piston") + _back(lever, [
            ("block", u, "minecraft:piston", 0, "pulled_piston"),
            ("block", u2, _AIR, 0)])
    elif rig == "pull_blocked":
        parts = [Part.slime(u), Part.block(up2, "minecraft:stone")]
        if passing:
            parts.insert(1, Part.block(up, "minecraft:obsidian"))
        else:
            swept.append(up)
        steps = _pushed_out("east", lever, _SLIME) + _back(lever, [
            ("block", u2, _SLIME, 0, "left_slime"),
            ("block", up2, "minecraft:stone", 0), ("block", u, _AIR, 0)])
    else:
        swept = [u]
        if rig == "leaves_obsidian":
            block = "minecraft:obsidian" if passing else "minecraft:diorite"
            parts = [Part.block(u2, block)]
            then = [("block", u2, block, 0, "left_ahead"),
                    ("block", u, _AIR, 0)]
        else:
            parts = [] if passing else [Part.block(u2, "minecraft:calcite")]
            if passing:
                swept.append(u2)
            then = [("block", u, _AIR, 0, "arm_gone"),
                    ("expect", _HERE, _IN, 0)]
        steps = ([("wake", 0), ("use", lever), ("still", _STILL, "extended"),
                  ("block", u, _HEAD, 0), ("snapshot", "out")]
                 + _back(lever, then))
    return _case(_twin_id(f"part_sticky_{rig}", outcome),
                 Part.piston(_HERE, pushing="east", sticky=sticky),
                 feed + parts, steps, outcome, volume=_swept(*swept))


@functools.cache
def motion_cases() -> tuple:
    """The motion rigs, family ``motion``: 50 :class:`RigCase` values, each
    rig beside its twin, in a fixed order, run in the identity frame alone.
    Every piston stands in air but for what its rig names -- a piston
    needs no floor, and slime would carry one off -- and is fed by a lever
    hung on a block of smooth stone behind it, never on the piston, which
    pops a lever hung on its side when the base extends. In order:

    * a piston pushing each of the six faces, the granite before it pushed
      a cell on and left there (12);
    * a sticky piston pushing each of the six faces, the diorite before it
      pulled back (12);
    * a piston pushing twelve andesite, its twin thirteen (2);
    * a piston held back by obsidian and by a chest (4);
    * slime carrying granite, honey carrying diorite, and slime leaving
      the honey on it (6);
    * quasi-connectivity: a piston armed by power two above it, going out
      at the next update (2);
    * a jammed piston: powered, retracted and at rest against obsidian (2);
    * the pull's four outcomes: a block pushed and never pulled, a piston
      pulled, nothing pulled, and a pull that does not resolve, whose arm
      goes and nothing comes (10).

    No rig declares a stroke: :data:`MOTION_TRAVELS`, :data:`MOTION_HELD`
    and :data:`MOTION_TWIN_FAILS` say what each is built to show. No two
    share a layout, with one another or with a rig of :func:`cases`, which
    stays the 146 of family ``parts``. Built at the first call and kept."""
    found = []
    for face in FACES:
        found.extend(_pushing(face, outcome) for outcome in ("pass", "fail"))
    for face in FACES:
        found.extend(_sticky_pushing(face, outcome)
                     for outcome in ("pass", "fail"))
    both = ("pass", "fail")
    found.extend(_pushes_twelve(outcome) for outcome in both)
    for what in ("obsidian", "chest"):
        found.extend(_blocked(what, outcome) for outcome in both)
    for rig in ("slime_carries", "honey_carries", "slime_leaves_honey"):
        found.extend(_carries(rig, outcome) for outcome in both)
    found.extend(_quasi(outcome) for outcome in both)
    found.extend(_jammed(outcome) for outcome in both)
    for rig in ("leaves_glazed", "pulls_piston", "leaves_obsidian",
                "pull_blocked", "pulls_nothing"):
        found.extend(_pull(rig, outcome) for outcome in both)
    return tuple(found)


#: For each motion rig, by id, every pose its scenario takes and the
#: travels the game must show at it, each a local cell and a word of
#: ``scenario.TRAVELS``: ``{id: ((pose, ((cell, word), ...)), ...)}``, a
#: pose with none listed empty. 79 travels in all, and 7 poses with none.
#: Written by hand from the rigs and the game's bytecode; what the game
#: showed is held to it by the probe and by the vendored records.
MOTION_TRAVELS = MappingProxyType({
    "part_piston_pushing_down": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_down_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_up": (("out", (((0, 0, 0), "extend"),)),
                               ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_up_twin": (("out", (((0, 0, 0), "extend"),)),
                                    ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_north": (("out", (((0, 0, 0), "extend"),)),
                                  ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_north_twin": (("out", (((0, 0, 0), "extend"),)),
                                       ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_south": (("out", (((0, 0, 0), "extend"),)),
                                  ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_south_twin": (("out", (((0, 0, 0), "extend"),)),
                                       ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_west": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_west_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_east": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushing_east_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_down": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_down_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_up": (("out", (((0, 0, 0), "extend"),)),
                               ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_up_twin": (("out", (((0, 0, 0), "extend"),)),
                                    ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_north": (("out", (((0, 0, 0), "extend"),)),
                                  ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_north_twin": (("out", (((0, 0, 0), "extend"),)),
                                       ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_south": (("out", (((0, 0, 0), "extend"),)),
                                  ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_south_twin": (("out", (((0, 0, 0), "extend"),)),
                                       ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_west": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_west_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_east": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pushing_east_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_piston_pushes_12": (("out", (((0, 0, 0), "extend"),)),),
    "part_piston_pushes_12_twin": (("out", ()),),
    "part_piston_blocked_obsidian": (("held", ()),),
    "part_piston_blocked_obsidian_twin": (("held", (((0, 0, 0), "extend"),)),),
    "part_piston_blocked_chest": (("held", ()),),
    "part_piston_blocked_chest_twin": (("held", (((0, 0, 0), "extend"),)),),
    "part_slime_carries": (("out", (((0, 0, 0), "extend"),)),),
    "part_slime_carries_twin": (("out", (((0, 0, 0), "extend"),)),),
    "part_honey_carries": (("out", (((0, 0, 0), "extend"),)),),
    "part_honey_carries_twin": (("out", (((0, 0, 0), "extend"),)),),
    "part_slime_leaves_honey": (("out", (((0, 0, 0), "extend"),)),),
    "part_slime_leaves_honey_twin": (("out", (((0, 0, 0), "extend"),)),),
    "part_piston_quasi": (("armed", ()),
                          ("moved", (((0, 0, 0), "extend"),))),
    "part_piston_quasi_twin": (("armed", ()), ("moved", ())),
    "part_piston_jammed": (("after", ()),),
    "part_piston_jammed_twin": (("after", (((0, 0, 0), "extend"),)),),
    "part_sticky_leaves_glazed": (("out", (((0, 0, 0), "extend"),)),
                                  ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_leaves_glazed_twin": (("out", (((0, 0, 0), "extend"),)),
                                       ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pulls_piston": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pulls_piston_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_leaves_obsidian": (("out", (((0, 0, 0), "extend"),)),
                                    ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_leaves_obsidian_twin": (("out", (((0, 0, 0), "extend"),)),
                                         ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pull_blocked": (("out", (((0, 0, 0), "extend"),)),
                                 ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pull_blocked_twin": (("out", (((0, 0, 0), "extend"),)),
                                      ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pulls_nothing": (("out", (((0, 0, 0), "extend"),)),
                                  ("back", (((0, 0, 0), "retract"),))),
    "part_sticky_pulls_nothing_twin": (("out", (((0, 0, 0), "extend"),)),
                                       ("back", (((0, 0, 0), "retract"),))),
})

#: The travels the game refuses, by rig id, each asked of the layout as
#: placed, extending: ``{id: (reason, local cell)}``, the reason and the
#: cell the resolver stops at. The partner of each -- the rig of the
#: first, the twins of the other three -- resolves as placed.
MOTION_HELD = MappingProxyType({
    "part_piston_pushes_12_twin": ("limit", (13, 0, 0)),
    "part_piston_blocked_obsidian": ("start", (1, 0, 0)),
    "part_piston_blocked_chest": ("start", (1, 0, 0)),
    "part_piston_jammed": ("start", (1, 0, 0)),
})

#: Each motion twin's first failure in every copy, by twin id, as the
#: probe's judge words a failure: ``{id: (step, local cell, found)}`` --
#: the deciding step's name, which the rig gives it so that it is stable,
#: the cell it reads and the state it finds there. A wake's failure has no
#: name of its own, no cell and no state found: its step is ``"the wake"``
#: and what it found is the judge's sentence, how many cells it changed
#: against the ``wake n`` it asked -- for the quasi twin its second wake's
#: ``wake 3``, which tells it from its first, and for the jammed twin its
#: ``wake 0``, naming the first cell changed as the driver lists a reading
#: of the box, x fastest, so the piston at ``HERE`` before its arm and
#: what it pushed (all three change in one block event, and the probe's
#: twin check held it in every copy). Every step before the deciding
#: one holds in every copy, which is the point: each twin fails by what it
#: was built to show, and never by a lever that popped, a still that timed
#: out or a piston nobody powered.
MOTION_TWIN_FAILS = MappingProxyType({
    "part_piston_pushing_down_twin": ("pushed", (0, -2, 0), "minecraft:air"),
    "part_piston_pushing_up_twin": ("pushed", (0, 2, 0), "minecraft:air"),
    "part_piston_pushing_north_twin": ("pushed", (0, 0, -2), "minecraft:air"),
    "part_piston_pushing_south_twin": ("pushed", (0, 0, 2), "minecraft:air"),
    "part_piston_pushing_west_twin": ("pushed", (-2, 0, 0), "minecraft:air"),
    "part_piston_pushing_east_twin": ("pushed", (2, 0, 0), "minecraft:air"),
    "part_sticky_pushing_down_twin": ("pulled", (0, -1, 0), "minecraft:air"),
    "part_sticky_pushing_up_twin": ("pulled", (0, 1, 0), "minecraft:air"),
    "part_sticky_pushing_north_twin": ("pulled", (0, 0, -1), "minecraft:air"),
    "part_sticky_pushing_south_twin": ("pulled", (0, 0, 1), "minecraft:air"),
    "part_sticky_pushing_west_twin": ("pulled", (-1, 0, 0), "minecraft:air"),
    "part_sticky_pushing_east_twin": ("pulled", (1, 0, 0), "minecraft:air"),
    "part_piston_pushes_12_twin": (
        "went_out", (0, 0, 0), "minecraft:piston[extended=false,facing=east]"),
    "part_piston_blocked_obsidian_twin": (
        "held_back", (0, 0, 0), "minecraft:piston[extended=true,facing=east]"),
    "part_piston_blocked_chest_twin": (
        "held_back", (0, 0, 0), "minecraft:piston[extended=true,facing=east]"),
    "part_slime_carries_twin": ("carried", (2, 1, 0), "minecraft:air"),
    "part_honey_carries_twin": ("carried", (2, 1, 0), "minecraft:air"),
    "part_slime_leaves_honey_twin": ("left", (2, 1, 0),
                                     "minecraft:slime_block"),
    "part_piston_quasi_twin": (
        "the wake", None, "the wake changed 0 cells, where 3 were asked"),
    "part_piston_jammed_twin": (
        "the wake", None,
        "the wake changed 3 cells, first (0, 0, 0) from "
        "minecraft:piston[extended=false,facing=east] to "
        "minecraft:piston[extended=true,facing=east]"),
    "part_sticky_leaves_glazed_twin": ("left_out", (2, 0, 0), "minecraft:air"),
    "part_sticky_pulls_piston_twin": ("pulled_piston", (1, 0, 0),
                                      "minecraft:air"),
    "part_sticky_leaves_obsidian_twin": ("left_ahead", (2, 0, 0),
                                         "minecraft:air"),
    "part_sticky_pull_blocked_twin": ("left_slime", (2, 0, 0),
                                      "minecraft:air"),
    "part_sticky_pulls_nothing_twin": ("arm_gone", (1, 0, 0),
                                       "minecraft:calcite"),
})
