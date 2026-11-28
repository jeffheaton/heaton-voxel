"""Item routes: the machines that carry items from one container to
another.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. Phase 2 holds one rule,
:class:`HopperRun`, the slice that first put items to the game; it answers
no request of the catalog (``catalog.RULES``), and the catalog's item
machines join it here as their phase builds them.

**Where each design came from.**

* ``HopperRun``: hoppers carrying what is put in the first, one item each 8
  game ticks (``HopperBlockEntity.MOVE_ITEM_SPEED``), into a chest -- the
  game's own ``HopperBlock`` and ``HopperBlockEntity``. Ours: the L and its
  casing course. Its verdicts: ``fixtures/machines/itemways.json``.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ....schem.structure import STRUCTURE_VOID
from ..._plan import refuse_many
from ...block_facts import (
    classes_of,
    family_of,
    footing,
    holds_fluid,
    mechanics,
)
from ...blockinfo import check_state, falls
from ...style import FROM_PALETTE
from .._common import _derived, _empty
from . import stock
from .circuit import Circuit, Net, Port
from .parts import Part
from .scenario import Holds, Put, Scenario, Snapshot, Unchanged, Wake

__all__ = ["HopperRun"]

#: The circuit's name, and its twin's.
_NAME = "hopper run"
_TWIN_NAME = "hopper run, corner turned away"

#: The kind of the port items are put in by.
_ITEM_IN = "item_in"


#: Where the block a footing's side names stands, from the block it holds.
_WHERE = {"down": "the block under it", "up": "the block over it",
          "north": "the block to its north", "south": "the block to its south",
          "west": "the block to its west", "east": "the block to its east"}

#: The properties a state's neighbors set at a block update, each mapped
#: to the word a refusal says for it: the six sides -- a huge mushroom
#: block's faces, each set false toward one of its own kind
#: (``HugeMushroomBlock.updateShape``), a tripwire's joins
#: (``TripWireBlock.updateShape``), the joins of bars
#: (``IronBarsBlock.updateShape``) -- and a leaf's distance from a log,
#: which ``LeavesBlock.updateShape`` schedules the tick to set from the
#: logs and leaves round it (javap 26.3). A property
#: :func:`~.._common._derived` names for its block -- a fence's, a pane's,
#: a wall's or bars' sides, iron or copper -- is the circuit's to settle, as
#: the lower tier's ``connect_blocks`` settles it, and refuses nothing.
_SET_BY_NEIGHBORS = {"north": "sides", "south": "sides", "west": "sides",
                     "east": "sides", "up": "sides", "down": "sides",
                     "distance": "distance"}

#: What the game does to a block of each of these classes standing in a
#: casing course -- more of itself beside it, a hopper or the chest over
#: it, no water of the run's anywhere -- at the block update that reaches
#: it, which no generated fact says, each read off the jar (javap 26.3).
#: These are the blocks that stand anywhere (``block_facts.footing`` gives
#: them ``()``) and still change in a course; the others of their kind --
#: a tall plant's lower half, an attached stem, live coral on a floor or a
#: wall -- need something to stand on, and are refused before this is read.
_CHANGED = {
    "AbstractBedBlock": ("it is one half of a bed, which the game takes "
                         "away without its other half beside it "
                         "(AbstractBedBlock.updateShape)"),
    "CoralBlock": ("it is live coral, which the game turns dead with no "
                   "water beside it (CoralBlock.updateShape schedules the "
                   "tick), and the run holds none"),
    "FrostedIceBlock": ("it melts when frosted ice beside it changes and "
                        "fewer than two stand beside it "
                        "(FrostedIceBlock.neighborChanged), as at either "
                        "end of the course"),
    "SpongeBlock": ("a change beside it makes it soak up any water near it "
                    "and turn wet (SpongeBlock.neighborChanged)"),
}


def _held_by(held) -> str:
    """The words for a casing whose footing is not ``()``: the sides it
    names, any one of which holds the block, or the rule the generated
    facts do not model."""
    if isinstance(held, str):
        return (f"what holds it up is a rule the generated facts do not "
                f"model (block_facts.footing: {held.partition(':')[2]}), "
                f"and a casing must stand by itself, whatever stands round "
                f"it")
    where = " or ".join(_WHERE[side] for side, _ in held)
    return (f"it stands only where {where} holds it (block_facts.footing), "
            f"and a casing must stand by itself, whatever stands round it")


def _unfit(state: BlockState) -> str | None:
    """Why ``state``, complete and canonical, cannot be a hopper run's
    casing course, or None: the first of these that applies, read off the
    generated facts (:mod:`~heaton_voxel.craft.block_facts`), or off the
    game's own code where a row names it (javap 26.3).

    1. any of the game's airs or a structure void: nothing for the run to
       stand on;
    2. a state holding fluid, a waterlogged one included;
    3. a signal source: a hopper it powers is locked, and moves nothing
       (``HopperBlock.checkPoweredState`` sets ``enabled`` from
       ``Level.hasNeighborSignal``, javap 26.3);
    4. it reads a signal (``family_of``), so a signal reaching the casing
       would change it;
    5. it holds a block entity;
    6. it falls where nothing holds it up (``blockinfo.falls``);
    7. it takes random ticks: it changes by itself;
    8. it does not stand anywhere: a casing's footing must be ``()``, and
       ``block_facts.footing`` names the sides that hold it -- the block
       under it, over it or beside it -- or a rule the generated facts do
       not model;
    9. it holds what its neighbors set at a block update and the circuit
       does not settle (:data:`_SET_BY_NEIGHBORS`): its sides, or a leaf's
       distance;
    10. it is snowy, which the block over it sets
        (``SnowyBlock.updateShape``), and a hopper or the chest is no snow;
    11. its class changes it in a course of itself (:data:`_CHANGED`): a
        bed's half, live coral, frosted ice, a sponge.

    A hopper and a chest stand on anything (``block_facts.footing`` gives
    each ``()``), so unlike a lamp switch's line the run asks nothing of
    the casing's top: a bottom slab, a fence or glass carries it. What it
    asks is that the casing stand as it is written whatever stands round
    it: more of the course beside it, a hopper or the chest over it, and
    under it and to its sides whatever the world has. So a casing stands
    anywhere (row 8). A block the world's ground holds up -- a torch, a
    carpet, a candle -- would be kept only where the ground holds it, and
    the writer's survival audit judges that only for the blocks it has a
    rule for (``survey.unsupported``: a torch and a carpet, not a candle);
    a block held from over it or beside it hangs on the run's own cells.
    Rows 9 to 11 are blocks that do stand anywhere and still change in a
    course. The rule is each block's, not each state's, so a state the
    game happens to leave -- a huge mushroom block with every face false
    -- is refused with the rest of its block."""
    name, properties = state.name, state.properties
    if _empty(state) or name == STRUCTURE_VOID:
        return "it is nothing for the run to stand on"
    if holds_fluid(name, properties):
        return "it holds fluid, which is nothing for the run to stand on"
    found = mechanics(name, properties)
    if found.source:
        return ("it gives a signal of its own, and a hopper it powers is "
                "locked (HopperBlock.checkPoweredState)")
    family = family_of(name)
    if family is not None:
        return (f"it reads a signal ({family}), so a signal reaching the "
                f"casing would change it")
    if found.block_entity:
        return "it holds a block entity"
    if falls(name):
        return "it falls where nothing holds it up"
    if found.random_ticks:
        return "it changes by itself (it takes random ticks)"
    held = footing(name, properties)
    if held != ():
        return _held_by(held)
    settled = _derived(name)
    neighbors = sorted({_SET_BY_NEIGHBORS[key] for key in properties
                        if key in _SET_BY_NEIGHBORS and key not in settled})
    if neighbors:
        verb = "is" if neighbors == ["distance"] else "are"
        return (f"its {' and '.join(neighbors)} {verb} set by its neighbors "
                f"at a block update, which the circuit does not settle")
    if properties.get("snowy") == "true":
        return ("the block over it sets snowy (SnowyBlock.updateShape), and "
                "a hopper or a chest is no snow")
    for kind in classes_of(name):
        why = _CHANGED.get(kind)
        if why is not None:
            return why
    return None


def _casing(casing) -> BlockState:
    """``casing`` as a hopper run keeps it, or the refusal saying why it
    cannot be one: a block named at the call -- an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)`` --
    that the game has (:func:`~heaton_voxel.craft.blockinfo.check_state`),
    fit to be the run's course (:func:`_unfit`) and a plain block
    (:meth:`~.parts.Part.block`). Kept as its canonical state less the
    properties a block update derives, which the circuit settles: so two
    spellings of one block are one casing."""
    if casing is FROM_PALETTE:
        raise TypeError("HopperRun's casing is named at the call, not read "
                        "from a Builder's palette: a machine has no material "
                        "default, so pass the block's id")
    if casing is None:
        raise TypeError("HopperRun's casing is None, which names no block: "
                        "name the block its hoppers and chest stand on, as "
                        "casing='minecraft:stone'")
    refuse_many(casing)
    if not isinstance(casing, (str, BlockState, tuple)):
        raise TypeError(f"HopperRun's casing is a block -- an id, a "
                        f"BlockState or (name, properties) -- not {casing!r}")
    given = check_state(casing)
    written = given.canonical()
    why = _unfit(written)
    if why is not None:
        raise NBTError(f"HopperRun refuses casing={written}: {why}")
    try:
        Part.block((0, -1, 0), given, casing=True)
    except NBTError as error:
        raise NBTError(f"HopperRun refuses casing={written}: "
                       f"{error}") from None
    skip = _derived(written.name)
    return BlockState(written.name, {key: value for key, value
                                     in written.properties.items()
                                     if key not in skip})


class HopperRun:
    """Five hoppers carrying what is put in the first round a corner into a
    chest: the phase-2 slice of the machine program, the first rule whose
    work is items, small enough to run in every turn and long enough that
    each item takes four hops to arrive.

    ``casing`` names the block the run stands on, every cell of its floor
    course: an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``. It is always named, since a machine has no material
    default, and :attr:`casing` keeps its canonical state less what a block
    update derives (so ``minecraft:oak_slab[type=top]`` and
    ``minecraft:oak_slab[type=top,waterlogged=false]`` are one casing).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course the machine writes:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(0, -1, o)``, o 0..3; ``(a, -1, 3)``,     the casing, marked
    a 1..2                                      ``casing=True``: 6 cells
    ``(0, 0, 0)`` (:attr:`INTAKE`),             a hopper into south,
    ``(0, 0, 1)``, ``(0, 0, 2)``                empty
    ``(0, 0, 3)`` (:attr:`CORNER`),             a hopper into east, empty
    ``(1, 0, 3)``
    ``(2, 0, 3)`` (:attr:`CHEST`)               a chest, its front north,
                                                empty
    ==========================================  ========================

    12 cells in a 3 x 2 x 4 box; :attr:`HOPPERS` are the five hoppers in the
    order items pass them. Each hopper's block entity is written at
    ``TransferCooldown`` 0, what every idle hopper holds once the game has
    ticked it (``HopperBlockEntity.pushItemsTick`` sets 0 wherever the
    hopper is not counting down, javap 26.3), so the run stands at rest as
    it is written. One port, ``in``, at the intake, met from above: items
    put into the intake, by hand or by whatever stands over it. One net,
    ``items``, of kind ``items``, from the intake to the chest: the route
    the static check follows hopper by hopper
    (:func:`~heaton_voxel.craft.redstone.unreached_items`). No volume, no
    expects, no needs, and no signal source: a hopper reads a signal only to
    lock, and nothing of the run gives one, so it declares no signal net.

    **Timing**, by the bytecode (javap 26.3): a hopper acts on a tick its
    cooldown has run out, moves one item, and then waits
    ``HopperBlockEntity.MOVE_ITEM_SPEED`` -- 8 ticks, :attr:`PERIOD` --
    before it acts again; a hopper that was empty when an item arrived acts
    7 ticks after it (``tryMoveInItem`` sets its cooldown to 8, less one
    where it has already ticked that game tick, and ``pushItemsTick``
    counts down before it acts). So the intake passes on its k-th item
    ``1 + 8 (k - 1)`` ticks after the put, and each item takes four hops of
    7 ticks to reach the chest: the first at 29 and the 64th at 533, 63
    items of 8 ticks, 504, apart in every turn. :meth:`scenarios` measures
    both, as ``first_in_chest`` and ``all_in_chest``, and the game's own
    numbers are the bytecode's: 29 and 533 in each of the eight turns, in
    every copy of two launches of five repeats, as its family's fixture
    holds them (``fixtures/machines/itemways.json``, vendored on 2026-11-28
    by ``python tools/probe_machines.py --version 26.3 --all``). Its windows
    are 60 for the first and 640 for all 64: 64 x 8 for the line's
    throughput, 8 x 5 for its latency, and 88 to spare.

    **Why an L whose arms differ.** The run's arms are four and three cells
    long, so no turn of it is its mirror image: its eight turns are eight
    layouts, each one its own structure in the game. Nothing in it is
    positional -- it holds no dust and no piston, the blocks whose updates
    meet their neighbors in an order a site's position sets -- so a verdict
    of it covers every site.

    **The twin** (:meth:`twin`) is the same parts with the corner hopper
    turned to send its items west, out of the run, where it finds no
    container: what comes down the first arm piles up in the corner, the
    chest stays empty, and ``carry`` fails in every turn. At rest every
    cell of it stands as the game leaves it, so no rest check can refuse
    it; the static check of its items net finds the chest unreached and
    the hoppers of the first arm stranded.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a ``Mix`` or a ``Material``
    (a ``TypeError``, as every machine role refuses one in phase 2),
    ``FROM_PALETTE``, ``None`` or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's ``ValueError``);
    a block, property or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing the run cannot stand on as it is
    written, or one that is no plain block (:meth:`.parts.Part.block`:
    slime, a piston arm, a stair naming its shape). :func:`_unfit` says
    which casings the run cannot stand on: nothing, fluid, a signal source,
    a signal reader, a block entity, a block that falls, one that changes
    by itself; one that does not stand anywhere, as a torch, a carpet, a
    ladder or a dirt path does not; one whose sides or distance its
    neighbors set; a snowy one; and a bed's half, live coral, frosted ice
    and a sponge. Stone, smooth stone, stone bricks, glass, dirt, podzol,
    planks, a log, a slab, a stair, a fence, a pane, a wall and bars --
    iron, or copper that weathers no further, waxed or oxidized -- all carry
    it.

    Immutable and hashable: equal to another when their casings are. A
    copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The hopper items are put in: local (across, up, out), designed
    #: facing south.
    INTAKE = (0, 0, 0)
    #: The hopper where the run turns, from along out to along across.
    CORNER = (0, 0, 3)
    #: The chest the items come to.
    CHEST = (2, 0, 3)
    #: The five hoppers, in the order items pass them.
    HOPPERS = ((0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 0, 3), (1, 0, 3))
    #: Game ticks a hopper waits after it moves an item:
    #: ``HopperBlockEntity.MOVE_ITEM_SPEED`` (javap 26.3).
    PERIOD = 8

    __slots__ = ("_casing", "_memo")

    def __init__(self, *, casing):
        set_ = object.__setattr__
        set_(self, "_casing", _casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a HopperRun is immutable")

    def __delattr__(self, name):
        raise AttributeError("a HopperRun is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "HopperRun":
        return self

    def __deepcopy__(self, memo) -> "HopperRun":
        return self

    def __reduce__(self):
        return _rebuilt_hopper_run, (self._casing,)

    # -- what it is ----------------------------------------------------------

    @property
    def casing(self) -> BlockState:
        """The block of the casing course: its canonical state less the
        properties a block update derives."""
        return self._casing

    def _key(self) -> tuple:
        return (self._casing.name,
                tuple(sorted(self._casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, HopperRun):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((HopperRun, self._key()))

    def __repr__(self) -> str:
        return f"<HopperRun casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, corner: str) -> Circuit:
        """The L of :class:`HopperRun`'s docstring on this casing, its
        corner hopper sending its items ``corner``."""
        chest_across, _, corner_out = self.CHEST
        casing = self._casing
        parts = [Part.block((0, -1, out), casing, casing=True)
                 for out in range(corner_out + 1)]
        parts += [Part.block((across, -1, corner_out), casing, casing=True)
                  for across in range(1, chest_across + 1)]
        first, second, third, _, last = self.HOPPERS
        parts += [Part.hopper(cell, into="south")
                  for cell in (first, second, third)]
        parts.append(Part.hopper(self.CORNER, into=corner))
        parts.append(Part.hopper(last, into="east"))
        parts.append(Part.chest(self.CHEST, front="north"))
        return Circuit(
            parts, name=name,
            ports=[Port("in", self.INTAKE, "up", _ITEM_IN)],
            nets=[Net("items", (self.INTAKE,), (self.CHEST,), kind="items")])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The hopper run, unplaced, named ``"hopper run"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, "east"))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"hopper run, corner
        turned away"``: the same parts with the corner hopper sending its
        items west, out of the run, where it finds no container, so nothing
        put in the intake reaches the chest. It differs from :meth:`circuit`
        in the corner's cell alone."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, "west"))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(carry,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes: the run is written at rest, and its
           containers' contents, which move at rest, are not counted;
        2. 64 of ``stock.CARGO`` are put into the intake's first slot, as a
           player puts them;
        3. the chest holds exactly one of them within 60 ticks of the put,
           the ticks it took measured as ``first_in_chest`` (29 by the
           bytecode's arithmetic, and 29 in every turn the game was given,
           as ``fixtures/machines/itemways.json`` holds it);
        4. it holds all 64 within 640, measured as ``all_in_chest`` (533,
           by the same arithmetic and in the same fixture);
        5. then every hopper holds none: nothing is left behind;
        6. and every state of the box stands as it did at rest.

        Each window counts from the put, and no step needs a player, the
        sky or a dimension."""
        return (_carry(),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the run, which
        must pass, and its twin, which must fail, in every frame."""
        scenarios = self.scenarios()
        return (("hopper_run", self.circuit(), scenarios, "pass"),
                ("hopper_run_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The hopper run stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its intake at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The hopper run placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its intake: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _carry() -> Scenario:
    """HopperRun's one scenario (:meth:`HopperRun.scenarios`), built
    once."""
    intake, chest = HopperRun.INTAKE, HopperRun.CHEST
    return Scenario("carry", (
        Snapshot("rest"),
        Wake(),
        Put(intake, stock.CARGO, 64),
        Holds(chest, stock.CARGO, 1, within=60, name="first_in_chest"),
        Holds(chest, stock.CARGO, 64, within=640, name="all_in_chest"),
        *(Holds(hopper, stock.CARGO, 0) for hopper in HopperRun.HOPPERS),
        Unchanged("rest"),
    ))


def _rebuilt_hopper_run(casing) -> HopperRun:
    """A hopper run rebuilt through its constructor, which is how one
    unpickles."""
    return HopperRun(casing=casing)
