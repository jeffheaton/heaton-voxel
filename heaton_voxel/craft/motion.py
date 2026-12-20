"""The motion model: what a piston moves, worked out without running the
game.

The game's own piston code is ported line for line, and its bodies live in
:mod:`~heaton_voxel.craft.redstone`, because the piston's rest rule there
asks the resolver before it extends (``checkIfExtend``) and the signal
model stands below this module. Here they take their public names, and
everything built on them is owned here.

* :func:`pushable` is ``PistonBaseBlock.isPushable`` (javap, 26.3, 0-205):
  whether the block at a cell can be moved one way by a piston facing
  another -- the world's heights and border first, then air, the floor and
  the top, a piston by identity, an unbreakable block, the push reaction's
  ``IMMOVEABLE``, ``POPPED`` and ``PUSH``, and a block entity.
* :func:`structure` is ``PistonStructureResolver`` (javap, 26.3) over the
  view as given, whatever stands at the piston's cell: the blocks an
  extension, or a retraction with its arm already cleared, moves, in the
  game's own list order -- what is stuck behind a sticky start first,
  farthest back first, a line that walks into a cell already listed moved
  in before that cell (``reorderListAtCollision``) -- the blocks it pops,
  and where it stops and why where it does not resolve, its lists standing
  as the game's stand then. It is the raw resolver: the level stage holds
  it to the game's own answers, and a piston's travel is built on it.
* :func:`arm_of` is the arm a piston's extension sets before it
  (``moveBlocks``): ``piston_head`` facing its way, ``short=false``, its
  ``type`` the piston's.

On them stands the travel: one extension or one retraction of one piston
(:class:`Travel`; a rule declares strokes, and a stroke is one travel, or
two).

* :func:`resolve` is what ``triggerEvent`` and ``moveBlocks`` do with the
  resolver's answer: an extension is the structure's, and a return reads
  the arm as air, makes the sticky pull test, and takes the arm whether
  the pull resolves or not -- a :class:`PushSet`, a :class:`Blocked` or an
  ``Unknown``.
* :func:`apply` is the cells a :class:`PushSet` writes once its moving
  pistons have set down what they carry. It moves each block as it was
  carried and models no update on arrival.
* :func:`replay` resolves and applies travels in turn, each over the view
  the last left; :func:`working_volume` is every cell they write but the
  pistons' own, :func:`check` the faults a rule's claim and pops find in
  them (:class:`MotionFault`), and :func:`describe` says them in words.
* :func:`flight` replays a cycle of travels again and again, each time a
  step further on, until a cycle's first travel is blocked -- a flying
  machine's engine, which carries its own pistons -- and says where it
  stopped, or where the cycle tore (:class:`Flown`). A charge a travel
  sets down beside a cell a neighbor signal reaches is primed there: its
  cell becomes air and :attr:`Flown.primed` says where and when.
* :func:`flight_signals` is the signal check at every pose of a flight:
  no piston of the engine, and no cell over one, is ever beside a cell a
  signal of the world's reaches, through the engine's own blocks as much
  as round them.

A travel may be a *dropped* return (``Travel(piston, False, True)``): a
sticky piston whose power ended while its own extension was still under
way, which takes its arm and leaves what it pushed where the extension put
it (``checkIfExtend``'s event 2, ``triggerEvent`` 360-420). The model keeps
no tick, so it cannot know a pulse was short: ``dropping`` is the caller's
word, and a game run of the rule that declares it is what holds it.

Not promised: tick timing; the order a travel clears and updates its cells
(a ``HashMap``, ``moveBlocks`` 67-70 and 609-746); entities; a block's own
updates on arrival; deciding ``TRIGGER_DROP`` -- whether a return drops,
and so that a ``dropping`` return's pulse was short, is the caller's word,
above -- and any travel in progress; a signal that comes or goes while a
block event waits (``triggerEvent`` 35-84 asks it again); which travels a
signal starts, and when -- a flight's cycle is the caller's, as a stroke
is; the experimental update order; anything in a chunk not read; and
of a primed charge, its tick, the entity it becomes, where that falls and
what it blows up, the order two charges set down in one travel are primed
in, and the world's ``tnt_explodes``, which the writer reads; and a charge
at rest that a travel brings a signal to -- a source, or a powered block,
set down beside it, which the game's ``TntBlock.neighborChanged`` primes
-- is not primed here: only a charge a travel sets down is asked.

Each answer is a value or an :class:`~heaton_voxel.craft.redstone.Unknown`
naming why: a cell the game would read that the view could not -- a chunk
not read, a border not known -- read where, and in the order, the game
reads it, so an ``Unknown`` stands only where the game would have read
something. No function here refuses a world that runs the experimental
redstone: ``isPushable`` and the resolver read no feature flag.

**26.2.** The model is 26.3's code. That it gives 26.2's answers rests on
two things, each of which can be made again: the five piston classes'
bytecode compared method by method (javap, 26.2 and 26.3: the resolver's
instructions are the same but for one constant's name, and ``isPushable``
refuses obsidian, crying obsidian, the respawn anchor and reinforced
deepslate by name where 26.3 gives each ``IMMOVEABLE``), and, for every
state 26.2 has, the three values ``isPushable`` reads and the answer it
takes from them, asked of the 26.2 jar by ``tools/probe_level.py --older
26.2`` and recorded in ``fixtures/level_stage.json``'s ``older``.

A report built on this ends with :data:`D7`: it says where each travel's
own writes leave the blocks, and nothing here has run it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from ..blocks import AIR_BLOCKS, BlockState
from ..nbt import NBTError
from ._plan import _cell, loads_as
from .block_facts import family_of, footing, mechanics
from .errors import Refused
from .redstone import (
    ARM,
    MOVING,
    OPPOSITE,
    PISTONS,
    Unknown,
    _at,
    _blocked_words,
    _cells_of,
    _mechanics,
    _properties,
    _pushable,
    _side,
    _structure,
    _unpushable_why,
    _unread,
    considered,
    has_neighbor_signal,
)

if TYPE_CHECKING:  # pragma: no cover
    from ._plan import PlanView

__all__ = ["D7", "PISTONS", "ARM", "MOVING", "STICKY", "arm_of",
           "pushable", "Structure", "structure",
           "Travel", "PushSet", "Blocked", "resolve", "apply",
           "Traveled", "replay", "working_volume",
           "MotionFault", "check", "Flown", "flight", "flight_signals",
           "describe"]

#: What every motion report ends with: what it says, and that nothing here
#: has run it.
D7 = ("This says where each travel's own writes leave the blocks. Nothing "
      "here has run it.")

#: The two blocks the resolver drags by, slime and honey, each tested by
#: identity (``PistonStructureResolver.isSticky`` 0-25, javap, 26.3).
STICKY = ("minecraft:slime_block", "minecraft:honey_block")

#: The block a flight primes where a travel sets it down beside a cell a
#: neighbor signal reaches: a charge. ``TntBlock.onPlace`` (javap, 26.4)
#: returns at 0-12 only where the block it replaces was a TNT already --
#: a carried one lands in a moving piston's cell, so never -- and at 13-35
#: asks ``hasNeighborSignal`` and, where ``prime`` answers true, removes
#: the block.
_CHARGE = "minecraft:tnt"


def _flag(name: str, value) -> bool:
    """``value`` if it is a ``bool``, else a refusal naming the keyword."""
    if isinstance(value, bool):
        return value
    raise NBTError(f"{name}={value!r}: say True or False")


def arm_of(piston) -> BlockState:
    """The arm a piston's extension sets before it: ``piston_head`` facing
    the piston's way, ``short=false``, ``type=normal`` for a piston and
    ``type=sticky`` for a sticky piston (javap, 26.3, ``moveBlocks``
    473-518), its properties in name order. ``piston`` is a block state, or
    text a block state is read from, read as the game loads it (a facing
    left out is the block's default); ``NBTError`` for a block that is no
    piston."""
    try:
        state = loads_as(piston)
    except (TypeError, ValueError):
        raise NBTError(f"{piston!r} is not a block state: an arm is made for "
                       f"a piston") from None
    if state.name not in PISTONS:
        raise NBTError(f"{state} is not a piston: an arm is made for a "
                       f"piston, {PISTONS[0]} or {PISTONS[1]}")
    kind = "normal" if state.name == PISTONS[0] else "sticky"
    return BlockState(ARM, {"facing": _properties(state)["facing"],
                            "short": "false", "type": kind})


def pushable(view: PlanView, cell, push_dir: str, *, allow_destroy: bool,
             piston_facing: str):
    """Whether the block at ``cell`` can be moved toward ``push_dir`` by a
    piston facing ``piston_facing``: the game's
    ``PistonBaseBlock.isPushable(state, level, cell, push_dir,
    allow_destroy, piston_facing)`` (javap, 26.3, 0-205), in its order.

    ``False`` outside the world's heights (:meth:`PlanView.y_range`; a plan
    alone made with none has no floor and no top) and outside the world
    border (:meth:`PlanView.in_border`); ``True`` for air; ``False`` pushed
    down on the world's floor or up at its top; a piston moves only
    retracted; an unbreakable block and an ``IMMOVEABLE`` one never move; a
    ``POPPED`` one only where ``allow_destroy`` (a line ending in it); a
    ``PUSH`` one only pushed the way the piston faces, never dragged or
    pulled; any other moves unless it holds a block entity. An
    :class:`~heaton_voxel.craft.redstone.Unknown` yes or no where the cell
    was not read, the border is not known, or the world's heights at the
    cell are not known -- a cell the plan lays over a chunk of the world
    that was not read, where every answer but a ``False`` the heights do
    not decide is unknown. A malformed cell or side is an ``NBTError``, as
    is a flag that is no ``bool``."""
    cell = _cell(cell)
    push_dir = _side(push_dir)
    piston_facing = _side(piston_facing)
    allow_destroy = _flag("allow_destroy", allow_destroy)
    state = view.state(cell)
    if state is None:
        return _unread(view, cell, 1)
    return _pushable(view, cell, state, push_dir, allow_destroy, piston_facing)


class Structure(NamedTuple):
    """What the resolver answers for one piston, one way.

    ``to_push`` and ``to_destroy`` are cells in the game's own list order
    (``getToPush``, ``getToDestroy``), standing as the game's stand when it
    does not resolve. ``reason`` says where it stopped then: ``"start"``,
    the first block cannot be pushed and does not pop; ``"blocked"``, a
    line meets a block it cannot push, or the piston itself; ``"limit"``,
    more than 12 blocks would move; and ``""`` where it resolves. ``at``
    is the cell it stopped at, or None."""

    piston: tuple
    facing: str
    extending: bool
    resolves: bool
    to_push: tuple
    to_destroy: tuple
    reason: str
    at: tuple | None


def structure(view: PlanView, piston, facing: str, *, extending: bool):
    """``PistonStructureResolver(level, piston, facing, extending)`` and its
    ``resolve()`` (javap, 26.3) over ``view`` as given, whatever stands at
    ``piston``: a :class:`Structure`, or an
    :class:`~heaton_voxel.craft.redstone.Unknown` yes or no where a cell it
    reads was not read.

    An extension starts one before the piston and pushes ``facing``; a
    retraction starts two before it and pulls back. This is the raw
    resolver: the game's resolver never sees a retracting piston's own arm,
    which ``moveBlocks`` clears before it asks, so asked here with the arm
    in place a retraction that would pull a block meets the arm and is
    blocked there. A malformed cell or side is an
    ``NBTError``, as is ``extending`` that is no ``bool``."""
    piston = _cell(piston)
    facing = _side(facing)
    extending = _flag("extending", extending)
    found = _structure(view, piston, facing, extending)
    if isinstance(found, Unknown):
        return found
    resolves, to_push, to_destroy, reason, at = found
    return Structure(piston, facing, extending, resolves, to_push, to_destroy,
                     reason, at)


# --------------------------------------------------------------------------
# The travel: one extension or one retraction of one piston
# --------------------------------------------------------------------------

_AIR = BlockState("minecraft:air")


class Travel(NamedTuple):
    """One extension (``extending`` true) or one retraction of the piston
    at ``piston``: the model's unit. A rule declares strokes; a stroke is
    one travel, or two.

    ``dropping`` is a return whose power ended while the piston's own
    extension was still under way: a sticky piston's then takes its arm and
    pulls nothing (``checkIfExtend``'s event 2), and a plain piston's is its
    ordinary return. It is the caller's word, never the model's: an
    extension that drops is refused."""

    piston: tuple
    extending: bool
    dropping: bool = False


class PushSet(NamedTuple):
    """What one travel of the piston at ``piston``, facing ``facing``,
    moves: ``to_push`` one cell toward :attr:`direction`, ``to_destroy``
    popped, each in the game's own list order (the resolver's).

    ``sticky`` is whether the piston is a sticky one. ``unpulled`` is
    ``""`` but for a sticky piston's return that pulls nothing, where it
    says why: nothing stands two before it, the block there is not
    pulled, or the pull does not resolve. A return always takes its arm,
    pull or no pull."""

    piston: tuple
    facing: str
    extending: bool
    to_push: tuple
    to_destroy: tuple
    sticky: bool = False
    unpulled: str = ""

    @property
    def direction(self) -> str:
        """The way the blocks move: the piston's facing as it extends, the
        opposite as it retracts."""
        return self.facing if self.extending else OPPOSITE[self.facing]

    @property
    def arm(self) -> tuple:
        """The cell before the piston, where its arm stands while it is
        out."""
        return _at(self.piston, self.facing)

    def moved(self) -> tuple:
        """``((from, to), ...)``, each pushed block's cell and the cell it
        lands in, in ``to_push``'s order."""
        step = self.direction
        return tuple((cell, _at(cell, step)) for cell in self.to_push)

    def swept(self) -> tuple:
        """Every cell the travel writes but the piston's own, sorted: the
        arm's cell, each pushed block's cell and the cell it lands in, and
        each popped cell."""
        cells = {self.arm, *self.to_push, *self.to_destroy}
        cells.update(to for _, to in self.moved())
        return tuple(sorted(cells))

    def vacated(self) -> tuple:
        """The swept cells the travel leaves air, sorted: every one no
        pushed block lands in, but the arm's cell where the piston goes
        out."""
        landed = {to for _, to in self.moved()}
        return tuple(cell for cell in self.swept()
                     if cell not in landed
                     and not (self.extending and cell == self.arm))


