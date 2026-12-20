"""Unloading: a cart station whose far stop empties its chest cart into a
chest and sends it home when it is empty.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule UnloadStation``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`UnloadStation`, of the family ``unloads``, which answers the
catalog's request "storage hall, unloading station" for its station.

**Where the design came from.** A hopper under a rail, read by a
comparator, is the long-standing minecart unloader (the Minecraft Wiki's
"Tutorial: Storage minecarts", unloading), which holds its rail powered
through a torch while the hopper is empty. Ours is
:class:`~.stations.CartStation`'s line, whose stop rests unpowered, with an
edge detector under its far stop that powers the stop for ten ticks when
the hopper empties: the later track's group 11 design's
(``later/group11/DESIGN.md`` 4.1), laid out from the game's own
``HopperBlockEntity``, ``ComparatorBlock``, ``RepeaterBlock``,
``RedstoneWallTorchBlock`` and ``OldMinecartBehavior`` (javap 26.4) and
run before it was written: its prototype (``later/group11/proto/cases/
unload.py``, ``unload2``, 2026-12-16) held at counts 1 and 3 in all eight
frames, five copies each, and its twin failed in every copy. No grid was
copied.

**Why it works.** A hopper takes from a container entity whose box meets
the cell over it, so the far stop's rail lies on a hopper, and a cart
resting there is emptied into the chest the hopper feeds, an item every 8
ticks. A hopper passing a stream holds an item from the first it takes to
the last it passes, so the comparator reading it (K1) gives at least 1 for
the whole of the unloading and falls once, when the hopper has passed its
last item. Two copies of that level reach a subtracting comparator (K2): a
prompt one into its side through one repeater, a late one into its rear
through three, the last of delay 4. While the hopper holds anything the
prompt copy rises 10 ticks before the late one and K2 gives 0; when the
hopper empties the prompt copy falls first, and for 10 ticks the late copy
stands alone and K2 gives 15. K3, subtracting K2 from a block of
redstone, gives 15 at rest into a block of casing (X), on which hangs a
wall torch (U) under the far stop's end block; for those 10 ticks K3 gives
0, U lights and powers the end block, the stop beside it reads powered,
and the cart, at rest against a conductor, is pushed home. U stands
beside the hopper and locks it for those ticks, when it is empty. The
signal read off the hopper must reach the stop a level up, and neither
cell under the stop takes it there: the rail lies on the hopper, which
carries no signal, and the end block takes no power from a block under
it, only from a torch hung there, so the detector has exactly one torch.

**An empty cart sent out stays out**: with nothing to take, the hopper
never rises and the detector never fires, so the far button sends it
home.

**No dust, no piston**, and one torch whose updates order nothing a site
fixes, so a verdict covers every site. A button is a source no rule
throws, so the nets it starts are not judged statically, and the cart's
hop into the hopper is the track's. Nor is the cargo route over the whole
circuit: the signal model reads no counts, so a hopper facing a container
moves items whatever it holds, the comparator reading it is unknown, and so
is the lock the torch beside it sets; over the route's own two containers,
the detector read as it stands, it is judged and reached. The rule is
written at ``run`` or ``tiled`` only.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...contents import Occupant, Stack
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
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
    Wait,
    Wake,
)
from .stock import SORTED_FIRST, SORTED_SECOND, SORTED_THIRD

__all__ = ["UnloadStation"]

#: The rule's name, as its refusals say it.
_RULE = "UnloadStation"

#: The circuit's name, and its twin's.
_NAME = "unload station"
_TWIN_NAME = "unload station, its late repeater turned round"

#: The casing role of every casing cell (``casing.ROLES``).
_ROLE = "line"

#: The rule's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and each button powers its stop "
                    "through the end block it stands on, which must also "
                    "be a redstone conductor behind the cart for the game "
                    "to push the cart away from it, as the detector's "
                    "comparators power the blocks of casing its repeaters "
                    "and its torch read")

#: The blocks the mechanism lays, never the caller's.
_BUTTON = "minecraft:stone_button"
_REDSTONE = "minecraft:redstone_block"

#: The way a floor button lies, as the prototype laid both.
_HANDLE = "east"

#: The rails a unit holds, and where its booster stands among them.
_UNIT = 5
_BOOST_AT = 2

#: The most units one line carries: the longest the game was asked of.
_MOST = 12

#: The late copy's last repeater's delay, in redstone ticks: the 10 game
#: ticks of the pulse are the late copy's three repeaters, 2 + 2 + 8, less
#: the prompt copy's one, 2. ``storage.py`` imports it, and ``_trench``,
#: by these names: rename neither without it.
_LATE_DELAY = 4

#: The kind of minecart the rule lays, its entity type, and the load it is
#: written holding: 16, 8 and 3 of the sorter's three kinds, 27 items,
#: which a comparator reads as 1.
_CART_KIND = "chest"
_CART = Occupant.minecart(_CART_KIND).kind
_SAMPLE = (Stack(SORTED_FIRST, 16), Stack(SORTED_SECOND, 8),
           Stack(SORTED_THIRD, 3))

#: What the game gave, ticks from each press, at the counts it runs
#: (``UNITS``): ``arrived``, the cart in the far stop's cell; ``all_in_chest``,
#: the last of the load in the chest, 216 ticks after ``arrived`` at every
#: count, 8 an item; ``home``, the cart at rest at home again; ``away_empty``
#: and ``home_empty``, the empty cart's trip out and back. From S6's
#: development run (``s6unload``, 2026-12-16), which ran the rule as built
#: through the probe's own compile in all eight frames, five executions
#: each, one trace a frame and these ticks in every copy.
_MEASURED = {
    1: {"arrived": 19, "all_in_chest": 235, "home": 268,
        "away_empty": 24, "home_empty": 24},
    2: {"arrived": 31, "all_in_chest": 247, "home": 291,
        "away_empty": 35, "home_empty": 35},
    3: {"arrived": 44, "all_in_chest": 260, "home": 317,
        "away_empty": 48, "home_empty": 48},
    12: {"arrived": 156, "all_in_chest": 372, "home": 541,
         "away_empty": 160, "home_empty": 160},
}

#: The ticks a window waits past the measure it is built on: a wait, never
#: a tick the rule pins.
_SLACK = 20

#: The ticks the empty cart is watched at the far stop, to see it stay.
_STAYS = 60


def _counted(count) -> int:
    """``count`` as an :class:`UnloadStation` keeps it, or the refusal
    saying why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of units, 1 to "
                        f"{_MOST}, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} lays 1 unit of {_UNIT} rails or more, not "
                       f"{count}")
    if count > _MOST:
        raise NBTError(
            f"{_RULE} lays {_MOST} units at most, not {count}: an unridden "
            f"cart travels only through chunks that tick, so the line is "
            f"kept to the longest the game was asked of, "
            f"{_UNIT * _MOST + 2} rails. Lay "
            f"two stations, each with its own cart, buttons and chest")
    return count


