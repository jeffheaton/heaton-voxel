"""Item routes: the machines that carry items from one container to
another.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. Phase 2 holds one rule,
:class:`HopperRun`, the slice that first put items to the game; it answers
no request of the catalog (``catalog.RULES``), and the catalog's item
machines join it here as their phase builds them. :class:`ItemSorter`, the
first of those, answers "item sorter, overflow, chained", and
:class:`HopperClock`, a clock whose beat is items crossing between two
hoppers, answers "hopper clock".

**Where each design came from.**

* ``HopperRun``: hoppers carrying what is put in the first, one item each 8
  game ticks (``HopperBlockEntity.MOVE_ITEM_SPEED``), into a chest -- the
  game's own ``HopperBlock`` and ``HopperBlockEntity``. Ours: the L and its
  casing course. Its verdicts: ``fixtures/machines/itemways.json``.
* ``ItemSorter``: the slice's arrangement -- a filter hopper read by a
  comparator, two dust on blocks and a third a step down, a repeater back
  under them into the block that holds a torch, the torch under the block
  beside the lower hopper -- is the long-standing community item sorter
  (Minecraft Wiki, "Tutorial: Hopper", item sorter). Nothing was
  downloaded or copied: it was rebuilt from the game's own rules (javap
  26.3, and the vendored fixtures) and is run by the harness. Ours: the
  lead hopper, the gate hopper kept loaded, the chest beside the gate,
  the plinth, and the filter's count, derived from
  :func:`.analog.items_for`.
* ``HopperClock``: two hoppers passing items back and forth, one locked at
  a time -- the game's own ``HopperBlockEntity``, ``HopperBlock`` and
  ``ComparatorBlock``. The well-known hopper clock keeps its direction in a
  redstone block between two sticky pistons, which cannot be written at
  rest, since one piston stands out; ours is the latch of two comparators
  in subtract mode, each reading one hopper with that hopper's own lock
  line at its side, the line the other comparator drives, and the torch
  that holds it.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ..._plan_entry import refuse_many
from ...block_facts import facts
from ...blockinfo import check_state
from ...contents import Stack
from ...geometry import Frame
from ...item_registry import ITEM_IDS
from ...iteminfo import check_item, stack_size
from ...style import FROM_PALETTE, Mix
from . import stock
from .analog import items_for
from .casing import _pair, at_cell, cross_of, keep
from .circuit import HAND, Circuit, Net, Port, Tiles
from .parts import Part
from .scenario import (Expect, Holds, Put, Sample, Scenario, Snapshot,
                       Unchanged, Use, Wait, Wake)

__all__ = ["HopperClock", "HopperRun", "ItemSorter"]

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


#: The sorter's circuit name, and its twin's.
_SORTER_NAME = "item sorter"
_SORTER_TWIN_NAME = "item sorter, lock never lifts"

#: The rule's name, as its refusals say it.
_SORTER = "ItemSorter"

#: The casing role of every casing cell of the sorter (``casing.ROLES``).
_SORTER_ROLE = "line"

#: The sorter's own rows for its casing, beyond the role ``line``.
_SORTER_NOT_A_CONDUCTOR = (
    "it carries no signal, and each slice's lock is power passed through "
    "it: from the line's last dust to the repeater, from the repeater to "
    "the block that holds the torch, and from the torch to the block "
    "beside the gate")
_SORTER_NO_TORCH = (
    "a wall torch does not hang on it: each slice's torch hangs on the side "
    "of a casing block, which must be sturdy there")

#: The fewest items of one kind a five-slot hopper reads as 3, less the
#: four named sticks and one more, so that it reads 2 at rest and 3 the
#: moment one item of its kind arrives: 41.
_FILTER_COUNT = items_for(3, slots=5) - 1 - 4

#: What a stray is chosen from, the first not among a sorter's items; a
#: sorter of four or more kinds that sorts all four takes the first item the
#: game has, in id order, that stacks to 64 and that it neither sorts nor
#: holds as its filters' sticks (:attr:`ItemSorter.stray`).
_STRAY_CANDIDATES = (stock.STRAY, stock.STRAY_ELSE, stock.SORTED_FIRST,
                     stock.SORTED_SECOND)

#: Ticks the scenario waits past the last item's arithmetic.
_SORT_SLACK = 40

#: Slice 0's cells, its tiles' unit: its 18 parts' cells, in the order the
#: class docstring's table gives them, then the two its volume keeps.
_SLICE_CELLS = ((0, 3, 0), (0, 2, 0), (0, 2, 1), (0, 2, 2), (0, 2, 3),
                (0, 1, 4), (0, 1, -1), (0, 1, 0), (0, 1, 1), (0, 1, 2),
                (0, 1, 3), (0, 0, -1), (0, 0, 0), (0, 0, 1), (0, 0, 2),
                (0, 0, 3), (0, 0, 4), (0, -1, 3), (0, 2, -1), (0, 2, 4))


class ItemSorter:
    """A line of filter slices under a stream of hoppers, each slice
    sorting one item kind into its own chest, and everything else passing
    on to an overflow chest at the end: the catalog's "item sorter,
    overflow, chained", built for any number of kinds, one or more, the
    game having run one, two and three (:attr:`KINDS`).

    ``items`` is one or more item ids in stream order -- the first slice
    sorts the first -- and ``casing`` the one block every casing cell is,
    an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, always named, since a machine has no material default,
    and kept as its canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused: a sorter in
    another casing than the one the game ran is ``static``, and one picked
    cell by cell would be another layout at every site. Every casing cell
    plays the role ``line`` (:mod:`.casing`). :attr:`SAMPLE` is the three
    kinds the catalog's samples sort, ``(stock.SORTED_FIRST,
    stock.SORTED_SECOND, stock.SORTED_THIRD)``, and :attr:`FILTER_NAME`
    the custom name its filter's sticks carry.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and a player standing
    north of the chests; slice ``i`` stands at across ``i``, ``n`` is the
    number of kinds:

    =======================================  ===============================
    cells                                    part
    =======================================  ===============================
    ``(-1, 3, 0)`` (:attr:`LEAD`)            a hopper into east, empty: the
                                             intake
    ``(i, 3, 0)``, :attr:`streams`           a hopper into east, empty
    ``(n, 3, 0)``, :attr:`overflow`          a chest, its front north, empty
    ``(-1, 2, 0)``, ``(n, 2, 0)``            casing under the lead and the
                                             overflow chest
    ``(i, 2, 0)``, :attr:`filters`           a hopper into south, holding
                                             :attr:`FILTER_COUNT` (41) of
                                             its kind, then four
                                             ``stock.FILTER`` named
                                             :attr:`FILTER_NAME`
    ``(i, 2, 1)``                            a comparator toward south,
                                             powered, output 2
    ``(i, 2, 2)``, ``(i, 2, 3)``             dust d1 and d2
    ``(i, 1, 4)``                            dust d3, a step down from d2
    ``(i, 1, -1)``, :attr:`chests`           a chest, its front north, empty
    ``(i, 1, 0)``, :attr:`gates`             a hopper into north, locked
                                             (``enabled=false``), holding one
                                             of its kind
    ``(i, 1, 1)`` K, ``(i, 1, 2)``,          casing: over the torch, under
    ``(i, 1, 3)``                            d1, under d2
    ``(i, 0, -1)``, ``(i, 0, 0)``            casing: the plinth under the
                                             chest and the gate
    ``(i, 0, 1)``                            a wall torch on the block south
                                             of it, lit
    ``(i, 0, 2)`` B                          casing: holds the torch, fed by
                                             the repeater
    ``(i, 0, 3)``                            a repeater toward north, delay 1
    ``(i, 0, 4)`` X                          casing: d3 stands on it, the
                                             repeater reads it
    ``(i, -1, 3)``                           casing under the repeater
    =======================================  ===============================

    ``18 n + 4`` cells in an ``(n + 2) x 5 x 6`` box, every casing cell
    marked ``casing="line"``, built by a loop of parts: the ends are no
    unit, so it is no :meth:`.circuit.Circuit.tiled`, but it declares its
    tiles (:class:`.circuit.Tiles`): the unit is slice 0, its 18 cells and
    the two its volume keeps, ``(0, 2, -1)`` and ``(0, 2, 4)``, stepped
    :attr:`STEP`, ``(1, 0, 0)``; the head the lead, the casing under it
    and the cell over it; the tail the overflow chest, the casing under it
    and the cell over it; and the item class its kinds, so slices that
    sort different kinds are one unit and a sorter of any number of kinds
    has one tiling. Its volume keeps
    ``(i, 2, -1)``, ``(n, 4, 0)`` and ``(-1, 4, 0)`` for ``access`` -- a
    chest opens only under no conductor, and the lead is put into from
    above -- and ``(i, 2, 4)`` ``clear``, since a conductor there cuts d2
    from d3. One port, ``in``, at the lead, met from above (``item_in``),
    and one net, ``items``, of kind ``items``, from the lead to every
    chest and the overflow chest. It holds no lever, and so no signal net.
    Every hopper is written with its block entity at ``TransferCooldown``
    0, as :meth:`.parts.Part.hopper` writes one, the stream hoppers and
    the lead holding nothing.

    **Where it came from.** The slice's arrangement -- a filter hopper read
    by a comparator, two dust on blocks and a third a step down, a repeater
    back under them into the block that holds a torch, the torch under the
    block beside the lower hopper -- is the long-standing community item
    sorter (Minecraft Wiki, "Tutorial: Hopper", item sorter), recalled by
    the design's review as the standard tileable slice cell for cell.
    Nothing was downloaded or copied for it: the slice was rebuilt from the
    game's own rules, each step below the game's code (javap 26.3) or a
    vendored fixture, and it is run by the harness. Ours are five things:
    the lead hopper; the gate hopper kept loaded, so the chest gains
    exactly what went in; the chest beside the gate; the plinth; and the
    filter's count, derived from :func:`.analog.items_for` and never a
    literal. Whether a re-derived standard arrangement meets the program's
    rule against copied grids is the owner's to say.

    **The reading.** ``AbstractContainerMenu.getRedstoneSignalFromContainer``
    sums each stack's count over its stack size in float, divides by the
    slots, and ``Mth.lerpDiscrete(f, 0, 15)`` is ``floor(14 f) + (f > 0)``
    (javap 26.3). A hopper of 41 and four ones reads 2, one more reads 3,
    and 64 and four ones still reads 3: :func:`.analog.items_for` (3,
    ``slots=5``) is 46, which less the four sticks and one more is
    :attr:`FILTER_COUNT`, and ``fixtures/redstone.json`` holds that model to
    the game. The sticks are custom-named, so no stream item joins them and
    the reading never passes 3.

    **The threshold.** At output 2 the comparator gives d1 2, d2 1 and d3
    0. At 3, d3 is 1, so X is powered, the repeater turns on, B is
    powered, the torch on B goes out, K above it loses the torch's direct
    signal (``RedstoneTorchBlock.getDirectSignal``: down only, to the block
    over it), and the gate beside K unlocks (``HopperBlock.checkPoweredState``:
    ``ENABLED`` is ``!hasNeighborSignal``). A neighbor slice's dust joins
    sideways: a 3 beside a 2 gives the neighbor 2, its own rest value, which
    is why the rest reading is 2 and not 1.

    **One item a visit.** ``HopperBlockEntity.tryMoveItems`` acts only off
    its cooldown and ``ENABLED``, pushes, then pulls, then ``setCooldown(8)``
    (``MOVE_ITEM_SPEED``). Unlocked, the gate pushes the one item it holds
    into its chest and pulls one from the filter in the same act. The
    filter falls to 41, the comparator (``getDelay`` 2) reads 2 two ticks
    on, the repeater (delay 1, ``DELAY * 2``) goes off two after, and the
    torch (``TOGGLE_DELAY`` 2) lights two after that: locked 6 ticks after
    the pull, before the gate's next act at 8. So at rest every filter holds
    41 and every gate 1, and what goes in is what the chest gains: the
    machine keeps 42 of each kind and is written that way. A run of one
    kind does not flicker the torch out: the repeater's re-light tick
    (``TickPriority.HIGH``) runs before the torch's (``NORMAL``), so the
    gate stays open, and 64 in a row arrived 8 ticks apart.
    ``MAX_RECENT_TOGGLES`` 8 in ``RECENT_TOGGLE_TIMER`` 60 was never met.

    **No full filter, by what it stores.** The order the game ticks block
    entities in decides nothing here only while no filter is full: a full
    filter takes nothing until the gate under it makes room, on the gate's
    own schedule, and where that room comes in the tick a stream hopper
    pushes on, the order decides whether the filter or the line takes the
    item (``scenario.ticker_ordered``, the tap, says why). The sorter rules
    a full filter out by what it writes: each filter is written holding
    :attr:`FILTER_COUNT`, 41 of its kind in its first slot, 23 short of
    the 64 it stacks to, and the four named sticks one to a slot, so it has
    room as written and the stream's items of its kind join its first
    slot; and the gate under it is written at ``TransferCooldown`` 0 and
    locked (``enabled=false``), so at rest it drains nothing on a stored
    schedule, reads as an idle hopper, and pulls only as the filter's
    reading of 3 lifts the lock, one item a visit, back to 41. A filter
    fills to 64 only in play, behind a full sort chest and a full gate,
    which is the first of the things below that it is honest about.

    **Timing**, in the order a placed structure ticks it (the filter, a
    block lower, before the hopper feeding its stream hopper): the lead
    pushes its k-th item at ``1 + 8 (k - 1)`` ticks after the put; an item
    reaches the next stream hopper 7 ticks a hop later (``tryMoveInItem``:
    ``8 - k``); the filter pulls it the next tick; and the chest gains an
    item 6 ticks after that. So an item of kind ``i`` lands in its chest
    ``7 i + 7`` ticks after the lead pushes it, and one for the overflow
    chest ``7 n`` after. :meth:`measures` works the scenario's out:

    =====  =====================================================
    n      measures, in tick order
    =====  =====================================================
    1      ``first_0`` 32, ``all_0`` 728, ``overflow`` 856
    2      ``first_0`` 32, ``first_1`` 551, ``all_1`` 671,
           ``all_0`` 728, ``overflow`` 863
    3      ``first_0`` 32, ``overflow`` 38, ``first_1`` 551,
           ``all_1`` 671, ``all_0`` 728, ``first_2`` 750,
           ``all_2`` 870
    =====  =====================================================

    The game gave the row for three kinds exactly, in all eight frames, in
    a development run of 2026-11-29; in the other ticker order every
    ``first_i`` and ``all_i`` is one tick less and ``overflow`` the same.

    **What it is honest about.**

    * It sorts while the line runs free. With a full sort chest the gate
      beside it fills first: a hopper pulls whether or not its push landed
      (``tryMoveItems`` pulls unless ``inventoryFull``, javap 26.3), so
      each item of that kind goes into the gate, one a visit, until it
      holds 320, five stacks; only then does the filter fill from 41 to
      64, and only then does that kind pass to the overflow chest, the
      first of it to pass being the 343rd to arrive after the chest
      filled. Once the chest has room the gate pushes one and pulls one a
      visit, so it keeps what it took, and the chest gains less than went
      in, by up to 319, until the gate is emptied by hand back to its one.
      With a full overflow chest the stream backs up and a kind can slip
      past its filter. Read off the bytecode, not run.
    * A stick named "filter" sent down the line is taken by the first
      slice, whose filter's sticks it joins (``tryMoveInItem`` merges only
      a stack of the same item and components, so no other item does);
      that slice reads 3, and its gate, pulling from the filter's first
      slot first (``suckInItems`` walks the slots in order), takes one of
      its kind into the chest. So each such stick sends one item of the
      kind into the chest for good, and the filter rests one item of its
      kind lower. After 41 of them its kind is gone, and its first slot,
      empty, takes whatever passes over it, which its gate then sends into
      its chest: that slice sorts everything. Read off the bytecode, not
      run.
    * Items go in at the lead only. A stack put straight into a stream
      hopper over a filter is half pushed on, and which half the order the
      game ticks block entities in decides.
    * Single chests, 27 stacks a kind; a double chest is M4's part.
    * It is run for stacks of 64 only, in the kinds and casing of its
      catalog samples, at one, two and three kinds. Its tiles name its
      kinds as their item class, so once the game has run its tiling at
      those counts (``proven.TILINGS``) a sorter of four or more kinds is
      ``tiled`` and one of up to three other kinds that stack to 64, or the
      same kinds in another order, ``equivalent`` (``proof.proof_of``'s
      tiled path); until then each is ``static``. Another casing is
      ``static`` and refused until ``tools/bench_machine.py --record`` runs
      it.
    * The static checks do not judge its items net -- whether a gate is
      locked at rest, and what a comparator reads there, change with time,
      which the static model does not follow -- and the result says so.
    * Both of two neighboring filters reading 3 at once is asked only at
      the scenario's one boundary (:meth:`scenarios`).
    * Its scenario feeds the first three kinds only, the lead having five
      slots, so a run of a sorter of four or more kinds would show its
      later slices passing strays and nothing more; what shows them
      sorting is the tiling run at one, two and three kinds.
    * The runs vendored for it show one ticker order, the filter before
      the hopper feeding its stream hopper; the other was shown by a
      development run and is not vendored.

    **The twin** (:meth:`twin`) is the same parts with every repeater
    turned round, so that nothing ever powers B, the torch stays lit, no
    gate opens, and a kind piles up in its filter and then overflows. Every
    cell of it stands at rest and wakes with no change, so no static check
    can refuse it; the game fails it. It declares no tiles: a twin is the
    rule's fault, not a tiling of another unit.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: ``items`` that are no list
    or tuple of ids -- a bare string, a set, a mapping or a generator,
    none of which has an order of its own writing (a ``TypeError``); no
    items (``NBTError``); an item named twice; anything
    :func:`~heaton_voxel.craft.iteminfo.check_item` refuses; an item whose
    stack is not 64 (the filter is counted for stacks of 64); and
    ``stock.FILTER``, which the filter's sticks are. For ``casing``:
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`), that is no plain block, that is no
    conductor -- glass -- or on whose north side a wall torch does not
    hang. Stone, smooth stone, stone bricks and planks carry it.

    Immutable and hashable: equal to another when their items and casings
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The three kinds the catalog's samples sort, in stream order.
    SAMPLE = (stock.SORTED_FIRST, stock.SORTED_SECOND, stock.SORTED_THIRD)
    #: The custom name the filter's four sticks carry.
    FILTER_NAME = "filter"
    #: How many of its kind a filter holds at rest: the fewest a five-slot
    #: hopper reads as 3 (:func:`.analog.items_for`), less the four sticks
    #: and one more -- 41.
    FILTER_COUNT = _FILTER_COUNT
    #: The counts of kinds the catalog samples, which the game runs: any
    #: count of one or more is built, and a longer line is the tiled
    #: proof's.
    KINDS = (1, 2, 3)
    #: The local step from one slice to the next, the tiles' step.
    STEP = (1, 0, 0)
    #: The intake: local (across, up, out), designed facing south.
    LEAD = (-1, 3, 0)
    #: Game ticks a hopper waits after it moves an item:
    #: ``HopperBlockEntity.MOVE_ITEM_SPEED`` (javap 26.3).
    PERIOD = 8

    __slots__ = ("_items", "_casing", "_memo")

    def __init__(self, items, *, casing):
        set_ = object.__setattr__
        set_(self, "_items", _sorted_items(items))
        set_(self, "_casing", _kept_sorter_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("an ItemSorter is immutable")

    def __delattr__(self, name):
        raise AttributeError("an ItemSorter is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "ItemSorter":
        return self

    def __deepcopy__(self, memo) -> "ItemSorter":
        return self

    def __reduce__(self):
        return _rebuilt_item_sorter, (self._items, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def items(self) -> tuple:
        """The kinds it sorts, whole ids, in stream order."""
        return self._items

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def streams(self) -> tuple:
        """The stream hoppers over the filters, in slice order."""
        return tuple((i, 3, 0) for i in range(len(self._items)))

    @property
    def filters(self) -> tuple:
        """The filter hoppers, in slice order."""
        return tuple((i, 2, 0) for i in range(len(self._items)))

    @property
    def gates(self) -> tuple:
        """The locked hoppers under the filters, in slice order."""
        return tuple((i, 1, 0) for i in range(len(self._items)))

    @property
    def chests(self) -> tuple:
        """Each kind's chest, in slice order."""
        return tuple((i, 1, -1) for i in range(len(self._items)))

    @property
    def overflow(self) -> tuple:
        """The overflow chest at the line's end."""
        return (len(self._items), 3, 0)

    @property
    def stray(self) -> str:
        """What the scenario feeds it that it does not sort: the first of
        ``stock.STRAY``, ``stock.STRAY_ELSE``, ``stock.SORTED_FIRST`` and
        ``stock.SORTED_SECOND`` not among its items -- four candidates, so
        one is always left for up to three kinds, and the catalog's samples
        are fed by them -- and for a sorter of four or more kinds that
        sorts all four, the first item the game has, in id order, that
        stacks to 64 and is neither among its items nor ``stock.FILTER``,
        which its filters' sticks are. A sorter of every such item is
        refused here (``NBTError``), since nothing is left to feed it."""
        return self._memoized("stray", lambda: _stray_of(self._items))

    def _key(self) -> tuple:
        casing = self._casing
        return (self._items, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, ItemSorter):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((ItemSorter, self._key()))

    def __repr__(self) -> str:
        return f"<ItemSorter items={self._items!r} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, toward: str, tiled: bool) -> Circuit:
        """The line of :class:`ItemSorter`'s docstring, every repeater's
        signal leaving by ``toward``; its tiles declared where ``tiled``."""
        items, casing = self._items, self._casing
        n = len(items)

        def block(cell):
            return Part.block(cell, casing, casing=_SORTER_ROLE)

        sticks = [Stack(stock.FILTER, 1).named(self.FILTER_NAME)] * 4
        parts = [Part.hopper(self.LEAD, into="east"),
                 block((-1, 2, 0)), block((n, 2, 0)),
                 Part.chest(self.overflow, front="north")]
        volume = {(-1, 4, 0): "access", (n, 4, 0): "access"}
        for i, item in enumerate(items):
            parts += [
                Part.hopper((i, 3, 0), into="east"),
                Part.hopper((i, 2, 0), into="south",
                            items=[Stack(item, self.FILTER_COUNT)] + sticks),
                Part.comparator((i, 2, 1), toward="south", powered=True,
                                output=2),
                Part.dust((i, 2, 2)), Part.dust((i, 2, 3)),
                Part.dust((i, 1, 4)),
                Part.chest((i, 1, -1), front="north"),
                Part.hopper((i, 1, 0), into="north", enabled=False,
                            items=[Stack(item, 1)]),
                block((i, 1, 1)), block((i, 1, 2)), block((i, 1, 3)),
                block((i, 0, -1)), block((i, 0, 0)),
                Part.torch((i, 0, 1), on="south", lit=True),
                block((i, 0, 2)),
                Part.repeater((i, 0, 3), toward=toward),
                block((i, 0, 4)),
                block((i, -1, 3)),
            ]
            volume[(i, 2, -1)] = "access"
            volume[(i, 2, 4)] = "clear"
        tiles = None
        if tiled:
            tiles = Tiles(n, self.STEP, unit=_SLICE_CELLS,
                          tail=(self.overflow, (n, 2, 0), (n, 4, 0)),
                          items=items)
        return Circuit(
            parts, name=name,
            ports=[Port("in", self.LEAD, "up", _ITEM_IN)],
            nets=[Net("items", (self.LEAD,), self.chests + (self.overflow,),
                      kind="items")],
            volume=volume, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The sorter, unplaced, named ``"item sorter"``, its tiles
        declared: what a session places and what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_SORTER_NAME, "north", True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"item sorter, lock
        never lifts"``: the same parts with every repeater turned round, so
        that no gate ever unlocks. It differs from :meth:`circuit` in the
        repeaters' cells alone, and declares no tiles."""
        return self._memoized("twin",
                              lambda: self._made(_SORTER_TWIN_NAME, "south",
                                                 False))

    def measures(self) -> dict:
        """What :meth:`scenarios` measures, by the arithmetic of the class
        docstring, ``{name: ticks after the put}`` in tick order (a tie in
        name order): ``first_<i>`` and ``all_<i>`` for each kind the
        scenario feeds -- the first three, the lead's five slots holding no
        more puts, so a sorter of four or more kinds has none for a kind
        past the third -- and ``overflow``, every stray in the overflow
        chest. In the order a
        placed structure ticks it; in the other, every ``first_<i>`` and
        ``all_<i>`` is one tick less."""
        return dict(_sort_timing(self._items, self.stray)[0])

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(sort,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``:
           the sorter is written at rest;
        2. five puts into the lead, slots 0 to 4: three of the
           :attr:`stray`, 64 of the first kind, 16 of the second (the
           stray for one kind), 8 of the first again and 16 of the third
           (the stray for fewer than three kinds) -- so from two kinds the
           third and fourth puts are neighbors' kinds back to back, and
           filters 1 and 0 read 3 together; past three kinds nothing more
           is fed, the lead having five slots, so a run of a sorter of
           four or more shows the slices past the third passing strays,
           their chests held to none, and no more;
        3. a ``Holds`` for each measure of :meth:`measures`, in its tick
           order: each kind's chest holding one of it (``first_<i>``) and
           its whole feed (``all_<i>``), and the overflow chest every stray
           (``overflow``), each within the lead's last push, ``7 (n + 1)``
           and 40 ticks more of the puts;
        4. 40 ticks more; then each kind's chest holds its feed and nothing
           else, each filter 41 of its kind and 45 in all, each gate 1,
           each stream hopper and the lead none, and the overflow chest the
           strays alone; and every state of the box stands as it did at
           rest (``Unchanged("rest", name="restored")``).

        No step needs a player, the sky or a dimension."""
        return (_sort(self._items, self.stray),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``item_sorter_<n>``, the sorter of ``n`` kinds, which must pass in
        every frame; and, for one kind only, ``item_sorter_1_twin``, its
        twin, which must fail -- the twin is the slice's, and one slice of
        it says what it says. No cross-run: no casing class opens for the
        sorter."""
        n = len(self._items)
        scenarios = self.scenarios()
        found = ((f"item_sorter_{n}", self.circuit(), scenarios, "pass"),)
        if n == 1:
            found += ((f"item_sorter_{n}_twin", self.twin(), scenarios,
                       "fail"),)
        return found

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The sorter stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The sorter placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under its local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _sorted_items(items) -> tuple:
    """``items`` as an :class:`ItemSorter` keeps them, whole ids in stream
    order, or the refusal saying why not."""
    if not isinstance(items, (list, tuple)):
        # a list or a tuple alone: a set's order is its hash seed's, and a
        # generator's or a mapping's is no stream order anybody wrote, so
        # either would reach the layout's bytes unasked
        raise TypeError(f"{_SORTER}'s items are a sequence of item ids, one "
                        f"a kind, in stream order (a list or a tuple), not "
                        f"{items!r}")
    given = list(items)
    if not given:
        raise NBTError(f"{_SORTER} sorts one kind or more, and was given "
                       f"none")
    kept = []
    for item in given:
        if not isinstance(item, str):
            raise TypeError(f"{_SORTER}'s items are item ids, not {item!r}")
        whole = check_item(item)
        if whole in kept:
            raise NBTError(f"{_SORTER} names {whole} twice: each slice "
                           f"sorts its own kind")
        if whole == stock.FILTER:
            raise NBTError(f"{_SORTER} cannot sort {whole}: its filters hold "
                           f"four of it, custom-named, which is what keeps "
                           f"their reading from passing 3")
        size = stack_size(whole)
        if size != 64:
            raise NBTError(f"{_SORTER} cannot sort {whole}, which stacks to "
                           f"{size}: the filter is counted for stacks of 64")
        kept.append(whole)
    return tuple(kept)


def _kept_sorter_casing(casing) -> BlockState:
    """``casing`` as the sorter keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    sorter's own rows, that it conducts and that a wall torch hangs on its
    north side, the side each slice's torch hangs on in the unturned
    layout."""
    if casing is not FROM_PALETTE and casing is not None:
        refuse_many(casing)
        if not (isinstance(casing, (str, BlockState)) or _pair(casing)):
            raise TypeError(f"{_SORTER}'s casing is a block -- an id, a "
                            f"BlockState or (name, properties) -- not "
                            f"{casing!r}")
    kept = keep(casing, _SORTER_ROLE, rule=_SORTER,
                stands="its dust, its repeaters, its torches and its "
                       "containers stand on",
                probe=(0, 0, 2))
    written = check_state(casing).canonical()
    found = facts(written.name, written.properties)
    if not found.conductor:
        raise NBTError(f"{_SORTER} refuses casing={written}: "
                       f"{_SORTER_NOT_A_CONDUCTOR}")
    if not found.holds("north"):
        raise NBTError(f"{_SORTER} refuses casing={written}: "
                       f"{_SORTER_NO_TORCH}")
    return kept


def _sort_feed(items: tuple, stray: str) -> tuple:
    """The five puts of the ``sort`` scenario, ``(item, count)`` in slot
    order."""
    n = len(items)
    return ((stray, 3), (items[0], 64), (items[1] if n >= 2 else stray, 16),
            (items[0], 8), (items[2] if n >= 3 else stray, 16))


def _sort_timing(items: tuple, stray: str) -> tuple:
    """The class docstring's arithmetic over the ``sort`` feed:
    ``(measures, totals, strays, last push)`` -- the measures ``(name,
    tick)`` in tick order, a tie in name order; each kind's whole feed; how
    many strays; and the tick the lead pushes its last item."""
    n = len(items)
    sequence = [item for item, count in _sort_feed(items, stray)
                for _ in range(count)]
    totals = {item: sequence.count(item) for item in items}
    seen = dict.fromkeys(items, 0)
    found = {}
    last_stray = None
    push = 0
    for k, item in enumerate(sequence, start=1):
        push = 1 + ItemSorter.PERIOD * (k - 1)
        if item not in seen:
            last_stray = push
            continue
        i = items.index(item)
        seen[item] += 1
        lands = push + 7 * i + 7
        if seen[item] == 1:
            found[f"first_{i}"] = lands
        if seen[item] == totals[item]:
            found[f"all_{i}"] = lands
    found["overflow"] = last_stray + 7 * n
    strays = len(sequence) - sum(totals.values())
    measures = tuple(sorted(found.items(), key=lambda entry: (entry[1],
                                                              entry[0])))
    return measures, totals, strays, push


@lru_cache(maxsize=None)
def _sort(items: tuple, stray: str) -> Scenario:
    """ItemSorter's one scenario (:meth:`ItemSorter.scenarios`), built once
    a set of items."""
    n = len(items)
    lead = ItemSorter.LEAD
    chests = tuple((i, 1, -1) for i in range(n))
    overflow = (n, 3, 0)
    measures, totals, strays, last = _sort_timing(items, stray)
    within = last + 7 * (n + 1) + _SORT_SLACK
    steps = [Snapshot("rest"), Wake(), Unchanged("rest")]
    steps += [Put(lead, item, count, slot=slot)
              for slot, (item, count) in enumerate(_sort_feed(items, stray))]
    for name, _ in measures:
        if name == "overflow":
            steps.append(Holds(overflow, None, strays, within=within,
                               name=name))
            continue
        which, i = name.split("_")
        item = items[int(i)]
        steps.append(Holds(chests[int(i)], item,
                           1 if which == "first" else totals[item],
                           within=within, name=name))
    steps.append(Wait(_SORT_SLACK))
    steps += [Holds(chests[i], None, totals[item])
              for i, item in enumerate(items)]
    for i, item in enumerate(items):
        steps += [Holds((i, 2, 0), item, _FILTER_COUNT),
                  Holds((i, 2, 0), None, _FILTER_COUNT + 4)]
    steps += [Holds((i, 1, 0), None, 1) for i in range(n)]
    steps += [Holds((i, 3, 0), None, 0) for i in range(n)]
    steps += [Holds(lead, None, 0), Holds(overflow, None, strays),
              Unchanged("rest", name="restored")]
    return Scenario("sort", tuple(steps))


def _stray_of(items: tuple) -> str:
    """:attr:`ItemSorter.stray` of a sorter of ``items``."""
    for item in _STRAY_CANDIDATES:
        if item not in items:
            return item
    found = next((item for item in sorted(ITEM_IDS)
                  if item not in items and item != stock.FILTER
                  and stack_size(item) == 64), None)
    if found is None:
        raise NBTError(f"{_SORTER} sorts every item that stacks to 64 but "
                       f"{stock.FILTER}, which its filters hold, so nothing "
                       f"is left to feed it as a stray")
    return found


def _rebuilt_item_sorter(items, casing) -> ItemSorter:
    """An item sorter rebuilt through its constructor, which is how one
    unpickles."""
    return ItemSorter(items, casing=casing)


#: The clock's circuit name, and its twin's.
_CLOCK_NAME = "hopper clock"
_CLOCK_TWIN_NAME = "hopper clock, repeater reversed"

#: The rule's name, as its refusals say it.
_CLOCK = "HopperClock"

#: The casing role of every cell of the clock's floor course.
_CLOCK_ROLE = "line"

#: The clock's own rows for its casing, beyond the role ``line``.
_CLOCK_NOT_A_CONDUCTOR = (
    "it carries no signal, and the lever's block is the casing: the lever "
    "powers it, and the torch hanging on it reads it")
_CLOCK_NO_TORCH = (
    "a wall torch does not hang on it: the hold's torch hangs on the north "
    "side of the lever's block, which must be sturdy there")
_CLOCK_NO_LEVER = (
    "a lever does not hang on it: the lever hangs on the south side of its "
    "block, which must be sturdy there")


class HopperClock:
    """Two hoppers passing ``items`` back and forth, one locked at a time,
    a lamp lit while the items cross one way and dark while they come
    back: the catalog's "hopper clock". A lever enables it; pushed back, it
    stops at rest, every item home.

    ``items`` is how many of ``item`` cross, 1 to 64 (:attr:`MOST`); the
    period is ``16 items + 4`` game ticks, so it is the slow clock, 20 to
    1,028 ticks. ``item`` is one that stacks to 64, ``stock.COUNTER`` -- an
    iron nugget -- unless said, so that all of them are one slot and a
    hopper holding them reads at most 3. ``casing`` is the one block every
    casing cell and the lever's block are, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused: a clock in
    another casing than the one the game ran is ``static``. Every cell of
    the floor course plays the role ``line`` (:mod:`.casing`); the lever's
    block is the casing's block and plays no role.

    **The mechanism.** Hopper A holds the items and sends them east into
    hopper B; B sends them west into A. Each has a comparator in
    **subtract** mode reading it from behind, whose side input is its own
    hopper's lock line, the line the other comparator drives: so
    comparator A gives "A holds items and A is not locked", which, through a repeater, is the line that locks B
    and sits at comparator B's side -- and the same the other way. The two
    comparators are the latch; no torch and no piston keep its direction.
    When A runs empty its comparator drops, B's lock lifts, comparator B
    (B holds everything, its side now 0) rises and locks A, and the items
    come back. **The hold** is a wall torch, lit while the lever is off,
    powering A's lock line: A is locked, comparator A's side is high, so
    B's lock is off and whatever B holds drains home. That is the rest
    state exactly, so pushing the lever back in any phase returns it to
    rest. Where it came from: the game's own ``HopperBlockEntity``,
    ``HopperBlock`` and ``ComparatorBlock``. The well-known hopper clock
    keeps its direction in a redstone block between two sticky pistons,
    which cannot be written at rest, since one piston stands out; so this
    latch is ours.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    casing course:

    ============================================  =========================
    cells                                         part
    ============================================  =========================
    ``(0, 0, 0)`` (:attr:`A`)                     a hopper into east,
                                                  holding the items in slot
                                                  0, ``enabled=false``
    ``(1, 0, 0)`` (:attr:`B`)                     a hopper into west, empty
    ``(-1, 0, 0)`` (:attr:`COMPARATOR_A`)         a comparator toward west,
                                                  subtract
    ``(2, 0, 0)`` (:attr:`COMPARATOR_B`)          a comparator toward east,
                                                  subtract
    ``(-2, 0, 0)``, ``(3, 0, 0)``                 dust at each comparator's
                                                  output
    ``(-2, 0, -1)``; ``(3, 0, 1)``                a repeater toward north,
                                                  delay 1; a repeater
                                                  toward south, delay 1
    ``(-3..2, 0, -2)``, ``(2, 0, -1)``            dust: B's lock line, its
                                                  last cell the tap at
                                                  comparator B's north side
    ``(1, 0, -1)`` (:attr:`LOCK_B`)               a repeater toward south
                                                  into B, delay 3
    ``(-1..3, 0, 2)``, ``(-1, 0, 1)``             dust: A's lock line, its
                                                  last cell the tap at
                                                  comparator A's south side
    ``(0, 0, 1)`` (:attr:`LOCK_A`)                a repeater toward north
                                                  into A, delay 3, powered
    ``(-4, 0, -2)`` (:attr:`LAMP`)                the lamp, on B's lock
                                                  line
    ``(1, 0, 3)`` (:attr:`TORCH`)                 a wall torch on the block
                                                  south of it, lit: the
                                                  hold
    ``(1, 0, 4)``; ``(1, 0, 5)`` (:attr:`LEVER`)  the casing block, the
                                                  lever's; a wall lever on
                                                  the block north of it,
                                                  off
    under every part above but the lever,         the casing, role
    ``up=-1``                                     ``line``: 26 cells
    ============================================  =========================

    53 blocks in an 8 x 2 x 8 box. Ports: ``enable``, a hand port at the
    lever met from the south, a player standing on ``(1, -1, 6)``; and
    ``out``, power out of the lamp's west side. A lamp is no signal
    source: ``out`` is the lamp read as a block that conducts, by a
    repeater or a comparator facing away from it (or a torch on it), which
    reads the dust at ``(-3, 0, -2)`` through it -- dust beside the lamp
    reads nothing -- so it follows B's lock line, rising with the lamp and
    falling 4 ticks before the lamp goes dark. One net, ``clock``, lever
    to lamp. Block entities: A's items in slot 0 at ``TransferCooldown`` 0,
    what an idle hopper holds once the game has ticked it, B empty at 0,
    and both comparators at output 0.

    **Why the lock repeaters are at delay 3.** Each side tap is 2 ticks
    past its comparator's output (the dust, a repeater at delay 1), and
    each lock repeater takes 6 ticks more. When A has pushed its last item
    at ``e``, comparator A's output falls at ``e + 2``, B's lock line and
    comparator B's side at ``e + 4``, comparator B rises at ``e + 6``, A's
    lock line and comparator A's side at ``e + 8``, and B's lock repeater
    unlocks B only at ``e + 10``: so B's first item reaches A two ticks
    after comparator A's side is high, comparator A stays at 0, and the
    latch holds. With the lock repeaters at delay 2 the item would land in
    the tick the side rises, and the order of the two within that tick
    would decide whether comparator A pulses. A itself is locked at
    ``e + 14``, before the item it received at ``e + 10`` could leave it
    (an empty hopper acts 7 ticks after an item arrives). Enabling holds
    the same order: the torch goes out at 2, comparator A's side falls
    with it and comparator A rises at 4, B's lock line is up at 6, and A
    is released only at 8, so A's first item reaches B after comparator B's
    side is high; B is locked at 12, before it could send that item on.

    **The arithmetic**, by the bytecode (javap 26.3) and in every frame of
    the vendored run of 2026-11-30 at 1 and 5 items
    (``fixtures/machines/clocks.json``): from the
    enabling pull, the lamp lights at 6 (:attr:`FIRST_LIT`) and every
    :attr:`period`, ``16 items + 4``, after; it is lit :attr:`lit`,
    ``8 items + 2``, and dark as long. A pushes at 8 and every 8 ticks, so
    it is empty at ``e = 8 items``; the lamp goes dark 4 ticks after B's
    lock line falls, at ``e + 8``. B pushes from ``e + 10`` and is empty at
    ``16 items + 2``, and the lamp lights again 8 ticks later. **At a lamp
    rise every item is home in A**: B emptied 8 ticks before it, and A
    sends its first item 2 ticks after it and one every 8 more.

    **The tick order.** :func:`.scenario.ticker_ordered` gives None for it
    as it stands -- one hopper acts on each container -- and the rule does
    not widen that test. The order the game ticks the two hoppers in does
    not move what happens, by the bytecode: from rest, and after a stop
    that has settled, in any tick at most one hopper holds an item it may
    move, the other being locked or on its cooldown;
    the only quantity the order touches is ``k`` in an empty receiver's
    cooldown ``8 - k`` (``tryMoveInItem``), which gives one action tick
    either way, and that receiver is locked before it comes. The two
    hoppers stand level, so a placed structure ticks them in ``(y, x, z)``
    order of its turned layout, which is A first in some frames and B
    first in others: the eight frames run both orders, and in the
    vendored run every edge fell at the same tick in all eight.

    **Stopped in any phase**, it comes to rest within :attr:`settle`,
    ``70 + 16 items`` ticks: the torch relights 2 ticks after the lever is
    pushed back, A's lock line rises, comparator A falls, B's lock lifts
    and B drains home. The vendored run stops it mid phase in every copy,
    every item home within that; a development run of 2026-11-30, which
    wrote nothing, stopped it at 59 phases over 1 and 5 items, in both tick
    orders, every item home and every block entity as at rest each time,
    and it then started again as from rest.

    **What it is honest about.**

    * The static checks find a loop through both comparators -- a clock or
      a latch, whose state depends on timing the model does not follow --
      so its net is unjudged, and it is written only at ``run``.
    * It is run at 1 and 5 items of ``stock.COUNTER`` on stone, its
      catalog samples; any other count, item or casing is ``static`` and
      refused until ``tools/bench_machine.py --record`` runs it.
    * It keeps its items in the world: the hoppers can be emptied by hand,
      and a clock missing items keeps a shorter period, or, empty, never
      lights.
    * A lever thrown again within :attr:`settle` ticks of being pushed
      back is not run, and nothing is claimed of it: a short pulse can
      then go round the latch, which each delay-3 lock repeater stretches
      or swallows, and the tick-order argument above assumes the hoppers
      came from rest. Wait out :attr:`settle` before restarting it.

    **The twin** (:meth:`twin`) is the same parts with the repeater at
    ``(-2, 0, -1)`` turned round: B's lock line never rises, the items
    bounce between the hoppers, and the lamp never lights. At rest it
    stands as the rule does; the static check of its net finds the lamp
    unreached.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: ``items`` that is no whole
    number (a ``TypeError``, a bool among them) or not 1 to 64 (an
    ``NBTError``); an ``item`` that is no string (a ``TypeError``), that
    :func:`~heaton_voxel.craft.iteminfo.check_item` refuses, or that does
    not stack to 64 (an ``NBTError``). For ``casing``: ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); text that does not parse (the parser's ``ValueError``);
    a block, property or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`), that is no plain block, that is no conductor
    -- glass -- or on whose north side a wall torch, or on whose south side
    a lever, does not hang. Stone, smooth stone, stone bricks and planks
    carry it.

    Immutable and hashable: equal to another when its items, item and
    casing are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The most items it is built for: one slot of a stack of 64.
    MOST = 64
    #: Hopper A, which holds the items at rest: local (across, up, out),
    #: designed facing south.
    A = (0, 0, 0)
    #: Hopper B, empty at rest.
    B = (1, 0, 0)
    #: The comparator reading A, its side input A's lock line.
    COMPARATOR_A = (-1, 0, 0)
    #: The comparator reading B, its side input B's lock line.
    COMPARATOR_B = (2, 0, 0)
    #: The repeater that locks A, delay 3, powered at rest.
    LOCK_A = (0, 0, 1)
    #: The repeater that locks B, delay 3.
    LOCK_B = (1, 0, -1)
    #: The lamp, on B's lock line.
    LAMP = (-4, 0, -2)
    #: The hold: a wall torch lit while the lever is off.
    TORCH = (1, 0, 3)
    #: The lever's block.
    LEVER_BLOCK = (1, 0, 4)
    #: The lever, the enable port.
    LEVER = (1, 0, 5)
    #: The repeater the twin turns round.
    TURNED = (-2, 0, -1)
    #: The lock repeaters' delay, in repeater steps of 2 game ticks.
    LOCK_DELAY = 3
    #: Game ticks from the enabling pull to the lamp's first rise.
    FIRST_LIT = 6

    __slots__ = ("_items", "_item", "_casing", "_memo")

    def __init__(self, items, *, casing, item=stock.COUNTER):
        set_ = object.__setattr__
        set_(self, "_items", _clock_items(items))
        set_(self, "_item", _clock_item(item))
        set_(self, "_casing", _kept_clock_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a HopperClock is immutable")

    def __delattr__(self, name):
        raise AttributeError("a HopperClock is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "HopperClock":
        return self

    def __deepcopy__(self, memo) -> "HopperClock":
        return self

    def __reduce__(self):
        return _rebuilt_hopper_clock, (self._items, self._item, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def items(self) -> int:
        """How many items cross, 1 to 64."""
        return self._items

    @property
    def item(self) -> str:
        """What crosses, a whole id."""
        return self._item

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def period(self) -> int:
        """Game ticks from one lamp rise to the next: ``16 items + 4``."""
        return _clock_period(self._items)

    @property
    def lit(self) -> int:
        """Game ticks the lamp is lit each period, ``8 items + 2``; it is
        dark as long."""
        return _clock_lit(self._items)

    @property
    def dark(self) -> int:
        """Game ticks the lamp is dark each period: :attr:`period` less
        :attr:`lit`, ``8 items + 2``."""
        return self.period - self.lit

    @property
    def settle(self) -> int:
        """Game ticks it is given to come to rest after the lever is
        pushed back, in any phase: ``70 + 16 items``."""
        return _clock_settle(self._items)

    @property
    def stop_after(self) -> int:
        """Game ticks after the third lamp rise that :meth:`scenarios`
        pushes the lever back: 12 from two items, when two have crossed
        and the rest are on their way; 3 for one, whose lit span is 10."""
        return _clock_stop_after(self._items)

    def edges(self) -> tuple:
        """The ticks after the enabling pull at which :meth:`scenarios`
        reads the lamp, ``(tick, lit)``: each edge of the first two periods
        read on both sides, the tick before it and its own, and the third
        rise the same way."""
        return _clock_edges(self._items)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._items, self._item, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, HopperClock):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((HopperClock, self._key()))

    def __repr__(self) -> str:
        return (f"<HopperClock items={self._items} item={self._item} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, turned: str) -> Circuit:
        """The layout of :class:`HopperClock`'s docstring, the repeater at
        :attr:`TURNED` sending its signal ``turned``."""
        casing = self._casing
        a, b = self.A, self.B
        dust = [(-2, 0, 0), (3, 0, 0)]
        dust += [(x, 0, -2) for x in range(-3, 3)] + [(2, 0, -1)]
        dust += [(x, 0, 2) for x in range(-1, 4)] + [(-1, 0, 1)]
        made = [a, b, self.COMPARATOR_A, self.COMPARATOR_B, self.LOCK_A,
                self.LOCK_B, self.TURNED, (3, 0, 1), self.TORCH,
                self.LAMP] + dust
        floor = sorted({(x, -1, z) for (x, _, z) in made}
                       | {(self.LEVER_BLOCK[0], -1, self.LEVER_BLOCK[2])})
        parts = [Part.block(cell, casing, casing=_CLOCK_ROLE)
                 for cell in floor]
        parts += [
            Part.hopper(a, into="east", items=[Stack(self._item,
                                                     self._items)],
                        enabled=False),
            Part.hopper(b, into="west"),
            Part.comparator(self.COMPARATOR_A, toward="west",
                            mode="subtract"),
            Part.comparator(self.COMPARATOR_B, toward="east",
                            mode="subtract"),
        ]
        parts += [Part.dust(cell) for cell in dust]
        parts += [
            Part.repeater(self.TURNED, toward=turned),
            Part.repeater((3, 0, 1), toward="south"),
            Part.repeater(self.LOCK_B, toward="south",
                          delay=self.LOCK_DELAY),
            Part.repeater(self.LOCK_A, toward="north",
                          delay=self.LOCK_DELAY, powered=True),
            Part.block(self.LEVER_BLOCK, casing),
            Part.torch(self.TORCH, on="south", lit=True),
            Part.lever(self.LEVER, on="north"),
            Part.lamp(self.LAMP),
        ]
        return Circuit(
            parts, name=name,
            ports=[Port("enable", self.LEVER, "south", HAND,
                        stand=(1, -1, 6)),
                   Port("out", self.LAMP, "west", "power_out")],
            nets=[Net("clock", (self.LEVER,), (self.LAMP,))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The clock, unplaced, named ``"hopper clock"``: what a session
        places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_CLOCK_NAME, "north"))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"hopper clock,
        repeater reversed"``: the same parts with the repeater at
        :attr:`TURNED` turned round, so that B's lock line never rises and
        the lamp never lights. It differs from :meth:`circuit` in that cell
        alone."""
        return self._memoized("twin",
                              lambda: self._made(_CLOCK_TWIN_NAME, "south"))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(run,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, a ``Wake()``, A holding all the items and
           the lamp dark;
        2. the lever pulled, and from then a ``Sample`` named ``wave`` of
           the lamp, the two lock repeaters, the two comparators and the
           two hoppers every tick for ``3 period + 40`` ticks;
        3. the lamp read on both sides of every edge of :meth:`edges` --
           dark the tick before a rise and lit at it, lit the tick before
           it goes dark and dark at it -- for two periods and the third
           rise, at which A holds every item and B none;
        4. the lever pushed back mid phase, :attr:`stop_after` ticks after
           that rise: from two items with A holding two fewer and B two
           just before; for one, with no claim of where the one item is
           (the sample records it);
        5. :attr:`settle` ticks more; then A holds every item, B none, and
           every state and block entity of the box stands as it did at
           rest (``Unchanged("rest", block_entities=True)``).

        No step needs a player, the sky or a dimension."""
        return (_clock_run(self._items, self._item),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``hopper_clock_<items>``, which must pass in every frame, and
        ``hopper_clock_<items>_twin``, its twin, which must fail. No
        cross-run."""
        n = self._items
        scenarios = self.scenarios()
        return ((f"hopper_clock_{n}", self.circuit(), scenarios, "pass"),
                (f"hopper_clock_{n}_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The clock stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, hopper A at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The clock placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under hopper A: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _clock_period(n: int) -> int:
    """HopperClock's period at ``n`` items: A's ``n`` pushes 8 apart, B's
    the same, and the latch's turn each way -- ``16 n + 4``."""
    return 16 * n + 4


def _clock_lit(n: int) -> int:
    """Ticks HopperClock's lamp is lit each period: from its rise at 6 to
    ``e + 8``, ``e = 8 n`` -- ``8 n + 2``."""
    return 8 * n + 2


def _clock_settle(n: int) -> int:
    """Ticks HopperClock is given to come to rest once stopped:
    ``70 + 16 n``."""
    return 70 + 16 * n


def _clock_stop_after(n: int) -> int:
    """Ticks after the third rise the scenario stops the clock: 12 from
    two items, 3 for one."""
    return 12 if n >= 2 else 3


def _clock_edges(n: int) -> tuple:
    """The lamp's readings of the ``run`` scenario, ``(tick, lit)`` in tick
    order, counted from the enabling pull."""
    period, lit, first = _clock_period(n), _clock_lit(n), HopperClock.FIRST_LIT
    found = []
    for k in range(2):
        on = first + k * period
        off = on + lit
        found += [(on - 1, False), (on, True), (off - 1, True), (off, False)]
    third = first + 2 * period
    found += [(third - 1, False), (third, True)]
    return tuple(found)


def _clock_items(items) -> int:
    """``items`` as a :class:`HopperClock` keeps it, or the refusal."""
    if isinstance(items, bool) or not isinstance(items, int):
        raise TypeError(f"{_CLOCK}'s items is a whole number of items, 1 to "
                        f"{HopperClock.MOST}, not {items!r}")
    if not 1 <= items <= HopperClock.MOST:
        raise NBTError(f"{_CLOCK} passes 1 to {HopperClock.MOST} items, one "
                       f"slot of a stack of 64, not {items}")
    return items


def _clock_item(item) -> str:
    """``item`` as a :class:`HopperClock` keeps it, a whole id, or the
    refusal."""
    if not isinstance(item, str):
        raise TypeError(f"{_CLOCK}'s item is an item id, not {item!r}")
    whole = check_item(item)
    size = stack_size(whole)
    if size != 64:
        raise NBTError(f"{_CLOCK} cannot pass {whole}, which stacks to "
                       f"{size}: its items are one slot, and its "
                       f"comparators are read for stacks of 64")
    return whole


def _kept_clock_casing(casing) -> BlockState:
    """``casing`` as the clock keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    clock's own rows for the lever's block, that it conducts, that a wall
    torch hangs on its north side and a lever on its south side, as they
    hang in the unturned layout."""
    if casing is not FROM_PALETTE and casing is not None:
        refuse_many(casing)
        if not (isinstance(casing, (str, BlockState)) or _pair(casing)):
            raise TypeError(f"{_CLOCK}'s casing is a block -- an id, a "
                            f"BlockState or (name, properties) -- not "
                            f"{casing!r}")
    kept = keep(casing, _CLOCK_ROLE, rule=_CLOCK,
                stands="its hoppers, comparators, dust, repeaters, torch "
                       "and lamp stand on, and its lever hangs on",
                probe=HopperClock.LEVER_BLOCK)
    written = check_state(casing).canonical()
    found = facts(written.name, written.properties)
    if not found.conductor:
        raise NBTError(f"{_CLOCK} refuses casing={written}: "
                       f"{_CLOCK_NOT_A_CONDUCTOR}")
    if not found.holds("north"):
        raise NBTError(f"{_CLOCK} refuses casing={written}: "
                       f"{_CLOCK_NO_TORCH}")
    if not found.holds("south"):
        raise NBTError(f"{_CLOCK} refuses casing={written}: "
                       f"{_CLOCK_NO_LEVER}")
    return kept


@lru_cache(maxsize=None)
def _clock_run(n: int, item: str) -> Scenario:
    """HopperClock's one scenario (:meth:`HopperClock.scenarios`), built
    once a count and item."""
    a, b, lamp, lever = (HopperClock.A, HopperClock.B, HopperClock.LAMP,
                         HopperClock.LEVER)
    period = _clock_period(n)
    steps = [Snapshot("rest"), Wake(), Holds(a, item, n),
             Expect(lamp, {"lit": "false"}),
             Use(lever),
             Sample([lamp, HopperClock.LOCK_A, HopperClock.LOCK_B,
                     HopperClock.COMPARATOR_A, HopperClock.COMPARATOR_B,
                     a, b], every=1, ticks=3 * period + 40, name="wave")]
    now = 0
    for tick, lit in _clock_edges(n):
        if tick > now:
            steps.append(Wait(tick - now))
            now = tick
        steps.append(Expect(lamp, {"lit": "true" if lit else "false"}))
    steps += [Holds(a, item, n), Holds(b, item, 0)]
    stop = _clock_stop_after(n)
    steps.append(Wait(stop))
    if n >= 2:
        steps += [Holds(a, item, n - 2), Holds(b, item, 2)]
    steps += [Use(lever), Wait(_clock_settle(n)), Holds(a, item, n),
              Holds(b, item, 0), Unchanged("rest", block_entities=True)]
    return Scenario("run", tuple(steps))


def _rebuilt_hopper_clock(items, item, casing) -> HopperClock:
    """A hopper clock rebuilt through its constructor, which is how one
    unpickles."""
    return HopperClock(items, casing=casing, item=item)