class Blocked(NamedTuple):
    """A travel the game does not make: the piston at ``piston`` stays as
    it is. ``reason`` is the resolver's -- ``"start"`` (the block before
    the piston cannot be pushed and does not pop), ``"blocked"`` (a line
    meets a block it cannot push, or the piston itself), ``"limit"`` (more
    than :data:`~heaton_voxel.craft.block_facts.MAX_PUSH_DEPTH` blocks) --
    or ``"extended"`` / ``"retracted"`` for a piston asked to go where it
    is already. ``at`` is the cell it stopped at (the piston's own for the
    last two) and ``block`` what stands there. ``str()`` says it in
    words: for one :func:`resolve` gave, the resolver's three reasons in
    the words a jammed piston's note says them in
    (``redstone._blocked_words``, asked over the view the resolver was
    asked over); for one made by hand, which has no view, the same words
    asked over the block alone (:class:`_BlockAlone`) where the block
    alone cannot be pushed, and otherwise that the world stopped it, which
    only a view can say how."""

    piston: tuple
    reason: str
    at: tuple
    block: BlockState | None

    def __str__(self) -> str:
        piston, at = self.piston, self.at
        if self.reason == "extended":
            return (f"the piston at {piston} is extended already: there is "
                    f"nothing to extend")
        if self.reason == "retracted":
            return (f"the piston at {piston} is retracted already: there is "
                    f"nothing to retract")
        said = getattr(self, "_words", None)
        if said is not None:
            return said
        if self.reason == "limit" or (self.reason == "blocked"
                                      and at == piston):
            # These two read no block and no facing: the jam note's own.
            return _blocked_words(None, piston, "up", True, self.reason, at)
        alone = _BlockAlone(self.block)
        if self.block is not None and _pushable(
                alone, at, self.block, "up", self.reason == "blocked",
                "up") is False:
            # What the block alone says, in the jam note's own words: with
            # no heights and no border, the push and the facing decide
            # only whether a PUSH block runs with its line, which both of
            # the resolver's asks of these two reasons say it does.
            return _blocked_words(alone, piston, "up", True, self.reason, at)
        block = "nothing read" if self.block is None else str(self.block)
        why = ("it is outside the world's heights or its border, or stands "
               "on its floor or at its top")
        if self.reason == "start":
            return f"the piston at {piston} cannot push {block} at {at}: {why}"
        return (f"the line the piston at {piston} pushes meets {block} at "
                f"{at}: {why}")

    def __repr__(self) -> str:
        return (f"Blocked(piston={self.piston!r}, reason={self.reason!r}, "
                f"at={self.at!r}, block={self.block!r})")


