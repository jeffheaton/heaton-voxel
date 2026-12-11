"""Lifts: the machines that carry a rider between floors.

Each rule here is a value, as every machine rule is: named by what it is
made of, it gives the :class:`~.circuit.Circuit` it lays, the twin built
to fail beside it, and the scenarios the game's test server is asked, so
the probe (``tools/probe_machines.py --rule <Rule>``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`PistonElevator`, which answers the catalog's request "piston
elevators" (``catalog.RULES``): a deck stuck to an upright flying engine,
carried between two floors by stone buttons, two at each floor.

**Where the design came from.** The engine is :class:`~.flying.
FlyingMachine`'s upright slime engine, original to this library, with one
more block: a deck stuck to its lowest slime, in the plane behind it. The
triggers, the observer wires and the buttons are this library's too (the
later track's group 7 design, section 4.1; its prototype is
``later/group7/proto/lift.py``'s ``button_lift``, which flew in the game in
all eight frames on 2026-12-10, free-standing and boxed in stone, at rises
1 to 4). The facts it rests on, each read off the 26.4 bytecode (javap,
2026-12-10), beside those :mod:`.flying` gives its engine:

* a moving block carries every entity it meets with it
  (``PistonMovingBlockEntity.moveCollidedEntities``, through
  ``moveEntityByPiston``), and where the block it moves is slime it also
  sets the entity's speed along the push to a block a tick
  (``setDeltaMovement``): a rider standing on slime is thrown off it, so a
  deck is never slime -- and never honey, which slime does not stick to;
* a sticky block drags what stands beside it only where that can move
  (``PistonStructureResolver.addBlockLine`` asks ``isPushable`` and skips
  what is not): the obsidian dock under the engine, and the two obsidian
  plugs beside its resting slime at floor level, stay where they are, and
  glazed terracotta, which a piston pushes and never pulls
  (``PushReaction.PUSH``), is left behind -- the twin;
* a button powers the block it hangs on strongly and holds its line 20
  ticks for stone (``ButtonBlock.ticksToStayPressed``), and dust beside,
  on or under a strongly powered block takes its signal from it
  (``DefaultRedstoneWireEvaluator.calculateTargetStrength``, through
  ``RedstoneWireBlock.getBlockSignal`` and the level's
  ``getBestNeighborSignal``): each button powers a casing block, and the
  block a dust, so no observer watches a button and every one may be
  pressed by a seeded run's ``--then press``;
* an observer's pulse is 2 ticks, given out of the side opposite the one
  it watches (``ObserverBlock.startSignal``, ``getSignal``): the engine's
  own observers watch a trigger observer at each dock, never a lamp or a
  lever, so nothing holds a piston out by quasi-connectivity at the top
  dock, and the flyer's lamp is not needed.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...errors import IllegalBlock
from ...geometry import Frame, heading_of
from ...style import FROM_PALETTE
from .casing import keep
from .circuit import HAND, Circuit, Flight, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Drop,
    Expect,
    Lying,
    Press,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Wait,
    Wake,
    seamed_fraction,
)
from .stock import CARGO

__all__ = ["PistonElevator"]

#: The circuit's name, and its twin's.
_NAME = "piston elevator"
_TWIN_NAME = "piston elevator, deck of glazed terracotta"

#: The rule's name, as its refusals say it.
_RULE = "PistonElevator"

_OBSIDIAN = "minecraft:obsidian"
_AIR = "minecraft:air"
_BUTTON = "minecraft:stone_button"
#: The twin's deck: a block a piston pushes and never pulls, so slime does
#: not drag it.
_TWIN_DECK = "minecraft:white_glazed_terracotta"
_SLIME, _HONEY = "minecraft:slime_block", "minecraft:honey_block"

#: The casing roles (``casing.ROLES``): the casing under dust and buttons
#: carries the signal; the landings are a run of floor; the deck is
#: carried.
_LINE_ROLE, _COURSE_ROLE, _DECK_ROLE = "line", "course", "leaf"

#: The flights' names and the ports' names.
_UP, _DOWN = "up", "down"
_GO_LOW, _CALL_LOW = "go_low", "call_low"
_GO_HIGH, _CALL_HIGH = "go_high", "call_high"

#: Game ticks of a leg, from the press: 2 for each observer between the
#: button's dust and the engine (the trigger and, from the top, the relay;
#: from the far floor's button, the wire's too), then the flyer's ``4 +
#: 10 d``; and the button's own line, 20 ticks, then 2 for each observer
#: of the same path as its release runs back to the dock, and 2 for the
#: last pulse to end, whichever is later.
_FIRST, _PER_BLOCK, _LAST = 2, 10, 2
_PULSE = 2
_HOLD = 20

#: The words of the rule's own refusals.
_NOT_A_CONDUCTOR = ("it carries no signal, and each button's power must "
                    "pass through the block it hangs on to the dust beside, "
                    "on or under it")
_DECK_STICKY = {
    _SLIME: ("a rider on slime is thrown off it: a moving slime block sets "
             "what it carries going a block a tick along the push "
             "(PistonMovingBlockEntity.moveCollidedEntities)"),
    _HONEY: ("slime does not stick to honey, so the engine would leave a "
             "honey deck behind"),
}
_NO_FULL_TOP = "a rider stands on the deck: its top is not full"


def _rise(rise) -> int:
    """``rise`` as the elevator keeps it, or the refusal."""
    if isinstance(rise, bool) or not isinstance(rise, int):
        raise TypeError(f"{_RULE}'s rise is a whole number of blocks between "
                        f"its floors, 1 or more, not {rise!r}")
    if rise < 1:
        raise NBTError(f"{_RULE} rises 1 block or more, not {rise}")
    return rise


class PistonElevator:
    """A deck that carries a rider ``rise`` blocks between two floors on an
    upright slime engine, sent up and down by stone buttons, two at each
    floor: the catalog's "piston elevators".

    ``rise`` is the whole blocks between the floors, 1 or more
    (:attr:`RISES`, 1 to 3, are what the game is asked; any other is
    ``tiled``). ``casing`` names the block under every dust and button and
    of the two landings: held to the casing roles ``line`` and ``course``
    (:mod:`.casing`), and a conductor. ``deck`` names the block the rider
    stands on: held to the role ``leaf`` -- a block slime carries -- with a
    full top, and never slime or honey, refused by name. Both are named at
    the call; a Mix or a Material is refused for either. Slime only.

    **The mechanism.** :class:`~.flying.FlyingMachine`'s upright engine --
    two halves, each two slime blocks in line, a sticky piston beside one
    and an observer behind it -- flies between an obsidian dock under it
    and one over it, ``rise`` blocks apart, 10 ticks a block, and carries
    the deck stuck to its lowest slime. Each dock has a trigger observer
    the engine's end observer watches when it rests there. A button at the
    lower floor (``go_low``) powers dust that the low trigger watches, and
    the engine climbs; a button at the upper floor (``call_high``) sends
    its pulse down a wire of observers to the same dust. The upper
    floor's ``go_high`` powers dust a relay observer watches, which the
    high trigger watches, and the lower floor's ``call_low`` sends its
    pulse up a wire of observers to the same dust; the engine comes down.
    A press where the engine does not stand runs to an empty dock and does
    nothing: a call from the floor it stands at is no leg. A dock observer
    fires once at a button's rise and once at its fall, 20 ticks on, by
    when the engine has left.

    **The layout**, local ``(across, up, out)`` designed facing south,
    ``(0, 0, 0)`` the cell over the deck at the lower floor, the frame's
    origin the block under it (the lowest slime, which is ``up=-1``, the
    floor course); ``d`` is ``rise``:

    ====================================  ====================================
    cell                                  part
    ====================================  ====================================
    ``(0, -1, 0)``, ``(0, 0, 0)``         slime
    ``(1, -1, 0)``                        an observer watching down
    ``(1, 0, 0)``                         a sticky piston pushing up
    ``(0, 1, 0)``                         a sticky piston pushing down
    ``(0, 2, 0)``                         an observer watching up
    ``(1, 1, 0)``, ``(1, 2, 0)``          slime
    ``(0, -1, 1)``                        the deck (:attr:`DECK`), its top
                                          flush with the lower floor
    ``(0, -2, 0)``, ``(1, d + 3, 0)``     obsidian, the docks
    ``(-1, -1, 0)``, ``(0, -1, -1)``      obsidian, the plugs: the floor
                                          beside the resting slime
    ``(1, -2, 0)``                        the low trigger, an observer
                                          watching east
    ``(2, -2, 0)``, ``(3, -2, 0)``,       dust, each on casing
    ``(3, -2, 1)``
    ``(3, y, 0)``, ``y`` -1 to ``d``      the down wire: observers watching
                                          up
    ``(3, d + 1, 0)``                     dust over the down wire
    ``(3, -1, 1)``; ``(3, 0, 1)``         casing over the low dust; a stone
                                          button on it, ``go_low``
    ``(3, d + 1, 1)``; ``(3, d + 1, 2)``  casing beside the down wire's dust;
                                          a stone button on its south face,
                                          ``call_high``
    ``(0, d + 3, 0)``                     the high trigger, an observer
                                          watching west
    ``(-1, d + 3, 0)``                    the relay, an observer watching
                                          west
    ``(-2, d + 3, 0)``, ``(-2, d + 3,     dust, the second on casing
    1)``
    ``(-2, y, 0)``, ``y`` 1 to ``d + 2``  the up wire: observers watching
                                          down
    ``(-2, -1, 0)``; ``(-2, 0, 0)``       casing; dust under the up wire
    ``(-2, 0, 1)``; ``(-2, 0, 2)``        casing beside that dust; a stone
                                          button on its south face,
                                          ``call_low``
    ``(-2, d + 2, 1)``; ``(-2, d + 1,     casing under the high dust; a
    1)``                                  stone button under it, ``go_high``
    ``(x, -1, 2)``, ``(x, d - 1, 2)``,    the landings, casing
    ``x`` -1 to 1
    ====================================  ====================================

    Volume: ``flight`` at ``(0, y, 0)`` and ``(1, y, 0)`` for ``y`` in 3 to
    ``d + 2`` (the engine's corridor) and at ``(0, y, 1)`` for ``y`` in 0 to
    ``d + 1`` (the deck's column and the rider's room over it at the top);
    ``clear`` at the cells beside a slime's path and no others --
    ``(-1, y, 0)`` and ``(0, y, -1)`` for ``y`` in 0 to ``d``, beside the
    lower slime column, and ``(2, y, 0)``, ``(1, y, -1)`` and ``(1, y, 1)``
    for ``y`` in 1 to ``d + 2``, beside the upper one. Nothing sticky ever
    stands beside the upper column's cells below ``y`` 1, so those stay
    the owner's floor; at floor level the two cells beside the resting
    slime are the plugs, so the lower floor has no hole.

    **Ports**, four hand ports: ``go_low`` at ``(3, 0, 1)``, stood on the
    deck ``(0, -1, 1)``; ``call_low`` at ``(-2, 0, 2)``, stood at ``(-2,
    -1, 3)``; ``go_high`` and ``call_high`` at the upper floor, not walked
    to (``walked=False``), since nobody walks there before the lift exists.
    :attr:`doorstep` is ``(0, -1, 3)``, the floor block one beyond the
    lower landing, at every rise.

    **Below rise 3 the upper landing is in the lower one's way.** Both
    landings stand at ``z`` 2, ``rise`` apart, so at rise 1 the upper
    landing lies in the feet cell of a body on the lower one and at rise 2
    in its head cell: the lower landing cannot be stood on, and from the
    doorstep the upper landing is a block's step at rise 1 and a wall at
    rise 2. A rider then boards the deck from the side, over the open
    floor at ``(-1, -1, 1)`` or ``(1, -1, 1)``, which the walk from the
    doorstep reaches with no jump; walled in on both sides, the lower
    floor of such a lift has no way onto the deck. From rise 3 on the
    lower landing stands under two clear cells and is walked onto.
    :meth:`describe` says so. Kept on purpose: the rises the game is asked
    are the tiling's counts 1, 2 and 3 (``proof.TILED_COUNTS``), and one
    layout at every rise is what makes a tiling.

    **Flights**: ``up``, started by ``go_low`` -- the piston ``(1, 0, 0)``
    extends and drops, the piston at ``(0, 2, 0)`` extends and retracts --
    step ``(0, 1, 0)``, ``rise`` cycles, carrying the engine's eight blocks
    and the deck; and ``down``, started by ``go_high`` after it -- ``(0, d
    + 1, 0)`` extends and drops, ``(1, d - 1, 0)`` extends and retracts --
    step ``(0, -1, 0)``. The call buttons start the same travels and stay
    ports; the scenario's ``Expect``s hold their legs. A circuit that
    declares a flight is destructive: written only with
    ``allow_destruction=True``, from a worksite's builder. No strokes and
    no nets: what starts a travel is an observer's pulse, which the static
    model does not follow, so it is written at ``run`` or ``tiled`` only.

    **Tiles**: step ``(0, 1, 0)``, ``count`` the rise, the unit one slice
    of shaft staggered by height -- the corridor's two ``flight`` cells at
    ``y`` 3, the deck column's at ``y`` 0, the down wire's observer at
    ``y`` -1, the up wire's at ``y`` 1, the lower slime column's two
    ``clear`` cells at ``y`` 0 and the upper one's three at ``y`` 1 -- and
    the tail everything that moves on with the rise: the upper dock and
    its trigger and relay, the wires' tops, the upper buttons and their
    casing, the top of every column and the upper landing. The twin
    declares no tiles.

    **The twin** (:meth:`twin`) is the same layout with a deck of white
    glazed terracotta, which a piston pushes and never pulls, so slime does
    not drag it: the engine flies and leaves the deck. The motion check
    refuses it, since its flight's pose has the deck carried.

    **What it is honest about** (:meth:`describe`): at the upper floor the
    cell east of the deck is open shaft down to the lower floor, kept clear
    as it is beside the slime's path, so a step that way is a fall of the
    rise -- from a rise of 2, since at rise 1 that cell, ``(1, 0, 1)``, is
    in no volume: it is the air over the lower floor a rider boards from,
    the step is a 1-block drop onto that floor, and only the cells over it
    are clear; the upper landing floats until a story is built to it; below
    rise 3 the lower landing is under the upper one, and the deck is
    boarded from the side (above); a rider
    is an item in the game's runs, and a player's ride is not judged; a
    press while the engine moves is play (below); a chunk border in the
    shaft is not judged.

    **A press while it moves.** :attr:`PRESS_WHILE_MOVING` says what the
    development sweep of 2026-12-10 found when ``go_low`` was pressed at
    each of the last ten ticks of a descent at rise 3: the lift always came
    to rest whole at a floor, which floor depending on the tick. It is
    play, and no verdict holds it.

    **Seamed shares** (:meth:`seamed`): ``scenario.seamed_fraction`` over
    the built circuit's ``box(volume=False)``, 6 across by ``d + 7`` up by
    4 out, the plugs and the landings making it 4 deep -- at rise 3 7.86%
    of sites facing south or north and 10.79% facing east or west, against
    the prototype's 6.4%, which had no plug -- so a session checks its site
    for its class (``scenario.site_class``) first.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``rise`` that is no whole
    number (a ``TypeError``, a bool among them) or less than 1 (an
    ``NBTError``); for ``casing`` and ``deck`` each, ``FROM_PALETTE``,
    ``None``, a Mix, a Material or anything that is no block (a
    ``TypeError``); a block the game lacks (``IllegalBlock``); and, as an
    ``NBTError`` naming why, a casing that cannot play the roles ``line``
    and ``course`` or that is no conductor, and a deck of slime or honey,
    one that cannot play the role ``leaf``, or one whose top is not full.

    Immutable and hashable: equal to another when its rise, casing and deck
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The rises the catalog samples, which the game is asked.
    RISES = (1, 2, 3)
    #: The block of every button.
    BUTTON = _BUTTON
    #: The deck's cell at rest.
    DECK = (0, -1, 1)
    #: The lower floor's buttons.
    GO_LOW = (3, 0, 1)
    CALL_LOW = (-2, 0, 2)
    #: The plugs: the floor cells beside the resting slime, obsidian.
    PLUGS = ((-1, -1, 0), (0, -1, -1))
    #: What a press of ``go_low`` at each of the last ten ticks of a
    #: descent did, at rise 3, from the development sweep's run.
    #: Every copy of all eight frames ended with the engine and the deck
    #: whole at a dock -- the sweep's ``--quick`` development run of
    #: 2026-12-10, 16 hash classes and 16 seamed residues, 32 copies a
    #: frame, ``go_high`` pressed and ``go_low``
    #: pressed ``t`` ticks later, the descent still at 38: at ``t`` 32 and
    #: 33 the press did nothing and the lift rested at the lower floor; at
    #: 28 to 31 and 34 to 37 it came down and went back up, still at the
    #: upper floor 36 to 56 ticks after the second press. Never torn, never
    #: stopped between floors; which floor it ends at is the press's tick.
    PRESS_WHILE_MOVING = (
        "the game's runs pressed go_low in each of the last ten ticks of a "
        "descent at rise 3, and in every copy the lift came to rest whole "
        "at a floor: pressed 5 or 6 ticks before it lands it stays at the "
        "lower floor, and at any other of those ticks it lands and goes "
        "back up, so wait for it to stop before pressing again")

    __slots__ = ("_rise", "_casing", "_deck", "_memo")

    def __init__(self, rise, *, casing, deck):
        set_ = object.__setattr__
        set_(self, "_rise", _rise(rise))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_deck", _kept_deck(deck))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a PistonElevator is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PistonElevator is immutable")

    def __copy__(self) -> "PistonElevator":
        return self

    def __deepcopy__(self, memo) -> "PistonElevator":
        return self

    def __reduce__(self):
        return _rebuilt, (self._rise, self._casing, self._deck)

    # -- what it is ----------------------------------------------------------

    @property
    def rise(self) -> int:
        """The whole blocks between the floors, 1 or more."""
        return self._rise

    @property
    def casing(self) -> BlockState:
        """The block under every dust and button and of the landings: its
        canonical state less the properties a block update derives."""
        return self._casing

    @property
    def deck(self) -> BlockState:
        """The block the rider stands on: its canonical state less the
        properties a block update derives."""
        return self._deck

    @property
    def doorstep(self) -> tuple:
        """The local floor block one beyond the lower landing, ``(0, -1,
        3)``."""
        return (0, -1, 3)

    def go_high(self) -> tuple:
        """The local cell of the upper floor's ``go_high`` button, a
        ceiling button: ``(-2, rise + 1, 1)``."""
        return (-2, self._rise + 1, 1)

    def call_high(self) -> tuple:
        """The local cell of the upper floor's ``call_high`` button:
        ``(3, rise + 1, 2)``."""
        return (3, self._rise + 1, 2)

    @staticmethod
    def engine(k: int) -> tuple:
        """The local cells of the engine's eight blocks, ``k`` blocks above
        its rest: ``k`` 0 at the lower floor, ``k == rise`` at the upper."""
        return tuple(sorted((x, k + y, 0) for x in (0, 1)
                            for y in (-1, 0, 1, 2)))

    @staticmethod
    def deck_at(k: int) -> tuple:
        """The deck's local cell ``k`` blocks above its rest."""
        return (0, k - 1, 1)

    def seamed(self) -> MappingProxyType:
        """``{"south": share, "east": share}``: the share of all sites at
        which the elevator placed facing south or north, and east or west,
        lies between hash classes -- ``scenario.seamed_fraction`` of the
        size of the built circuit's ``box(volume=False)`` as each turn lays
        it."""
        (a0, u0, o0), (a1, u1, o1) = self.circuit().bounds(volume=False)
        across, up, out = a1 - a0 + 1, u1 - u0 + 1, o1 - o0 + 1
        return MappingProxyType({
            "south": seamed_fraction((across, up, out)),
            "east": seamed_fraction((out, up, across))})

    def _key(self) -> tuple:
        return (self._rise,
                (self._casing.name,
                 tuple(sorted(self._casing.properties.items()))),
                (self._deck.name,
                 tuple(sorted(self._deck.properties.items()))))

    def __eq__(self, other) -> bool:
        if not isinstance(other, PistonElevator):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PistonElevator, self._key()))

    def __repr__(self) -> str:
        return (f"<PistonElevator rise={self._rise} casing={self._casing} "
                f"deck={self._deck}>")

    # -- its circuits --------------------------------------------------------

    def _sections(self, deck, marked: bool) -> tuple:
        """``(head, unit, tail)``, each ``(parts, volume)``: the parts and
        volume that stand once, the one slice of shaft repeated ``rise``
        times -- its parts a function of the slice's ``k``, 0 the lowest --
        and what moves on with the rise: the layout of
        :class:`PistonElevator`'s docstring. ``deck`` is the deck's block,
        marked with its role where ``marked``."""
        d = self._rise
        casing = self._casing

        def line(cell):
            return Part.block(cell, casing, casing=_LINE_ROLE)

        def course(cell):
            return Part.block(cell, casing, casing=_COURSE_ROLE)

        def button(cell, on):
            return Part.button(cell, on=on, block=_BUTTON)

        S = Part.slime
        head = [
            # The engine at rest, and the deck stuck to its lowest slime.
            S((0, -1, 0)), S((0, 0, 0)),
            Part.observer((1, -1, 0), watching="down"),
            Part.piston((1, 0, 0), pushing="up", sticky=True),
            Part.piston((0, 1, 0), pushing="down", sticky=True),
            Part.observer((0, 2, 0), watching="up"),
            S((1, 1, 0)), S((1, 2, 0)),
            (Part.block(self.DECK, deck, casing=_DECK_ROLE) if marked
             else Part.block(self.DECK, deck)),
            # The lower dock and the plugs beside the resting slime.
            Part.block((0, -2, 0), _OBSIDIAN),
            *(Part.block(cell, _OBSIDIAN) for cell in self.PLUGS),
            # The low trigger and the dust it watches.
            Part.observer((1, -2, 0), watching="east"),
            line((2, -3, 0)), Part.dust((2, -2, 0)),
            line((3, -3, 0)), Part.dust((3, -2, 0)),
            line((3, -3, 1)), Part.dust((3, -2, 1)),
            # go_low: a floor button on the casing over the low dust.
            line((3, -1, 1)), button(self.GO_LOW, "down"),
            # The foot of the up wire, and call_low beside its dust.
            line((-2, -1, 0)), Part.dust((-2, 0, 0)),
            line((-2, 0, 1)), button(self.CALL_LOW, "north"),
            # The lower landing.
            *(course((x, -1, 2)) for x in (-1, 0, 1)),
        ]
        def unit_parts(k):
            # The wires' observers, one of each a slice.
            return [Part.observer((3, k - 1, 0), watching="up"),
                    Part.observer((-2, k + 1, 0), watching="down")]

        unit_volume = {(0, 3, 0): "flight", (1, 3, 0): "flight",
                       (0, 0, 1): "flight",
                       (-1, 0, 0): "clear", (0, 0, -1): "clear",
                       (2, 1, 0): "clear", (1, 1, -1): "clear",
                       (1, 1, 1): "clear"}
        tail = [
            # The upper dock, the high trigger and the relay.
            Part.block((1, d + 3, 0), _OBSIDIAN),
            Part.observer((0, d + 3, 0), watching="west"),
            Part.observer((-1, d + 3, 0), watching="west"),
            Part.dust((-2, d + 3, 0)), Part.dust((-2, d + 3, 1)),
            # go_high: a ceiling button under the casing the high dust is
            # on.
            line((-2, d + 2, 1)), button(self.go_high(), "up"),
            # The wires' tops.
            Part.observer((3, d - 1, 0), watching="up"),
            Part.observer((3, d, 0), watching="up"),
            Part.dust((3, d + 1, 0)),
            Part.observer((-2, d + 1, 0), watching="down"),
            Part.observer((-2, d + 2, 0), watching="down"),
            # call_high beside the down wire's dust.
            line((3, d + 1, 1)), button(self.call_high(), "north"),
            # The upper landing.
            *(course((x, d - 1, 2)) for x in (-1, 0, 1)),
        ]
        tail_volume = {(0, d, 1): "flight", (0, d + 1, 1): "flight",
                       (-1, d, 0): "clear", (0, d, -1): "clear"}
        for y in (d + 1, d + 2):
            for cell in ((2, y, 0), (1, y, -1), (1, y, 1)):
                tail_volume[cell] = "clear"
        return ((head, {}), (unit_parts, unit_volume), (tail, tail_volume))

    def _made(self, name: str, deck, marked: bool, tiled: bool) -> Circuit:
        """The layout of :class:`PistonElevator`'s docstring with a deck of
        ``deck``; its tiles where ``tiled``."""
        d = self._rise
        (head, _), (unit_parts, unit_volume), (tail, tail_volume) = \
            self._sections(deck, marked)
        parts = list(head)
        volume: dict = {}
        for k in range(d):
            parts += unit_parts(k)
            for (x, y, z), kind in unit_volume.items():
                volume[(x, y + k, z)] = kind
        parts += tail
        volume.update(tail_volume)
        ports = [Port(_GO_LOW, self.GO_LOW, "up", HAND, stand=self.DECK),
                 Port(_CALL_LOW, self.CALL_LOW, "south", HAND,
                      stand=(-2, -1, 3)),
                 Port(_GO_HIGH, self.go_high(), "down", HAND, walked=False),
                 Port(_CALL_HIGH, self.call_high(), "south", HAND,
                      walked=False)]
        climb = (((1, 0, 0), "extend"), ((1, 0, 0), "drop"),
                 ((0, 2, 0), "extend"), ((0, 2, 0), "retract"))
        descend = (((0, d + 1, 0), "extend"), ((0, d + 1, 0), "drop"),
                   ((1, d - 1, 0), "extend"), ((1, d - 1, 0), "retract"))
        carried = tuple(sorted(self.engine(0) + (self.DECK,)))
        flights = [Flight(_UP, _GO_LOW, climb, (0, 1, 0), d, carries=carried),
                   Flight(_DOWN, _GO_HIGH, descend, (0, -1, 0), d,
                          after=_UP)]
        tiles = None
        if tiled:
            unit = sorted({part.at for part in unit_parts(0)}
                          | set(unit_volume))
            ends = sorted({part.at for part in tail} | set(tail_volume))
            tiles = Tiles(d, (0, 1, 0), unit=tuple(unit), tail=tuple(ends))
        return Circuit(parts, name=name, ports=ports, volume=volume,
                       flights=flights, tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The elevator, unplaced, named ``"piston elevator"``: what a
        session places and what the game runs (:meth:`cases`)."""
        return self._memoized(
            "circuit", lambda: self._made(_NAME, self._deck, True, True))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"piston elevator, deck
        of glazed terracotta"``: the same parts and flights with a deck of
        white glazed terracotta, which slime does not drag, so the engine
        leaves it behind. It differs from :meth:`circuit` in the deck's
        block alone, written unmarked since no casing role takes a block a
        piston does not pull, and declares no tiles."""
        return self._memoized(
            "twin", lambda: self._made(_TWIN_NAME, _TWIN_DECK, False, False))

    # -- what the game is asked ----------------------------------------------

    def _legs(self) -> dict:
        """``{Still name: (observers between the button's dust and the
        engine, whether the engine moves)}`` for each leg of the trip."""
        d = self._rise
        # The low trigger alone; the relay and the high trigger; the down
        # wire's d + 2 observers and the low trigger; the up wire's d + 2,
        # the relay and the high trigger.
        go_low, go_high, call_high, call_low = 1, 2, d + 3, d + 4
        return {"go_up": (go_low, True), "go_down": (go_high, True),
                "idle_low": (call_low, False), "go_up_2": (go_low, True),
                "idle_high": (call_high, False),
                "called_down": (call_low, True),
                "called_up": (call_high, True),
                "called_down_2": (call_low, True)}

    def arithmetic(self) -> MappingProxyType:
        """Each leg of :meth:`scenarios`' ``trip``, ``{Still name:
        ticks}``, the ticks from its press to still: where the engine
        moves, ``2 n + 4 + 10 d`` -- 2 for each of the ``n`` observers
        between the button's dust and the engine's end observer, then the
        flyer's 2 to the first pulse, 10 a block and 2 for the last pulse
        against the stop -- or, if later, ``20 + 2 n + 2``, the button's
        line of 20 ticks, its release run back along the same observers to
        a dock the engine has left, and that last pulse's end; where it
        does not move, a call from the floor it stands at, ``20 + 2 n +
        2``. ``n`` is 1 from ``go_low``, 2 from ``go_high`` (the relay and
        the high trigger), ``d + 3`` from ``call_high`` (the down wire and
        the low trigger) and ``d + 4`` from ``call_low``. So from rise 2
        on, ``go_up`` is ``6 + 10 d``, ``go_down`` ``8 + 10 d``,
        ``called_up`` ``10 + 12 d`` and ``called_down`` ``12 + 12 d``, and
        at rise 1 they are 24, 26, 30 and 32; ``idle_low`` is ``30 + 2 d``
        and ``idle_high`` ``28 + 2 d``. The prototype's runs measured
        every one to the tick at rises 1 to 4."""
        d = self._rise
        found = {}
        for name, (n, moves) in self._legs().items():
            released = _HOLD + _PULSE * n + _PULSE
            if moves:
                flown = _PULSE * n + _FIRST + _PER_BLOCK * d + _LAST
                found[name] = max(flown, released)
            else:
                found[name] = released
        return MappingProxyType(found)

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: ``{"trip": arithmetic()}``."""
        return {"trip": dict(self.arithmetic())}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(trip,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``; a
        ``Drop`` of one :data:`~.stock.CARGO` on the deck, ``Wait(20)`` and
        a ``Lying`` of it there (``aboard``). Then ``go_low``, the engine
        and the deck up (``go_up``); ``go_high``, down (``go_down``); a
        ``call_low`` where it stands, nothing moved (``idle_low``);
        ``go_low`` again (``go_up_2``); a ``call_high`` where it stands
        (``idle_high``); ``call_low``, down (``called_down``);
        ``call_high``, up (``called_up``); ``call_low``, down
        (``called_down_2``); and ``Unchanged("rest", name="restored")``.
        Each button is pressed by its cell (``Press``) and each leg ends in
        a ``Still`` within ``80 + 14 d`` ticks, named as above, whose
        measure is :meth:`arithmetic`'s; then ``Expect``s of the engine and
        the deck whole where the leg leaves them, and of air where they
        rested. A ``Snapshot`` named for each flight is taken at once after
        the ``Still`` that ends each leg of it -- ``up`` after ``go_up``,
        ``down`` after ``go_down``, ``up_2`` after ``go_up_2``, ``down_2``
        after ``called_down``, ``up_3`` after ``called_up`` and ``down_3``
        after ``called_down_2`` -- the flight poses gate 8 replays the
        motion model between, so a call's leg is held to its flight as a
        go's is (a development run of 2026-12-10 replayed all six in every
        frame at rises 1 to 3, boxed in stone too, with no fault). The item
        is read on the deck after each leg that carries it: at the top
        over the deck at once (``rode_up``, ``rode_called_up``), at the
        bottom after ``Wait(10)`` (``rode_down``, ``rode_called_down``)."""
        return self._memoized("scenarios", lambda: (self._trip(),))

    def _trip(self) -> Scenario:
        circuit = self.circuit()
        d = self._rise
        top = circuit.flight_pose(_UP, d)
        rest_cells = self.engine(0) + (self.DECK,)
        top_cells = self.engine(d) + (self.deck_at(d),)

        def whole(pose, cells):
            return [Expect(cell, dict(pose[cell].properties),
                           block=pose[cell].name) for cell in sorted(cells)]

        up = whole(top, top_cells)
        up += [Expect(cell, block=_AIR) for cell in sorted(rest_cells)
               if cell not in top_cells]
        down = whole(circuit.blocks, rest_cells)
        on_deck_low = (0, 0, 1)
        on_deck_high = (0, d, 1)

        def lying(cell, name):
            return Lying(cell, cell, CARGO, 1, name=name)

        timeout = 80 + 14 * d
        go_high, call_high = self.go_high(), self.call_high()
        steps = [Snapshot("rest"), Wake(), Unchanged("rest"),
                 Drop(on_deck_low, CARGO), Wait(20),
                 lying(on_deck_low, "aboard")]
        steps += [Press(self.GO_LOW), Still(timeout=timeout, name="go_up"),
                  Snapshot(_UP)] + up
        steps += [lying(on_deck_high, "rode_up")]
        steps += [Press(go_high), Still(timeout=timeout, name="go_down"),
                  Snapshot(_DOWN)] + down
        steps += [Wait(10), lying(on_deck_low, "rode_down")]
        steps += [Press(self.CALL_LOW),
                  Still(timeout=timeout, name="idle_low")] + down
        steps += [Press(self.GO_LOW),
                  Still(timeout=timeout, name="go_up_2"),
                  Snapshot(f"{_UP}_2")] + up
        steps += [Press(call_high),
                  Still(timeout=timeout, name="idle_high")] + up
        steps += [Press(self.CALL_LOW),
                  Still(timeout=timeout, name="called_down"),
                  Snapshot(f"{_DOWN}_2")] + down
        steps += [Wait(10), lying(on_deck_low, "rode_called_down")]
        steps += [Press(call_high),
                  Still(timeout=timeout, name="called_up"),
                  Snapshot(f"{_UP}_3")] + up
        steps += [lying(on_deck_high, "rode_called_up")]
        steps += [Press(self.CALL_LOW),
                  Still(timeout=timeout, name="called_down_2"),
                  Snapshot(f"{_DOWN}_3")] + down
        steps.append(Unchanged("rest", name="restored"))
        return Scenario("trip", tuple(steps))

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``piston_elevator_<rise>``, which must pass in every frame; and, at
        rise 3 only, ``piston_elevator_3_twin``, its twin, asked the same
        ``trip``, which must fail."""
        case = f"piston_elevator_{self._rise}"
        scenarios = self.scenarios()
        found = ((case, self.circuit(), scenarios, "pass"),)
        if self._rise == 3:
            found += ((f"{case}_twin", self.twin(), scenarios, "fail"),)
        return found

    def describe(self, frame=None) -> str:
        """What starts it and what stops it, what is left to a hand and
        what it is honest about, in words: the lines a session's ``use()``
        and the catalog's entry say. ``frame`` is the
        :class:`~heaton_voxel.craft.geometry.Frame` it is placed by: given,
        the words name the compass side a rider steps off by, the open
        shaft's and go_high's; None, they name none, since that depends on
        the frame. The cell beside the deck at the upper floor on the floor
        button's side is called open shaft only where the rule keeps it
        clear, from a rise of 2; at rise 1 it is in no volume, the air over
        the lower floor a rider boards from, and the words name the step
        down into it instead, wherever they name that side."""
        d = self._rise
        blocks = "1 block" if d == 1 else f"{d} blocks"
        # The side of the deck away from go_high: shaft only where the
        # rule keeps the cell beside the deck clear (from a rise of 2).
        edge = "the open shaft" if d > 1 else "the 1-block drop"
        lines = [
            f"A piston elevator: a deck of {self._deck.name} carried "
            f"{blocks} between two floors by an upright slime engine. Stand "
            f"on the deck and press the floor button (go_low) to ride up; at "
            f"the upper floor the ceiling button two blocks from the deck, "
            f"on the side of the lower wall button (call_low) and away from "
            f"{edge} (go_high), sends it down. The wall button at "
            f"each floor (call_low, call_high) calls it to that floor.",
            "Each press is one leg, 10 game ticks a block, and the engine "
            "stops against the obsidian dock it reaches. A call from the "
            "floor it already stands at does nothing.",
            (f"At the upper floor the cell beside the deck on the side of "
             f"the floor button (go_low) and the upper wall button "
             f"(call_high) -- east, before it is turned -- is open shaft "
             f"down to the lower floor: it is beside the slime's path, so "
             f"nothing may stand in it, and a step that way is a fall of "
             f"{blocks}." if d > 1 else
             "At the upper floor a step off the deck on the side of the "
             "floor button (go_low) and the upper wall button (call_high) "
             "-- east, before it is turned -- is a 1-block drop onto the "
             "lower floor: the cell beside the deck there is the air over "
             "the lower floor that a rider boards from, and only the cells "
             "over it, beside the slime's path, are kept clear."),
            "The upper landing floats until a story is built to it, and "
            "everything above the lower floor stands free: build the upper "
            "story up to them, clear of the cells the shaft keeps.",
        ]
        if d < 3:
            lines.append(
                f"At a rise of {blocks} the upper landing stands over the "
                f"lower one, "
                + ("a block's step in the way" if d == 1
                   else "at head height")
                + ", so the lower landing cannot be stood on: board the "
                "deck from beside it, and keep the floor open beside the "
                "deck on at least one side at the lower floor, or the deck "
                "cannot be reached there. From a rise of 3 blocks the "
                "lower landing is walked onto.")
        lines += [
            f"A press while it moves: {self.PRESS_WHILE_MOVING}.",
            "Keep the shaft empty: a block left beside the slime's path is "
            "dragged with the engine or stops it, and the writer refuses "
            "one. The two obsidian plugs in the lower floor beside the "
            "resting slime stay obsidian: slime drags any block it can "
            "move.",
            "A rider is not judged: the game's runs carried an item on the "
            "deck, and a player's ride is not run. A chunk border in the "
            "shaft is not judged either.",
        ]
        if frame is not None:
            turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
            dx, _, dz = turned.cell(0, 0, 1)
            off = heading_of(dx, dz)
            ex, _, ez = turned.cell(1, 0, 0)
            shaft = heading_of(ex, ez)
            wx, _, wz = turned.cell(-1, 0, 0)
            ceiling = heading_of(wx, wz)
            lines.append(f"Placed by this frame a rider steps off the deck "
                         f"{off} onto the landing, {edge} at the "
                         f"upper floor is {shaft} of the deck, and go_high "
                         f"is {ceiling} of it.")
        return "\n".join(lines)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The elevator stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The elevator placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``, the lowest slime:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _kept_casing(casing) -> BlockState:
    """``casing`` as the elevator keeps it: refused as a Mix or a Material,
    then held to the roles ``line`` and ``course`` (:func:`.casing.keep`),
    then to the elevator's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE_ROLE, rule=_RULE,
                stands="its buttons and its dust stand on",
                probe=(3, -1, 1))
    keep(casing, _COURSE_ROLE, rule=_RULE, stands="a rider steps off onto",
         probe=(0, -1, 2))
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _kept_deck(deck) -> BlockState:
    """``deck`` as the elevator keeps it: refused as a Mix or a Material,
    then as slime or honey by name, then held to the role ``leaf``
    (:func:`.casing.keep`), then to the elevator's own row, that its top
    is full to stand on."""
    _one_block(deck, "deck", _RULE)
    if deck is not FROM_PALETTE and deck is not None:
        try:
            name = _written(deck).name
        except IllegalBlock:
            # A block the game lacks: keep's refusal names it.
            name = None
        why = _DECK_STICKY.get(name)
        if why is not None:
            raise NBTError(f"{_RULE} refuses deck={name}: {why}")
    kept = keep(deck, _DECK_ROLE, rule=_RULE, stands="its engine carries",
                probe=PistonElevator.DECK, argument="deck")
    written = _written(deck)
    if not facts(written.name, written.properties).holds("up"):
        raise NBTError(f"{_RULE} refuses deck={written}: {_NO_FULL_TOP}")
    return kept


def _rebuilt(rise, casing, deck) -> PistonElevator:
    """An elevator rebuilt through its constructor, which is how one
    unpickles."""
    return PistonElevator(rise, casing=casing, deck=deck)
