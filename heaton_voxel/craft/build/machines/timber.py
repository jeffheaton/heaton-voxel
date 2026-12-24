"""Timber: a birch grown on one spot, felled by the trunk's own arrival and
racked one column west, whatever its height.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule TreeFarm``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`TreeFarm`, of the family ``timbers``, which answers the catalog's
request "tree farm" in its piston form.

**Where the design came from.** A bank of pistons pushing a trunk aside is
a standard mechanism of the game's tree farms. This layout is the later
track's group 15 design's (``later/group15/DESIGN.md`` 4.2), drawn from the
game's own ``SaplingBlock``, ``TreeGrower``, ``TreeFeature``,
``PistonBaseBlock``, ``RepeaterBlock`` and ``ComparatorBlock`` (javap
26.4.1, facts 6 to 15), and no grid was consulted. Its development runs of
2026-12-23 laid its first 77 blocks: ``treefull`` (trunks of 5, 7 and 6 set
by hand, a full rack, cleared and restarted, 272 copies of 272 in each of
the eight frames and one trace a case; the twin in none) and ``tree3full``
(trees grown by random ticks, three to a farm, 272 of 272 in every frame,
6,528 trees in all). The nine blocks more are plain floor round the
sapling, which nothing powers, reads or moves; the whole 86 were run the
same day as this module lays and asks them (``s4farm``), 272 of 272 in
every frame of each scenario, the twin in none.

**What a tree asks of its neighbors.** A birch looks at its room before it
places anything: the sapling's own cell, then the 3 by 3 round its trunk
from one over the sapling to one over its top, each cell air, a block of
``replaceable_by_trees`` or a **log** (``TreeFeature.
getMaxFreeTreeHeight``). One piston or observer in that room and the
sapling stays a sapling through 2,000 random ticks (``tree2b``: a piston in
32 copies of 32, an observer in the one copy run), so what stands beside
this trunk is six logs, each pushed and pulled back by a sticky piston
behind it: the **rams**.

**Why the trunk is the switch.** A sapling conducts nothing and a log
does, so an always-lit repeater facing the sapling's cell is cut off until
the tree stands, and the base log hands its signal to a receiver on the
other side. An observer would fire at the planting and at the sapling's
next stage as well, and break the sapling it watches.

**Why a pulse.** With the receiver driving the bank directly, a full rack
leaves the lower pistons powered and held back, and the upper rams out, for
as long as the tree stands (``tree1b``). A comparator in subtract mode
takes from the receiver's signal a copy of itself that comes late, so the
bank is powered for a few ticks and every piston is home again whatever
the rack holds.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from .casing import keep
from .circuit import HAND, Circuit, Port
from .parts import SAPLINGS, Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Grow,
    Place,
    Scenario,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)

__all__ = ["TreeFarm"]

#: The rule's name, as its refusals say it.
_RULE = "TreeFarm"

#: The circuit's name and its twin's.
_NAME = "tree farm"
_TWIN_NAME = "tree farm, its receiver turned round"

#: The casing role of every casing cell (``casing.ROLES``).
_LINE = "line"

#: The tree it grows and fells, from the one table of them.
_TREE = "birch"
_BIRCH = SAPLINGS[_TREE]

#: The blocks of the mechanism, never the caller's. The rams are logs, since
#: a tree lets nothing else but leaves stand beside its trunk; crimson stem
#: is one that looks like no birch and does not burn.
_RAM = "minecraft:crimson_stem"
_SOURCE = "minecraft:redstone_block"
_GLASS = "minecraft:glass"
_GLOWSTONE = "minecraft:glowstone"
_OBSIDIAN = "minecraft:obsidian"
_AIR = "minecraft:air"

#: What a scenario stands: the sapling as the rule plants it, a trunk's log
#: and a leaf beside one.
_SAPLING = f"{_BIRCH.sapling}[stage=0]"
_LOG = f"{_BIRCH.log}[axis=y]"
_LEAF = f"{_BIRCH.leaves}[distance=1,persistent=false,waterlogged=false]"

#: The windows and waits of the scenarios (DESIGN.md 4.2), in game ticks,
#: every window counted from the base log's ``Place``.
_OUT_WITHIN = 20
_STORED_WITHIN = 30
_HOME_WITHIN = 40
_SETTLED = 40
_WAITS = 20
_GROW = 400
_GROWN_AND_FELLED = 440
_REPLANTED = 5

#: The trunks ``fells`` stands, in order; what ``full`` fells three of, the
#: fewest logs a birch stands, and the tall one it leaves standing.
_HEIGHTS = (5, 7, 6)
_SHORT, _TALL = _BIRCH.trunk
_ROUNDS = 3

#: When a trunk's felling is seen, game ticks after its base log stands:
#: the receiver (4) and the comparator (2) put every piston's arm out at 6;
#: a travel is set down 2 ticks after it starts, the logs racked at 8. The
#: base log gone at 6, the receiver goes dark at 10 and the comparator at
#: 12, so the base piston's arm leaves the sapling's cell empty at 12 and
#: the rams are back in theirs at 14. The late copy, which reaches the
#: comparator's side at 12, ends the pulse itself, at 14, only where the
#: trunk stands over a full rack.
_FELLED = (("out", 6), ("stored", 8), ("cut", 12), ("home", 14))

#: Why a casing that carries no signal is refused.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and three blocks of casing power the lowest "
    "pistons, the dust beside or on each powering it: through a block that "
    "conducts nothing the bank's foot never fires, and the trunk is left "
    "standing on its base log")


def _kept_casing(casing) -> BlockState:
    """``casing`` as the farm keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which every
    casing cell plays, then to the farm's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its dust stands on and powers",
                probe=TreeFarm.FEEDS[0])
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _foliage() -> tuple:
    """Every cell a leaf of a birch over ``(0, 0, 0)`` may stand in,
    whatever its height: of a trunk of ``h`` logs, rows ``h`` and ``h - 1``
    within 1 of the trunk and rows ``h - 2`` and ``h - 3`` within 2."""
    found = set()
    for h in range(_SHORT, _TALL + 1):
        for up, reach in ((h, 1), (h - 1, 1), (h - 2, 2), (h - 3, 2)):
            found.update((x, up, z) for x in range(-reach, reach + 1)
                         for z in range(-reach, reach + 1))
    return tuple(sorted(found))


