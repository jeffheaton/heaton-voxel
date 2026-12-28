"""Gold farm: a lit portal in the overworld whose zombified piglins walk
off its beam after a turtle egg and fall to their deaths over a row of
hoppers.

Each rule here is a value, as every machine rule is: named by its width and
the material it asks for, it gives the :class:`~.circuit.Circuit` it lays,
the twin built to fail beside it, and the scenarios the game's test server
is asked, so the probe (``tools/probe_machines.py --rule PortalGoldFarm``)
and the writer (``Builder.machine``) read one description. One rule stands
here, :class:`PortalGoldFarm`, of the family ``portals``, which answers the
catalog's request "gold farm" in its overworld form.

**Where the design came from.** A big portal ticking out zombified piglins,
an egg to draw them off it and a fall to kill them is a standard mechanism
(the Minecraft Wiki's gold-farm pages name it; no grid was copied from
there). This layout is the later track's group 17 design's
(``later/group17/DESIGN.md`` 4.2), drawn from the game's own
``NetherPortalBlock.randomTick``, ``PortalShape``, ``MoveToBlockGoal``,
``LivingEntity.causeFallDamage`` and ``FlowingFluid`` (javap 26.4.1), and
laid as its development runs of 2026-12-27 laid it (``proto/cases/p1.py`` at
2 and 4 wide, and the review's ``r2.py`` at 21, its egg in column 0). Ours:
the sheet of water under the beam, the one wall flush before and behind the
portal, the slot one block deep and the lamps in its far wall.

**The fall is measured.** The sheet stands at up 25, on a bed whose top is
24 blocks over a hopper's rim, so what steps off its edge falls 24 blocks, a
little more into the bowl, and takes 21: ``floor(fall + 1e-6 - 3)``
(``LivingEntity.calculateFallDamage``, javap 26.4.1). A zombified piglin has
20 health and dies of it. The twin's sheet stands two lower: a fall of 22,
19 damage, and it keeps 1.

**Its water is the game's.** The sheet's flows, seven a lane, are one
captured unit, the **race** (:meth:`PortalGoldFarm.race`): the sheet's bed,
the walls round it and its sources, laid alone on stone at 1, 2 and 3 lanes,
which ``python tools/probe_machines.py --version 26.4.1 --family captures``
lets the game settle. Every lane of the farm, and of its twin, names the one
lane of that unit. Until the captured table holds it, a farm builds no
circuit and says so.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, facts
from ...block_registry import properties_of
from ...survey import _BUBBLES_DOWN, _BUBBLES_UP
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .ecology import PORTAL_FRAME
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Grow,
    Holds,
    Plan,
    Present,
    Scenario,
    Snapshot,
    Spawn,
    Stand,
    Unchanged,
    Wait,
    Wake,
)
from .stock import (
    BAT,
    EXPERIENCE_ORB,
    GOLD_NUGGET,
    HEN,
    ITEM_ENTITY,
    ROTTEN_FLESH,
    SLIME,
    ZOMBIFIED_PIGLIN,
)

__all__ = ["PortalGoldFarm"]

#: The rule's name, as its refusals say it.
_RULE = "PortalGoldFarm"

#: The circuit's name, its twin's and its race's.
_NAME = "portal gold farm"
_TWIN_NAME = "portal gold farm, its sheet two blocks lower"
_RACE_NAME = "portal gold farm, its race"

#: The casing role of every casing cell (``casing.ROLES``).
_COURSE = "course"

#: The blocks of the mechanism, never the caller's.
_OBSIDIAN, = PORTAL_FRAME
_GLASS = "minecraft:glass"
_GLOWSTONE = "minecraft:glowstone"
_EGG = "minecraft:turtle_egg[eggs=1,hatch=0]"
_BLUE_ICE = "minecraft:blue_ice"
_BRITTLE_ICE = "minecraft:brittle_ice"
#: The casing the race is laid in, whatever a farm's own: its water is the
#: same over any casing the rule keeps, so one unit serves them all.
_STONE = "minecraft:stone"

#: How wide and how high the game lets a portal stand inside its frame
#: (``PortalShape``, javap 26.4.1); a farm's is always the highest.
_NARROWEST, _WIDEST = 2, 21
_HEIGHT = 21

#: The up of the sheet, the rule's and the twin's, where everything lives,
#: and never the fall: that is one less (:func:`_fall`).
_DROP = 25
_TWIN_DROP = 23

#: The sheet, one lane of it: a source, then seven flows south.
_SOURCE_OUT = 1
_FLOW_OUTS = tuple(range(2, 9))
#: The slot what falls goes down, and the course its far wall stands in.
_SLOT_OUT = 9
_FAR_OUT = 10
#: The step from one lane to the next.
_STEP = (1, 0, 0)

#: The race's counts, the lanes the game settles it at, and its first
#: settle, game ticks: water moves a cell each 5 and a lane is eight long.
_RACED = (1, 2, 3)
_CAPTURE_SETTLE = 120
_REWAKE = 40

#: The widths the catalog samples.
_SAMPLED = (2, 3, 4, 21)
_TWIN_WIDTH = 2

#: How the game makes a piglin, each random tick a portal cell takes: one
#: in 1,000 at normal difficulty (``NetherPortalBlock.randomTick``:
#: ``nextInt(2000)`` under the difficulty's id, 2), of the 4,096 cells of a
#: section, ``random_tick_speed`` ticked a game tick.
_ONE_IN = 1000
_SECTION = 4096

#: The scenarios' numbers (DESIGN.md 4.2). ``falls`` sets four groups of
#: six on the sheet: 24 in all, as many as stand together before the game
#: crushes one (``LivingEntity.pushEntities``, at ``max_entity_cramming``
#: 24), so nothing but the fall kills any and the twin's all live.
_GROUP = 6
_GROUPS = (1, 3, 5, 8)
_FALL_WITHIN = 600
_FALL_AFTER = 200
_WALKERS = 6
_WALK_COLUMNS = 3
_WALK_WITHIN = 3000
_COOLDOWN = 300
#: ``spawns``: the piglins its growth is sized to, the wait after, and how
#: many may still live: a chicken jockey may, a column stranded on the beam
#: is more.
_SPAWNED = 25
_SPAWN_AFTER = 1200
_FEW = 2

#: Why a casing of either bubble column tag is refused.
_RAISES_A_COLUMN = (
    "it is of the game's bubble column tags (enables_bubble_column_push_up "
    "or enables_bubble_column_drag_down), and the sheet's sources stand on "
    "the casing: the game turns a water source over such a block into a "
    "bubble column (LiquidBlock.tryScheduleBubbleBlockColumn, "
    "BubbleColumnBlock.updateColumn)")
#: Why a casing whose collision does not close every face is refused.
_NOT_WHOLE = (
    "its collision shape does not close every face, and the sheet runs over "
    "it and beside it: water passes a face that is not closed "
    "(FlowingFluid.canPassThroughWall)")
#: Why a casing with a ``waterlogged`` property is refused.
_TAKES_WATER = (
    "it has a waterlogged property, so water can stand in it: the casing "
    "keeps the sheet's water in, and no cell of it holds any")
#: Why blue ice is refused.
_BRITTLE = (
    "the sheet runs beside its walls, and beside blue ice the game turns "
    "water to brittle ice (LiquidBlock.shouldSpreadLiquid, 26.4.1), which "
    "would close it")
#: Why brittle ice is refused.
_CRACKS = (
    "brittle ice cracks under a mob that stands on it and breaks to air "
    "(BrittleIceBlock.stepOn), and what steps off the beam stands on the "
    "sheet's bed")
#: Why the frame's own block is refused.
_IS_THE_FRAME = (
    "it is what a portal's frame is made of, and the frame is the "
    "mechanism's and never the casing's: the two are told apart by their "
    "block")


def _kept_width(width) -> int:
    """``width`` as a farm keeps it, or the refusal."""
    if isinstance(width, bool) or not isinstance(width, int):
        raise TypeError(f"{_RULE}'s width is a whole number of portal cells, "
                        f"{_NARROWEST} to {_WIDEST}, not {width!r}")
    if not _NARROWEST <= width <= _WIDEST:
        raise NBTError(f"{_RULE} lays a portal {_NARROWEST} to {_WIDEST} "
                       f"wide, not {width}: the game keeps no other "
                       f"(PortalShape)")
    return width


def _kept_casing(casing) -> BlockState:
    """``casing`` as the farm keeps it: refused as a Mix or a Material, then
    held to the role ``course`` (:func:`.casing.keep`), which every casing
    cell plays -- nothing that falls among it, so no sand, on which the egg
    would hatch -- then to the farm's own rows, each in its own words: no
    block of either bubble column tag, a collision that closes every face,
    no ``waterlogged`` property, not blue ice, not brittle ice, and not the
    obsidian of the frame."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _COURSE, rule=_RULE,
                stands="its water runs over", probe=PortalGoldFarm.PERCH)
    written = _written(casing)
    why = None
    if written.name in _BUBBLES_UP or written.name in _BUBBLES_DOWN:
        why = _RAISES_A_COLUMN
    elif facts(written.name, written.properties).collision != FULL_FACES:
        why = _NOT_WHOLE
    elif "waterlogged" in (properties_of(written.name) or {}):
        why = _TAKES_WATER
    elif written.name == _BLUE_ICE:
        why = _BRITTLE
    elif written.name == _BRITTLE_ICE:
        why = _CRACKS
    elif written.name in PORTAL_FRAME:
        why = _IS_THE_FRAME
    if why is not None:
        raise NBTError(f"{_RULE} refuses casing={written}: {why}")
    return kept


