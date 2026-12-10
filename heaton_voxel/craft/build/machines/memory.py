"""Memory arrays: a row of one-bit cells, each holding a light on or off,
family ``memories``.

One rule stands here, :class:`MemoryArray`, which answers the catalog's
request "memory cells, T flip-flop arrays, RAM" with a row of independent
one-bit cells declared as :class:`~.circuit.Tiles`, each cell one of two
kinds:

* ``cell="toggle"`` -- :func:`.flipflops.toggle_row` at the array's count:
  a stone button on a block, a waxed copper bulb beside the block, a
  comparator reading the bulb and a lamp, each press of the button flipping
  the lamp. A toggle row of one is :class:`~.flipflops.TFlipFlop`'s layout,
  which the family ``flipflops`` owns, so this family runs toggle rows of
  two and three and no toggle row of one;
* ``cell="latch"`` -- a ring of three repeaters and a comparator in
  subtract mode through four blocks of casing, which holds its own signal
  once a ``set`` button starts it and lets it go when a ``reset`` button
  feeds the comparator's side, with a lamp beside the ring.

**Where the design came from.** The game's own ``RepeaterBlock``,
``ComparatorBlock``, ``ButtonBlock``, ``CopperBulbBlock`` and
``RedstoneLampBlock`` (javap 26.3): a diode reads the block behind it, a
comparator in subtract mode gives its rear less its side, a stone button
holds 20 ticks. A repeater loop held by its own signal is a standard
memory circuit, described with the copper-bulb toggle in the Minecraft
Wiki's pages on the repeater, the comparator and the copper bulb and its
memory-circuit tutorial; the layouts are ours, drawn from the bytecode in
the later track's sixth group's design, and the latch ring's ticks were
asked of the game in that design's review (a development run, nothing
vendored).

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .flipflops import TFlipFlop, _kept_casing as _toggle_casing, toggle_row
from .parts import Part
from .pistons import _one_block, _written
from .scenario import Expect, Press, Scenario, Snapshot, Unchanged, Wait, Wake

__all__ = ["MemoryArray"]

#: The rule's name, as its refusals say it.
_RULE = "MemoryArray"

#: The two kinds of cell, in the order the catalog names them.
_KINDS = ("toggle", "latch")

#: The counts the family runs, by kind: no toggle row of one, which is
#: ``TFlipFlop``'s layout and the family ``flipflops``'s.
_UNITS = {"toggle": (2, 3), "latch": (1, 2, 3)}

#: The casing role of every casing cell (``casing.ROLES``).
_ROLE = "line"

#: The button every cell is worked by.
_BUTTON = "minecraft:stone_button"

#: The toggle twin's mount, which carries no signal.
_GLASS_BLOCK = "minecraft:glass"

#: The volume kind of the latch's center cell.
_CLEAR = "clear"

#: The latch's own rows for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and each button's power must "
                    "pass through the block it hangs on, and the ring's "
                    "signal through each block between two of its diodes, "
                    "to the diode behind it")
_READ_AS_ITSELF = ("a comparator reads an analog signal of it, which "
                   "ComparatorBlock.getInputSignal takes ahead of the power "
                   "into the block, so the ring's comparator, set behind a "
                   "cell of it, would read the block and not the signal")

#: The latch's cells, local ``(across, up, out)`` designed facing south --
#: across +x, out +z -- with ``up=0`` the feet cell.
_R1 = (0, 0, 0)
_X1 = (1, 0, 0)
_LAMP = (2, 0, 0)
_R2 = (1, 0, -1)
_X2 = (1, 0, -2)
_R3 = (0, 0, -2)
_X3 = (-1, 0, -2)
_C = (-1, 0, -1)
_X4 = (-1, 0, 0)
_SET = (-1, 0, 1)
_RR = (-2, 0, -1)
_MR = (-3, 0, -1)
_RESET = (-3, 0, 0)
_CENTER = (0, 0, -1)
#: The floor blocks a player stands on to press ``set`` and ``reset``:
#: each one in front of its button.
_SET_STAND = (-1, -1, 2)
_RESET_STAND = (-3, -1, 1)
#: The casing under each diode, in the floor course.
_UNDER = ((0, -1, 0), (1, -1, -1), (0, -1, -2), (-1, -1, -1), (-2, -1, -1))
#: The casing at ``up=0``: the four blocks of the ring, then the reset
#: button's mount.
_RING_BLOCKS = (_X1, _X2, _X3, _X4, _MR)

#: The step from one cell of a row to the next, by kind: a toggle unit is
#: four columns wide and a latch six, each with one empty column after it.
_STEPS = {"toggle": TFlipFlop.STEP, "latch": (7, 0, 0)}

#: Game ticks a stone button holds (``ButtonBlock``), and every wait after
#: a press, past it.
_HELD = 20
_SETTLE = 25


def _moved(cell, across: int) -> tuple:
    return (cell[0] + across, cell[1], cell[2])


def _latch_unit(across: int, casing: BlockState, rr_toward: str) -> list:
    """One latch's parts, moved ``across`` along across, its reset
    repeater pointing ``rr_toward``."""
    parts = [Part.block(_moved(cell, across), casing, casing=_ROLE)
             for cell in _UNDER + _RING_BLOCKS]
    parts += [
        Part.repeater(_moved(_R1, across), toward="east"),
        Part.repeater(_moved(_R2, across), toward="north"),
        Part.repeater(_moved(_R3, across), toward="west"),
        Part.comparator(_moved(_C, across), toward="south", mode="subtract"),
        Part.repeater(_moved(_RR, across), toward=rr_toward),
        Part.button(_moved(_SET, across), on="north", block=_BUTTON),
        Part.button(_moved(_RESET, across), on="north", block=_BUTTON),
        Part.lamp(_moved(_LAMP, across)),
    ]
    return parts


def _latch_unit_cells() -> tuple:
    """Copy 0's cells: its parts' and its center, kept clear."""
    cells = set(_UNDER + _RING_BLOCKS)
    cells |= {_R1, _R2, _R3, _C, _RR, _SET, _RESET, _LAMP, _CENTER}
    return tuple(sorted(cells))


def _counted(count) -> int:
    """``count`` as the array takes it, or the refusal."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is how many cells it lays, a whole "
                        f"number, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} lays 1 cell or more, not {count}")
    return count