def _layout(casing: BlockState, twin: bool) -> tuple:
    """The parts, volume and growth of :class:`TreeFarm`'s table on
    ``casing``, its receiver turned round where ``twin``."""
    f = TreeFarm
    parts = [Part.sapling(f.SAPLING, _TREE), Part.block(f.SOIL, _BIRCH.soil)]

    def course(cell):
        parts.append(Part.block(cell, casing, casing=_LINE))

    # The switch: the source faces the sapling's cell, the receiver leaves
    # it; the comparator takes the late copy from the receiver's signal.
    parts += [Part.block(f.SOURCE, _SOURCE),
              Part.repeater(f.FEEDER, toward="south", powered=True),
              Part.repeater(f.RECEIVER, toward="north" if twin else "south",
                            delay=2),
              Part.comparator(f.PULSE, toward="east", mode="subtract"),
              Part.repeater(f.LATE, toward="north", delay=4)]
    parts += [Part.dust(cell) for cell in f.LATE_LINE + f.BANK_LINE]
    for cell in f.FEEDS:
        course(cell)
    parts += [Part.block(cell, _GLASS) for cell in f.STEPS]
    # The bank, the lamp and the rack's end wall.
    parts.append(Part.piston(f.PISTONS[0], pushing="west"))
    for ram, piston in zip(f.RAMS, f.PISTONS[1:]):
        parts += [Part.block(ram, _RAM),
                  Part.piston(piston, pushing="west", sticky=True)]
    parts.append(Part.block(f.LAMP, _GLOWSTONE))
    parts += [Part.block(cell, _OBSIDIAN) for cell in f.WALL]
    for cell in f.FLOOR:
        course(cell)

    laid = {part.at for part in parts}
    kept = {(x, up, z) for x in (-1, 0, 1) for z in (-1, 0, 1)
            for up in range(1, _TALL + 2)}
    kept |= {(x, up, z) for x in range(-2, 3) for z in range(-2, 3)
             for up in (0, 1)}
    kept |= set(f.FOLIAGE) | {cell for column in f.RACK for cell in column}
    volume = {cell: "clear" for cell in sorted(kept - laid)}
    volume.update(dict.fromkeys(f.STAND_ROOM, "access"))
    grows = {cell: (_BIRCH.leaves,) for cell in f.FOLIAGE if cell not in laid}
    for cell in f.TRUNK + tuple(cell for column in f.RACK for cell in column):
        grows[cell] = (_BIRCH.leaves, _BIRCH.log)
    return parts, volume, grows