def _kept_casing(casing) -> BlockState:
    """``casing`` as the station keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    station's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its rails, its buttons and its detector stand on",
                probe=UnloadStation.HOME_END)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _rails(count: int) -> int:
    """``L``, the rails of a line of ``count`` units: ``5 count + 2``."""
    return _UNIT * count + 2


def _boosters(count: int) -> tuple:
    """The ``across`` of each booster, ``4 + 5 k`` for ``k`` under
    ``count``."""
    return tuple(2 + _BOOST_AT + _UNIT * k for k in range(count))


def _trench(L: int) -> dict:
    """The detector's cells under the far stop, ``{name: cell}``, at a line
    of ``L`` rails: 4.1's table."""
    return {
        "hopper": (L, -1, 0), "chest": (L, -1, 1), "k1": (L, -1, -1),
        "fed": (L, -1, -2), "ra": (L + 1, -1, -2), "rc": (L, -1, -3),
        "turn": (L, -1, -4), "rd": (L + 1, -1, -4), "corner": (L + 2, -1, -4),
        "rb": (L + 2, -1, -3), "k2": (L + 2, -1, -2),
        "redstone": (L + 3, -1, -1), "k3": (L + 2, -1, -1),
        "x": (L + 1, -1, -1), "torch": (L + 1, -1, 0)}