def _box(low, high) -> frozenset:
    """Every cell between two corners, both included."""
    return frozenset((x, y, z) for x in range(low[0], high[0] + 1)
                     for y in range(low[1], high[1] + 1)
                     for z in range(low[2], high[2] + 1))


def _beside(cell) -> tuple:
    """The six cells beside ``cell``."""
    x, y, z = cell
    return ((x - 1, y, z), (x + 1, y, z), (x, y - 1, z), (x, y + 1, z),
            (x, y, z - 1), (x, y, z + 1))


def _sheet(width: int, drop: int) -> tuple:
    """``(sources, flows)`` of a sheet ``width`` lanes wide at ``up``
    ``drop``."""
    return (tuple((x, drop, _SOURCE_OUT) for x in range(width)),
            tuple((x, drop, z) for z in _FLOW_OUTS for x in range(width)))


def _room(width: int, drop: int) -> frozenset:
    """The room over the sheet, its water and all, four high."""
    return _box((0, drop, 1), (width - 1, drop + 3, 8))


def _fall(drop: int) -> int:
    """How many blocks what steps off a sheet at ``drop`` falls, from its
    bed's top to a hopper's rim: one fewer than ``drop``."""
    return drop - 1


def _slot(width: int, drop: int) -> frozenset:
    """The slot what falls goes down, from over the hoppers to the room's
    top."""
    return _box((0, 1, _SLOT_OUT), (width - 1, drop + 3, _SLOT_OUT))


