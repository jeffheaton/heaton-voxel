"""Amenities: the machines a home is more comfortable for -- the rules of
the catalog's last category, "Quality of life and decorative"
(``catalog.CATEGORIES``).

Each rule here is a value: named by the materials it asks for, it gives
the :class:`~.circuit.Circuit` it lays, the twin built to fail beside it,
and the scenarios the game's test server is asked, so the probe
(``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. Phase 1 holds one rule,
:class:`LampSwitch`, the slice every part of the machine program was
built against; M1 brings ``NightLights`` and ``SwitchedLights`` here.

**Where each design came from.**

* ``LampSwitch``: a floor lever's 15 carried by dust, one repeater
  restoring it past 15 cells, a redstone lamp lit where the line ends --
  the game's own ``RedstoneWireBlock`` (a dust one weaker than the
  strongest beside it), ``RepeaterBlock`` (any input gives 15 out, after
  ``DELAY * 2`` ticks) and ``RedstoneLampBlock`` (lit at once, put out
  four ticks after its power goes). Ours: the L layout and its casing
  course. Its verdicts: ``fixtures/machines/amenities.json``.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...geometry import Frame
from ...style import Mix
from .casing import at_cell, cross_of, keep
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .scenario import Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake

__all__ = ["LampSwitch"]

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