class _Said(Blocked):
    """A :class:`Blocked` that :func:`resolve` gave, carrying its words as
    ``redstone._blocked_words`` says them over the view it was resolved
    over -- the world's heights and border are the view's, not the
    block's -- for :meth:`Blocked.__str__` to say. It is equal to the
    :class:`Blocked` of the same four fields."""


class _BlockAlone:
    """A view of one block and no world, for a :class:`Blocked` made by
    hand: every cell holds ``block``, and no heights and no border bound
    it, so ``redstone._pushable`` and ``redstone._blocked_words`` asked
    over it say only what the block itself says."""

    __slots__ = ("block",)

    def __init__(self, block) -> None:
        self.block = block

    def state(self, cell):
        return self.block

    def y_range(self, cell):
        return None

    def in_border(self, cell) -> bool:
        return True


def _blocked(view, piston, facing: str, extending: bool, reason: str, at):
    """The :class:`Blocked` the resolver's failure at ``at`` is, its words
    ``redstone._blocked_words``' over ``view``, the view the resolver was
    asked over: the one home of these words, which a jammed piston's note
    says too."""
    found = _Said(piston, reason, at, view.state(at))
    found._words = _blocked_words(view, piston, facing, extending, reason, at)
    return found


#: What a dropped return says it pulls: what its extension pushed stands
#: where that extension put it. The game sends that return as event 2 where
#: the block two before the piston is still a moving piston extending the
#: same way, and is under half way, or already ticked this game tick, or in
#: a level that is mid-tick (``checkIfExtend`` 97-208; past those, event 1,
#: an ordinary return), and ``triggerEvent`` ends its travel where it
#: stands (360-420, javap, 26.3).
_DROPPED = ("left where its extension put it: a dropped return, whose power "
            "ended while that extension was still under way, takes its arm "
            "and pulls nothing; that the pulse was short is the caller's "
            "word, not the model's")


