"""Sensors: the machines that answer a change in the world rather than a
hand on a lever -- family ``sensors``.

Each rule here is a value, as every machine rule is: named by the
materials it asks for, it gives the :class:`~.circuit.Circuit` it lays,
the twin built to fail beside it, and the scenarios the game's test server
is asked, so the probe (``tools/probe_machines.py --family sensors``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`ObserverTap`, a slice: it answers no request of the catalog,
and proves the observer part (``Part.observer``) in the game, as
``LampSwitch`` proves the signal and ``HopperRun`` items. It is the
observer's part rig made a catalog slice, so that the ``--family`` path
runs it and the ``parts`` family is not vendored again.

**Where the design came from.**

* ``ObserverTap``: a floor lever in the cell an observer watches, and a
  redstone lamp behind the observer -- the game's own ``ObserverBlock``
  (``updateShape`` starts its pulse for a shape update from the side it
  faces; ``tick`` powers it, then clears it; ``getSignal`` and
  ``getDirectSignal`` give 15 only out of the side opposite its facing;
  javap 26.3), ``LeverBlock`` and ``RedstoneLampBlock``. Ours: the three
  layouts, one for each axis an observer can watch along. Its verdicts:
  ``fixtures/machines/sensors.json``, written by ``python
  tools/probe_machines.py --version 26.3 --family sensors`` on
  2026-11-30.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from .casing import keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block
from .scenario import (
    Expect,
    Sample,
    Scenario,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)

__all__ = ["ObserverTap"]

#: The rule's name, as its refusals say it.
_RULE = "ObserverTap"

#: The casing role of every casing cell (``casing.ROLES``).
_ROLE = "line"

#: Each side an observer is laid watching, and its layout's local cells:
#: ``(lever, observer, lamp, casing cells)``, designed facing south --
#: across +x, out +z -- with ``up=0`` the feet cell.
_LAYOUTS = MappingProxyType({
    "north": ((0, 0, 0), (0, 0, 1), (0, 0, 2),
              ((0, -1, 0), (0, -1, 1), (0, -1, 2))),
    "up": ((0, 1, 0), (0, 0, 0), (0, -1, 0), ()),
    "down": ((0, 0, 0), (0, 1, 0), (0, 2, 0), ((0, -1, 0),)),
})

#: The side the twin's observer watches: the one it would be laid watching
#: turned round, toward its lamp.
_TURNED_ROUND = MappingProxyType({"north": "south", "up": "down",
                                  "down": "up"})


class ObserverTap:
    """A floor lever in the cell an observer watches and a redstone lamp
    behind it: thrown either way, the lever's change of state is a shape
    update to the observer, which pulses, and the lamp blinks. The catalog
    slice that proves ``Part.observer`` in the game, watching ``north``,
    ``up`` or ``down`` -- one layout for each axis an observer is read
    along -- on ``casing``.

    ``watching`` is the side of the observer the lever stands at, which is
    the observer's own ``facing`` (``Part.observer(watching=)``: the game's
    ``facing`` is the side it reads, and its signal leaves by the other).
    ``casing`` names the block the lever and the lamp stand on: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. Every casing cell
    plays the role ``line`` (:mod:`.casing`), what a floor lever stands
    on. Watching ``up`` lays no casing -- its lamp is the floor course and
    its lever stands on the observer -- and the casing is kept all the
    same, so one signature makes all three.

    **The layouts**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    floor course the machine may write:

    * watching ``north``: a floor lever, off, at ``(0, 0, 0)``; the
      observer at ``(0, 0, 1)``; the lamp, unlit, at ``(0, 0, 2)``; the
      casing, role ``line``, at ``(0, -1, o)``, o 0..2;
    * watching ``up``: the lever at ``(0, 1, 0)``, standing on the
      observer at ``(0, 0, 0)``; the lamp at ``(0, -1, 0)``; no casing;
    * watching ``down``: the lever at ``(0, 0, 0)``; the observer at
      ``(0, 1, 0)``; the lamp at ``(0, 2, 0)``; the casing at
      ``(0, -1, 0)``.

    Every observer is written unpowered (``Part.observer``). One port,
    ``switch``, the lever worked by hand from the north (face ``north``),
    the player standing on :attr:`STAND`, the world's floor block north of
    the column, as ``LampSwitch.STAND`` is -- watching ``up`` the lever is
    a block above the feet cell, within reach from there. One net,
    ``switch``, the lever to the lamp. No volume, no needs.

    **Timing** (javap 26.3). Throwing the lever sets its own new state
    through ``Level.setBlockAndUpdate`` (``LeverBlock.pull``), whose shape
    updates reach every neighbor; the observer's ``updateShape``, for an
    update from the side it faces while it is unpowered and has no tick
    scheduled, schedules its tick 2 ticks on (``startSignal``). That tick
    sets ``powered`` and schedules one more 2 ticks on, which clears it;
    each updates the block behind it (``tick``,
    ``updateNeighborsInFront``). The lamp lights the moment it is powered
    (``RedstoneLampBlock.neighborChanged``) and goes dark on a tick it
    schedules 4 ticks after its power goes. So from either throw the lamp
    is dark 1 tick on, lit at 2, the observer still powered at 3, the lamp
    lit at 7 and dark at 8: a pulse of 2 ticks the lamp holds for 6. The
    run that wrote ``fixtures/machines/sensors.json`` (``python
    tools/probe_machines.py --version 26.3 --family sensors``, 2026-11-30,
    two launches of five repeats) held each layout to that in all eight
    frames, 10 of 10 copies each and one trace a frame, and each twin in
    none.

    **What it is honest about.** The static signal model judges an
    observer at rest -- unpowered, it is still -- but not its pulse, which
    is play: the rule's net is unjudged, and the rule is written only
    where the game ran its layout, at ``run``. No dust: one copy an
    execution, and a verdict covers every site.

    **The twin** (:meth:`twin`) is the same parts with the observer turned
    round, watching its lamp, which nothing changes: the lamp never
    lights, and ``pulse`` fails in every frame. At rest it stands as the
    rule does; the static net check finds its lamp unreached.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``watching`` that is no
    string (a ``TypeError``) or not one of :attr:`WATCHING` (an
    ``NBTError``); and for ``casing``, ``FROM_PALETTE``, ``None``, a
    :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material` or anything that is no
    block (a ``TypeError``) -- a tap in another casing than the one the
    game ran is ``static``, and a Mix has no one layout; text that does
    not parse (the parser's ``ValueError``); a block, property or value
    the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`) or is no plain block. Stone, smooth stone,
    stone bricks, glass and dirt all carry it.

    Immutable and hashable: equal to another when its ``watching`` and
    casing are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The sides a tap is laid watching, one for each axis.
    WATCHING = ("north", "up", "down")
    #: The floor block a player stands on to work the lever, the world's:
    #: north of the column, in every layout.
    STAND = (0, -1, -1)

    __slots__ = ("_watching", "_casing", "_memo")

    def __init__(self, watching, *, casing):
        set_ = object.__setattr__
        set_(self, "_watching", _watching(watching))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("an ObserverTap is immutable")

    def __delattr__(self, name):
        raise AttributeError("an ObserverTap is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "ObserverTap":
        return self

    def __deepcopy__(self, memo) -> "ObserverTap":
        return self

    def __reduce__(self):
        return _rebuilt_tap, (self._watching, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def watching(self) -> str:
        """The side the observer watches: ``north``, ``up`` or ``down``."""
        return self._watching

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def lever(self) -> tuple:
        """The lever's local cell, the port ``switch``."""
        return _LAYOUTS[self._watching][0]

    @property
    def observer(self) -> tuple:
        """The observer's local cell."""
        return _LAYOUTS[self._watching][1]

    @property
    def lamp(self) -> tuple:
        """The lamp's local cell, behind the observer."""
        return _LAYOUTS[self._watching][2]

    @property
    def casing_cells(self) -> tuple:
        """The local cells of the casing, each of role ``line``: none
        watching ``up``."""
        return _LAYOUTS[self._watching][3]

    def _key(self) -> tuple:
        casing = self._casing
        return (self._watching, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, ObserverTap):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((ObserverTap, self._key()))

    def __repr__(self) -> str:
        return (f"<ObserverTap watching={self._watching} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, watching: str) -> Circuit:
        """The layout of :class:`ObserverTap`'s table for this value, its
        observer watching ``watching``."""
        lever, observer, lamp, casing_cells = _LAYOUTS[self._watching]
        parts = [Part.block(cell, self._casing, casing=_ROLE)
                 for cell in casing_cells]
        parts += [Part.lever(lever, on="down"),
                  Part.observer(observer, watching=watching),
                  Part.lamp(lamp)]
        return Circuit(
            parts, name=name,
            ports=[Port("switch", lever, "north", HAND, stand=self.STAND)],
            nets=[Net("switch", (lever,), (lamp,))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The tap, unplaced, named ``"observer tap, watching <side>"``:
        what a session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(
            f"observer tap, watching {self._watching}", self._watching))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"observer tap,
        watching <side>, turned round"``: the same parts with the observer
        turned round, watching its lamp, so that nothing it watches changes
        and the lamp never lights. It differs from :meth:`circuit` in the
        observer's cell alone."""
        return self._memoized("twin", lambda: self._made(
            f"observer tap, watching {self._watching}, turned round",
            _TURNED_ROUND[self._watching]))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(pulse,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit; every tick below counts from the throw before
        it:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and the lamp is dark;
        2. the lever is thrown, and a ``Sample`` named ``on`` records the
           lamp and the observer every tick for 12 ticks;
        3. the lamp is dark at 1 and lit at 2; the observer is powered at
           3, and ``Snapshot("fired")`` records the box -- how the play
           table learns an observer's ``powered``;
        4. the lamp is lit at 7 and dark at 8;
        5. the lever is thrown back at 12, and the lamp is dark at 1, lit
           at 2, lit at 7 and dark at 8 again;
        6. four ticks on, every cell of the box stands as it did at rest.

        The steps ``fixtures/machines/sensors.json`` holds each layout
        to. No step needs a player, the sky or a dimension."""
        return (_pulse(self._watching),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``observer_tap_<watching>``, which must pass in every frame, and
        ``observer_tap_<watching>_twin``, its twin, which must fail. No
        cross-run: a tap in another casing is ``static``."""
        side = self._watching
        scenarios = self.scenarios()
        return ((f"observer_tap_{side}", self.circuit(), scenarios, "pass"),
                (f"observer_tap_{side}_twin", self.twin(), scenarios,
                 "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The tap stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, local ``(0, 0, 0)`` at
        ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The tap placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _watching(watching) -> str:
    """``watching`` as an :class:`ObserverTap` keeps it, or the refusal."""
    if not isinstance(watching, str):
        raise TypeError(f"{_RULE}'s watching is the side its observer "
                        f"watches, one of {', '.join(ObserverTap.WATCHING)}, "
                        f"not {watching!r}")
    if watching not in _LAYOUTS:
        raise NBTError(f"{_RULE} is laid watching "
                       f"{', '.join(ObserverTap.WATCHING)} -- one layout for "
                       f"each axis an observer reads along -- not "
                       f"{watching!r}")
    return watching


def _kept_casing(casing) -> BlockState:
    """``casing`` as the tap keeps it: refused as a Mix or a Material, then
    held to the role ``line`` (:func:`.casing.keep`)."""
    _one_block(casing, "casing", _RULE)
    return keep(casing, _ROLE, rule=_RULE,
                stands="its lever and its lamp stand on")


@lru_cache(maxsize=None)
def _pulse(watching: str) -> Scenario:
    """ObserverTap's one scenario (:meth:`ObserverTap.scenarios`) for the
    layout watching ``watching``, built once a side."""
    lever, observer, lamp, _ = _LAYOUTS[watching]
    dark, lit = {"lit": "false"}, {"lit": "true"}
    return Scenario("pulse", (
        Snapshot("rest"),
        Wake(),
        Expect(lamp, dark),
        Use(lever),
        Sample([lamp, observer], every=1, ticks=12, name="on"),
        Wait(1), Expect(lamp, dark),
        Wait(1), Expect(lamp, lit),
        Wait(1), Expect(observer, {"powered": "true"}),
        Snapshot("fired"),
        Wait(4), Expect(lamp, lit),
        Wait(1), Expect(lamp, dark),
        Wait(4),
        Use(lever),
        Wait(1), Expect(lamp, dark),
        Wait(1), Expect(lamp, lit),
        Wait(5), Expect(lamp, lit),
        Wait(1), Expect(lamp, dark),
        Wait(4),
        Unchanged("rest"),
    ))


def _rebuilt_tap(watching, casing) -> ObserverTap:
    """A tap rebuilt through its constructor, which is how one
    unpickles."""
    return ObserverTap(watching, casing=casing)