class TreeFarm:
    """A birch on one spot, felled the moment it grows: its base log
    switches a bank of seven pistons, which push the whole trunk one column
    west into a rack three trunks deep and go home, leaving the spot empty
    for the next sapling. The catalog's "tree farm", in its piston form.
    Fixed size, no tiling, birch alone.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line`` and
    must carry a signal. The soil, the rams, the pistons, the glass, the
    lamp, the source and the rack's obsidian are the mechanism's, never the
    caller's.

    **The mechanism.** The feeder is always lit and faces the sapling's
    cell. A sapling passes nothing on; the grown trunk's base log does, and
    the receiver behind it lights 4 ticks later. The comparator gives the
    receiver's signal less a copy that comes 8 ticks late: one pulse, which
    puts out all seven pistons in one tick. The six rams, logs themselves
    so that the tree may grow beside them, push rows 1 to 6 one column
    west; the base piston pushes the base log, and its arm stands where the
    log stood, so the receiver goes dark. The pulse over, the sticky
    pistons bring their rams home and the base piston its arm, and the
    sapling's cell is empty. Each piston moves its own row alone, so no
    order among them changes anything.

    **The rack** holds three trunks, rows 0 to 6, each row filling by
    itself: a tall tree's top logs go into rows a short one left empty.
    With the rows of the next trunk full the pistons cannot push, the pulse
    ends as ever, and the tree stands with every piston home. That is at
    rest. **To start it again** take every log out of the rack, break the
    standing trunk's lowest log and set one back, which is what
    ``full`` asks; or fell the tree by hand.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``, which is the soil:

    =============================================  ========================
    cells                                          part
    =============================================  ========================
    ``(0, 0, 0)``; ``(0, -1, 0)``                  the sapling; coarse dirt
    ``(0, 0, -2)``; ``(0, 0, -1)``                 a block of redstone; the
                                                   feeder, toward south, lit
    ``(0, 0, 1)``                                  the receiver, a repeater
                                                   toward south, delay 2
    ``(1, 0, 2)``; ``(1, 0, 3)``                   a comparator toward east,
                                                   subtract; a repeater
                                                   toward north, delay 4
    ``(0, 0, 2..4)``, ``(1, 0, 4)``                dust to the late copy
    ``(2, 0, 2)``, ``(2, 0, 1)``, ``(3, 0, 2)``,   dust to the bank,
    ``(4, 0, 2)``, ``(4, 0, 1)``, ``(4, 1, 0)``,   climbing beside it
    ``(3, 2, 0)``, ``(4, 3, 0)``, ``(3, 4, 0)``,
    ``(4, 5, 0)``, ``(3, 6, 0)``
    ``(1, 0, 0)``                                  the base piston, plain,
                                                   pushing west
    ``(1, k, 0)``; ``(2, k, 0)``, k 1 to 6         the rams, crimson stem;
                                                   sticky pistons pushing
                                                   west
    ``(2, 0, 0)``, ``(3, 1, 0)``, ``(4, 0, 0)``    casing the dust powers
    ``(4, 2, 0)``, ``(3, 3, 0)``, ``(4, 4, 0)``,   glass, the climb's steps
    ``(3, 5, 0)``
    ``(1, 0, -1)``                                 glowstone
    ``(-4, 0..6, 0)``                              obsidian, the rack's end
    ``(-2..2, -1, -2..2)`` round the soil,         casing, the floor course
    ``(0..1, -1, 3..4)``, ``(3..4, -1, 0..2)``,
    ``(-3, -1, 0)``, ``(-4, -1, 0)``
    =============================================  ========================

    86 blocks in a box 9 by 10 by 7 with what is kept clear, ``(-4, -1,
    -2)`` to ``(4, 8, 4)``. Kept ``clear``: the rack, ``(-3..-1, 0..6,
    0)``; the 3 by 3 round the trunk in rows 1 to 8, the room a birch asks
    for; every cell its leaves may stand in; and rows 0 and 1 within 2 of
    the sapling, against flowers, one of which there gives the tree a bee
    nest one time in 20 (``TreeGrower.hasFlowers``). The row under those is
    floor in every cell, so it holds no flower and no pit at the planter's
    feet. **Growth**: the log in the sapling's cell, by its part; the log
    and leaves in the trunk's column and in the rack; leaves wherever else
    a birch hangs them. One **port**, ``plant``, by hand at the sapling
    from its stand ``(-1, -1, -1)``, under the leaves.

    **No strokes and no net are declared.** The pistons go out and come
    back on one pulse, so no still pose shows one out, and the switch is a
    log that is not there at rest: the scenarios' ``Expect``s are the
    proof, and what starts each piston is named not judged.

    **The light.** The glowstone gives 12 in the cell over the sapling,
    which wants 9 to grow, so it grows at night and under a roof, and no
    monster spawns in the farm.

    **The twin** (:meth:`twin`) is the receiver turned round: the trunk
    grows and nothing fires. It fails ``fells`` at ``out_0``.

    **Proof.** Written at ``run`` on stone alone, at all 256 hash classes
    and 16 seamed residues: ``proof="static"`` writes none, since the
    static checks judge neither what starts a piston nor a block of
    redstone, and with no cross-run no other casing is ``equivalent``.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: ``FROM_PALETTE``, ``None``, a
    Mix, a Material or anything that is no block (a ``TypeError``); text
    that does not parse (the parser's ``ValueError``); a block, property or
    value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), is no plain block, or carries no signal.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: The sapling, the port ``plant`` and the base log's cell; its soil.
    SAPLING = (0, 0, 0)
    SOIL = (0, -1, 0)
    #: The switch: the block of redstone, the feeder it lights, and the
    #: receiver on the trunk's other side.
    SOURCE = (0, 0, -2)
    FEEDER = (0, 0, -1)
    RECEIVER = (0, 0, 1)
    #: The pulse: the comparator, the repeater holding the late copy, and
    #: the dust that brings it the receiver's signal, the comparator's rear
    #: first.
    PULSE = (1, 0, 2)
    LATE = (1, 0, 3)
    LATE_LINE = ((0, 0, 2), (0, 0, 3), (0, 0, 4), (1, 0, 4))
    #: The dust from the comparator to the bank, the first cell beside it.
    BANK_LINE = ((2, 0, 2), (2, 0, 1), (3, 0, 2), (4, 0, 2), (4, 0, 1),
                 (4, 1, 0), (3, 2, 0), (4, 3, 0), (3, 4, 0), (4, 5, 0),
                 (3, 6, 0))
    #: The casing the line powers, which feeds the lowest pistons.
    FEEDS = ((2, 0, 0), (3, 1, 0), (4, 0, 0))
    #: The glass the line climbs by.
    STEPS = ((4, 2, 0), (3, 3, 0), (4, 4, 0), (3, 5, 0))
    #: The pistons by row, the base piston first; the rams of rows 1 to 6.
    PISTONS = ((1, 0, 0),) + tuple((2, k, 0) for k in range(1, 7))
    RAMS = tuple((1, k, 0) for k in range(1, 7))
    #: The lamp.
    LAMP = (1, 0, -1)
    #: The rack's three columns, rows 0 to 6, the one a trunk is pushed
    #: into first; the obsidian that ends it.
    RACK = tuple(tuple((across, k, 0) for k in range(7))
                 for across in (-1, -2, -3))
    WALL = tuple((-4, k, 0) for k in range(7))
    #: The trunk's column over the sapling, rows 1 to 7: a birch's logs up
    #: to row 6, and the leaf on its top up to row 7.
    TRUNK = tuple((0, k, 0) for k in range(1, 8))
    #: Every cell a birch here may hang a leaf in, rows 2 to 7.
    FOLIAGE = _foliage()
    #: The casing of the floor course.
    FLOOR = tuple(sorted(
        {(x, -1, z) for x in range(-2, 3) for z in range(-2, 3)
         if (x, z) != (0, 0)}
        | {(x, -1, z) for x in (0, 1) for z in (3, 4)}
        | {(x, -1, z) for x in (3, 4) for z in (0, 1, 2)}
        | {(-3, -1, 0), (-4, -1, 0)}))
    #: The floor block a player plants from, and the two cells over it.
    STAND = (-1, -1, -1)
    STAND_ROOM = ((-1, 0, -1), (-1, 1, -1))
    #: The farm's box, unplaced, what it keeps clear included.
    LOW = (-4, -1, -2)
    HIGH = (4, 8, 4)

    __slots__ = ("_casing", "_memo")

    def __init__(self, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a TreeFarm is immutable")

    def __delattr__(self, name):
        raise AttributeError("a TreeFarm is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "TreeFarm":
        return self

    def __deepcopy__(self, memo) -> "TreeFarm":
        return self

    def __reduce__(self):
        return _rebuilt, (self._casing,)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    def _key(self) -> tuple:
        casing = self._casing
        return casing.name, tuple(sorted(casing.properties.items()))

    def __eq__(self, other) -> bool:
        if not isinstance(other, TreeFarm):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((TreeFarm, self._key()))

    def __repr__(self) -> str:
        return f"<TreeFarm casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        parts, volume, grows = _layout(self._casing, twin)
        return Circuit(parts, name=name, volume=volume, grows=grows,
                       ports=[Port("plant", self.SAPLING, "west", HAND,
                                   stand=self.STAND)])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The farm, unplaced, named ``"tree farm"``: what a session places
        and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"tree farm, its
        receiver turned round"``: the repeater beyond the sapling facing
        it, so no trunk is ever heard."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """When a felling is seen, ``{measure: ticks}``, counted from the
        base log's ``Place``, whatever the trunk's height and the logs
        already in the rack: ``out`` 6, the arms out; ``stored`` 8, the
        base log in the rack; ``cut`` 12, the sapling's cell empty; and
        ``home`` 14, the top ram back: the delays added up, and what
        ``s4farm`` gave in every copy of every frame."""
        return MappingProxyType(dict(_FELLED))

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: :meth:`arithmetic`'s four at each of the three rounds of
        ``fells`` and of ``full``, and ``full``'s ``freed``, the restarted
        trunk's base log in the rack. ``grows`` measures nothing exactly,
        since when a tree grows is the level's random."""
        rounds = {f"{name}_{r}": ticks for r in range(_ROUNDS)
                  for name, ticks in _FELLED}
        return {"fells": dict(rounds),
                "full": {**rounds, "freed": dict(_FELLED)["stored"]}}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(fells, full, grows)``, in the
        cells of the unturned circuit -- the probe maps them through each
        frame -- each opening ``Snapshot("rest")``, ``Wake()`` and
        ``Unchanged("rest", name="at_rest")``. No other snapshot is taken
        and no leaf is read: two reads of one leaf would put its
        ``distance`` in the play table.

        ``fells``: trunks of 5, 7 and 6 set log by log from the top, the
        base log last, the first with the leaves of the bank's own plane.
        Each: the pistons out (``out_<r>``), the trunk in the rack's first
        column (``stored_<r>``), the sapling's cell empty (``cut_<r>``),
        the rams home (``home_<r>``), and all of it still so 40 on. The
        three trunks then stand in the rack; it is cleared, a sapling
        planted, and 40 on the farm is as it was at rest.

        ``full``: three trunks of 5, then one of 7, which stands: 40 on its
        rows 0 to 4 are where they were, its top two logs in the rack,
        every piston home and the line dark. The rack cleared, 20 on
        nothing has moved. The base log broken, and 40 on set again, the
        trunk is in the rack (``freed``) and the bank home.

        ``grows``: three times the sapling's cell given up to 400 random
        ticks, until the trunk stands in it, and 440 on the trunk's rows 0
        to 4 are in the rack, its column empty and the bank home, and a
        sapling is planted. No tree in 400 ticks has chance about 1 in
        10^25. Judged on its assertions, its trace the level's random."""
        return _fells(), _full(), _grows()

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(fells,)``, which it fails at
        ``out_0``."""
        return (_fells(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: ``tree_farm``,
        which must pass in every frame, its three scenarios handed
        together, frame by frame, so that no batch of a launch holds two
        ``grows``; and ``tree_farm_twin``, its twin, asked
        :meth:`twin_scenarios`, which must fail."""
        return (("tree_farm", self.circuit(), self.scenarios(), "pass"),
                ("tree_farm_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the farm asks of whoever keeps it, one sentence or two a
        line."""
        return "\n".join((
            "A birch farm: plant a birch sapling on the coarse dirt, and "
            "when the tree grows its own trunk switches the bank beside it, "
            "which pushes the whole trunk one block sideways into the rack in "
            "under a second and goes home.",
            "To plant, stand on the floor at the sapling's corner between "
            "the rack and the block of redstone, under the leaves, and put "
            "the sapling on the dirt. It is planted once as the farm is "
            "laid, and again by a later session that finds the spot empty. "
            "A few uses of bone meal grow it; left alone a tree takes about "
            "a quarter of an hour at the game's own random tick speed of "
            "3, and three times that at 1, by day or night, since the "
            "glowstone lights it.",
            "To harvest, take the logs out of the rack from its open sides. "
            "It holds three trunks, five to seven logs each.",
            "With the rack full the next tree stands and the bank comes "
            "home, though the top logs of one taller than the trunks stored "
            "still go in. To start it again take every log out of the "
            "rack, then break the standing trunk's lowest log and set a "
            "birch log back in its place; or fell the tree by hand.",
            "Keep flowers at least three blocks from the sapling: one "
            "nearer gives the tree a bee nest one time in twenty, and no "
            "piston moves a nest.",
            "The six crimson stems beside the trunk are the machine's: a "
            "tree grows beside logs and beside nothing else that is solid, "
            "so put no other block within one of the trunk, up to eight "
            "over the sapling.",
            "Leaves the bank does not break hang on, since its own stems "
            "are logs; they never stop the next tree, and may be cut. A "
            "broken leaf drops a sapling now and then.",
            "Before a second session over the farm pick up whatever lies "
            "in it, a loose sapling among it, or wait five minutes for it "
            "to vanish: the writer lays no machine over an item. What has "
            "grown, and the logs in the rack, it leaves as they stand.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Bone-meal the birch sapling or wait: the grown trunk jumps one "
            "block sideways into the rack; plant the next on the coarse dirt; "
            "after three trees take the logs from the rack, or the fourth "
            "stands until the rack is empty and its lowest log is broken "
            "and set back; keep flowers three blocks away, and pick up "
            "loose saplings before a second session.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The farm stood with its soil at ``(x, y, z)``, the level of the
        floor round it, unturned: ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The farm placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        soil: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


# -- the scenarios' steps ------------------------------------------------------


def _opening() -> list:
    """Every scenario's first three steps."""
    return [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest")]


def _expects(blocks: dict, name: str | None = None, within: int = 0) -> list:
    """An ``Expect`` a cell of ``blocks``, ``{cell: block id, or a mapping
    of properties}``, in their order, each within ``within``. ``name`` is
    the first one's, the one that waits: the rest are met on their first
    reading, which measures nothing."""
    found = []
    for index, (cell, want) in enumerate(blocks.items()):
        said = name if index == 0 else None
        if isinstance(want, str):
            found.append(Expect(cell, block=want, within=within, name=said))
        else:
            found.append(Expect(cell, want, within=within, name=said))
    return found


def _logs(cells) -> dict:
    return dict.fromkeys(cells, _BIRCH.log)


def _bank_home() -> dict:
    """Every ram in its cell, the top one first, and every piston in."""
    return {**dict.fromkeys(reversed(TreeFarm.RAMS), _RAM),
            **{cell: {"extended": "false"} for cell in TreeFarm.PISTONS}}


def _column_empty() -> dict:
    """The sapling's cell and the trunk's over it, empty."""
    return dict.fromkeys((TreeFarm.SAPLING, *TreeFarm.TRUNK[:-1]), _AIR)


def _stand(height: int, leaves: bool = False) -> list:
    """A trunk of ``height`` logs set from the top, its base log last, as
    the game's tree leaves it; where ``leaves``, the leaves of the bank's
    own plane that a push may meet set first."""
    steps = []
    if leaves:
        for up, reach in ((height, 1), (height - 1, 1), (height - 2, 2),
                          (height - 3, 2)):
            steps += [Place((x, up, 0), _LEAF) for x in range(-reach, 1)
                      if x or up == height]
    return steps + [Place((0, up, 0), _LOG)
                    for up in range(height - 1, -1, -1)]


def _fell(r: int, height: int, leaves: bool = False) -> list:
    """Round ``r``: a trunk of ``height`` stood, and what the bank makes of
    it."""
    f = TreeFarm
    stored = _logs(f.RACK[0][:height])
    return _stand(height, leaves) + [
        *_expects(dict.fromkeys(f.PISTONS, {"extended": "true"}),
                  f"out_{r}", _OUT_WITHIN),
        *_expects(stored, f"stored_{r}", _STORED_WITHIN),
        *_expects({f.SAPLING: _AIR}, f"cut_{r}", _HOME_WITHIN),
        *_expects({**_bank_home(), **_column_empty()}, f"home_{r}",
                  _HOME_WITHIN),
        Wait(_SETTLED),
        *_expects({**_bank_home(), **_column_empty(), **stored})]


def _clear_rack() -> list:
    return [Place(cell, _AIR) for column in TreeFarm.RACK for cell in column]


@lru_cache(maxsize=None)
def _fells() -> Scenario:
    f = TreeFarm
    steps = _opening()
    for r, height in enumerate(_HEIGHTS):
        steps += _fell(r, height, leaves=r == 0)
    # Three trunks deep to row 4; row 5 holds the last two trees', row 6
    # the second's alone, pushed once.
    steps += _expects(_logs(
        [cell for column in f.RACK for cell in column[:_SHORT]]
        + [f.RACK[0][5], f.RACK[1][5], f.RACK[0][6]]))
    steps += _clear_rack() + [Place(f.SAPLING, _SAPLING), Wait(_SETTLED),
                              Unchanged("rest", name="again")]
    return Scenario("fells", tuple(steps))


@lru_cache(maxsize=None)
def _full() -> Scenario:
    f = TreeFarm
    trunk = (f.SAPLING, *f.TRUNK[:_SHORT - 1])
    steps = _opening()
    for r in range(_ROUNDS):
        steps += _fell(r, _SHORT)
    steps += _stand(_TALL) + [
        Wait(_SETTLED),
        *_expects(_logs(trunk), "stands"),
        *_expects(_logs(f.RACK[0][_SHORT:_TALL])),
        *_expects(_bank_home()),
        Expect(f.BANK_LINE[0], {"power": "0"}, name="dark")]
    steps += _clear_rack() + [
        Wait(_WAITS),
        *_expects(_logs(trunk), "waits"),
        *_expects(_bank_home()),
        Place(f.SAPLING, _AIR), Wait(_SETTLED), Place(f.SAPLING, _LOG),
        *_expects(_logs(f.RACK[0][:_SHORT]), "freed", _STORED_WITHIN),
        Wait(_SETTLED),
        *_expects({**_bank_home(), **_column_empty()}, "restarted")]
    return Scenario("full", tuple(steps))


@lru_cache(maxsize=None)
def _grows() -> Scenario:
    f = TreeFarm
    steps = _opening()
    for r in range(_ROUNDS):
        steps += [
            Grow(f.SAPLING, f.SAPLING, _GROW, until=(f.SAPLING, _BIRCH.log)),
            Wait(_GROWN_AND_FELLED),
            *_expects(_logs(f.RACK[0][:_SHORT]), f"felled_{r}"),
            *_expects({**_column_empty(), **_bank_home()}),
            Place(f.SAPLING, _SAPLING), Wait(_REPLANTED)]
    steps += _expects(_logs(
        [cell for column in f.RACK for cell in column[:_SHORT]]), "racked")
    return Scenario("grows", tuple(steps))


def _rebuilt(casing) -> TreeFarm:
    """A farm rebuilt through its constructor, which is how one
    unpickles."""
    return TreeFarm(casing=casing)
