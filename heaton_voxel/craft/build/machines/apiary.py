"""Honey: a beehive read by a comparator, and a dispenser of shears that
cuts the comb from it each time its bees have filled it.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule HoneyStation``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`HoneyStation`, of the family ``apiaries``, which answers the
harvest half of the catalog's request "honey and bee farms".

**Where the design came from.** A comparator on a hive with a shears
dispenser is a standard mechanism. This layout is the later track's group
15 design's (``later/group15/DESIGN.md`` 4.1), drawn from the game's own
``ShearDispenseBehavior``, ``BeehiveBlock``, ``BeehiveBlockEntity``,
``ComparatorBlock`` and ``RedstoneWireBlock`` (javap 26.4.1, facts 1 to 5),
and held by its development run ``honeyfull`` of 2026-12-23: levels 1 to 4
placed and left alone and 5 cut twice, in 272 of 272 copies of each of the
eight frames, one trace a frame, the twin failing in every copy at its
first ``armed``. The rule as it stands here was asked :meth:`HoneyStation.
cases` the same day, 32 copies a frame, a development run: every copy held,
the line dark 8 ticks after each full hive, and the twin failed in every
copy. No grid was copied.

**What makes it work, and what stops it.** A comparator reads a hive's
``honey_level``, 0 to 5, and a dispenser holding shears asks the cell
before it for a hive at level 5 before it asks for a sheep: it drops
exactly 3 honeycomb in the hive's own cell, sets the level to 0 and lets
the bees out with no player named, so none is angered and no campfire is
wanted (``ShearDispenseBehavior.tryShearBeehive``). A hopper takes what
lies in a hive's cell through the hive, which is of the game's tag
``does_not_block_hoppers``. The wire is the whole switch: the comparator
gives K the level ``n``, five dusts carry it on, one less a cell, and the
last holds ``n - 4``, 1 at level 5 and 0 at every level below.

**No bee was in any case.** A bee coming home full raises the level through
``setBlockAndUpdate``, the write a scenario's ``Place`` makes, so what the
station does at each level is the game's answer, and that a returning bee
moves the comparator rests on the two writes being one. How often a bee
comes home, and when it stays in, are the bytecode's: they stay in at
night, and while it rains anywhere in the overworld, the desert included,
since the hive and the bee both read ``BEES_STAY_IN_HIVE``, which the
weather sets for the whole level.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...contents import Stack
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Port
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Holds,
    Place,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)
from .stock import BEE, HONEYCOMB, SHEARS

__all__ = ["HoneyStation"]

#: The rule's name, as its refusals say it.
_RULE = "HoneyStation"

#: The circuit's name and its twin's.
_NAME = "honey station"
_TWIN_NAME = "honey station, its line one dust too long"

#: The casing role of every casing cell (``casing.ROLES``).
_LINE = "line"

_BLUE_ICE = "minecraft:blue_ice"

#: The hive at a level, as a scenario's ``Place`` writes it, front south as
#: the unturned rule lays it; the probe turns it with the frame.
_HIVE_AT = "minecraft:beehive[facing=south,honey_level={}]"

#: The level a hive is full at, the one the shears cut at
#: (``BeehiveBlock.MAX_HONEY_LEVELS``).
_FULL = 5
#: How many honeycomb one cut drops (``loot_table/harvest/beehive``).
_COMB = 3
#: How many cuts ``fills`` asks for.
_CUTS = 2

#: How many pairs of shears the dispenser may hold, one a slot: shears
#: stack to 1, and a dispenser has nine slots.
_MOST_SHEARS = 9

#: The windows and waits of ``fills`` (DESIGN.md 4.1; the prototype's).
_QUIET_WAIT = 12
_ARMED_WITHIN = 20
_CUT_WITHIN = 40
_DARK_WITHIN = 60
_COMB_WITHIN = 120
_AFTER_CUT = 40

#: What the game gave, game ticks after the ``Place`` of a full hive: the
#: dispenser triggered, the hive cut, the last dust dark and the comb in
#: the chest, the same at both cuts, in every copy of every frame of the
#: development runs of 2026-12-23 (the module docstring).
_MEASURED = {"fills": {
    f"{name}_{cut}": ticks for cut in range(1, _CUTS + 1)
    for name, ticks in (("armed", 2), ("cut", 6), ("dark", 8), ("comb", 30))}}

#: Why a casing that carries no signal is refused.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and the comparator powers the block K before it, "
    "whose power the first dust takes, and the last dust powers the block B, "
    "which fires the dispenser: a block that conducts nothing passes neither "
    "on")
#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down): the station holds no water, but "
    "water let over such a casing cell turns into a bubble column "
    "(LiquidBlock.tryScheduleBubbleBlockColumn), and it is kept out as "
    "ChickenCooker keeps it")
#: Why blue ice is refused.
_BRITTLE = (
    "blue ice turns water horizontally beside it to brittle ice "
    "(LiquidBlock.shouldSpreadLiquid, 26.4.1): the station holds no water, "
    "but the world's beside a casing cell would turn, and it is kept out as "
    "ChickenCooker keeps it")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the station keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which every
    casing cell plays, then to the station's own rows: that it conducts, no
    block of either bubble column tag, and not blue ice."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its dust and its comparator stand on",
                probe=HoneyStation.K)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_RAISES_A_COLUMN}")
    if written.name == _BLUE_ICE:
        raise NBTError(f"{_RULE} refuses casing={written}: {_BRITTLE}")
    return kept


def _kept_shears(shears) -> int:
    """``shears``, a whole number of pairs, 1 to 9, or the refusal."""
    if isinstance(shears, bool) or not isinstance(shears, int):
        raise TypeError(f"{_RULE}'s shears is a whole number of pairs, 1 to "
                        f"{_MOST_SHEARS}, not {shears!r}")
    if not 1 <= shears <= _MOST_SHEARS:
        raise NBTError(f"{_RULE} refuses shears={shears}: the dispenser "
                       f"holds 1 to {_MOST_SHEARS} pairs, one a slot, since "
                       f"shears stack to 1 and a dispenser has nine slots")
    return shears


def _layout(casing: BlockState, shears: int, twin: bool) -> list:
    """The parts of :class:`HoneyStation`'s table on ``casing`` with
    ``shears`` pairs, K a dust where ``twin``."""
    s = HoneyStation

    def course(cell):
        return Part.block(cell, casing, casing=_LINE)

    parts = [course(cell) for cell in s.BED]
    parts += [
        Part.hive(s.HIVE, front="south"),
        Part.hopper(s.HOPPER, into="south"),
        Part.chest(s.CHEST, front="south"),
        Part.comparator(s.COMPARATOR, toward="north"),
        Part.dust(s.K) if twin else course(s.K),
        course(s.B),
        Part.dispenser(s.DISPENSER, firing="west",
                       items=[Stack(SHEARS, 1)] * shears),
    ]
    parts += [Part.dust(cell) for cell in s.LINE]
    return parts


class HoneyStation:
    """A beehive over a hopper and a chest, a comparator reading how full
    it is, and a dispenser of shears beside it that cuts the comb when it
    is full and at no level below: the harvest half of the catalog's "honey
    and bee farms". Fixed size, no tiling.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line``.
    ``shears`` is how many pairs the dispenser holds, 1 to 9, one a slot;
    one pair is 238 cuts, and one that has run out stops the station
    (below). The hive, the comparator, the dust, the dispenser, the hopper
    and the chest are the mechanism's, never the caller's.

    **The mechanism.** The comparator powers K at the hive's level ``n``,
    0 to 5. The five dusts carry it on, one less a cell, so the last holds
    ``n - 4``: 1 at level 5, and 0 below. It points into B, which powers
    the dispenser. The shears cut the hive, 3 honeycomb drop in the hive's
    own cell, the hopper takes them through the hive into the chest, the
    hive reads 0 and the line goes dark.

    **Out of shears it stops, and shears alone do not start it.** A
    dispenser fires only as its signal rises (``DispenserBlock.
    neighborChanged``, javap 26.4.1: a shot is scheduled only where it is
    powered and not yet ``triggered``). Once its last pair has broken, the
    next full hive arms an empty dispenser, which cuts nothing, so the hive
    stays at 5, the line lit and the dispenser ``triggered``, and a fresh
    pair gives it no new rise. Taking the last dust (:attr:`LAST`) out and
    laying it back does. A development run of 2026-12-23 on the group's
    prototype, its dispenser empty, held it in 32 of 32 copies: 400 ticks
    after a pair was put in the hive was still at 5, and it was cut 4 ticks
    after the dust was laid back. No vendored case asks it.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``; nothing is written at ``up=-1``:

    ============================================  =========================
    cells                                         part
    ============================================  =========================
    ``(0, 1, 3)``                                 the hive, its front south
    ``(0, 0, 3)``; ``(0, 0, 4)``                  a hopper into south; the
                                                  chest, its front south
    ``(0, 1, 2)``                                 a comparator toward
                                                  north, compare
    ``(0, 1, 1)``; ``(2, 1, 3)``                  casing K; casing B
    ``(0..2, 1, 0)``, ``(2, 1, 1)``,              dust, the line from K to
    ``(2, 1, 2)``                                 B
    ``(1, 1, 3)``                                 the dispenser, firing
                                                  west, holding the shears
    ``(0..2, 0, 0)``, ``(0, 0, 1..2)``,           casing under the dust, K
    ``(2, 0, 1..2)``                              and the comparator
    ============================================  =========================

    19 blocks in a box 3 by 2 by 5, ``(0, 0, 0)`` to ``(2, 1, 4)``. Kept
    ``clear``: ``(0, 1, 4)``, the cell before the hive's front, which the
    bees fly in and out by and which is over the chest too, and ``(1, 2,
    3)``, over the dispenser. **Ports.** ``comb``, by hand on the chest
    from its stand ``(0, -1, 5)`` south of it; ``bees``, ``entity_in``, on
    the hive's front; ``shears``, by hand at the dispenser's south side,
    which nobody walks to (``walked=False``).

    **Pens** (:attr:`PEN`). The owner's bees may stand in every open cell
    of the claim: the two kept clear, the five dusts' and the
    comparator's. A bee found there by a later session is left and counted
    (``MachineResult.livestock``). Pens are intent and move no digest. A
    bee **beside** the claim is another matter: the writer lets no entity
    of the world's stand within a block of where a hopper takes items or
    under a container, whatever it is, so a bee over the hive or before the
    chest refuses the session by name with nothing written. So a second
    session is best run at night, with every bee in.

    **No net and no stroke** is declared: what reaches what is held by the
    scenario, at each of the six levels. No rest rule judges a hive, so
    ``proof="static"`` writes none.

    **The twin** (:meth:`twin`) is K a dust: the line is one dust too long,
    and level 5 is worth 0 at its end. No static check follows a hive's
    level, so none refuses it for that; it fails ``fills`` at ``armed_1``.

    **Proof.** It holds dust, so it is run at all 256 hash classes and 16
    seamed residues, on stone with one pair of shears; with no cross-run no
    other casing is ``equivalent``. What a hive's level and its bees do is
    play.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`) or is no plain block, one that carries
    no signal, a block of either bubble column tag, and blue ice. For
    ``shears``, anything that is no whole number (a ``TypeError``) and a
    number outside 1 to 9 (an ``NBTError``).

    Immutable and hashable: equal to another when its casing and its
    shears are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The hive, its front south: the port ``bees``.
    HIVE = (0, 1, 3)
    #: The hopper under it and the chest the hopper fills: ``comb``.
    HOPPER = (0, 0, 3)
    CHEST = (0, 0, 4)
    #: The comparator reading the hive; the block K it powers; the line of
    #: five dusts from K, in order, the last of them :attr:`LAST`, pointing
    #: into the block B, which powers the dispenser.
    COMPARATOR = (0, 1, 2)
    K = (0, 1, 1)
    LINE = ((0, 1, 0), (1, 1, 0), (2, 1, 0), (2, 1, 1), (2, 1, 2))
    LAST = (2, 1, 2)
    B = (2, 1, 3)
    #: The dispenser of shears, firing into the hive: ``shears``.
    DISPENSER = (1, 1, 3)
    #: The casing under the dust, K and the comparator.
    BED = ((0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 0, 1), (2, 0, 1), (0, 0, 2),
           (2, 0, 2))
    #: The bees' door, before the hive's front and over the chest, and the
    #: cell over the dispenser, both kept clear.
    DOOR = (0, 1, 4)
    OVER_DISPENSER = (1, 2, 3)
    #: Every open cell of the claim, where the owner's bees may be.
    PEN = (DOOR, OVER_DISPENSER) + LINE + (COMPARATOR,)
    #: The floor block a player stands on to open the chest, south of it.
    CHEST_STAND = (0, -1, 5)
    #: The station's box, unplaced.
    LOW = (0, 0, 0)
    HIGH = (2, 1, 4)

    __slots__ = ("_casing", "_shears", "_memo")

    def __init__(self, casing="minecraft:stone", shears=1):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_shears", _kept_shears(shears))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a HoneyStation is immutable")

    def __delattr__(self, name):
        raise AttributeError("a HoneyStation is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "HoneyStation":
        return self

    def __deepcopy__(self, memo) -> "HoneyStation":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing, self._shears)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def shears(self) -> int:
        """How many pairs of shears the dispenser holds, 1 to 9."""
        return self._shears

    def _key(self) -> tuple:
        casing = self._casing
        return (casing.name, tuple(sorted(casing.properties.items())),
                self._shears)

    def __eq__(self, other) -> bool:
        if not isinstance(other, HoneyStation):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((HoneyStation, self._key()))

    def __repr__(self) -> str:
        return f"<HoneyStation casing={self._casing} shears={self._shears}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        s = HoneyStation
        return Circuit(
            _layout(self._casing, self._shears, twin), name=name,
            ports=[Port("comb", s.CHEST, "south", HAND, stand=s.CHEST_STAND),
                   Port("bees", s.HIVE, "south", "entity_in"),
                   Port("shears", s.DISPENSER, "south", HAND, walked=False)],
            volume={s.DOOR: "clear", s.OVER_DISPENSER: "clear"},
            pens={cell: BEE for cell in s.PEN})

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The station, unplaced, named ``"honey station"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"honey station, its
        line one dust too long"``: K a dust, so level 5 reaches the last
        dust as 0."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{scenario: {measure: ticks}}``, counted
        from each ``Place`` of a full hive in ``fills``, the same at both
        cuts: ``armed_<r>`` 2, the comparator's delay; ``cut_<r>`` 6, the
        dispenser's 4 later; ``dark_<r>`` 8, the comparator's 2 again; and
        ``comb_<r>`` 30, the last of the three through the hopper."""
        return MappingProxyType({
            name: MappingProxyType(dict(found))
            for name, found in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: :meth:`arithmetic`'s, whatever the casing and the
        shears."""
        return {name: dict(found) for name, found in _MEASURED.items()}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(fills,)``.

        ``Snapshot("rest")``, ``Wake()`` and ``Unchanged("rest",
        name="at_rest")``. Then the hive placed at each level 1 to 4, and
        12 on the hive still at that level, the dispenser not triggered and
        the last dust at 0 (``quiet_<n>``). Then twice the hive placed at
        5: the dispenser triggered within 20 (``armed_<r>``), the hive at 0
        within 40 (``cut_<r>``), the last dust at 0 within 60
        (``dark_<r>``) and the dispenser no longer triggered
        (``idle_<r>``), and 3 and then 6 honeycomb in the chest within 120
        (``comb_<r>``); 40 on. Last, the dispenser still holding its shears
        and ``Unchanged("rest", name="rest_again")``."""
        return (_fills(self._shears),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(fills,)``, which it fails at
        ``armed_1``."""
        return (_fills(self._shears),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``honey_station``, which must pass in every frame; and
        ``honey_station_twin``, its twin, asked :meth:`twin_scenarios`,
        which must fail."""
        return (("honey_station", self.circuit(), self.scenarios(), "pass"),
                ("honey_station_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the station asks of whoever keeps it, one sentence a line."""
        return "\n".join((
            "A honey station: a comparator reads how full the beehive is, "
            "and when it is full, at honey level 5 and at no level below, "
            "the dispenser beside it cuts it with its shears, and the three "
            "honeycomb go through the hopper under the hive into the chest.",
            "The hive is laid empty and the bees are yours to bring, up to "
            "three a hive, with flowers within reach of them: let them in by "
            "the hive's front, whose cell must stay open. A cut angers no "
            "bee, so no campfire is wanted.",
            "What the game was asked is the honey: the hive set to each "
            "level by hand. The bees were not run. By the game's code a bee "
            "coming home full raises the level by one, now and then by two, "
            "and the bees stay in at night and while it rains anywhere in "
            "the overworld, over a desert too, so an idle hive in the rain "
            "is no fault.",
            "One pair of shears is 238 cuts; put more in the dispenser, up "
            "to nine pairs, and a fresh pair before the last one breaks. If "
            "the dispenser has run out with the hive full, fresh shears "
            "alone do not start it again, since a dispenser fires only as "
            "its signal rises: put a pair in, then break the last dust of "
            "the line, the one beside the block next to the dispenser, and "
            "lay it back. It cuts honeycomb and fills no bottles.",
            "The station brings no lamp, so monsters can spawn on it and "
            "round it at night as on any unlit floor: light it yourself.",
            "A session that lays the station again leaves your bees, those "
            "in the hive and those flying in the station's own cells. Run a "
            "second session at night, when every bee is in: a bee outside "
            "the station's cells and within a block of the hive, or beside "
            "or under the hopper, the chest or the dispenser, is refused by "
            "name, nothing written, as anything standing there is; wait for "
            "night, or move the bee it names.",
            "Open the chest from the floor south of it.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Bring bees and plant flowers near: let up to three bees in by "
            "the hive's front, and each time they fill the hive three "
            "honeycomb come out in the chest; they stay in at night and "
            "while it rains anywhere in the overworld, so run a second "
            "session here at night; put fresh shears in the dispenser before "
            "the last pair breaks, and if it has run out with the hive full, "
            "put a pair in, then break the last dust of the line, beside the "
            "block next to the dispenser, and lay it back.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The station stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The station placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


_FILLS: dict = {}


def _fills(shears: int) -> Scenario:
    found = _FILLS.get(shears)
    if found is not None:
        return found
    s = HoneyStation
    steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest")]
    for level in range(1, _FULL):
        steps += [
            Place(s.HIVE, _HIVE_AT.format(level)),
            Wait(_QUIET_WAIT),
            Expect(s.HIVE, {"honey_level": str(level)}),
            Expect(s.DISPENSER, {"triggered": "false"}),
            Expect(s.LAST, {"power": "0"}, name=f"quiet_{level}"),
        ]
    for cut in range(1, _CUTS + 1):
        steps += [
            Place(s.HIVE, _HIVE_AT.format(_FULL)),
            Expect(s.DISPENSER, {"triggered": "true"}, within=_ARMED_WITHIN,
                   name=f"armed_{cut}"),
            Expect(s.HIVE, {"honey_level": "0"}, within=_CUT_WITHIN,
                   name=f"cut_{cut}"),
            # The dust first: it and the dispenser go in one tick, and only
            # the step that waits for it measures it.
            Expect(s.LAST, {"power": "0"}, within=_DARK_WITHIN,
                   name=f"dark_{cut}"),
            Expect(s.DISPENSER, {"triggered": "false"}, within=_DARK_WITHIN,
                   name=f"idle_{cut}"),
            Holds(s.CHEST, HONEYCOMB, _COMB * cut, within=_COMB_WITHIN,
                  name=f"comb_{cut}"),
            Wait(_AFTER_CUT),
        ]
    steps += [Holds(s.DISPENSER, SHEARS, shears, name="shears_kept"),
              Unchanged("rest", name="rest_again")]
    found = _FILLS[shears] = Scenario("fills", tuple(steps))
    return found


def _rebuilt(casing, shears) -> HoneyStation:
    """A station rebuilt through its constructor, which is how one
    unpickles."""
    return HoneyStation(casing=casing, shears=shears)
