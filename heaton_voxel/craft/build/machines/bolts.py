"""Bolts: the machines that send a cart down a track fast.

Each rule here is a value, as every machine rule is: named by what it is
made of, it gives the :class:`~.circuit.Circuit` it lays, the twin built
to fail beside it, and the scenario the game's test server is asked, so
the probe (``tools/probe_machines.py --rule PistonBolt``) and the writer
(``Builder.machine``) read one description. One rule stands here,
:class:`PistonBolt`, which answers the catalog's request "piston bolts"
rail-less: a chest minecart handed down a diagonal staircase of plain
pistons, each pushing it one block with its own arm, one pusher a game
tick, from one lever.

**Where the design came from.** The staircase, its wiring and its timing
are this library's own (the later track's group 7 design, section 4.3,
and its development rounds of 2026-12-10, ``later/group7/bolt/``). The
facts it rests on, each read off the 26.4 bytecode (javap, 2026-12-10):

* a cart's own speed is clamped to 0.4 block a tick
  (``OldMinecartBehavior``'s ``ABSOLUTE_MAX_SPEED``) and halved on the
  ground (``AbstractMinecart.comeOffTrack``), while a moving block carries
  every entity it meets by its own progress, half a block a tick
  (``PistonMovingBlockEntity.tick`` adds 0.5 and calls
  ``moveCollidedEntities``), and only slime sets the entity's speed
  (``setDeltaMovement``): so a bolt's speed is displacement, a block an
  arm, and how close together the arms come;
* a piston fed by dust from a lever thrown in a test's step runs its block
  event the next tick, while a repeater fed the same way gives its signal
  on an even tick (``DiodeBlock.checkTickOnNeighbor`` schedules its
  delay, 2 ticks a step), and an observer fires 2 ticks after what it
  watches changes (``ObserverBlock.startSignal`` and ``tick`` schedule 2):
  so the first east pusher, fed by the lever's own dust, goes out a tick
  after the pull, and an observer watching it starts a second chain on the
  odd ticks while the repeaters from the lever keep the even ones;
* a cart pushed one way and then, a tick later, the other way by an arm
  entering the cell it is arriving in goes on with no pause -- the first
  round of 2026-12-10, a pair fired 1 tick apart against 2, delivered a
  tick sooner in every copy of all eight frames.

So the pushers go out at 1, 2, 3, ... ticks after the pull, alternately
east and south (before it is turned), and the hopper under the last cell
takes the cart's item ``length + 1`` ticks after the pull: 9 at 8 blocks
and 17 at 16, against the 10 and 20 a powered-rail diagonal's 0.8 block a
tick gives -- the design's bar of 1.25 ticks a block, which the fourth
development round met in every copy of all eight frames at lengths 8 and
16. Dust laid on top of the second east pusher, the third round's feed,
dropped the moment the pulse put that pusher out, since an extended
piston's base is sturdy on its back face alone, the side opposite the one
it pushes out of, so a pusher that pushes sideways has no sturdy top
(``block_facts``), where a retracted one is sturdy on all six: the pusher
lost its power in the same tick and came back, never read extended, and
the hopper never took the item. A block of casing at its back, the fourth round's, fed it in
time but stood beside the first east pusher, so with the lever pushed
back the observer's pulse put that pusher out again, and the two made a
clock (a development run of the rule, 2026-12-10: not still within the 48
ticks its ``Still`` waited). That pusher is fed from above instead: a
second observer over the cart's start cell sees the first arm enter it,
and its pulse reaches the second pusher through a block and a dust over it,
none of them beside the first pusher or over a cell beside it.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts
from ...contents import Stack
from ...geometry import Frame, heading_of
from .casing import keep
from .circuit import HAND, Circuit, Net, Port, Stroke, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Expect,
    Holds,
    Scenario,
    Snapshot,
    Still,
    Unchanged,
    Use,
    Wake,
)
from .stock import CARGO

__all__ = ["PistonBolt"]

#: The rule's name, as its refusals say it.
_RULE = "PistonBolt"

#: The circuits' names.
_NAME = "piston bolt"
_TWIN_NAME = "piston bolt, second east pusher turned away"

#: The casing role of every casing cell (``casing.ROLES``): the floor the
#: dust, the repeaters, the lever and the cart stand on, and the two blocks
#: that carry the observer's chain.
_ROLE = "line"

#: The rule's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and the first observer's pulse "
                    "must pass through the block behind it, and the second "
                    "observer's through the blocks over it and over the "
                    "second east pusher")

#: The head's cells, local ``(across, up, out)`` designed facing south --
#: across +x, out +z.
_LEVER = (-4, 0, -3)
_STAND = (-5, -1, -3)
_DOORSTEP = (-6, -1, -3)
_OBSERVER = (-2, 0, 0)
_CHAIN = (-3, 0, 0)
_LOOKOUT = (0, 1, 0)
_LOOKOUT_TOP = (0, 2, 0)
_LOOKOUT_DUST = (0, 2, 1)
_OVER = (0, 1, 1)
_CART = (0, 0, 0)

#: The step from one tile to the next: two blocks of track each way, four
#: pushers.
_STEP = (2, 0, 2)

#: The pushers' kinds of feed, by ``(across, out)``: ``dust``, a
#: ``(repeater toward, delay)`` or a ``casing`` block.
_HEAD_DUST = ((-3, -3), (-2, -3), (-1, -3), (0, -3), (-1, -2), (-1, -1),
              (-3, 1), (-3, 2), (-3, 3), (-2, 3))

#: One tile, moved ``(2 j, 2 j)`` for tile ``j``: its south wire's cells,
#: then its east wire's (each ``(cell, kind)``), its two south pushers, its
#: two east pushers and the four cells their arms enter.
_TILE_SOUTH_WIRE = (((1, -3), "dust"), ((2, -3), "dust"),
                    ((1, -2), ("south", 1)), ((2, -2), ("south", 1)),
                    ((2, -1), ("south", 1)), ((3, -3), ("east", 2)),
                    ((4, -3), "dust"), ((4, -2), "dust"))
_TILE_EAST_WIRE = (((-1, 2), "dust"), ((-1, 3), "dust"),
                   ((0, 2), ("east", 1)), ((0, 3), ("east", 1)),
                   ((1, 3), ("east", 1)), ((-1, 4), ("south", 2)),
                   ((-1, 5), "dust"), ((0, 5), "dust"))
_TILE_SOUTH = ((1, -1), (2, 0))
_TILE_EAST = ((1, 2), (2, 3))
_TILE_SWEEP = ((1, 0), (2, 1), (2, 2), (3, 3))

#: The tail, moved ``(2 c, 2 c)`` after ``c`` tiles: the last two south
#: pushers and their wire, their arms' cells, the last cell of track and
#: the hopper under it.
_TAIL_WIRE = _TILE_SOUTH_WIRE[:5]
_TAIL_SOUTH = _TILE_SOUTH
_TAIL_SWEEP = ((1, 0), (2, 1))
_TAIL_LAST = (2, 2)

#: The ticks the arithmetic is made of, read off the game's own runs: the
#: first pusher goes out a tick after the pull.
_FIRST = 1

#: The ticks past the length a ``Still`` waits for the east wire's last
#: pulses to run out.
_SETTLE = 40


def _cell(at, j: int, y: int = 0) -> tuple:
    return (at[0] + 2 * j, y, at[1] + 2 * j)


class PistonBolt:
    """A chest minecart holding one :data:`~.stock.CARGO` sent ``length``
    blocks down a diagonal staircase of plain pistons on a floor of
    casing, one block east and one block south in turn -- before it is
    turned -- a game tick a block, by one floor lever; a hopper under the
    last cell takes what the cart holds. The catalog's "piston bolts",
    rail-less.

    ``length`` is how many blocks the cart is pushed, one pusher each: 8
    or more, a multiple of 4 (:attr:`LENGTHS` are the game's samples).
    ``casing`` names the block every casing cell is: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. Every casing cell
    plays the role ``line`` (:mod:`.casing`).

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the cart's level and ``up=-1`` the
    floor course, casing under every cell at ``up=0`` but the last, where
    the hopper stands. With ``n = length / 2`` the cart starts at
    ``(0, 0, 0)`` and stops at ``(n, 0, n)``:

    * east pusher ``x k`` at ``(k - 1, 0, k)``, pushing east, its arm into
      ``(k, 0, k)``; south pusher ``z k`` at ``(k + 1, 0, k - 1)``,
      pushing south, its arm into ``(k + 1, 0, k)``, for ``k`` from 0 to
      ``n - 1``;
    * the lever at :attr:`LEVER`, on the floor; its dust runs east to the
      south pushers' wire and down to ``x 0``'s north side;
    * the observer at :attr:`OBSERVER` behind ``x 0``, watching it; the
      casing block :attr:`CHAIN` behind the observer; dust from it round to
      the east pushers' wire;
    * the observer at :attr:`LOOKOUT`, over the cart's start cell,
      watching it; a casing block over it; a dust beside that, on the
      casing block :attr:`OVER` over ``x 1``;
    * the south wire: round 2's staircase of dust and repeaters of delay 1,
      a repeater of delay 2 between tiles, feeding ``z k`` at ``2 k + 2``;
      the east wire the same, from :attr:`CHAIN`'s dust, feeding ``x k`` at
      ``2 k + 1`` from ``k = 2``; its last tile's link to the tile after
      runs out to nothing.

    **The tiles.** A head (the lever, the observer and its two blocks,
    ``x 0``, ``x 1`` and the cart), :attr:`tiles` copies of one tile moved
    ``(2, 0, 2)`` each -- two south pushers, two east pushers, their wire
    and their four arm cells -- and a tail (the last two south pushers, the
    last cell and the hopper): ``Tiles(length / 4 - 1, (2, 0, 2), ...)``,
    lengths 8, 12 and 16 its counts 1, 2 and 3.

    One port, ``go``, the lever pulled by hand from the west (face
    ``west``), the player standing on :attr:`STAND`. One net, ``go``, the
    lever to every pusher. The signal model's settle follows the lever to
    ``x 0`` and every south pusher and not to the other east pushers, whose
    observers' pulses are play; the writer's net check judges no pusher at
    all, since every pusher may travel as the circuit settles, so every
    sink is named not judged without the game's verdict. So the rule is
    written only where the game ran its layout, at ``run`` (or ``tiled``),
    and ``proof="static"`` refuses it. Each south pusher
    declares a stroke that moves nothing, ``z0`` to ``z<n - 1>``, which
    the game shows out at the pose ``out`` and back at ``home``. No east
    pusher declares one: ``x 0``'s arm enters the cart's own cell, which a
    circuit cannot keep as volume, and every other east pusher goes out and
    comes back on the observer's pulse between two poses, so no pose could
    show it out; check 13 names each as not judged. Every arm's cell but
    ``x 0``'s is kept clear as ``sweep``.

    **How it moves** (the game's runs of 2026-12-10). ``x 0`` goes out 1
    tick after the pull, ``z k`` at ``2 k + 2`` and ``x k`` at ``2 k + 1``
    from ``k = 1``; each arm carries the cart a block in 2 ticks, and the
    next arm enters the cell it is arriving in a tick behind. The hopper
    takes the item ``length + 1`` ticks after the pull. The lever left on
    holds ``x 0`` and every south pusher out; the east pushers the
    observer fires come back 2 ticks after they go out. Pushing the lever
    back draws ``x 0`` and the south pushers in, and the two observers,
    seeing ``x 0`` and its arm come back, fire the east pushers out and back
    once more.

    **The twin** (:meth:`twin`) is the same parts with ``x 1`` turned west,
    away from the track, at length 8: the cart is left at ``(1, 0, 1)``,
    and the hopper never takes the item. It declares no tiles.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``length`` that is no
    whole number (a ``TypeError``), or under 8 or no multiple of 4 (an
    ``NBTError``); for ``casing``, ``FROM_PALETTE``, ``None``, a
    :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material` or anything that is no
    block (a ``TypeError``); text that does not parse; a block, property
    or value the game does not have; and, as an ``NBTError`` naming why, a
    casing that cannot play the role ``line``, is no plain block, or
    carries no signal.

    Immutable and hashable: equal to another when its length and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The lengths the game is asked of: the tiling's counts 1, 2 and 3.
    LENGTHS = (8, 12, 16)
    #: The length the twin is built at.
    TWIN_LENGTH = 8
    #: The lever, the port ``go``.
    LEVER = _LEVER
    #: The floor block a player stands on to pull it.
    STAND = _STAND
    #: The floor block one beyond the stand: a doorstep for the walk.
    DOORSTEP = _DOORSTEP
    #: The observer watching ``x 0``.
    OBSERVER = _OBSERVER
    #: The casing block behind the observer.
    CHAIN = _CHAIN
    #: The observer over the cart's start cell, watching it.
    LOOKOUT = _LOOKOUT
    #: The casing block over ``x 1``.
    OVER = _OVER
    #: The cart's cell at rest.
    CART = _CART
    #: The step from one tile to the next.
    STEP = _STEP

    __slots__ = ("_length", "_casing", "_memo")

    def __init__(self, length, *, casing):
        set_ = object.__setattr__
        set_(self, "_length", _kept_length(length))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a PistonBolt is immutable")

    def __delattr__(self, name):
        raise AttributeError("a PistonBolt is immutable")

    def __copy__(self) -> "PistonBolt":
        return self

    def __deepcopy__(self, memo) -> "PistonBolt":
        return self

    def __reduce__(self):
        return _rebuilt, (self._length, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def length(self) -> int:
        """How many blocks the cart is pushed."""
        return self._length

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def steps(self) -> int:
        """``length / 2``: the pushers each way, and the cart's last cell
        ``(steps, 0, steps)``."""
        return self._length // 2

    @property
    def tiles(self) -> int:
        """How many tiles it is made of: ``length / 4 - 1``."""
        return self._length // 4 - 1

    @property
    def hopper(self) -> tuple:
        """The hopper under the last cell."""
        n = self.steps
        return (n, -1, n)

    @staticmethod
    def east(k: int) -> tuple:
        """East pusher ``x k``'s cell."""
        return (k - 1, 0, k)

    @staticmethod
    def south(k: int) -> tuple:
        """South pusher ``z k``'s cell."""
        return (k + 1, 0, k - 1)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._length, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, PistonBolt):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((PistonBolt, self._key()))

    def __repr__(self) -> str:
        return f"<PistonBolt length={self._length} casing={self._casing}>"

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`PistonBolt`'s docstring, ``x 1`` turned away
        where ``twin``, with its tiles where it is not."""
        casing = self._casing
        count = self.tiles

        def floor(cells):
            return [Part.block((x, -1, z), casing, casing=_ROLE)
                    for x, _, z in cells]

        def wire(spec, j):
            found = []
            for at, kind in spec:
                cell = _cell(at, j)
                if kind == "dust":
                    found.append(Part.dust(cell))
                else:
                    toward, delay = kind
                    found.append(Part.repeater(cell, toward=toward,
                                               delay=delay))
            return found

        # The head.
        head = [Part.lever(_LEVER, on="down"),
                Part.observer(_OBSERVER, watching="east"),
                Part.block(_CHAIN, casing, casing=_ROLE),
                Part.observer(_LOOKOUT, watching="down"),
                Part.block(_LOOKOUT_TOP, casing, casing=_ROLE),
                Part.dust(_LOOKOUT_DUST),
                Part.block(_OVER, casing, casing=_ROLE),
                Part.piston(self.east(0), pushing="east"),
                Part.piston(self.east(1),
                            pushing="west" if twin else "east")]
        head += [Part.dust((x, 0, z)) for x, z in _HEAD_DUST]
        head_sweep = [(1, 0, 1)] + ([(-1, 0, 1)] if twin else [])
        head_floor = [part.at for part in head if part.at[1] == 0]
        head_floor += [_CART, (1, 0, 1)]
        head += floor(head_floor)
        head.append(Part.block(_STAND, casing, casing=_ROLE))

        def tile(j):
            parts = wire(_TILE_SOUTH_WIRE, j) + wire(_TILE_EAST_WIRE, j)
            parts += [Part.piston(_cell(at, j), pushing="south")
                      for at in _TILE_SOUTH]
            parts += [Part.piston(_cell(at, j), pushing="east")
                      for at in _TILE_EAST]
            sweep = [_cell(at, j) for at in _TILE_SWEEP]
            parts += floor([part.at for part in parts] + sweep)
            return parts, sweep

        tiles, tile_sweep, unit = [], [], ()
        for j in range(count):
            parts, sweep = tile(j)
            tiles += parts
            tile_sweep += sweep
            if j == 0:
                unit = tuple(sorted({part.at for part in parts}
                                    | set(sweep)))

        # The tail.
        tail = wire(_TAIL_WIRE, count)
        tail += [Part.piston(_cell(at, count), pushing="south")
                 for at in _TAIL_SOUTH]
        tail_sweep = [_cell(at, count) for at in _TAIL_SWEEP]
        last = _cell(_TAIL_LAST, count)
        tail += floor([part.at for part in tail] + tail_sweep)
        hopper = (last[0], -1, last[2])
        tail.append(Part.hopper(hopper, into="down"))
        ends = tuple(sorted({part.at for part in tail}
                            | set(tail_sweep) | {last}))

        parts = ([Part.cart(_CART, kind="chest", items=[_cargo()])]
                 + head + tiles + tail)
        volume = {cell: "sweep"
                  for cell in head_sweep + tile_sweep + tail_sweep}
        volume[last] = "clear"
        pushers = sorted([self.east(k) for k in range(self.steps)]
                         + [self.south(k) for k in range(self.steps)])
        strokes = [Stroke(f"z{k}", self.south(k))
                   for k in range(self.steps)]
        return Circuit(
            parts, name=name,
            ports=[Port("go", _LEVER, "west", HAND, stand=_STAND)],
            nets=[Net("go", (_LEVER,), tuple(pushers))],
            volume=volume, strokes=strokes,
            tiles=None if twin else Tiles(count, _STEP, unit, tail=ends))

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The bolt, unplaced, named ``"piston bolt"``: what a session
        places and what the game runs (:meth:`cases`). It declares its
        tiles."""
        return self._memoized("circuit", lambda: self._made(_NAME, False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"piston bolt, second
        east pusher turned away"``: the same parts with ``x 1`` pushing west,
        away from the track, and ``(-1, 0, 1)``, the cell its arm enters,
        kept clear as ``sweep``. Its blocks differ from :meth:`circuit`'s in
        that piston's facing alone, and it declares no tiles. Only the twin at
        :attr:`TWIN_LENGTH` is run (:meth:`cases`)."""
        return self._memoized("twin", lambda: self._made(_TWIN_NAME, True))

    # -- what the game is asked ----------------------------------------------

    def arithmetic(self) -> MappingProxyType:
        """What :meth:`scenarios`' ``bolt`` measures, ``{name: ticks}``
        from the pull: ``x0`` at 1, ``z k`` at ``2 k + 2`` and ``x k`` at
        ``2 k + 1``, and ``arrived``, the hopper holding the item, at
        ``length + 1``."""
        found = {}
        for k in range(self.steps):
            found[f"x{k}"] = _FIRST + 2 * k
            found[f"z{k}"] = _FIRST + 2 * k + 1
        found["arrived"] = self._length + _FIRST
        return MappingProxyType(found)

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: ``{"bolt": arithmetic()}``."""
        return {"bolt": dict(self.arithmetic())}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(bolt,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame:

        ``Snapshot("rest")``, a ``Wake()`` and ``Unchanged("rest")``; the
        hopper holding none of the item; the lever used; then, in the
        order they go out, each pusher extended by its tick of
        :meth:`arithmetic` (``x0``, ``z0``, ``x1``, ...), and the hopper
        holding the one item by ``length + 1`` (``arrived``) -- each an
        ``Expect`` or a ``Holds`` whose ``within`` is that tick, so a pusher
        or the cart a tick late fails. Then a ``Still`` and the pose
        ``out``, the south pushers and ``x 0`` out; the lever used again, a
        ``Still`` and the pose ``home``, every pusher in; and
        ``Unchanged("rest", name="restored")``, every block as it stood at
        rest. No step reads the cart itself."""
        ticks = self.arithmetic()
        hopper = self.hopper
        steps = [Snapshot("rest"), Wake(), Unchanged("rest"),
                 Holds(hopper, CARGO, 0), Use(_LEVER)]
        for k in range(self.steps):
            steps.append(Expect(self.east(k), {"extended": "true"},
                                within=ticks[f"x{k}"], name=f"x{k}"))
            steps.append(Expect(self.south(k), {"extended": "true"},
                                within=ticks[f"z{k}"], name=f"z{k}"))
        steps += [Holds(hopper, CARGO, 1, within=ticks["arrived"],
                        name="arrived"),
                  Still(timeout=self._length + _SETTLE), Snapshot("out"),
                  Use(_LEVER), Still(timeout=self._length + _SETTLE),
                  Snapshot("home"), Unchanged("rest", name="restored")]
        return (Scenario("bolt", tuple(steps)),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``piston_bolt_<length>``, which must pass in every frame; and, at
        :attr:`TWIN_LENGTH` only, ``piston_bolt_<length>_twin``, its twin,
        asked the same ``bolt``, which must fail."""
        case = f"piston_bolt_{self._length}"
        scenarios = self.scenarios()
        found = ((case, self.circuit(), scenarios, "pass"),)
        if self._length == self.TWIN_LENGTH:
            found += ((f"{case}_twin", self.twin(), scenarios, "fail"),)
        return found

    def describe(self, frame=None) -> str:
        """What starts it and what stops it, what is left to a hand and
        what it is honest about, in words: the lines a session's ``use()``
        and the catalog's entry say. ``frame`` is the
        :class:`~heaton_voxel.craft.geometry.Frame` it is placed by: given,
        the words name the compass sides the cart is pushed toward; None,
        they name none."""
        length, ticks = self._length, self._length + _FIRST
        lines = [
            f"A piston bolt: a chest minecart holding one {CARGO} pushed "
            f"{length} blocks down a diagonal staircase of plain pistons on "
            f"a floor of {self._casing.name}, a block east and a block "
            f"south in turn (before it is turned), one pusher a game tick. "
            f"Pull the lever (go): the first pusher goes out 1 tick after "
            f"the pull, and the hopper under the last cell takes the item "
            f"{ticks} ticks after it.",
            "It goes one way, once. The lever left on holds the first "
            "pusher and every south pusher out; pushing it back draws them "
            "in, fires the east pushers out and back once more, and leaves "
            "the cart where it stopped, and the hopper keeps what it took. "
            "A minecart is set down only on a rail, and the start cell has "
            "none, so to send it again, push the lever back, break the "
            "spent cart and lay the machine again over itself, its floor "
            "named as before: that writes a fresh cart holding the item on "
            "the start cell and leaves the rest as it stands.",
            "Keep the track empty: an arm that meets a block there pushes "
            "the block, and a cart that meets one stops.",
            "Every east pusher after the first is fired by an observer's "
            "pulse, through the repeaters behind it, which the static "
            "signal model does not follow, and the writer's net check "
            "judges no pusher, since each may travel as the circuit "
            "settles: every pusher is not judged without the game's "
            "verdict, and proof='static' does not write it. Only the "
            "south pushers declare strokes: the first east pusher's arm "
            "enters the cart's own cell, and the others go out and back "
            "on a pulse, so the motion check names every east pusher.",
            "A rider is not judged: the game's runs pushed a chest minecart "
            "holding an item, and a player's ride is not run.",
        ]
        if frame is not None:
            turned = Frame((0, 0, 0), frame.facing, mirrored=frame.mirrored)
            ex, _, ez = turned.cell(1, 0, 0)
            sx, _, sz = turned.cell(0, 0, 1)
            lines.append(f"Placed by this frame the cart is pushed "
                         f"{heading_of(ex, ez)} and {heading_of(sx, sz)} in "
                         f"turn.")
        return "\n".join(lines)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The bolt stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the cart at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The bolt placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the cart: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _cargo() -> Stack:
    """The one stack the cart holds."""
    return Stack(CARGO, 1)


def _kept_length(length) -> int:
    """``length`` as the bolt takes it, or the refusal."""
    if isinstance(length, bool) or not isinstance(length, int):
        raise TypeError(f"{_RULE}'s length is how many blocks the cart is "
                        f"pushed, a whole number, not {length!r}")
    if length < 8 or length % 4:
        raise NBTError(f"{_RULE}'s length is 8 or more and a multiple of 4 "
                       f"-- a head and a tail of four pushers between them, "
                       f"and tiles of four -- not {length}")
    return length


def _kept_casing(casing) -> BlockState:
    """``casing`` as the bolt keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    bolt's own row, that it conducts."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its dust, its repeaters, its lever and its cart "
                       "stand on",
                probe=(0, -1, 0))
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    return kept


def _rebuilt(length, casing) -> PistonBolt:
    """A bolt rebuilt through its constructor, which is how one
    unpickles."""
    return PistonBolt(length, casing=casing)
