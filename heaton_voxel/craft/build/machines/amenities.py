"""Amenities: the machines a home is more comfortable for -- the rules of
the catalog's last category, "Quality of life and decorative"
(``catalog.CATEGORIES``).

Each rule here is a value: named by the materials it asks for, it gives
the :class:`~.circuit.Circuit` it lays, the twin built to fail beside it,
and the scenarios the game's test server is asked, so the probe
(``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. Three rules stand here:
:class:`LampSwitch`, phase 1's, the slice every part of the machine
program was built against; and the core set's two lights, family
``lights``: :class:`NightLights`, the catalog's "automatic lighting", lamps
an inverted daylight detector lights whenever the sky is darker than full
day, and :class:`SwitchedLights`, its "concealed lighting with observers",
ceiling lamps a lever lights through a wall, with no dust in the room and
-- for the reason its docstring gives -- no observer.

**Where each design came from.**

* ``LampSwitch``: a floor lever's 15 carried by dust, one repeater
  restoring it past 15 cells, a redstone lamp lit where the line ends --
  the game's own ``RedstoneWireBlock`` (a dust one weaker than the
  strongest beside it), ``RepeaterBlock`` (any input gives 15 out, after
  ``DELAY * 2`` ticks) and ``RedstoneLampBlock`` (lit at once, put out
  four ticks after its power goes). Ours: the L layout and its casing
  course. Its verdicts: ``fixtures/machines/amenities.json``.
* ``NightLights``: lamps set against an inverted daylight detector, which
  gives every block beside it its power -- the game's own
  ``DaylightDetectorBlock`` (``ownSignal``, ``updateSignalStrength``) and
  ``RedstoneLampBlock``. The lamp under an inverted sensor is the
  commonest night light there is, re-expressed here from those two
  classes; ours: the four lamps round the detector. Its verdicts:
  ``fixtures/machines/lights.json``, written by ``python
  tools/probe_machines.py --version 26.3 --family lights`` on 2026-11-30.
* ``SwitchedLights``: a lever hung on a wall block powers it, a torch on
  its far side inverts it, a second torch on the block over the first
  inverts it back and powers the block over itself, which feeds dust
  lying on the ceiling over a row of lamps -- the game's own
  ``LeverBlock``, ``RedstoneWallTorchBlock``, ``RedstoneTorchBlock``,
  ``RedstoneWireBlock`` and ``RedstoneLampBlock``. A two-torch tower is
  the standard way up a wall, re-expressed from those classes; ours: the
  wall, the ceiling and where the lever hangs. Its verdicts:
  ``fixtures/machines/lights.json``, by the same run.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...blockinfo import check_state
from ...geometry import Frame
from ...style import Mix
from .casing import at_cell, cross_of, keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .pistons import _one_block
from .scenario import (
    Expect,
    Scenario,
    SetTime,
    Snapshot,
    Unchanged,
    Use,
    Wait,
    Wake,
)

__all__ = ["LampSwitch", "NightLights", "SwitchedLights"]

#: The circuit's name, and its twin's.
_NAME = "lamp switch"
_TWIN_NAME = "lamp switch, repeater reversed"

#: The casing role of every cell of the floor course (``casing.ROLES``).
_ROLE = "line"


def _casing_cells(lamp_across: int, corner_out: int) -> tuple:
    """The local cells of the casing course, in the order its parts are
    made: along out from the lever's floor to the corner, then along
    across to the lamp's floor."""
    return (tuple((0, -1, out) for out in range(corner_out + 1))
            + tuple((across, -1, corner_out)
                    for across in range(1, lamp_across + 1)))


