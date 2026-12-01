"""Locks: the machines that answer whether two settings agree -- family
``locks``.

Each rule here is a value, as every machine rule is: named by the
materials it asks for, it gives the :class:`~.circuit.Circuit` it lays,
the twin built to fail beside it, and the scenarios the game's test server
is asked, so the probe (``tools/probe_machines.py --family locks``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`CombinationLock`, which answers the catalog's "combination locks"
and, its key being an item frame, "item-frame keys": one tumbler, a dial
frame and a key frame, and a lamp lit where the two stand at the same turn.

**Where the design came from.**

* ``CombinationLock``: two item frames each read by a comparator through a
  block -- the game's own ``ItemFrame.getAnalogOutput``, ``rotation % 8 +
  1`` holding an item, and ``ComparatorBlock.getInputSignal``, which looks
  through one conductor for a frame hung on its far side (javap 26.3),
  phase 2's frame rigs' reading -- and two comparators in subtract mode
  facing one block from either side, each fed the other frame's signal at
  its side (``ComparatorBlock.calculateOutputSignal``: ``max(rear - side,
  0)``), so the block is powered unless the two signals are equal and a
  torch on it lights a lamp only then. Comparing two analog signals with
  two cross-fed subtracting comparators is a standard mechanism; ours is
  that mechanism re-expressed without dust, each signal relayed halfway
  round the block by comparators, which pass their rear signal on
  unchanged, and two plain blocks at the corners. The development run of
  2026-11-30 (the core set's second design, its scratch ``small.py``
  through the probe's own planner and judge, writing nothing) held eleven
  (dial, key) pairs in all eight frames, every declared comparator output
  the game's, and failed the twin in all eight.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from ...contents import Stack
from . import stock
from .casing import keep
from .circuit import Circuit, HAND, Port
from .parts import Part
from .pistons import _one_block, _written
from .scenario import Expect, Scenario, Snapshot, Unchanged, Wait, Wake

__all__ = ["CombinationLock"]

#: The rule's name, as its refusals say it.
_RULE = "CombinationLock"

#: The casing role of every casing cell (``casing.ROLES``): what a
#: comparator and a torch stand on.
_ROLE = "line"

#: The lock's own row for its casing, beyond the role ``line``.
_NOT_A_CONDUCTOR = ("it carries no signal, and each comparator reading a "
                    "frame reads through it, each comparator powers the "
                    "block in front of it, and the torch reads the block it "
                    "stands on")
#: The lock's own row for its casing: no block a comparator reads an
#: analog signal of, which it reads ahead of the power into the block and
#: of a frame behind it.
_READ_AS_ITSELF = ("a comparator reads an analog signal of it, which "
                   "ComparatorBlock.getInputSignal takes ahead of the power "
                   "into the block and of a frame hung behind it, so a "
                   "reader or a relay behind it would read the block and "
                   "not the signal")

#: The casing cells at eye level, ``up=1``: the block the torch stands on,
#: the two blocks the frames hang on, the two blocks the readers power, and
#: the four corners each relayed signal turns at.
_BLOCKS = ((0, 1, 0), (0, 1, -4), (0, 1, -2), (0, 1, 4), (0, 1, 2),
           (-2, 1, -2), (-2, 1, 1), (2, 1, 2), (2, 1, -1))

#: The twelve comparators, each ``(cell, toward, mode, signal)``: the side
#: its signal leaves by, its mode, and which of the rule's four values it
#: rests at -- ``a`` (the dial's), ``b`` (the key's), ``a-b`` or ``b-a``.
_COMPARATORS = (
    ((0, 1, -3), "south", "compare", "a"),      # the dial's reader
    ((0, 1, 3), "north", "compare", "b"),       # the key's reader
    ((0, 1, -1), "south", "subtract", "a-b"),   # dial over key, into X
    ((0, 1, 1), "north", "subtract", "b-a"),    # key over dial, into X
    ((-1, 1, -2), "west", "compare", "a"),      # a round the west
    ((-2, 1, -1), "south", "compare", "a"),
    ((-2, 1, 0), "south", "compare", "a"),
    ((-1, 1, 1), "east", "compare", "a"),       # a into the south side
    ((1, 1, 2), "east", "compare", "b"),        # b round the east
    ((2, 1, 1), "north", "compare", "b"),
    ((2, 1, 0), "north", "compare", "b"),
    ((1, 1, -1), "west", "compare", "b"),       # b into the north side
)

#: The pairs a lock's :meth:`CombinationLock.cases` gives, ``(dial,
#: key)``: equal at 0, 3 and 7, then every adjacent pair both ways.
_PAIRS = (((0, 0), (3, 3), (7, 7))
          + tuple(pair for low in range(7)
                  for pair in ((low, low + 1), (low + 1, low))))


class CombinationLock:
    """One tumbler: a dial frame on the front and a key frame on the back,
    and a lamp lit where both stand at the same turn -- the catalog's
    "combination locks", and its "item-frame keys", the key being a frame.

    ``dial`` and ``key`` are the eighth turns each frame is written at, 0
    to 7 (:attr:`TURNS`), the frame's own ``ItemRotation``; each frame
    holds one :data:`~.stock.FRAMED`. ``casing`` names the block of the
    twenty-one casing cells: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    always named, since a machine has no material default, and kept as its
    canonical state less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused: a lock in
    another casing than the one the game ran is ``static``, and one picked
    cell by cell would be another layout at every site.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the floor
    course. Level ``up=1`` is eye level; every comparator stands on a block
    of casing at ``up=0``, role ``line``, under its own cell. ``a`` is
    ``dial + 1`` and ``b`` is ``key + 1``, what a comparator reads of each
    frame:

    =============================================  ======================
    cells (``up=1`` unless named)                  part
    =============================================  ======================
    ``(0, 1, 0)`` (:attr:`X`); ``(0, 2, 0)``       casing; a torch
    (:attr:`TORCH`); ``(0, 3, 0)`` (:attr:`LAMP`)  standing on it; the
                                                   lamp
    ``(0, 1, -5)`` (:attr:`DIAL`); ``(0, 1,        the dial, hung on the
    -4)``; ``(0, 1, -3)``; ``(0, 1, -2)``          block south of it;
                                                   casing; a comparator
                                                   toward south, at
                                                   ``a``; casing ``Na``
    ``(0, 1, 5)`` (:attr:`KEY`); ``(0, 1, 4)``;    the key, hung on the
    ``(0, 1, 3)``; ``(0, 1, 2)``                   block north of it;
                                                   casing; a comparator
                                                   toward north, at
                                                   ``b``; casing ``Nb``
    ``(0, 1, -1)``; ``(0, 1, 1)``                  a comparator toward
                                                   south, subtract, at
                                                   ``max(a - b, 0)``; a
                                                   comparator toward
                                                   north, subtract, at
                                                   ``max(b - a, 0)``
    ``(-1, 1, -2)`` west, ``(-2, 1, -2)`` casing,  ``a``'s way round the
    ``(-2, 1, -1)`` south, ``(-2, 1, 0)`` south,   west to the south
    ``(-2, 1, 1)`` casing, ``(-1, 1, 1)`` east     comparator's side, each
                                                   comparator at ``a``
    ``(1, 1, 2)`` east, ``(2, 1, 2)`` casing,      ``b``'s way round the
    ``(2, 1, 1)`` north, ``(2, 1, 0)`` north,      east to the north
    ``(2, 1, -1)`` casing, ``(1, 1, -1)`` west     comparator's side, each
                                                   comparator at ``b``
    ``(across, 0, out)`` under each comparator     casing
    =============================================  ======================

    Thirty-five blocks and two frames in a 5 x 4 x 11 box: twelve
    comparators, twenty-one casing cells, a torch and a lamp. Three ports:
    ``dial`` and ``key`` (hand), at each frame's cell, worked from the
    north and the south, a player standing on :attr:`DIAL_STAND` and
    :attr:`KEY_STAND`; and ``out`` (``power_out``), the lamp's cell, met
    from above. No net and no volume.

    **The rest the rule computes.** The two readers and the eight relays
    are powered, at output ``a`` on the dial's side and ``b`` on the key's;
    the two subtracting comparators at ``max(a - b, 0)`` and ``max(b - a,
    0)``, powered where that is above 0, as the game's ``shouldTurnOn``
    says of one in subtract mode; the torch and the lamp lit where ``dial
    == key``, when neither difference powers ``X``. Every comparator's
    block entity holds its output as ``OutputSignal``
    (:attr:`outputs`); the two frames are entities, its other block
    entities none.

    **How it is asked.** No step of the game's test server turns a frame,
    so each (dial, key) pair is a layout of its own and the proof is a
    truth table: :meth:`cases` gives :data:`PAIRS`, seventeen of them,
    each run as it is written -- a wake of no change says every stored
    comparator output is the one the game works out -- and the lamp then
    lit or dark. **No dust**: no hash order reaches it, one copy an
    execution, and a verdict covers every site.

    **What it is honest about.** One tumbler, eight combinations; a lamp
    and a power port, not a door; no try lever: the lamp follows the
    frames, about 14 ticks behind by the arithmetic (six comparators and a
    torch), which no run shows, since no step turns a frame. Written at
    (0, 0) it stands lit: the code is set in play, by turning the key and
    then the dial, and ``verify`` then names the frames turned. The two
    readers read an entity, which the static signal model leaves
    ``Unknown``, so the readers are unjudged, and the writer writes the
    rule only where the game ran its layout, at ``run``: a pair outside
    :data:`PAIRS`, or the lock in another casing, is another layout,
    ``static``, and refused whatever ``proof=`` says -- ``proof="static"``
    too, since a layout the game has not run counts every cell it leaves
    unjudged as a fault -- until the game runs that layout (the probe, or
    ``tools/bench_machine.py --record`` read through
    ``Builder(verdicts=)``).

    **The twin** (:meth:`twin`) is the same parts with the last relay of
    ``a``'s way, at :attr:`TWIN_RELAY`, turned round -- toward west, at
    output 0 and unpowered, its rest, since it then reads the back of the
    south comparator, which gives it nothing -- and the rest downstream of
    it as the game leaves it: the south comparator at ``b`` and powered,
    ``X`` powered, the torch and the lamp out. It stands at its own rest,
    and its wake changes nothing, so no static check refuses it; at (0, 0)
    it fails ``opens``.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first, as
    :meth:`.circuit.Circuit.at` and :meth:`.circuit.Circuit.turned` do.

    Refused as it is made, with nothing read: a dial or a key that is no
    whole number from 0 to 7 (``NBTError``); for ``casing``,
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a casing that cannot play the role
    ``line`` (:func:`.casing.unfit`), that is no plain block, that is no
    conductor -- glass is refused for that -- or that a comparator reads
    an analog signal of, since ``ComparatorBlock.getInputSignal`` reads
    that ahead of the power into the block and of a frame behind it (javap
    26.3), so a reader or a relay behind it would read the block and not
    the signal -- a respawn anchor is refused for that. Stone, smooth
    stone, stone bricks and planks carry it.

    Immutable and hashable: equal to another when its dial, key and casing
    are. A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The turns a frame is written at, its ``ItemRotation``.
    TURNS = tuple(range(8))
    #: The pairs :meth:`cases` gives, ``(dial, key)``: equal at 0, 3 and 7,
    #: then every adjacent pair both ways.
    PAIRS = _PAIRS
    #: The block the subtracting comparators face, and the torch stands on.
    X = (0, 1, 0)
    #: The torch on :attr:`X`, and the lamp over it.
    TORCH = (0, 2, 0)
    LAMP = (0, 3, 0)
    #: The dial frame's cell, hung on the block south of it, and the key
    #: frame's, hung on the block north of it.
    DIAL = (0, 1, -5)
    KEY = (0, 1, 5)
    #: The floor blocks a player stands on to turn each frame.
    DIAL_STAND = (0, -1, -6)
    KEY_STAND = (0, -1, 6)
    #: The comparator reading each frame.
    READERS = MappingProxyType({"dial": (0, 1, -3), "key": (0, 1, 3)})
    #: The relay the twin turns round: the last of ``a``'s way.
    TWIN_RELAY = (-1, 1, 1)

    __slots__ = ("_dial", "_key", "_casing", "_memo")

    def __init__(self, dial: int = 0, key: int = 0, *, casing):
        set_ = object.__setattr__
        set_(self, "_dial", _turns(dial, "dial"))
        set_(self, "_key", _turns(key, "key"))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a CombinationLock is immutable")

    def __delattr__(self, name):
        raise AttributeError("a CombinationLock is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "CombinationLock":
        return self

    def __deepcopy__(self, memo) -> "CombinationLock":
        return self

    def __reduce__(self):
        return _rebuilt_lock, (self._dial, self._key, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def dial(self) -> int:
        """The dial frame's turns, 0 to 7."""
        return self._dial

    @property
    def key(self) -> int:
        """The key frame's turns, 0 to 7."""
        return self._key

    @property
    def casing(self) -> BlockState:
        """The block of the twenty-one casing cells: its canonical state
        less the properties a block update derives."""
        return self._casing

    @property
    def opens(self) -> bool:
        """Whether its lamp is lit at rest: the dial and the key agree."""
        return self._dial == self._key

    @property
    def outputs(self):
        """Each comparator's rest output, ``{local cell: signal}`` in the
        order of the layout's table, read-only: ``a = dial + 1`` at the
        dial's reader and relays, ``b = key + 1`` at the key's, and the two
        differences at the subtracting ones."""
        return MappingProxyType(_outputs(self._dial, self._key, False))

    def _identity(self) -> tuple:
        casing = self._casing
        return (self._dial, self._key, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, CombinationLock):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        return hash((CombinationLock, self._identity()))

    def __repr__(self) -> str:
        return (f"<CombinationLock dial={self._dial} key={self._key} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: bool) -> Circuit:
        """The layout of :class:`CombinationLock`'s table for this value,
        the twin's relay turned round where ``twin``."""
        casing = self._casing
        outputs = _outputs(self._dial, self._key, twin)
        parts = [Part.block(cell, casing, casing=_ROLE) for cell in _BLOCKS]
        for cell, toward, mode, _ in _COMPARATORS:
            if twin and cell == self.TWIN_RELAY:
                toward = "west"
            out = outputs[cell]
            parts.append(Part.comparator(cell, toward=toward, mode=mode,
                                         powered=out > 0, output=out))
            parts.append(Part.block((cell[0], 0, cell[2]), casing,
                                    casing=_ROLE))
        lit = not twin and self.opens
        parts += [Part.torch(self.TORCH, on="down", lit=lit),
                  Part.lamp(self.LAMP, lit=lit),
                  Part.frame(self.DIAL, on="south",
                             item=Stack(stock.FRAMED), turns=self._dial),
                  Part.frame(self.KEY, on="north",
                             item=Stack(stock.FRAMED), turns=self._key)]
        return Circuit(
            parts, name=name,
            ports=[Port("dial", self.DIAL, "north", HAND,
                        stand=self.DIAL_STAND),
                   Port("key", self.KEY, "south", HAND,
                        stand=self.KEY_STAND),
                   Port("out", self.LAMP, "up", "power_out")])

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The lock, unplaced, named ``"combination lock, dial <dial>, key
        <key>"``: what a session places and what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(
            f"combination lock, dial {self._dial}, key {self._key}", False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"combination lock,
        dial <dial>, key <key>, a relay turned round"``: the relay at
        :attr:`TWIN_RELAY` turned to face west, and the rest written as it
        then stands -- that relay at 0, the south subtracting comparator at
        ``b``, the torch and the lamp out. Beside :meth:`circuit` it turns
        that one comparator round and moves only rest values: the south
        comparator's output and ``powered``, and, where the dial and the
        key agree, the torch's and the lamp's ``lit``."""
        return self._memoized("twin", lambda: self._made(
            f"combination lock, dial {self._dial}, key {self._key}, a relay "
            f"turned round", True))

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(opens,)`` where its dial and
        key agree and ``(refuses,)`` where they do not, in the cells of the
        unturned circuit -- the probe maps them through each frame as it
        turns the circuit:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when no
           cell of the box changes -- every comparator's stored output the
           one the game works out;
        2. 30 ticks on, the lamp and the torch are lit (``opens``) or dark
           (``refuses``);
        3. every cell of the box stands as it did at rest.

        No step turns a frame, needs a player, the sky or a dimension."""
        return (_scenario(self.opens),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``: the lock in
        this casing at each pair of :data:`PAIRS`,
        ``combination_lock_d<dial>_k<key>``, which must pass, and
        ``combination_lock_twin``, the twin at (0, 0) asked ``opens``,
        which must fail -- eighteen cases, whatever this value's own dial
        and key. No cross-run: a lock in another casing is ``static``."""
        return self._memoized("cases", self._cases)

    def _cases(self) -> tuple:
        found = []
        for dial, key in _PAIRS:
            lock = (self if (dial, key) == (self._dial, self._key)
                    else CombinationLock(dial, key, casing=self._casing))
            found.append((f"combination_lock_d{dial}_k{key}", lock.circuit(),
                          lock.scenarios(), "pass"))
        shut = (self if (self._dial, self._key) == (0, 0)
                else CombinationLock(0, 0, casing=self._casing))
        found.append(("combination_lock_twin", shut.twin(), shut.scenarios(),
                      "fail"))
        return tuple(found)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The lock stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, local ``(0, 0, 0)`` -- the cell
        under :attr:`X` -- at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The lock placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _outputs(dial: int, key: int, twin: bool) -> dict:
    """Each comparator's rest output for the lock at ``dial`` and ``key``,
    ``{local cell: signal}`` in the order of :data:`_COMPARATORS`; for the
    twin, its turned relay at 0 and the south subtracting comparator at
    ``b``, since its side then reads nothing."""
    a, b = dial + 1, key + 1
    signals = {"a": a, "b": b, "a-b": max(a - b, 0), "b-a": max(b - a, 0)}
    found = {cell: signals[signal] for cell, _, _, signal in _COMPARATORS}
    if twin:
        found[CombinationLock.TWIN_RELAY] = 0
        found[(0, 1, 1)] = b
    return found


def _turns(value, argument: str) -> int:
    """``value`` as a frame's turns, or the ``NBTError`` saying why not: a
    whole number from 0 to 7."""
    if (isinstance(value, bool) or not isinstance(value, int)
            or not 0 <= value <= 7):
        raise NBTError(f"{_RULE}'s {argument} is a whole number from 0 to "
                       f"7, the eighth turns its frame is written at, not "
                       f"{value!r}")
    return value


def _kept_casing(casing) -> BlockState:
    """``casing`` as the lock keeps it: refused as a Mix or a Material,
    then held to the role ``line`` (:func:`.casing.keep`), then to the
    lock's own rows: that it conducts, and that no comparator reads an
    analog signal of it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _ROLE, rule=_RULE,
                stands="its comparators and its torch stand on",
                probe=CombinationLock.X)
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_READ_AS_ITSELF}")
    return kept


@lru_cache(maxsize=None)
def _scenario(lit: bool) -> Scenario:
    """CombinationLock's one scenario (:meth:`CombinationLock.scenarios`):
    ``opens`` where ``lit``, else ``refuses``, built once each."""
    word = {"lit": "true" if lit else "false"}
    return Scenario("opens" if lit else "refuses", (
        Snapshot("rest"),
        Wake(),
        Wait(30),
        Expect(CombinationLock.LAMP, word),
        Expect(CombinationLock.TORCH, word),
        Unchanged("rest"),
    ))


def _rebuilt_lock(dial, key, casing) -> CombinationLock:
    """A lock rebuilt through its constructor, which is how one
    unpickles."""
    return CombinationLock(dial, key, casing=casing)
