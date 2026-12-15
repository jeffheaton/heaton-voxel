"""Harvester: a row of nether wart, every plant cut at once by one lever.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenario the game's test server is asked,
so the probe (``tools/probe_machines.py --rule PistonHarvester``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`PistonHarvester`, of the family ``harvesters``, which answers the
catalog's request "piston over a row".

**Where the design came from.** A piston sweeping a crop into hoppers is
common knowledge of the game (the Minecraft Wiki's "Tutorials/Crop farming"
describes one in words). This layout is the later track's group 9 design's
(``later/group9/DESIGN.md`` 4.2), drawn from the game's own
``NetherWartBlock``, ``PistonBaseBlock``, ``RedstoneWireBlock`` and
``HopperBlockEntity`` (javap 26.4) and changed by its development runs of
2026-12-14 (``later/group9/proto/harvlay.py``, the layout that ran). No grid
was consulted. Each plant is one column along out: a ripe nether wart on
soul sand under a glowstone roof, a plain piston east of it pushing west,
and west of it a gutter over one straight line of hoppers to a chest. One
floor lever's dust line, on a bed of glass, runs over every piston.

**Why it works.** The lever gives the dust beside it 15 and each dust one
less a cell, so plant ``k``'s dust has ``15 - (count - k)``, and each
piston is powered by quasi-connectivity from the glass bed cell over it,
which its own dust stands on (BambooFarm's feed, ``bamboo.py``). The arm's
plate crosses the whole plant cell, so the popped piece is carried into
the gutter, falls onto the hopper under it and is taken; the neighbors'
arms close the cell's sides and the glowstone its top. In the design's
development run ``harv-full`` (every hash class and seamed residue in all
eight frames, eight rounds a copy) 348,160 cuts of young plants, one piece
each, put 348,160 pieces in the chests: none lost, every hopper empty and
nothing lying loose. One line of hoppers, each with one pusher and no
container over it but the gutter, carries every piece to one chest, so a
pickup moves the tick an item enters the line and never where it goes.

**The crop is nether wart.** Its footing is soul sand (the game's
``supports_nether_wart``), which survives the arm, and its survival asks no
light, no water and no dimension. A farmland crop is refused by name:
``maintains_farmland`` names the moving piston and not the arm, and
``FarmlandBlock.canSurvive`` turns farmland under a solid block it does not
name to dirt, so a piston cutting wheat, carrots, potatoes or beetroots
leaves dirt. A watered field is ``WaterHarvestField``'s.

**Fourteen plants at most.** Plant 0's dust has ``15 - count``: 1 at 14
plants and 0 at 15, where its piston never fires (the design's ``harv1``,
``--quick``: 1, 2, 3 and 14 plants held in 32 of 32 copies, 15 in none).
So :attr:`PistonHarvester.MOST` is 14, and a count above it is refused in
BambooFarm's words: lay two rows.

**Nothing that conducts beside a quasi cell.** As BambooFarm's line, every
bed cell is glass: a conductor beside a quasi cell, under the next dust,
can leave its piston out and armed by hash class as the line depowers
(``bamboo.py``'s docstring and its ``stone_d_2``). The lever's block, a
conductor, stands beside the tail's bed cell, which has no piston under it,
and diagonal to the last quasi cell. The constructor holds every cell
horizontally beside a quasi cell to ``block_facts``' conduction, refusing
naming the cell.

**A cut is a stroke that returns.** Each piston's stroke ``cut<k>`` moves
nothing, enters its plant's cell and cuts it (:meth:`~.circuit.Circuit.cuts`),
and comes back with that cell empty, which is the row at rest after a
harvest: the writer replants it when the machine is laid again, and leaves
a plant growing there as it stands.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from .casing import keep, unfit
from .circuit import HAND, Circuit, Net, Port, Stroke, Tiles
from .parts import CROPS, Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Grow,
    Holds,
    Lying,
    Place,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)
from .stock import WART

__all__ = ["PistonHarvester"]

#: The rule's name, as its refusals say it.
_RULE = "PistonHarvester"

#: The circuit's name, and its twin's.
_NAME = "piston harvester"
_TWIN_NAME = "piston harvester, its first piston pushing away from the row"

#: The casing role of the block the lever stands on, and of every other
#: casing cell (``casing.ROLES``).
_LINE = "line"
_COURSE = "course"

_GLASS = "minecraft:glass"
_AIR = "minecraft:air"
#: The bed every dust of the line lies on, the piston's quasi cell and the
#: cells beside it: the mechanism's, never the caller's.
_BED = _GLASS
#: The block a crop of :data:`~.parts.CROPS` stands on that this rule cuts
#: none of: farmland, which an arm over it turns to dirt.
_FARMLAND = "minecraft:farmland"

#: The most plants one lever's dust line carries: plant 0's dust has
#: ``15 - count``, 1 at 14 and 0 at 15.
_MOST = 14

#: The ticks a ``Still`` after a throw of the lever waits at most.
_SETTLE = 20
#: The ticks a stroke takes from the throw, out or back, as the design's
#: development runs measured it in every copy.
_STROKE = 3
#: The young rounds' wait before the count: ``60 + 32 count`` ticks.
_WAIT = 60
_WAIT_PER_PLANT = 32
#: The ripe round's wait before the count: ``60 + 40 count`` ticks.
_WAIT_RIPE = 60
_WAIT_RIPE_PER_PLANT = 40
#: The young rounds, each counted exactly: one piece a plant a round.
_YOUNG_ROUNDS = 2
#: How long the ripe round's ``Grow`` runs at most, and the wait after it.
_GROW = 300
_GROW_WAIT = 310
#: What a ripe plant drops, at least and at most
#: (``loot_table/blocks/nether_wart.json``, 26.4).
_RIPE_LEAST = 2
_RIPE_MOST = 4


def _counted(count) -> int:
    """``count`` as a :class:`PistonHarvester` keeps it, or the refusal
    saying why not."""
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"{_RULE}'s count is a whole number of plants, 1 to "
                        f"{_MOST}, not {count!r}")
    if count < 1:
        raise NBTError(f"{_RULE} cuts 1 plant or more, not {count}")
    if count > _MOST:
        raise NBTError(
            f"{_RULE} lays {_MOST} plants at most, not {count}: its lever "
            f"gives the dust beside it 15 and every dust one less a cell, "
            f"so plant 0's dust has 15 - count, {15 - count} at {count} "
            f"plants, and its piston needs 1 or more; a row of {_MOST} "
            f"leaves it 1. Lay two rows, each with its lever and chest")
    return count


def _kept_crop(crop) -> str:
    """``crop`` as the harvester keeps it, its whole id, or the refusal
    saying why not: a farmland crop by name, anything else as no crop of
    :data:`~.parts.CROPS`."""
    if not isinstance(crop, str):
        raise TypeError(f"{_RULE}'s crop is a crop by its id, "
                        f"'minecraft:nether_wart', not {crop!r}")
    name = crop if ":" in crop else f"minecraft:{crop}"
    found = CROPS.get(name)
    if found is None:
        raise NBTError(
            f"{_RULE} refuses crop={crop}: it is no crop of parts.CROPS "
            f"({', '.join(CROPS)}) -- a crop a machine cuts, by its id, "
            f"and {_RULE} cuts minecraft:nether_wart")
    if found.soil == _FARMLAND:
        word = name.split(":", 1)[1]
        raise NBTError(
            f"{_RULE} refuses crop={crop}: {word} stands on farmland, and "
            f"the arm stands over its farmland -- a solid block that "
            f"maintains_farmland does not name -- and turns it to dirt, "
            f"taking the crop. A watered field is WaterHarvestField's")
    return name


def _kept_casing(casing) -> BlockState:
    """``casing`` as the harvester keeps it: refused as a Mix or a
    Material, then held to the role ``line`` (:func:`.casing.keep`), which
    the block the lever stands on plays, and to the role ``course``
    (:func:`.casing.unfit`), which every other casing cell plays."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE, rule=_RULE, stands="its lever stands on",
                probe=PistonHarvester.LEVER_BLOCK)
    why = unfit(kept, _COURSE)
    if why is not None:
        raise NBTError(f"{_RULE} refuses casing={_written(casing)}: {why}")
    return kept