def resolve(view: PlanView, piston, *, extending: bool, dropping: bool = False):
    """What one travel of the piston at ``piston`` does: what the game's
    ``PistonBaseBlock.triggerEvent`` and ``moveBlocks`` (javap, 26.3) do
    with the resolver's answer. A :class:`PushSet`, a :class:`Blocked`,
    or an :class:`~heaton_voxel.craft.redstone.Unknown` yes or no saying
    why it cannot be judged.

    An extension is :func:`structure`'s: a :class:`PushSet` where it
    resolves, a :class:`Blocked` where it does not, and a :class:`Blocked`
    for a piston already out. A return is never blocked by what stands
    before the piston, since its arm goes whatever the resolver says
    (``moveBlocks`` clears it before it asks, and ``triggerEvent`` removes
    it on every other branch): a plain piston's moves nothing and takes its
    arm (519-530); a sticky piston's pulls the block two before it where
    that block can be moved toward the piston with the piston's own facing
    (``isPushable``, so a ``PUSH`` block is never pulled) and is pushed both
    ways or is a piston (439-488), by the resolver over the view with the
    arm read as air (``moveBlocks`` 0-42), and otherwise pulls nothing,
    :attr:`PushSet.unpulled` saying why -- among them a pull that does not
    resolve, whose ``false`` ``triggerEvent`` drops (491-500). A
    :class:`Blocked` for a piston already in.

    ``dropping`` is a return whose power ended while the piston's own
    extension was still under way, which the game makes where the block it
    pushed is still a moving piston two before it, extending the same way,
    and is under half way, or already ticked this game tick, or in a level
    that is mid-tick (``checkIfExtend``'s event 2, 97-208; past those,
    event 1, an ordinary return): ``triggerEvent`` ends that block's travel
    where it is and pulls nothing (360-420). So a sticky piston's dropped return takes its
    arm and pulls nothing, :attr:`PushSet.unpulled` saying the block was
    left where its extension put it, whatever stands two before it, which
    is not read; a plain piston's is its ordinary return. The model keeps
    no tick, so ``dropping`` is the caller's word; ``NBTError`` with
    ``extending`` true.

    ``Unknown`` where a cell it reads was not read, where a moving piston
    stands at the arm's cell or two before a sticky piston's return (a
    travel in progress, which nothing here follows), and where an extended
    piston has a block other than its arm before it, which its return
    removes by a rule not ported. It asks no signal: what powers a piston
    is :func:`~heaton_voxel.craft.redstone.quasi_powered`'s to say.
    ``NBTError`` where no piston stands at ``piston``, for a malformed cell,
    and for ``extending`` or ``dropping`` that is no ``bool``."""
    piston = _cell(piston)
    extending = _flag("extending", extending)
    dropping = _flag("dropping", dropping)
    if extending and dropping:
        raise NBTError("dropping=True with extending=True: only a return "
                       "drops, an extension never")
    state = view.state(piston)
    if state is None:
        return _unread(view, piston, 1)
    if state.name not in PISTONS:
        raise NBTError(f"{piston} holds {state}, not a piston: a travel is "
                       f"asked of a piston's own cell")
    props = _properties(state)
    facing = props["facing"]
    extended = props.get("extended") == "true"
    sticky = state.name == PISTONS[1]
    arm = _at(piston, facing)
    if extending:
        if extended:
            return Blocked(piston, "extended", piston, state)
        found = _structure(view, piston, facing, True)
        if isinstance(found, Unknown):
            return found
        resolves, to_push, to_destroy, reason, at = found
        if not resolves:
            return _blocked(view, piston, facing, True, reason, at)
        return PushSet(piston, facing, True, to_push, to_destroy, sticky)
    if not extended:
        return Blocked(piston, "retracted", piston, state)
    head = view.state(arm)
    if head is None:
        return _unread(view, arm, 1)
    if head.name == MOVING:
        return Unknown(f"a moving piston at {arm}: a travel in progress, "
                       f"which nothing here follows", cells=(arm,), high=1)
    if head.name != ARM and head.name not in AIR_BLOCKS:
        return Unknown(f"the piston at {piston} is extended with {head} "
                       f"before it at {arm}, not its arm: what its return "
                       f"leaves there is not ported", cells=(arm,), high=1)
    if not sticky:                                            # 519-530
        return PushSet(piston, facing, False, (), (), False)
    if dropping:                                              # 360-420
        return PushSet(piston, facing, False, (), (), True, _DROPPED)
    two = _at(arm, facing)
    ahead = view.state(two)
    if ahead is None:
        return _unread(view, two, 1)
    if ahead.name == MOVING:                                  # 360-420
        return Unknown(f"a moving piston at {two}: a travel in progress, "
                       f"which nothing here follows", cells=(two,), high=1)
    if ahead.name in AIR_BLOCKS:                              # 431-436
        return PushSet(piston, facing, False, (), (), True,
                       "nothing stands two before it")
    back = OPPOSITE[facing]
    able = _pushable(view, two, ahead, back, False, facing)   # 439-455
    if isinstance(able, Unknown):
        return able
    if not able:
        why = _unpushable_why(view, two, ahead, back, False, facing)
        return PushSet(piston, facing, False, (), (), True,
                       f"{ahead} at {two} is not pulled: {why}")
    if not (_mechanics(ahead).push == "PUSH_PULL" or ahead.name in PISTONS):
        return PushSet(piston, facing, False, (), (), True,  # 458-488
                       f"{ahead} at {two} is not pulled: only a block pushed "
                       f"both ways, or a piston, is pulled")
    cleared = view.with_cells({arm: _AIR})                    # moveBlocks 0-42
    found = _structure(cleared, piston, facing, False)
    if isinstance(found, Unknown):
        return found
    resolves, to_push, to_destroy, reason, at = found
    if not resolves:                                          # 491-500
        words = _blocked_words(cleared, piston, facing, False, reason, at)
        return PushSet(piston, facing, False, (), (), True,
                       f"the pull does not resolve: {words}")
    return PushSet(piston, facing, False, to_push, to_destroy, True)


