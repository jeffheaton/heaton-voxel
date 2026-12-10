"""The T flip-flop: a button that turns a light on and the next press off,
family ``flipflops``.

One rule stands here, :class:`TFlipFlop`, which answers the catalog's
request "T flip-flops": a stone button hung on a block, a waxed copper bulb
beside the block, a comparator reading the bulb and a redstone lamp in front
of the comparator. Beside it stands the one function that lays a row of its
units, :func:`toggle_row`, which ``TFlipFlop`` with its lamp is at a count
of 1 and a toggle ``MemoryArray`` at its own count, so the two share one
tiling by construction and a one-unit row has the flip-flop's layout
digest. ``TFlipFlop`` owns that layout: the family ``flipflops`` runs it,
and no other family runs a toggle row of one.

**Where the design came from.** The game's own ``CopperBulbBlock``,
``ButtonBlock``, ``ComparatorBlock`` and ``RedstoneLampBlock`` (javap 26.3):
a copper bulb flips its light on a rising signal (``checkAndFlip``), and a
comparator reads 15 of a lit one. A copper bulb read by a comparator is the
game's one-block toggle, described on the Minecraft Wiki's copper bulb
page; the layout is ours, drawn from the bytecode in the later track's
sixth group's design, and the static signal model finds it at rest with
the bulb lit and unlit.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from .casing import keep
from .circuit import Circuit, HAND, Net, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import Expect, Press, Scenario, Snapshot, Unchanged, Wait, Wake

__all__ = ["TFlipFlop", "ToggleRow", "toggle_row"]

#: The rule's name, as its refusals say it.
_RULE = "TFlipFlop"

#: The circuits' names.
_NAME = "t flip-flop"
_BARE_NAME = "t flip-flop, bulb alone"

#: The casing role of every casing cell (``casing.ROLES``): what the button
#: hangs on and the comparator stands on.
_ROLE = "line"

#: The button every unit is worked by.
_BUTTON = "minecraft:stone_button"

#: The bulb a rule lays when it names none.
_BULB = "minecraft:waxed_copper_bulb"

#: The twin's mount, which carries no signal.
_GLASS_BLOCK = "minecraft:glass"

#: The rule's own rows for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and the button's power must pass "
                    "through the block it hangs on to the bulb beside it")
_READ_AS_ITSELF = ("a comparator reads an analog signal of it, which "
                   "ComparatorBlock.getInputSignal takes ahead of the power "
                   "into the block, so a reader set behind a cell of it "
                   "would read the block and not the signal")

#: One unit's local cells, ``(across, up, out)`` designed facing south --
#: across +x, out +z -- with ``up=0`` the feet cell.
_MOUNT = (0, 0, 0)
_BUTTON_CELL = (0, 0, -1)
_BULB_CELL = (1, 0, 0)
_COMPARATOR = (2, 0, 0)
_UNDER = (2, -1, 0)
_LAMP = (3, 0, 0)
_STAND = (0, -1, -2)

#: The step from one unit of a row to the next: one empty column between a
#: lamp and the next mount, since a pressed mount powers what is beside it.
_STEP = (5, 0, 0)


class ToggleRow(NamedTuple):
    """What :func:`toggle_row` lays: the parts of every unit, the tiles that
    say they are copies of one, and each unit's button, stand and lamp, in
    the order of the units."""

    #: Every part of every unit, unit 0 first.
    parts: tuple
    #: ``Tiles(count, (5, 0, 0), unit 0's cells)``: no tail, no items.
    tiles: Tiles
    #: Each unit's button, a hand port's cell.
    buttons: tuple
    #: Each unit's stand: the floor block a player presses its button from.
    stands: tuple
    #: Each unit's lamp.
    lamps: tuple


def _moved(cell, across: int) -> tuple:
    return (cell[0] + across, cell[1], cell[2])


def _unit(across: int, casing: BlockState, mount: BlockState, bulb: str,
          lamp: bool) -> list:
    """One unit's parts, moved ``across`` along across: the mount
    ``mount``, the stone button on its north face, the bulb ``bulb``
    unlit, and where ``lamp`` the comparator toward east on ``casing`` and
    the lamp."""
    parts = [Part.block(_moved(_MOUNT, across), mount, casing=_ROLE),
             Part.button(_moved(_BUTTON_CELL, across), on="south",
                         block=_BUTTON),
             Part.bulb(_moved(_BULB_CELL, across), bulb)]
    if lamp:
        parts += [Part.comparator(_moved(_COMPARATOR, across),
                                  toward="east"),
                  Part.block(_moved(_UNDER, across), casing, casing=_ROLE),
                  Part.lamp(_moved(_LAMP, across))]
    return parts


def _count(count) -> int:
    """``count`` as a row takes it, or the refusal."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"a toggle row's count is how many units it lays, a "
                        f"whole number, not {count!r}")
    if count < 1:
        raise NBTError(f"a toggle row lays 1 unit or more, not {count}")
    return count


