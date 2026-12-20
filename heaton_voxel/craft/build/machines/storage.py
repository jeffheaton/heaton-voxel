"""Storage: a hall of chests that a cart unloads into, sorted by kind.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule StorageHall``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`StorageHall`, of the family ``stores``, which answers the
catalog's request "storage hall, unloading station" for its hall, beside
:class:`~.unload.UnloadStation` for its station.

**Where the design came from.** Two layouts that each ran, joined: the
unloading stop of :class:`~.unload.UnloadStation` -- a chest cart resting
on a rail over a hopper, an edge detector of three comparators, four
repeaters and one wall torch powering the stop for ten ticks when the
hopper empties -- and :class:`~.itemways.ItemSorter`'s slices, the stop's
hopper being the sorter's lead. Laid out by the later track's group 11
design (``later/group11/DESIGN.md`` 4.2) from the game's own
``HopperBlockEntity``, ``ComparatorBlock``, ``RepeaterBlock``,
``RedstoneWallTorchBlock`` and ``OldMinecartBehavior`` (javap 26.4). No
grid was copied. The family was run as one machine on 2026-12-20
(``fixtures/machines/stores.json``): halls of one, two and three bays
passing in all 2,720 copies of each of their eight turns and the twin
failing in every copy, and every measure here is that run's.

**Why the track rides a deck.** A hopper passes items down or sideways,
never up, and the sorter's stream runs at ``up=3``, so the stop's hopper,
which the cart is emptied into, is the sorter's lead and the cart's rail
lies on it at ``up=4``: the whole track rides a deck of casing four over
the hall's floor, and the detector, which must reach the stop's end block
from the hopper's level, stands on a deck west of the lead. A signal read
off a hopper climbs to a rail only on a torch, so the detector keeps its
one wall torch, under the far end block.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...contents import Occupant, Stack
from ...errors import Refused
from ...geometry import Frame
from . import stock
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .itemways import _SLICE_CELLS, ItemSorter, _sorted_items
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Holds,
    Present,
    Press,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Wake,
)
from .unload import _LATE_DELAY, UnloadStation, _trench

__all__ = ["StorageHall"]

#: The rule's name, as its refusals say it.
_RULE = "StorageHall"

#: The circuit's name, and its twin's.
_NAME = "storage hall"
_TWIN_NAME = "storage hall, lock never lifts"

#: The casing role of every casing cell (``casing.ROLES``): the sorter's
#: and the station's alike.
_ROLE = "line"

#: The hall's own rows for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and each button powers its stop through the end "
    "block it hangs on, which must also be a redstone conductor behind the "
    "cart for the game to push the cart away from it; the detector's "
    "comparators power the casing its repeaters and its torch read, and "
    "each slice's lock is power passed through it")
_NO_TORCH = (
    "a wall torch does not hang on it: each slice's torch hangs on the "
    "north side of a casing block and the detector's on the east side of "
    "one, which must be sturdy there")

#: The blocks the mechanism lays, never the caller's.
_BUTTON = "minecraft:stone_button"
_REDSTONE = "minecraft:redstone_block"

#: The cart's kind and its entity type, as the contents value names it.
_CART_KIND = "chest"
_CART = Occupant.minecart(_CART_KIND).kind

#: The load the cart is written holding at every number of bays, in slot
#: order: the sorter's three sample kinds at 16, 8 and 3 and three of
#: ``stock.STRAY``, 30 items. One load at every count keeps the tiling's
#: head, where the cart stands, one text at every count.
_LOAD = (Stack(stock.SORTED_FIRST, 16), Stack(stock.SORTED_SECOND, 8),
         Stack(stock.SORTED_THIRD, 3), Stack(stock.STRAY, 3))

#: The track, local (across, up, out) designed facing south: seven rails
#: along ``across=-1`` at ``up=4``, the far stop on the lead at out 0 and
#: the home stop at out -6, a booster at out -3 on a block of redstone.
_TRACK_ACROSS = -1
_TRACK_UP = 4
_RAILS = 7
_FAR = (-1, 4, 0)
_HOME = (-1, 4, -6)
_BOOSTER = (-1, 4, -3)
_HOME_END = (-1, 4, -7)
_FAR_END = (-1, 4, 1)
_HOME_BUTTON = (-1, 4, -8)
_FAR_BUTTON = (-1, 4, 2)
_HOME_STAND = (-1, -1, -9)
_FAR_STAND = (-1, -1, 4)

#: The station's detector turned into the hall: 4.1's cell ``(x, u, z)``
#: of a line of ``L`` rails is the hall's ``(z - 1, u + 4, x - L)``, which
#: swaps the two horizontal axes -- a mirror -- so a side east in the
#: station is south in the hall, and south east.
_SIDE = {"north": "west", "south": "east", "east": "south", "west": "north",
         "up": "up", "down": "down"}

#: The ticks a window waits past what the arithmetic of the two rules
#: gives: a wait, never a tick the rule pins.
_SLACK = 60


def _mapped(cell) -> tuple:
    """A cell of :class:`~.unload.UnloadStation`'s detector at a line of 0
    rails, in the hall: ``(x, u, z) -> (z - 1, u + 4, x)``."""
    x, u, z = cell
    return (z - 1, u + 4, x)


#: The detector's named cells in the hall (4.2's list), by the names of
#: :attr:`.unload.UnloadStation.detector`, the station's chest left out:
#: in the hall the lead feeds the sorter's first stream hopper.
_DETECTOR = {name: _mapped(cell) for name, cell in _trench(0).items()
             if name != "chest"}

#: The detector's diodes, each with the deck block under it.
_DIODES = ("k1", "ra", "rc", "rd", "rb", "k2", "k3")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the hall keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    hall's own rows: it conducts, and a wall torch hangs on its north side
    (each slice's) and its east side (the detector's)."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its rails, its buttons, its detector and its "
                       "slices' dust, repeaters, torches and containers "
                       "stand on",
                probe=_HOME_END)
    written = _written(casing)
    found = facts(written.name, written.properties)
    if not found.conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if not (found.holds("north") and found.holds("east")):
        raise NBTError(f"{_RULE} refuses casing={written}: {_NO_TORCH}")
    return kept


def _kinds(kinds) -> tuple:
    """``kinds`` as the hall keeps them: the sorter's refusals, in the
    hall's name. A refusal whose words do not name the sorter -- an
    :class:`~heaton_voxel.craft.errors.IllegalItem`, which names the item
    -- goes through as it was raised, its ``suggestions``, ``kind`` and
    ``faults`` with it; one that names it is raised again in the hall's
    name, every attribute it carried kept, its ``faults`` renamed too."""
    try:
        return _sorted_items(kinds)
    except (TypeError, NBTError) as caught:
        if "ItemSorter" not in str(caught):
            raise
        renamed = type(caught)(str(caught).replace("ItemSorter", _RULE))
        renamed.__dict__.update(caught.__dict__)
        faults = getattr(caught, "faults", None)
        if isinstance(faults, list):
            renamed.faults = [str(fault).replace("ItemSorter", _RULE)
                              for fault in faults]
        raise renamed from None


def _bounds(n: int) -> tuple:
    """The local box a hall of ``n`` bays takes, with its volume and its
    entities: across -5 (the detector's turn) to ``n`` (the overflow
    chest), up -1 (each slice's repeater's footing) to 5 (the access over
    the rails), out -8 (the home button) to 4 (each slice's last dust)."""
    return ((-5, -1, -8), (n, 5, 4))


def _join(casing: BlockState) -> list:
    """The parts the hall adds to the sorter's, in the order they are made:
    the deck and the track with its cart, the end blocks and their
    buttons, and the detector on its deck (4.2's list)."""

    def block(cell):
        return Part.block(cell, casing, casing=_ROLE)

    parts = []
    for out in range(_HOME[2], _FAR[2]):
        under = (_TRACK_ACROSS, _TRACK_UP - 1, out)
        parts.append(Part.block(under, _REDSTONE) if out == _BOOSTER[2]
                     else block(under))
    for out in range(_HOME[2], _FAR[2] + 1):
        cell = (_TRACK_ACROSS, _TRACK_UP, out)
        if cell in (_HOME, _FAR):
            parts.append(Part.rail(cell, ("north", "south"), kind="powered"))
        elif cell == _BOOSTER:
            parts.append(Part.rail(cell, ("north", "south"), kind="powered",
                                   powered=True))
        else:
            parts.append(Part.rail(cell, ("north", "south")))
    parts += [block(_HOME_END), block(_FAR_END),
              Part.button(_HOME_BUTTON, on="south", block=_BUTTON),
              Part.button(_FAR_BUTTON, on="north", block=_BUTTON)]
    at = _DETECTOR
    parts += [
        Part.comparator(at["k1"], toward=_SIDE["north"]),
        block(at["fed"]),
        Part.repeater(at["ra"], toward=_SIDE["east"], delay=1),
        Part.repeater(at["rc"], toward=_SIDE["north"], delay=1),
        block(at["turn"]),
        Part.repeater(at["rd"], toward=_SIDE["east"], delay=1),
        block(at["corner"]),
        Part.repeater(at["rb"], toward=_SIDE["south"], delay=_LATE_DELAY),
        Part.comparator(at["k2"], toward=_SIDE["south"], mode="subtract"),
        Part.block(at["redstone"], _REDSTONE),
        Part.comparator(at["k3"], toward=_SIDE["west"], mode="subtract",
                        powered=True, output=15),
        block(at["x"]),
        Part.torch(at["torch"], on=_SIDE["north"], lit=False)]
    for name in _DIODES:
        a, u, o = at[name]
        parts.append(block((a, u - 1, o)))
    parts.append(Part.cart(_HOME, kind=_CART_KIND, items=list(_LOAD)))
    return parts


def _join_volume() -> dict:
    """What the hall keeps clear besides the sorter's: the cell over every
    rail as ``access``, and the cell over each of the detector's cells but
    the lead and the torch as ``clear``, as the station keeps the cells
    over its trench."""
    volume = {(_TRACK_ACROSS, _TRACK_UP + 1, out): "access"
              for out in range(_HOME[2], _FAR[2] + 1)}
    for name, (a, u, o) in _DETECTOR.items():
        if name not in ("hopper", "torch"):
            volume[(a, u + 1, o)] = "clear"
    return volume


def _frames(kinds: tuple) -> list:
    """An item frame a bay, hung on the plinth's north face, holding one of
    the bay's kind: the label :meth:`StorageHall.read` holds its filter
    to."""
    return [Part.frame((i, 0, -2), on="south", item=Stack(kind, 1))
            for i, kind in enumerate(kinds)]


class StorageHall:
    """An :class:`~.unload.UnloadStation`'s unloading stop joined to an
    :class:`~.itemways.ItemSorter`: a chest cart written at the home stop
    holding :attr:`LOAD` is sent by a press of the home button along a
    track on a deck four over the hall's floor to the far stop, whose rail
    lies on the sorter's lead; the lead empties the cart into the sorter's
    stream, an item every 8 ticks, each bay's kind is sorted into its
    chest and everything else into the overflow chest, and when the lead
    has passed the last the detector powers the stop for 10 ticks and the
    cart comes home empty. The hall of the catalog's "storage hall,
    unloading station".

    ``kinds`` is one or more item ids that stack to 64, one bay each, in
    stream order, :attr:`ItemSorter.SAMPLE <.itemways.ItemSorter.SAMPLE>`
    unless said (:attr:`KINDS` are the counts the game runs; any longer
    hall is ``tiled``). ``casing`` names the block every casing cell is,
    an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, ``minecraft:stone`` unless said, kept as its canonical
    state less what a block update derives: every casing cell plays the
    role ``line``, and it must conduct and hold a wall torch on its north
    and east sides. **The cart's load is no parameter**: it is always
    :attr:`LOAD`, 16, 8 and 3 of the sorter's three sample kinds and 3 of
    ``stock.STRAY``, whatever the bays: a load item with no bay goes to
    the overflow chest, and a bay whose kind is not in the load gains
    nothing. What the owner puts in the cart afterwards is play.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: ``ItemSorter(kinds,
    casing)``'s cells as they stand, its ``(0, 0, 0)`` the hall's, its
    lead hopper ``(-1, 3, 0)`` the stop's hopper, less its ``in`` port and
    the ``access`` cell over its lead, with:

    * the track: seven rails north from the lead along ``across=-1`` at
      ``up=4`` -- the far stop :attr:`FAR` ``(-1, 4, 0)`` on the lead, a
      booster ``(-1, 4, -3)`` on a block of redstone, the home stop
      :attr:`HOME` ``(-1, 4, -6)``, the stops unpowered powered rails and
      the rest plain -- on a deck of casing at ``up=3`` under each rail but
      the far stop's; end blocks of casing at ``(-1, 4, -7)`` and ``(-1,
      4, 1)``; and the cart, a chest minecart holding :attr:`LOAD`, on the
      home stop;
    * the detector of :class:`~.unload.UnloadStation` on a deck at
      ``up=2`` west of the lead, its cells by the map ``(x, u, z) -> (z -
      1, u + 4, x - L)``, which turns each of its sides through a mirror:
      K1 ``(-2, 3, 0)`` reading the lead and powering the casing at ``(-3,
      3, 0)``, Ra ``(-3, 3, 1)``, Rc ``(-4, 3, 0)``, casing at ``(-5, 3,
      0)``, Rd ``(-5, 3, 1)``, casing at ``(-5, 3, 2)``, Rb ``(-4, 3, 2)``
      (delay 4), K2 ``(-3, 3, 2)``, K3 ``(-2, 3, 2)`` stored at 15 with its
      block of redstone at ``(-2, 3, 3)``, X ``(-2, 3, 1)`` and U, the
      wall torch under the far end block, ``(-1, 3, 1)``, unlit; casing
      under each of the seven diodes at ``up=2``;
    * a stone button on each end block's outer face, ``(-1, 4, -8)`` and
      ``(-1, 4, 2)``, pressed from the hall's floor at :attr:`HOME_STAND`
      ``(-1, -1, -9)`` and :attr:`FAR_STAND` ``(-1, -1, 4)``;
    * an item frame a bay on the plinth's north face, ``(i, 0, -2)``,
      holding one of the bay's kind: the label :meth:`read` holds the
      filter to.

    Nothing powered stands beside the lead, a stream hopper or a filter at
    rest: U is dark; X, which K3 powers, is beside K1's side and Ra's side
    as a plain block, which neither reads; the end blocks are beside no
    hopper; and the sorter's comparator ``(0, 2, 1)`` has air at its west
    side. Built by one loop of parts, not ``Circuit.joined``: the sorter's
    circuit keeps ``(-1, 4, 0)`` for ``access`` and meets its lead by an
    ``item_in`` port from above, where the hall lays its rail, so the
    sorter's parts are taken from its own circuit and the rest added.

    **Ports**: ``send_away``, the home button, and ``send_home``, the far
    button, each met from its outer side. **Nets**: ``send_away`` and
    ``send_home``, each button to its stop, and ``cargo``, items, from the
    lead to every chest and the overflow chest -- the sorter's own
    ``items`` net, its source the hopper itself; the cart's hop into the
    lead is the track's and is not judged. **Strokes**: none. **Tiles**:
    the sorter's slice with its frame, step ``(1, 0, 0)``, the item class
    its kinds; the head the track with its cart and :attr:`LOAD`, the lead
    and the detector, the same at every count; the tail the overflow
    chest. **It keeps** the sorter's 41 and four named sticks a filter
    and one a gate, the detector's three outputs (0, 0, 15), and the
    cart's load.

    **The twin** (:meth:`twin`) is the sorter's: every repeater of the
    slices turned round, so no gate opens and a bay's kind piles up in its
    filter, which has room for 23 more than its 41 and so for every one
    the load sends it: nothing of that kind reaches the overflow chest.
    At rest all the same, so no static check refuses it; the game fails it
    at its first bay's chest. It declares no tiles, and :meth:`cases`
    runs it only at one kind the load holds.

    Refused as it is made, with nothing read: for ``kinds``, what
    :class:`~.itemways.ItemSorter` refuses, in the hall's name; and for
    ``casing``: ``FROM_PALETTE``, ``None``, a Mix, a Material or anything
    that is no block (a ``TypeError``); a block, property or value the
    game does not have; and, as an ``NBTError`` naming why, a casing that
    cannot play the role ``line``, is no plain block, carries no signal or
    holds no wall torch on its north and east sides.

    Immutable and hashable: equal to another when its kinds and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The counts of kinds the catalog samples, which the game runs, each
    #: the first that many of ItemSorter's sample kinds.
    KINDS = (1, 2, 3)
    #: The count the twin is built at.
    TWIN_COUNT = 1
    #: The step from one bay to the next.
    STEP = ItemSorter.STEP
    #: The load the cart is written holding, at every number of bays.
    LOAD = _LOAD
    #: The stops, the end blocks, the buttons and the floor blocks a
    #: player stands on to press them, local (across, up, out), designed
    #: facing south.
    HOME = _HOME
    FAR = _FAR
    HOME_END = _HOME_END
    FAR_END = _FAR_END
    HOME_BUTTON = _HOME_BUTTON
    FAR_BUTTON = _FAR_BUTTON
    HOME_STAND = _HOME_STAND
    FAR_STAND = _FAR_STAND
    #: The stop's hopper: the sorter's lead.
    LEAD = ItemSorter.LEAD
    #: The detector's named cells: :attr:`.unload.UnloadStation.detector`'s
    #: names, the station's chest left out and its hopper the lead.
    DETECTOR = dict(_DETECTOR)
    #: The button blocks and their hold.
    BUTTON = _BUTTON
    HOLD = UnloadStation.HOLD
    #: The ticks a window waits past the arithmetic it is built on.
    SLACK = _SLACK

    __slots__ = ("_kinds", "_casing", "_memo")

    def __init__(self, kinds=ItemSorter.SAMPLE, *, casing="minecraft:stone",
                 **given):
        if given:
            if "load" in given:
                raise TypeError(
                    f"{_RULE} takes no load=: its cart is always written "
                    f"holding StorageHall.LOAD, 16, 8 and 3 of the sorter's "
                    f"three kinds and 3 of {stock.STRAY}, at every number of "
                    f"bays, since a cart's contents are in the layout and a "
                    f"load that changed with the bays would make each count "
                    f"its own tiling. Put what you like in the cart once it "
                    f"stands")
            name = sorted(given)[0]
            raise TypeError(f"{_RULE}() got an unexpected keyword argument "
                            f"{name!r}")
        set_ = object.__setattr__
        set_(self, "_kinds", _kinds(kinds))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a StorageHall is immutable")

    def __delattr__(self, name):
        raise AttributeError("a StorageHall is immutable")

    def __copy__(self) -> "StorageHall":
        return self

    def __deepcopy__(self, memo) -> "StorageHall":
        return self

    def __reduce__(self):
        return _rebuilt, (self._kinds, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def kinds(self) -> tuple:
        """The kinds its bays sort, whole ids, in stream order."""
        return self._kinds

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def sorter(self) -> ItemSorter:
        """The sorter its bays are: ``ItemSorter(kinds, casing=casing)``."""
        return self._memoized("sorter", lambda: ItemSorter(
            self._kinds, casing=self._casing))

    @property
    def chests(self) -> tuple:
        """Each bay's chest, in bay order."""
        return self.sorter.chests

    @property
    def filters(self) -> tuple:
        """Each bay's filter hopper, in bay order."""
        return self.sorter.filters

    @property
    def gates(self) -> tuple:
        """Each bay's gate hopper, in bay order."""
        return self.sorter.gates

    @property
    def labels(self) -> tuple:
        """Each bay's item frame, ``(i, 0, -2)``, in bay order."""
        return tuple((i, 0, -2) for i in range(len(self._kinds)))

    @property
    def overflow(self) -> tuple:
        """The overflow chest, ``(n, 3, 0)``."""
        return self.sorter.overflow

    @property
    def torch(self) -> tuple:
        """U, the detector's wall torch under the far end block."""
        return _DETECTOR["torch"]

    @property
    def cart(self) -> str:
        """The cart's entity type, a chest minecart's, as
        :class:`~heaton_voxel.craft.contents.Occupant` names it."""
        return _CART

    @property
    def key(self) -> str:
        """The key the game's test server binds the cart to, by the cell it
        is written in and its type, in the unturned circuit's cells."""
        x, y, z = _HOME
        return f"placed:{x},{y},{z}:{_CART}"

    def delivered(self) -> tuple:
        """Where :attr:`LOAD` goes, ``((container, item, count), ...)``:
        each bay whose kind the load holds its chest, then each load item
        with no bay the overflow chest, in load order."""
        bays = {kind: chest for kind, chest in zip(self._kinds, self.chests)}
        found = [(bays[stack.item], stack.item, stack.count)
                 for stack in _LOAD if stack.item in bays]
        found += [(self.overflow, stack.item, stack.count)
                  for stack in _LOAD if stack.item not in bays]
        return tuple(found)

    def bound(self) -> int:
        """The ticks from the press until the cart is home again, as a wait,
        never a tick the rule pins: the station's arrival at 7 rails, 8
        ticks an item of the load, the overflow chest's 7 a bay of stream
        and 7 more, and :attr:`SLACK`."""
        arrived = UnloadStation.arithmetic()[1]["arrived"]
        items = sum(stack.count for stack in _LOAD)
        n = len(self._kinds)
        return (arrived + ItemSorter.PERIOD * items + 7 * (n + 1)
                + UnloadStation.arithmetic()[1]["home"]
                - UnloadStation.arithmetic()[1]["all_in_chest"] + _SLACK)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._kinds, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, StorageHall):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((StorageHall, self._key()))

    def __repr__(self) -> str:
        return f"<StorageHall kinds={self._kinds!r} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`StorageHall`'s docstring over the sorter's
        circuit, or its twin's where ``twin``, with its tiles where it is
        not."""
        sorter = self.sorter
        base = sorter.twin() if twin else sorter.circuit()
        n = len(self._kinds)
        parts = list(base.parts) + _join(self._casing) + _frames(self._kinds)
        volume = {cell: kind for cell, kind in base.volume.items()
                  if cell != (self.LEAD[0], self.LEAD[1] + 1, self.LEAD[2])}
        volume.update(_join_volume())
        tiles = None
        if not twin:
            tiles = Tiles(n, self.STEP, unit=_SLICE_CELLS + ((0, 0, -2),),
                          tail=(self.overflow, (n, 2, 0), (n, 4, 0)),
                          items=self._kinds)
        return Circuit(
            parts, name=name,
            ports=[Port("send_away", _HOME_BUTTON, "north", HAND,
                        stand=_HOME_STAND),
                   Port("send_home", _FAR_BUTTON, "south", HAND,
                        stand=_FAR_STAND)],
            nets=[Net("send_away", (_HOME_BUTTON,), (_HOME,)),
                  Net("send_home", (_FAR_BUTTON,), (_FAR,)),
                  Net("cargo", (self.LEAD,), self.chests + (self.overflow,),
                      kind="items")],
            volume=volume, tiles=tiles)

    def circuit(self) -> Circuit:
        """The hall, unplaced, named ``"storage hall"``, its tiles
        declared: what a session places and what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"storage hall, lock
        never lifts"``: the same parts with every repeater of the slices
        turned round, so that no gate ever unlocks. It differs from
        :meth:`circuit` in the slices' repeaters alone, and declares no
        tiles."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(store,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame.

        ``store``: ``Snapshot("rest")``, a ``Wake()``,
        ``Unchanged("rest", name="at_rest")``; the home button pressed;
        for each bay whose kind the load holds, its chest holding that
        kind's count, and for each load item with no bay, the overflow
        chest holding that item's count, the strays' last and named
        ``overflow`` (each a window of :meth:`bound` from the press); a
        ``Still`` over the cart (``home``); the cart resting at home
        (``home_again``); the cart holding none of each item of the load;
        each filter 41 of its kind and each gate one; each bay whose kind
        the load does not hold, its chest empty; and U dark. Every count a
        window, its tick the family's run's (``stores.json``)."""
        return _scenarios(self._kinds, self.bound())

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``storage_hall_<n>``, the hall of ``n`` kinds, which must pass in
        every frame; and, at :attr:`TWIN_COUNT` only, and only where the
        hall's one kind is an item of :attr:`LOAD`,
        ``storage_hall_1_twin``, its twin, which must fail. A twin whose
        kind the load does not hold is no twin: with no item of its kind
        sent, no gate is ever asked to open, its chest is asked to hold
        none and every item reaches the overflow chest, so it passes as
        the rule does."""
        n = len(self._kinds)
        scenarios = self.scenarios()
        found = ((f"storage_hall_{n}", self.circuit(), scenarios, "pass"),)
        loaded = {stack.item for stack in _LOAD}
        if n == self.TWIN_COUNT and self._kinds[0] in loaded:
            found += ((f"storage_hall_{n}_twin", self.twin(), scenarios,
                       "fail"),)
        return found

    def describe(self) -> str:
        """What the hall asks of whoever works it, one sentence a line."""
        n = len(self._kinds)
        bays = "1 bay" if n == 1 else f"{n} bays"
        return "\n".join((
            f"A storage hall of {bays} on {self._casing.name}, its chest "
            f"minecart written at the home stop on a deck four over the "
            f"floor holding 16, 8 and 3 of the sorter's three kinds and 3 "
            f"of {stock.STRAY}: press the stone button at the home end "
            f"(send_away) and the cart runs to the far stop over the "
            f"sorter's lead, which empties it into the sorter, each bay's "
            f"kind going to its chest and everything else to the overflow "
            f"chest, and the cart comes home on its own when the lead is "
            f"empty.",
            "Each bay keeps 41 of its kind and four named sticks in its "
            "filter and one in its gate, and its item frame shows its kind: "
            "leave them there.",
            "An empty cart sent out stays out: press the far button "
            "(send_home) to bring it home.",
            "The cart is written holding that load and no other; what you "
            "put in it afterwards is yours, as is what the chests hold.",
            "A button is a source no rule throws, and the cart's hop into "
            "the lead is the track's, so it is written only where the game "
            "has a verdict: at run, equivalent or tiled.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Press the button at the home end of the track: the cart runs to "
            "the far end, is emptied into the sorter, each kind going to its "
            "bay's chest and the rest to the overflow chest, and comes home "
            "on its own. Leave the 41 in each filter and the one in each "
            "gate; an empty cart sent out waits at the far end until you "
            "press the button there.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The hall stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The hall placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)

    # -- reading one ---------------------------------------------------------

    @classmethod
    def read(cls, save, frame, *, dimension=None) -> "StorageHall":
        """The hall standing in ``save`` placed by ``frame``, as a rule:
        read, then verified, as a stair and a vault are.

        Its bays are counted by walking the stream from local ``(0, 3, 0)``
        along across while each cell holds a hopper, to the overflow chest
        that ends it; the box a hall of that many bays takes is read by
        :meth:`.circuit.Circuit.read`; each bay's kind is read off its
        filter's first slot and held to the item its frame shows; the
        casing is the home end block's; and the rule made from them is
        replayed over the world by :meth:`.circuit.Circuit.verify`, every
        cell and entity as its rule places it, with what the game changes
        while it runs left out -- what the cart and the chests hold is
        play -- and each filter held to the 41 of its kind and four named
        sticks the rule writes, and each gate to its one, as
        ``verify(at_rest=True)`` holds a filter or a gate off its count
        (DESIGN.md W4).

        Refused (:class:`~heaton_voxel.craft.errors.Refused`, every fault
        named): no hopper at the stream's head, a cell along it that is
        neither a hopper nor a chest, or one not generated; what
        :meth:`.circuit.Circuit.read` refuses of the box; a filter whose
        first slot is empty, a bay with no frame or one showing another
        item, and kinds or a casing :class:`StorageHall` refuses; and every
        complaint of the replay and every filter or gate that does not
        hold its rule's. Nothing is written."""
        if not isinstance(frame, Frame):
            raise NBTError(f"{_RULE} is read in a craft.geometry.Frame, not "
                           f"{frame!r}")

        def world(cell) -> tuple:
            x, y, z = frame.cell(*cell)
            return (x, y + 1, z)

        n = 0
        while True:
            cell = (n, ItemSorter.LEAD[1], 0)
            found = save.get_block(*world(cell), dimension=dimension)
            if found is None:
                raise Refused(f"{_RULE} cannot be read: {world(cell)}, along "
                              f"its stream, is in no generated chunk",
                              [f"{world(cell)} is in no generated chunk"])
            if found.name == "minecraft:hopper":
                n += 1
                continue
            if found.name == "minecraft:chest" and n:
                break
            what = (f"holds {found}, where its first stream hopper stands"
                    if n == 0 else
                    f"holds {found}, where a stream hopper or the overflow "
                    f"chest stands")
            raise Refused(f"{_RULE} cannot be read: {world(cell)} {what}",
                          [f"{world(cell)} {what}"])
        low, high = _bounds(n)
        corners = [world((a, u, o)) for a in (low[0], high[0])
                   for u in (low[1], high[1]) for o in (low[2], high[2])]
        box_low = tuple(min(c[i] for c in corners) for i in range(3))
        box_high = tuple(max(c[i] for c in corners) for i in range(3))
        standing = Circuit.read(save, box_low, box_high, frame=frame,
                                name=f"{_NAME} read", dimension=dimension)
        held = standing.block_entities
        hung = standing.occupants
        faults = []
        kinds = []
        for i in range(n):
            filter_ = (i, 2, 0)
            contents = held.get(filter_)
            first = dict(contents.items).get(0) if contents is not None \
                else None
            if first is None:
                faults.append(f"bay {i}'s filter at {world(filter_)} holds "
                              f"nothing in its first slot, where its kind "
                              f"is kept")
                continue
            kind = first.item
            label = hung.get((i, 0, -2))
            shown = None if label is None or label.item is None \
                else label.item.item
            if shown is None:
                faults.append(f"bay {i} has no item frame showing its kind at "
                              f"{world((i, 0, -2))}, which its filter holds "
                              f"as {kind}")
            elif shown != kind:
                faults.append(f"bay {i}'s frame at {world((i, 0, -2))} shows "
                              f"{shown}, and its filter holds {kind}")
            kinds.append(kind)
        if faults:
            raise Refused(f"{_RULE} cannot be read: {len(faults)} "
                          f"fault{'s' if len(faults) > 1 else ''}, first: "
                          f"{faults[0]}", faults)
        casing = standing.blocks.get(_HOME_END)
        if casing is None:
            raise Refused(f"{_RULE} cannot be read: no home end block at "
                          f"{world(_HOME_END)}",
                          [f"{world(_HOME_END)} holds no block"])
        try:
            rule = cls(tuple(kinds), casing=casing)
        except (TypeError, NBTError) as caught:
            raise Refused(f"{_RULE} cannot be read: {caught}",
                          [str(caught)]) from None
        placed = rule.turned(frame)
        faults = list(placed.verify(save, dimension=dimension))
        written = rule.circuit().block_entities
        for i, (filter_, gate) in enumerate(zip(rule.filters, rule.gates)):
            for name, cell in (("filter", filter_), ("gate", gate)):
                found = held.get(cell)
                if found != written[cell]:
                    what = "nothing" if found is None else found.describe()
                    faults.append(f"bay {i}'s {name} at {world(cell)} holds "
                                  f"{what}, where its rule keeps "
                                  f"{written[cell].describe()}")
        if faults:
            raise Refused(f"{_RULE} cannot be read: {len(faults)} "
                          f"fault{'s' if len(faults) > 1 else ''}, first: "
                          f"{faults[0]}", faults)
        return rule


@lru_cache(maxsize=None)
def _scenarios(kinds: tuple, within: int) -> tuple:
    """StorageHall's scenarios for ``kinds``, built once: ``(store,)``,
    every window ``within`` ticks of the press."""
    hall = StorageHall(kinds)
    key = hall.key
    resting = {"key": key, "resting": True}
    steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
             Press(_HOME_BUTTON)]
    delivered = hall.delivered()
    overflow = [entry for entry in delivered if entry[0] == hall.overflow]
    for container, item, count in delivered:
        last = overflow and (container, item, count) == overflow[-1]
        steps.append(Holds(container, item, count, within=within,
                           name="overflow" if last else None))
    steps += [Still(timeout=within, name="home", entities=(_CART,)),
              Present(_CART, _HOME, _HOME, resting, count=1,
                      name="home_again")]
    steps += [Holds(None, stack.item, 0, entity=key) for stack in _LOAD]
    loaded = {stack.item for stack in _LOAD}
    for kind, filter_, gate in zip(kinds, hall.filters, hall.gates):
        steps += [Holds(filter_, kind, ItemSorter.FILTER_COUNT),
                  Holds(gate, kind, 1)]
    steps += [Holds(chest, None, 0)
              for kind, chest in zip(kinds, hall.chests)
              if kind not in loaded]
    steps.append(Expect(_DETECTOR["torch"], {"lit": "false"},
                        name="torch_dark"))
    return (Scenario("store", tuple(steps)),)


def _rebuilt(kinds, casing) -> StorageHall:
    """A hall rebuilt through its constructor, which is how one
    unpickles."""
    return StorageHall(kinds, casing=casing)