def _landed(state: BlockState) -> BlockState:
    """A carried block as it is set down: ``waterlogged`` false where it
    has the property (javap, 26.3, ``PistonMovingBlockEntity.tick``
    123-166), otherwise as it was carried."""
    props = _properties(state)
    if props.get("waterlogged", "false") == "false":
        return state
    return BlockState(state.name, {**props, "waterlogged": "false"})


def apply(view: PlanView, pushset) -> dict:
    """The cells one travel writes, ``{cell: BlockState}`` in sorted cell
    order: what ``moveBlocks`` (javap, 26.3, 67-923) and the moving
    pistons it makes leave once they have set down what they carry.

    Every popped cell and every pushed block's cell becomes air (a
    waterlogged block's water with it), and each pushed block lands one
    cell toward :attr:`PushSet.direction`, ``waterlogged`` cleared. An
    extension sets the arm (:func:`arm_of`) before the piston and the
    piston ``extended=true``; a return leaves the arm's cell air unless a
    pulled block lands there, and the piston ``extended=false``.

    It moves each block as it was carried and models no update of its own
    on arrival: the game gives each arriving block one round of shape
    updates and one neighbor update, and runs its ``onPlace`` (a fence's
    arms, an observer's pulse, sand falling), none of which is followed
    here (:func:`describe` names the carried blocks that matter).

    ``NBTError`` for a ``pushset`` that is no :class:`PushSet`, and unless
    ``view`` holds the piston it was resolved for -- the same block,
    facing its way, in the pose the travel leaves -- and the blocks it
    carries."""
    if not isinstance(pushset, PushSet):
        raise NBTError(f"{pushset!r} is not a PushSet: apply what resolve "
                       f"gives")
    piston = _cell(pushset.piston)
    state = view.state(piston)
    kind = PISTONS[1] if pushset.sticky else PISTONS[0]
    pose = "true" if not pushset.extending else "false"
    if (state is None or state.name != kind
            or _properties(state).get("facing") != pushset.facing
            or _properties(state).get("extended") != pose):
        held = "nothing read" if state is None else str(state)
        raise NBTError(f"{piston} holds {held}, not the piston this travel "
                       f"was resolved for ({kind} facing {pushset.facing}, "
                       f"extended={pose}): apply a travel to the view it was "
                       f"resolved over")
    carried = {}
    for cell in pushset.to_push:                              # 84-145
        found = view.state(cell)
        if found is None or found.name in AIR_BLOCKS:
            held = "nothing read" if found is None else str(found)
            raise NBTError(f"{cell} holds {held}, not a block the travel of "
                           f"the piston at {piston} carries: apply a travel to "
                           f"the view it was resolved over")
        carried[cell] = found
    step = pushset.direction
    out: dict = {}
    for cell in pushset.to_destroy:                           # 193-335
        out[cell] = _AIR
    for cell in pushset.to_push:                              # 609-656
        out[cell] = _AIR
    for cell in pushset.to_push:                              # 338-465
        out[_at(cell, step)] = _landed(carried[cell])
    props = _properties(state)
    if pushset.extending:
        out[pushset.arm] = arm_of(state)                      # 468-598
        out[piston] = BlockState(state.name, {**props, "extended": "true"})
    else:
        out.setdefault(pushset.arm, _AIR)
        out[piston] = BlockState(state.name, {**props, "extended": "false"})
    return dict(sorted(out.items()))


class Traveled(NamedTuple):
    """One travel of a :func:`replay`: the :class:`Travel`, what
    :func:`resolve` answered (a :class:`PushSet`, a :class:`Blocked` or an
    :class:`~heaton_voxel.craft.redstone.Unknown`), the cells
    :func:`apply` wrote (``{}`` unless a :class:`PushSet`) and the view
    after it."""

    travel: Travel
    result: object
    cells: dict
    view: PlanView


def _travels(travels) -> tuple:
    """``travels`` as :class:`Travel` values, in the order given; each a
    :class:`Travel`, a ``(piston, extending)`` pair or a ``(piston,
    extending, dropping)`` triple. ``NBTError`` for what is no sequence of
    travels, and for an extension that drops."""
    words = (f"{travels!r} is not a sequence of travels: give Travel(piston, "
             f"extending) values or (piston, extending) pairs, in order, a "
             f"return that drops as (piston, False, True)")
    if isinstance(travels, (str, bytes, set, frozenset, dict)):
        raise NBTError(words)
    try:
        given = list(travels)
    except TypeError:
        raise NBTError(words) from None
    out = []
    for each in given:
        if isinstance(each, (str, bytes)):
            raise NBTError(words)
        try:
            fields = tuple(each)
        except TypeError:
            raise NBTError(words) from None
        if len(fields) == 2:
            piston, extending = fields
            dropping = False
        elif len(fields) == 3:
            piston, extending, dropping = fields
        else:
            raise NBTError(words)
        travel = Travel(_cell(piston), _flag("extending", extending),
                        _flag("dropping", dropping))
        if travel.extending and travel.dropping:
            raise NBTError(f"{each!r} is an extension that drops: only a "
                           f"return drops")
        out.append(travel)
    return tuple(out)


def replay(view: PlanView, travels) -> list:
    """Each travel resolved over the view the last one left, in the order
    given: a list of :class:`Traveled`.

    A :class:`PushSet` is applied and the next travel reads the view with
    its cells laid over it (``with_cells``); a :class:`Blocked` leaves the
    view as it was and the replay goes on, as the game would; after an
    :class:`~heaton_voxel.craft.redstone.Unknown` every later travel is an
    ``Unknown`` naming the first. ``travels`` are :class:`Travel` values,
    ``(piston, extending)`` pairs or ``(piston, extending, dropping)``
    triples; ``NBTError`` for what is no sequence of them, and as
    :func:`resolve` and :func:`apply` refuse."""
    done = []
    first = None
    for travel in _travels(travels):
        if first is not None:
            piston, unknown = first
            result = Unknown(f"follows the travel of the piston at {piston}, "
                             f"which could not be judged: {unknown.reason}",
                             cells=(travel.piston, *unknown.cells), high=1)
            done.append(Traveled(travel, result, {}, view))
            continue
        result = resolve(view, travel.piston, extending=travel.extending,
                         dropping=travel.dropping)
        cells: dict = {}
        if isinstance(result, PushSet):
            cells = apply(view, result)
            view = view.with_cells(cells)
        elif isinstance(result, Unknown):
            first = (travel.piston, result)
        done.append(Traveled(travel, result, cells, view))
    return done