def toggle_row(count, casing, *, bulb=_BULB, rule: str = _RULE) -> ToggleRow:
    """``count`` toggle units in a row along across, unit ``k`` the unit
    of :class:`TFlipFlop` with its lamp moved ``5 k`` cells, and the
    :class:`~.circuit.Tiles` that say so: ``Tiles(count, (5, 0, 0), unit)``
    with ``unit`` the six cells of unit 0, no tail and no items. The one
    function both ``TFlipFlop(lamp=True)`` (at a count of 1) and a toggle
    ``MemoryArray`` lay, so the two share one tiling digest whatever the
    count, and a row of one is the flip-flop's layout.

    ``casing`` and ``bulb`` are held as :class:`TFlipFlop` holds them,
    ``rule`` naming the rule the refusals speak for. ``count`` that is no
    whole number is a ``TypeError``, and one under 1 an ``NBTError``."""
    count = _count(count)
    casing = _kept_casing(casing, rule)
    bulb = _kept_bulb(bulb, rule)
    parts = []
    for k in range(count):
        parts += _unit(_STEP[0] * k, casing, casing, bulb, True)
    unit = tuple(sorted(part.at for part in parts[:6]))
    return ToggleRow(
        parts=tuple(parts),
        tiles=Tiles(count, _STEP, unit),
        buttons=tuple(_moved(_BUTTON_CELL, _STEP[0] * k)
                      for k in range(count)),
        stands=tuple(_moved(_STAND, _STEP[0] * k) for k in range(count)),
        lamps=tuple(_moved(_LAMP, _STEP[0] * k) for k in range(count)))


