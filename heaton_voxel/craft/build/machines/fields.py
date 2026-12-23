"""Fields: a bed of ripe crops the water harvests at one lever's pull.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is
asked, so the probe (``tools/probe_machines.py --rule WaterHarvestField``)
and the writer (``Builder.machine``) read one description. One rule stands
here, :class:`WaterHarvestField`, of the family ``fields``, which answers
the catalog's request "wheat, carrot, potato by water".

**Where the design came from.** A field flooded from one edge so that the
water breaks every crop and carries the drops to a row of hoppers is common
knowledge of the game. This layout is the later track's group 13 design's
(``later/group13/DESIGN.md`` 4.2), drawn from the game's own
``DispenserBlock``, ``BucketItem``, ``LiquidBlock``, ``FlowingFluid``,
``FarmlandBlock``, ``CropBlock`` and ``HopperBlockEntity`` and its data
files (javap and ``dispense_behavior/``, ``loot_table/blocks/`` and
``tags/block/``, 26.4.1), and changed by its development runs of
2026-12-22 (``later/group13/proto/cases/field.py``, the layout that ran,
and the review's ``final.py``, the same cells). No grid was consulted.

**Why it works.** The lever gives the dust beside it 15 and each dust one
less a cell, 15 down to 8; each dust powers the casing under it, and that
the dispenser beside it, so a dispenser is powered exactly while its own
dust is, hears of its last change from the casing, and all eight fire in
one tick, 4 ticks after the pull (``DispenserBlock.neighborChanged``). A
water bucket fired lays a source in front of it and breaks what stood
there with its drops; an empty bucket fired takes a source back
(``dispense_behavior/filled_bucket.json`` and ``empty_bucket.json``). The
eight sources land in row 0, the water runs 7 cells, levels 7 to 1 over
rows 1 to 7, a cell every 5 ticks, and stops (``WaterFluid.getDropOff``,
``getTickDelay``); it breaks every crop it enters with its drops (the
game's ``washed_away_by_fluids`` names wheat, carrots, potatoes and
beetroots, and not farmland, a hopper, a dispenser or glass), and pushes
what dropped onto the hoppers, which stand a sixteenth over the farmland,
so a floating item clears their rim. Nothing in the bed has two sources
beside it but a source, so with the game's source conversion on or off it
is one bed. The second firing takes all eight sources in one block-tick
phase, before any fluid tick, so none is made again, and the bed is dry 44
ticks later. Farmland under water stays farmland, and the two sources that
keep it moist (``FarmlandBlock.isNearWater``, 4 across at its level) stand
in the side strips, each under a cell of the side wall.

**Its walls are two high, the south wall one.** A drop is thrown: popped
within a quarter block of its cell's center, given 0.2 up and up to 0.1
across, and in water it rises (``Block.popResource``, ``ItemEntity``). In
the design's ``field1`` 22 of 32 fields between side walls one high lost an
item over a wall; between walls two high 10,416 fields over three runs
harvested 666,624 crops and lost none. The south wall stands over the
hoppers, 1.1 blocks from the nearest crop, and is the way in: the glass
step, the wall, down onto the hoppers, onto the bed -- never a drop onto
farmland, which a landing body tramples (``FarmlandBlock.fallOn``).

**The light a crop asks is open sky, by choice.** A crop asks raw
brightness 8 at its own cell before its soil (``CropBlock.canSurvive``,
``hasSufficientLight``): the larger of the sky light and the block light
there, nothing taken off for the hour, so open sky counts at night, and so
would a lamp under a roof -- the game would keep a crop at block light 8.
This rule lays no lamp, so what it asks is open sky: each of its 64 crops
needs ``("light", cell)`` (``Circuit.needs``), which the writer judges by
every cell over the crop to the world's top empty, stricter than the game.

**Its cases take turns.** A case's five executions start in one batch, and
1,360 fields draining in one tick are 76,160 fluid ticks a step, past the
65,536 a level runs (``ServerLevel.MAX_SCHEDULED_TICKS_PER_TICK``), which
the driver reports as overdue (the design's ``field2``). A scenario that
sets the clock stands alone in its batch, and one that awaits it has its
executions run one at a time, so each scenario opens ``SetTime(6000)``,
``AwaitClock(6000, 0)``, the wait met at once: 15,232 fluid ticks a step,
which ``field3`` and the review's ``rfield1`` ran clean. Nothing of the
field reads the hour.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...contents import Stack
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Net, Port
from .parts import CROPS, Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import (
    AwaitClock,
    Expect,
    Holds,
    Lying,
    Plan,
    Scenario,
    SetTime,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from .stock import (
    BUCKET,
    CARROT,
    POISONOUS_POTATO,
    POTATO,
    WATER_BUCKET,
    WHEAT,
    WHEAT_SEEDS,
)

__all__ = ["WaterHarvestField"]

#: The rule's name, as its refusals say it.
_RULE = "WaterHarvestField"

#: The circuit's name, and its twin's.
_NAME = "water harvest field"
_TWIN_NAME = "water harvest field, its dispensers holding empty buckets"

#: The casing role of every casing cell (``casing.ROLES``).
_LINE = "line"

_GLASS = "minecraft:glass"
_AIR = "minecraft:air"
_WATER = "minecraft:water"
_FARMLAND = "minecraft:farmland"
_BLUE_ICE = "minecraft:blue_ice"
#: The bed's soil, moist: what the two sources beside it keep it at.
_MOIST = "minecraft:farmland[moisture=7]"

#: The bed's width across and its rows out.
_WIDE = 8
_ROWS = 8

#: The plants the game runs, the catalog's samples, each with what its
#: chest is read holding after the harvest, ``(item, count, at_least,
#: at_most, name)``: ripe wheat drops one wheat and 1 to 4 seeds, carrots
#: and potatoes 2 to 5 of their item, a potato plant one poisonous potato in
#: fifty (``loot_table/blocks/``, 26.4.1). Beetroots, a farmland crop the
#: water breaks too, are written at ``proof="static"`` and never run.
_SAMPLES = {
    "minecraft:wheat": (
        (WHEAT, _WIDE * _ROWS, None, None, "crop"),
        (WHEAT_SEEDS, None, _WIDE * _ROWS, 4 * _WIDE * _ROWS, "seeds")),
    "minecraft:carrots": (
        (CARROT, None, 2 * _WIDE * _ROWS, 5 * _WIDE * _ROWS, "crop"),),
    "minecraft:potatoes": (
        (POTATO, None, 2 * _WIDE * _ROWS, 5 * _WIDE * _ROWS, "crop"),
        (POISONOUS_POTATO, None, 0, _WIDE * _ROWS, "poisonous")),
}

#: What the clock is set to and awaited at: met at once, so that the
#: executions of a case take turns (the module docstring).
_CLOCK = 6000
#: The windows of the flood's steps, and the drain's ``Still``.
_FLOODED_WITHIN = 10
_REACHED_WITHIN = 80
_CARRIED_WITHIN = 800
_TAKEN_WITHIN = 10
_DRY_TIMEOUT = 600
#: The ticks between the push back and the second pull.
_BETWEEN = 10
#: The wait before the chest is read: 384 items at most, a hopper passing
#: one every 8 ticks, and spare.
_WAIT = 3200

#: What the design's development runs and the review's measured in every
#: copy (DESIGN.md section 1): the first source 4 ticks after the pull, the
#: far row's flow at 39, the sources taken 4 ticks after the second pull and
#: the bed still 44 after it. ``carried`` was 59 to 78 in the vendored run
#: (62 to 78 in the design's), which is no measure.
_MEASURED = {"flooded": 4, "reached": 39, "taken": 4, "dry": 44}

#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and each of the two sources that "
    "keep the bed moist stands on the casing: the game turns a water source "
    "over such a block into a bubble column (LiquidBlock."
    "tryScheduleBubbleBlockColumn, BubbleColumnBlock.updateColumn), which "
    "keeps no farmland moist")
#: Why blue ice is refused.
_BED_BRITTLE = (
    "the side strips stand beside the two sources that keep the bed moist, "
    "and beside blue ice the game turns water to brittle ice "
    "(LiquidBlock.shouldSpreadLiquid, 26.4), which keeps no farmland moist "
    "and breaks to air under a step")


def _kept_plant(plant) -> str:
    """``plant`` as the field keeps it, its whole id, or the refusal saying
    why not: nether wart by name, and anything else that is no farmland
    crop of :data:`~.parts.CROPS`."""
    if not isinstance(plant, str):
        raise TypeError(f"{_RULE}'s plant is a farmland crop by its id, "
                        f"'minecraft:wheat', not {plant!r}")
    name = plant if ":" in plant else f"minecraft:{plant}"
    found = CROPS.get(name)
    if found is None or "[" in plant:
        farmland = ", ".join(crop for crop, kind in CROPS.items()
                             if kind.soil == _FARMLAND)
        raise NBTError(
            f"{_RULE} refuses plant={plant}: it is no farmland crop of "
            f"parts.CROPS ({farmland}) -- a crop the water breaks, by its "
            f"id")
    if found.soil != _FARMLAND:
        word = name.split(":", 1)[1].replace("_", " ")
        raise NBTError(
            f"{_RULE} refuses plant={plant}: {word} stands on "
            f"{found.soil}, not farmland, and the bed is farmland. A row "
            f"of nether wart cut by pistons is PistonHarvester's")
    return name


def _kept_casing(casing) -> BlockState:
    """``casing`` as the field keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), which every
    casing cell plays -- the lever's block, the line's course, the floor
    under the dispensers and the side strips -- then to the field's own two
    rows, each in its own words: no block of either bubble column tag, and
    not blue ice. ``casing.unfit`` passes the magma block, soul sand and
    blue ice in the role ``line``, so the three are the rule's to refuse."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE,
                stands="its lever and its dust stand on",
                probe=WaterHarvestField.LEVER_BLOCK)
    written = _written(casing)
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_RAISES_A_COLUMN}")
    if written.name == _BLUE_ICE:
        raise NBTError(f"{_RULE} refuses casing={written}: {_BED_BRITTLE}")
    return kept