def working_volume(view: PlanView, travels) -> frozenset:
    """Every cell the travels write but the pistons' own: the union of
    :meth:`PushSet.swept` over the :func:`replay`'s push sets, a
    :class:`Blocked` travel sweeping nothing. ``Refused`` where any travel
    cannot be judged, each such travel's reason in ``faults``."""
    replayed = replay(view, travels)
    unknowns = [done.result for done in replayed
                if isinstance(done.result, Unknown)]
    if unknowns:
        raise Refused(f"{len(unknowns)} of these travels cannot be judged, "
                      f"first: {unknowns[0].reason}",
                      [each.reason for each in unknowns])
    cells: set = set()
    for done in replayed:
        if isinstance(done.result, PushSet):
            cells.update(done.result.swept())
    return frozenset(cells)


class MotionFault(NamedTuple):
    """One thing :func:`check` finds of a travel: ``travel`` its place
    among the travels, from 0; ``kind`` ``"blocked"`` (the game does not
    make it), ``"unjudged"`` (the model cannot say what it does),
    ``"unclaimed"`` (it writes a cell the rule does not claim) or
    ``"pops"`` (it pops a block where the rule does not say its strokes
    pop); ``cell`` where; ``words`` what ``str()`` gives."""

    travel: int
    kind: str
    cell: tuple
    words: str

    def __str__(self) -> str:
        return self.words


_FAULT_ORDER = ("unclaimed", "pops")


def check(view: PlanView, travels, *, claimed, pops=()) -> list:
    """The model's faults of the travels, replayed over ``view``
    (:func:`replay`), as :class:`MotionFault` values in travel order and,
    within a travel, cell order: a travel that is :class:`Blocked`, at its
    ``at``, in its words (the limit of 12 among them); one that is an
    :class:`~heaton_voxel.craft.redstone.Unknown`, at the piston, with its
    reason; each swept cell (:meth:`PushSet.swept`) not in ``claimed``;
    and each popped cell not in ``pops``. A piston's own cell is never
    swept. That the replay ends in a declared pose, and that a stroke and
    its return come back to rest, is the writer's to hold, over
    ``replay(...)[-1].view``. ``claimed`` and ``pops`` are collections of
    cells; ``NBTError`` for what is not, and as :func:`replay` refuses."""
    claimed = frozenset(_cells_of(claimed))
    pops = frozenset(_cells_of(pops))
    faults = []
    before = view
    for index, done in enumerate(replay(view, travels)):
        result = done.result
        piston = done.travel.piston
        if isinstance(result, Blocked):
            faults.append(MotionFault(index, "blocked", result.at, str(result)))
        elif isinstance(result, Unknown):
            faults.append(MotionFault(index, "unjudged", piston, result.reason))
        else:
            found = []
            for cell in result.swept():
                if cell not in claimed:
                    found.append(MotionFault(
                        index, "unclaimed", cell,
                        f"the piston at {piston} pushes into {cell}, which the "
                        f"rule does not claim"))
            for cell in sorted(set(result.to_destroy)):
                if cell not in pops:
                    block = before.state(cell)
                    found.append(MotionFault(
                        index, "pops", cell,
                        f"the piston at {piston} would pop {block} at {cell}, "
                        f"which the rule does not say its strokes pop"))
            found.sort(key=lambda fault: (fault.cell, _FAULT_ORDER.index(fault.kind)))
            faults.extend(found)
        before = done.view
    return faults


class Flown(NamedTuple):
    """What :func:`flight` found.

    ``cycles`` is the count of whole cycles replayed; ``replayed`` every
    :class:`Traveled` in order, the travel that stopped or tore the flight
    last where it was resolved; ``view`` the view its last travel left, so
    a cycle torn after its first travel keeps what those travels moved.
    ``stop`` is the :class:`Blocked` that ended it -- the first travel of
    the next cycle, blocked by a dock or a block in its way -- or None;
    ``torn`` says, in
    words, the cycle (counted from 1) and the travel (counted from 1) at
    which the cycle no longer fit the engine -- a later travel blocked, a
    travel that cannot be judged, a cell that holds no piston where the
    cycle names one, or a piston already where its travel would take it --
    or ``""``. With neither, the flight reached its ``limit``.

    ``primed`` is each charge a travel set down beside a cell a neighbor
    signal reaches, as ``(cycle, travel, cell)``, the cycle and the travel
    within it counted from 1 as ``torn`` counts them, in the order the
    flight met them: that cell is air in the travel's :class:`Traveled`
    view and every view after it, while its ``cells`` are still what
    :func:`apply` wrote. ``()`` where none was."""

    cycles: int
    replayed: tuple
    view: PlanView
    stop: Blocked | None
    torn: str
    primed: tuple = ()


#: The resolver's own reasons, which a flight's first travel stops on.
_STOPS = ("start", "blocked", "limit")


