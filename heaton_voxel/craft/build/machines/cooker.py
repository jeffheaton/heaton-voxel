"""Cooker: hens over a hopper, a dispenser throwing their eggs into a run
of water, and lava over a slab that cooks what the eggs hatch once it has
grown.

Each rule here is a value, as every machine rule is: named by the material
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule ChickenCooker``) and
the writer (``Builder.machine``) read one description. One rule stands
here, :class:`ChickenCooker`, of the family ``cookers``, which answers the
catalog's request "chicken cooker".

**Where the design came from.** The egg-dispenser chicken cooker is a
standard mechanism players have built since 1.8 (the Minecraft Wiki's
"Tutorials/Chicken farming" names it; its cells are not taken from there).
This layout is the later track's group 14 design's (``later/group14/
DESIGN.md`` 4.1), drawn from the game's own ``Chicken``, ``ThrownEgg``,
``Entity.lavaHurt``, ``MinecartHopper``, ``HopperBlockEntity``,
``DispenserBlock`` and ``LavaFluid`` and its data files (javap and
``dispense_behavior/``, ``loot_table/entities/``, 26.4.1), and changed by
its development runs of 2026-12-23 (``farm1`` to ``farm6`` and the
review's ``rv1`` to ``rv3``; the cells ``rv3`` ran are
``later/group14/proto/cases/farm6.py``'s). No grid was consulted. Ours: the
hopper cart under the slab, the water run, the downward throw and the
clock.

**Why the cell is not the classic one.** Under a plain hopper the second
stack a burning hen drops is lost -- the meat reached the chest in 18 of 40
copies (``farm1``) -- while a hopper minecart, which acts every tick and
takes what lies on a slab over its rail, took both in 40 of 40. And an egg
thrown across the slab lifts any chick it hits into the lava (``farm5``: 32
of 32), so the eggs are thrown **down** into a one-wide run of water under
the dispenser, a source and its one flow, which carries what hatches south
onto the slab, dry, under the lava: a chick with no goals set in the flow
was on the slab 9 ticks later and cooked 401 ticks after, one cooked
chicken in the chest, in 256 of 256 (``farm6``).

**The water is the game's, never worked out here.** The flow is a
:meth:`~.parts.Part.stream` read from the captured table
(:mod:`.captured`), which the game settled from :meth:`ChickenCooker.
sources` -- a **trough**, the cooker's water and what bounds it, in the
cooker's own cells and states, with no redstone and no lava in it -- in the
family ``captures`` (``python tools/probe_machines.py --version 26.4.1
--family captures``). A unit is keyed by the layout digest of its sources
circuit, so a trough leaves the clock free to change without a new capture,
runs ten copies an execution where a layout holding dust would run 272, and
holds no lava whose fluid tick a wake would leave pending. Until the table
holds the trough's unit, :meth:`ChickenCooker.circuit` is refused by
``Part.stream`` in words that name that run, while
:meth:`ChickenCooker.sources` and :meth:`ChickenCooker.captures` build from
nothing captured.

**Every wake over the cooker settles 40 ticks.** A neighbor update makes
lava schedule its fluid tick, 30 ticks on in the overworld and 10 in the
nether, whether or not it then moves (``rv1``, ``rv3``), and a wake that
ends with a scheduled tick pending fails, so every scenario here opens
``Snapshot("rest")``, ``Wake(settle=40)``, ``Unchanged("rest")``.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts
from ...contents import Occupant
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Net, Port
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Grow,
    Holds,
    Plan,
    Present,
    Put,
    Scenario,
    Snapshot,
    Spawn,
    Stand,
    Unchanged,
    Wait,
    Wake,
)
from .stock import COOKED_CHICKEN, EGG, FEATHER, HEN

__all__ = ["ChickenCooker"]

#: The rule's name, as its refusals say it.
_RULE = "ChickenCooker"

#: The circuit's name, its twin's and its trough's.
_NAME = "chicken cooker"
_TWIN_NAME = "chicken cooker, its first repeater turned round"
_TROUGH_NAME = "chicken cooker, its trough"

#: The casing role of every casing cell (``casing.ROLES``).
_LINE = "line"

#: The blocks of the mechanism, never the caller's.
_GLASS = "minecraft:glass"
_SLAB = "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]"
_BLUE_ICE = "minecraft:blue_ice"
#: The casing the trough is laid in, whatever a cooker's own: its water is
#: the same over any casing the rule keeps, so one unit serves them all.
_STONE = "minecraft:stone"

#: The entity type of a dropped item, by its bare name, which the plan's
#: ``leaves`` takes as the game's (``iteminfo.check_entity``).
_ITEM_ENTITY = "item"

#: A chicken's saved lay timer, the one save key a step here reads: the
#: game draws it afresh, 6000 to 11999, at every lay (``Chicken.aiStep``).
_LAY_KEY = "EggLayTime"

#: Every wake's settle, game ticks: more than lava's fluid tick, 30 ticks
#: after a neighbor update in the overworld and 10 in the nether.
_SETTLE = 40

#: How many eggs a signal scenario feeds, and how many stacks of them
#: ``brood`` loads.
_EGGS = 16
_STACKS = 9

#: The windows and waits of the scenarios (DESIGN.md 4.1).
_FIRE_WITHIN = 60
_FEED_WITHIN = 400
_AFTER = 60
_LAY_WITHIN = 200
_LAID_AFTER = 100
_ON_SLAB_WITHIN = 300
_GONE_WITHIN = 500
_COOKED_AFTER = 100
_HATCH_WAIT = 2000
_BROOD_WITHIN = 4000
_GROW_WAIT = 24200
_BROOD_COOKED_AFTER = 400
_BOXED_TICKS = 600

#: The chick ``cooks`` spawns, ticks from grown: it is on the slab long
#: before it grows into the lava.
_CHICK_AGE = -400

#: What the game gave, game ticks after the put, in every copy of every
#: frame: the dispenser armed, the hen hopper empty and the dispenser
#: empty. ``fires``' three are the review's ``rv3`` (32 copies a frame,
#: ``--quick``), and both scenarios' are the design's run G-D3 (one launch,
#: one repeat, 272 copies a frame at every class and residue, 2026-12-23),
#: development runs both, and the family's run (``fixtures/machines/
#: cookers.json``, 2,720 copies a frame) gave the same in every copy.
_MEASURED = {"fires": {"first_fire": 5, "fed": 179, "thrown": 189},
             "loaded": {"first_fire": 4, "thrown": 188}}

#: Why a casing that carries no signal is refused.
_NOT_A_CONDUCTOR = (
    "it carries no signal, and the clock's comparator powers the block it "
    "faces, which its first repeater reads, and the dust on the block over "
    "the source powers that block, which fires the dispenser beside it")
#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and the run's source stands on "
    "the casing: the game turns a water source over such a block into a "
    "bubble column (LiquidBlock.tryScheduleBubbleBlockColumn, "
    "BubbleColumnBlock.updateColumn)")
#: Why a casing whose collision does not close every face is refused.
_NOT_A_FLOOR = (
    "its collision shape does not close every face, and the casing under the "
    "flow is the floor the run carries the hatchlings along onto the slab: "
    "on a floor lower than a whole block the step up onto the bottom slab is "
    "more than the 0.6 a mob steps up unasked (on mud, 14/16 high, 0.625), "
    "and the trough the game settled was laid on stone")
#: Why blue ice is refused.
_BED_BRITTLE = (
    "blue ice turns water horizontally beside it to brittle ice "
    "(LiquidBlock.shouldSpreadLiquid, 26.4.1); the cooker's own casing "
    "touches its run only from under and over, so the run would stand, but "
    "the world's water beside a casing cell would turn, and a run on a floor "
    "of ice is one no run has tried: it is kept out as ItemStream keeps it")


@lru_cache(maxsize=None)
def _unit() -> str:
    """The captured unit the flow names: the layout digest of the trough
    on stone (:meth:`ChickenCooker.sources`), built from nothing
    captured."""
    return _trough(_casing_state(_STONE)).layout_digest()


def _casing_state(casing) -> BlockState:
    return _kept_casing(casing)


def _kept_casing(casing) -> BlockState:
    """``casing`` as the cooker keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which every
    casing cell plays, then to the cooker's own rows, each in its own
    words: that it conducts, no block of either bubble column tag, a
    collision that closes every face, and not blue ice."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its clock's dust and diodes stand on",
                probe=ChickenCooker.X)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_RAISES_A_COLUMN}")
    if facts(written.name, written.properties).collision != FULL_FACES:
        raise NBTError(f"{_RULE} refuses casing={written}: {_NOT_A_FLOOR}")
    if written.name == _BLUE_ICE:
        raise NBTError(f"{_RULE} refuses casing={written}: {_BED_BRITTLE}")
    return kept