def _layout(plant: str, casing: BlockState, twin: bool) -> tuple:
    """The parts and volume of :class:`WaterHarvestField`'s table in
    ``plant`` on ``casing``, its dispensers holding empty buckets where
    ``twin``: the cells of the design's prototype, in its order."""
    parts: list = []
    volume: dict = {}
    seen: set = set()

    def glass(cell):
        if cell not in seen:
            seen.add(cell)
            parts.append(Part.block(cell, _GLASS))

    def course(cell):
        if cell not in seen:
            seen.add(cell)
            parts.append(Part.block(cell, casing, casing=_LINE))

    chest = WaterHarvestField.CHEST
    # Under the two sources that keep the bed moist.
    for source in WaterHarvestField.SOURCES:
        course((source[0], -1, source[2]))
    # The bed.
    for across in range(_WIDE):
        for out in range(_ROWS):
            parts.append(Part.block((across, 0, out), _MOIST))
            parts.append(Part.crop((across, 1, out), plant))
            volume[(across, 2, out)] = "clear"
    # The side strips, each source boxed in.
    for across in (-1, _WIDE):
        for out in range(-2, _ROWS + 2):
            cell = (across, 0, out)
            if cell == chest:
                continue
            if cell in WaterHarvestField.SOURCES:
                seen.add(cell)
                parts.append(Part.water(cell))
            else:
                course(cell)
    glass((-2, 0, 3))
    glass((_WIDE + 1, 0, 3))
    # The back: the dispensers on casing, the line behind them.
    held = Stack(BUCKET if twin else WATER_BUCKET, 1)
    for across in range(_WIDE):
        course((across, 0, -1))
        course((across, 0, -2))
        parts.append(Part.dispenser((across, 1, -1), firing="south",
                                    items=(held,)))
        course((across, 1, -2))
        glass((across, 2, -1))
        parts.append(Part.dust((across, 2, -2)))
    course(WaterHarvestField.LEVER_BLOCK)
    parts.append(Part.lever(WaterHarvestField.LEVER, on="down"))
    # The side walls, two high.
    for across in (-1, _WIDE):
        for out in range(-1, _ROWS + 1):
            glass((across, 1, out))
            glass((across, 2, out))
    # The hoppers into the chest, and the south wall, one high, and the step.
    for across in range(_WIDE):
        parts.append(Part.hopper((across, 0, _ROWS), into="east"))
        volume[(across, 1, _ROWS)] = "clear"
        volume[(across, 2, _ROWS)] = "clear"
    parts.append(Part.chest(chest, front="east"))
    for across in range(-1, _WIDE + 1):
        glass((across, 0, _ROWS + 1))
        glass((across, 1, _ROWS + 1))
    glass(WaterHarvestField.STEP)
    # Two cells over each port's stand.
    for stand in (WaterHarvestField.FLOOD_STAND, WaterHarvestField.OUT_STAND):
        volume[(stand[0], 0, stand[2])] = "clear"
        volume[(stand[0], 1, stand[2])] = "clear"
    return parts, volume


