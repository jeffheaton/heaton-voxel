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
from ...geometry import Frame
from ...style import Mix
from . import stock
from .casing import at_cell, cross_of, keep
from .circuit import Circuit, Net, Port
from .parts import Part
from .scenario import Holds, Put, Scenario, Snapshot, Unchanged, Wake

__all__ = ["HopperRun"]

#: The circuit's name, and its twin's.
_NAME = "hopper run"
_TWIN_NAME = "hopper run, corner turned away"

#: The kind of the port items are put in by.
_ITEM_IN = "item_in"


#: The casing role of every cell of the floor course (``casing.ROLES``).
_ROLE = "course"


def _casing_cells(chest_across: int, corner_out: int) -> tuple:
    """The local cells of the casing course, in the order its parts are
    made: along out from the intake's floor to the corner, then along
    across to the chest's floor."""
    return (tuple((0, -1, out) for out in range(corner_out + 1))
            + tuple((across, -1, corner_out)
                    for across in range(1, chest_across + 1)))


class HopperRun:
    """Five hoppers carrying what is put in the first round a corner into a
    chest: the phase-2 slice of the machine program, the first rule whose
    work is items, small enough to run in every turn and long enough that
    each item takes four hops to arrive.

    ``casing`` names the block the run stands on, every cell of its floor
    course: an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, a :class:`~heaton_voxel.craft.style.Material`, kept as
    its block form, or a :class:`~heaton_voxel.craft.style.Mix` of blocks.
    It is always named, since a machine has no material default, and
    :attr:`casing` keeps a block's canonical state less what a block update
    derives (so ``minecraft:oak_slab[type=top]`` and
    ``minecraft:oak_slab[type=top,waterlogged=false]`` are one casing), or
    the Mix itself. Every cell of the course plays the casing role
    ``course`` (:mod:`.casing`), which :func:`.casing.keep` holds the
    casing to as the rule is made.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course the machine writes:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(0, -1, o)``, o 0..3; ``(a, -1, 3)``,     the casing, marked
    a 1..2                                      ``casing="course"``: 6
                                                cells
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
    by ``python tools/probe_machines.py --version 26.3 --all``, and again on
    2026-11-29 by the same command, every trace and measure as before).
    Its windows are 60 for the first and 640 for all 64: 64 x 8 for the
    line's throughput, 8 x 5 for its latency, and 88 to spare.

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

    **The cross-run** (:meth:`cross`) is the same run on the second member
    of its casing's class, which must pass as the run does: on stone it is
    andesite. In the game it did what the run on stone did in every frame
    -- the same scenario, the first and the last item in the chest after as
    many ticks -- and so it is the second member that opens the class to
    ``equivalent`` (:meth:`cases`). It does not show that the class's facts
    are complete: a behavior no generated record carries, which the two
    members happen to share, would split a third member of the class, and
    nothing run here could see it (``API.md``, what an open class shows).

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    **On a Mix** each casing cell is the Mix's pick at the world cell it
    stands in (:func:`.casing.at_cell`), in the rule's own terms, and the
    frame turns it as it turns every state: so a Mix-cased run has no
    unplaced circuit, and :meth:`circuit`, :meth:`twin` and :meth:`cases`
    refuse it, while :meth:`at` and :meth:`turned` lay it, the world cells
    found by the same run placed on the Mix's first entry. The picks
    are those of the frame it is given, and a circuit placed again keeps
    them at its new cells (``Circuit.turned`` composes the frames), where
    they are no longer the Mix's picks: place it once, by the frame it is
    to stand in, composed beforehand. Its layout differs from site to
    site, so no verdict of the game pins it: the most it earns is
    ``equivalent``, where every pick is of one casing class the verdict
    table holds open (``Circuit.class_digest``), and a Mix of blocks of
    two classes is ``static``, which the writer's default ``proof=``
    refuses.

    Refused as it is made, with nothing read: ``FROM_PALETTE``, ``None``
    or anything that is no block, Mix or Material (a ``TypeError``); text
    that does not parse (the parser's ``ValueError``); a block, property
    or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`), a Material's family
    with no block among its forms included; and, as an ``NBTError`` naming
    why -- a Mix's naming the entry -- a casing the run cannot stand on as
    it is written, or one that is no plain block
    (:meth:`.parts.Part.block`: slime, a piston arm, a stair naming its
    shape). :func:`.casing.unfit`, role ``course``, says which casings the
    run cannot stand on: nothing, fluid, a signal source, a signal reader,
    a block entity, a block that falls, one that changes by itself; one
    that does not stand anywhere, as a torch, a carpet, a ladder or a dirt
    path does not; one whose sides or distance its neighbors set; a snowy
    one; and a bed's half, live coral, frosted ice and a sponge. Stone,
    smooth stone, stone bricks, glass, dirt, podzol, planks, a log, a
    slab, a stair, a fence, a pane, a wall and bars -- iron, or copper that
    weathers no further, waxed or oxidized -- all carry it. A hopper and a
    chest stand on anything, so unlike a lamp switch's line the run asks
    nothing of the casing's top: a bottom slab, a fence or glass carries
    it. What it asks is that the casing stand as it is written whatever
    stands round it -- more of the course beside it, a hopper or the chest
    over it, and under it and to its sides whatever the world has -- and
    the rule is each block's, not each state's, so a state the game
    happens to leave (a huge mushroom block with every face false) is
    refused with the rest of its block.

    Immutable and hashable: equal to another when their casings are, a
    Mix by its own equality. A copy is the value itself, and a pickle
    rebuilds it through its constructor.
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
        set_(self, "_casing", keep(casing, _ROLE, rule="HopperRun",
                                   stands="its hoppers and chest stand on"))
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
    def casing(self) -> BlockState | Mix:
        """The block of the casing course: its canonical state less the
        properties a block update derives; or the Mix it is picked from."""
        return self._casing

    def _key(self) -> tuple:
        casing = self._casing
        if isinstance(casing, Mix):
            return (Mix, casing)
        return (casing.name, tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, HopperRun):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((HopperRun, self._key()))

    def __repr__(self) -> str:
        return f"<HopperRun casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, corner: str, picks=None) -> Circuit:
        """The L of :class:`HopperRun`'s docstring on this casing, its
        corner hopper sending its items ``corner``; with ``picks``,
        ``{local cell: BlockState}``, each casing cell the block it
        names."""
        chest_across, _, corner_out = self.CHEST
        casing = self._casing
        parts = [Part.block(cell, casing if picks is None else picks[cell],
                            casing=_ROLE)
                 for cell in _casing_cells(chest_across, corner_out)]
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

    def _unmixed(self) -> None:
        """The refusal of an unplaced circuit of a Mix-cased run."""
        if isinstance(self._casing, Mix):
            raise NBTError("HopperRun on a Mix is picked at the world cells "
                           "it stands in: place it with at(x, y, z) or "
                           "turned(frame)")

    def circuit(self) -> Circuit:
        """The hopper run, unplaced, named ``"hopper run"``: what a session
        places and what the game runs (:meth:`cases`). A run on a Mix has
        none, and is refused (``NBTError``)."""
        self._unmixed()
        return self._memoized("circuit", lambda: self._made(_NAME, "east"))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"hopper run, corner
        turned away"``: the same parts with the corner hopper sending its
        items west, out of the run, where it finds no container, so nothing
        put in the intake reaches the chest. It differs from :meth:`circuit`
        in the corner's cell alone. A run on a Mix has none, and is refused
        (``NBTError``)."""
        self._unmixed()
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

    def cross(self) -> BlockState | None:
        """The block of the cross-run: the second member of this casing's
        class (:func:`.casing.cross_of`, role ``course``) -- the first
        other state in the class's sorted order that the run can stand on,
        a different block or the same block in another state its class
        holds, with the same facts in the same Java class -- or None where
        the class has no other such member, and for a Mix, which has no one
        class. For ``minecraft:stone`` it is ``minecraft:andesite``. It
        reads the block registry, once a value."""
        return self._memoized(
            "cross", lambda: (cross_of(self._casing, _ROLE),))[0]

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the run, which
        must pass, and its twin, which must fail, in every frame; then,
        where :meth:`cross` names a block, ``hopper_run_cross``, the same
        run on that block, which must pass too. The cross-run is what opens
        the casing class to ``equivalent``: two layouts that differ only in
        casing of one class, each doing what the rule says in every frame,
        and a failing member closes the class (``proven.CLASSES``,
        ``proof.proof_of``). A run on a Mix is run as no case, and is
        refused (``NBTError``) before anything else is asked."""
        self._unmixed()
        scenarios = self.scenarios()
        found = (("hopper_run", self.circuit(), scenarios, "pass"),
                 ("hopper_run_twin", self.twin(), scenarios, "fail"))
        cross = self.cross()
        if cross is None:
            return found
        return found + (("hopper_run_cross",
                         type(self)(casing=cross).circuit(), scenarios,
                         "pass"),)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The hopper run stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its intake at ``(x, y + 1, z)``; on
        a Mix, :meth:`turned` by ``Frame((x, y, z))``."""
        if isinstance(self._casing, Mix):
            return self._picked(Frame((x, y, z)))
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The hopper run placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its intake: ``self.circuit().turned(frame)``. On
        a Mix, each casing cell is the Mix's pick at the world cell it
        stands in, read in the rule's own terms and turned by the frame."""
        if isinstance(self._casing, Mix):
            return self._picked(frame)
        return self.circuit().turned(frame)

    def _picked(self, frame) -> Circuit:
        """The run on a Mix placed by ``frame``: each casing cell
        :func:`.casing.at_cell` at its world cell, the world cell where
        the same run on the Mix's first entry stands it, so the one rule
        of where a local cell lands stays the circuit's."""
        mix = self._casing
        stand = self._memoized(
            "stand", lambda: type(self)(casing=mix.entries[0][0]).circuit())
        stood = stand.turned(frame)
        chest_across, _, corner_out = self.CHEST
        picks = {cell: at_cell(mix, stood.world_cell(cell))
                 for cell in _casing_cells(chest_across, corner_out)}
        return self._made(_NAME, "east", picks).turned(frame)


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