def _layout(count: int, casing: BlockState, twin: bool) -> tuple:
    """The parts, volume, unit and tail of :class:`UnloadStation`'s layout
    at ``count`` units, its late repeater turned round where ``twin``, its
    cart written holding :data:`_SAMPLE`."""
    L = _rails(count)
    boosters = set(_boosters(count))
    at = _trench(L)
    taken = set(at.values())
    parts = []
    for x in range(L + 2):
        for z in (-1, 0, 1):
            cell = (x, -1, z)
            if cell in taken:
                continue
            if x in boosters and z == 0:
                parts.append(Part.block(cell, _REDSTONE))
            else:
                parts.append(Part.block(cell, casing, casing=_ROLE))
    for end in ((0, 0, 0), (L + 1, 0, 0)):
        parts.append(Part.block(end, casing, casing=_ROLE))
        parts.append(Part.button((end[0], 1, 0), on="down", block=_BUTTON,
                                 handle=_HANDLE))
    for x in range(1, L + 1):
        if x in (1, L):
            parts.append(Part.rail((x, 0, 0), ("east", "west"),
                                   kind="powered"))
        elif x in boosters:
            parts.append(Part.rail((x, 0, 0), ("east", "west"),
                                   kind="powered", powered=True))
        else:
            parts.append(Part.rail((x, 0, 0), ("east", "west")))
    # The detector, under the far stop: 4.1's table.
    parts += [
        Part.hopper(at["hopper"], into="south"),
        Part.chest(at["chest"], front="south"),
        Part.comparator(at["k1"], toward="north"),
        Part.block(at["fed"], casing, casing=_ROLE),
        Part.repeater(at["ra"], toward="east", delay=1),
        Part.repeater(at["rc"], toward="north", delay=1),
        Part.block(at["turn"], casing, casing=_ROLE),
        Part.repeater(at["rd"], toward="east", delay=1),
        Part.block(at["corner"], casing, casing=_ROLE),
        Part.repeater(at["rb"], toward="north" if twin else "south",
                      delay=_LATE_DELAY),
        Part.comparator(at["k2"], toward="south", mode="subtract"),
        Part.block(at["redstone"], _REDSTONE),
        Part.comparator(at["k3"], toward="west", mode="subtract",
                        powered=True, output=15),
        Part.block(at["x"], casing, casing=_ROLE),
        Part.torch(at["torch"], on="north", lit=False)]
    for name in ("k1", "ra", "rc", "rd", "rb", "k2", "k3"):
        x, _, z = at[name]
        parts.append(Part.block((x, -2, z), casing, casing=_ROLE))
    parts.append(Part.cart(UnloadStation.HOME, kind=_CART_KIND, items=_SAMPLE))
    volume = {(x, 1, 0): "access" for x in range(1, L + 1)}
    x, _, z = at["chest"]
    volume[(x, 0, z)] = "access"
    for name, (x, _, z) in at.items():
        if name not in ("hopper", "chest", "torch"):
            volume[(x, 0, z)] = "clear"
    cells = {part.at for part in parts} | set(volume)
    unit = tuple(sorted(c for c in cells if 2 <= c[0] <= 1 + _UNIT))
    tail = tuple(sorted(c for c in cells if c[0] >= L))
    return parts, volume, unit, tail