class WaterHarvestField:
    """An 8 by 8 bed of ripe crops of ``plant`` on moist farmland between
    glass walls, harvested by the water eight dispensers lay at one floor
    lever's pull and taken back at the next: the catalog's "wheat, carrot,
    potato by water". Fixed size, no tiling.

    ``plant`` is a farmland crop of :data:`~.parts.CROPS` by its id --
    ``minecraft:wheat``, the default, ``minecraft:carrots``,
    ``minecraft:potatoes`` or ``minecraft:beetroots``, or the id's word.
    ``casing`` names the block every casing cell is, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what a
    block update derives: every casing cell plays the role ``line``. The
    farmland, the crops, the glass, the dispensers and their buckets, the
    hoppers and the chest are the mechanism's, never the caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``, the bed one over the ground:

    ==========================================  =============================
    cells                                       part
    ==========================================  =============================
    ``(0..7, 0, 0..7)``; ``(0..7, 1, 0..7)``    farmland, ``moisture=7``;
                                                ``Part.crop(plant)``, ripe
    ``(-1, 0, 3)``, ``(8, 0, 3)``               ``Part.water``: what keeps
                                                the bed moist, each under a
                                                cell of the side wall
    ``(-1, -1, 3)``, ``(8, -1, 3)``             casing under each
    ``(-2, 0, 3)``, ``(9, 0, 3)``               glass beside each
    ``(-1, 0, z)``, ``(8, 0, z)``, z -2..9      casing: the side strips, but
                                                for the sources and the chest
    ``(0..7, 0, -1)``, ``(0..7, 0, -2)``,       casing: under the dispensers,
    ``(0..7, 1, -2)``, ``(-1, 1, -2)``          under and in the line, the
                                                lever's block
    ``(0..7, 1, -1)``                           a dispenser firing south,
                                                one water bucket
    ``(0..7, 2, -1)``                           glass over each dispenser
    ``(0..7, 2, -2)``; ``(-1, 2, -2)``          dust; the floor lever
    ``(-1, 1..2, z)``, ``(8, 1..2, z)``, z      glass: the side walls, two
    -1..8                                       high
    ``(0..7, 0, 8)``; ``(8, 0, 8)``             a hopper into east; the
                                                chest, its front east
    ``(0..7, 0, 9)``, ``(-1..8, 1, 9)``;        glass: the south wall, one
    ``(3, 0, 10)``                              high over the hoppers; the
                                                step
    ==========================================  =============================

    Kept ``clear``: the cell over each crop, two over each hopper, and two
    over each port's stand. 273 blocks, 17 block entities, in a box
    ``(-2, -1, -2)`` to ``(9, 2, 10)``, 12 by 4 by 13.

    **Ports.** ``flood``, the lever, worked by hand from its stand
    ``(-2, -1, -2)`` west of it; ``out``, the chest, by hand from its stand
    ``(9, -1, 8)`` east of it. :attr:`DOORSTEP` is ``(-3, -1, -2)``, the
    ground west of the lever's stand. **Nets.** ``flood``, the lever to the
    eight dispensers, which the static checks judge and reach; ``catch``,
    the hoppers to the chest, an items net. **Needs.** ``("light", cell)``
    for each of its 64 crops: open sky over the bed (the module docstring).
    **Block entities**: eight dispensers, each one water bucket; eight
    hoppers at ``TransferCooldown`` 0; the chest, empty. What the chest
    holds is the writer's to keep, and what a dispenser holds too.

    **The twin** (:meth:`twin`) is every dispenser holding an empty bucket
    (``stock.BUCKET``): fired with no source before it, it drops its bucket
    on the crops and lays no water, and fails at ``flooded``. No static
    check refuses it. Only the wheat field's twin is run (:meth:`cases`).

    **Proof.** ``run`` on stone in wheat, carrots and potatoes, which the
    game runs (:attr:`SAMPLES`); at ``proof="static"`` in another casing of
    role ``line`` that carries a signal, or in beetroots, its ``flood`` net
    judged and reached and the flood named not judged, as SmelterArray is
    written in a casing the game did not run. A casing of role ``line``
    that carries no signal -- glass, glowstone -- is made, and refused by
    the writer's net check, the ``flood`` net unreached, before anything
    is written: each dust powers the casing under it, and that the
    dispenser beside it. It holds dust, so it runs at all 256 hash classes and
    16 seamed residues, and a seamed site wants a shift.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``plant`` that is no text
    (a ``TypeError``); nether wart, by name, which stands on soul sand, not
    the bed's farmland, PistonHarvester's; anything else that
    is no farmland crop of :data:`~.parts.CROPS`. For ``casing``:
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`) or is no plain block, a block of
    either bubble column tag, and blue ice.

    Immutable and hashable: equal to another when its plant and casing are.
    A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The plants the catalog samples, which the game runs.
    SAMPLES = tuple(_SAMPLES)
    #: The floor lever, local (across, up, out), designed facing south: the
    #: port ``flood``.
    LEVER = (-1, 2, -2)
    #: The block the lever stands on, the cell ``keep`` holds the casing at.
    LEVER_BLOCK = (-1, 1, -2)
    #: The chest: the port ``out``.
    CHEST = (_WIDE, 0, _ROWS)
    #: The floor block a player stands on to work the lever, west of it.
    FLOOD_STAND = (-2, -1, -2)
    #: The floor block a player stands on to open the chest, east of it.
    OUT_STAND = (_WIDE + 1, -1, _ROWS)
    #: The ground a session's walk comes from: west of the lever's stand.
    DOORSTEP = (-3, -1, -2)
    #: The glass step south of the south wall, the way into the bed.
    STEP = (3, 0, _ROWS + 2)
    #: The ground south of the step, where :meth:`passage` starts.
    GROUND = (3, -1, _ROWS + 3)
    #: The two sources that keep the bed moist, in the side strips.
    SOURCES = ((-1, 0, 3), (_WIDE, 0, 3))

    __slots__ = ("_plant", "_casing", "_memo")

    def __init__(self, plant="minecraft:wheat", casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_plant", _kept_plant(plant))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a WaterHarvestField is immutable")

    def __delattr__(self, name):
        raise AttributeError("a WaterHarvestField is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "WaterHarvestField":
        return self

    def __deepcopy__(self, memo) -> "WaterHarvestField":
        return self

    def __reduce__(self):
        return _rebuilt, (self._plant, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def plant(self) -> str:
        """The crop the bed grows, by its whole id."""
        return self._plant

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def dispensers(self) -> tuple:
        """The eight dispensers, local, across 0 first: the net ``flood``'s
        loads."""
        return tuple((across, 1, -1) for across in range(_WIDE))

    @property
    def hoppers(self) -> tuple:
        """The eight hoppers, local, across 0 first, in the order an item
        passes them on its way to the chest."""
        return tuple((across, 0, _ROWS) for across in range(_WIDE))

    @property
    def crops(self) -> tuple:
        """The 64 crop cells, local, in cell order."""
        return tuple((across, 1, out) for across in range(_WIDE)
                     for out in range(_ROWS))

    @property
    def bed(self) -> tuple:
        """The 64 farmland cells, local, in cell order."""
        return tuple((across, 0, out) for across in range(_WIDE)
                     for out in range(_ROWS))

    def _key(self) -> tuple:
        casing = self._casing
        return (self._plant, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, WaterHarvestField):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((WaterHarvestField, self._key()))

    def __repr__(self) -> str:
        return (f"<WaterHarvestField plant={self._plant} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`WaterHarvestField`'s docstring, its
        dispensers holding empty buckets where ``twin``."""
        parts, volume = _layout(self._plant, self._casing, twin)
        return Circuit(
            parts, name=name,
            ports=[Port("flood", self.LEVER, "west", HAND,
                        stand=self.FLOOD_STAND),
                   Port("out", self.CHEST, "east", HAND,
                        stand=self.OUT_STAND)],
            nets=[Net("flood", (self.LEVER,), self.dispensers),
                  Net("catch", self.hoppers, (self.CHEST,), kind="items")],
            volume=volume)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The field, unplaced, named ``"water harvest field"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"water harvest field,
        its dispensers holding empty buckets"``: the same cells, every
        dispenser holding ``stock.BUCKET``, so no water is laid."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: ``flooded`` 4, ``reached`` 39, ``taken`` 4 and ``dry``
        44, as the design's development runs and the review's measured in
        every copy. Empty for a plant the game does not run. How long the
        drops take to float onto the hoppers (``carried``, 59 to 78 in the
        vendored run) and to
        reach the chest is no measure: the chest is read once, after a
        wait."""
        if self._plant not in _SAMPLES:
            return {}
        return {scenario.name: dict(_MEASURED)
                for scenario in self.scenarios()}

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(harvest,)``,
        and for wheat ``(harvest, unconverted)``, the same steps under
        ``Plan(environment="no_conversion")``. Each:

        ``SetTime(6000)`` and ``AwaitClock(6000, 0)``, met at once, so the
        case stands alone in its batch and its executions take turns (the
        module docstring); ``Snapshot("rest")``, a ``Wake()`` and
        ``Unchanged("rest", name="at_rest")``; the lever used, row 0's
        source (``flooded``, within 10), the far row's flow of level 7
        (``reached``, within 80) and nothing lying on the bed
        (``carried``, within 800); the lever used, a ``Wait(10)``, used
        again, row 0 air (``taken``, within 10), a ``Still`` (``dry``,
        within 600) and the lever used a fourth time; each dispenser
        holding one water bucket, each crop cell air and each farmland cell
        farmland at ``moisture`` 7; a ``Wait(3200)``, then the chest read
        once -- wheat 64 wheat and 64 to 256 seeds, carrots 128 to 320,
        potatoes 128 to 320 and at most 64 poisonous potatoes -- every
        hopper empty and nothing lying in the box. A range and a clock step
        make each case judged on its assertions.

        ``NBTError`` for beetroots, which the game does not run: its drops
        are no item the machine files name."""
        if self._plant not in _SAMPLES:
            raise NBTError(
                f"{_RULE} in {self._plant} is not run: the game runs it in "
                f"{', '.join(_SAMPLES)}, and in another plant it is written "
                f"at proof='static'")
        found = (_harvest(self._plant, None),)
        if self._plant == "minecraft:wheat":
            found += (_harvest(self._plant, "no_conversion"),)
        return found

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin, ``(harvest,)``: :meth:`scenarios`'
        first, and refused as :meth:`scenarios` is in a plant the game does
        not run. It fails at ``flooded``, its buckets lying on the
        crops."""
        return self.scenarios()[:1]

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``water_harvest_field_<plant>``, which must pass in every frame;
        and, for wheat only, ``water_harvest_field_wheat_twin``, its twin,
        asked :meth:`twin_scenarios`, which must fail. None for a plant the
        game does not run."""
        if self._plant not in _SAMPLES:
            return ()
        word = self._plant.split(":", 1)[1]
        found = ((f"water_harvest_field_{word}", self.circuit(),
                  self.scenarios(), "pass"),)
        if self._plant == "minecraft:wheat":
            found += ((f"water_harvest_field_{word}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the field asks of whoever keeps it, one sentence a line:
        how it is worked, what never to leave it, how it is entered, which
        proof writes it."""
        word = self._plant.split(":", 1)[1]
        return "\n".join((
            f"A water harvest field of 64 {word}, written ripe: pull the "
            f"lever (flood) -- the eight dispensers lay their water 4 ticks "
            f"after the pull, it runs to the far row, breaks every crop and "
            f"floats what drops onto the hoppers -- wait until nothing "
            f"floats, push it back, pull it again -- the dispensers take "
            f"their water back and the bed is dry two seconds later -- and "
            f"push it back.",
            "The chest fills over about two minutes.",
            "Never leave the bed flooded: in the cold its eight sources "
            "freeze, and a dispenser cannot take ice back. The example's "
            "freeze check is by the biome's name alone, while the game "
            "freezes by the temperature at the cell's height, so high in a "
            "cold biome the table does not name a bed left flooded can "
            "freeze; a block light of 10 or more read in row 0's own "
            "cells, where the dispensers' sources stand, stops it.",
            "Climb in by the glass step over the low wall by the hoppers: "
            "the step, the wall, down onto the hoppers, onto the bed. Never "
            "jump on the bed: a landing body tramples farmland.",
            "A harvest leaves every crop cell empty: replant by hand, or "
            "lay the machine again over itself, which replants what was "
            "cut and keeps the chest.",
            "It asks open sky over every crop, stricter than the game, "
            "which keeps a crop at block light 8: under a roof it is "
            "refused.",
            "The game runs it in wheat, carrots and potatoes on stone, "
            "which the writer's default proof asks; in another casing or in "
            "beetroots it is written at proof='static', the flood named not "
            "judged.",
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The field stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the bed's first farmland at
        ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The field placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the bed's first farmland:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the way in this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this field or its twin, laid over the world -- its cells, its
        volume as air -- so it reads the same before the machine is written
        and after. One walk by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`GROUND`'s world cell, the ground south of the step,
        with a jump allowed -- the step is a whole block up -- in the
        step's column alone, ``across`` 3, ``up`` -1 to 3, ``out`` 0 to 11:
        a farmland cell must be reached and the walk come back, else
        ``"nobody climbs in over the step from <ground> onto the bed and
        back"``. The column, since the rule answers for its way in: the
        side strips and the lever's block stand a whole block over open
        ground too, so a walk with a jump round the field comes in at its
        north-west corner, over the wall two high, onto the bed -- a drop
        of two onto farmland, which a landing body tramples -- and would
        pass with the step gone. Where nobody can stand on :attr:`GROUND`
        the walk has nowhere to start, and that fault is the answer.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one, as
        :meth:`~.pistons.PistonDoor.passage` refuses them."""
        from ...survey import StepSpace, reachable

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        ground = placed.world_cell(self.GROUND)
        across = self.STEP[0]
        corners = [placed.world_cell((across, up, out))
                   for up in (-1, 3) for out in (0, self.GROUND[2])]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), BlockState(_AIR))
        rest.update(placed.world_cells())
        fault = (f"nobody climbs in over the step from {ground} onto the bed "
                 f"and back")
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*ground) is None:
            return [fault]
        walked = reachable(space, ground, low, high, allow_jump=True)
        bed = {placed.world_cell(cell) for cell in self.bed}
        if not any(cell in walked.reached and cell not in walked.stranded
                   for cell in bed):
            return [fault]
        return []