def _beside(cell) -> tuple:
    """The four cells horizontally beside ``cell``, in ``(across, out)``
    order."""
    x, y, z = cell
    return ((x - 1, y, z), (x, y, z - 1), (x, y, z + 1), (x + 1, y, z))


def _quasi_checked(parts, n: int) -> None:
    """The rule the row stands on: no block that conducts stands
    horizontally beside a piston's quasi cell ``(1, 2, k)``. Refused as an
    ``NBTError`` naming the first such cell, in ``(across, out)`` order,
    plant 0's first."""
    states = {cell: state for part in parts
              for cell, state in part.cells.items()}
    for k in range(n):
        quasi = (1, 2, k)
        for cell in _beside(quasi):
            state = states.get(cell)
            if state is None or not facts(state.name,
                                          state.properties).conductor:
                continue
            raise NBTError(
                f"{_RULE} refuses its layout: {state} at {cell} conducts, "
                f"and it stands beside {quasi}, the cell over the piston at "
                f"(1, 1, {k}), which reads it by quasi-connectivity while "
                f"only its own plant's dust updates the piston, so as the "
                f"line depowers the piston can be left out, armed")


def _layout(n: int, casing: BlockState, crop: str, twin: bool) -> tuple:
    """The parts, volume and growth of :class:`PistonHarvester`'s table at
    ``n`` plants, and the tiles' unit and tail; with plant 0's piston
    pushing east, away from the row, where ``twin``."""
    parts: list = []
    volume: dict = {}
    soil = CROPS[crop].soil

    def course(cell):
        parts.append(Part.block(cell, casing, casing=_COURSE))

    def glass(cell):
        parts.append(Part.block(cell, _GLASS))

    for k in range(n):
        parts.append(Part.hopper((-1, 0, k), into="south"))
        course((-2, 0, k))
        glass((-2, 1, k))
        volume[(-1, 1, k)] = "clear"
        glass((-1, 2, k))
        parts += [Part.block((0, 0, k), soil),
                  Part.crop((0, 1, k), crop),
                  Part.block((0, 2, k), PistonHarvester.LAMP)]
        course((1, 0, k))
        away = twin and k == 0
        parts.append(Part.piston((1, 1, k),
                                 pushing="east" if away else "west"))
        if away:
            volume[(2, 1, k)] = "sweep"
        parts += [Part.block((1, 2, k), _BED), Part.dust((1, 3, k))]
    # The head.
    for cell in ((-1, 0, -1), (0, 0, -1)):
        course(cell)
    for cell in ((-1, 1, -1), (0, 1, -1)):
        glass(cell)
    # The tail.
    parts.append(Part.chest((-1, 0, n), front="west"))
    volume[(-2, 0, n)] = "access"
    volume[(-2, 1, n)] = "access"
    course((0, 0, n))
    glass((0, 1, n))
    glass((-1, 1, n))
    parts += [Part.block((1, 2, n), _BED), Part.dust((1, 3, n)),
              Part.block((2, 2, n), casing, casing=_LINE),
              Part.lever((2, 3, n), on="down")]
    cells = {part.at for part in parts} | set(volume)
    unit = tuple(sorted(c for c in cells if c[2] == 0))
    tail = tuple(sorted(c for c in cells if c[2] >= n))
    return parts, volume, unit, tail