def _row(count: int) -> MappingProxyType:
    """The measures of the run count at or next above ``count``: what a
    tiled count's windows wait on."""
    for run in UnloadStation.UNITS:
        if run >= count:
            return UnloadStation.arithmetic()[run]
    raise NBTError(f"{_RULE} lays {_MOST} units at most, not {count}")


class UnloadStation:
    """A :class:`~.stations.CartStation` whose far stop unloads: a chest
    cart written at home holding :attr:`SAMPLE` is sent by a press of the
    home button to the far stop, whose rail lies on a hopper; the hopper
    empties it into a chest beside it, an item every 8 ticks, and when the
    hopper has passed the last, an edge detector under the stop powers it
    for 10 ticks and the cart comes home empty. Part of the catalog's
    "storage hall, unloading station".

    ``count`` is how many units of five rails stand between the stops, 1 to
    :attr:`MOST`, 12 (:attr:`UNITS` are what the game runs; 4 to 11 are
    ``tiled``). ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line``, and
    it must conduct. **The cart's load is no parameter**: it is always
    :attr:`SAMPLE`, 16, 8 and 3 of the sorter's three kinds (27 items),
    since a cart's contents are in the layout text, so another load would
    be another layout with no verdict, and no run here varied what the game
    reads of a load. What the owner puts in the cart afterwards is play.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``L = 5 count + 2`` rails along across at
    ``up=0, out=0``: CartStation's line -- its floor course at ``up=-1``
    from across ``0`` to ``L + 1`` and out ``-1`` to ``1``, a block of
    redstone under each booster at ``4 + 5 k``, the end blocks
    :attr:`HOME_END` and ``(L + 1, 0, 0)`` with a stone button on each, the
    stops unpowered powered rails at :attr:`HOME` and ``(L, 0, 0)`` -- and
    the cart, a chest minecart holding :attr:`SAMPLE`, on the home stop.
    Under the far stop, in the floor course and beside it at ``up=-1``:

    * H ``(L, -1, 0)``, a hopper into south, under the stop's rail, and
      ``(L, -1, 1)`` a chest, its front south, empty;
    * K1 ``(L, -1, -1)``, a comparator toward north reading H, which powers
      the casing at ``(L, -1, -2)`` while H holds anything;
    * Ra ``(L + 1, -1, -2)``, a repeater toward east, delay 1, the prompt
      copy, into K2's side;
    * Rc ``(L, -1, -3)``, toward north, delay 1, into casing at ``(L, -1,
      -4)``; Rd ``(L + 1, -1, -4)``, toward east, delay 1, into casing at
      ``(L + 2, -1, -4)``; Rb ``(L + 2, -1, -3)``, toward south, delay 4,
      the late copy, into K2's rear;
    * K2 ``(L + 2, -1, -2)``, a comparator toward south, subtract: late and
      not prompt;
    * a block of redstone at ``(L + 3, -1, -1)``, K3's rear, and K3 ``(L +
      2, -1, -1)``, a comparator toward west, subtract, stored at 15: 15
      less K2, into X;
    * X ``(L + 1, -1, -1)``, casing, and U ``(L + 1, -1, 0)``, a redstone
      wall torch hung on X, under the far end block, written unlit;
    * casing under each of the seven diodes at ``up=-2``.

    The cell over every rail is kept clear as ``access``, and the cell over
    the chest; the cells over the rest of the trench at ``up=0`` as
    ``clear``.

    **Ports**: ``send_away``, the home button, stood at :attr:`HOME_STAND`,
    and ``send_home``, the far button, stood at :attr:`away_stand`, the
    floor block beside the chest south of the far end block, since K1
    stands where CartStation's away stand is. **Nets**: ``send_away`` and
    ``send_home``, each button to its stop, and ``cargo``, items, from H to
    the chest -- an items net starts at a container a hopper's route runs
    through, which a rail is not, so the cart's hop into H is the track's
    and is not judged; over the whole circuit the route is not judged
    either, since K1 reads H (the module docstring). **Strokes**: none. **Tiles**: CartStation's unit of
    five rails, step ``(5, 0, 0)``; the head the home end with its cart,
    whose load is the same at every count; the tail the far stop with its
    trench. **It keeps** the cart, an entity, and in block entities the
    three comparators' outputs (0, 0, 15), H at ``TransferCooldown`` 0 and
    the chest, both empty.

    **The twin** (:meth:`twin`) is the line of 1 unit with Rb turned round:
    at rest all the same, so no static check refuses it, but the late copy
    never reaches K2, the detector never fires, and the emptied cart stays
    at the far stop: ``unload``'s ``home_again`` finds no cart at home. It
    declares no tiles.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them), under 1, or over
    :attr:`MOST` (an ``NBTError``); a ``load=``, or any keyword it does not
    take (a ``TypeError``); and for ``casing`` what
    :class:`~.stations.CartStation` refuses: ``FROM_PALETTE``, ``None``, a
    Mix, a Material or anything that is no block (a ``TypeError``); a
    block, property or value the game does not have; and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``,
    is no plain block, or carries no signal.

    Immutable and hashable: equal to another when its count and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The counts the catalog samples, which the game runs.
    UNITS = (1, 2, 3, _MOST)
    #: The count the twin is built at.
    TWIN_COUNT = 1
    #: The most units one line carries.
    MOST = _MOST
    #: The rails a unit holds.
    UNIT = _UNIT
    #: The step from one unit to the next.
    STEP = (_UNIT, 0, 0)
    #: The load the cart is written holding, at every count.
    SAMPLE = _SAMPLE
    #: The home stop, where the cart is written, its end block, its button
    #: and the floor block beside it a player stands on to press it, local
    #: (across, up, out), designed facing south.
    HOME = (1, 0, 0)
    HOME_END = (0, 0, 0)
    HOME_BUTTON = (0, 1, 0)
    HOME_STAND = (1, -1, -1)
    #: The button blocks and their hold, which ``storage.py`` reads.
    BUTTON = _BUTTON
    HOLD = 20
    #: The ticks a window waits past the measure it is built on.
    SLACK = _SLACK

    __slots__ = ("_count", "_casing", "_memo")

    def __init__(self, count=1, *, casing="minecraft:stone", **given):
        if given:
            if "load" in given:
                raise TypeError(
                    f"{_RULE} takes no load=: its cart is always written "
                    f"holding UnloadStation.SAMPLE, 16, 8 and 3 of the "
                    f"sorter's three kinds, since a cart's contents are in "
                    f"the layout, another load would be a layout with no "
                    f"verdict, and no run varied what the game reads of a "
                    f"load. Put what you like in the cart once it stands")
            name = sorted(given)[0]
            raise TypeError(f"{_RULE}() got an unexpected keyword argument "
                            f"{name!r}")
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("an UnloadStation is immutable")

    def __delattr__(self, name):
        raise AttributeError("an UnloadStation is immutable")

    def __copy__(self) -> "UnloadStation":
        return self

    def __deepcopy__(self, memo) -> "UnloadStation":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many units of five rails, 1 to :attr:`MOST`."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def rails(self) -> int:
        """``L``, how many rails the line holds: ``5 count + 2``."""
        return _rails(self._count)

    @property
    def away(self) -> tuple:
        """The far stop, ``(L, 0, 0)``, whose rail lies on the hopper."""
        return (self.rails, 0, 0)

    @property
    def away_end(self) -> tuple:
        """The far stop's end block, ``(L + 1, 0, 0)``, which the torch
        under it powers."""
        return (self.rails + 1, 0, 0)

    @property
    def away_button(self) -> tuple:
        """The button on the far end block, ``(L + 1, 1, 0)``: the port
        ``send_home``."""
        return (self.rails + 1, 1, 0)

    @property
    def away_stand(self) -> tuple:
        """The floor block beside the chest, south of the far end block,
        ``(L + 1, -1, 1)``: where a player stands to press
        :attr:`away_button` and reach the chest."""
        return (self.rails + 1, -1, 1)

    @property
    def boosters(self) -> tuple:
        """Each booster's cell, ``(4 + 5 k, 0, 0)``, unit 0's first."""
        return tuple((x, 0, 0) for x in _boosters(self._count))

    @property
    def hopper(self) -> tuple:
        """H, the hopper under the far stop, ``(L, -1, 0)``."""
        return _trench(self.rails)["hopper"]

    @property
    def chest(self) -> tuple:
        """The chest the load comes to, ``(L, -1, 1)``."""
        return _trench(self.rails)["chest"]

    @property
    def torch(self) -> tuple:
        """U, the wall torch under the far end block, ``(L + 1, -1,
        0)``."""
        return _trench(self.rails)["torch"]

    @property
    def detector(self) -> MappingProxyType:
        """The detector's named cells, ``{name: cell}``: ``hopper``,
        ``chest``, ``k1``, ``fed``, ``ra``, ``rc``, ``turn``, ``rd``,
        ``corner``, ``rb``, ``k2``, ``redstone``, ``k3``, ``x`` and
        ``torch``."""
        return MappingProxyType(_trench(self.rails))

    @property
    def cart(self) -> str:
        """The cart's entity type, a chest minecart's, as
        :class:`~heaton_voxel.craft.contents.Occupant` names it."""
        return _CART

    @property
    def key(self) -> str:
        """The key the game's test server binds the cart to, by the cell it
        is written in and its type: ``placed:1,0,0:<type>``, in the
        unturned circuit's cells."""
        x, y, z = self.HOME
        return f"placed:{x},{y},{z}:{_CART}"

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{count: {measure: ticks}}``, at the counts
        of :attr:`UNITS` alone, every tick counted from the press before
        it: ``arrived``, the cart in the far stop's cell; ``all_in_chest``,
        the last of the load in the chest; ``home``, the cart at rest at
        home again; ``away_empty`` and ``home_empty``, the empty cart's
        trip out and back. Measured, never argued: S6's development run
        gave them, and the family's run holds the rule to them. No formula
        is claimed for a count the game does not run. ``storage.py`` reads
        count 1's ``arrived``, ``all_in_chest`` and ``home``."""
        return MappingProxyType({count: MappingProxyType(dict(row))
                                 for count, row in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures at this count, ``{"unload":
        {measure: ticks}}``, where the count is one of :attr:`UNITS`;
        ``{}`` at a tiled count, of which nothing is pinned."""
        if self._count not in self.UNITS:
            return {}
        return {"unload": dict(self.arithmetic()[self._count])}

    def bound(self, count=None) -> int:
        """The ticks from the press until the loaded cart is home again, as
        a wait: the ``home`` measure of the run count at or next above
        ``count`` (this station's unless given), and :attr:`SLACK` more.
        Never a tick the rule pins."""
        count = self._count if count is None else _counted(count)
        return _row(count)["home"] + _SLACK

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, UnloadStation):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((UnloadStation, self._key()))

    def __repr__(self) -> str:
        return f"<UnloadStation count={self._count} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`UnloadStation`'s docstring, its late
        repeater turned round where ``twin``, with its tiles where it is
        not."""
        parts, volume, unit, tail = _layout(self._count, self._casing, twin)
        at = _trench(self.rails)
        return Circuit(
            parts, name=name,
            ports=[Port("send_away", self.HOME_BUTTON, "up", HAND,
                        stand=self.HOME_STAND),
                   Port("send_home", self.away_button, "up", HAND,
                        stand=self.away_stand)],
            nets=[Net("send_away", (self.HOME_BUTTON,), (self.HOME,)),
                  Net("send_home", (self.away_button,), (self.away,)),
                  Net("cargo", (at["hopper"],), (at["chest"],),
                      kind="items")],
            volume=volume,
            tiles=None if twin else Tiles(self._count, self.STEP, unit,
                                          tail=tail))

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The station, unplaced, named ``"unload station"``: what a
        session places and what the game runs (:meth:`cases`). It declares
        its tiles."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"unload station, its
        late repeater turned round"``: the same parts but Rb, toward north.
        It declares no tiles. Only the twin of 1 unit is run
        (:meth:`cases`)."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(unload,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame. Each
        window is a measure of the run count at or next above this one
        (:meth:`arithmetic`) and :attr:`SLACK` more, counted as each step
        counts it: a ``Present``'s from the step, a ``Holds``' and a
        ``Still``'s from the press before it.

        ``unload``: ``Snapshot("rest")``, a ``Wake()``,
        ``Unchanged("rest", name="at_rest")``; the cart resting at home
        (``waiting``) holding each kind of :attr:`SAMPLE`; the home button
        pressed; the cart in the far stop's cell (``arrived``); the chest
        holding each kind, the last ``all_in_chest``; a ``Still`` over the
        cart (``home``); the cart resting at home (``home_again``), none
        from ``(3, 0, 0)`` to ``(L + 1, 1, 0)`` (``only_home``), the cart
        holding none of each kind, H empty, U dark, the far stop unpowered
        and H enabled. Then the empty trip: the home button pressed, a
        ``Still`` (``away_empty``), the cart resting in the far stop's cell
        (``at_away_empty``), ``Wait(60)``, still there (``stays``), the far
        button pressed, a ``Still`` (``home_empty``) and the cart resting at
        home (``at_home_empty``)."""
        return _scenarios(self._count)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: :meth:`scenarios`' ``unload``, which
        it fails at ``home_again``, its cart left emptied at the far
        stop."""
        return _scenarios(self._count)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``unload_station_<count>``, which must pass in every frame; and, at
        :attr:`TWIN_COUNT` only, ``unload_station_1_twin``, its twin, which
        must fail."""
        n = self._count
        found = ((f"unload_station_{n}", self.circuit(), self.scenarios(),
                  "pass"),)
        if n == self.TWIN_COUNT:
            found += ((f"unload_station_{n}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the station asks of whoever works it, one sentence a line:
        how it is worked, what an empty cart does, what its load is, what
        a full cart did in a development run, how long a line goes, what it
        is proven by."""
        n, L = self._count, self.rails
        units = "1 unit" if n == 1 else f"{n} units"
        return "\n".join((
            f"An unload station of {units}, {L} rails between two stops on "
            f"a floor of {self._casing.name}, its chest minecart written at "
            f"the home stop holding 16, 8 and 3 of the sorter's three kinds: "
            f"press the stone button at home (send_away) and the cart goes "
            f"to the far stop, a hopper under it empties the cart into the "
            f"chest beside it, an item every 8 ticks, and when the hopper "
            f"has passed the last the cart comes home on its own.",
            "An empty cart sent out stays out: with nothing to take, the "
            "hopper never fills and nothing sends it back, so press the far "
            "button (send_home) to bring it home.",
            "The cart is written holding that load and no other, since "
            "another load would be a layout with no verdict; what you put "
            "in it afterwards is yours, as is what the chest holds.",
            _FULL_CART,
            f"An unridden cart travels only through chunks that tick: one "
            f"line carries {_MOST} units at most, and the writer names each "
            f"chunk border the track crosses.",
            "A button is a source no rule throws, and the cart's hop into "
            "the hopper is the track's, so neither is judged statically: it "
            "is written only where the game has a verdict on its layout, at "
            "run or tiled.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Press the button at the home end: the cart goes to the far end, "
            "is emptied into the chest there and comes home on its own. An "
            "empty cart sent out stays at the far end until you press the "
            "button there. Put what you like in the cart at home and send "
            "it again; a cart at rest stands anywhere in its stop's cell. "
            + _FULL_CART_SHORT)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The station stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the home end block at ``(x, y + 1,
        z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The station placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the home end block: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


#: What S6's development run of a full cart showed (``s6full``,
#: 2026-12-16: 27 stacks of 64 iron ingots, at 1 and 12 units, all eight
#: frames, five executions each, one trace a frame), in its own words: it is
#: no verdict, and nothing vendored holds it.
_FULL_CART = (
    "A full cart, 27 stacks of 64, made the trip in a development run, "
    "never a verdict: at 1 unit and at 12 it reached the far stop 20 and "
    "158 ticks after the press (19 and 156 with the written load), its "
    "1728 items were in the chest 13824 ticks after it arrived, the chest "
    "then full, and it was at rest at home 33 and 169 ticks after the last, "
    "in every frame. Keep the chest emptied: by the mechanism, never run, "
    "a hopper that cannot pass an item on holds it, and the cart is not "
    "sent home until the hopper is empty.")
_FULL_CART_SHORT = (
    "A full cart, 27 stacks of 64, made the trip in a development run and "
    "fills the chest; empty the chest, or, by the mechanism and never "
    "run, the cart waits at the far end.")


@lru_cache(maxsize=None)
def _scenarios(n: int) -> tuple:
    """UnloadStation's scenarios at ``n`` units, built once, its cart
    written holding :data:`_SAMPLE`: ``(unload,)``."""
    L = _rails(n)
    home, away = UnloadStation.HOME, (L, 0, 0)
    home_button, away_button = UnloadStation.HOME_BUTTON, (L + 1, 1, 0)
    at = _trench(L)
    key = f"placed:{home[0]},{home[1]},{home[2]}:{_CART}"
    resting = {"key": key, "resting": True}
    row = _row(n)
    wait = {name: ticks + _SLACK for name, ticks in row.items()}
    kinds = {}
    for stack in _SAMPLE:
        kinds[stack.item] = kinds.get(stack.item, 0) + stack.count
    steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
             Present(_CART, home, home, resting, count=1, name="waiting")]
    steps += [Holds(None, item, total, entity=key)
              for item, total in kinds.items()]
    steps += [Press(home_button),
              Present(_CART, away, away, {"key": key}, count=1,
                      within=wait["arrived"], name="arrived")]
    last = len(kinds) - 1
    steps += [Holds(at["chest"], item, total, within=wait["all_in_chest"],
                    name="all_in_chest" if k == last else None)
              for k, (item, total) in enumerate(kinds.items())]
    steps += [Still(timeout=wait["home"], name="home", entities=(_CART,)),
              Present(_CART, home, home, resting, count=1,
                      name="home_again"),
              Present(_CART, (3, 0, 0), (L + 1, 1, 0), count=0,
                      name="only_home")]
    steps += [Holds(None, item, 0, entity=key) for item in kinds]
    steps += [Holds(at["hopper"], None, 0),
              Expect(at["torch"], {"lit": "false"}, name="torch_dark"),
              Expect(away, {"powered": "false"}, name="stop_dark"),
              Expect(at["hopper"], {"enabled": "true"}, name="hopper_open")]
    # The empty trip: nothing to take, so nothing sends it home.
    steps += [Press(home_button),
              Still(timeout=wait["away_empty"], name="away_empty",
                    entities=(_CART,)),
              Present(_CART, away, away, resting, count=1,
                      name="at_away_empty"),
              Wait(_STAYS),
              Present(_CART, away, away, resting, count=1, name="stays"),
              Press(away_button),
              Still(timeout=wait["home_empty"], name="home_empty",
                    entities=(_CART,)),
              Present(_CART, home, home, resting, count=1,
                      name="at_home_empty")]
    return (Scenario("unload", tuple(steps)),)


def _rebuilt(count, casing) -> UnloadStation:
    """A station rebuilt through its constructor, which is how one
    unpickles."""
    return UnloadStation(count, casing=casing)