@lru_cache(maxsize=None)
def _harvest(plant: str, environment) -> Scenario:
    """WaterHarvestField's ``harvest`` in ``plant``, or, with
    ``environment``, its ``unconverted``, the same steps under that plan:
    built once a plant (:meth:`WaterHarvestField.scenarios`)."""
    lever, chest = WaterHarvestField.LEVER, WaterHarvestField.CHEST
    first, far = (0, 1, 0), (_WIDE - 1, 1, _ROWS - 1)
    steps = [SetTime(_CLOCK), AwaitClock(_CLOCK, 0),
             Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest"),
             Use(lever),
             Expect(first, {"level": "0"}, block=_WATER,
                    within=_FLOODED_WITHIN, name="flooded"),
             Expect(far, {"level": "7"}, block=_WATER,
                    within=_REACHED_WITHIN, name="reached"),
             Lying(first, (_WIDE - 1, 2, _ROWS - 1), None, 0,
                   within=_CARRIED_WITHIN, name="carried"),
             Use(lever), Wait(_BETWEEN), Use(lever),
             Expect(first, block=_AIR, within=_TAKEN_WITHIN, name="taken"),
             Still(timeout=_DRY_TIMEOUT, name="dry"),
             Use(lever)]
    steps += [Holds((across, 1, -1), WATER_BUCKET, 1)
              for across in range(_WIDE)]
    for across in range(_WIDE):
        for out in range(_ROWS):
            steps.append(Expect((across, 1, out), block=_AIR))
            steps.append(Expect((across, 0, out), {"moisture": "7"},
                                block=_FARMLAND))
    steps.append(Wait(_WAIT))
    for item, count, at_least, at_most, name in _SAMPLES[plant]:
        steps.append(Holds(chest, item, count, at_least=at_least,
                           at_most=at_most, name=name))
    steps += [Holds((across, 0, _ROWS), None, 0) for across in range(_WIDE)]
    steps.append(Lying((-2, 0, -2), (_WIDE + 1, 2, _ROWS + 2), None, 0,
                       name="none_left"))
    if environment is None:
        return Scenario("harvest", tuple(steps))
    return Scenario("unconverted", tuple(steps),
                    plan=Plan(environment=environment))


def _rebuilt(plant, casing) -> WaterHarvestField:
    """A field rebuilt through its constructor, which is how one
    unpickles."""
    return WaterHarvestField(plant, casing=casing)