class LampSwitch:
    """A floor lever lighting a redstone lamp twenty cells of wire away,
    round a corner: the phase-1 slice of the machine program, small enough
    to run in every turn at every hash class, and long enough that the line
    needs its repeater.

    ``casing`` names the block the line stands on, every cell of its floor
    course: an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, a :class:`~heaton_voxel.craft.style.Material`, kept as
    its block form, or a :class:`~heaton_voxel.craft.style.Mix` of blocks.
    It is always named, since a machine has no material default, and
    :attr:`casing` keeps a block's canonical state less what a block update
    derives (so ``minecraft:oak_slab[type=top]`` and
    ``minecraft:oak_slab[type=top,waterlogged=false]`` are one casing), or
    the Mix itself. Every cell of the course plays the casing role
    ``line`` (:mod:`.casing`), which :func:`.casing.keep` holds the casing
    to as the rule is made.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course the machine writes:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(0, -1, o)``, o 0..11; ``(a, -1, 11)``,  the casing, marked
    a 1..10                                     ``casing="line"``: 22 cells
    ``(0, 0, 0)`` (:attr:`LEVER`)               a floor lever, off
    ``(0, 0, o)``, o 1..11                      dust, the last the corner
    ``(a, 0, 11)``, a 1..4 and 6..9             dust
    ``(5, 0, 11)`` (:attr:`REPEATER`)           a repeater toward east,
                                                delay 1
    ``(10, 0, 11)`` (:attr:`LAMP`)              a redstone lamp, unlit
    ==========================================  ========================

    44 cells in an 11 x 2 x 12 box. The dust's sides are what the game's
    wire rule derives over the circuit (a line along out, the corner joined
    north and east, a line along across through the repeater, the last
    pointing into the lamp), and its power is 0: the circuit settles both
    (:mod:`.circuit`). One port, ``switch``, the lever worked by hand from
    the floor block in front of it, :attr:`STAND` -- the world's, not the
    machine's; one net, ``switch``, from the lever to the lamp. No volume,
    no expects, no needs.

    **Power**, as the generated facts give it: a lever thrown gives 15 to
    the dust beside it and each dust after one less, so ``(0, 0, o)`` is
    ``16 - o``, the corner 5 and ``(1..4, 0, 11)`` 4 down to 1; the
    repeater, reading its input from its west (a repeater's ``facing`` is
    its input side), gives 15 east, and ``(6..9, 0, 11)`` are 15 down to
    12, the last pointing into the lamp. Fifteen dust is the most a line
    carries, so the repeater stands at exactly the limit: :attr:`ROUTE`
    is the twenty cells of wire from the lever to the lamp, the repeater
    among them.

    **Timing** (javap 26.3): the lamp lights the moment its power comes
    (``RedstoneLampBlock.neighborChanged``) and goes out on a tick it
    schedules four ticks after its power goes; the repeater's delay is
    ``DELAY * 2`` ticks. So the lamp is lit two ticks after the pull and
    dark six after the push back, which :meth:`scenarios` measures as
    ``lit_after`` and ``dark_after``.

    **Why an L.** A straight line along ``out`` mirrors onto itself (a
    mirror along across leaves north and south alone), so its eight turns
    would be four layouts. The L turns toward +across, mirrored toward
    -across, and the repeater's facing runs along across, which every
    quarter turn moves: the eight turns are eight layouts, each one its
    own structure in the game.

    **The twin** (:meth:`twin`) is the same parts with the repeater turned
    round, its input on the lamp's side: the lever's line reaches its
    output side, which takes nothing in, so the lamp never lights and
    ``on_off`` fails in every turn. At rest every cell of it stands as the
    game leaves it, so no rest check can refuse it; the static net check
    finds the lamp, the net's load, unreached, because a diode reads only
    the side its ``facing`` names.

    **The cross-run** (:meth:`cross`) is the same switch on the second
    member of its casing's class, which must pass as the switch does: on
    stone it is andesite. In the game it did what the switch on stone did
    in every frame -- the same scenario, the lamp lit and dark after as
    many ticks -- and so it is the second member that opens the class to
    ``equivalent`` (:meth:`cases`). It does not show that the class's facts
    are complete: a behavior no generated record carries, which the two
    members happen to share, would split a third member of the class, and
    nothing run here could see it (``API.md``, what an open class shows).

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    **On a Mix** each casing cell is the Mix's pick at the world cell it
    stands in (:func:`.casing.at_cell`), in the rule's own terms, and the
    frame turns it as it turns every state: so a Mix-cased switch has no
    unplaced circuit, and :meth:`circuit`, :meth:`twin` and :meth:`cases`
    refuse it, while :meth:`at` and :meth:`turned` lay it, the world cells
    found by the same switch placed on the Mix's first entry. The picks
    are those of the frame it is given, and a circuit placed again keeps
    them at its new cells (``Circuit.turned`` composes the frames), where
    they are no longer the Mix's picks: place it once, by the frame it is
    to stand in, composed beforehand. Its layout differs from site to
    site, so no verdict of the game pins it: the most it earns is
    ``equivalent``, where every pick is of one casing class the verdict
    table holds open (``Circuit.class_digest``), and a Mix of blocks of
    two classes is ``static``, which the writer's default ``proof=``
    refuses.

    Refused as it is made, with nothing read: ``FROM_PALETTE``, ``None``
    or anything that is no block, Mix or Material (a ``TypeError``); text
    that does not parse (the parser's ``ValueError``); a block, property
    or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`), a Material's family
    with no block among its forms included; and, as an ``NBTError`` naming
    why -- a Mix's naming the entry -- a casing the line cannot stand on
    (:func:`.casing.unfit`, role ``line``: nothing, fluid, no top dust or a
    repeater or a floor lever stands on, a signal source, a signal reader,
    a block entity, a block that falls, one that changes by itself, one
    whose sides or distance its neighbors set -- a huge mushroom block,
    scaffolding -- a snowy one, live coral, frosted ice and a sponge) or
    one that is no plain block (:meth:`.parts.Part.block`: slime, a piston
    arm, a stair naming its shape). Stone, smooth stone, stone bricks,
    glass and dirt all carry it.

    Immutable and hashable: equal to another when their casings are, a
    Mix by its own equality. A copy is the value itself, and a pickle
    rebuilds it through its constructor.
    """

    #: The lever: local (across, up, out), designed facing south.
    LEVER = (0, 0, 0)
    #: The repeater, toward east: its signal leaves for the lamp.
    REPEATER = (5, 0, 11)
    #: The lamp at the line's end.
    LAMP = (10, 0, 11)
    #: The floor block a player stands on to work the lever: in front of
    #: it, and the world's, not the machine's.
    STAND = (0, -1, -1)
    #: The cells of wire between the lever and the lamp, the repeater
    #: among them.
    ROUTE = 20

    __slots__ = ("_casing", "_memo")

    def __init__(self, *, casing):
        set_ = object.__setattr__
        set_(self, "_casing", keep(casing, _ROLE, rule="LampSwitch",
                                   stands="its line stands on",
                                   probe=LampSwitch.LEVER))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a LampSwitch is immutable")

    def __delattr__(self, name):
        raise AttributeError("a LampSwitch is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "LampSwitch":
        return self

    def __deepcopy__(self, memo) -> "LampSwitch":
        return self

    def __reduce__(self):
        return _rebuilt_lamp_switch, (self._casing,)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState | Mix:
        """The block of the casing course: its canonical state less the
        properties a block update derives; or the Mix it is picked from."""
        return self._casing

    def _key(self) -> tuple:
        casing = self._casing
        if isinstance(casing, Mix):
            return (Mix, casing)
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, LampSwitch):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((LampSwitch, self._key()))

    def __repr__(self) -> str:
        return f"<LampSwitch casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, toward: str, picks=None) -> Circuit:
        """The L of :class:`LampSwitch`'s docstring on this casing, its
        repeater's signal leaving ``toward``; with ``picks``, ``{local
        cell: BlockState}``, each casing cell the block it names."""
        lamp_across, _, corner_out = self.LAMP
        casing = self._casing
        parts = [Part.block(cell, casing if picks is None else picks[cell],
                            casing=_ROLE)
                 for cell in _casing_cells(lamp_across, corner_out)]
        parts.append(Part.lever(self.LEVER, on="down"))
        parts += [Part.dust((0, 0, out)) for out in range(1, corner_out + 1)]
        parts += [Part.dust((across, 0, corner_out))
                  for across in range(1, lamp_across)
                  if (across, 0, corner_out) != self.REPEATER]
        parts.append(Part.repeater(self.REPEATER, toward=toward))
        parts.append(Part.lamp(self.LAMP))
        return Circuit(
            parts, name=name,
            ports=[Port("switch", self.LEVER, "north", HAND,
                        stand=self.STAND)],
            nets=[Net("switch", (self.LEVER,), (self.LAMP,))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def _unmixed(self) -> None:
        """The refusal of an unplaced circuit of a Mix-cased switch."""
        if isinstance(self._casing, Mix):
            raise NBTError("LampSwitch on a Mix is picked at the world cells "
                           "it stands in: place it with at(x, y, z) or "
                           "turned(frame)")

    def circuit(self) -> Circuit:
        """The lamp switch, unplaced, named ``"lamp switch"``: what a
        session places and what the game runs (:meth:`cases`). A switch on
        a Mix has none, and is refused (``NBTError``)."""
        self._unmixed()
        return self._memoized("circuit", lambda: self._made(_NAME, "east"))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"lamp switch, repeater
        reversed"``: the same parts with the repeater's signal leaving west,
        back toward the lever, so its input is on the lamp's side and
        nothing the lever sends reaches the lamp. It differs from
        :meth:`circuit` in the repeater's cell alone. A switch on a Mix has
        none, and is refused (``NBTError``)."""
        self._unmixed()
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, "west"))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(on_off,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes: the switch is written at rest;
        2. the lamp is dark;
        3. the lever is pulled, and the lamp is lit within four ticks, the
           ticks it took measured as ``lit_after`` (the game: 2);
        4. twenty ticks on it is still lit, and ``Snapshot("on")`` records
           every cell of the line at work -- which is how the generated
           play table learns the dust's ``power`` and the repeater's
           ``powered``;
        5. the lever is pushed back; a tick later the lamp is still lit,
           and it is dark within ten ticks of the push, measured as
           ``dark_after`` (the game: 6, the repeater's two and the lamp's
           four);
        6. four ticks on, every cell of the box stands as it did at rest.

        Each window counts from the stimulus before it, and no step needs
        a player, the sky or a dimension."""
        return (_on_off(),)

    def cross(self) -> BlockState | None:
        """The block of the cross-run: the second member of this casing's
        class (:func:`.casing.cross_of`, role ``line``) -- the first other
        state in the class's sorted order that the line can stand on, a
        different block or the same block in another state its class
        holds, with the same facts in the same Java class -- or None where the
        class has no other such member, and for a Mix, which has no one
        class. For ``minecraft:stone`` it is ``minecraft:andesite``. It
        reads the block registry, once a value."""
        return self._memoized(
            "cross", lambda: (cross_of(self._casing, _ROLE),))[0]

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the switch,
        which must pass, and its twin, which must fail, in every frame;
        then, where :meth:`cross` names a block, ``lamp_switch_cross``,
        the same switch on that block, which must pass too. The cross-run
        is what opens the casing class to ``equivalent``: two layouts that
        differ only in casing of one class, each doing what the rule says
        at every hash class it ran, and a failing member closes the class
        (``proven.CLASSES``, ``proof.proof_of``). A switch on a Mix is run
        as no case, and is refused (``NBTError``) before anything else is
        asked."""
        self._unmixed()
        scenarios = self.scenarios()
        found = (("lamp_switch", self.circuit(), scenarios, "pass"),
                 ("lamp_switch_twin", self.twin(), scenarios, "fail"))
        cross = self.cross()
        if cross is None:
            return found
        return found + (("lamp_switch_cross",
                         type(self)(casing=cross).circuit(), scenarios,
                         "pass"),)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lamp switch stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its lever at ``(x, y + 1, z)``; on a
        Mix, :meth:`turned` by ``Frame((x, y, z))``."""
        if isinstance(self._casing, Mix):
            return self._picked(Frame((x, y, z)))
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lamp switch placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its lever: ``self.circuit().turned(frame)``. On a
        Mix, each casing cell is the Mix's pick at the world cell it stands
        in, read in the rule's own terms and turned by the frame."""
        if isinstance(self._casing, Mix):
            return self._picked(frame)
        return self.circuit().turned(frame)

    def _picked(self, frame) -> Circuit:
        """The switch on a Mix placed by ``frame``: each casing cell
        :func:`.casing.at_cell` at its world cell, the world cell where
        the same switch on the Mix's first entry stands it, so the one rule
        of where a local cell lands stays the circuit's."""
        mix = self._casing
        stand = self._memoized(
            "stand", lambda: type(self)(casing=mix.entries[0][0]).circuit())
        stood = stand.turned(frame)
        lamp_across, _, corner_out = self.LAMP
        picks = {cell: at_cell(mix, stood.world_cell(cell))
                 for cell in _casing_cells(lamp_across, corner_out)}
        return self._made(_NAME, "east", picks).turned(frame)


@lru_cache(maxsize=None)
def _on_off() -> Scenario:
    """LampSwitch's one scenario (:meth:`LampSwitch.scenarios`), built
    once."""
    lever, lamp = LampSwitch.LEVER, LampSwitch.LAMP
    return Scenario("on_off", (
        Snapshot("rest"),
        Wake(),
        Expect(lamp, {"lit": "false"}),
        Use(lever),
        Expect(lamp, {"lit": "true"}, within=4, name="lit_after"),
        Wait(20),
        Expect(lamp, {"lit": "true"}),
        Snapshot("on"),
        Use(lever),
        Wait(1),
        Expect(lamp, {"lit": "true"}),
        Expect(lamp, {"lit": "false"}, within=10, name="dark_after"),
        Wait(4),
        Unchanged("rest"),
    ))


def _rebuilt_lamp_switch(casing) -> LampSwitch:
    """A lamp switch rebuilt through its constructor, which is how one
    unpickles."""
    return LampSwitch(casing=casing)


# --------------------------------------------------------------------------
# NightLights
# --------------------------------------------------------------------------

#: The rule's name, as its refusals say it.
_NIGHT = "NightLights"

#: Its circuit's name, and its twin's.
_NIGHT_NAME = "night lights"
_NIGHT_TWIN_NAME = "night lights, detector not inverted"


class NightLights:
    """Redstone lamps that light themselves whenever the sky is darker than
    full day: an inverted daylight detector, and ``lamps`` lamps set
    against it -- the catalog's "automatic lighting". No dust, no repeater,
    no lever: the detector gives every block beside it its power, and its
    stimulus is the sky.

    ``lamps`` is 1 or 5 (:attr:`SIZES`): the lamp under the detector, and
    for 5 the four beside it as well. It has no casing -- every lamp
    stands on what the world puts under it -- so :attr:`casing` is None,
    and takes no ``casing=``.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell:

    * :attr:`LAMP`, ``(0, 0, 0)``: a redstone lamp, unlit;
    * :attr:`DETECTOR`, ``(0, 1, 0)``: a daylight detector, inverted, at
      power 0, its block entity the game's empty one;
    * for 5, :attr:`BESIDE`: lamps, unlit, at ``(1, 1, 0)``,
      ``(-1, 1, 0)``, ``(0, 1, 1)`` and ``(0, 1, -1)``, round the
      detector.

    No port: what works it is the sky, which the circuit declares as its
    need, ``("sky", (0, 1, 0))`` (``Circuit.needs``), and which the writer
    holds to open sky over the detector. One net, ``night``, the detector
    to every lamp. No volume.

    **The game's arithmetic** (javap 26.3). The detector's signal is its
    ``power``, weak, to all six sides, and it conducts nothing
    (``DaylightDetectorBlock.ownSignal``, ``isSignalSource``). Its block
    entity re-reads the sky once every 20 game ticks
    (``tickEntity``: ``getGameTime() % 20 == 0``), and only where the
    dimension type has sky light (``getTicker``):
    ``updateSignalStrength`` takes ``b = max(0, skyLight - skyDarken)``
    and, inverted, writes ``15 - b`` where it differs, so a lamp beside it
    lights the moment that is above 0 (``RedstoneLampBlock``) and goes
    dark 4 ticks after it is 0 again. ``skyDarken`` is ``15`` less the sky
    light level (``Level.updateSkyBrightness``), which the jar's
    ``data/minecraft/timeline/day.json`` keeps at 15 from 133 to 11867 and
    at 4 from 13670 to 22330: an inverted detector under open sky reads 0
    at the bench's 6000, 6 at 13000 (:attr:`NIGHT`) and 11 at 18000
    (:attr:`MIDNIGHT`), and above 0 from about 12040 to 23960. The run
    that wrote ``fixtures/machines/lights.json`` (``python
    tools/probe_machines.py --version 26.3 --family lights``, 2026-11-30,
    two launches of five repeats) held the one-lamp and the five-lamp
    layouts to every reading of :meth:`scenarios` in all eight frames, 10
    of 10 copies a case and one trace each, and each twin in none.

    **What it is honest about.**

    * "Night" is the sky, not the clock: rain and thunder blend the sky
      light toward 4 (``WeatherAttributes``), so an inverted detector reads
      about 3 at noon in rain, and the lamps light in a storm.
    * The detector's cell is the world's to the static signal model -- its
      power is the sky's and the clock's -- so it is unjudged, and the
      rule is written only where the game ran its layout, at ``run``.
    * Where its 20-tick beat falls against a moment is the world's game
      time, so the lamps change within 20 ticks of the sky, never at a
      tick said beforehand.
    * It works only in the overworld, the one dimension whose detector the
      writer judges to tick.

    **The twin** (:meth:`twin`) is the same parts with the detector not
    inverted, written at its own noon rest -- power 15, every lamp lit --
    so it wakes still and fails by what it does: lit by day, dark at
    midnight. It differs from :meth:`circuit` in the detector's cell and
    in each lamp's ``lit``, which follows the detector's power at rest.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made: ``lamps`` that is no whole number (a
    ``TypeError``, a bool among them) or not one of :attr:`SIZES` (an
    ``NBTError``). Immutable and hashable: equal to another of as many
    lamps. A copy is the value itself, and a pickle rebuilds it through
    its constructor.
    """

    #: The sizes it is built at: one lamp, or five.
    SIZES = (1, 5)
    #: The lamp under the detector: local (across, up, out), designed
    #: facing south.
    LAMP = (0, 0, 0)
    #: The daylight detector, inverted.
    DETECTOR = (0, 1, 0)
    #: The four lamps beside the detector, five lamps' last four.
    BESIDE = ((1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1))
    #: The clock its ``midnight`` scenario sets, and what an inverted
    #: detector under open sky reads then.
    MIDNIGHT = (18000, 11)
    #: The clock its ``night`` scenario sets -- the game's own ``night``
    #: marker -- and what the detector reads then.
    NIGHT = (13000, 6)

    __slots__ = ("_lamps", "_memo")

    def __init__(self, lamps):
        set_ = object.__setattr__
        set_(self, "_lamps", _night_lamps(lamps))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a NightLights is immutable")

    def __delattr__(self, name):
        raise AttributeError("a NightLights is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "NightLights":
        return self

    def __deepcopy__(self, memo) -> "NightLights":
        return self

    def __reduce__(self):
        return _rebuilt_night_lights, (self._lamps,)

    # -- what it is ----------------------------------------------------------

    @property
    def lamps(self) -> int:
        """How many lamps it lights: 1 or 5."""
        return self._lamps

    @property
    def casing(self) -> None:
        """None: it has no casing, and every lamp stands on what the world
        puts under it."""
        return None

    @property
    def lamp_cells(self) -> tuple:
        """The local cells of its lamps, :attr:`LAMP` first, then
        :attr:`BESIDE` for five."""
        return _night_lamp_cells(self._lamps)

    def _key(self) -> tuple:
        return (self._lamps,)

    def __eq__(self, other) -> bool:
        if not isinstance(other, NightLights):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((NightLights, self._key()))

    def __repr__(self) -> str:
        return f"<NightLights lamps={self._lamps}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, inverted: bool) -> Circuit:
        """The layout of :class:`NightLights`' docstring, its detector
        inverted at power 0 and every lamp dark, or not inverted at power
        15 and every lamp lit."""
        lamps = self.lamp_cells
        parts = [Part.lamp(cell, lit=not inverted) for cell in lamps]
        parts.append(Part.detector(self.DETECTOR, inverted=inverted,
                                   power=0 if inverted else 15))
        return Circuit(parts, name=name,
                       nets=[Net("night", (self.DETECTOR,), lamps)])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The night lights, unplaced, named ``"night lights"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_NIGHT_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"night lights,
        detector not inverted"``: its detector not inverted, at its noon
        rest, power 15, and every lamp lit, so that it is lit by day and
        dark at night."""
        return self._memoized("twin",
                              lambda: self._made(_NIGHT_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(noon, midnight, night)``, in
        the cells of the unturned circuit, each case setting the clock at
        most once, as its first step (``scenario._at_rest_rule``):

        * ``noon``, under the bench's clock of 6000: ``Snapshot("rest")``,
          a ``Wake()``, 22 ticks -- at least one beat of the detector --
          and every lamp dark, then every cell as at rest;
        * ``midnight``: the clock set to 18000, 21 ticks, every lamp lit
          and the detector at power 11; ``Snapshot("night")``, a
          ``Wake()``, 22 ticks, and every cell as at night;
        * ``night``: the same at 13000, the detector at power 6.

        The steps ``fixtures/machines/lights.json`` holds each layout
        to. The night cases change by the sky alone and need no lever; no
        step needs a player."""
        return _night_scenarios(self._lamps)

    def twin_scenarios(self) -> tuple:
        """What its twin is asked: :meth:`scenarios`' ``noon`` and
        ``midnight``, both of which it fails."""
        return _night_scenarios(self._lamps)[:2]

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``night_lights_<lamps>``, which must pass in every frame and
        scenario, and ``night_lights_<lamps>_twin``, its twin, which must
        fail ``noon`` and ``midnight``. No cross-run: it has no casing."""
        n = self._lamps
        return ((f"night_lights_{n}", self.circuit(), self.scenarios(),
                 "pass"),
                (f"night_lights_{n}_twin", self.twin(),
                 self.twin_scenarios(), "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lights stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the lamp at ``(x, y + 1, z)`` and
        the detector over it."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lights placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the lamp: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _night_lamps(lamps) -> int:
    """``lamps`` as :class:`NightLights` keeps it, or the refusal."""
    if isinstance(lamps, bool) or not isinstance(lamps, int):
        raise TypeError(f"{_NIGHT}'s lamps is a whole number of lamps, 1 or "
                        f"5, not {lamps!r}")
    if lamps not in NightLights.SIZES:
        raise NBTError(f"{_NIGHT} is built with 1 lamp, under its detector, "
                       f"or 5, the four beside it as well, not {lamps}")
    return lamps


def _night_lamp_cells(lamps: int) -> tuple:
    """The local cells of the lamps of :class:`NightLights` of ``lamps``."""
    return ((NightLights.LAMP,)
            + (NightLights.BESIDE if lamps == 5 else ()))


@lru_cache(maxsize=None)
def _night_scenarios(lamps: int) -> tuple:
    """NightLights' three scenarios (:meth:`NightLights.scenarios`) for
    ``lamps`` lamps, built once a size."""
    cells = _night_lamp_cells(lamps)
    detector = NightLights.DETECTOR

    def every(lit: bool) -> list:
        return [Expect(cell, {"lit": "true" if lit else "false"})
                for cell in cells]

    def after(name: str, time: int, power: int) -> Scenario:
        return Scenario(name, tuple(
            [SetTime(time), Wait(21)] + every(True)
            + [Expect(detector, {"power": str(power)}), Snapshot("night"),
               Wake(), Wait(22), Unchanged("night")]))

    noon = Scenario("noon", tuple(
        [Snapshot("rest"), Wake(), Wait(22)] + every(False)
        + [Unchanged("rest")]))
    return (noon, after("midnight", *NightLights.MIDNIGHT),
            after("night", *NightLights.NIGHT))


def _rebuilt_night_lights(lamps) -> NightLights:
    """Night lights rebuilt through their constructor, which is how one
    unpickles."""
    return NightLights(lamps)


# --------------------------------------------------------------------------
# SwitchedLights
# --------------------------------------------------------------------------

#: The rule's name, as its refusals say it.
_SWITCHED = "SwitchedLights"

#: Its circuit's name, and its twin's.
_SWITCHED_NAME = "switched lights"
_SWITCHED_TWIN_NAME = "switched lights, lever on glass"

#: The block the twin's lever hangs on: it carries no signal.
_GLASS = "minecraft:glass"

#: The rule's own row for its casing, beyond the role ``line``.
_SWITCHED_NOT_A_CONDUCTOR = (
    "it carries no signal, and the lever's block is the casing: the lever "
    "powers it, and the wall torch hanging on it reads it")


class SwitchedLights:
    """A row of ceiling lamps a lever on a wall lights, with no dust in the
    room: the catalog's "concealed lighting with observers". From under
    the lamps a player sees a lever, a wall and the lamps.

    ``lamps`` is how many lamps the row holds, 1 to 14 (:attr:`MOST`): the
    dust over them runs from the block the second torch powers, 15 at its
    first cell, so the fourteenth lamp's dust is the weakest that still
    lights one. ``casing`` is the one block of the wall and every other
    casing cell, an id, a :class:`~heaton_voxel.blocks.BlockState` or
    ``(name, properties)``, always named, since a machine has no material
    default, and kept as its canonical state less what a block update
    derives. It must play the role ``line`` (:mod:`.casing`) and conduct
    (``facts().conductor``), since the lever powers it and a torch reads
    it.

    **The mechanism.** Power through blocks. The lever hung on the wall
    powers its block strongly (``LeverBlock.getDirectSignal``); the wall
    torch on that block's far side goes out, so the block over the torch
    is no longer powered (a wall torch gives 15 to every side but its
    own block, strongly only upward: ``RedstoneWallTorchBlock.getSignal``,
    ``RedstoneTorchBlock.getDirectSignal``); the torch standing on that
    block lights, and powers the block over itself strongly, which feeds
    the dust lying on top of the ceiling; each dust lights the lamp under
    it (``RedstoneWireBlock``, ``RedstoneLampBlock``). **Why no
    observer**, though the catalog's row names one: an observer's output
    is a pulse of 2 ticks (``ObserverBlock.tick``), never a level, so it
    cannot hold lamps lit; the lever's level is carried through blocks and
    two torches instead, and the observer's rules are ``ObserverTap`` and
    ``DaylightClock``.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell:

    * :attr:`WALL`, ``(0, u, 0)``, u 0..3: the casing, the wall column,
      each marked role ``line``; ``(0, 1, 0)``, :attr:`LEVER_BLOCK`, is
      the lever's block;
    * :attr:`LEVER`, ``(0, 1, 1)``: a wall lever on the block north of
      it, off;
    * :attr:`WALL_TORCH`, ``(0, 1, -1)``: a wall torch on the block south
      of it, lit;
    * :attr:`TORCH_BLOCK`, ``(0, 2, -1)``: the casing, marked casing with
      no role named;
    * :attr:`TORCH`, ``(0, 3, -1)``: a redstone torch standing on it,
      unlit;
    * :attr:`TOP`, ``(0, 4, -1)``: the casing, marked as the last;
    * ``(0, 4, k)``, k 0..``lamps``: dust, on top of the ceiling;
    * ``(0, 3, k)``, k 1..``lamps``: the lamps, unlit, set in the
      ceiling.

    The dust's sides and power are what the game's wire rule derives over
    the circuit (:mod:`.circuit`). One port, ``switch``, the lever worked
    by hand from the south (face ``south``), the player standing on
    :attr:`STAND`, the world's floor block under the room. One net,
    ``lights``, the lever to every lamp, which the static signal model
    judges: reached. No volume, no needs. Ceiling only: a floor or a wall
    setting is another layout, and another run.

    **Timing** (javap 26.3): a torch answers on a tick it schedules 2 ticks
    after its input moves (``RedstoneTorchBlock``), a lamp lights the
    moment it is powered and goes dark on a tick it schedules 4 ticks after
    its power goes (``RedstoneLampBlock``). So the lamps are dark 3 ticks
    after the pull and lit at 4 (two torches), and lit 7 ticks after the
    push back and dark at 8 -- which :meth:`scenarios` reads. The run that
    wrote ``fixtures/machines/lights.json`` (``python
    tools/probe_machines.py --version 26.3 --family lights``, 2026-11-30)
    held it at 4 lamps in all eight frames, 2,720 of 2,720 copies each --
    all 256 hash classes and 16 seamed residues, ten executions -- one
    trace a frame, and its twin in none.

    **The twin** (:meth:`twin`) is the same parts with the lever's block
    glass, which carries nothing: the wall torch stays lit, the lamps
    never light, and ``on_off`` fails in every frame. At rest it stands as
    the rule does; the static net check finds every lamp unreached.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: ``lamps`` that is no whole
    number (a ``TypeError``, a bool among them) or not 1 to 14 (an
    ``NBTError``). For ``casing``: ``FROM_PALETTE``, ``None``, a
    :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material` or anything that is no
    block (a ``TypeError``) -- lights in another casing than the one the
    game ran are ``static``; text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`), that is no plain block, or that is
    no conductor -- glass. Stone, smooth stone, stone bricks and planks
    carry it.

    Immutable and hashable: equal to another when its lamps and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The most lamps one row lights.
    MOST = 14
    #: The wall column, the casing: local (across, up, out), designed
    #: facing south.
    WALL = ((0, 0, 0), (0, 1, 0), (0, 2, 0), (0, 3, 0))
    #: The lever's block, in the wall.
    LEVER_BLOCK = (0, 1, 0)
    #: The lever, the port ``switch``, on the wall's south side.
    LEVER = (0, 1, 1)
    #: The wall torch, lit at rest, on the wall's north side.
    WALL_TORCH = (0, 1, -1)
    #: The block over the wall torch, the standing torch's.
    TORCH_BLOCK = (0, 2, -1)
    #: The torch standing on it, unlit at rest.
    TORCH = (0, 3, -1)
    #: The block over the standing torch, which feeds the dust.
    TOP = (0, 4, -1)
    #: The floor block a player stands on to work the lever: the world's.
    STAND = (0, -1, 2)

    __slots__ = ("_lamps", "_casing", "_memo")

    def __init__(self, lamps, *, casing):
        set_ = object.__setattr__
        set_(self, "_lamps", _switched_lamps(lamps))
        set_(self, "_casing", _kept_switched_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a SwitchedLights is immutable")

    def __delattr__(self, name):
        raise AttributeError("a SwitchedLights is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "SwitchedLights":
        return self

    def __deepcopy__(self, memo) -> "SwitchedLights":
        return self

    def __reduce__(self):
        return _rebuilt_switched_lights, (self._lamps, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def lamps(self) -> int:
        """How many lamps the row holds, 1 to 14."""
        return self._lamps

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def lamp_cells(self) -> tuple:
        """The local cells of the lamps, ``(0, 3, k)``, k 1..``lamps``."""
        return tuple((0, 3, k) for k in range(1, self._lamps + 1))

    def _key(self) -> tuple:
        casing = self._casing
        return (self._lamps, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, SwitchedLights):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((SwitchedLights, self._key()))

    def __repr__(self) -> str:
        return (f"<SwitchedLights lamps={self._lamps} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, lever_block) -> Circuit:
        """The layout of :class:`SwitchedLights`' docstring, the lever
        hung on ``lever_block``."""
        casing = self._casing
        parts = [Part.block(cell,
                            lever_block if cell == self.LEVER_BLOCK
                            else casing, casing=_ROLE)
                 for cell in self.WALL]
        parts += [Part.lever(self.LEVER, on="north"),
                  Part.torch(self.WALL_TORCH, on="south", lit=True),
                  Part.block(self.TORCH_BLOCK, casing, casing=True),
                  Part.torch(self.TORCH, on="down", lit=False),
                  Part.block(self.TOP, casing, casing=True)]
        parts += [Part.dust((0, 4, k)) for k in range(self._lamps + 1)]
        lamps = self.lamp_cells
        parts += [Part.lamp(cell) for cell in lamps]
        return Circuit(
            parts, name=name,
            ports=[Port("switch", self.LEVER, "south", HAND,
                        stand=self.STAND)],
            nets=[Net("lights", (self.LEVER,), lamps)])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The switched lights, unplaced, named ``"switched lights"``: what
        a session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(
            _SWITCHED_NAME, self._casing))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"switched lights,
        lever on glass"``: the lever's block glass, which carries no
        signal, so the lamps never light. It differs from :meth:`circuit`
        in :attr:`LEVER_BLOCK` alone."""
        return self._memoized("twin", lambda: self._made(
            _SWITCHED_TWIN_NAME, _GLASS))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(on_off,)``, in the cells of
        the unturned circuit -- the probe maps them through each frame as
        it turns the circuit:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every lamp is dark;
        2. the lever is pulled; 3 ticks on every lamp is still dark, and
           at 4 every lamp is lit;
        3. 20 ticks on, ``Snapshot("on")`` records the box at work -- how
           the play table learns the torches' ``lit`` and the dust's
           ``power``;
        4. the lever is pushed back; 7 ticks on every lamp is still lit,
           and at 8 every lamp is dark;
        5. four ticks on, every cell of the box stands as it did at rest.

        The steps ``fixtures/machines/lights.json`` holds the layout to.
        No step needs a player, the sky or a dimension."""
        return (_on_off_lights(self._lamps),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``switched_lights_<lamps>``, which must pass in every frame, and
        ``switched_lights_<lamps>_twin``, its twin, which must fail. No
        cross-run: lights in another casing are ``static``."""
        n = self._lamps
        scenarios = self.scenarios()
        return ((f"switched_lights_{n}", self.circuit(), scenarios, "pass"),
                (f"switched_lights_{n}_twin", self.twin(), scenarios,
                 "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lights stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the wall's foot at
        ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lights placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the wall's foot:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _switched_lamps(lamps) -> int:
    """``lamps`` as :class:`SwitchedLights` keeps it, or the refusal."""
    if isinstance(lamps, bool) or not isinstance(lamps, int):
        raise TypeError(f"{_SWITCHED}'s lamps is a whole number of lamps, 1 "
                        f"to {SwitchedLights.MOST}, not {lamps!r}")
    if not 1 <= lamps <= SwitchedLights.MOST:
        raise NBTError(f"{_SWITCHED} lights 1 to {SwitchedLights.MOST} "
                       f"lamps, as far as its dust reaches from 15, not "
                       f"{lamps}")
    return lamps


def _kept_switched_casing(casing) -> BlockState:
    """``casing`` as the lights keep it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    rule's own row, that it conducts."""
    _one_block(casing, "casing", _SWITCHED)
    kept = keep(casing, _ROLE, rule=_SWITCHED,
                stands="its wall is built of, its lever and torches hang "
                       "on and its dust lies on",
                probe=SwitchedLights.LEVER_BLOCK)
    written = check_state(casing).canonical()
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_SWITCHED} refuses casing={written}: "
                       f"{_SWITCHED_NOT_A_CONDUCTOR}")
    return kept


@lru_cache(maxsize=None)
def _on_off_lights(lamps: int) -> Scenario:
    """SwitchedLights' one scenario (:meth:`SwitchedLights.scenarios`) for
    ``lamps`` lamps, built once a size."""
    lever = SwitchedLights.LEVER
    cells = tuple((0, 3, k) for k in range(1, lamps + 1))

    def every(lit: bool) -> list:
        return [Expect(cell, {"lit": "true" if lit else "false"})
                for cell in cells]

    return Scenario("on_off", tuple(
        [Snapshot("rest"), Wake()] + every(False)
        + [Use(lever), Wait(3)] + every(False)
        + [Wait(1)] + every(True)
        + [Wait(20), Snapshot("on"), Use(lever), Wait(7)] + every(True)
        + [Wait(1)] + every(False)
        + [Wait(4), Unchanged("rest")]))


def _rebuilt_switched_lights(lamps, casing) -> SwitchedLights:
    """Switched lights rebuilt through their constructor, which is how one
    unpickles."""
    return SwitchedLights(lamps, casing=casing)