def _trough_parts(casing: BlockState, flow) -> list:
    """The trough's parts in the cooker's own cells: the source, the flow
    (``flow``, a part, or None to leave its cell out), the slab, the glass
    on both sides of the three and at each end, the casing under the source
    and the flow, and over them the block B and the dispenser."""
    c = ChickenCooker
    parts = [Part.water(c.SOURCE)]
    if flow is not None:
        parts.append(flow)
    parts.append(Part.block(c.SLAB, _SLAB))
    for out in (c.SOURCE[2], c.FLOW[2], c.SLAB[2]):
        parts.append(Part.block((1, 2, out), _GLASS))
        parts.append(Part.block((3, 2, out), _GLASS))
    parts.append(Part.block((2, 2, -1), _GLASS))
    parts.append(Part.block((2, 2, 3), _GLASS))
    for cell in ((2, 1, 0), (2, 1, 1)):
        parts.append(Part.block(cell, casing, casing=_LINE))
    parts.append(Part.block(c.B, casing, casing=_LINE))
    parts.append(Part.dispenser(c.DISPENSER, firing="down"))
    return parts


def _trough(casing: BlockState) -> Circuit:
    """The trough as a player lays it, its flow's cell left air, a ``flow``
    of its volume: what the family ``captures`` settles."""
    return Circuit(_trough_parts(casing, None), name=_TROUGH_NAME,
                   volume={ChickenCooker.FLOW: "flow"})


