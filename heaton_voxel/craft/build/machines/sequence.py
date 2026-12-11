"""The spine: a floor lever and one line of repeaters, with stations that
stand in the line as its blocks, each changing at a tick the line's delays
say.

What stands here is no rule but the layout two rules share --
:class:`~.music.NoteSequencer`, whose stations are note blocks, and the
firework show beside it, whose stations are dispensers -- and the
arithmetic of when each station changes. :func:`spine` lays the lever, the
repeaters and the casing course under them, and says which cells the
stations stand in; the rule lays each station and what it stands on.

**The layout**, local ``(across, up, out)`` designed facing south --
across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
course the machine may write; the line runs along across:

======================  ===================================================
``(0, 0, 0)``           a floor lever, the port ``start``, on casing at
                        ``(0, -1, 0)``
then, for each beat     ``ceil(after / 4)`` repeaters along across, each
                        of delay 1 to 4 pointing east, their delays
                        summing to the beat's ``after``, casing under each;
                        then the beat's **station** cell, the line's next
                        block, and up to two more beside it at out +1 and
                        out -1, in that order
======================  ===================================================

The stand the lever is worked from is :data:`STAND`, the world's floor
block west of the lever. Every casing cell plays the role ``course``
(:mod:`.casing`); the constructor of a rule holds its casing to the role
``line`` besides (:func:`kept_casing`), since a floor lever and repeaters
stand on it. No dust, no piston and no torch: the layout is not
positional, so one copy an execution covers every site.

**How it moves** (javap 26.4). A repeater facing a block powers it
strongly, so the repeater before a station powers the block in the line,
the stations beside it read that in the same tick, and the repeater after
it reads it as its input: the line carries on through each station. A
repeater of delay ``d`` turns ``2 d`` game ticks after its input, both
ways. So station ``k`` changes ``T_k = 2 x (after_0 + ... + after_k)``
game ticks after the lever (:func:`ticks`), rising when the lever is
pulled and falling when it is pushed back, which is what the group's
``lines`` prototype measured in every copy (2026-12-11).

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from .casing import keep, unfit
from .parts import Part
from .pistons import _one_block, _written

__all__ = ["DOORSTEP", "LEVER", "LEVER_BLOCK", "MOST_STATIONS", "STAND",
           "Spine", "delays", "kept_casing", "spine", "ticks"]

#: The floor lever, the port ``start``, local ``(across, up, out)``.
LEVER = (0, 0, 0)
#: The casing block the lever stands on.
LEVER_BLOCK = (0, -1, 0)
#: The world's floor block a player stands on to work the lever: west of
#: it, the line's own end.
STAND = (-1, -1, 0)
#: A floor block a session may walk from to the stand: two west of the
#: lever.
DOORSTEP = (-2, -1, 0)

#: The most stations a beat holds: one in the line and one each side.
MOST_STATIONS = 3

#: The out of each station of a beat, in the order a beat's stations are
#: given: the line first, then out +1, then out -1.
_OUTS = (0, 1, -1)

#: The longest delay one repeater gives, in redstone ticks.
_LONGEST = 4

#: The casing role of every casing cell, and the role a rule's casing is
#: held to besides, since a floor lever and repeaters stand on it.
_COURSE = "course"
_LINE = "line"


class Spine(NamedTuple):
    """What :func:`spine` lays, and where the stations go."""

    #: The lever, the casing under it, and every repeater with the casing
    #: under it, in the order of the line.
    parts: tuple
    #: Each beat's station cells, beat 0's first: each a tuple of one to
    #: three cells, the cell in the line first, then out +1, then out -1.
    stations: tuple
    #: Each beat's repeaters, beat 0's first, in the order of the line.
    repeaters: tuple
    #: The tick each beat's stations change, counted from the lever:
    #: :func:`ticks` of the afters.
    ticks: tuple
    #: The across of the last station: the line runs from 0 to here.
    end: int


def _after(after, what: str) -> int:
    """``after`` as a beat keeps it, or the refusal; ``what`` names it, as
    ``"beat 3's after"``."""
    if isinstance(after, bool) or not isinstance(after, int):
        raise TypeError(f"{what} is a whole number of redstone ticks since "
                        f"the beat before, not {after!r}")
    if after < 1:
        raise NBTError(f"{what} is 1 redstone tick or more -- each beat "
                       f"stands behind a repeater of its own -- not {after}")
    return after


def delays(after) -> tuple:
    """The delays of the repeaters before a beat that comes ``after``
    redstone ticks behind the one before it: ``ceil(after / 4)`` of them,
    each 4 but the last, which takes what is left (``delays(6)`` is ``(4,
    2)``). ``after`` that is no whole number is a ``TypeError``, and one
    under 1 an ``NBTError``."""
    left = _after(after, "a beat's after")
    found = []
    while left:
        delay = min(_LONGEST, left)
        found.append(delay)
        left -= delay
    return tuple(found)


def ticks(afters) -> tuple:
    """The game tick each beat's stations change at, counted from the
    lever, rising and falling alike: ``T_k = 2 x (after_0 + ... +
    after_k)``, since a repeater of delay ``d`` turns ``2 d`` game ticks
    after its input. ``ticks((1, 2, 4))`` is ``(2, 6, 14)``."""
    found, total = [], 0
    for beat, after in enumerate(afters):
        total += 2 * _after(after, f"beat {beat}'s after")
        found.append(total)
    return tuple(found)


def kept_casing(casing, rule: str) -> BlockState:
    """``casing`` as a rule on the spine keeps it, ``rule`` naming the rule
    the refusals speak for: refused as a Mix or a Material, then held to
    the role ``line`` (:func:`.casing.keep`), since a floor lever and
    repeaters stand on it, and to the role ``course``
    (:func:`.casing.unfit`), which every casing cell plays."""
    _one_block(casing, "casing", rule)
    kept = keep(casing, _LINE, rule=rule,
                stands="its lever and its repeaters stand on",
                probe=LEVER_BLOCK)
    why = unfit(kept, _COURSE)
    if why is not None:
        raise NBTError(f"{rule} refuses casing={_written(casing)}: {why}")
    return kept


def spine(afters, widths, casing: BlockState, *, turned=None) -> Spine:
    """The spine of a line of ``len(afters)`` beats, beat ``k`` coming
    ``afters[k]`` redstone ticks behind the one before (the lever, for beat
    0) and holding ``widths[k]`` stations, 1 to 3.

    ``casing`` is a kept casing (:func:`kept_casing`), laid under the
    lever and every repeater. ``turned``, a beat's index or None, turns
    the repeater right before that beat's station round, its signal
    leaving west: a twin's line, which never reaches that beat or any
    after it.

    Refused: no beats, or ``afters`` and ``widths`` of different lengths
    (an ``NBTError``); an ``after`` that is no whole number or a width
    that is none (a ``TypeError``); an ``after`` under 1 or a width
    outside 1 to 3 (an ``NBTError``); a ``turned`` that is no beat's
    index (an ``NBTError``)."""
    afters, widths = tuple(afters), tuple(widths)
    if not afters:
        raise NBTError("a spine has one beat or more, and these afters name "
                       "none")
    if len(afters) != len(widths):
        raise NBTError(f"a spine's afters and widths are one a beat: "
                       f"{len(afters)} afters, {len(widths)} widths")
    if turned is not None and (isinstance(turned, bool)
                               or not isinstance(turned, int)
                               or not 0 <= turned < len(afters)):
        raise NBTError(f"a spine turns the repeater before one of its "
                       f"beats, 0 to {len(afters) - 1}, not {turned!r}")
    parts = [Part.block(LEVER_BLOCK, casing, casing=_COURSE),
             Part.lever(LEVER, on="down")]
    stations, repeaters = [], []
    x = 0
    for beat, (after, width) in enumerate(zip(afters, widths)):
        _after(after, f"beat {beat}'s after")
        if isinstance(width, bool) or not isinstance(width, int):
            raise TypeError(f"beat {beat}'s width is how many stations it "
                            f"holds, 1 to {MOST_STATIONS}, not {width!r}")
        if not 1 <= width <= MOST_STATIONS:
            raise NBTError(f"beat {beat} holds 1 to {MOST_STATIONS} "
                           f"stations -- one in the line and one each side "
                           f"-- not {width}")
        chain = delays(after)
        here = []
        for n, delay in enumerate(chain):
            x += 1
            last = n == len(chain) - 1
            toward = "west" if turned == beat and last else "east"
            parts += [Part.block((x, -1, 0), casing, casing=_COURSE),
                      Part.repeater((x, 0, 0), toward=toward, delay=delay)]
            here.append((x, 0, 0))
        x += 1
        repeaters.append(tuple(here))
        stations.append(tuple((x, 0, out) for out in _OUTS[:width]))
    return Spine(parts=tuple(parts), stations=tuple(stations),
                 repeaters=tuple(repeaters), ticks=ticks(afters), end=x)