def flight(view: PlanView, cycle, step, *, limit: int) -> Flown:
    """A flying machine's engine replayed: ``cycle`` again and again, each
    time ``step`` further on, over the view the last travel left, until it
    stops (a :class:`Flown`).

    ``cycle`` is travels in order (:class:`Travel` values, ``(piston,
    extending)`` pairs or ``(piston, extending, dropping)`` triples), each
    piston cell where that piston stands when its travel is made in the
    first cycle; cycle ``n`` (from 1) makes the same travels ``(n - 1) *
    step`` further on. ``step`` is a cell, the way one cycle carries the
    engine.

    It ends at the first of: a cycle whose **first** travel is
    :class:`Blocked` by the resolver (``stop`` is that :class:`Blocked`,
    in a jammed piston's words: a dock, or a block in the engine's way);
    a travel blocked later in a cycle, one that cannot be judged (an
    :class:`~heaton_voxel.craft.redstone.Unknown`), a cell that holds no
    piston where the cycle names one, or a piston asked to go where it is
    already (``torn`` says which, never an ``NBTError``: a twin whose
    engine falls apart ends so); or ``limit`` whole cycles.

    After each travel, every cell the travel set a ``minecraft:tnt`` down
    in is asked :func:`~heaton_voxel.craft.redstone.has_neighbor_signal`
    over the view with the travel laid, as ``TntBlock.onPlace`` asks it
    when the moving piston sets the block down: where one reaches it the
    charge is primed -- its cell becomes air before the next travel, and
    :attr:`Flown.primed` names it -- and where that cannot be said the
    flight is torn there, as by a travel that cannot be judged. Each
    charge of one travel is asked over that same view, before any of them
    is taken away. Nothing else a travel sets down is updated
    (:func:`apply`), a charge at rest is not asked, whatever a travel sets
    down beside it, and what a primed charge then does is not followed.

    Which travels a signal starts, and when, is the caller's to say, as
    each ``dropping`` is: the model follows no pulse and keeps no tick.
    ``NBTError`` for a ``cycle`` that is no non-empty sequence of travels,
    a malformed ``step``, and a ``limit`` that is no whole number of 1 or
    more."""
    travels = _travels(cycle)
    if not travels:
        raise NBTError("an empty cycle: a flight replays at least one travel")
    step = _cell(step)
    if type(limit) is not int or limit < 1:
        raise NBTError(f"limit={limit!r}: a flight's limit is a whole number "
                       f"of cycles, 1 or more")
    done: list = []
    primed: list = []
    cycles = 0
    stop = None
    torn = ""
    while cycles < limit and stop is None and not torn:
        shift = tuple(v * cycles for v in step)
        laid = view
        for index, travel in enumerate(travels):
            at = tuple(c + s for c, s in zip(travel.piston, shift))
            where = f"cycle {cycles + 1}, travel {index + 1}"
            moved = Travel(at, travel.extending, travel.dropping)
            held = laid.state(at)
            if held is not None and held.name not in PISTONS:
                torn = (f"{where}: no piston stands at {at}, where the cycle "
                        f"names one: it holds {held}")
                break
            result = resolve(laid, at, extending=travel.extending,
                             dropping=travel.dropping)
            if isinstance(result, PushSet):
                cells = apply(laid, result)
                laid = laid.with_cells(cells)
                spent, unknown = _charges(laid, cells)
                if unknown is not None:
                    cell, reason = unknown
                    done.append(Traveled(moved, result, cells, laid))
                    torn = (f"{where}: whether the charge it sets down at {cell} "
                            f"is primed cannot be judged: {reason}")
                    break
                if spent:
                    laid = laid.with_cells({cell: _AIR for cell in spent})
                    primed.extend((cycles + 1, index + 1, cell) for cell in spent)
                done.append(Traveled(moved, result, cells, laid))
                continue
            done.append(Traveled(moved, result, {}, laid))
            if isinstance(result, Unknown):
                torn = f"{where}: what it moves cannot be judged: {result.reason}"
            elif index == 0 and result.reason in _STOPS:
                stop = result
            else:
                torn = f"{where}: {result}"
            break
        else:
            cycles += 1
        view = laid
    return Flown(cycles, tuple(done), view, stop, torn, tuple(primed))


def _charges(view: PlanView, cells: dict) -> tuple:
    """``(spent, unknown)`` of the cells one travel wrote, laid in
    ``view``: ``spent`` the cells, in cell order, where it set a charge
    down that a neighbor signal reaches; ``unknown`` ``(cell, reason)`` for
    the first such cell where that cannot be said, or None."""
    spent = []
    for cell in sorted(cells):
        if cells[cell].name != _CHARGE:
            continue
        signal = has_neighbor_signal(view, cell)
        if isinstance(signal, Unknown):
            return (), (cell, signal.reason)
        if signal:
            spent.append(cell)
    return tuple(spent), None


def _engine_poses(view: PlanView, flight) -> list:
    """``[(pose, engine), ...]`` of a :class:`Flown` replayed over
    ``view``: ``view`` and the view each travel left, each with the cells
    the engine holds there. At the start the engine is every cell a travel
    moves from, its piston's, its pushed blocks' and a retracting arm's,
    that no earlier travel wrote, and the piston each travel names, moved
    or not, so a flight blocked at its first travel still has one; after a
    travel it is the cells it held and those the travel wrote but popped,
    less those that hold air there. A block of the world's that a later
    travel only lands in, or pops, is never the engine before it is."""
    start: set = set()
    written: set = set()
    for done in flight.replayed:
        origins = {done.travel.piston}
        result = done.result
        if isinstance(result, PushSet):
            origins.update(result.to_push)
            origins.add(result.piston)
            if not result.extending:
                origins.add(result.arm)
        start.update(origins - written)
        written.update(done.cells)

    def held(pose, cells):
        kept = set()
        for cell in cells:
            state = pose.state(cell)
            if state is None or state.name not in AIR_BLOCKS:
                kept.add(cell)
        return kept

    engine = held(view, start)
    poses = [(view, engine)]
    for done in flight.replayed:
        result = done.result
        if isinstance(result, PushSet):
            landed = {_at(cell, result.direction) for cell in result.to_push}
            popped = set(result.to_destroy) - landed - {result.arm, result.piston}
            engine = held(done.view, engine | (set(done.cells) - popped))
        poses.append((done.view, engine))
    return poses


def flight_signals(view: PlanView, flight) -> dict:
    """The signal check at every pose of a flight: ``{cell: words}`` in
    cell order, ``{}`` where it finds nothing.

    ``flight`` is a :class:`Flown`, what :func:`flight` gave replayed over
    ``view``. Its poses are ``view`` and the view each of its travels
    left, so between every two travels; the engine at each is the cells it
    holds there: at the start every cell a travel moves from that no
    earlier travel wrote, and each piston a travel names, and after a
    travel those and what it wrote, but a cell it only popped and a cell
    left air. At each pose, each cell of the engine a piston stands in,
    and the cell over it -- where a signal powers the piston too, by
    quasi-connectivity (``PistonBaseBlock.getNeighborSignal``) -- is asked
    :func:`~heaton_voxel.craft.redstone.has_neighbor_signal` over that pose
    with the engine's own signal sources taken out, each air, and its
    other blocks kept: a slime or honey block, a piston, a charge stand
    where they stand, so a source of the world's that powers a block of
    the engine powers what that block conducts to, as in the game. So
    what is asked is whether a signal of the world's reaches the piston:
    a fault where one does, said with the cell and the piston, and where
    that cannot be said, with why. A cell found at one pose is not asked
    again. What the engine's own sources power, which is how it flies, is
    not asked, and nor is what a lever or a button does once it is used;
    a piston no travel of the flight names and no travel moves is not
    asked, so a flight of no travels finds nothing. ``NBTError`` for a
    ``flight`` that is no :class:`Flown`."""
    if not isinstance(flight, Flown):
        raise NBTError(f"{flight!r} is not a Flown: ask the signals of what "
                       f"flight gives")
    faults: dict = {}
    for pose, engine in _engine_poses(view, flight):
        sources = {}
        for cell in sorted(engine):
            state = pose.state(cell)
            if state is not None and _mechanics(state).source:
                sources[cell] = _AIR
        bare = pose.with_cells(sources) if sources else pose
        for cell in sorted(engine):
            held = pose.state(cell)
            if held is None or held.name not in PISTONS:
                continue
            over = _at(cell, "up")
            for asked, what, powers in (
                    (cell, f"a piston of the engine stands at {cell} at a pose "
                           f"of its flight", ""),
                    (over, f"{over} is over a piston of the engine at {cell} "
                           f"at a pose of its flight",
                     ", which powers that piston")):
                if asked in faults:
                    continue
                signal = has_neighbor_signal(bare, asked)
                if isinstance(signal, Unknown):
                    faults[asked] = (f"{what}: whether a signal of the world's "
                                     f"reaches {asked} cannot be said: "
                                     f"{signal.reason}")
                elif signal:
                    faults[asked] = (f"{what}, and a signal of the world's "
                                     f"reaches {asked}{powers}")
    return dict(sorted(faults.items()))