def _layout(casing: BlockState, twin: bool) -> tuple:
    """The parts and volume of :class:`ChickenCooker`'s table on
    ``casing``, its first repeater turned round where ``twin``."""
    c = ChickenCooker
    flow = Part.stream(c.FLOW, unit=_unit(), cell=c.FLOW)
    parts = _trough_parts(casing, flow)

    def glass(cell):
        parts.append(Part.block(cell, _GLASS))

    def course(cell):
        parts.append(Part.block(cell, casing, casing=_LINE))

    # up 0: the hopper under the rail, into the chest.
    parts.append(Part.hopper(c.HOPPER, into="east"))
    parts.append(Part.chest(c.CHEST, front="south"))
    # up 1: the bin, a hopper cart on one rail, walled round; glass over
    # the chest, which a block that conducts would shut.
    parts.append(Part.rail(c.BIN, ("north", "south")))
    parts.append(Part.cart(c.BIN, kind="hopper"))
    course((1, 1, 2))
    course((2, 1, 3))
    glass((3, 1, 2))
    # up 2: what the clock's dust and its first repeater stand on.
    for cell in ((0, 2, 0), (0, 2, -1), (1, 2, -1)):
        course(cell)
    # up 3: the clock, the lava and its glass.
    course(c.X)
    parts.append(Part.comparator(c.COMPARATOR, toward="west",
                                 mode="subtract"))
    parts.append(Part.repeater(c.R1, toward="south" if twin else "north"))
    parts.append(Part.repeater(c.RS, toward="south"))
    for cell in c.DUST[:3]:
        parts.append(Part.dust(cell))
    parts.append(Part.lava(c.LAVA))
    for cell in ((1, 3, 2), (3, 3, 2), (2, 3, 3)):
        glass(cell)
    # up 4: the hen hopper over the dispenser, the dust on B, glass over
    # the lava.
    parts.append(Part.hopper(c.HEN_HOPPER, into="down"))
    parts.append(Part.dust(c.DUST[3]))
    glass((2, 4, 2))
    # up 5: glass round the hen cell, open above.
    for cell in ((1, 5, 1), (3, 5, 1), (2, 5, 0), (2, 5, 2)):
        glass(cell)
    volume = {c.HEN_CELL: "clear"}
    for cell in c.CHEST_ROOM:
        volume[cell] = "clear"
    return parts, volume


