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
from ....schem.structure import STRUCTURE_VOID
from ..._plan import refuse_many
from ...block_facts import facts, family_of, holds_fluid, mechanics
from ...blockinfo import check_state, falls
from ...style import FROM_PALETTE
from .._common import _derived, _empty
from .circuit import Circuit, HAND, Net, Port
from .parts import Part
from .scenario import Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake

__all__ = ["LampSwitch"]

#: The circuit's name, and its twin's.
_NAME = "lamp switch"
_TWIN_NAME = "lamp switch, repeater reversed"


def _unfit(state: BlockState) -> str | None:
    """Why ``state``, complete and canonical, cannot carry a lamp switch's
    line, or None: the first of these that applies, read off the generated
    facts (:mod:`~heaton_voxel.craft.block_facts`).

    1. any of the game's airs, a structure void, or a state holding fluid
       (a waterlogged one included): nothing to stand dust on;
    2. dust does not stand on it (``Mechanics.dust`` bit 1,
       ``RedstoneWireBlock.canSurviveOn``: a sturdy top, or a hopper);
    3. its top is not rigid (``Mechanics.rigid``), which a repeater needs;
    4. its top is not full (``Facts.holds("up")``), which a floor lever
       needs (``footing("minecraft:lever")`` on a floor is ``(("down",
       "full"),)``);
    5. it is a signal source, which would power the line;
    6. it reads a signal (``family_of``), so powering the line would change
       it;
    7. it holds a block entity;
    8. it falls where nothing holds it up (``blockinfo.falls``);
    9. it takes random ticks: it changes by itself.

    Over the game's 35,723 states, the third never applies once the second
    does not (a full top is a rigid one, and a hopper's rim is rigid): it
    is kept for a game whose dust stands where a repeater cannot. The
    fourth applies to the hopper alone, which the sixth and the seventh
    would refuse too (it reads a signal and holds a block entity): the
    first that applies is the one said."""
    name, properties = state.name, state.properties
    if _empty(state) or name == STRUCTURE_VOID:
        return "it is nothing to stand dust on"
    if holds_fluid(name, properties):
        return "it holds fluid, which is nothing to stand dust on"
    found = mechanics(name, properties)
    if not found.dust & 1:
        return ("dust does not stand on it (RedstoneWireBlock.canSurviveOn: "
                "a sturdy top, or a hopper)")
    if not found.rigid:
        return "a repeater does not stand on it: its top is not rigid"
    if not facts(name, properties).holds("up"):
        return "a floor lever does not stand on it: it needs a full top"
    if found.source:
        return "it gives a signal of its own, which would power the line"
    family = family_of(name)
    if family is not None:
        return (f"it reads a signal ({family}), so powering the line would "
                f"change it")
    if found.block_entity:
        return "it holds a block entity"
    if falls(name):
        return "it falls where nothing holds it up"
    if found.random_ticks:
        return "it changes by itself (it takes random ticks)"
    return None


def _casing(casing) -> BlockState:
    """``casing`` as a lamp switch keeps it, or the refusal saying why it
    cannot be one: a block named at the call -- an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)`` --
    that the game has (:func:`~heaton_voxel.craft.blockinfo.check_state`),
    fit to carry the line (:func:`_unfit`) and a plain block
    (:meth:`~.parts.Part.block`). Kept as its canonical state less the
    properties a block update derives, which the circuit settles: so two
    spellings of one block are one casing."""
    if casing is FROM_PALETTE:
        raise TypeError("LampSwitch's casing is named at the call, not read "
                        "from a Builder's palette: a machine has no material "
                        "default, so pass the block's id")
    if casing is None:
        raise TypeError("LampSwitch's casing is None, which names no block: "
                        "name the block its line stands on, as "
                        "casing='minecraft:stone'")
    refuse_many(casing)
    if not isinstance(casing, (str, BlockState, tuple)):
        raise TypeError(f"LampSwitch's casing is a block -- an id, a "
                        f"BlockState or (name, properties) -- not {casing!r}")
    given = check_state(casing)
    written = given.canonical()
    why = _unfit(written)
    if why is not None:
        raise NBTError(f"LampSwitch refuses casing={written}: {why}")
    try:
        Part.block(LampSwitch.LEVER, given, casing=True)
    except NBTError as error:
        raise NBTError(f"LampSwitch refuses casing={written}: "
                       f"{error}") from None
    skip = _derived(written.name)
    return BlockState(written.name, {key: value for key, value
                                     in written.properties.items()
                                     if key not in skip})


class LampSwitch:
    """A floor lever lighting a redstone lamp twenty cells of wire away,
    round a corner: the phase-1 slice of the machine program, small enough
    to run in every turn at every hash class, and long enough that the line
    needs its repeater.

    ``casing`` names the block the line stands on, every cell of its floor
    course: an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``. It is always named, since a machine has no material
    default, and :attr:`casing` keeps its canonical state less what a block
    update derives (so ``minecraft:oak_slab[type=top]`` and
    ``minecraft:oak_slab[type=top,waterlogged=false]`` are one casing).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course the machine writes:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(0, -1, o)``, o 0..11; ``(a, -1, 11)``,  the casing, marked
    a 1..10                                     ``casing=True``: 22 cells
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

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``Mix`` or a ``Material``
    (a ``TypeError``, as every machine role refuses one in phase 1),
    ``FROM_PALETTE``, ``None`` or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's ``ValueError``);
    a block, property or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing the line cannot stand on
    (:func:`_unfit`: nothing, fluid, no top dust or a repeater or a floor
    lever stands on, a signal source, a signal reader, a block entity, a
    block that falls, one that changes by itself) or one that is no plain
    block (:meth:`.parts.Part.block`: slime, a piston arm, a stair naming
    its shape). Stone, smooth stone, stone bricks, glass and dirt all
    carry it.

    Immutable and hashable: equal to another when their casings are. A
    copy is the value itself, and a pickle rebuilds it through its
    constructor.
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
        set_(self, "_casing", _casing(casing))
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
    def casing(self) -> BlockState:
        """The block of the casing course: its canonical state less the
        properties a block update derives."""
        return self._casing

    def _key(self) -> tuple:
        return (self._casing.name,
                tuple(sorted(self._casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, LampSwitch):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((LampSwitch, self._key()))

    def __repr__(self) -> str:
        return f"<LampSwitch casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, toward: str) -> Circuit:
        """The L of :class:`LampSwitch`'s docstring on this casing, its
        repeater's signal leaving ``toward``."""
        lamp_across, _, corner_out = self.LAMP
        casing = self._casing
        parts = [Part.block((0, -1, out), casing, casing=True)
                 for out in range(corner_out + 1)]
        parts += [Part.block((across, -1, corner_out), casing, casing=True)
                  for across in range(1, lamp_across + 1)]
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

    def circuit(self) -> Circuit:
        """The lamp switch, unplaced, named ``"lamp switch"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, "east"))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"lamp switch, repeater
        reversed"``: the same parts with the repeater's signal leaving west,
        back toward the lever, so its input is on the lamp's side and
        nothing the lever sends reaches the lamp. It differs from
        :meth:`circuit` in the repeater's cell alone."""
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

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the switch,
        which must pass, and its twin, which must fail, in every frame."""
        scenarios = self.scenarios()
        return (("lamp_switch", self.circuit(), scenarios, "pass"),
                ("lamp_switch_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lamp switch stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its lever at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lamp switch placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its lever: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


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