def _portal(width: int, drop: int) -> frozenset:
    """The portal's cells, over the beam."""
    return _box((0, drop + 2, 0), (width - 1, drop + 1 + _HEIGHT, 0))


def _bounds(width: int, drop: int) -> tuple:
    """The farm's box, two corners."""
    return (-1, -1, -1), (width, drop + 2 + _HEIGHT, _FAR_OUT + 1)


@lru_cache(maxsize=None)
def _raced(lanes: int) -> Circuit:
    """The race of ``lanes`` lanes as a player lays it, every flow's cell
    left air, a ``flow`` of its volume: what the family ``captures``
    settles, in the farm's own cells."""
    sources, flows = _sheet(lanes, _DROP)
    bed = _box((0, _DROP - 1, 1), (lanes - 1, _DROP - 1, 8))
    back = _box((0, _DROP, 0), (lanes - 1, _DROP, 0))
    sides = {(x, _DROP, z) for x in (-1, lanes) for z in range(1, 9)}
    casing = _kept_casing(_STONE)
    parts = [Part.block(cell, casing, casing=_COURSE)
             for cell in sorted(bed | back | sides)]
    parts += [Part.water(cell) for cell in sources]
    volume = dict.fromkeys(flows, "flow")
    # The slot's mouth and the cell under it: air there is what the sheet
    # runs toward (FlowingFluid.getSlopeDistance).
    volume.update(dict.fromkeys(
        _box((0, _DROP - 1, _SLOT_OUT), (lanes - 1, _DROP, _SLOT_OUT)),
        "clear"))
    held = [part.at for part in parts] + list(volume)
    return Circuit(parts, name=_RACE_NAME, volume=volume, tiles=Tiles(
        lanes, _STEP, unit=tuple(sorted(c for c in held if c[0] == 0)),
        tail=tuple(sorted(c for c in held if c[0] == lanes))))


@lru_cache(maxsize=None)
def _unit() -> str:
    """The captured unit every flow names: the layout digest of the race of
    one lane on stone, built from nothing captured."""
    return _raced(1).layout_digest()