class PistonHarvester:
    """A row of ``count`` nether wart on soul sand, every plant cut at once
    by one floor lever's line of plain pistons, each piece pushed across
    the row into a gutter over one straight line of hoppers to a chest: the
    catalog's "piston over a row". The writer plants the row ripe, a cut
    leaves each plant's cell empty, and a plant is replanted by laying the
    machine again over itself. Every plant cell is walled in -- piston,
    glowstone, soul sand, the gutter and glass -- so by hand it takes
    breaking the gutter's glass wall beside the plant, planting on the soul
    sand through the gutter and putting the glass back.

    ``count`` is how many plants, 1 to :attr:`MOST`, 14 (:attr:`UNITS` are
    what the game runs; 4 to 13 are ``tiled``). ``casing`` names the block
    every casing cell is, an id, a :class:`~heaton_voxel.blocks.BlockState`
    or ``(name, properties)``, ``minecraft:stone`` unless said, kept as its
    canonical state less what a block update derives: the lever's block
    plays the role ``line`` and every other casing cell ``course``.
    ``crop`` is ``minecraft:nether_wart`` (or ``nether_wart``), the one
    crop it cuts. The soul sand, the wart, the glass, the glowstone
    (:attr:`LAMP`) and the line's bed are the mechanism's, never the
    caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell: nothing is written at
    ``up=-1``, so it stands on the ground as it is. Plant ``k``, 0 to
    ``count - 1``, is one column along out:

    ================  ===================================================
    cell              part
    ================  ===================================================
    ``(-2, 0, k)``    casing, ``course``
    ``(-2, 1, k)``    glass, the gutter's wall
    ``(-1, 0, k)``    a hopper into south
    ``(-1, 1, k)``    the gutter, kept ``clear``
    ``(-1, 2, k)``    glass
    ``(0, 0, k)``     soul sand
    ``(0, 1, k)``     ``Part.crop``, nether wart, ripe
    ``(0, 2, k)``     glowstone: the roof and the light
    ``(1, 0, k)``     casing, ``course``
    ``(1, 1, k)``     a piston pushing west
    ``(1, 2, k)``     glass, the bed: the piston's quasi cell
    ``(1, 3, k)``     dust
    ================  ===================================================

    The head, at out ``-1``: casing at ``(-1, 0)`` and ``(0, 0)``, glass at
    ``(-1, 1)`` and ``(0, 1)``. The tail, at out ``count``: a chest at
    ``(-1, 0)`` fronting west with two ``access`` cells before it, at
    ``(-2, 0)`` and ``(-2, 1)``; casing at ``(0, 0)``; glass at ``(0, 1)``
    and ``(-1, 1)``; one more cell of bed and dust at ``(1, 2)`` and
    ``(1, 3)``; the lever's block, casing of role ``line``, at ``(2, 2)``,
    and the floor lever on it at :attr:`lever`, ``(2, 3, count)``.
    ``11 count + 12`` blocks, across ``-2..2``, up ``0..3`` and out
    ``-1..count``.

    **How it cuts.** Lever on: every arm goes out through its plant's
    cell, pops the plant and carries the piece west into the gutter, where
    it falls onto the hopper. Lever off: the arms come back and the cells
    stand empty. The glowstone over each plant gives its cell 14 and the
    gutter 13, so neither soul sand nor wart is a spawn.

    Two ports: ``harvest``, the lever, worked by hand from above -- it
    stands three blocks up at the row's east end, with nothing a player
    walks to beside it, so the port has no stand (``walked=False``) and
    the writer names the walk to it not judged -- and ``out``, an
    ``item_out`` port at the chest's west face. One net, ``harvest``, the
    lever to every piston. One stroke a piston, ``cut0`` to ``cut<count -
    1>``, moving nothing, cutting its plant and coming back
    (``returns=True``); the scenario reads each out at the pose
    ``out_<r>`` and back at ``home_<r>``. Growth: each plant's cell its
    plant, which the circuit names itself. The hoppers at cooldown 0 and
    the chest, all empty. Tiles: step ``(0, 0, 1)``, the unit the cells at
    out 0, the tail the cells at out ``count``, the head the cells at out
    ``-1``. Positional: it holds dust and pistons.

    **The twin** (:meth:`twin`) is the row of 1 plant with its piston
    pushing east, away from the row, into a cell kept for its sweep: its
    wart is never cut. It declares no tiles. Only the twin of 1 plant is
    run (:meth:`cases`). No static check refuses it: its net reaches its
    piston and its stroke goes out and back as declared, and only the game
    shows plant 0 left standing.

    **Proof, by count.** On stone, ``run`` at 1, 2, 3 and 14 plants where
    the game runs them, ``tiled`` at 4 to 13. ``proof="static"`` writes
    the row at 1 plant only, where the net is judged and reached: from 2
    plants the static check cannot judge a net with another piston of the
    machine's in it, so a longer row is not written at ``static`` in any
    casing.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``count`` that is no whole
    number (a ``TypeError``, a bool among them), less than 1, or more than
    :attr:`MOST` (an ``NBTError`` saying ``15 - count``). For ``crop``:
    anything that is no text (a ``TypeError``); wheat, carrots, potatoes
    and beetroots, by name, since the arm turns their farmland to dirt; and
    anything else that is no crop of :data:`~.parts.CROPS`. For
    ``casing``: ``FROM_PALETTE``, ``None``, a Mix, a Material or anything
    that is no block (a ``TypeError``); text that does not parse (the
    parser's ``ValueError``); a block, property or value the game does not
    have (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` or ``course`` (:func:`.casing.unfit`) or is no plain block.
    And the layout itself is held to the rule above, a conductor beside a
    quasi cell refused naming the cell, which no casing reaches.

    Immutable and hashable: equal to another when its count, casing and
    crop are. A copy is the value itself, and a pickle rebuilds it through
    its constructor.
    """

    #: The counts the catalog samples, which the game runs: the weak end
    #: of the line, 14, is run, not argued.
    UNITS = (1, 2, 3, 14)
    #: The most plants one lever's line carries.
    MOST = _MOST
    #: The roof over each plant: the mechanism's, never the caller's.
    LAMP = "minecraft:glowstone"
    #: Plant 0's cell, its piston and its quasi cell, local (across, up,
    #: out), designed facing south; plant ``k``'s are each moved ``k`` out.
    PLANT = (0, 1, 0)
    PISTON = (1, 1, 0)
    QUASI = (1, 2, 0)
    #: The step from one plant to the next.
    STEP = (0, 0, 1)
    #: The block the lever stands on at one plant, the cell ``keep`` holds
    #: the casing at; at ``count`` plants it is ``(2, 2, count)``.
    LEVER_BLOCK = (2, 2, 1)

    __slots__ = ("_count", "_casing", "_crop", "_memo")

    def __init__(self, count, *, casing="minecraft:stone",
                 crop="minecraft:nether_wart"):
        set_ = object.__setattr__
        set_(self, "_count", _counted(count))
        set_(self, "_crop", _kept_crop(crop))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})
        layout = _layout(self._count, self._casing, self._crop, False)
        _quasi_checked(layout[0], self._count)
        self._memo["layout"] = layout

    def __setattr__(self, name, value):
        raise AttributeError("a PistonHarvester is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PistonHarvester is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "PistonHarvester":
        return self

    def __deepcopy__(self, memo) -> "PistonHarvester":
        return self

    def __reduce__(self):
        return _rebuilt, (self._count, self._casing, self._crop)

    # -- what it is ----------------------------------------------------------

    @property
    def count(self) -> int:
        """How many plants, 1 to :attr:`MOST`."""
        return self._count

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def crop(self) -> str:
        """The crop it cuts, by its whole id: ``minecraft:nether_wart``."""
        return self._crop

    @property
    def chest(self) -> tuple:
        """The chest's local cell, ``(-1, 0, count)``: the port ``out``."""
        return (-1, 0, self._count)

    @property
    def lever(self) -> tuple:
        """The lever's local cell, ``(2, 3, count)``: the port
        ``harvest``."""
        return (2, 3, self._count)

    @property
    def pistons(self) -> tuple:
        """Each plant's piston, local, plant 0's first."""
        return tuple((1, 1, k) for k in range(self._count))

    @property
    def plants(self) -> tuple:
        """Each plant's cell, local, plant 0's first: what each stroke
        cuts."""
        return tuple((0, 1, k) for k in range(self._count))

    @property
    def hoppers(self) -> tuple:
        """Every hopper of the line, local, in the order an item passes
        them."""
        return tuple((-1, 0, k) for k in range(self._count))

    def _key(self) -> tuple:
        casing = self._casing
        return (self._count, casing.name,
                tuple(sorted(casing.properties.items())), self._crop)

    def __eq__(self, other) -> bool:
        if not isinstance(other, PistonHarvester):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PistonHarvester, self._key()))

    def __repr__(self) -> str:
        return (f"<PistonHarvester count={self._count} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`PistonHarvester`'s docstring, plant 0's
        piston pushing east where ``twin``, with its tiles where it is
        not."""
        if twin:
            layout = _layout(self._count, self._casing, self._crop, True)
        else:
            layout = self._memo["layout"]
        parts, volume, unit, tail = layout
        lever = self.lever
        pistons = self.pistons
        return Circuit(
            parts, name=name,
            ports=[Port("harvest", lever, "up", HAND, walked=False),
                   Port("out", self.chest, "west", "item_out")],
            nets=[Net("harvest", (lever,), pistons)],
            volume=volume,
            strokes=[Stroke(f"cut{k}", piston)
                     for k, piston in enumerate(pistons)],
            tiles=None if twin else Tiles(self._count, self.STEP, unit,
                                          tail=tail))

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The row, unplaced, named ``"piston harvester"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"piston harvester, its
        first piston pushing away from the row"``: the same parts but plant
        0's piston, which pushes east into a cell kept for its sweep, so
        plant 0 is never cut. It declares no tiles. Only the twin of 1
        plant is run (:meth:`cases`)."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: each round's ``cut_<r>`` and ``back_<r>``, the box still
        3 ticks after each throw of the lever, as the design's development
        runs measured in every copy. When the pieces reach the chest rests
        on where each falls, which is the level's random, and is no measure
        here: the counts are read after a wait."""
        found = {}
        for r in range(_YOUNG_ROUNDS + 1):
            found[f"cut_{r}"] = _STROKE
            found[f"back_{r}"] = _STROKE
        return {"harvest": found}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(harvest,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest",
        name="at_rest")``; then two young rounds, each every plant placed
        at age 0, the lever used, a ``Still`` (``cut_<r>``), the pose
        ``out_<r>`` and each piston extended, the lever used again, a
        ``Still`` (``back_<r>``), the pose ``home_<r>`` and each plant's
        cell air; a ``Wait`` of ``60 + 32 count`` and the chest holding
        exactly ``2 count`` wart (``counted``), every hopper empty and
        nothing lying loose in the box grown by one. Then every plant placed
        at age 0 and grown by a ``Grow`` of 300 each until it is ripe, a
        ``Wait(310)``, each plant ripe; the lever used, ``cut_2``,
        ``out_2``, used again, ``back_2``, ``home_2``; a ``Wait`` of ``60 +
        40 count``, the chest holding ``4 count`` to ``6 count`` wart
        (``ripe``), every hopper empty and nothing loose; every plant placed
        ripe, as written; and ``Unchanged("rest", name="restored")``. A
        young plant drops one piece, so the young rounds are counted
        exactly, and a ripe one 2 to 4, so the third is held to a range. A
        ``Grow`` and a range make the case judged on its assertions."""
        return (_harvest(self._count, True),)

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin, ``(harvest,)``: :meth:`scenarios`'
        steps less its six poses, ``out_<r>`` and ``home_<r>``. The poses
        are there so that gate 8 sees each declared stroke go out and come
        back; a twin's strokes are not asked of it. It fails at the first
        ``Expect`` of plant 0's cell as air, after ``back_0``."""
        return (_harvest(self._count, False),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``piston_harvester_<n>``, which must pass in every frame; and, for
        one plant only, ``piston_harvester_1_twin``, its twin, asked
        :meth:`twin_scenarios`, which must fail."""
        n = self._count
        found = ((f"piston_harvester_{n}", self.circuit(), self.scenarios(),
                  "pass"),)
        if n == 1:
            found += ((f"piston_harvester_{n}_twin", self.twin(),
                       self.twin_scenarios(), "fail"),)
        return found

    def describe(self) -> str:
        """What the row asks of whoever keeps it, one sentence a line: how
        it is worked, what is by hand, how long a row goes, what it is
        proven by."""
        n = self._count
        plants = "1 plant" if n == 1 else f"{n} plants"
        least, most = _RIPE_LEAST * n, _RIPE_MOST * n
        return "\n".join((
            f"A piston harvester of {plants} of nether wart, written ripe: "
            f"pull the lever (harvest) -- every piston goes out {_STROKE} "
            f"ticks after the pull and cuts its plant into the gutter -- "
            f"and push it back; {least} to {most} wart reach the chest "
            f"within {_WAIT_RIPE + _WAIT_RIPE_PER_PLANT * n} ticks of the "
            f"push back.",
            "A cut leaves each plant's cell empty: replant by laying the "
            "machine again over itself, which replants what was cut and "
            "keeps what is growing. Every plant is walled in, so by hand: "
            "break the gutter's glass wall beside a plant, plant on the "
            "soul sand through the gutter and put the glass back.",
            "The lever stands three blocks up at the row's end, with "
            "nothing to stand on beside it: reach it from the ground beside "
            "the chest. The writer names the walk to it not judged.",
            f"One lever's dust line carries {_MOST} plants at most: plant "
            f"0's dust has 15 - count. A bigger farm is several rows, each "
            f"with its lever and chest.",
            "Leave the line's bed glass: a block that conducts beside the "
            "cell over a piston leaves that piston out and armed, by hash "
            "class, as the line depowers.",
            "It cuts nether wart alone: an arm over a farmland crop turns "
            "its farmland to dirt.",
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The row stood on the ground block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, plant 0's soul sand at ``(x + 0, y
        + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The row placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        ground block under plant 0's soul sand:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _harvest(n: int, posed: bool) -> Scenario:
    """PistonHarvester's ``harvest`` at ``n`` plants, built once a count:
    the rule's (:meth:`PistonHarvester.scenarios`) where ``posed``, the
    twin's (:meth:`PistonHarvester.twin_scenarios`), with no pose, where
    not."""
    chest, lever = (-1, 0, n), (2, 3, n)
    plants = [(0, 1, k) for k in range(n)]
    pistons = [(1, 1, k) for k in range(n)]
    hoppers = [(-1, 0, k) for k in range(n)]
    loose = Lying((-3, -1, -2), (3, 4, n + 1), None, 0)
    young = f"{WART}[age=0]"
    ripe = f"{WART}[age=3]"
    steps = [Snapshot("rest"), Wake(), Unchanged("rest", name="at_rest")]

    def cut(r: int, expect: bool) -> list:
        found = [Use(lever), Still(timeout=_SETTLE, name=f"cut_{r}")]
        if posed:
            found.append(Snapshot(f"out_{r}"))
        if expect:
            found += [Expect(cell, {"extended": "true"}) for cell in pistons]
        found += [Use(lever), Still(timeout=_SETTLE, name=f"back_{r}")]
        if posed:
            found.append(Snapshot(f"home_{r}"))
        if expect:
            found += [Expect(cell, block=_AIR) for cell in plants]
        return found

    for r in range(_YOUNG_ROUNDS):
        steps += [Place(cell, young) for cell in plants]
        steps += cut(r, True)
    steps += [Wait(_WAIT + _WAIT_PER_PLANT * n),
              Holds(chest, WART, _YOUNG_ROUNDS * n, name="counted")]
    steps += [Holds(cell, None, 0) for cell in hoppers]
    steps.append(loose)
    steps += [Place(cell, young) for cell in plants]
    steps += [Grow(cell, cell, _GROW, until=(cell, WART, {"age": "3"}))
              for cell in plants]
    steps.append(Wait(_GROW_WAIT))
    steps += [Expect(cell, {"age": "3"}, block=WART) for cell in plants]
    steps += cut(_YOUNG_ROUNDS, False)
    young_pieces = _YOUNG_ROUNDS * n
    steps += [Wait(_WAIT_RIPE + _WAIT_RIPE_PER_PLANT * n),
              Holds(chest, WART, at_least=young_pieces + _RIPE_LEAST * n,
                    at_most=young_pieces + _RIPE_MOST * n, name="ripe")]
    steps += [Holds(cell, None, 0) for cell in hoppers]
    steps.append(loose)
    steps += [Place(cell, ripe) for cell in plants]
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("harvest", tuple(steps))


def _rebuilt(count, casing, crop) -> PistonHarvester:
    """A row rebuilt through its constructor, which is how one
    unpickles."""
    return PistonHarvester(count, casing=casing, crop=crop)
