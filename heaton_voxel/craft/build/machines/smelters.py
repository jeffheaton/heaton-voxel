"""Smelters: the machines that feed furnaces and collect what they make.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. One rule so far,
:class:`SmelterArray`, the catalog's "auto-smelters": a row of furnaces,
each fed at its own two hoppers, emptied into one line of hoppers that
carries what they make to a chest -- the first rule built as a tiling, 1
to 25 units of one unit, whose proof at a count the game did not run is
``tiled`` (``proof.proof_of``).

**Where the design came from.** A hopper on each face of a furnace -- over
it pushing down into what it smelts, beside it pushing in its fuel, under
it pulling what came out -- is the standard furnace arrangement any player
would name (the game's own ``AbstractFurnaceBlockEntity`` and
``HopperBlockEntity``; Minecraft Wiki, "Smelting"). Nothing was downloaded
or copied: the layout was rebuilt from the game's rules (javap 26.3) and
run by the harness in a development run of 2026-12-01 (the design's
``proto/smelter.py``). Ours: the shared collecting line under the row, the
chest at its end, the casing under each fuel hopper, and the tiling.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ..._plan_entry import refuse_many
from ...geometry import Frame, heading_of
from ...iteminfo import check_item
from ...style import FROM_PALETTE
from . import stock
from .casing import _pair, keep
from .circuit import HAND, Circuit, Port, Tiles
from .parts import Part
from .scenario import Holds, Put, Scenario, Snapshot, Unchanged, Wait, Wake

__all__ = ["SmelterArray"]

#: The circuit's name, and its twin's.
_NAME = "smelter array"
_TWIN_NAME = "smelter array, the ore hopper turned away"

#: The rule's name, as its refusals say it.
_RULE = "SmelterArray"

#: The casing role of every casing cell (``casing.ROLES``).
_ROLE = "course"

#: The kind of the ports items are put in by.
_ITEM_IN = "item_in"

#: The volume kind of every cell the array keeps clear.
_ACCESS = "access"

#: Game ticks from the puts to the first ingot in the chest, by the
#: arithmetic of :class:`SmelterArray`'s docstring: the ore hopper's push
#: at 1, the furnace's first cooking tick at 2, its 200th at 201, the
#: collecting hopper's pull at 202 and its push 8 later.
_FIRST = 210

#: Game ticks a furnace takes to smelt one item: every smelting recipe's
#: ``cookingtime`` (the jar's ``data/minecraft/recipe/``).
_COOK = 200

#: How many of its ore each unit is fed in the scenario.
_EACH = 3

#: Game ticks a hopper waits after it moves an item:
#: ``HopperBlockEntity.MOVE_ITEM_SPEED`` (javap 26.3).
_PERIOD = 8

#: The most furnaces a row is laid with: as many items as the last
#: collecting hopper passes, one every ``_PERIOD`` ticks, in the ``_COOK``
#: a furnace takes to smelt one -- every ingot crosses it.
_MOST = _COOK // _PERIOD

#: What the scenario waits once every ingot is in: one coal burns 1,600
#: ticks from the tick its furnace lights, and every furnace has gone out
#: well before this has passed.
_BURN_OUT = 1700


class SmelterArray:
    """A row of furnaces, each fed at its own two hoppers, whose output one
    line of hoppers carries to a chest at the row's end: the catalog's
    "auto-smelters", built as a tiling of one unit, at any count from 1 to
    :attr:`MOST`, 25 (:attr:`UNITS` are the counts the catalog samples and
    the game ran).

    ``count`` is how many furnaces, a whole number from 1 to 25;
    ``casing`` the one block under each fuel hopper, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives; ``ore`` what the
    owner is told to feed it, one of the raw ores of ``stock.SMELTS`` --
    raw iron (``stock.SMELTABLE``, the default), raw gold or raw copper.
    ``ore`` is the value's and its :meth:`describe`'s, never the layout's:
    the array is the same blocks whatever it is fed. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused: an array in
    another casing than the one the game ran is ``static``, and one picked
    cell by cell would be another layout at every site. Every casing cell
    plays the role ``course`` (:mod:`.casing`).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell. It stands on the
    ground as it is: nothing is written at ``up=-1``, and the chest stands
    at feet level. Unit ``k`` stands at across ``k``, ``n`` is the count:

    ====================  ================================================
    cells                 part
    ====================  ================================================
    ``(k, 0, 0)``         a hopper into east, empty: the collecting line,
                          pulling from the furnace over it
    ``(k, 1, 0)``         a furnace, its front south, unlit and empty
    ``(k, 2, 0)``         a hopper into down, empty: the ore
    ``(k, 1, -1)``        a hopper into south, empty: the fuel, into the
                          furnace's back
    ``(k, 0, -1)``        casing under the fuel hopper (``course``)
    ``(n, 0, 0)``         the tail: a chest, its front south, empty
    ====================  ================================================

    ``5 n + 1`` blocks, nothing held in any block entity: every hopper is
    written at ``TransferCooldown`` 0, as :meth:`.parts.Part.hopper`
    writes one. Its volume keeps for ``access`` ``(k, 3, 0)`` and ``(k,
    2, -1)``, over the two hoppers a unit is fed at, ``(k, 0, 1)`` and
    ``(k, 1, 1)``, before its furnace and its collecting hopper, and ``(n,
    1, 0)`` and ``(n, 0, 1)``, over the chest -- a chest opens only under
    no conductor -- and before it. Its ports: ``ore[k]`` and ``fuel[k]``
    (``item_in``, met from above), the tops of each unit's two hoppers;
    and ``out``, a hand port at the chest's front, its stand ``(n, -1,
    1)``. **No net**: the static model's item routes stop at a container
    whose slots go by face (``redstone.item_routes``), so nothing of the
    path from a hopper to the chest is judged and none is declared; the
    rest of every hopper and furnace is. It holds no dust and no piston,
    so nothing in it is positional: one copy an execution, and a verdict
    covers every site. It declares its tiles (:class:`~.circuit.Tiles`):
    step ``(1, 0, 0)``, the unit copy 0's parts and volume, and the tail
    the chest and the two cells it keeps clear; the head holds nothing.

    **Where it came from.** A hopper on each face of a furnace -- over it,
    beside it, under it -- is the standard arrangement (the game's own
    ``AbstractFurnaceBlockEntity`` and ``HopperBlockEntity``; Minecraft
    Wiki, "Smelting"), rebuilt from the game's rules and nothing copied.
    Ours are four things: the collecting line the hoppers under the
    furnaces make, handing every ingot east to one chest; the chest at its
    end; the casing under each fuel hopper; and the tiling. Whether a
    re-derived standard arrangement meets the program's rule against
    copied grids is the owner's to say.

    **The furnace's faces.** ``AbstractFurnaceBlockEntity`` gives each face
    its own slots (javap 26.3): up ``{0}``, what it smelts; the sides
    ``{1}``, its fuel; down ``{2, 1}``, taking through the bottom only what
    came out. So the ore hopper reaches slot 0 alone, the fuel hopper slot
    1 alone and the collecting hopper slot 2, and the order the game ticks
    their block entities in moves the tick an item moves on, never where it
    goes or how many are made (``scenario.ticker_ordered``, which passes a
    furnace fed on its three faces). A collecting hopper pushed into by the
    one before it and drained only by its own push is no race either.

    **Timing**, by the bytecode (javap 26.3), in the order a placed
    structure ticks its block entities -- ``(y, x, z)``, so each unit's
    collecting hopper before its furnace and its furnace before its ore
    hopper: the puts land at tick 0; the ore hopper pushes at 1, after the
    furnace has ticked (the fuel hopper at 1 too, before or after it by
    frame, since the two stand at one height); the furnace lights and
    cooks its first tick at 2 and its 200th at 201 (every smelting
    recipe's ``cookingtime``, 200), and starts the next item at once; the
    collecting hopper under it, ticked first, pulls the ingot at 202 and
    pushes it on 8 later (``HopperBlockEntity.MOVE_ITEM_SPEED``). So the
    last unit's first ingot is in the chest at 210 in every frame and count
    of the rule (``first``), and each unit's third at 610, its own hop
    counted. Every other unit's ingots
    cross the hoppers after it, one more hop each: 7 ticks where the hopper
    downstream ticks first, since it has pushed its own and taken the next
    empty (``tryMoveInItem``: cooldown ``8 - 1``), and 8 where it ticks
    last, holding its own still and pushing one an act. Which comes first
    is the turned line's ``(y, x, z)`` order, so ``all``, the last ingot,
    is ``610 + 7 (n - 1)`` in four frames and ``610 + 8 (n - 1)`` in the
    other four (:meth:`measures`) -- up to 25 units, the most the rule
    lays: past that the last hopper, passing one item every 8 ticks, is
    what sets the time, and a tick model of the line (a model, not a run)
    puts ``all`` later than this from 26 units in the four frames of 8
    and from 28 in the four of 7. The game gave exactly these -- ``first``
    210, ``all`` 610, 617 or 618 and 624 or 626 by frame -- with raw iron
    in every unit, in all eight frames, in a development run of
    2026-12-01 (one trace in eight copies of each); gold and copper are
    the recipe files' until the catalog's first run.

    **What stops a furnace.** A furnace takes any item into what it smelts
    (``canPlaceItem`` takes any item into slot 0, into slot 1 only fuel, or
    an empty bucket while it holds none, and into slot 2 nothing), and an
    item it cannot smelt stays there and stops it for good, the ore hopper
    behind it backing up. The library
    holds no recipe table, so ``ore`` is held to the three of
    ``stock.SMELTS``, each read off the jar and run in the game, and
    anything else is refused naming them; and :meth:`describe` says so,
    since nothing stops the owner putting anything into the ore hopper.

    **What it is honest about.**

    * Each furnace is fed by hand at its own two hoppers: hoppers do not
      split a stream, and the usual splitter is a hopper cart on rails,
      which no part writes. There is no single intake.
    * One coal smelts eight items; a furnace left lit with nothing to smelt
      burns its fuel for nothing.
    * The chest is a single chest, 27 stacks; once it is full the line
      backs up, then each furnace's output slot, and the furnaces stop.
    * The line carries one item every 8 ticks, 25 in the 200 a furnace
      takes to smelt one, and every ingot crosses its last hopper, so the
      rule lays 25 furnaces at most: a longer row would make more than its
      line carries, its furnaces waiting on it, and its timing would no
      longer be the arithmetic above.
    * The static checks do not judge the route from a furnace to the chest
      (above), and the result says so.

    **The twin** (:meth:`twin`) is the same parts with unit 0's ore hopper
    pushing west, into nothing: its ore never reaches its furnace, and the
    chest stays empty. Every cell of it stands at rest and wakes with no
    change, so no static check can refuse it; the game fails it. It
    declares no tiles: a twin is a rule's fault, not a tiling of another
    unit.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a count that is no whole
    number from 1 to 25 (a bool, a float or text a ``TypeError``, 0 or
    less, or more than 25, an ``NBTError``); an ``ore`` that is no id (a
    ``TypeError``), one :func:`~heaton_voxel.craft.iteminfo.check_item`
    refuses, and one
    outside ``stock.SMELTS`` (an ``NBTError`` naming the three). For
    ``casing``: ``FROM_PALETTE``, ``None``, a Mix, a Material or anything
    that is no block (a ``TypeError``); text that does not parse (the
    parser's ``ValueError``); a block, property or value the game does not
    have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``course``
    (:func:`.casing.unfit`) or that is no plain block. Stone, smooth stone,
    stone bricks, planks and glass carry it.

    Immutable and hashable: equal to another when their counts, casings and
    ores are. A copy is the value itself, and a pickle rebuilds it through
    its constructor.
    """

    #: The counts the catalog samples, and the game ran.
    UNITS = (1, 2, 3)
    #: The step from one unit to the next, local (across, up, out).
    STEP = (1, 0, 0)
    #: Game ticks a hopper waits after it moves an item:
    #: ``HopperBlockEntity.MOVE_ITEM_SPEED`` (javap 26.3).
    PERIOD = _PERIOD
    #: The most furnaces a row is laid with, ``COOK // PERIOD``: the items
    #: its line carries in the time a furnace smelts one.
    MOST = _MOST
    #: Game ticks a furnace takes to smelt one item.
    COOK = _COOK
    #: How many of its ore the scenario feeds each unit.
    EACH = _EACH

    __slots__ = ("_count", "_casing", "_ore", "_memo")

    def __init__(self, count, *, casing, ore=stock.SMELTABLE):
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_ore", _smelted_ore(ore))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a SmelterArray is immutable")

    def __delattr__(self, name):
        raise AttributeError("a SmelterArray is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "SmelterArray":
        return self

    def __deepcopy__(self, memo) -> "SmelterArray":
        return self

    def __reduce__(self):
        return _rebuilt_smelter_array, (self._count, self._casing, self._ore)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many furnaces: the number of units."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def ore(self) -> str:
        """What the owner is told to feed it, a raw ore of
        ``stock.SMELTS``, whole id."""
        return self._ore

    @property
    def ingot(self) -> str:
        """What :attr:`ore` smelts into, whole id."""
        return dict(stock.SMELTS)[self._ore]

    @property
    def furnaces(self) -> tuple:
        """Each unit's furnace, in unit order."""
        return tuple((k, 1, 0) for k in range(self._count))

    @property
    def ore_hoppers(self) -> tuple:
        """Each unit's ore hopper, over its furnace, in unit order."""
        return tuple((k, 2, 0) for k in range(self._count))

    @property
    def fuel_hoppers(self) -> tuple:
        """Each unit's fuel hopper, behind its furnace, in unit order."""
        return tuple((k, 1, -1) for k in range(self._count))

    @property
    def line(self) -> tuple:
        """The collecting hoppers, one under each furnace, in unit order:
        the way every ingot goes to the chest."""
        return tuple((k, 0, 0) for k in range(self._count))

    @property
    def chest(self) -> tuple:
        """The chest at the line's end: the tail."""
        return (self._count, 0, 0)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())), self._ore)

    def __eq__(self, other) -> bool:
        if not isinstance(other, SmelterArray):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((SmelterArray, self._key()))

    def __repr__(self) -> str:
        return (f"<SmelterArray count={self._count} casing={self._casing} "
                f"ore={self._ore}>")

    def describe(self, frame=None) -> str:
        """What the array is and how it is worked, in words: how many
        furnaces, how each is fed and fueled and where what they make comes
        out, what stops a furnace, and what it does not do. ``frame`` is
        the :class:`~heaton_voxel.craft.geometry.Frame` it is placed by:
        given, the words name the compass side of the row the chest stands
        at; None, they name it by the way the line runs, with no compass
        word, since that depends on the frame."""
        n = self._count
        if frame is None:
            end = "the end of the row the line runs to"
        else:
            end = f"the {_chest_side(frame)} end of the row"
        ore = _bare(self._ore)
        ingot = _bare(self.ingot)
        fuel = _bare(stock.FUEL)
        if n == 1:
            row = "1 furnace, fed by hand at its two hoppers"
            under, tops = "the furnace", "hopper"
        else:
            row = (f"{n} furnaces in a row, each fed by hand at its own "
                   f"two hoppers")
            under, tops = "the furnaces", "hoppers"
        raws = [_bare(raw) for raw, _ in stock.SMELTS]
        others = f"{', '.join(raws[:-1])} or {raws[-1]}"
        return (
            f"{_NAME}: {row} -- {ore} into the hopper on top of the furnace, "
            f"{fuel} into the hopper behind it, one {fuel} for every eight "
            f"items -- and every {ingot} carried by the line of hoppers "
            f"under {under} to the chest at {end}, "
            f"where it is taken by hand. Only {others} goes into the top "
            f"{tops}: a furnace takes any item into what it smelts, and "
            f"one it cannot smelt stays there and stops that furnace for "
            f"good, until it is taken out by hand. There is no single "
            f"intake, since hoppers do not split a stream; a furnace left "
            f"lit with nothing to smelt burns its fuel for nothing; and once "
            f"the chest is full the line backs up and the furnaces stop.")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, first_ore_into: str, tiled: bool) -> Circuit:
        """The row of :class:`SmelterArray`'s docstring, unit 0's ore
        hopper sending its items ``first_ore_into``; its tiles declared
        where ``tiled``."""
        n, casing = self._count, self._casing
        parts, ports, volume = [], [], {}
        for k in range(n):
            parts += [
                Part.hopper((k, 0, 0), into="east"),
                Part.furnace((k, 1, 0), front="south"),
                Part.hopper((k, 2, 0),
                            into=first_ore_into if k == 0 else "down"),
                Part.hopper((k, 1, -1), into="south"),
                Part.block((k, 0, -1), casing, casing=_ROLE),
            ]
            ports += [Port(f"ore[{k}]", (k, 2, 0), "up", _ITEM_IN),
                      Port(f"fuel[{k}]", (k, 1, -1), "up", _ITEM_IN)]
            for cell in _unit_volume(k):
                volume[cell] = _ACCESS
        parts.append(Part.chest(self.chest, front="south"))
        ports.append(Port("out", self.chest, "south", HAND,
                          stand=(n, -1, 1)))
        for cell in _tail_volume(n):
            volume[cell] = _ACCESS
        tiles = None
        if tiled:
            tiles = Tiles(n, self.STEP, unit=_unit_cells(),
                          tail=(self.chest,) + _tail_volume(n))
        return Circuit(parts, name=name, ports=ports, volume=volume,
                       tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The array, unplaced, named ``"smelter array"``, its tiles
        declared: what a session places and what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_NAME, "down", True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"smelter array, the
        ore hopper turned away"``: the same parts with unit 0's ore hopper
        sending its items west, into nothing. It differs from
        :meth:`circuit` in that hopper's facing alone, and declares no
        tiles."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, "west", False))

    def measures(self, frame=None) -> dict:
        """What :meth:`scenarios` measures, by the arithmetic of the class
        docstring, ``{name: ticks after the puts}`` in tick order:
        ``first``, the first ingot in the chest, 210 at every count and in
        every frame; and ``all``, every ingot in, ``610 + h (n - 1)``,
        where the hop ``h`` is 7 where the turned line's next collecting
        hopper comes first in ``(y, x, z)`` order, the order a placed
        structure ticks its block entities in, and 8 where it comes last.
        ``frame`` is the :class:`~heaton_voxel.craft.geometry.Frame` it is
        placed by, or None for the unturned array (facing south, not
        mirrored), whose line runs east and so takes 8; only its facing and
        hand are read."""
        if frame is None:
            frame = Frame((0, 0, 0))
        n = self._count
        last = _FIRST + (_EACH - 1) * _COOK
        return {"first": _FIRST,
                "all": last + _hop(frame) * (n - 1)}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(smelt,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``:
           the array is written at rest;
        2. for each unit ``k``, one ``stock.FUEL`` put into its fuel hopper
           and three of the ``k mod 3``-th ore of ``stock.SMELTS`` into its
           ore hopper -- so three units hold all three recipes to the game,
           whatever ``ore`` the value names;
        3. the chest holds one item within ``260 + 8 n`` ticks of the puts
           (``first``), and all ``3 n`` within ``680 + 8 n`` (``all``);
        4. 1,700 ticks more, which every coal burns out in; then the chest
           holds three of each unit's ingot and nothing else, every hopper
           and furnace nothing; and every state of the box stands as it
           did at rest (``Unchanged("rest", name="restored")``), every
           furnace unlit again.

        No step needs a player, the sky or a dimension."""
        return (_smelt(self._count),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``smelter_array_<n>``, the array of ``n`` units, which must pass in
        every frame; and, for one unit only, ``smelter_array_1_twin``, its
        twin, which must fail -- the twin is unit 0's, and one unit of it
        says what it says. No cross-run: no casing class opens for the
        array."""
        n = self._count
        scenarios = self.scenarios()
        found = ((f"smelter_array_{n}", self.circuit(), scenarios, "pass"),)
        if n == 1:
            found += ((f"smelter_array_{n}_twin", self.twin(), scenarios,
                       "fail"),)
        return found

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The array stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, unit 0's collecting hopper at
        ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The array placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _unit_volume(k: int) -> tuple:
    """The cells unit ``k`` keeps clear for ``access``."""
    return ((k, 3, 0), (k, 2, -1), (k, 0, 1), (k, 1, 1))


def _tail_volume(n: int) -> tuple:
    """The cells the chest of an array of ``n`` keeps clear for
    ``access``: over it and before it."""
    return ((n, 1, 0), (n, 0, 1))


def _unit_cells() -> tuple:
    """Copy 0's cells, its parts' and its volume's."""
    return ((0, 0, 0), (0, 1, 0), (0, 2, 0), (0, 1, -1),
            (0, 0, -1)) + _unit_volume(0)


def _hop(frame) -> int:
    """Game ticks an ingot takes past each unit downstream of its own, the
    array placed by ``frame``: 7 where the next collecting hopper ticks
    before the one feeding it, 8 where after. Where the tick order puts
    them is their world cells' ``(y, x, z)`` order; the origin moves both
    alike, so only the frame's facing and hand decide it."""
    turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
    here = turned.cell(0, 0, 0)
    there = turned.cell(*SmelterArray.STEP)
    order = (lambda cell: (cell[1], cell[0], cell[2]))
    return 7 if order(there) < order(here) else 8


def _chest_side(frame) -> str:
    """The compass word for the way the row runs from unit 0 to its chest,
    the array placed by ``frame``: only its facing and hand are read."""
    turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
    dx, _, dz = turned.cell(*SmelterArray.STEP)
    return heading_of(dx, dz)


def _bare(item: str) -> str:
    """An id as the words say it: its name less the namespace, each
    underscore a space."""
    return item.split(":", 1)[-1].replace("_", " ")


def _counted(count) -> int:
    """``count`` as a :class:`SmelterArray` keeps it, or the refusal saying
    why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of furnaces, 1 or "
                        f"more, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} lays 1 furnace or more, not {count}")
    if count > _MOST:
        raise NBTError(
            f"{_RULE} lays {_MOST} furnaces at most, not {count}: its line of "
            f"hoppers passes one item every {_PERIOD} ticks, {_MOST} in the "
            f"{_COOK} a furnace takes to smelt one, and every ingot crosses "
            f"its last hopper, so a longer row makes more than the line "
            f"carries; lay two rows")
    return count


def _smelted_ore(ore) -> str:
    """``ore`` as a :class:`SmelterArray` keeps it, a whole id among the
    ores of ``stock.SMELTS``, or the refusal saying why not."""
    if not isinstance(ore, str):
        raise TypeError(f"{_RULE}'s ore is an item id, one of "
                        f"{_named_ores()}, not {ore!r}")
    whole = check_item(ore)
    if whole not in dict(stock.SMELTS):
        raise NBTError(f"{_RULE} smelts {_named_ores()}, not {whole}: a "
                       f"furnace takes any item into what it smelts, and one "
                       f"it cannot smelt stays there and stops it, so only "
                       f"the ores whose recipes were read off the game and "
                       f"run are fed to it")
    return whole


def _named_ores() -> str:
    """The ores of ``stock.SMELTS``, said as a list."""
    ores = [raw for raw, _ in stock.SMELTS]
    return ", ".join(ores[:-1]) + " or " + ores[-1]


def _kept_casing(casing) -> BlockState:
    """``casing`` as the array keeps it: refused as a Mix or a Material,
    then held to the role ``course`` (:func:`.casing.keep`)."""
    if casing is not FROM_PALETTE and casing is not None:
        refuse_many(casing)
        if not (isinstance(casing, (str, BlockState)) or _pair(casing)):
            raise TypeError(f"{_RULE}'s casing is a block -- an id, a "
                            f"BlockState or (name, properties) -- not "
                            f"{casing!r}")
    return keep(casing, _ROLE, rule=_RULE,
                stands="its fuel hoppers stand on")


@lru_cache(maxsize=None)
def _smelt(n: int) -> Scenario:
    """SmelterArray's one scenario (:meth:`SmelterArray.scenarios`), built
    once a count."""
    chest = (n, 0, 0)
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    made: dict = {}
    for k in range(n):
        ore, ingot = stock.SMELTS[k % len(stock.SMELTS)]
        steps += [Put((k, 1, -1), stock.FUEL, 1),
                  Put((k, 2, 0), ore, _EACH)]
        made[ingot] = made.get(ingot, 0) + _EACH
    steps += [
        Holds(chest, None, 1, within=260 + 8 * n, name="first"),
        Holds(chest, None, _EACH * n, within=680 + 8 * n, name="all"),
        Wait(_BURN_OUT),
    ]
    steps += [Holds(chest, ingot, made[ingot])
              for _, ingot in stock.SMELTS if ingot in made]
    steps.append(Holds(chest, None, _EACH * n))
    for k in range(n):
        steps += [Holds((k, 1, 0), None, 0), Holds((k, 2, 0), None, 0),
                  Holds((k, 1, -1), None, 0), Holds((k, 0, 0), None, 0)]
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("smelt", tuple(steps))


def _rebuilt_smelter_array(count, casing, ore) -> SmelterArray:
    """A smelter array rebuilt through its constructor, which is how one
    unpickles."""
    return SmelterArray(count, casing=casing, ore=ore)