def _made(width: int, casing: BlockState, name: str, *,
          drop: int = _DROP) -> Circuit:
    """The layout of :class:`PortalGoldFarm`'s table, ``width`` lanes on
    ``casing``, its sheet at up ``drop``. Tiles where the drop is the rule's
    own."""
    chest = (width, 0, _SLOT_OUT)
    sources, flows = _sheet(width, drop)
    room, slot = _room(width, drop), _slot(width, drop)
    portal = _portal(width, drop)
    hoppers = tuple((x, 0, _SLOT_OUT) for x in range(width))
    egg = (0, drop + 1, _FAR_OUT)
    over = frozenset(((0, drop + 2, _FAR_OUT), (0, drop + 3, _FAR_OUT)))
    top = drop + 2 + _HEIGHT
    frame = (_box((-1, drop + 1, 0), (width, top, 0)) - portal)
    lamps = _box((0, 1, _FAR_OUT), (width - 1, 1, _FAR_OUT))
    lid = (width, 1, _SLOT_OUT)
    # Every cell the casing closes: whatever stands beside one and is no
    # part of the mechanism is casing.
    held = room | slot | portal | over | {egg} | set(hoppers)
    walls = ({near for cell in held for near in _beside(cell)}
             - held - frame - lamps - {chest, lid})
    parts = [Part.block(cell, casing, casing=_COURSE)
             for cell in sorted(walls)]
    parts += [Part.block(cell, _GLOWSTONE) for cell in sorted(lamps)]
    parts += [Part.block(cell, _OBSIDIAN) for cell in sorted(frame)]
    parts += [Part.portal(cell, axis="x") for cell in sorted(portal)]
    parts += [Part.hopper(cell, into="east") for cell in hoppers]
    parts += [Part.chest(chest, front="east"), Part.block(lid, _GLASS),
              Part.block(egg, _EGG)]
    parts += [Part.water(cell) for cell in sources]
    parts += [Part.stream(cell, unit=_unit(), cell=(0, _DROP, cell[2]))
              for cell in flows]
    clear = (room - set(sources) - set(flows)) | slot | over
    tiles = None
    if drop == _DROP:
        # Lane 0, which holds the egg, is the head's with the west wall and
        # the frame's west post; every lane after it is one unit.
        cells = [part.at for part in parts] + list(clear)
        tiles = Tiles(width - 1, _STEP,
                      unit=tuple(sorted(c for c in cells if c[0] == 1)),
                      tail=tuple(sorted(c for c in cells if c[0] == width)))
    return Circuit(
        parts, name=name,
        ports=[Port("loot", chest, "east", HAND,
                    stand=(width + 1, -1, _SLOT_OUT))],
        nets=[Net("catch", hoppers, (chest,), kind="items")],
        volume=dict.fromkeys(sorted(clear), "clear"), tiles=tiles,
        catches=portal | room | slot | set(hoppers),
        quarry=(ZOMBIFIED_PIGLIN, HEN))


