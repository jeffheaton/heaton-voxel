"""The part rigs: each part put to the game, beside a twin built to fail.

Every constructor of :class:`~.parts.Part` maps an intent -- ``toward=``,
``on=``, ``delay=``, ``dot=``, a lamp's ``lit`` -- to a state, and the
mapping is held three ways: to the generated facts, to every frame a
circuit is placed by, and to the game itself, here. A **rig** is the
smallest circuit in which the part's intent decides what the game does: a
lever on a block of smooth stone (a conductor) powering a lamp beyond it,
a repeater fed from its input side lighting a lamp at its output, a torch
put out by the block it stands on. Its **twin** is the same rig with the
intent turned the other way -- the lever hung on glass, which conducts
nothing; the repeater facing back -- which must fail in the game, in every
copy of every run: a rig that holds both ways proves nothing.

:func:`cases` gives the 54 cases (lever 12, button 12, torch 10, repeater
8, delay 3, plate 4, lamp 2, dust 2, and the block's twin), each a
:class:`RigCase` whose circuit is built by the public constructors, so a
part's rig changes with the part and the digest its verdict is pinned to
fails by name. Each is unplaced and run in the identity frame only: a rig
turned is another heading's rig, which runs anyway. No two cases, rigs and
twins together, share a layout: a verdict is keyed by a layout's digest
and the frame, and every rig runs in one frame.

A case's ``steps`` are neutral tuples in :data:`STEP_VERBS`, cells local
to its circuit; ``tools/probe_machines.py`` compiles them into the
harness's own scenario language:

* ``("wake", n)`` -- every cell given one update; the case holds only if
  exactly ``n`` cells change, so a rig is written at rest;
* ``("use", cell)`` -- the lever there pulled;
* ``("press", cell)`` -- the button there pressed;
* ``("drop", cell, item, count)`` -- ``count`` of ``item`` dropped into
  ``cell`` from above its center;
* ``("expect", cell, props, within)`` -- within ``within`` game ticks of the
  stimulus before it, the state at ``cell`` has every property of
  ``props``; 0 means now;
* ``("delay", cell_a, props_a, cell_b, props_b, ticks)`` -- after the
  stimulus before it, ``cell_b`` first shows ``props_b`` exactly ``ticks``
  after ``cell_a`` first shows ``props_a``.

Importing this module builds nothing; it imports nothing of the harness.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import functools
from types import MappingProxyType
from typing import NamedTuple

from ...block_facts import FACES
from ...geometry import OPPOSITE
from .circuit import Circuit
from .parts import Part

__all__ = ["RigCase", "STEP_VERBS", "cases"]

#: The verbs a rig's steps are written in, in the order the module
#: docstring gives them.
STEP_VERBS = ("wake", "use", "press", "drop", "expect", "delay")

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
#: conducts nothing.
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
          outcome: str) -> RigCase:
    """A case of ``parts``, ``under`` the part it puts to the game among
    them, named ``case_id``."""
    return RigCase(case_id, under.kind, tuple(under.intent.items()),
                   Circuit([under] + parts, name=case_id), tuple(steps),
                   outcome)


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


@functools.cache
def cases() -> tuple:
    """Every rig and twin, 54 :class:`RigCase` values, in a fixed order:
    the levers and buttons on each of the six faces, the torches on the
    block below and the four sides, the repeaters toward the four sides,
    each rig beside its twin; the repeater at delays 2 to 4; a plate of
    each class and its twin; the lamp, the dust and their twins; and the
    plain block's twin. Built at the first call and kept."""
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
    return tuple(found)
