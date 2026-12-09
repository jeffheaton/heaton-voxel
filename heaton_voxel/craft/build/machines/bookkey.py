"""The book key: a hidden door that stands open only while a lectern's book
is open at its key page -- family ``bookkeys``.

One rule stands here, :class:`BookKey`, which answers the catalog's
"bookshelf door" for its book half and its "combination locks" with a
lectern for a dial: :class:`~.locks.CombinationLock`'s comparator core with
a lectern standing where each frame hung, its difference carried to the
block beside :class:`~.hidden.HiddenDoor`'s high piston, which shuts the
door at every page but the key's.

**Where the design came from.** The game's own ``LecternBlockEntity``,
whose comparator reading is ``floor(14 page / (pages - 1)) + 1`` in
float32 where its state says it holds a book (``getRedstoneSignal``,
``LecternBlock.getAnalogOutputSignal``; javap 26.3), and
``ComparatorBlock.getInputSignal``, which reads past one conductor to a
block with an analog output, so a comparator behind the face reads the
lectern's page and never its page-turn pulse, which a lectern gives
strongly downward alone. The core, its two subtracting comparators and its
relays, is the lock's, held in ``fixtures/machines/locks.json``; the door
is HiddenDoor's, held in ``fixtures/machines/entrances.json``; the feed
between them, a repeater restoring the lock's level to 15 and a run of
dust to the block beside the high piston, is ours (the group's
design). The game's own verdicts are the
``bookkeys`` family's fixture's.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import facts, mechanics
from ...contents import Book, Contents
from .casing import keep
from .circuit import Circuit, HAND, Net, Port, Stroke
from .hidden import HiddenDoor
from .locks import _BLOCKS as _LOCK_BLOCKS
from .locks import _COMPARATORS as _LOCK_COMPARATORS
from .locks import CombinationLock
from .parts import Part
from .pistons import _one_block, _refuse_unready, _written
from .scenario import Expect, Scenario, Snapshot, Unchanged, Wait, Wake

__all__ = ["BookKey"]

#: The rule's name, as its refusals say it.
_RULE = "BookKey"

#: What a door or a lamp layout is, as :attr:`BookKey.opens` names it.
_OPENS = ("door", "lamp")

#: The book's title, which a layout's line carries (``Contents.canonical``).
_TITLE = "Key"

#: The fewest and the most pages a book of a key holds: two pages to have
#: a wrong one, and from 16 on two pages read alike (fact 1).
_PAGES = (2, 15)

#: The one door the game has run: a book of 15 pages, key page 7 (the
#: eighth on the book's own screen).
_RUN_DOOR = (15, 7)

#: The casing roles (``casing.ROLES``): the lock's cells, the feed's and
#: the floor course stand as written; the sill and the face are a course;
#: the leaves are carried.
_LINE_ROLE = "line"
_COURSE_ROLE = "course"
_LEAF_ROLE = "leaf"

#: The rule's own rows for its casing and its face, beyond their roles.
_CASING_NOT_A_CONDUCTOR = ("it carries no signal, and each comparator that "
                           "relays a reading powers the block in front of "
                           "it, which the next one reads, and the dust on X "
                           "reads the block it stands on")
_FACE_NOT_A_CONDUCTOR = ("it carries no signal, and the dial's reader reads "
                         "the lectern through the face block in front of it, "
                         "which ComparatorBlock.getInputSignal reads past "
                         "only where it is a conductor")
_READ_AS_ITSELF = ("a comparator reads an analog signal of it, which "
                   "ComparatorBlock.getInputSignal takes ahead of the power "
                   "into the block and of a lectern behind it, so a reader "
                   "or a relay behind it would read the block and not the "
                   "signal")


def _shifted(cell) -> tuple:
    """A cell of the lock's own layout (:class:`~.locks.CombinationLock`)
    where this rule lays it: the lock's ``(a, 1, o)`` at ``(-5 + a, 0, 4 +
    o)``, so its eye level is this rule's feet level, along ``out`` at
    ``across`` -5."""
    across, up, out = cell
    return (-5 + across, up - 1, 4 + out)


#: The lock's frames' cells, where the two lecterns stand.
_DIAL = _shifted(CombinationLock.DIAL)
_KEY = _shifted(CombinationLock.KEY)
#: The block the dial is read through: the lock's block its dial frame hung
#: on, a face block here.
_DIAL_FACE = (_DIAL[0], 0, _DIAL[2] + 1)
#: The core's comparators, ``(cell, toward, mode, signal)``, and its casing
#: cells less the dial's face block.
_COMPARATORS = tuple((_shifted(cell), toward, mode, signal)
                     for cell, toward, mode, signal in _LOCK_COMPARATORS)
_CORE_BLOCKS = tuple(cell for cell in map(_shifted, _LOCK_BLOCKS)
                     if cell != _DIAL_FACE)

#: The door's repeater's delay, which gives any power on X the run's 15.
_REPEATER_DELAY = 1

#: The game's own ticks the arithmetic is made of (javap 26.3): a
#: comparator passes an edge 2 ticks on (``ComparatorBlock.getDelay``), a
#: repeater of delay ``d`` 2 ``d`` on, and a stroke sets its block down 2
#: ticks after its block event (``PistonMovingBlockEntity.TICKS_TO_EXTEND``).
_COMPARATOR_TICKS = 2
_STROKE_TICKS = 2


def _arithmetic() -> MappingProxyType:
    """The rule's arithmetic, in game ticks from a page turn, read-only:
    no run shows any of it, since no step of the game's test server turns
    a page.

    ``x_up``, how long after a page turned up past the key -- ``a > b`` --
    X is powered: the dial's reader and the subtracting comparator ``a -
    b``, 4. ``x_down``, after one turned down: the dial's reader, the
    ``relays`` comparators of ``a``'s way round the west, and the
    subtracting comparator ``b - a`` whose side they reach, 12.
    ``door_after_x``, how long after X the door is shut: the repeater of
    delay 1 passes X's edge 2 ticks on, :attr:`BookKey.MOUNT` is powered
    through the run of dust in that tick, the pistons' block events run in
    it (``ServerLevel.runBlockEvents`` runs its queue until it is empty),
    and each stroke sets its leaf down 2 ticks later, 4. ``shut_up`` and
    ``shut_down``, the door shut after a page turned up and down, 8 and
    16. Turned back to the key, X falls and the door opens as long after,
    by the same paths."""
    relays = sum(1 for cell, _, _, signal in _COMPARATORS
                 if signal == "a" and cell != _shifted((0, 1, -3)))
    x_up = 2 * _COMPARATOR_TICKS
    x_down = (2 + relays) * _COMPARATOR_TICKS
    door = 2 * _REPEATER_DELAY + _STROKE_TICKS
    return MappingProxyType({
        "relays": relays,
        "x_up": x_up,
        "x_down": x_down,
        "door_after_x": door,
        "shut_up": x_up + door,
        "shut_down": x_down + door,
    })


#: The pairs a lamp's :meth:`BookKey.cases` gives at 15 pages, ``(page,
#: key)``: equal at 0, 7 and 14; adjacent both ways at 0/1, 6/7, 7/8 and
#: 13/14; and 3/4, 10/11 and 0/14 both ways.
_PAIRS = ((0, 0), (7, 7), (14, 14),
          (0, 1), (1, 0), (6, 7), (7, 6), (7, 8), (8, 7), (13, 14), (14, 13),
          (3, 4), (4, 3), (10, 11), (11, 10), (0, 14), (14, 0))


class BookKey:
    """A lectern whose page is a key: the catalog's "bookshelf door" with a
    book for its lever, and its "combination locks" with a lectern for a
    dial.

    ``opens`` is ``"door"``, the default -- :class:`~.hidden.HiddenDoor`'s
    door, standing open only while the dial lectern is at the key page --
    or ``"lamp"``, the core alone with the lock's torch and lamp on ``X``,
    lit only at the key page, which is the truth table's layout. ``pages``
    is the book's, 2 to 15 (the rule writes the book, each page its own
    number); ``key`` the key page and ``page`` the page the dial lectern is
    written open at, each counted from 0 to ``pages - 1`` as the game
    counts them -- the book's own screen shows one more -- ``page`` the key
    when left out. ``casing`` names the block of the core, the feed, the
    floor course and the sill, ``face`` the block of the wall face, and
    ``leaf`` the block of the door's two leaves -- a lamp has none, and
    refuses one: each an id, a :class:`~heaton_voxel.blocks.BlockState` or
    ``(name, properties)``, always named, and kept as its canonical state
    less what a block update derives. A
    :class:`~heaton_voxel.craft.style.Mix` and a
    :class:`~heaton_voxel.craft.style.Material` are refused.

    **The layout**, local ``(across, up, out)`` in HiddenDoor's frame,
    designed facing south -- across +x, out +z -- with ``up=0`` the feet
    cell and ``up=-1`` the floor course; the room is on the face's north
    side, ``out`` below 0. The lock's own ``(a, 1, o)`` is laid at ``(-5 +
    a, 0, 4 + o)``. ``a`` is what the dial's reader reads of its lectern,
    ``b`` what the key's reads of its own: at 15 pages, ``page + 1`` and
    ``key + 1``.

    ================================================  =====================
    cells                                             part
    ================================================  =====================
    ``(-5, 0, -1)`` (:attr:`DIAL`)                     the dial lectern,
                                                      read from the north,
                                                      open at ``page``
    ``(-5, 0, 0)`` (:attr:`DIAL_FACE`)                 a face block the dial
                                                      is read through
    ``(-5, 0, 1)`` toward south; ``(-5, 0, 2)``;       the lock's line: the
    ``(-5, 0, 3)`` toward south, subtract;             dial's reader at
    ``(-5, 0, 4)`` (:attr:`X`); ``(-5, 0, 5)``         ``a``, casing, ``a -
    toward north, subtract; ``(-5, 0, 6)``;            b``, X, ``b - a``,
    ``(-5, 0, 7)`` toward north                        casing, the key's
                                                      reader at ``b``
    ``(-5, 0, 8)``; ``(-5, 0, 9)`` (:attr:`KEY`)       casing read through;
                                                      the key lectern, read
                                                      from the south, open
                                                      at ``key``
    ``(-6, 0, 2)`` west, ``(-7, 0, 2)``, ``(-7, 0,     ``a``'s way round the
    3)`` south, ``(-7, 0, 4)`` south, ``(-7, 0, 5)``,  west; ``b``'s round
    ``(-6, 0, 5)`` east; ``(-4, 0, 6)`` east,          the east: the lock's
    ``(-3, 0, 6)``, ``(-3, 0, 5)`` north, ``(-3, 0,    relays and corners
    4)`` north, ``(-3, 0, 3)``, ``(-4, 0, 3)`` west
    ``(across, -1, out)`` under each lectern,          the floor course
    comparator and casing cell at ``up`` 0
    ================================================  =====================

    The lamp adds a torch on X, ``(-5, 1, 4)`` (:attr:`TORCH`), and a lamp
    over it, ``(-5, 2, 4)`` (:attr:`LAMP`). The door adds, beside
    HiddenDoor's own cells less its lever -- the opening ``(0, 0..1, 0)``,
    the face ``(-2..1, 0..2, 0)``, the sill ``(-2..1, -1, 0..1)``, the
    sticky pistons at ``(-2, 0..1, 1)`` pushing east and the leaves at
    their homes ``(-1, 0..1, 1)``:

    ================================================  =====================
    cells                                             part
    ================================================  =====================
    ``(-6..-3, 0..2, 0)``                              the face continued
    ``(-5, 1, 4)`` (:attr:`X_DUST`)                    dust on X
    ``(-4, 1, 4)`` (:attr:`REPEATER`) toward east,     the repeater that
    delay 1, on casing ``(-4, 0, 4)``                  gives any power on X
                                                      the run's 15
    ``(-3, 1, 4)``                                     casing the repeater
                                                      powers strongly
    ``(-3, 2, 4..1)``, on casing ``(-3, 1, 3..1)``     the run of dust, 15
                                                      down to 12
    ``(-3, 1, 1)`` (:attr:`MOUNT`)                     the block beside the
                                                      high piston, powered
                                                      by the dust on it
    ================================================  =====================

    Volume, ``clear``: ``(-5, 1, -1)``, ``(-4, 0, -1)`` and ``(-6, 0, -1)``
    round the dial lectern, which gives 15 on every side while its page
    turns and which dust beside it would join; and for the door ``(-5, 1,
    3)``, ``(-5, 1, 5)`` and ``(-6, 1, 4)``, over the subtracting
    comparators and beside the dust on X; with HiddenDoor's ``sweep`` and
    ``access``. Ports: ``dial`` (hand), the dial lectern, worked from
    :attr:`DIAL_STAND`; ``key`` (hand), the key lectern behind the face,
    which nobody walks to; and for the lamp ``out`` (``power_out``), the
    lamp's cell, met from above. Each declares one net, ``dial``, from the
    dial lectern to what it works: the lamp's lamp, or the door's two
    pistons. The door declares no stroke: a stroke is held to a pose of
    the game's run that shows its piston go out, and no step of the test
    server turns a page, so the run sees the door only at rest; the
    writer's motion check names both pistons not judged, and
    :meth:`passage` lays the shut door by HiddenDoor's strokes as
    geometry.

    **The mechanism.** X is powered where the readings differ, at ``|a -
    b|``, by the lock's arithmetic. At the key page it is dark: the
    repeater, the run and :attr:`MOUNT` are dark, and the door stands
    open, which is HiddenDoor's rest. At any other page the dust on X takes
    X's power, the repeater gives the casing beyond it 15, and the run
    carries 15 down to 12 onto :attr:`MOUNT`, which powers the high piston
    beside it directly and the low one by quasi-connectivity
    (``redstone.quasi_powered``), as HiddenDoor's lever mount did: the door
    shuts. By the arithmetic (:meth:`arithmetic`), a page turned up past
    the key lights X 4 ticks on and one turned down 12 on, round the west's
    four relays, and the door is shut 4 ticks after X; no run shows these,
    since no step of the game's test server turns a page.

    **How it is asked.** The lamp as a truth table, :data:`PAIRS` at 15
    pages, each a layout of its own with every comparator stored at the
    output the rule works out (:attr:`outputs`), run as written -- a wake
    of no change says every stored output is the game's -- and the lamp
    then lit or dark; no dust, so one copy an execution. The door at
    :data:`RUN_DOOR` written at its key page and run at rest: it holds dust
    and pistons, so every hash class and seamed residue. That it shuts at
    any other page rests on the settle of its layout at every page, the
    lamp table for the core, HiddenDoor's verdicts for the stroke and the
    owner's hand test.

    **Written where.** The static model's lectern rule judges both readers
    and every comparator of the core at rest, and the writer's net check
    tries the dial lectern at every other reading a page of its book gives
    (``redstone.other_pages``), as it tries a daylight detector at its
    other reading, so a lamp's net is judged: a lamp at a pair the game has
    not run is written at ``proof="static"``. The door's net runs to
    HiddenDoor's two pistons, either of which may travel as the circuit
    settles, which the model does not follow, so the door is written only
    at ``run``. Since the page and the key are in its layout, the rule
    itself refuses every door but the one the game ran (:data:`RUN_DOOR`),
    and every door written at any page but its key: shut, its pistons stand
    out, and a machine is written at rest.

    **What it is honest about.** The key is a second lectern behind the
    face, holding the same book: any book that reads the same as the key
    opens the door, and taking the dial's book out shuts it. Another key
    waits on a run of its own. A lectern's page-turn pulse reaches no
    reader (fact 3), so the pulse plays no part. While the door stands
    shut, the last dust of the run, ``(-3, 2, 1)``, points on into the face
    block over the mount, ``(-3, 2, 0)``, and powers it strongly at 12: a
    component somebody later sets against that block -- on the room's side,
    ``(-3, 2, -1)``, or on top of it -- is powered whenever the door is
    shut. Neither cell is the rule's, and nothing of the rule reads either.

    **The twin** (:meth:`twin`) is the lamp at (7, 7) with the last relay
    of ``a``'s way, :attr:`TWIN_RELAY`, turned round -- at 0 and unpowered,
    and the south subtracting comparator at ``b``, X powered, the torch and
    the lamp out, as the lock's twin -- which fails ``opens``.

    Refused as it is made, with nothing read (``NBTError`` unless said):
    ``opens`` that is neither word; ``pages`` that is no whole number from
    2 to 15; a ``key`` or ``page`` that is no whole number from 0 to
    ``pages - 1``; a door at any other book and key than
    :data:`RUN_DOOR`, or at any page but its key, each in words naming why;
    a door with no ``leaf`` (``TypeError``) and a lamp with one; and for
    each block, what :class:`~.hidden.HiddenDoor` and
    :class:`~.locks.CombinationLock` refuse of theirs -- a casing that
    cannot play the roles ``line`` and, for a door, ``course``, that is no
    conductor, or that a comparator reads an analog signal of; a face that
    cannot play the role ``course``, that is no conductor, or that a
    comparator reads an analog signal of; a leaf that cannot play the role
    ``leaf``.

    Immutable and hashable: equal to another when its ``opens``, pages,
    page, key and blocks are. A copy is the value itself, and a pickle
    rebuilds it through its constructor.
    """

    #: What it opens, ``"door"`` or ``"lamp"``.
    OPENS = _OPENS
    #: The pairs a lamp's :meth:`cases` gives, ``(page, key)``, at 15 pages.
    PAIRS = _PAIRS
    #: The one door the game has run, ``(pages, key)``.
    RUN_DOOR = _RUN_DOOR
    #: The dial lectern, read through :attr:`DIAL_FACE` from the room.
    DIAL = _DIAL
    DIAL_FACE = _DIAL_FACE
    #: The floor block a player stands on to turn the dial's page.
    DIAL_STAND = (_DIAL[0], -1, _DIAL[2] - 1)
    #: The key lectern behind the face, read through the casing before it.
    KEY = _KEY
    #: The comparator reading each lectern.
    READERS = MappingProxyType({"dial": _shifted((0, 1, -3)),
                                "key": _shifted((0, 1, 3))})
    #: The block the subtracting comparators face.
    X = _shifted(CombinationLock.X)
    #: The lamp layout's torch on X and its lamp.
    TORCH = _shifted(CombinationLock.TORCH)
    LAMP = _shifted(CombinationLock.LAMP)
    #: The relay the twin turns round: the last of ``a``'s way.
    TWIN_RELAY = _shifted(CombinationLock.TWIN_RELAY)
    #: The door's dust on X, its repeater and the casing under it, the
    #: casing it powers, and the run of dust from there to the block beside
    #: the high piston (:attr:`MOUNT`), on the casing under each.
    X_DUST = (-5, 1, 4)
    REPEATER = (-4, 1, 4)
    REPEATER_BLOCK = (-4, 0, 4)
    FEED = (-3, 1, 4)
    RUN = ((-3, 2, 4), (-3, 2, 3), (-3, 2, 2), (-3, 2, 1))
    MOUNT = (-3, 1, 1)
    #: The repeater's delay.
    REPEATER_DELAY = _REPEATER_DELAY
    #: HiddenDoor's opening, sweep, pistons and leaves' homes.
    OPENING = HiddenDoor.OPENING
    SWEEP = HiddenDoor.SWEEP
    PISTONS = HiddenDoor.PISTONS
    HOMES = HiddenDoor.HOMES
    #: The floor blocks :meth:`passage` walks from and to, HiddenDoor's.
    NEAR = HiddenDoor.NEAR
    FAR = HiddenDoor.FAR

    __slots__ = ("_opens", "_pages", "_page", "_key", "_casing", "_face",
                 "_leaf", "_memo")

    def __init__(self, opens: str = "door", *, pages: int = 15, key: int = 7,
                 page=None, casing, face, leaf=None):
        opens = _opens(opens)
        pages = _pages(pages)
        key = _counted(key, "key", pages)
        page = key if page is None else _counted(page, "page", pages)
        if opens == "door":
            _refuse_unrun(pages, key, page)
        set_ = object.__setattr__
        set_(self, "_opens", opens)
        set_(self, "_pages", pages)
        set_(self, "_page", page)
        set_(self, "_key", key)
        set_(self, "_casing", _kept_casing(casing, opens))
        set_(self, "_face", _kept_face(face))
        set_(self, "_leaf", _kept_leaf(leaf, opens))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a BookKey is immutable")

    def __delattr__(self, name):
        raise AttributeError("a BookKey is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "BookKey":
        return self

    def __deepcopy__(self, memo) -> "BookKey":
        return self

    def __reduce__(self):
        return _rebuilt, (self._opens, self._pages, self._key, self._page,
                          self._casing, self._face, self._leaf)

    # -- what it is ----------------------------------------------------------

    @property
    def opens(self) -> str:
        """What it opens: ``"door"`` or ``"lamp"``."""
        return self._opens

    @property
    def pages(self) -> int:
        """The pages of its book, 2 to 15."""
        return self._pages

    @property
    def page(self) -> int:
        """The page the dial lectern is written open at, from 0."""
        return self._page

    @property
    def key(self) -> int:
        """The key page, from 0: the page the key lectern is open at."""
        return self._key

    @property
    def casing(self) -> BlockState:
        """The block of the core, the feed, the floor course and the sill."""
        return self._casing

    @property
    def face(self) -> BlockState:
        """The block of the wall face."""
        return self._face

    @property
    def leaf(self) -> BlockState | None:
        """The block of the door's two leaves; None for a lamp."""
        return self._leaf

    @property
    def book(self) -> Book:
        """The book both lecterns hold: :attr:`pages` pages, each its own
        number, titled ``"Key"``."""
        return Book(self._pages, title=_TITLE)

    @property
    def unlocked(self) -> bool:
        """Whether it stands unlocked at rest -- the lamp lit, the door
        open: the dial at the key page."""
        return self._page == self._key

    @property
    def readings(self) -> tuple:
        """``(a, b)``: what the dial's reader and the key's read of their
        lecterns, by the game's own arithmetic (fact 1)."""
        return _readings(self._pages, self._page, self._key)

    @property
    def outputs(self):
        """Each comparator's rest output, ``{local cell: signal}`` in the
        order of the lock's table, read-only: ``a`` at the dial's reader
        and relays, ``b`` at the key's, and the two differences at the
        subtracting ones."""
        return MappingProxyType(_outputs(*self.readings, False))

    def _identity(self) -> tuple:
        blocks = tuple(None if state is None else
                       (state.name, tuple(sorted(state.properties.items())))
                       for state in (self._casing, self._face, self._leaf))
        return (self._opens, self._pages, self._page, self._key) + blocks

    def __eq__(self, other) -> bool:
        if not isinstance(other, BookKey):
            return NotImplemented
        return self._identity() == other._identity()

    def __hash__(self) -> int:
        return hash((BookKey, self._identity()))

    def __repr__(self) -> str:
        leaf = "" if self._leaf is None else f" leaf={self._leaf}"
        return (f"<BookKey {self._opens} pages={self._pages} "
                f"page={self._page} key={self._key} casing={self._casing} "
                f"face={self._face}"
                f"{leaf}>")

    @classmethod
    def arithmetic(cls) -> MappingProxyType:
        """The rule's arithmetic (:func:`_arithmetic`), in game ticks from
        a page turn, which no run shows: ``x_up`` 4 and ``x_down`` 12, X
        powered after a page turned up past the key and down; ``relays`` 4,
        the comparators of ``a``'s way round the west; ``door_after_x`` 4;
        and ``shut_up`` 8 and ``shut_down`` 16, the door shut after each.
        The same of a lamp, whose torch X puts out."""
        return _ARITHMETIC

    # -- its circuits --------------------------------------------------------

    def _lectern(self, cell, page: int, reader: str) -> Part:
        return Part.lectern(cell, contents=Contents.lectern(self.book,
                                                            page=page),
                            reader=reader)

    def _core(self, twin: bool) -> list:
        """The lock's core, both lecterns and the floor course under them,
        the comparators stored at their rest outputs (the twin's relay
        turned round)."""
        casing = self._casing
        outputs = _outputs(*self.readings, twin)
        parts = [Part.block(cell, casing, casing=_LINE_ROLE)
                 for cell in _CORE_BLOCKS]
        parts.append(Part.block(self.DIAL_FACE, self._face,
                                casing=_COURSE_ROLE))
        floor = [cell for cell in _CORE_BLOCKS]
        for cell, toward, mode, _ in _COMPARATORS:
            if twin and cell == self.TWIN_RELAY:
                toward = "west"
            out = outputs[cell]
            parts.append(Part.comparator(cell, toward=toward, mode=mode,
                                         powered=out > 0, output=out))
            floor.append(cell)
        parts.append(self._lectern(self.DIAL, self._page, "north"))
        parts.append(self._lectern(self.KEY, self._key, "south"))
        floor += [self.DIAL, self.KEY]
        if self._opens == "door":
            floor.append(self.REPEATER_BLOCK)
        parts += [Part.block((across, -1, out), casing, casing=_LINE_ROLE)
                  for across, _, out in floor]
        return parts

    def _volume(self) -> dict:
        volume = dict.fromkeys(((-5, 1, -1), (-4, 0, -1), (-6, 0, -1)),
                               "clear")
        if self._opens == "door":
            volume.update(dict.fromkeys(((-5, 1, 3), (-5, 1, 5), (-6, 1, 4)),
                                        "clear"))
            volume.update(dict.fromkeys(self.SWEEP, "sweep"))
            for _, up, _ in self.OPENING:
                for out in (-1, 0, 2):
                    volume[(0, up, out)] = "access"
        return volume

    def _ports(self) -> list:
        ports = [Port("dial", self.DIAL, "north", HAND, stand=self.DIAL_STAND),
                 Port("key", self.KEY, "south", HAND, walked=False)]
        if self._opens == "lamp":
            ports.append(Port("out", self.LAMP, "up", "power_out"))
        return ports

    def _lamp(self, name: str, twin: bool) -> Circuit:
        parts = self._core(twin)
        lit = not twin and self.unlocked
        parts += [Part.torch(self.TORCH, on="down", lit=lit),
                  Part.lamp(self.LAMP, lit=lit)]
        return Circuit(parts, name=name, ports=self._ports(),
                       nets=[Net("dial", (self.DIAL,), (self.LAMP,))],
                       volume=self._volume())

    def _door(self, name: str) -> Circuit:
        return Circuit(
            self._door_parts(), name=name, ports=self._ports(),
            nets=[Net("dial", (self.DIAL,), tuple(self.PISTONS.values()))],
            volume=self._volume())

    def _stroked(self) -> Circuit:
        """The door's circuit with HiddenDoor's two strokes declared, its
        shut pose by geometry for :meth:`passage` alone: the rule itself
        declares none, since no step of the game's test server turns a
        page, so no pose of its run shows a piston go out, and a stroke
        declared and never shown is the probe's gate 8.9 fault."""
        return self._memoized("stroked", lambda: Circuit(
            self._door_parts(), name=self.circuit().name,
            ports=self._ports(), volume=self._volume(),
            strokes=[Stroke(stroke, piston, (self.HOMES[stroke],))
                     for stroke, piston in self.PISTONS.items()]))

    def _door_parts(self) -> list:
        casing, face, leaf = self._casing, self._face, self._leaf
        parts = self._core(False)
        parts += [Part.block((across, -1, out), casing, casing=_COURSE_ROLE)
                  for across in range(-2, 2) for out in (0, 1)]
        parts += [Part.block((across, up, 0), face, casing=_COURSE_ROLE)
                  for across in range(-6, 2) for up in range(0, 3)
                  if (across, up, 0) not in self.OPENING
                  and (across, up, 0) != self.DIAL_FACE]
        for stroke, piston in self.PISTONS.items():
            parts.append(Part.piston(piston, pushing="east", sticky=True))
            parts.append(Part.block(self.HOMES[stroke], leaf,
                                    casing=_LEAF_ROLE))
        parts.append(Part.dust(self.X_DUST))
        parts.append(Part.block(self.REPEATER_BLOCK, casing,
                                casing=_LINE_ROLE))
        parts.append(Part.repeater(self.REPEATER, toward="east",
                                   delay=self.REPEATER_DELAY))
        parts.append(Part.block(self.FEED, casing, casing=_LINE_ROLE))
        for dust in self.RUN:
            parts.append(Part.dust(dust))
            under = (dust[0], dust[1] - 1, dust[2])
            if under != self.FEED:
                parts.append(Part.block(under, casing, casing=_LINE_ROLE))
        return parts

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The rule, unplaced: the door, named ``"book key door, key <key>
        of <pages>"``, or the lamp, named ``"book key lamp, <pages> pages,
        page <page>, key <key>"`` -- what a session places and what the
        game runs (:meth:`cases`)."""
        if self._opens == "door":
            return self._memoized("circuit", lambda: self._door(
                f"book key door, key {self._key} of {self._pages}"))
        return self._memoized("circuit", lambda: self._lamp(
            f"book key lamp, {self._pages} pages, page {self._page}, key "
            f"{self._key}", False))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced: the lamp at this value's book,
        page and key -- a door's, at its key -- named ``"book key lamp,
        <pages> pages, page <page>, key <key>, a relay turned round"``,
        the relay at :attr:`TWIN_RELAY` turned to face west and the rest
        written as it then stands: that relay at 0, the south subtracting
        comparator at ``b``, the torch and the lamp out."""
        return self._memoized("twin", lambda: self._as_lamp()._lamp(
            f"book key lamp, {self._pages} pages, page {self._page}, key "
            f"{self._key}, a relay turned round", True))

    def _as_lamp(self) -> "BookKey":
        if self._opens == "lamp":
            return self
        return BookKey("lamp", pages=self._pages, key=self._key,
                       page=self._page, casing=self._casing, face=self._face)

    def scenarios(self) -> tuple:
        """What the game is asked of it, in the cells of the unturned
        circuit -- the probe maps them through each frame as it turns the
        circuit.

        A lamp: ``(opens,)`` at its key page, else ``(refuses,)`` --
        ``Snapshot("rest")``, a ``Wake()`` that holds only where no cell of
        the box changes, every comparator's stored output the game's; 30
        ticks on, the lamp and the torch lit (``opens``) or dark
        (``refuses``); every cell of the box as it stood at rest.

        A door: ``(rests,)`` -- ``Snapshot("rest")``, a ``Wake()``, every
        cell of the box as at rest; 40 ticks on, both opening cells air,
        and every cell of the box as at rest again. No step turns a page,
        needs a player, the sky or a dimension."""
        if self._opens == "door":
            return (_rests(),)
        return (_lit(self.unlocked),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``, whatever this
        value's own page and key: the lamp in these blocks at each pair of
        :data:`PAIRS`, 15 pages, ``book_key_p<page>_k<key>``, which must
        pass; ``book_key_twin``, the lamp's twin at (7, 7) asked ``opens``,
        which must fail; and, for a door, ``book_key_door``, the door of
        :data:`RUN_DOOR` at rest, which must pass -- nineteen cases, or
        eighteen for a lamp. No cross-run: another casing or face is
        another layout."""
        return self._memoized("cases", self._cases)

    def _cases(self) -> tuple:
        found = []
        for page, key in _PAIRS:
            lamp = BookKey("lamp", pages=15, key=key, page=page,
                           casing=self._casing, face=self._face)
            found.append((f"book_key_p{page}_k{key}", lamp.circuit(),
                          lamp.scenarios(), "pass"))
        shut = BookKey("lamp", pages=15, key=7, casing=self._casing,
                       face=self._face)
        found.append(("book_key_twin", shut.twin(), shut.scenarios(),
                      "fail"))
        if self._opens == "door":
            found.append(("book_key_door", self.circuit(), self.scenarios(),
                          "pass"))
        return tuple(found)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The rule stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, local ``(0, 0, 0)`` -- the
        opening's low cell, HiddenDoor's -- at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The rule placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under local ``(0, 0, 0)``:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)

    # -- what a walker finds -------------------------------------------------

    def passage(self, placed, save, *, dimension=None) -> list:
        """Every reason the walk through the door does not hold over
        ``save``, ``[]`` where it does: HiddenDoor's two walks
        (:meth:`.hidden.HiddenDoor.passage`) through ``placed``, a placed
        circuit of this door, laid over the world -- its cells, its volume
        as air: at rest, with no jump, from :attr:`NEAR` to :attr:`FAR` and
        back, else ``"with the door open nobody walks through from <near>
        to <far> and back"``; with both pistons out, a jump allowed,
        :attr:`FAR` not reached, else ``"with the door shut a walk passes
        from <near> to <far>"``, each in the box of the opening's one column
        alone.

        ``NBTError`` for a lamp, which has no passage, for anything but a
        placed circuit of this door, and for a box reaching a chunk that
        has never been generated or is only partly generated."""
        from ...survey import StepSpace, reachable
        from .._common import AIR, HEAD_ROOM

        if self._opens != "door":
            raise NBTError(f"{self!r} is a lamp, which has no passage: only a "
                           f"door is walked through")
        if (not isinstance(placed, Circuit)
                or placed.unplaced() != self.circuit()):
            raise NBTError(f"passage reads a placed circuit of {self!r}, its "
                           f"circuit() turned by a frame, not {placed!r}")
        near = placed.world_cell(self.NEAR)
        far = placed.world_cell(self.FAR)
        corners = [placed.world_cell((0, up, out))
                   for up in (-1, HEAD_ROOM) for out in (-2, 3)]
        low = tuple(min(cell[i] for cell in corners) for i in range(3))
        high = tuple(max(cell[i] for cell in corners) for i in range(3))
        _refuse_unready(save, dimension, low, high, walk="passage")
        rest = dict.fromkeys(placed.world_volume(), AIR)
        rest.update(placed.world_cells())
        shut = dict(rest)
        shut.update(self._stroked().turned(placed.frame)
                    .world_pose(*self.PISTONS))
        opened = (f"with the door open nobody walks through from {near} to "
                  f"{far} and back")
        space = StepSpace(save, overlay=rest, dimension=dimension)
        if space.stand_top(*near) is None:
            return [opened]
        faults = []
        walked = reachable(space, near, low, high, allow_jump=False)
        if far not in walked.reached or far in walked.stranded:
            faults.append(opened)
        space = StepSpace(save, overlay=shut, dimension=dimension)
        walked = reachable(space, near, low, high, allow_jump=True)
        if far in walked.reached:
            faults.append(f"with the door shut a walk passes from {near} to "
                          f"{far}")
        return faults


def _readings(pages: int, page: int, key: int) -> tuple:
    """``(a, b)``: what a comparator reads of a lectern holding a book of
    ``pages`` open at ``page``, and at ``key`` -- the game's float32
    arithmetic (``Contents.signal``)."""
    book = Book(pages, title=_TITLE)
    return (Contents.lectern(book, page=page).signal(),
            Contents.lectern(book, page=key).signal())


def _outputs(a: int, b: int, twin: bool) -> dict:
    """Each comparator's rest output for readings ``a`` and ``b``, ``{local
    cell: signal}`` in the order of :data:`_COMPARATORS`; for the twin, its
    turned relay at 0 and the south subtracting comparator at ``b``, since
    its side then reads nothing."""
    signals = {"a": a, "b": b, "a-b": max(a - b, 0), "b-a": max(b - a, 0)}
    found = {cell: signals[signal] for cell, _, _, signal in _COMPARATORS}
    if twin:
        found[BookKey.TWIN_RELAY] = 0
        found[_shifted((0, 1, 1))] = b
    return found


def _opens(value) -> str:
    if not isinstance(value, str) or value not in _OPENS:
        raise NBTError(f"{_RULE} opens a door or a lamp, opens='door' or "
                       f"opens='lamp', not {value!r}")
    return value


def _pages(value) -> int:
    low, high = _PAGES
    if (isinstance(value, bool) or not isinstance(value, int)
            or not low <= value <= high):
        raise NBTError(f"{_RULE}'s pages is a whole number from {low} to "
                       f"{high}, not {value!r}: a comparator reads every page "
                       f"of a book of {high} pages or fewer distinctly, and "
                       f"from {high + 1} on two pages read alike")
    return value


def _counted(value, argument: str, pages: int) -> int:
    if (isinstance(value, bool) or not isinstance(value, int)
            or not 0 <= value < pages):
        raise NBTError(f"{_RULE}'s {argument} is a page of its book, a whole "
                       f"number from 0 to {pages - 1} as the game counts "
                       f"pages from 0, not {value!r}")
    return value


def _refuse_unrun(pages: int, key: int, page: int) -> None:
    """The refusals of a door the game has not run, in words saying why:
    any book and key but :data:`_RUN_DOOR`, and any page but the key."""
    run_pages, run_key = _RUN_DOOR
    if (pages, key) != _RUN_DOOR:
        raise NBTError(
            f"{_RULE}'s door at pages={pages}, key={key} has not been run in "
            f"the game: its pages and key are in its layout, and the one door "
            f"the game has run is pages={run_pages}, key={run_key} (page "
            f"{run_key + 1} of {run_pages} on the book's screen). Another key "
            f"waits on a run of its own -- every hash class and seamed "
            f"residue, 2,720 copies a turn, since it holds dust and pistons "
            f"-- which is the owner's to ask for")
    if page != key:
        raise NBTError(
            f"{_RULE}'s door is written at its key page, page={key}, not "
            f"page={page}: at any other page the door stands shut, its "
            f"pistons out, and a machine is written at rest; turn the page in "
            f"play once it stands")


def _kept_casing(casing, opens: str) -> BlockState:
    """``casing`` as the rule keeps it: refused as a Mix or a Material,
    held to the role ``line`` and, for a door, ``course``
    (:func:`.casing.keep`), then to the lock's rows: that it conducts, and
    that no comparator reads an analog signal of it."""
    _one_block(casing, "casing", _RULE)
    kept = keep(casing, _LINE_ROLE, rule=_RULE,
                stands="its comparators, its lecterns and its dust stand on",
                probe=BookKey.X)
    if opens == "door":
        keep(casing, _COURSE_ROLE, rule=_RULE,
             stands="its face, its pistons and its leaves stand on",
             probe=(-2, -1, 0))
    written = _written(casing)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses casing={written}: "
                       f"{_CASING_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses casing={written}: {_READ_AS_ITSELF}")
    return kept


def _kept_face(face) -> BlockState:
    """``face`` as the rule keeps it: refused as a Mix or a Material, held
    to the role ``course`` (:func:`.casing.keep`), then to the rule's own
    rows: that it conducts and that no comparator reads an analog signal of
    it, since the dial is read through a face block."""
    _one_block(face, "face", _RULE)
    kept = keep(face, _COURSE_ROLE, rule=_RULE,
                stands="its dial is read through", probe=BookKey.DIAL_FACE,
                argument="face")
    written = _written(face)
    if not facts(written.name, written.properties).conductor:
        raise NBTError(f"{_RULE} refuses face={written}: "
                       f"{_FACE_NOT_A_CONDUCTOR}")
    if mechanics(written.name, written.properties).analog:
        raise NBTError(f"{_RULE} refuses face={written}: {_READ_AS_ITSELF}")
    return kept


def _kept_leaf(leaf, opens: str):
    """``leaf`` as the rule keeps it: for a door, refused as a Mix or a
    Material, then held to the role ``leaf``; a door with none and a lamp
    with one are refused."""
    if opens == "lamp":
        if leaf is not None:
            raise NBTError(f"{_RULE}'s lamp has no leaves, so it takes no "
                           f"leaf=, not {leaf!r}")
        return None
    if leaf is None:
        raise TypeError(f"{_RULE}'s door needs leaf=, the block its pistons "
                        f"push behind the opening, as "
                        f"leaf='minecraft:bookshelf'")
    _one_block(leaf, "leaf", _RULE)
    return keep(leaf, _LEAF_ROLE, rule=_RULE,
                stands="its pistons push behind the opening",
                probe=HiddenDoor.HOMES["low"], argument="leaf")


@lru_cache(maxsize=None)
def _lit(lit: bool) -> Scenario:
    """The lamp's one scenario: ``opens`` where ``lit``, else
    ``refuses``, built once each."""
    word = {"lit": "true" if lit else "false"}
    return Scenario("opens" if lit else "refuses", (
        Snapshot("rest"),
        Wake(),
        Wait(30),
        Expect(BookKey.LAMP, word),
        Expect(BookKey.TORCH, word),
        Unchanged("rest"),
    ))


@lru_cache(maxsize=None)
def _rests() -> Scenario:
    """The door's one scenario, ``rests``, built once."""
    return Scenario("rests", (
        Snapshot("rest"),
        Wake(),
        Unchanged("rest"),
        Wait(40),
        *(Expect(cell, block="minecraft:air") for cell in BookKey.OPENING),
        Unchanged("rest", name="restored"),
    ))


_ARITHMETIC = _arithmetic()


def _rebuilt(opens, pages, key, page, casing, face, leaf) -> BookKey:
    """A rule rebuilt through its constructor, which is how one
    unpickles."""
    return BookKey(opens, pages=pages, key=key, page=page, casing=casing,
                   face=face, leaf=leaf)