class PortalGoldFarm:
    """A lit portal standing high in a closed tower in the overworld: the
    zombified piglins it makes walk off its beam after a turtle egg, onto a
    sheet of water that carries them off its edge, a fall of 24 blocks, and
    what they drop comes to a chest. The catalog's "gold farm".

    ``width`` is how many cells wide the portal is, 2 to 21, 21 unless said;
    it is always :attr:`HEIGHT` (21) high. ``casing`` names the block every
    casing cell is, an id, a :class:`~heaton_voxel.blocks.BlockState` or
    ``(name, properties)``, ``minecraft:stone`` unless said, kept as its
    canonical state less what a block update derives: every casing cell
    plays the role ``course``. The portal, its frame, the water, the egg,
    the hoppers, the chest, the glass and the lamps are the mechanism's,
    never the caller's.

    **The mechanism.** A portal's cell the game ticks at random makes a
    zombified piglin one time in 1,000 at normal difficulty, at the
    portal's foot, with a player near enough for spawning
    (``NetherPortalBlock.randomTick``), and only where the dimension has
    portals make them, the overworld. Made in the portal, it keeps its
    cooldown while it stands there and never goes through
    (``Entity.setAsInsidePortal``). Every zombie, a zombified piglin among
    them, goes for a turtle egg up to 23 blocks off across, and from 4
    under it to 2 over, that has two cells of air over it
    (``MoveToBlockGoal.findNearestBlock``); the egg stands across the slot,
    out of reach. A wall stands flush behind the portal and before it over
    the room, so the one way off the beam is down onto the sheet, whose
    water runs into the slot. The fall, 24 blocks from the sheet's bed to a
    hopper's rim, is 21 damage, and it has 20 health.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- the frame's origin the floor block under ``(0, 0,
    0)``, with ``up=-1`` the floor course, which a machine may write; ``W``
    the width:

    ==========================================  ===========================
    cells                                       part
    ==========================================  ===========================
    ``(0..W-1, 0, 9)``                          hoppers into east, empty
    ``(W, 0, 9)``; ``(W, 1, 9)``                the chest, its front east;
                                                glass over it
    ``(0..W-1, 1, 10)``                         glowstone, the lamps in the
                                                slot's far wall
    ``(0..W-1, 1..28, 9)``                      the slot, kept clear
    ``(0..W-1, 25, 1)``;                        the sheet: sources; flows
    ``(0..W-1, 25, 2..8)``                      south (``Part.stream``)
    ``(0..W-1, 25..28, 1..8)``                  the room, kept clear over
                                                its water
    ``(-1..W, 26, 0)``, ``(-1..W, 48, 0)``,     the beam and the rest of
    ``(-1, 27..47, 0)``, ``(W, 27..47, 0)``     the frame, obsidian
    ``(0..W-1, 27..47, 0)``                     the portal
                                                (``Part.portal``)
    ``(0, 26, 10)``; ``(0, 27..28, 10)``        the turtle egg; the air
                                                over it, kept clear
    every other cell beside one above, but      casing
    beside the chest, the glass, the lamps
    and the frame
    ==========================================  ===========================

    459 blocks at 2 wide and 3,176 at 21, eight a lane of them the sheet's
    water, in a box ``W + 2`` by 50 by 13. It is a tiling of one lane, its
    count ``W - 1``: lane 0, which holds the egg, is the head's, and the east
    wall, the chest and the frame's east post are the tail.

    **Ports.** ``loot``, the chest by hand from the floor block ``(W + 1,
    -1, 9)``. One net, ``catch``, of kind ``items``, from the hoppers to the
    chest. No stroke, no signal and no pen. **Catches**, where its own work
    brings mobs: the portal, the room, the slot and the hoppers' own cells,
    in whose bowls a survivor stands; its **quarry** the zombified piglin and
    the chicken one may ride.

    **The twin** (:meth:`twin`), 2 wide, is the same tower with its sheet
    two lower, at up 23, a fall of 22 and 19 damage: every piglin lives with
    1 health and nothing is dropped. No static check refuses it; it fails
    ``falls`` at ``dead``. It declares no tiles.

    **Proof.** It holds no dust and no piston, so each case runs ten copies
    a frame and a verdict covers every site. The game runs widths 2, 3, 4
    and 21 (:attr:`WIDTHS`), and a width between is ``tiled``; another casing
    is written at ``proof="static"``, the portal's spawns, the walk and the
    fall the game's to answer.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``width`` that is no whole
    number (a ``TypeError``, a bool among them) or outside 2 to 21 (an
    ``NBTError``). For ``casing``: ``FROM_PALETTE``, ``None``, a Mix, a
    Material or anything that is no block (a ``TypeError``); text that does
    not parse (the parser's ``ValueError``); a block, property or value the
    game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``course``
    (:func:`.casing.unfit`) -- anything that falls among it, sand too, on
    which an egg hatches -- or is no plain block, a block of either bubble
    column tag, one whose collision does not close every face, one with a
    ``waterlogged`` property, blue ice, brittle ice, and obsidian, the
    frame's own block.

    Immutable and hashable: equal to another when its width and casing are.
    A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: How high the portal stands inside its frame, whatever its width.
    HEIGHT = _HEIGHT
    #: The up of the sheet, and the twin's: what steps off it falls one
    #: block fewer, 24 and 22.
    DROP = _DROP
    TWIN_DROP = _TWIN_DROP
    #: The widths the catalog samples, which the game runs, and the twin's.
    WIDTHS = _SAMPLED
    TWIN_WIDTH = _TWIN_WIDTH
    #: The narrowest and the widest portal the game keeps.
    NARROWEST = _NARROWEST
    WIDEST = _WIDEST
    #: The turtle egg, and the casing block it stands on.
    EGG = (0, _DROP + 1, _FAR_OUT)
    PERCH = (0, _DROP, _FAR_OUT)

    __slots__ = ("_width", "_casing", "_memo")

    def __init__(self, width=21, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_width", _kept_width(width))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a PortalGoldFarm is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PortalGoldFarm is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "PortalGoldFarm":
        return self

    def __deepcopy__(self, memo) -> "PortalGoldFarm":
        return self

    def __reduce__(self):
        return _rebuilt, (self._width, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def width(self) -> int:
        """How many cells wide the portal is, 2 to 21."""
        return self._width

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def chest(self) -> tuple:
        """The chest the hoppers fill, ``(W, 0, 9)``."""
        return (self._width, 0, _SLOT_OUT)

    @property
    def chest_stand(self) -> tuple:
        """The floor block a player opens the chest from, ``(W + 1, -1,
        9)``."""
        return (self._width + 1, -1, _SLOT_OUT)

    @property
    def hoppers(self) -> tuple:
        """The hoppers, local, across 0 first, in the order an item passes
        them on its way to the chest."""
        return tuple((x, 0, _SLOT_OUT) for x in range(self._width))

    @property
    def portal(self) -> tuple:
        """The portal's cells, local, in cell order."""
        return tuple(sorted(_portal(self._width, _DROP)))

    @property
    def far_corner(self) -> tuple:
        """The portal's bottom cell furthest from the egg, ``(W - 1, 27,
        0)``: where a zombified piglin summoned by hand has the whole beam
        to walk."""
        return (self._width - 1, _DROP + 2, 0)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._width, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, PortalGoldFarm):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PortalGoldFarm, self._key()))

    def __repr__(self) -> str:
        return (f"<PortalGoldFarm width={self._width} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The farm, unplaced, named ``"portal gold farm"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles. Its flows are read from the captured table, so it is refused,
        naming the run that settles them, until the table holds the race's
        unit."""
        return self._memoized("circuit", lambda: _made(
            self._width, self._casing, _NAME))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"portal gold farm, its
        sheet two blocks lower"``: 2 wide whatever this farm's width, its
        sheet at :attr:`TWIN_DROP` and everything over it two lower, the
        captured unit the same."""
        return self._memoized("twin", lambda: _made(
            _TWIN_WIDTH, self._casing, _TWIN_NAME, drop=_TWIN_DROP))

    @classmethod
    def race(cls, lanes) -> Circuit:
        """The sheet alone, ``lanes`` lanes of it, 1 to 21, named ``"portal
        gold farm, its race"``: its bed, the walls behind and beside it and
        its sources, in the rule's own cells, on stone, every flow's cell
        left air (a ``flow`` of its volume), and the slot's mouth and the
        cell under it kept clear. A tiling of one lane. It names nothing
        captured, so it builds with any table; the game settles it in the
        family ``captures`` (:meth:`captures`). A classmethod, since the
        race is the same whatever a farm's casing or drop."""
        if isinstance(lanes, bool) or not isinstance(lanes, int):
            raise TypeError(f"{_RULE}'s race is a whole number of lanes, 1 "
                            f"to {_WIDEST}, not {lanes!r}")
        if not 1 <= lanes <= _WIDEST:
            raise NBTError(f"{_RULE}'s race is 1 to {_WIDEST} lanes wide, "
                           f"not {lanes}")
        return _raced(lanes)

    @classmethod
    def captures(cls) -> tuple:
        """What the family ``captures`` runs, each ``(case id, sources
        circuit, scenarios, expect)``: ``portal_gold_farm_race_<n>``, the
        race of 1, 2 and 3 lanes (:meth:`race`), each asked ``capture`` and
        to pass: a wake that settles 120 ticks and changes exactly 7 cells a
        lane, the flows made; a snapshot ``settled``; a second wake of 40;
        and the snapshot again (``rewoken``), since what the game settled is
        at rest. A classmethod, since no catalog sample builds the instance:
        the probe asks it of the class."""
        return tuple((f"portal_gold_farm_race_{lanes}", _raced(lanes),
                      (_capture(lanes),), "pass") for lanes in _RACED)

    @classmethod
    def unit(cls) -> str:
        """The captured unit every flow names, the rule's at any width and
        the twin's: the layout digest of :meth:`race` at one lane."""
        return _unit()

    # -- what the game is asked ----------------------------------------------

    def interval(self, random_tick_speed: int = 3) -> int:
        """Game ticks from one piglin to the next, on average, at the game
        rule ``random_tick_speed``, with the difficulty at normal and a
        player near enough: ``4096 x 1000`` over the portal's cells and the
        speed, rounded. Arithmetic on the game's own numbers
        (``NetherPortalBlock.randomTick``), never a promise: when one comes
        is chance. Refused: a speed that is no whole number (a
        ``TypeError``) or under 1 (an ``NBTError``), at which none ever
        does."""
        if (isinstance(random_tick_speed, bool)
                or not isinstance(random_tick_speed, int)):
            raise TypeError(f"random_tick_speed is a whole number, not "
                            f"{random_tick_speed!r}")
        if random_tick_speed < 1:
            raise NBTError(f"at random_tick_speed {random_tick_speed} the "
                           f"game ticks no portal cell, and no piglin comes")
        cells = self._width * _HEIGHT
        return round(_SECTION * _ONE_IN / (cells * random_tick_speed))

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame -- each judged on
        its assertions, and each woken by ``Wake()``, which changes nothing,
        before anything is asked of it: ``falls`` first of all, ``walks``
        after the ``Snapshot`` it is held to at the end, and ``spawns`` after
        its player is stood. All three at width 2, ``spawns`` alone at 3 and
        4, and ``(walks, spawns)`` at any other.

        ``falls``: 24 zombified piglins with no goals set on the sheet in four
        groups; none alive within 600 ticks (``dead``); a snapshot ``left``,
        each piglin still alive in it with its health, which is how the twin's
        are read; 200 on, a gold nugget and rotten flesh in the chest
        (``gold``, ``flesh``), which 24 leave without either one time in 8
        million.

        ``walks``: six with their goals, and ``PortalCooldown`` 300, in the
        portal's bottom cells furthest from the egg, piglin ``i`` in column
        ``W - 1 - (i % min(W, 3))``; none alive within 3,000 (``dead``); and
        the box as it was, the egg and every portal cell among it
        (``as_it_was``).

        ``spawns``, under ``noon_spawn``, a player stood on the room's roof:
        random ticks over the portal's cells for as long as give 25 piglins
        by :meth:`interval`'s numbers; 1,200 ticks; then at most two alive
        (``few``: a jockey may be, a column stranded on the beam is not) and
        a gold nugget in the chest (``gold``)."""
        width = self._width
        if width == _TWIN_WIDTH:
            return (_falls(_DROP), _walks(width), _spawns(width))
        if width in _SAMPLED and width != _WIDEST:
            return (_spawns(width),)
        return (_walks(width), _spawns(width))

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin: ``(falls,)``, its piglins set on its
        own sheet, which it fails at ``dead``."""
        return (_falls(_TWIN_DROP),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``portal_gold_farm_<W>``, which must pass in every frame; and, at
        width 2 only, ``portal_gold_farm_2_twin``, its twin, asked
        :meth:`twin_scenarios`, which must fail."""
        width = self._width
        found = ((f"portal_gold_farm_{width}", self.circuit(),
                  self.scenarios(), "pass"),)
        if width == _TWIN_WIDTH:
            found += ((f"portal_gold_farm_{width}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the farm asks of whoever keeps it, one sentence a line."""
        width = self._width
        return "\n".join((
            f"A portal gold farm: a lit portal {width} wide and {_HEIGHT} "
            f"high in a closed tower, whose zombified piglins walk off its "
            f"beam after a turtle egg, fall {_fall(_DROP)} blocks and die, "
            f"and what they drop comes to the chest.",
            "It is for the overworld alone: in no other dimension does a "
            "portal make them.",
            f"One comes about every {_about(self.interval(1)):,} game ticks "
            f"at random_tick_speed 1 and every {_about(self.interval(3)):,} "
            f"at 3, by the game's own numbers and by chance, with the "
            f"difficulty at normal: none in peaceful, half as many again on "
            f"hard, and none with the rules spawn_mobs or spawn_monsters "
            f"off.",
            "One comes only with a player within about 128 blocks of the "
            "portal, measured across and never up or down.",
            "Each leaves a gold nugget half the time and rotten flesh half "
            "the time, and never an ingot, which wants a player's kill.",
            "The egg draws them only with the rule mob_griefing on, and it "
            "must keep the two cells of air over it.",
            "What survives the fall waits in the hoppers, sealed in: a "
            "piglin riding a chicken, about one in 400, or a leader with "
            "more than 20 health.",
            "The portal is real. Whoever breaks in and stands in it goes to "
            "the nether, which makes one there, and comes back into the "
            "tower over the drop.",
            "No redstone: its water, its frame and its hoppers are judged "
            "here, and the portal's spawns, the walk and the fall are the "
            "game's to answer, at run or tiled.",
        ))

    def use(self) -> str:
        """How to work it, on one line: what a session's ``use()``
        prints."""
        return (
            f"Stay within 128 blocks of it, in the overworld, and there is "
            f"nothing to pull: a zombified piglin comes about every "
            f"{_about(self.interval(1)):,} game ticks at random_tick_speed 1 "
            f"and every {_about(self.interval(3)):,} at 3, each a gold "
            f"nugget half the time, in the chest at the slot's end; a rider "
            f"or a leader may live through the fall and wait in the hoppers, "
            f"so leave the walls shut.")

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The farm stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The farm placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under ``(0, 0, 0)``: ``self.circuit().turned(
        frame)``."""
        return self.circuit().turned(frame)


def _about(ticks: int) -> int:
    """``ticks`` to the nearest ten, as the farm's words say a rate."""
    return int(round(ticks, -1))


#: What the sweep may find arrived where nothing spawns by itself: what the
#: dead leave.
_DROPS = (ITEM_ENTITY, EXPERIENCE_ORB)
#: And under ``noon_spawn``: what the portal makes, and what else the game
#: does there -- the dark's bat, and the slime the bench's own ground makes
#: beside the tower.
_LEAVES = _DROPS + (ZOMBIFIED_PIGLIN, HEN, BAT, SLIME)


@lru_cache(maxsize=None)
def _falls(drop: int) -> Scenario:
    """``falls`` (:meth:`PortalGoldFarm.scenarios`) with the sheet
    at up ``drop``, at the twin's width, built once a drop."""
    low, high = _bounds(_TWIN_WIDTH, drop)
    chest = (_TWIN_WIDTH, 0, _SLOT_OUT)
    nbt = f'{{id:"{ZOMBIFIED_PIGLIN}",PersistenceRequired:1b}}'
    return Scenario("falls", (
        Wake(),
        *(Spawn(f"p{i}", (i % _TWIN_WIDTH, drop, out), nbt, count=_GROUP,
                free_will=False) for i, out in enumerate(_GROUPS)),
        Present(ZOMBIFIED_PIGLIN, low, high, count=0, within=_FALL_WITHIN,
                name="dead"),
        Snapshot("left", entities=True, nbt=("Health",)),
        Wait(_FALL_AFTER),
        Holds(chest, GOLD_NUGGET, at_least=1, name="gold"),
        Holds(chest, ROTTEN_FLESH, at_least=1, name="flesh")),
        plan=Plan(leaves=_DROPS))


def _walk_columns(width: int) -> tuple:
    """The columns ``walks`` sets its six piglins in, the furthest from the
    egg."""
    return tuple(width - 1 - i % min(width, _WALK_COLUMNS)
                 for i in range(_WALKERS))


@lru_cache(maxsize=None)
def _walks(width: int) -> Scenario:
    """``walks`` (:meth:`PortalGoldFarm.scenarios`), built once a width."""
    low, high = _bounds(width, _DROP)
    nbt = (f'{{id:"{ZOMBIFIED_PIGLIN}",PersistenceRequired:1b,'
           f'PortalCooldown:{_COOLDOWN}}}')
    return Scenario("walks", (
        Snapshot("rest"), Wake(),
        *(Spawn(f"p{i}", (x, _DROP + 2, 0), nbt)
          for i, x in enumerate(_walk_columns(width))),
        Present(ZOMBIFIED_PIGLIN, low, high, count=0, within=_WALK_WITHIN,
                name="dead"),
        Unchanged("rest", name="as_it_was")),
        plan=Plan(leaves=_DROPS))


def _growth(width: int) -> int:
    """How many random ticks each portal cell is given for 25 piglins: up
    to the next ten."""
    cells = width * _HEIGHT
    return -(-_SPAWNED * _ONE_IN // (cells * 10)) * 10


@lru_cache(maxsize=None)
def _spawns(width: int) -> Scenario:
    """``spawns`` (:meth:`PortalGoldFarm.scenarios`), built once a
    width."""
    low, high = _bounds(width, _DROP)
    return Scenario("spawns", (
        Stand((0, _DROP + 5, 5)), Wake(),
        Grow((0, _DROP + 2, 0), (width - 1, _DROP + 1 + _HEIGHT, 0),
             _growth(width)),
        Wait(_SPAWN_AFTER),
        Present(ZOMBIFIED_PIGLIN, low, high, at_most=_FEW, name="few"),
        Holds((width, 0, _SLOT_OUT), GOLD_NUGGET, at_least=1, name="gold")),
        plan=Plan(environment="noon_spawn", leaves=_LEAVES))


@lru_cache(maxsize=None)
def _capture(lanes: int) -> Scenario:
    """The ``capture`` scenario of the race of ``lanes`` lanes
    (:meth:`PortalGoldFarm.captures`)."""
    return Scenario("capture", (
        Wake(settle=_CAPTURE_SETTLE, changes=len(_FLOW_OUTS) * lanes),
        Snapshot("settled"), Wake(settle=_REWAKE),
        Unchanged("settled", name="rewoken")))


def _rebuilt(width, casing) -> PortalGoldFarm:
    """A farm rebuilt through its constructor, which is how one
    unpickles."""
    return PortalGoldFarm(width, casing)