def _kind(cell) -> str:
    """``cell`` as the array takes it, or the refusal."""
    if not isinstance(cell, str):
        raise TypeError(f"{_RULE}'s cell is 'toggle' or 'latch', not "
                        f"{cell!r}")
    if cell not in _KINDS:
        raise NBTError(f"{_RULE}'s cell is 'toggle' -- a copper bulb a "
                       f"button flips -- or 'latch' -- a repeater ring set "
                       f"and reset by two buttons -- not {cell!r}")
    return cell


def _latch_casing(casing) -> BlockState:
    """``casing`` as a latch keeps it: refused as a Mix or a Material, then
    held to the role ``line`` (:func:`.casing.keep`), then to the latch's
    own rows: that it conducts, since every button and every diode of the
    ring powers the block in front of it for the next, and that no
    comparator reads an analog signal of it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its buttons hang on and its diodes stand on",
                probe=_X4)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_READ_AS_ITSELF}")
    return kept


class MemoryArray:
    """A row of ``count`` one-bit cells along across, each a light that
    stays on or off until it is changed, nothing joining one cell to
    another: the catalog's "memory cells, T flip-flop arrays, RAM" for its
    first two expressions. ``cell`` names the kind of every cell,
    ``"toggle"`` or ``"latch"``.

    ``casing`` names the block the buttons hang on and the diodes stand on:
    an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, always named, since a machine has no material default,
    and kept as its canonical state less what a block update derives. Every
    casing cell plays the role ``line`` (:mod:`.casing`).

    **A toggle cell** is :class:`~.flipflops.TFlipFlop`'s unit with its
    lamp, laid by :func:`.flipflops.toggle_row` at a step of 5 across: one
    empty column between a lamp and the next mount, since a pressed mount
    powers what is beside it. Its port ``toggle_<i>`` is the button of
    cell ``i``, pressed from the north, the player on the floor block two
    north of its mount; its net ``toggle_<i>`` runs from that button to
    cell ``i``'s lamp. A toggle row of one has ``TFlipFlop``'s layout
    digest and its tiling digest, and so is written on ``TFlipFlop``'s
    verdict.

    **A latch cell**, at a step of 7 across, every part at ``up=0`` on
    casing at ``up=-1`` under each diode:

    ===================  ================================================
    ``(0, 0, 0)``        repeater ``R1`` toward east
    ``(1, 0, 0)``        casing ``X1``; a redstone lamp at ``(2, 0, 0)``
    ``(1, 0, -1)``       repeater ``R2`` toward north
    ``(1, 0, -2)``       casing ``X2``
    ``(0, 0, -2)``       repeater ``R3`` toward west
    ``(-1, 0, -2)``      casing ``X3``
    ``(-1, 0, -1)``      comparator ``C`` toward south, subtract mode,
                         written at output 0
    ``(-1, 0, 0)``       casing ``X4``; the ``set`` button on its south
                         face, ``(-1, 0, 1)``
    ``(-2, 0, -1)``      repeater ``Rr`` toward east, into ``C``'s side
    ``(-3, 0, -1)``      casing ``Mr``; the ``reset`` button on its south
                         face, ``(-3, 0, 0)``
    ===================  ================================================

    The ring is ``R1 -> X1 -> R2 -> X2 -> R3 -> X3 -> C -> X4 -> R1``,
    each diode reading the block behind it. ``set`` powers ``X4``; 2 ticks
    on ``R1`` lights ``X1`` and the lamp beside it, and 8 ticks on the
    signal is back at ``X4``, inside the button's 20, so the ring holds it.
    ``reset`` reaches ``C``'s side through ``Rr`` at 2; ``C`` gives ``15 -
    15 = 0`` at 4, ``R1`` goes out at 6 and the lamp at 10, and the ring is
    empty before the button lets go. The center cell ``(0, 0, -1)`` is
    ``C``'s other side and is kept clear (volume ``clear``). Ports
    ``set_<i>`` and ``reset_<i>``, each pressed from the south, the player
    on the floor block in front of its button; nets ``set_<i>``, the set
    button to the lamp, and ``reset_<i>``, the reset button to ``Rr``.

    **Proof.** Every net starts at a button, which no rule of the static
    signal model says what a hand does to, so the writer judges none of
    them and the array is written only where the game ran its layout, at
    ``run``, or at ``tiled`` at a count it did not run: each kind declares
    ``Tiles(count, step, unit)``, no tail and no items. No dust and no
    piston: one copy an execution, and a verdict covers every site. At rest
    a latch ring is a loop nothing disturbs, which the static model judges.

    **The twin** (:meth:`twin`) is the same row with cell 0 changed and no
    tiles: for the latch, ``Rr`` turned round, so ``reset`` never reaches
    ``C`` and the lamp stays lit -- the family's one twin, run at a count
    of 1; for the toggle, cell 0's mount of glass, which is
    ``TFlipFlop``'s twin at a count of 1 and is run by the family
    ``flipflops``, never here.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``) or is under 1 (an ``NBTError``); a ``cell``
    that is no string (a ``TypeError``) or neither kind (an ``NBTError``);
    for ``casing``, what :class:`~.flipflops.TFlipFlop` refuses of its own
    for a toggle row, in this rule's name, and for a latch the same rows in
    the latch's words: ``FROM_PALETTE``, ``None``, a
    :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material` or anything that is no
    block (a ``TypeError``); a block, property or value the game does not
    have; and, as an ``NBTError``, a casing that cannot play the role
    ``line``, is no plain block, carries no signal, or is a block a
    comparator reads an analog signal of.

    Immutable and hashable: equal to another when its count, casing and
    kind are. A copy is the value itself, and a pickle rebuilds it through
    its constructor.
    """

    #: The kinds of cell.
    KINDS = _KINDS
    #: The counts the family runs, by kind.
    UNITS = _UNITS
    #: The step from one cell to the next, by kind.
    STEPS = _STEPS
    #: The latch's ring and its mounts, local.
    R1, R2, R3, C, RR = _R1, _R2, _R3, _C, _RR
    #: The latch's ``set`` and ``reset`` buttons and its lamp, cell 0's.
    SET, RESET, LAMP = _SET, _RESET, _LAMP
    #: The latch's center, kept clear.
    CENTER = _CENTER
    #: Game ticks every press is followed by before the next is made.
    SETTLE = _SETTLE

    __slots__ = ("_count", "_casing", "_cell", "_memo")

    def __init__(self, count, casing, *, cell="toggle"):
        set_ = object.__setattr__
        count = _counted(count)
        cell = _kind(cell)
        if cell == "toggle":
            casing = _toggle_casing(casing, _RULE)
        else:
            casing = _latch_casing(casing)
        set_(self, "_count", count)
        set_(self, "_casing", casing)
        set_(self, "_cell", cell)
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a MemoryArray is immutable")

    def __delattr__(self, name):
        raise AttributeError("a MemoryArray is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "MemoryArray":
        return self

    def __deepcopy__(self, memo) -> "MemoryArray":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing, self._cell)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many cells."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def cell(self) -> str:
        """The kind of every cell, ``"toggle"`` or ``"latch"``."""
        return self._cell

    @property
    def step(self) -> tuple:
        """The step from one cell to the next, local."""
        return _STEPS[self._cell]

    def _shift(self, k: int) -> int:
        return self.step[0] * k

    @property
    def lamps(self) -> tuple:
        """Each cell's lamp, in cell order."""
        lamp = TFlipFlop.LAMP if self._cell == "toggle" else _LAMP
        return tuple(_moved(lamp, self._shift(k))
                     for k in range(self._count))

    @property
    def buttons(self) -> tuple:
        """Each cell's buttons as ``(port name, cell)``, in cell order: a
        toggle cell's ``toggle_<i>``, a latch cell's ``set_<i>`` then
        ``reset_<i>``."""
        found = []
        for k in range(self._count):
            if self._cell == "toggle":
                found.append((f"toggle_{k}",
                              _moved(TFlipFlop.BUTTON, self._shift(k))))
            else:
                found += [(f"set_{k}", _moved(_SET, self._shift(k))),
                          (f"reset_{k}", _moved(_RESET, self._shift(k)))]
        return tuple(found)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())), self._cell)

    def __eq__(self, other) -> bool:
        if not isinstance(other, MemoryArray):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((MemoryArray, self._key()))

    def __repr__(self) -> str:
        return (f"<MemoryArray count={self._count} casing={self._casing} "
                f"cell={self._cell}>")

    def describe(self) -> str:
        """How the array is worked and what it does not do, in words, one
        sentence a line: the lines a session's ``use()`` says."""
        n, kind = self._count, self._cell
        if n == 1:
            row = f"A memory array of 1 {kind} cell"
            each = "its"
        else:
            row = f"A memory array of {n} {kind} cells"
            each = "a cell's"
        held = ("What it holds is play, kept in the world like a lever's "
                "position: it is laid with every lamp dark, and a row found "
                "holding lamps lit reads as its rule.")
        if self._cell == "toggle":
            return "\n".join((
                f"{row}: press {each} button and its lamp comes on, press "
                f"it again and it goes off" + _apart(n) + ".",
                f"A second press within the button's {_HELD} game ticks "
                f"does nothing, and anything else that powers a button's "
                f"block flips that cell too.",
                held))
        return "\n".join((
            f"{row}: press {each} set button and its lamp comes on and "
            f"stays on, press its reset button and it goes off; set on a lit "
            f"cell and reset on a dark one change nothing" + _apart(n) + ".",
            "Set and reset pressed in the same tick do not end clear: they "
            "leave a pulse going round the ring for good, on 4 ticks and "
            "off 4, with the lamp lit. One more press of reset clears it. "
            "Six ticks apart the later press wins; closer than that is not "
            "promised.",
            held))

    # -- its circuits --------------------------------------------------------

    def _toggle(self, name: str, twin: bool) -> Circuit:
        n = self._count
        row = toggle_row(n, self._casing, rule=_RULE)
        parts = list(row.parts)
        if twin:
            glass = Part.block(TFlipFlop.MOUNT, BlockState(_GLASS_BLOCK),
                               casing=_ROLE)
            parts = [glass if part.at == TFlipFlop.MOUNT else part
                     for part in parts]
        ports = [Port(f"toggle_{k}", row.buttons[k], "north", HAND,
                      stand=row.stands[k]) for k in range(n)]
        nets = [Net(f"toggle_{k}", (row.buttons[k],), (row.lamps[k],))
                for k in range(n)]
        return Circuit(parts, name=name, ports=ports, nets=nets,
                       tiles=None if twin else row.tiles)

    def _latch(self, name: str, twin: bool) -> Circuit:
        n = self._count
        parts, ports, nets, volume = [], [], [], {}
        for k in range(n):
            across = self._shift(k)
            toward = "west" if twin and k == 0 else "east"
            parts += _latch_unit(across, self._casing, toward)
            volume[_moved(_CENTER, across)] = _CLEAR
            set_, reset = _moved(_SET, across), _moved(_RESET, across)
            ports += [Port(f"set_{k}", set_, "south", HAND,
                           stand=_moved(_SET_STAND, across)),
                      Port(f"reset_{k}", reset, "south", HAND,
                           stand=_moved(_RESET_STAND, across))]
            nets += [Net(f"set_{k}", (set_,), (_moved(_LAMP, across),)),
                     Net(f"reset_{k}", (reset,), (_moved(_RR, across),))]
        tiles = (None if twin
                 else Tiles(n, _STEPS["latch"], _latch_unit_cells()))
        return Circuit(parts, name=name, ports=ports, nets=nets,
                       volume=volume, tiles=tiles)

    def _name(self) -> str:
        n = self._count
        return (f"memory array, {n} {self._cell} "
                f"{'cell' if n == 1 else 'cells'}")

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The array, unplaced, named ``"memory array, <n> <kind>
        cells"``, its tiles declared: what a session places and what the
        game runs (:meth:`cases`)."""
        made = self._toggle if self._cell == "toggle" else self._latch
        return self._memoized("circuit",
                              lambda: made(self._name(), False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, its name the array's and
        ``", reset repeater turned round"`` for a latch, ``", mount of
        glass"`` for a toggle: the same row with cell 0's ``Rr`` turned
        round -- reading the comparator's side, pointing away from it -- or
        cell 0's mount of glass. It differs from :meth:`circuit` in that
        one cell, and declares no tiles."""
        if self._cell == "toggle":
            return self._memoized("twin", lambda: self._toggle(
                self._name() + ", mount of glass", True))
        return self._memoized("twin", lambda: self._latch(
            self._name() + ", reset repeater turned round", True))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(work,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame. Every
        press is followed by 25 ticks or more before the next, past the
        button's 20, so ``set`` and ``reset`` are never within 25 ticks of
        each other:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``;
        2. for each cell in order, the cell turned on -- its toggle button
           pressed, or for a latch first its ``reset`` pressed on the dark
           cell, which changes nothing (a snapshot before, ``Unchanged``
           25 ticks after, named ``reset_on_clear_<i>``), then its ``set``
           -- then every lamp read: the cell's and those before it lit,
           those after it dark; for a latch, ``set`` pressed again on the
           lit cell, which changes nothing (``set_on_set_<i>``);
        3. for each cell in order, the cell turned off -- its toggle
           button pressed again, or its ``reset`` -- and every lamp read:
           the cell's and those before it dark, those after it lit;
        4. ``Unchanged("rest", name="restored")``.

        Exact ticks are asked of cell 0 alone, counting from its press. A
        toggle as ``TFlipFlop``'s: on, the bulb ``lit=true, powered=true``
        in the tick of the press, the lamp dark at 1 and lit at 2, and at
        25 the bulb ``lit=true, powered=false``; off, the bulb
        ``lit=false`` in the tick of the press, the lamp lit at 5 and dark
        at 6. A latch: on, the lamp dark at 1, lit at 2 and still lit at
        40; off, the lamp lit at 9 and dark at 10. Every other cell's
        lamps are read 25 ticks after its press. No step needs a player,
        the sky or a dimension."""
        return (_work(self._cell, self._count),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``, offered only at
        the counts the family runs (:attr:`UNITS`): ``memory_array_toggle_
        <n>`` at 2 and 3, ``memory_array_latch_<n>`` at 1, 2 and 3, each of
        which must pass in every frame, and with the latch of one
        ``memory_array_latch_1_twin``, its twin, which must fail. At any
        other count ``()``: a toggle row of one is ``TFlipFlop``'s layout,
        run by the family ``flipflops``, and a longer row is ``tiled``. No
        cross-run."""
        n, kind = self._count, self._cell
        if n not in _UNITS[kind]:
            return ()
        scenarios = self.scenarios()
        found = ((f"memory_array_{kind}_{n}", self.circuit(), scenarios,
                  "pass"),)
        if kind == "latch" and n == 1:
            found += ((f"memory_array_{kind}_{n}_twin", self.twin(),
                       scenarios, "fail"),)
        return found

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The array stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its local ``(0, 0, 0)`` at ``(x, y
        + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The array placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


_LIT, _DARK = {"lit": "true"}, {"lit": "false"}


def _apart(n: int) -> str:
    """What :meth:`MemoryArray.describe` says of a row of ``n`` cells after
    its first clause: that no cell changes another, where there are two."""
    return "" if n == 1 else ", and no cell changes another"


def _lamps_read(lamps, on) -> list:
    """An ``Expect`` of each lamp, lit where ``on(j)``."""
    return [Expect(lamp, _LIT if on(j) else _DARK)
            for j, lamp in enumerate(lamps)]


@lru_cache(maxsize=None)
def _work(kind: str, count: int) -> Scenario:
    """MemoryArray's one scenario (:meth:`MemoryArray.scenarios`), built
    once a kind and count."""
    step = _STEPS[kind][0]
    lamp = TFlipFlop.LAMP if kind == "toggle" else _LAMP
    lamps = [_moved(lamp, step * k) for k in range(count)]
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    if kind == "toggle":
        bulb = TFlipFlop.BULB
        buttons = [_moved(TFlipFlop.BUTTON, step * k) for k in range(count)]
        for i, button in enumerate(buttons):
            steps.append(Press(button))
            if i == 0:
                steps += [Expect(bulb, {"lit": "true", "powered": "true"}),
                          Wait(1), Expect(lamp, _DARK),
                          Wait(1), Expect(lamp, _LIT),
                          Wait(23),
                          Expect(bulb, {"lit": "true", "powered": "false"})]
            else:
                steps.append(Wait(_SETTLE))
            steps += _lamps_read(lamps, lambda j, i=i: j <= i)
        for i, button in enumerate(buttons):
            steps.append(Press(button))
            if i == 0:
                steps += [Expect(bulb, {"lit": "false"}),
                          Wait(5), Expect(lamp, _LIT),
                          Wait(1), Expect(lamp, _DARK),
                          Wait(19)]
            else:
                steps.append(Wait(_SETTLE))
            steps += _lamps_read(lamps, lambda j, i=i: j > i)
    else:
        for i in range(count):
            set_, reset = _moved(_SET, step * i), _moved(_RESET, step * i)
            steps += [Snapshot(f"clear_{i}"), Press(reset), Wait(_SETTLE),
                      Unchanged(f"clear_{i}", name=f"reset_on_clear_{i}"),
                      Press(set_)]
            if i == 0:
                steps += [Wait(1), Expect(lamp, _DARK),
                          Wait(1), Expect(lamp, _LIT),
                          Wait(38), Expect(lamp, _LIT)]
            else:
                steps.append(Wait(_SETTLE))
            steps += _lamps_read(lamps, lambda j, i=i: j <= i)
            steps += [Snapshot(f"set_{i}"), Press(set_), Wait(_SETTLE),
                      Unchanged(f"set_{i}", name=f"set_on_set_{i}")]
        for i in range(count):
            steps.append(Press(_moved(_RESET, step * i)))
            if i == 0:
                steps += [Wait(9), Expect(lamp, _LIT),
                          Wait(1), Expect(lamp, _DARK),
                          Wait(15)]
            else:
                steps.append(Wait(_SETTLE))
            steps += _lamps_read(lamps, lambda j, i=i: j > i)
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("work", tuple(steps))


def _rebuilt(count, casing, cell) -> MemoryArray:
    """An array rebuilt through its constructor, which is how one
    unpickles."""
    return MemoryArray(count, casing, cell=cell)