class ChickenCooker:
    """Hens in a hopper's bowl, a dispenser under it throwing their eggs
    down into a run of water that carries what hatches onto a slab under
    lava, and a hopper cart under the slab gathering the drops into a
    chest: the catalog's "chicken cooker". Fixed size, no tiling.

    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives: every casing cell plays the role ``line``. The
    glass, the slab, the water, the lava, the dispenser, the hoppers, the
    rail, the cart and the chest are the mechanism's, never the caller's.

    **The mechanism.** Hens stand in the hen hopper's bowl; an egg a hen
    lays goes down into the dispenser. The comparator, subtracting, reads
    the dispenser and feeds the block X; the repeater R1 reads X and feeds
    the dust; the repeater Rs reads the dust back into the comparator's
    side, so the ring beats for as long as the dispenser holds anything, an
    egg each 12 ticks (a plain loop would stay on and jam at two eggs). The
    dust climbs onto the block B, which powers the dispenser beside it, and
    the dust on B, which takes one connection, points into the hen hopper
    and locks it while it is on. The egg breaks on the casing under the
    flow, and a chick it hatches, one throw in eight, is pushed by the
    source and its one flow south onto the slab, dry, under the lava. A
    chick grows up in 24,000 ticks, meets the lava and burns; the cart
    takes the drops through the slab, and the hopper under its rail
    empties it into the chest. The dispenser is the flow's ceiling and the
    lava's north wall; B is the source's ceiling, so it never freezes. The
    lava is diagonal to the flow, never beside it.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``; nothing is written at ``up=-1``:

    ===========================================  ==========================
    cells                                        part
    ===========================================  ==========================
    ``(2, 0, 2)``; ``(3, 0, 2)``                 a hopper into east; the
                                                 chest, its front south
    ``(2, 1, 2)``                                a rail north and south and
                                                 a hopper cart on it, a bin
    ``(1, 1, 2)``, ``(2, 1, 3)``; ``(3, 1, 2)``  casing round the rail;
                                                 glass over the chest
    ``(2, 1, 0)``, ``(2, 1, 1)``                 casing under the water
    ``(2, 2, 0)``; ``(2, 2, 1)``; ``(2, 2, 2)``  the source; the flow
                                                 (``Part.stream``); a bottom
                                                 smooth stone slab
    ``(1, 2, 0..2)``, ``(3, 2, 0..2)``,          glass round the run
    ``(2, 2, -1)``, ``(2, 2, 3)``
    ``(0, 2, 0)``, ``(0, 2, -1)``,               casing under R1 and the
    ``(1, 2, -1)``                               dust
    ``(0, 3, -1)``, ``(1, 3, -1)``,              dust
    ``(2, 3, -1)``, ``(2, 4, 0)``
    ``(0, 3, 0)``; ``(1, 3, 0)``                 R1 toward north; Rs toward
                                                 south, into the
                                                 comparator's side
    ``(2, 3, 0)``; ``(0, 3, 1)``                 casing B, over the source;
                                                 casing X
    ``(1, 3, 1)``                                the comparator toward west,
                                                 subtracting
    ``(2, 3, 1)``                                the dispenser, firing down
    ``(2, 3, 2)``                                lava (``Part.lava``)
    ``(1, 3, 2)``, ``(3, 3, 2)``,                glass round the lava
    ``(2, 3, 3)``, ``(2, 4, 2)``
    ``(2, 4, 1)``                                the hen hopper, into down
    ``(1, 5, 1)``, ``(3, 5, 1)``,                glass round the hen cell
    ``(2, 5, 0)``, ``(2, 5, 2)``                 ``(2, 5, 1)``, open above
    ===========================================  ==========================

    42 blocks and the cart in a box 4 by 6 by 5, ``(0, 0, -1)`` to ``(3, 5,
    3)``. Kept ``clear``: the hen cell, and the two cells over the chest's
    stand. Glass is glass whatever the casing. **Ports.** ``hens``,
    ``entity_in``, on the hen hopper's cell, met from above through the
    hen cell -- a port names a cell that holds a block of its circuit;
    ``chest``, by hand from its stand ``(3, -1, 3)`` south of it.
    **Pens.** The owner's chickens may stand in the hen cell and its
    hopper's, the two water cells and the slab's. **Nets.** ``clock``, the
    comparator to the dispenser, a signal through a comparator reading a
    container, which the static checks do not judge; ``eggs``, items, the
    hen hopper to the dispenser; ``drops``, items, the hopper under the
    rail to the chest, the cart that feeds it play. **Needs.** ``("box",
    (2, 3, 2))``, the lava's (``Circuit.needs``). **Block entities**: the
    dispenser, both hoppers, the chest and the cart empty, the comparator
    at 0.

    **The twin** (:meth:`twin`) is R1 turned round, toward south: the ring
    never closes and nothing is thrown. No static check refuses it; it
    fails ``fires`` at ``first_fire``. Its water is the rule's, so it names
    the rule's captured unit.

    **Proof.** It holds dust, so its signal scenarios run at all 256 hash
    classes and 16 seamed residues, and the scenarios its mobs need run as
    declared stages (:meth:`stages`) at ten copies a frame: written at
    ``run, staged`` alone, ``proof="static"`` writing none, and with no
    cross-run no other casing ``equivalent``.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`) or is no plain block, one that carries
    no signal, a block of either bubble column tag, one whose collision
    does not close every face (mud among them), and blue ice.

    Immutable and hashable: equal to another when its casing is. A copy is
    the value itself, and a pickle rebuilds it through its constructor.
    """

    #: The hen cell, open above, where the owner's hens come in.
    HEN_CELL = (2, 5, 1)
    #: The hen hopper, into the dispenser: the port ``hens``.
    HEN_HOPPER = (2, 4, 1)
    #: The dispenser, firing down into the flow.
    DISPENSER = (2, 3, 1)
    #: The clock: the comparator, the block it feeds, R1 and Rs, and the
    #: block B the dust climbs onto, which powers the dispenser.
    COMPARATOR = (1, 3, 1)
    X = (0, 3, 1)
    R1 = (0, 3, 0)
    RS = (1, 3, 0)
    B = (2, 3, 0)
    #: The four dust, the last on B.
    DUST = ((0, 3, -1), (1, 3, -1), (2, 3, -1), (2, 4, 0))
    #: The run: the source, its one flow, and the slab under the lava.
    SOURCE = (2, 2, 0)
    FLOW = (2, 2, 1)
    SLAB = (2, 2, 2)
    #: The lava, over the slab.
    LAVA = (2, 3, 2)
    #: The bin's rail and cart; the hopper under it; the chest.
    BIN = (2, 1, 2)
    HOPPER = (2, 0, 2)
    CHEST = (3, 0, 2)
    #: The floor block a player stands on to open the chest, south of it,
    #: and the two cells over it kept clear.
    CHEST_STAND = (3, -1, 3)
    CHEST_ROOM = ((3, 0, 3), (3, 1, 3))
    #: The cooker's box, unplaced: where nothing is left at the end.
    LOW = (0, 0, -1)
    HIGH = (3, 5, 3)

    __slots__ = ("_casing", "_memo")

    def __init__(self, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a ChickenCooker is immutable")

    def __delattr__(self, name):
        raise AttributeError("a ChickenCooker is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "ChickenCooker":
        return self

    def __deepcopy__(self, memo) -> "ChickenCooker":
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
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, ChickenCooker):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((ChickenCooker, self._key()))

    def __repr__(self) -> str:
        return f"<ChickenCooker casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        parts, volume = _layout(self._casing, twin)
        c = ChickenCooker
        return Circuit(
            parts, name=name,
            ports=[Port("hens", c.HEN_HOPPER, "up", "entity_in"),
                   Port("chest", c.CHEST, "south", HAND,
                        stand=c.CHEST_STAND)],
            nets=[Net("clock", (c.COMPARATOR,), (c.DISPENSER,)),
                  Net("eggs", (c.HEN_HOPPER,), (c.DISPENSER,),
                      kind="items"),
                  Net("drops", (c.HOPPER,), (c.CHEST,), kind="items")],
            volume=volume,
            pens={cell: HEN for cell in (c.HEN_CELL, c.HEN_HOPPER, c.SOURCE,
                                         c.FLOW, c.SLAB)})

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The cooker, unplaced, named ``"chicken cooker"``: what a session
        places and what the game runs (:meth:`cases`). Its flow is read
        from the captured table, so it is refused, naming the run that
        settles it, until the table holds the trough's unit."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"chicken cooker, its
        first repeater turned round"``: R1 toward south, the rule's water
        and its captured unit."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    @classmethod
    def sources(cls) -> Circuit:
        """The trough, named ``"chicken cooker, its trough"``: the cooker's
        water and what bounds it, in its own cells and states, on stone --
        the source, the flow's cell left air (a ``flow`` of its volume), the
        slab, the glass on both sides of the three and at each end, the
        casing under the source and the flow, and over them B and the
        dispenser -- and no lava, cart, dust or diode. It names nothing
        captured, so it builds with any table. The game settles it in the
        family ``captures`` (:meth:`captures`). A classmethod, since the
        trough is the same whatever a cooker's casing."""
        return _trough(_casing_state(_STONE))

    @classmethod
    def capture_scenario(cls) -> Scenario:
        """The scenario the family ``captures`` asks the trough: a wake
        that settles 40 ticks and changes exactly one cell, the flow made;
        a snapshot ``settled``; a second wake of 40; and the snapshot again
        (``rewoken``), since what the game settled is at rest."""
        return _capture()

    @classmethod
    def captures(cls) -> tuple:
        """What the family ``captures`` runs, each ``(case id, sources
        circuit, scenarios, expect)``: ``chicken_cooker_capture``, the
        trough (:meth:`sources`), asked :meth:`capture_scenario` and to
        pass. A classmethod, since no catalog sample builds the instance:
        the probe asks it of the class."""
        return (("chicken_cooker_capture", cls.sources(), (_capture(),),
                 "pass"),)

    @classmethod
    def unit(cls) -> str:
        """The captured unit the flow names, the rule's and the twin's: the
        layout digest of :meth:`sources`."""
        return _unit()

    # -- what the game is asked ----------------------------------------------

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """What the game gave, ``{scenario: {measure: ticks}}``, counted
        from the put: ``fires``' ``first_fire`` 5, ``fed`` 179 and
        ``thrown`` 189, and ``loaded``'s ``first_fire`` 4 and ``thrown``
        188, in every copy of every frame of the design's development run
        G-D3 (272 copies a frame), ``fires``' as the review's ``rv3`` gave
        them before it; the family's run repeats them."""
        return MappingProxyType({
            name: MappingProxyType(dict(found))
            for name, found in _MEASURED.items()})

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: :meth:`arithmetic`'s, for the rule's casing alone."""
        return {name: dict(found) for name, found in _MEASURED.items()}

    def stages(self) -> dict:
        """The scenarios its mobs need, each declared a stage, ``{name:
        (the steps its mobs stand for, ...)}``: ``lays`` stands for a hen's
        egg put in the hen hopper, which ``fires`` runs at every class;
        ``cooks``, ``brood`` and ``boxed`` stand for nothing -- ``brood``'s
        own puts into the dispenser are ``loaded``'s, by cell and item."""
        return {"lays": (Put(self.HEN_HOPPER, EGG, 1),), "cooks": (),
                "brood": (), "boxed": ()}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(fires,
        loaded, lays, cooks, brood, boxed)``, each opening
        ``Snapshot("rest")``, ``Wake(settle=40)`` and ``Unchanged("rest",
        name="at_rest")`` (the module docstring).

        ``fires``, signal: 16 eggs put in the hen hopper; the dispenser
        armed within 60 (``first_fire``); the hen hopper empty within 400
        of the put (``fed``), then the dispenser (``thrown``), whose window
        counts from the put too, so it is met only once the hopper has run
        dry; a ``Wait(60)``; the dispenser disarmed, the comparator off, the
        dispenser and the hen hopper empty; ``Unchanged("rest")``.
        ``loaded``, signal: the same with the 16 eggs put in the dispenser.
        Neither plans its hatchlings, about two a copy, which change no
        block and which no step reads.

        ``lays``, a stage: a hen spawned with no goals in the hen cell,
        laying in 1 tick; the dispenser armed within 200 (``fired``); 100
        on, the dispenser and the hen hopper empty and the dispenser
        disarmed, and the hen there, its lay timer drawn again, 5,000 to
        12,000. ``cooks``, a stage: a chick 400 ticks from grown spawned
        with no goals in the flow; on the slab within 300 (``on_slab``); no
        chicken left in the box within 500 (``gone``); 100 on, one cooked
        chicken and 0 to 2 feathers in the chest. ``brood``, a stage: nine
        stacks of 16 eggs in the dispenser; 2,000 on, every egg thrown
        (within 4,000 of the puts) and a chick on the slab; 24,200 on, no
        chicken left; 400 on, a cooked chicken in the chest at least.
        ``boxed``, a stage: a player stood in the hen cell, the lava given
        a random tick a tick for 600, and nothing changed. The three with a
        chicken let the sweep find chickens, eggs and items."""
        return (_fires(), _loaded(), _lays(), _cooks(), _brood(), _boxed())

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(fires,)``, which it fails at
        ``first_fire``."""
        return (_fires(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``chicken_cooker``, which must pass in every frame; and
        ``chicken_cooker_twin``, its twin, asked :meth:`twin_scenarios`,
        which must fail."""
        return (("chicken_cooker", self.circuit(), self.scenarios(), "pass"),
                ("chicken_cooker_twin", self.twin(), self.twin_scenarios(),
                 "fail"))

    def describe(self) -> str:
        """What the cooker asks of whoever keeps it, one sentence a line."""
        return "\n".join((
            "A chicken cooker: hens stand in the hopper at the top, an egg "
            "they lay goes into the dispenser under it, which throws it "
            "down into the run of water, and what hatches is carried onto "
            "the slab under the lava, where it grows up in twenty minutes, "
            "burns, and drops cooked chicken into the chest through the "
            "hopper cart under the slab.",
            "Bring hens in from above into the glass cell over the hopper, "
            "or drop eggs in there; a brown or a blue egg is thrown and "
            "hatches as a white one is.",
            "Breed the hens by hand with seeds to keep the flock; a chick "
            "takes twenty minutes to grow, and only a grown chicken drops "
            "meat.",
            "The dispenser throws an egg each 12 ticks while it holds any, "
            "and the hopper over it is locked while it throws.",
            "The lava is real and boxed in glass: breaking a wall lets it "
            "out, and nothing that lava lights may stand within three "
            "blocks of it.",
            "Open the chest from the floor south of it. The cart under the "
            "slab is the machine's: leave it on its rail.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            "Bring hens into the glass cell on top, or drop eggs in there: "
            "every egg is thrown into the water, what hatches grows up "
            "under the lava in twenty minutes, and the cooked chicken comes "
            "out in the chest; never break the glass round the lava.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The cooker stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The cooker placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


def _opening() -> tuple:
    """Every scenario's first three steps: a wake long enough for lava's
    fluid tick."""
    return (Snapshot("rest"), Wake(settle=_SETTLE),
            Unchanged("rest", name="at_rest"))


def _chickens() -> Plan:
    """The plan of a scenario with a chicken in it: the sweep may find
    chickens, thrown eggs and dropped items."""
    return Plan(leaves=(HEN, EGG, _ITEM_ENTITY))


def _off(*, hopper: bool) -> tuple:
    c = ChickenCooker
    found = (Expect(c.DISPENSER, {"triggered": "false"}, name="disarmed"),
             Expect(c.COMPARATOR, {"powered": "false"}, name="comparator_off"),
             Holds(c.DISPENSER, EGG, 0, name="dispenser_empty"))
    if hopper:
        found += (Holds(c.HEN_HOPPER, EGG, 0, name="hen_empty"),)
    return found


@lru_cache(maxsize=None)
def _fires() -> Scenario:
    c = ChickenCooker
    return Scenario("fires", _opening() + (
        Put(c.HEN_HOPPER, EGG, _EGGS),
        Expect(c.DISPENSER, {"triggered": "true"}, within=_FIRE_WITHIN,
               name="first_fire"),
        Holds(c.HEN_HOPPER, EGG, 0, within=_FEED_WITHIN, name="fed"),
        Holds(c.DISPENSER, EGG, 0, within=_FEED_WITHIN, name="thrown"),
        Wait(_AFTER),
    ) + _off(hopper=True) + (Unchanged("rest", name="rest_again"),))


@lru_cache(maxsize=None)
def _loaded() -> Scenario:
    c = ChickenCooker
    return Scenario("loaded", _opening() + (
        Put(c.DISPENSER, EGG, _EGGS),
        Expect(c.DISPENSER, {"triggered": "true"}, within=_FIRE_WITHIN,
               name="first_fire"),
        Holds(c.DISPENSER, EGG, 0, within=_FEED_WITHIN, name="thrown"),
        Wait(_AFTER),
    ) + _off(hopper=False) + (Unchanged("rest", name="rest_again"),))


@lru_cache(maxsize=None)
def _lays() -> Scenario:
    c = ChickenCooker
    return Scenario("lays", _opening() + (
        Spawn("hen", c.HEN_CELL, Occupant.chicken(lays_in=1).summon(),
              free_will=False),
        Expect(c.DISPENSER, {"triggered": "true"}, within=_LAY_WITHIN,
               name="fired"),
        Wait(_LAID_AFTER),
        Holds(c.DISPENSER, EGG, 0, name="thrown"),
        Holds(c.HEN_HOPPER, EGG, 0, name="fed"),
        Expect(c.DISPENSER, {"triggered": "false"}, name="disarmed"),
        Present(HEN, c.HEN_HOPPER, c.HEN_CELL,
                {"nbt": {_LAY_KEY: {"at_least": 5000, "at_most": 12000}}},
                count=1, name="laid_again"),
    ), plan=_chickens())


@lru_cache(maxsize=None)
def _cooks() -> Scenario:
    c = ChickenCooker
    return Scenario("cooks", _opening() + (
        Spawn("chick", c.FLOW, Occupant.chicken(age=_CHICK_AGE).summon(),
              free_will=False),
        Present(HEN, c.SLAB, c.SLAB, {"key": "spawned:chick"}, count=1,
                within=_ON_SLAB_WITHIN, name="on_slab"),
        Present(HEN, c.LOW, c.HIGH, count=0, within=_GONE_WITHIN,
                name="gone"),
        Wait(_COOKED_AFTER),
        Holds(c.CHEST, COOKED_CHICKEN, 1, name="cooked"),
        Holds(c.CHEST, FEATHER, at_least=0, at_most=2, name="feathers"),
    ), plan=_chickens())


@lru_cache(maxsize=None)
def _brood() -> Scenario:
    c = ChickenCooker
    puts = tuple(Put(c.DISPENSER, EGG, _EGGS, slot=slot)
                 for slot in range(_STACKS))
    return Scenario("brood", _opening() + puts + (
        Wait(_HATCH_WAIT),
        Holds(c.DISPENSER, EGG, 0, within=_BROOD_WITHIN, name="thrown"),
        Present(HEN, c.SLAB, c.SLAB, {"baby": True}, at_least=1,
                name="hatched"),
        Wait(_GROW_WAIT),
        Present(HEN, c.LOW, c.HIGH, count=0, name="gone"),
        Wait(_BROOD_COOKED_AFTER),
        Holds(c.CHEST, COOKED_CHICKEN, at_least=1, name="cooked"),
    ), plan=_chickens())


@lru_cache(maxsize=None)
def _boxed() -> Scenario:
    c = ChickenCooker
    return Scenario("boxed", (Stand(c.HEN_CELL),) + _opening() + (
        Grow(c.LAVA, c.LAVA, _BOXED_TICKS),
        Wait(_BOXED_TICKS),
        Unchanged("rest", name="held"),
    ))


@lru_cache(maxsize=None)
def _capture() -> Scenario:
    """The family ``captures``' scenario
    (:meth:`ChickenCooker.capture_scenario`)."""
    return Scenario("capture", (
        Wake(settle=_SETTLE, changes=1),
        Snapshot("settled"), Wake(settle=_SETTLE),
        Unchanged("settled", name="rewoken")))


def _rebuilt(casing) -> ChickenCooker:
    """A cooker rebuilt through its constructor, which is how one
    unpickles."""
    return ChickenCooker(casing=casing)