class TFlipFlop:
    """A stone button hung on a block, a waxed copper bulb beside the
    block, a comparator reading the bulb and a redstone lamp: press the
    button and the lamp comes on, press it again and it goes off. The
    catalog's "T flip-flops". With ``lamp=False`` the comparator, its
    casing and the lamp are left out, and the bulb, which shines at 15, is
    the read-out.

    ``casing`` names the block the button hangs on and the comparator
    stands on: an id, a :class:`~heaton_voxel.blocks.BlockState` or
    ``(name, properties)``, always named, since a machine has no material
    default, and kept as its canonical state less what a block update
    derives. Every casing cell plays the role ``line`` (:mod:`.casing`).
    ``bulb`` is one of the four waxed copper bulbs, the plain waxed one
    unless named (``Part.bulb``).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    floor course the machine may write:

    ============================  ==========================================
    ``(0, 0, 0)``                 casing, the button's mount
    ``(0, 0, -1)``                a stone button on the mount's north face
    ``(1, 0, 0)``                 the bulb, unlit
    ``(2, 0, 0)``; ``(2, -1, 0)``  a comparator toward east, compare mode,
                                  written at output 0; casing under it
    ``(3, 0, 0)``                 a redstone lamp, unlit
    ============================  ==========================================

    One port, ``toggle``, the button worked by hand from the north (face
    ``north``), the player standing on :attr:`STAND`, the world's floor
    block two north of the mount. One net, ``toggle``, the button to the
    lamp -- to the bulb without one -- which the writer does not judge: no
    rule of the static model says what a hand does to a button, and past
    the button the net runs through the bulb's flip, which is play. So the
    rule is written only where the game ran its layout, at ``run`` (or
    ``tiled``, as a row). No volume beyond the port's stand.

    **The tiles.** With its lamp the flip-flop is :func:`toggle_row` at a
    count of 1, and its circuit declares those tiles; without its lamp,
    and its twin, it declares none.

    **How it moves** (javap 26.3). The press powers the mount directly;
    the bulb beside it sees the rise and flips in that tick
    (``CopperBulbBlock.checkAndFlip``), setting ``powered`` with it; the
    button lets go 20 ticks on (``ButtonBlock``), which only clears the
    bulb's ``powered``. The comparator follows the bulb 2 ticks behind, and
    the lamp lights the moment it is powered and goes dark on a tick 4
    after its power ends: lit 2 ticks after the press that lights the
    bulb, dark 6 after the press that puts it out.

    **What it is honest about.** A second press inside the button's 20
    ticks does nothing; anything else that powers the mount toggles it as
    well; the lamp is one comparator's reach from the bulb. No dust and no
    piston: one copy an execution, and a verdict covers every site.

    **The twin** (:meth:`twin`) is the same parts with the mount of glass,
    which carries no signal: the button powers nothing, the bulb never
    lights, and ``toggle`` fails at its first read of the bulb. No static
    check refuses it. It declares no tiles.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``lamp`` that is no bool
    (a ``TypeError``); for ``casing``, ``FROM_PALETTE``, ``None``, a
    :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material` or anything that is no
    block (a ``TypeError``) -- a flip-flop in another casing than the one
    the game ran is ``static``, and a Mix has no one layout; text that does
    not parse (the parser's ``ValueError``); a block, property or value
    the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), is no plain block, carries no signal, or is a
    block a comparator reads an analog signal of. For ``bulb``, a Mix or a
    Material (a ``TypeError``) and anything that is no waxed copper bulb,
    or that names its ``lit`` or ``powered`` (``Part.bulb``'s words).

    Immutable and hashable: equal to another when its casing, lamp and bulb
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The mount, the block the button hangs on.
    MOUNT = _MOUNT
    #: The button, the port ``toggle``.
    BUTTON = _BUTTON_CELL
    #: The bulb.
    BULB = _BULB_CELL
    #: The comparator reading the bulb, where there is a lamp.
    COMPARATOR = _COMPARATOR
    #: The lamp, where there is one.
    LAMP = _LAMP
    #: The floor block a player stands on to press the button.
    STAND = _STAND
    #: The step from one unit of a toggle row to the next.
    STEP = _STEP

    __slots__ = ("_casing", "_lamp", "_bulb", "_memo")

    def __init__(self, casing, *, lamp=True, bulb=_BULB):
        set_ = object.__setattr__
        if not isinstance(lamp, bool):
            raise TypeError(f"{_RULE}'s lamp is True or False -- whether a "
                            f"comparator and a lamp read the bulb -- not "
                            f"{lamp!r}")
        set_(self, "_casing", _kept_casing(casing, _RULE))
        set_(self, "_lamp", lamp)
        set_(self, "_bulb", _kept_bulb(bulb, _RULE))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a TFlipFlop is immutable")

    def __delattr__(self, name):
        raise AttributeError("a TFlipFlop is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "TFlipFlop":
        return self

    def __deepcopy__(self, memo) -> "TFlipFlop":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._lamp, self._bulb)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def lamp(self) -> bool:
        """Whether a comparator and a lamp read the bulb."""
        return self._lamp

    @property
    def bulb(self) -> str:
        """The bulb's id, one of the four waxed copper bulbs."""
        return self._bulb

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())),
                self._lamp, self._bulb)

    def __eq__(self, other) -> bool:
        if not isinstance(other, TFlipFlop):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((TFlipFlop, self._key()))

    def __repr__(self) -> str:
        return (f"<TFlipFlop casing={self._casing} lamp={self._lamp} "
                f"bulb={self._bulb}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, mount, tiled: bool) -> Circuit:
        """The layout of :class:`TFlipFlop`'s table, its mount ``mount``;
        through :func:`toggle_row`, with its tiles, where ``tiled``."""
        sink = _LAMP if self._lamp else _BULB_CELL
        if tiled:
            row = toggle_row(1, self._casing, bulb=self._bulb)
            parts, tiles = list(row.parts), row.tiles
        else:
            parts = _unit(0, self._casing, mount, self._bulb, self._lamp)
            tiles = None
        return Circuit(
            parts, name=name,
            ports=[Port("toggle", _BUTTON_CELL, "north", HAND,
                        stand=_STAND)],
            nets=[Net("toggle", (_BUTTON_CELL,), (sink,))],
            tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The flip-flop, unplaced, named ``"t flip-flop"`` (``"t
        flip-flop, bulb alone"`` without its lamp): what a session places
        and what the game runs (:meth:`cases`). With its lamp it declares
        the tiles of :func:`toggle_row` at a count of 1."""
        name = _NAME if self._lamp else _BARE_NAME
        return self._memoized("circuit", lambda: self._made(
            name, self._casing, self._lamp))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"t flip-flop, mount of
        glass"`` (``"t flip-flop, bulb alone, mount of glass"`` without its
        lamp): the same parts with the mount of glass, which carries no
        signal, so the bulb never lights. It differs from :meth:`circuit`
        in the mount's cell alone, and declares no tiles. Only the lamp's
        twin is run (:meth:`cases`)."""
        name = (_NAME if self._lamp else _BARE_NAME) + ", mount of glass"
        return self._memoized("twin", lambda: self._made(
            name, BlockState(_GLASS_BLOCK), False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame. Every
        tick below counts from the press before it:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and ``Unchanged("rest")``;
        2. the button is pressed, and the bulb is ``lit=true,
           powered=true`` in that tick; the lamp is dark at 1 and lit at 2;
        3. at 25, past the button's release, the bulb is ``lit=true,
           powered=false`` and the lamp lit;
        4. the button is pressed again, and the bulb is ``lit=false`` in
           that tick; the lamp is lit at 5 and dark at 6;
        5. at 25 every cell of the box stands as it did at rest
           (``Unchanged("rest", name="restored")``);
        6. steps 2 to 5 once more, so four presses, the last
           ``Unchanged`` named ``restored_again``.

        Without the lamp, the bulb's readings alone, at the same ticks. No
        step needs a player, the sky or a dimension."""
        return (_toggle(self._lamp),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: with its lamp
        ``t_flip_flop``, which must pass in every frame, and
        ``t_flip_flop_twin``, its twin, which must fail; without it
        ``t_flip_flop_no_lamp`` alone, which must pass -- the lamp's twin
        is the layout's one twin. No cross-run: a flip-flop in another
        casing is ``static``."""
        scenarios = self.scenarios()
        if not self._lamp:
            return (("t_flip_flop_no_lamp", self.circuit(), scenarios,
                     "pass"),)
        return (("t_flip_flop", self.circuit(), scenarios, "pass"),
                ("t_flip_flop_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The flip-flop stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the mount at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The flip-flop placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the mount: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _kept_casing(casing, rule: str = _RULE) -> BlockState:
    """``casing`` as a toggle rule keeps it: refused as a Mix or a
    Material, then held to the role ``line`` (:func:`.casing.keep`), then
    to the rule's own rows: that it conducts, since the button's power
    passes through the mount, and that no comparator reads an analog
    signal of it. ``rule`` names the rule the refusals speak for."""
    _one_block(casing, "casing", rule)
    kept = keep(casing, _ROLE, rule=rule,
                stands="its button hangs on and its comparator stands on",
                probe=_MOUNT)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{rule} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{rule} refuses casing={written}: "
                       f"{_READ_AS_ITSELF}")
    return kept


def _kept_bulb(bulb, rule: str = _RULE) -> str:
    """``bulb`` as a toggle rule keeps it, its id: refused as a Mix or a
    Material, then held to ``Part.bulb``, which takes the four waxed copper
    bulbs alone."""
    _one_block(bulb, "bulb", rule)
    return Part.bulb(_BULB_CELL, bulb).cells[_BULB_CELL].name


@lru_cache(maxsize=None)
def _toggle(lamp: bool) -> Scenario:
    """TFlipFlop's one scenario (:meth:`TFlipFlop.scenarios`), with the
    lamp's readings where ``lamp``, built once each."""
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    for name in ("restored", "restored_again"):
        steps += [Press(_BUTTON_CELL),
                  Expect(_BULB_CELL, {"lit": "true", "powered": "true"})]
        if lamp:
            steps += [Wait(1), Expect(_LAMP, {"lit": "false"}),
                      Wait(1), Expect(_LAMP, {"lit": "true"}),
                      Wait(23)]
        else:
            steps.append(Wait(25))
        steps.append(Expect(_BULB_CELL, {"lit": "true", "powered": "false"}))
        if lamp:
            steps.append(Expect(_LAMP, {"lit": "true"}))
        steps += [Press(_BUTTON_CELL), Expect(_BULB_CELL, {"lit": "false"})]
        if lamp:
            steps += [Wait(5), Expect(_LAMP, {"lit": "true"}),
                      Wait(1), Expect(_LAMP, {"lit": "false"}),
                      Wait(19)]
        else:
            steps.append(Wait(25))
        steps.append(Unchanged("rest", name=name))
    return Scenario("toggle", tuple(steps))


def _rebuilt(casing, lamp, bulb) -> TFlipFlop:
    """A flip-flop rebuilt through its constructor, which is how one
    unpickles."""
    return TFlipFlop(casing, lamp=lamp, bulb=bulb)
