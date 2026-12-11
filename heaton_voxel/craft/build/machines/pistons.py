"""Pistons: the machines whose work is moving blocks.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. Two rules stand here.
:class:`RetractableBridge`, phase 3's, the first that moves a block,
answers the catalog's request "retractable bridges" (``catalog.RULES``) at
span 1; :class:`PistonDoor` answers "piston door 2×2" at that one size,
four sticky pistons shutting a doorway two wide and two high. The piston
doors of M2 widen both and join them here.

**Where each design came from.**

* ``RetractableBridge``: a sticky piston lifting one block into the gap of
  a walkway and pulling it back -- the game's own ``PistonBaseBlock``
  (``checkIfExtend``, ``triggerEvent``: only a sticky piston pulls) and
  ``PistonMovingBlockEntity`` (``TICKS_TO_EXTEND`` 2), fed by a floor
  lever through one dot of dust and a block of casing. Ours: the layout,
  its two banks and its feed. Its verdicts:
  ``fixtures/machines/pistons.json``, from the game's run of 2026-11-29.
* ``PistonDoor``: two stacked pairs of sticky pistons, one pair each side
  of the doorway, the upper piston of each pair under a lintel line of
  powered dust and the lower one powered by quasi-connectivity alone --
  the game's ``PistonBaseBlock.getNeighborSignal``, which asks the cells
  round ``pos.above()`` as well as its own (javap 26.3). The stacked
  sticky pair with a quasi-powered lower piston is the common 2x2 door
  feed (Minecraft Wiki, "Tutorial: Piston uses", piston doors). Ours: the
  layout, the top line and the single post the lever hangs on.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ..._plan_entry import refuse_many
from ...block_facts import facts
from ...blockinfo import check_state
from ...style import FROM_PALETTE
from .casing import _pair, keep
from .circuit import Circuit, HAND, Net, Port, Stroke
from .parts import Part
from .scenario import (
    Expect,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wait,
    Wake,
)

__all__ = ["RetractableBridge", "PistonDoor"]

#: The circuit's name, and its twin's.
_NAME = "retractable bridge"
_TWIN_NAME = "retractable bridge, piston not sticky"

#: The casing role of the five casing cells, and the deck's role
#: (``casing.ROLES``).
_CASING_ROLE = "line"
_DECK_ROLE = "leaf"

#: The one stroke's name.
_STROKE = "deck"

#: The rule's name, as its refusals say it.
_RULE = "RetractableBridge"

#: The bridge's own row for its casing, beyond the role ``line``: the
#: lever's power passes through the casing it stands on to the dust, and
#: from the dust through the feed to the piston.
_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must pass "
                    "through it to the dust and from the dust to the piston")

#: The bridge's own row for its deck, beyond the role ``leaf``: the deck is
#: what a player walks across with the bridge out.
_NO_FULL_TOP = "nobody walks on it: its top is not full"


class RetractableBridge:
    """A sticky piston lifting one block into the gap of a walkway, and
    pulling it back: the catalog's "retractable bridges" at span 1, the
    phase-3 slice of the machine program, the first rule that moves a
    block, small enough to run in every turn and at every hash class.

    ``span`` is the deck's length in blocks, 1, the one length built in
    phase 3 (:attr:`SPANS`); a longer deck is a bank of pistons, which
    comes with M2's piston doors. ``casing`` names the block of the five
    casing cells -- the feed beside the piston, the lever's block and the
    two banks -- and ``deck`` the block the piston lifts: each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as
    its canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both: a
    bridge in another casing than the one the game ran is ``static``, and
    one picked cell by cell would be another layout at every site.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    walkway's floor course. The walkway runs along ``out``:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(0, -3, 0)`` (:attr:`PISTON`)             a sticky piston pushing
                                                up, retracted
    ``(0, -2, 0)`` (:attr:`HOME`)               the deck block, marked
                                                ``casing="leaf"``
    ``(1, -3, 0)`` (:attr:`FEED`)               casing: the block beside
                                                the piston that carries
                                                its power
    ``(1, -2, 0)`` (:attr:`DUST`)               dust, a dot
    ``(1, -1, 0)``                              casing: the lever's
                                                block, in the floor
                                                course beside the deck
    ``(1, 0, 0)`` (:attr:`LEVER`)               a floor lever, off
    ``(0, -1, -2)``, ``(0, -1, -1)``            casing: the near bank
    (:attr:`STAND`)
    ``(0, -1, 1)`` (:attr:`FAR`)                casing: the far bank
    ==========================================  ========================

    Nine blocks in a 2 x 4 x 4 box; the five casing cells are marked
    ``casing="line"``. Volume: :attr:`DECK`, ``(0, -1, 0)``, kept clear for
    ``sweep``, where the deck rises to; ``(0, 0, 0)`` and ``(0, 1, 0)`` for
    ``access``, the room a walker crosses in. One port, ``switch``, the
    lever worked by hand from the near bank, :attr:`STAND`; one net,
    ``switch``, from the lever to the piston; one stroke, ``deck``: the
    piston's extension pushes the deck block from :attr:`HOME` to
    :attr:`DECK`, and its retraction brings it back.

    **The feed is direct, and nothing else is powered.** The lever gives
    its 15 to the block it stands on; the dust under that block takes it;
    a dust gives its power to the block it stands on whatever its sides
    are, so :attr:`FEED` carries it to the piston beside it, at the
    piston's own level. The dust is a dot, so it gives nothing sideways:
    of the cells the piston's quasi-connectivity reads -- the four beside
    :attr:`HOME` and the one over it -- none shows a signal with the lever
    on, and the arm's cell beside the dust reads nothing either. So the
    piston answers one input, at its own cell, in both directions, as the
    static signal model reads it (``redstone.quasi_powered``).

    **Timing**, by the bytecode (javap 26.3): a lever used after tick t
    queues the piston's block event, run at t + 1; the moving piston adds
    half a stroke a tick (``PistonMovingBlockEntity.TICKS_TO_EXTEND`` 2)
    and sets its block down on the tick after it reaches the end, t + 3;
    so :meth:`scenarios` measures 3 ticks out and 3 back, as
    ``extended`` and ``retracted``, with a timeout of 20 for each. The
    game's run of 2026-11-29 measured exactly that in each of the eight
    frames, 3 out and 3 back, every one of 2,720 copies holding over the
    256 hash classes and 16 seamed residues, two launches of five repeats,
    and its wake changing no cell; the twin went still in the same 3 and
    3, and failed in every copy, its deck block still in the gap after
    ``retracted`` (``fixtures/machines/pistons.json``).

    **Chiral.** The banks are two cells and one, so a mirror image is no
    turn of it: its eight turns are eight layouts, each one its own
    structure in the game. **Positional.** It holds dust and a piston, the
    blocks whose updates meet their neighbors in an order a site's
    position sets, so its verdicts cover the hash classes and seamed
    residues they ran at.

    **What it is honest about.** At rest the gap is one block deep: it
    stops a walk and not a jump. :meth:`crossing` says so of a placed
    bridge over a world. A pit worth the name is M2's ``span`` and
    ``width``. And its banks and its deck are walked on, which no role
    asks of a block: ``redstone_ore`` and ``deepslate_redstone_ore`` are
    taken as either, and a walker that does not sneak lights one
    (``RedStoneOreBlock.stepOn`` calls ``interact``, which sets ``lit``;
    javap 26.3), a cell of the machine changed by crossing it, until its
    random tick puts it out.

    **The twin** (:meth:`twin`) is the same nine parts with a piston that
    is not sticky, and the same stroke, declared to return. Every cell of
    it stands at rest, its signal reaches the piston and its extension is
    the rule's; its retraction takes the arm away and leaves the deck
    block out (``PistonBaseBlock.triggerEvent``: only a sticky piston
    pulls; javap 26.3), so ``toggle`` fails in every turn, and the
    writer's motion check refuses it: the stroke does not come back as
    declared.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a span other than 1
    (``NBTError``: a span of 2 or more is M2's; one that is no whole
    number of 1 or more says so); for ``casing`` and ``deck`` each,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`: nothing, fluid, no top dust or a
    floor lever stands on, a signal source or reader, a block entity, a
    block that falls or changes by itself, one whose sides its neighbors
    set, a snowy one) or that is no conductor -- glass is refused for
    that -- and a deck that cannot play the role ``leaf`` (nothing, fluid,
    a source or reader, a block entity, a block that falls or changes by
    itself, one that does not stand by itself, one whose sides its
    neighbors set, a snowy one, one a piston does not both push and pull
    -- obsidian -- a sticky one, an unbreakable one) or that has no full
    top to walk on, as a bottom stair has not. Either one that is no
    plain block (:meth:`.parts.Part.block`) is refused too. Stone, smooth
    stone, stone bricks and planks carry it; glass is a deck.

    Immutable and hashable: equal to another when their spans, casings
    and decks are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The deck cell: the walkway's floor course, empty at rest, where the
    #: deck block rises to. Local (across, up, out), designed facing south.
    DECK = (0, -1, 0)
    #: Where the deck block rests, on the piston.
    HOME = (0, -2, 0)
    #: The sticky piston, pushing up.
    PISTON = (0, -3, 0)
    #: The casing beside the piston that carries its power.
    FEED = (1, -3, 0)
    #: The dust, a dot, under the lever's block.
    DUST = (1, -2, 0)
    #: The floor lever, on the casing at ``(1, -1, 0)``.
    LEVER = (1, 0, 0)
    #: The near bank's cell beside the gap, where a player works the lever.
    STAND = (0, -1, -1)
    #: The far bank.
    FAR = (0, -1, 1)
    #: The spans built so far.
    SPANS = (1,)

    __slots__ = ("_span", "_casing", "_deck", "_memo")

    def __init__(self, span: int = 1, *, casing, deck):
        set_ = object.__setattr__
        set_(self, "_span", _span(span))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_deck", _kept_deck(deck))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a RetractableBridge is immutable")

    def __delattr__(self, name):
        raise AttributeError("a RetractableBridge is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "RetractableBridge":
        return self

    def __deepcopy__(self, memo) -> "RetractableBridge":
        return self

    def __reduce__(self):
        return _rebuilt_bridge, (self._span, self._casing, self._deck)

    # -- what it is ----------------------------------------------------------

    @property
    def span(self) -> int:
        """The deck's length in blocks: 1."""
        return self._span

    @property
    def casing(self) -> BlockState:
        """The block of the five casing cells: its canonical state less the
        properties a block update derives."""
        return self._casing

    @property
    def deck(self) -> BlockState:
        """The block the piston lifts: its canonical state less the
        properties a block update derives."""
        return self._deck

    def _key(self) -> tuple:
        return (self._span,
                (self._casing.name,
                 tuple(sorted(self._casing.properties.items()))),
                (self._deck.name,
                 tuple(sorted(self._deck.properties.items()))))

    def __eq__(self, other) -> bool:
        if not isinstance(other, RetractableBridge):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((RetractableBridge, self._key()))

    def __repr__(self) -> str:
        return (f"<RetractableBridge span={self._span} "
                f"casing={self._casing} deck={self._deck}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, sticky: bool) -> Circuit:
        """The bridge of :class:`RetractableBridge`'s docstring, its piston
        sticky or not."""
        casing = self._casing
        parts = [Part.piston(self.PISTON, pushing="up", sticky=sticky),
                 Part.block(self.HOME, self._deck, casing=_DECK_ROLE),
                 Part.block(self.FEED, casing, casing=_CASING_ROLE),
                 Part.dust(self.DUST, dot=True),
                 Part.block((1, -1, 0), casing, casing=_CASING_ROLE),
                 Part.lever(self.LEVER, on="down"),
                 Part.block((0, -1, -2), casing, casing=_CASING_ROLE),
                 Part.block(self.STAND, casing, casing=_CASING_ROLE),
                 Part.block(self.FAR, casing, casing=_CASING_ROLE)]
        return Circuit(
            parts, name=name,
            ports=[Port("switch", self.LEVER, "north", HAND,
                        stand=self.STAND)],
            nets=[Net("switch", (self.LEVER,), (self.PISTON,))],
            volume={self.DECK: "sweep", (0, 0, 0): "access",
                    (0, 1, 0): "access"},
            strokes=[Stroke(_STROKE, self.PISTON, (self.HOME,))])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The retractable bridge, unplaced, named ``"retractable
        bridge"``: what a session places and what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"retractable bridge,
        piston not sticky"``: the same parts and stroke with a piston that
        is not sticky, which pushes the deck out and leaves it there. It
        differs from :meth:`circuit` in the piston's block alone."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the bridge is written at rest;
        2. the lever is pulled, and a tick on ``Snapshot("mid")`` records
           the box, the deck's cell a moving piston -- which the next step
           holds, so the game is asked that it moves;
        3. the box goes still within 20 ticks of the pull, the ticks it
           took measured as ``extended`` (3 by the bytecode's arithmetic,
           and 3 in the game's run in every frame);
           the deck block stands in :attr:`DECK`, the piston is extended,
           and ``Snapshot("out")`` records the bridge out, a pose;
        4. the lever is pushed back, and the box goes still within 20
           ticks, measured as ``retracted`` (3 by the same arithmetic, and
           3 in the game's run):
           :attr:`DECK` is air, the deck block is home, every state of the
           box stands as it did at rest, and ``Snapshot("back")`` records
           it, a pose.

        Each window counts from the stimulus before it, and no step needs
        a player, the sky or a dimension. Built for the deck's id, which
        two of its steps name."""
        return (_toggle(self._deck.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the bridge,
        which must pass, and its twin, which must fail, in every frame. No
        cross case: a bridge in another casing is ``static``."""
        scenarios = self.scenarios()
        return (("retractable_bridge", self.circuit(), scenarios, "pass"),
                ("retractable_bridge_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The bridge stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its deck cell at ``(x, y, z)``
        itself -- the floor course is ``up=-1``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The bridge placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)`` -- the deck cell:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def crossing(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this bridge or its twin, laid over the world -- its cells, its
        volume as air -- so it reads the same before the machine is written
        and after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        with no jump, from the near bank's world cell, in the box of the
        claim grown by two on x and z and ``HEAD_ROOM`` up:

        1. with the deck out (``placed.world_pose("deck")`` laid too) the
           far bank must be reached and the walk come back, else ``"with
           the deck out nobody walks from <near> to <far> and back"``;
        2. at rest the far bank must not be reached without a jump, else
           ``"at rest a walk crosses from <near> to <far> with no jump: the
           gap is bridged by what stands round it"``.

        Where nobody can stand on the near bank -- a block over it, inside
        the box -- the first walk has nowhere to start, and its fault is
        the answer; the second, which could not cross either, says
        nothing.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is
        only partly generated, naming every one: a walk over blocks that
        are not there yet would read them as air, and say nothing of the
        crossing the world will have."""
        from ...survey import StepSpace, reachable
        from .._common import AIR, HEAD_ROOM

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"crossing reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        near = placed.world_cell(self.STAND)
        far = placed.world_cell(self.FAR)
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        out = dict(rest)
        out.update(placed.world_pose(_STROKE))
        claim = placed.claim()
        low = (min(c[0] for c in claim) - 2, min(c[1] for c in claim),
               min(c[2] for c in claim) - 2)
        high = (max(c[0] for c in claim) + 2,
                max(c[1] for c in claim) + HEAD_ROOM,
                max(c[2] for c in claim) + 2)
        _refuse_unready(save, dimension, low, high)
        faults = []
        space = StepSpace(save, overlay=out, dimension=dimension)
        if space.stand_top(*near) is None:
            return [f"with the deck out nobody walks from {near} to {far} "
                    f"and back"]
        walked = reachable(space, near, low, high, allow_jump=False)
        if far not in walked.reached or far in walked.stranded:
            faults.append(f"with the deck out nobody walks from {near} to "
                          f"{far} and back")
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*near) is None:
            return faults
        walked = reachable(space, near, low, high, allow_jump=False)
        if far in walked.reached:
            faults.append(f"at rest a walk crosses from {near} to {far} with "
                          f"no jump: the gap is bridged by what stands round "
                          f"it")
        return faults


def _refuse_unready(save, dimension, low, high, walk="crossing") -> None:
    """The ``NBTError`` naming every chunk the columns from ``low`` to
    ``high`` reach that has never been generated or is only partly
    generated, before :meth:`RetractableBridge.crossing` or
    :meth:`PistonDoor.passage` -- ``walk``, the name its words give --
    walks them; a chunk that cannot be read raises as it does
    everywhere."""
    dim = save.dimension(dimension)
    faults = []
    for chunk_x in range(low[0] >> 4, (high[0] >> 4) + 1):
        for chunk_z in range(low[2] >> 4, (high[2] >> 4) + 1):
            accessor = dim.blocks(chunk_x, chunk_z)    # raises if unreadable
            if accessor is None:
                faults.append(f"chunk ({chunk_x}, {chunk_z}) has never been "
                              f"generated")
            elif not accessor.finished:
                faults.append(f"chunk ({chunk_x}, {chunk_z}) is only partly "
                              f"generated ({accessor.status})")
    if faults:
        raise NBTError(f"{walk} walks blocks that are not there yet, which "
                       f"it would read as air: {'; '.join(faults)}")


def _span(span) -> int:
    """``span`` if it is a span built so far, else the ``NBTError``
    saying why not."""
    if (isinstance(span, bool) or not isinstance(span, int)
            or span < 1):
        raise NBTError(f"RetractableBridge's span is a whole number of 1 or "
                       f"more, the deck's length in blocks, not {span!r}")
    if span not in RetractableBridge.SPANS:
        raise NBTError("RetractableBridge is built at span 1: a longer deck "
                       "is a bank of pistons, which comes with the piston "
                       "doors (M2)")
    return span


def _one_block(block, argument: str, rule: str = _RULE) -> None:
    """The refusals of a value that is no single block, before
    :func:`.casing.keep` is asked: a Mix or a Material (``refuse_many``'s
    words), and anything else that is no id, ``BlockState`` or ``(name,
    properties)``, in the words phase 2's rules refused it in -- a tuple
    taken only where it is a pair of a name and properties, as
    :func:`.casing._pair` reads one, so ``("minecraft:stone",)`` is
    refused here and never in ``keep``'s words, which offer a Mix or a
    Material the bridge refuses. ``FROM_PALETTE`` and ``None`` are left
    to :func:`.casing.keep`, whose words name them."""
    if block is FROM_PALETTE or block is None:
        return
    refuse_many(block)
    if not (isinstance(block, (str, BlockState)) or _pair(block)):
        raise TypeError(f"{rule}'s {argument} is a block -- an id, a "
                        f"BlockState or (name, properties) -- not {block!r}")


def _written(block) -> BlockState:
    """The canonical state of a block :func:`.casing.keep` has taken, as
    its refusals name it."""
    return check_state(block).canonical()


def _kept_casing(casing) -> BlockState:
    """``casing`` as the bridge keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    bridge's own row, that it conducts."""
    _one_block(casing, "casing")
    kept = keep(casing, _CASING_ROLE, rule=_RULE,
                stands="its lever, its dust and its feed stand on",
                probe=RetractableBridge.FEED)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _kept_deck(deck) -> BlockState:
    """``deck`` as the bridge keeps it: refused as a Mix or a Material,
    then held to the role ``leaf`` (:func:`.casing.keep`), then to the
    bridge's own row, that its top is full to walk on."""
    _one_block(deck, "deck")
    kept = keep(deck, _DECK_ROLE, rule=_RULE, stands="its piston lifts",
                probe=RetractableBridge.HOME, argument="deck")
    written = _written(deck)
    if not facts(written.name, written.properties).holds("up"):
        raise NBTError(f"{_RULE} refuses deck={written}: {_NO_FULL_TOP}")
    return kept


@lru_cache(maxsize=None)
def _toggle(deck: str) -> Scenario:
    """RetractableBridge's one scenario (:meth:`RetractableBridge.scenarios`)
    for a deck of the block ``deck``, built once a block."""
    bridge = RetractableBridge
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(bridge.LEVER),
        Wait(1),
        Snapshot("mid"),
        Expect(bridge.DECK, block="minecraft:moving_piston"),
        Still(timeout=20, name="extended"),
        Expect(bridge.DECK, block=deck),
        Expect(bridge.PISTON, {"extended": "true"}),
        Snapshot("out"),
        Use(bridge.LEVER),
        Still(timeout=20, name="retracted"),
        Expect(bridge.DECK, block="minecraft:air"),
        Expect(bridge.HOME, block=deck),
        Unchanged("rest", name="restored"),
        Snapshot("back"),
    ))


def _rebuilt_bridge(span, casing, deck) -> RetractableBridge:
    """A bridge rebuilt through its constructor, which is how one
    unpickles."""
    return RetractableBridge(span, casing=casing, deck=deck)


# --------------------------------------------------------------------------
# PistonDoor
# --------------------------------------------------------------------------

#: The door's circuit name, and its twin's.
_DOOR_NAME = "piston door 2x2"
_DOOR_TWIN_NAME = "piston door 2x2, a piston not sticky"

#: The rule's name, as its refusals say it.
_DOOR = "PistonDoor"

#: The door's own row for its casing, beyond the role ``line``: the lever's
#: power passes through the post to its dust, and the lintel's dust powers
#: the pistons through the lintel.
_DOOR_NOT_A_CONDUCTOR = ("it carries no signal, and the lever's power must "
                         "pass through the post to its dust, and from the "
                         "lintel's dust to the pistons")


class PistonDoor:
    """A doorway two wide and two high, shut by four sticky pistons at the
    pull of a lever and opened by its push back: the catalog's "piston door
    2×2", the first of M2's piston doors, built at that one size on the
    parts phase 3 left.

    ``width`` and ``height`` are the doorway's, in blocks, 2 and 2, the one
    size built (:attr:`SIZES`); any other is M2's. ``casing`` names the
    block of the fifteen casing cells -- the sill, the post the lever
    hangs on and the lintel -- and ``leaf`` the block of the four leaves
    the pistons push into the doorway: each an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused for both: a door
    in another casing or leaf than the one the game ran is ``static``, and
    one picked cell by cell would be another layout at every site.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. The wall runs along ``across``, a walker passes along ``out``,
    and the doorway is :attr:`DOORWAY`, ``(0..1, 0..1, 0)``:

    ==========================================  ========================
    cells                                       part
    ==========================================  ========================
    ``(-3..3, -1, 0)``                          casing: the sill
    ``(-3, 0, 0)``, ``(-3, 1, 0)``              casing: the post
    ``(-3, 1, 1)`` (:attr:`LEVER`)              a lever on the post's
                                                out side, off
    ``(-3, 2, 0)`` (:attr:`POST_DUST`)          dust on the post
    ``(-2, 0, 0)``, ``(-2, 1, 0)``              sticky pistons pushing
                                                east, retracted
    ``(3, 0, 0)``, ``(3, 1, 0)``                sticky pistons pushing
                                                west, retracted
    ``(-1, 0, 0)``, ``(-1, 1, 0)``,             the leaves, marked
    ``(2, 0, 0)``, ``(2, 1, 0)``                ``casing="leaf"``
    (:attr:`HOMES`)
    ``(-2..3, 2, 0)``                           casing: the lintel
    ``(-2..3, 3, 0)``                           dust on the lintel
    ==========================================  ========================

    Thirty-one blocks in a 7 x 5 x 2 box; the fifteen casing cells are
    marked ``casing="line"``. Volume: the doorway, kept clear for
    ``sweep``, where the leaves come to; the four cells before it and the
    four behind it, ``(0..1, 0..1, -1)`` and ``(0..1, 0..1, 1)``, for
    ``access``, the room a walker passes through in; and ``(-3, 3, 0)``
    ``clear``, over the post's dust, since a block that conducts there
    cuts the dust's climb to the lintel line, and the rest check refuses
    one there too. One port, ``switch``, the lever worked by hand from
    :attr:`STAND`, two blocks out from the post; one net, ``switch``, from
    the lever to the four pistons; four strokes, ``low_left``,
    ``high_left``, ``low_right`` and ``high_right`` (:attr:`PISTONS`), each
    pushing its one leaf from its home into the doorway and, declared to
    return, pulling it back.

    **The mechanism.** The lever gives its 15 to the post block it hangs
    on; the dust on the post takes it, 15, and climbs to the lintel line,
    14 at the post's end and down to 9 at the far one; every lintel block
    under powered dust is powered. Each upper piston has a powered block over it, a
    direct input. Each lower piston is powered by quasi-connectivity alone:
    ``PistonBaseBlock.getNeighborSignal`` asks the cells round
    ``pos.above()`` as well as those round the piston's own cell (javap
    26.3), and the lintel block over the upper piston is one of them two
    cells up, as the static signal model reads it
    (``redstone.quasi_powered``). A lower piston hears of it when the
    piston over it changes. The stacked sticky pair with a quasi-powered
    lower piston is the common 2x2 door feed (Minecraft Wiki, "Tutorial:
    Piston uses", piston doors); the layout, the top line and the single
    post are ours.

    **Timing.** A lever used after tick t queues each piston's block event,
    run at t + 1, and a moving piston sets its block down on the tick after
    it reaches the end, t + 3, as the bridge's does
    (``PistonMovingBlockEntity.TICKS_TO_EXTEND`` 2; javap 26.3): so
    :meth:`scenarios` measures ``closed`` and ``opened``, with a timeout of
    20 for each, and asks that a tick after the pull the upper west
    doorway cell holds a moving piston. The development runs of
    2026-11-29, one launch of 32 copies a frame, found all four pistons out
    3 ticks after the pull and home 3 after the second in all eight frames
    and every copy, the lower pistons not lagging; the game's own verdicts
    are the family's fixture's.

    **Chiral.** The post stands on one side, so a mirror image is no turn
    of it: its eight turns are eight layouts. **Positional.** It holds dust
    and pistons, whose updates meet their neighbors in an order a site's
    position sets, so its verdicts cover the hash classes and seamed
    residues they ran at.

    **What it is honest about.** It is open at rest and the lever shuts
    it, since a piston is written retracted; a door shut at rest waits for
    an extended rest pose. One lever, on one side: nobody on the far side
    can work it. Another casing or leaf is ``static`` and refused at the
    default proof. And the frame seals its own doorway and nothing round
    it: on open ground a walk goes round the frame, and the wall it stands
    in is the builder's, which is why :meth:`passage` walks the doorway's
    two columns alone. The role ``leaf`` asks nothing of a leaf's
    collision or of its sides, so two kinds of leaf are taken that the
    door does not answer for. A leaf a walker passes through, powder snow,
    shuts nothing: :meth:`passage` says so of its shut pose. A leaf whose
    sides its neighbors set -- a pane, bars, a fence, a wall -- is carried
    into the doorway with the sides it had at rest, joined to the
    retracted pistons and not to each other, and the shut pose, which
    :func:`~.standing.motion_check` holds state for state, is that and not
    what a block update would make of it. Neither is game-run, so either
    is ``static`` and refused at the default proof.

    **The twin** (:meth:`twin`) is the same thirty-one parts with
    ``low_left``'s piston not sticky, and the same four strokes, all
    declared to return. It shuts as the door does and, opened, leaves that
    one leaf in the doorway (``PistonBaseBlock.triggerEvent``: only a
    sticky piston pulls; javap 26.3), so ``toggle`` fails in every turn,
    and the writer's motion check refuses it: ``low_left`` does not come
    back as declared.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a width or height that is no
    whole number of 1 or more, and any size but 2 by 2 (``NBTError``: M2's,
    but 3 by 3, which names :class:`~.door3.PistonDoor3`, and 4 by 4, which
    names :class:`~.door4.PistonDoor4`);
    for ``casing`` and ``leaf`` each, ``FROM_PALETTE``, ``None``, a Mix, a
    Material or anything that is no block (a ``TypeError``); text that does
    not parse (the parser's ``ValueError``); a block, property or value the
    game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    (:func:`.casing.unfit`) or that is no conductor -- glass is refused for
    that -- and a leaf that cannot play the role ``leaf`` (obsidian, a
    sticky block, a block entity, a block that falls, one that does not
    stand by itself, among the role's rows). Either one that is no plain
    block (:meth:`.parts.Part.block`) is refused too. Nobody walks on a
    leaf, so unlike the bridge's deck its top need not be full: glass and
    a bottom slab are leaves.

    Immutable and hashable: equal to another when their sizes, casings and
    leaves are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The doorway's four cells, local (across, up, out), designed facing
    #: south: the west column low and high, then the east.
    DOORWAY = ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
    #: Each stroke's piston, by the stroke's name, in the order the strokes
    #: and the net's sinks are declared.
    PISTONS = MappingProxyType({"low_left": (-2, 0, 0),
                                "high_left": (-2, 1, 0),
                                "low_right": (3, 0, 0),
                                "high_right": (3, 1, 0)})
    #: Each stroke's leaf, where it rests, by the stroke's name.
    HOMES = MappingProxyType({"low_left": (-1, 0, 0),
                              "high_left": (-1, 1, 0),
                              "low_right": (2, 0, 0),
                              "high_right": (2, 1, 0)})
    #: The lever, on the post's out side.
    LEVER = (-3, 1, 1)
    #: The dust on the post.
    POST_DUST = (-3, 2, 0)
    #: The floor block a player stands on to work the lever.
    STAND = (-3, -1, 2)
    #: The floor blocks :meth:`passage` walks from and to: two before the
    #: doorway's west column, and two behind it.
    NEAR = (0, -1, -2)
    FAR = (0, -1, 2)
    #: The sizes built so far, ``(width, height)``.
    SIZES = ((2, 2),)

    __slots__ = ("_width", "_height", "_casing", "_leaf", "_memo")

    def __init__(self, width: int = 2, height: int = 2, *, casing, leaf):
        set_ = object.__setattr__
        size = _door_size(width, height)
        set_(self, "_width", size[0])
        set_(self, "_height", size[1])
        set_(self, "_casing", _kept_door_casing(casing))
        set_(self, "_leaf", _kept_leaf(leaf))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a PistonDoor is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PistonDoor is immutable")

    # A value copies as itself, and pickles through its constructor, as the
    # bridge does.
    def __copy__(self) -> "PistonDoor":
        return self

    def __deepcopy__(self, memo) -> "PistonDoor":
        return self

    def __reduce__(self):
        return _rebuilt_door, (self._width, self._height, self._casing,
                               self._leaf)

    # -- what it is ----------------------------------------------------------

    @property
    def width(self) -> int:
        """The doorway's width in blocks: 2."""
        return self._width

    @property
    def height(self) -> int:
        """The doorway's height in blocks: 2."""
        return self._height

    @property
    def casing(self) -> BlockState:
        """The block of the fifteen casing cells: its canonical state less
        the properties a block update derives."""
        return self._casing

    @property
    def leaf(self) -> BlockState:
        """The block of the four leaves: its canonical state less the
        properties a block update derives."""
        return self._leaf

    def _key(self) -> tuple:
        return (self._width, self._height,
                (self._casing.name,
                 tuple(sorted(self._casing.properties.items()))),
                (self._leaf.name,
                 tuple(sorted(self._leaf.properties.items()))))

    def __eq__(self, other) -> bool:
        if not isinstance(other, PistonDoor):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PistonDoor, self._key()))

    def __repr__(self) -> str:
        return (f"<PistonDoor {self._width}x{self._height} "
                f"casing={self._casing} leaf={self._leaf}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, low_left_sticky: bool) -> Circuit:
        """The door of :class:`PistonDoor`'s docstring, ``low_left``'s
        piston sticky or not."""
        casing = self._casing

        def block(cell):
            return Part.block(cell, casing, casing=_CASING_ROLE)

        parts = [block((across, -1, 0)) for across in range(-3, 4)]
        parts += [block((-3, 0, 0)), block((-3, 1, 0)),
                  Part.lever(self.LEVER, on="north"),
                  Part.dust(self.POST_DUST)]
        for stroke, piston in self.PISTONS.items():
            parts.append(Part.piston(
                piston, pushing="east" if piston[0] < 0 else "west",
                sticky=low_left_sticky or stroke != "low_left"))
            parts.append(Part.block(self.HOMES[stroke], self._leaf,
                                    casing=_DECK_ROLE))
        for across in range(-2, 4):
            parts += [block((across, 2, 0)), Part.dust((across, 3, 0))]
        volume = dict.fromkeys(self.DOORWAY, "sweep")
        for across, up, _ in self.DOORWAY:
            volume[(across, up, -1)] = "access"
            volume[(across, up, 1)] = "access"
        volume[(-3, 3, 0)] = "clear"
        return Circuit(
            parts, name=name,
            ports=[Port("switch", self.LEVER, "south", HAND,
                        stand=self.STAND)],
            nets=[Net("switch", (self.LEVER,), tuple(self.PISTONS.values()))],
            volume=volume,
            strokes=[Stroke(stroke, piston, (self.HOMES[stroke],))
                     for stroke, piston in self.PISTONS.items()])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The piston door, unplaced, named ``"piston door 2x2"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized("circuit",
                              lambda: self._made(_DOOR_NAME, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"piston door 2x2, a
        piston not sticky"``: the same parts and strokes with
        ``low_left``'s piston not sticky, which pushes its leaf into the
        doorway and leaves it there. It differs from :meth:`circuit` in
        that piston's block alone."""
        return self._memoized("twin",
                              lambda: self._made(_DOOR_TWIN_NAME, False))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(toggle,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit -- the bridge's ``toggle`` step for step over
        four strokes:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when
           no cell of the box changes, and every state stands as at rest:
           the door is written at rest, open;
        2. the lever is pulled, and a tick on ``Snapshot("mid")`` records
           the box, the upper west doorway cell a moving piston -- which
           the next step holds, so the game is asked that it moves;
        3. the box goes still within 20 ticks of the pull, the ticks it
           took measured as ``closed`` (3 by the bytecode's arithmetic):
           each doorway cell holds the leaf block, each piston is
           extended, and ``Snapshot("shut")`` records the door shut, a
           pose;
        4. the lever is pushed back, and the box goes still within 20
           ticks, measured as ``opened`` (3 by the same arithmetic): each
           doorway cell is air, each leaf is home, every state of the box
           stands as it did at rest, and ``Snapshot("back")`` records it,
           a pose.

        Each window counts from the stimulus before it, and no step needs
        a player, the sky or a dimension. Built for the leaf's id, which
        its steps name."""
        return (_door_toggle(self._leaf.name),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the door, which
        must pass, and its twin, which must fail, in every frame. No cross
        case: a door in another casing or leaf is ``static``."""
        scenarios = self.scenarios()
        return (("piston_door", self.circuit(), scenarios, "pass"),
                ("piston_door_twin", self.twin(), scenarios, "fail"))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The door stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the sill's cell under the doorway's
        low west cell at ``(x, y, z)`` itself -- the floor course is
        ``up=-1``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The door placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the doorway's low west cell:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk this rule states does not hold over
        ``save``, ``[]`` where it does: ``placed``, a placed circuit of
        this door or its twin, laid over the world -- its cells, its volume
        as air -- so it reads the same before the machine is written and
        after. Two walks by :func:`~heaton_voxel.craft.survey.reachable`
        from :attr:`NEAR`'s world cell, in the box of the doorway's two
        columns alone -- ``across`` 0 and 1, ``out`` -2 to 2, ``up`` -1 to
        ``HEAD_ROOM`` -- since the rule answers for its doorway: on open
        ground a walk goes round the frame, and the wall it stands in is
        the builder's.

        1. at rest, with no jump, :attr:`FAR` must be reached and the walk
           come back, else ``"with the door open nobody walks through from
           <near> to <far> and back"``;
        2. with all four strokes out (``placed.world_pose(...)`` laid too),
           with a jump allowed, :attr:`FAR` must not be reached, else
           ``"with the door shut a walk passes from <near> to <far>"``.

        Where nobody can stand on :attr:`NEAR` -- a block over it, inside
        the box -- the first walk has nowhere to start, and its fault is
        the answer; the second, which could not pass either, says nothing.

        ``NBTError`` for anything but a placed circuit of this value, and
        for a box reaching a chunk that has never been generated or is only
        partly generated, naming every one, as
        :meth:`RetractableBridge.crossing` refuses them."""
        from ...survey import StepSpace, reachable
        from .._common import AIR, HEAD_ROOM

        if (not isinstance(placed, Circuit)
                or placed.unplaced() not in (self.circuit(), self.twin())):
            raise NBTError(f"passage reads a placed circuit of {self!r}, "
                           f"its circuit() or twin() turned by a frame, not "
                           f"{placed!r}")
        near = placed.world_cell(self.NEAR)
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((across, up, out))
                   for across in (0, 1) for up in (-1, HEAD_ROOM)
                   for out in (-2, 2)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        shut = dict(rest)
        shut.update(placed.world_pose(*self.PISTONS))
        faults = []
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*near) is None:
            return [f"with the door open nobody walks through from {near} to "
                    f"{far} and back"]
        walked = reachable(space, near, low, high, allow_jump=False)
        if far not in walked.reached or far in walked.stranded:
            faults.append(f"with the door open nobody walks through from "
                          f"{near} to {far} and back")
        # The shut walk needs no stand_top guard of its own: the pose
        # changes the doorway and the homes alone, at ``out`` 0, and the
        # cells stand_top reads over NEAR are at ``out`` -2, so where the
        # open walk could start the shut one can. A jump allowed is the
        # stricter claim, that not even a jump passes; under the lintel no
        # leaf leaves room to stand on it, so here no jump passes where a
        # step does not.
        space = StepSpace(save, overlay=shut, dimension=dimension)
        walked = reachable(space, near, low, high, allow_jump=True)
        if far in walked.reached:
            faults.append(f"with the door shut a walk passes from {near} to "
                          f"{far}")
        return faults


def _door_size(width, height) -> tuple:
    """``(width, height)`` if it is a size built so far, else the
    ``NBTError`` saying why not: each a whole number of 1 or more, and
    together one of :attr:`PistonDoor.SIZES`."""
    for name, value in (("width", width), ("height", height)):
        if (isinstance(value, bool) or not isinstance(value, int)
                or value < 1):
            raise NBTError(f"{_DOOR}'s {name} is a whole number of 1 or "
                           f"more, the doorway's {name} in blocks, not "
                           f"{value!r}")
    if (width, height) == (3, 3):
        raise NBTError(f"{_DOOR} is built 2 wide and 2 high: the doorway 3 "
                       f"wide and 3 high is a rule of its own, "
                       f"PistonDoor3(casing=, leaf=), from "
                       f"heaton_voxel.craft.build.machines.door3")
    if (width, height) == (4, 4):
        raise NBTError(f"{_DOOR} is built 2 wide and 2 high: the doorway 4 "
                       f"wide and 4 high is a rule of its own, "
                       f"PistonDoor4(casing=, leaf=), from "
                       f"heaton_voxel.craft.build.machines.door4")
    if (width, height) not in PistonDoor.SIZES:
        raise NBTError(f"{_DOOR} is built 2 wide and 2 high: a doorway "
                       f"{width} wide and {height} high comes with the "
                       f"piston doors of M2")
    return width, height


def _kept_door_casing(casing) -> BlockState:
    """``casing`` as the door keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    door's own row, that it conducts."""
    _one_block(casing, "casing", _DOOR)
    kept = keep(casing, _CASING_ROLE, rule=_DOOR,
                stands="its lever and its dust stand on", probe=(-3, 0, 0))
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_DOOR} refuses casing={written}: "
                       f"{_DOOR_NOT_A_CONDUCTOR}")
    return kept


def _kept_leaf(leaf) -> BlockState:
    """``leaf`` as the door keeps it: refused as a Mix or a Material, then
    held to the role ``leaf`` (:func:`.casing.keep`). Nobody walks on a
    leaf, so it has no row of the door's own."""
    _one_block(leaf, "leaf", _DOOR)
    return keep(leaf, _DECK_ROLE, rule=_DOOR,
                stands="its pistons push into the doorway",
                probe=PistonDoor.HOMES["low_left"], argument="leaf")


@lru_cache(maxsize=None)
def _door_toggle(leaf: str) -> Scenario:
    """PistonDoor's one scenario (:meth:`PistonDoor.scenarios`) for leaves
    of the block ``leaf``, built once a block."""
    door = PistonDoor
    return Scenario("toggle", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Use(door.LEVER),
        Wait(1),
        Snapshot("mid"),
        Expect((0, 1, 0), block="minecraft:moving_piston"),
        Still(timeout=20, name="closed"),
        *(Expect(cell, block=leaf) for cell in door.DOORWAY),
        *(Expect(piston, {"extended": "true"})
          for piston in door.PISTONS.values()),
        Snapshot("shut"),
        Use(door.LEVER),
        Still(timeout=20, name="opened"),
        *(Expect(cell, block="minecraft:air") for cell in door.DOORWAY),
        *(Expect(home, block=leaf) for home in door.HOMES.values()),
        Unchanged("rest", name="restored"),
        Snapshot("back"),
    ))


def _rebuilt_door(width, height, casing, leaf) -> PistonDoor:
    """A door rebuilt through its constructor, which is how one
    unpickles."""
    return PistonDoor(width, height, casing=casing, leaf=leaf)