def _count(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _carried_notes(state: BlockState) -> str:
    """What makes a carried block one whose arrival the game updates as
    :func:`apply` does not: one the signal model's rest report names
    (:func:`~heaton_voxel.craft.redstone.considered`), said as which of its
    three it is -- a signal source, a block that reads a signal
    (``family_of``), one a comparator reads -- or one whose generated
    footing is not ``()``; ``""`` for none."""
    props = _properties(state)
    notes = []
    if considered(state):
        record = mechanics(state.name, props)
        if record.source:
            notes.append("a signal source")
        if family_of(state.name) is not None:
            notes.append("a block that reads a signal")
        if record.analog:
            notes.append("a block a comparator reads")
    if footing(state.name, props) != ():
        notes.append("a block that stands only on a footing")
    return " and ".join(notes)


def describe(replayed) -> str:
    """A :func:`replay` in words: one line a travel -- the piston extends
    or retracts, moving and popping how many blocks, or pulls nothing and
    why, or the :class:`Blocked`'s or the
    :class:`~heaton_voxel.craft.redstone.Unknown`'s words -- then a line
    for each carried block that is a signal source, reads a signal, is
    read by a comparator or stands on a footing, since the game updates it
    as it arrives and :func:`apply` does not, and last :data:`D7`.

    A :class:`Flown` is said as a flight: a first line saying how many
    whole cycles it replayed and how it ended -- stopped, and by what;
    torn, and where; or at its limit -- then its travels as above, and
    :data:`D7`. The first line counts cycles and travels from 1, a travel
    within its cycle; the lines under it count travels from 0 across the
    whole flight, as a replay's do, so where a travel ended the flight the
    first line names its number below too. Each charge the flight primed
    (:attr:`Flown.primed`) has a line of its own before :data:`D7`, counted
    as the first line counts.
    ``NBTError`` for what is not a list of :class:`Traveled` or a
    :class:`Flown`."""
    if isinstance(replayed, Flown):
        whole = _count(replayed.cycles, "whole cycle")
        below = ""
        if replayed.replayed and not isinstance(replayed.replayed[-1].result,
                                                PushSet):
            below = f" (travel {len(replayed.replayed) - 1} below)"
        if replayed.stop is not None:
            end = (f"stopped: the first travel of cycle {replayed.cycles + 1}"
                   f"{below} does not go: {replayed.stop}")
        elif replayed.torn:
            where, _, words = replayed.torn.partition(": ")
            end = f"torn at {where}{below}: {words}"
        else:
            end = "not stopped within the limit of cycles asked"
        travels = _travel_lines(replayed.replayed)
        if not replayed.replayed:
            travels = ["no travels"]
        charges = [f"cycle {cycle}, travel {travel}: the charge set down at "
                   f"{cell} is primed: a neighbor signal reaches it, so the "
                   f"game takes the block away, a primed TNT in its place, "
                   f"which nothing here follows"
                   for cycle, travel, cell in replayed.primed]
        return "\n".join([f"a flight of {whole}, then {end}", *travels,
                          *charges, D7])
    if isinstance(replayed, (str, bytes)):
        raise NBTError(f"{replayed!r} is not a replay: describe what replay "
                       f"gives")
    try:
        given = list(replayed)
    except TypeError:
        raise NBTError(f"{replayed!r} is not a replay: describe what replay "
                       f"gives") from None
    lines = _travel_lines(given)
    if not given:
        lines.append("no travels")
    lines.append(D7)
    return "\n".join(lines)


def _travel_lines(given) -> list:
    """:func:`describe`'s lines for each :class:`Traveled` of ``given``, in
    order; ``NBTError`` for one that is not a :class:`Traveled`."""
    lines = []
    for index, done in enumerate(given):
        if not isinstance(done, Traveled):
            raise NBTError(f"{done!r} is not a Traveled: describe what replay "
                           f"gives")
        piston = done.travel.piston
        way = "extend" if done.travel.extending else "retract"
        result = done.result
        if isinstance(result, Blocked):
            lines.append(f"travel {index}: the piston at {piston} does not "
                         f"{way}: {result}")
            continue
        if isinstance(result, Unknown):
            lines.append(f"travel {index}: the piston at {piston} would {way}, "
                         f"and what it moves cannot be judged: {result.reason}")
            continue
        if result.unpulled:
            lines.append(f"travel {index}: the piston at {piston} retracts and "
                         f"pulls nothing: {result.unpulled}")
        else:
            lines.append(f"travel {index}: the piston at {piston} {way}s, "
                         f"moving {_count(len(result.to_push), 'block')} and "
                         f"popping {_count(len(result.to_destroy), 'block')}")
        for start, end in result.moved():
            landed = done.view.state(end)
            if landed is None:
                continue
            notes = _carried_notes(landed)
            if notes:
                lines.append(f"  {landed}, carried from {start} to {end}, is "
                             f"{notes}: the game updates it as it arrives, and "
                             f"nothing here follows that")
    return lines
