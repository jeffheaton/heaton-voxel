"""Halls: villagers kept in stalls, each walled in behind its workstation.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenarios the game's test server is asked,
so the probe (``tools/probe_machines.py --rule TradingHall``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`TradingHall`, which answers the catalog's request "villager trading
hall".

**Where the design came from.** A row of one-cell stalls, a villager
behind its workstation with the cell over the workstation open to trade
through, is the common shape of a player's trading hall (Minecraft Wiki,
"Tutorials/Trading hall"); no grid was copied. This layout is the later
track's group 10 design's (``later/group10/DESIGN.md`` 4.2), drawn from the
game's own ``AcquirePoi``, ``AssignProfessionFromJobSite``,
``ResetProfession`` and ``Villager`` (javap 26.4), and the one its
prototype ``proto/halllay.py`` laid in the game's test server on
2026-12-14 (hall1 to hall4), with the villagers spawned there by a step,
since no layout held one then; here they stand in the layout.

**Why it holds.** A villager written unemployed tries for the five closest
job sites with room within 48 blocks and takes the first its path reaches
(``AcquirePoi``), and within 2.0 of the site's center takes the profession
whose job site it is (``AssignProfessionFromJobSite``). Its own
workstation is 1.0 from its cell's center and the only job site its path
reaches: the window over the workstation is one cell high between the
workstation and the roof, and a villager is 1.95 tall, so it stays in.
The glowstone at the back of each stall lights it, so nothing spawns in a
stall or in the aisle before it.

**What it does not hold out.** A baby zombie is under a block tall, so a
window one cell high lets one in from the aisle (the design's fact 18 and
owner question 7), and claimed job sites make a village, which draws a
zombie siege and a raid (``VillageSiege``, ``Raid``). Nothing is built
against either; the writer names both not judged.

**Farmers and leatherworkers only as the game has run them.** The static
signal model has no rest rule for a composter or a cauldron, which it
gives ``Unjudged``, and below a trusted proof the writer makes every
unjudged cell a fault. So a hall holding a farmer or a leatherworker
(:attr:`TradingHall.RUN_ONLY`) is written only as one of the samples the
game has run -- the mixed three and the twelve -- and refused at
``proof="static"``, in the writer's words, naming the missing rest rule.

**Librarians only as the game has run them, or tiled.** A lectern is a
signal source, and a hall declares no net, so the writer's signal check
says "declared nets: none, so what reaches what is not judged" of any hall
holding one, which below a trusted proof is a fault too. So a hall holding
a librarian (:attr:`TradingHall.NO_NET`) is written only as a sample the
game has run or, on stone with plains villagers, as a librarian row of
another length at ``tiled``, and refused at ``proof="static"``. In another
casing, or with villagers of another type, a hall holding a librarian is
therefore written by no proof, and that is the owner's to decide (the
group's owner question 5): the design offered another type at
``proof="static"``, which holds only for halls of the nine professions
that are neither a librarian, a farmer nor a leatherworker, so the
twelve, the example's default, is refused with its type or its casing
changed. A net declared from each lectern, or a static rule for a lectern
under no declared net, would open it; neither is built.

Nothing here spells an entity's or a profession's id: the villager's kind
is :meth:`~heaton_voxel.craft.contents.Occupant.villager`'s, each
workstation :data:`~heaton_voxel.craft.contents.JOB_SITES`', and each
profession's id :func:`~heaton_voxel.craft.contents.profession_id`'s.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache

from ....blocks import BlockState
from ....nbt import NBTError
from ...block_facts import FULL_FACES, classes_of, facts
from ...contents import JOB_SITES, Contents, Occupant, profession_id
from .casing import keep
from .circuit import HAND, Circuit, Port, Tiles
from .parts import Part
from .pistons import _one_block, _written
from .scenario import (
    Plan,
    Present,
    Scenario,
    SetTime,
    Snapshot,
    Unchanged,
    Wait,
    Wake,
)

__all__ = ["TradingHall"]

#: The rule's name, as its refusals say it.
_RULE = "TradingHall"

#: The circuit's name, and its twin's.
_NAME = "trading hall"
_TWIN_NAME = "trading hall, its middle workstation in the aisle"

#: The casing role every casing cell plays (``casing.ROLES``).
_COURSE = "course"

_LAMP = "minecraft:glowstone"
_STONE = "minecraft:stone"
_PLAINS = "plains"

#: The villager's kind, as the contents value writes one: no id spelled.
_VILLAGER = Occupant.villager(_PLAINS).kind

#: The NBT path a scenario reads a villager's profession at.
_PROFESSION = "VillagerData.profession"

#: The twelve professions a stall holds, in the design's order, each the
#: word :data:`~heaton_voxel.craft.contents.JOB_SITES` keys its workstation
#: by: the cleric is left out (the group's owner question 4).
_TWELVE = ("librarian", "farmer", "fletcher", "cartographer", "toolsmith",
           "mason", "shepherd", "weaponsmith", "leatherworker", "fisherman",
           "armorer", "butcher")

#: The professions whose workstation the static signal model has no rest
#: rule for: a composter and a cauldron.
_RUN_ONLY = ("farmer", "leatherworker")

#: The professions whose workstation is a signal source, a lectern: the
#: hall declares no net, so the static check leaves what it reaches not
#: judged, and the writer refuses it below a trusted proof.
_NO_NET = ("librarian",)

#: Each word of :data:`_RUN_ONLY` and :data:`_NO_NET` by the block that
#: keeps it from ``proof="static"``, as ``describe`` says it.
_HELD_BY = {"librarian": "a librarian's lectern",
            "farmer": "a farmer's composter",
            "leatherworker": "a leatherworker's cauldron"}

#: Each of the eight workstations ``Part.block`` writes: its properties,
#: the facing ones facing the aisle, north in the design's frame; every
#: property not named at its block's default.
_PLAIN = {
    "farmer": {},
    "fletcher": {},
    "cartographer": {},
    "toolsmith": {},
    "mason": {"facing": "north"},
    "shepherd": {"facing": "north"},
    "weaponsmith": {"face": "floor", "facing": "north"},
    "leatherworker": {},
}

#: The furnaces among the workstations, by word: the kind ``Part.furnace``
#: writes.
_FURNACES = {"armorer": "blast_furnace", "butcher": "smoker"}

#: The most stalls a hall lays: a choice, since nothing in a stall reads
#: the row's length.
_MOST = 24

#: The pitch along across from one stall to the next.
_PITCH = 2

#: The ticks ``stays`` waits before its first read, and between its two.
_FIRST = 400
_STAY = 600
#: The ticks after the start of its reads ``night`` reads at, the clock set
#: to 12000 first: through a night and a day.
_MARKS = (400, 7000, 13000, 20000, 26000)
#: The day time ``night`` starts at.
_DUSK = 12000


def _words(professions) -> tuple:
    """``professions`` as :class:`TradingHall` keeps it, a tuple of the
    twelve words, or the refusal saying why not."""
    if isinstance(professions, (str, bytes)):
        raise TypeError(f"{_RULE}'s professions are a sequence of words, one "
                        f"a stall, as (\"librarian\",), not "
                        f"{professions!r}")
    try:
        words = tuple(professions)
    except TypeError:
        raise TypeError(f"{_RULE}'s professions are a sequence of words, one "
                        f"a stall, as (\"librarian\",), not "
                        f"{professions!r}") from None
    if not words:
        raise NBTError(f"{_RULE} lays 1 stall or more, and its professions "
                       f"name none")
    if len(words) > _MOST:
        raise NBTError(f"{_RULE} lays {_MOST} stalls at most, not "
                       f"{len(words)}: a choice, since nothing in a stall "
                       f"reads the row's length -- lay two halls")
    for word in words:
        if not isinstance(word, str):
            raise TypeError(f"{_RULE}'s professions are words, one a stall, "
                            f"and {word!r} is not one")
        if word == "cleric":
            raise NBTError(
                f"{_RULE} refuses 'cleric': no part writes a brewing stand, "
                f"the cleric's workstation, and its rest rule is a table and "
                f"a sweep of its own (the group's owner question 4); a "
                f"stall holds one of {', '.join(_TWELVE)}")
        if word not in _TWELVE:
            raise NBTError(f"{_RULE} refuses {word!r}: a stall holds one of "
                           f"the twelve professions {', '.join(_TWELVE)}, "
                           f"each by its word")
    return words


def _kept_type(given) -> str:
    """``given`` as the hall keeps its villagers' type: its whole id, held
    by the contents value, which refuses one the game lacks."""
    return Occupant.villager(given).villager_type


def _job_site(state: BlockState) -> bool:
    """Whether ``state``'s block is a job site of some profession: any
    workstation of :data:`~heaton_voxel.craft.contents.JOB_SITES` -- the
    cleric's brewing stand among them -- or any of the four cauldrons."""
    return (state.name in JOB_SITES.values()
            or "AbstractCauldronBlock" in classes_of(state.name))


def _kept_casing(casing) -> BlockState:
    """``casing`` as the hall keeps it: refused as a Mix or a Material;
    then by the rule's own rows -- a job site, which a villager might take
    in place of its own workstation, a bed, which it would claim as its
    home, and a magma block, which burns it where it stands -- then held
    to the role ``course`` (:func:`.casing.keep`); then the last of the
    rule's rows, a full cube, which keeps a villager in and stands one."""
    _one_block(casing, "casing", _RULE)
    if casing is not None and isinstance(casing, (str, BlockState, tuple)):
        written = _written(casing)
        if _job_site(written):
            raise NBTError(f"{_RULE} refuses casing={written}: it is a job "
                           f"site, which a villager of the hall might take in "
                           f"place of its own stall's workstation")
        if "AbstractBedBlock" in classes_of(written.name):
            raise NBTError(f"{_RULE} refuses casing={written}: it is a bed, "
                           f"which a villager of the hall would claim as its "
                           f"home")
        if "MagmaBlock" in classes_of(written.name):
            raise NBTError(f"{_RULE} refuses casing={written}: it burns "
                           f"what stands on it, and each villager stands on "
                           f"the hall's floor")
    kept = keep(casing, _COURSE, rule=_RULE,
                stands="its villagers stand on and are walled in by")
    found = facts(kept.name, kept.properties)
    if found.sturdy != 0b111111 or tuple(found.collision) != FULL_FACES:
        raise NBTError(f"{_RULE} refuses casing={_written(casing)}: it is no "
                       f"full cube, and a stall's walls, roof and floor are "
                       f"full cubes, which keep a villager in and stand one")
    return kept


def _workstation(word: str, cell) -> Part:
    """The part of profession ``word``'s workstation at ``cell``, facing
    the aisle where it faces: a lectern with no book, a barrel with its lid
    up, a furnace of its kind, each empty, or the plain block
    ``Part.block`` writes."""
    block = JOB_SITES[word]
    if word == "librarian":
        return Part.lectern(cell, contents=Contents.empty(block),
                            reader="north")
    if word == "fisherman":
        return Part.barrel(cell, lid="up")
    if word in _FURNACES:
        return Part.furnace(cell, front="north", kind=_FURNACES[word])
    return Part.block(cell, BlockState(block, _PLAIN[word]))


def _key(cell) -> str:
    """The key the driver binds the villager a layout places in ``cell``
    to: its cell and kind."""
    return f"placed:{cell[0]},{cell[1]},{cell[2]}:{_VILLAGER}"


def _layout(words: tuple, casing: BlockState, villager: str,
            twin: int | None) -> tuple:
    """The parts and volume of :class:`TradingHall`'s table for ``words``,
    with stall ``twin``'s workstation moved into the aisle before it and
    its cell casing where ``twin`` is an index."""
    n = len(words)
    width = _PITCH * n + 1
    stalls = {_PITCH * i + 1: word for i, word in enumerate(words)}
    parts: list = []
    volume: dict = {}

    def course(cell):
        parts.append(Part.block(cell, casing, casing=_COURSE))

    for x in range(width):
        for z in range(4):
            course((x, -1, z))
        if x not in stalls:
            for z in (1, 2, 3):
                course((x, 0, z))
                course((x, 1, z))
        for z in (1, 2, 3):
            course((x, 2, z))
        volume[(x, 1, 0)] = "access"
    for i, (x, word) in enumerate(stalls.items()):
        parts += [Part.villager((x, 0, 2), type=villager),
                  Part.block((x, 1, 3), _LAMP)]
        course((x, 0, 3))
        volume[(x, 1, 1)] = "access"
        volume[(x, 1, 2)] = "access"
        if i == twin:
            course((x, 0, 1))
            parts.append(_workstation(word, (x, 0, 0)))
        else:
            parts.append(_workstation(word, (x, 0, 1)))
    moved = None if twin is None else _PITCH * twin + 1
    for x in range(width):
        if x != moved:
            volume[(x, 0, 0)] = "access"
    return parts, volume


class TradingHall:
    """A row of stalls one cell wide, each a villager walled in behind its
    workstation, the cell over the workstation open as its trading window:
    the catalog's "villager trading hall". Each villager is written
    unemployed and takes the profession of the one job site it can reach,
    its own stall's.

    ``professions`` is a sequence of words, one a stall, each one of the
    twelve :attr:`PROFESSIONS` (``JOB_SITES``' rows a part writes),
    :attr:`MOST`, 24, at most. ``casing`` names the block every casing
    cell is, an id, a :class:`~heaton_voxel.blocks.BlockState` or ``(name,
    properties)``, ``minecraft:stone`` unless said, kept as its canonical
    state less what a block update derives: every casing cell plays the
    role ``course``. ``type`` is the villagers' type, one of the seven the
    game gives a villager, by id or by bare name, plains unless said. The
    workstations and the glowstone are the mechanism's, never the
    caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=-1`` the floor course, which the machine
    writes. Stall ``i`` stands at ``x = 2 i + 1``:

    ========================  ===========================================
    cells                     what
    ========================  ===========================================
    ``(x, 0, 2)``             the villager, written unemployed
    ``(x, 1, 2)``             air over it, ``access``: a villager stands
                              two cells tall
    ``(x, 0, 1)``             its workstation, facing the aisle where it
                              faces
    ``(x, 1, 1)``             air, ``access``: the trading window
    ``(x, 0, 3)``             casing, the back wall
    ``(x, 1, 3)``             glowstone, the stall's light
    every even ``x``          casing over ``out`` 1 to 3 at ``up`` 0 and
                              1: the walls between stalls and at the ends
    ``up`` 2, ``out`` 1..3    the roof, casing, every ``x``
    ``up`` -1, ``out`` 0..3   the floor, casing, every ``x``
    ``out`` 0, ``up`` 0, 1    the aisle, ``access``, every ``x``
    ========================  ===========================================

    ``23 n + 13`` blocks -- 36, 59, 82 and 197 at 1, 2, 3 and 8 stalls --
    in a box ``2 n + 1`` across, 4 up from ``up=-1`` and 4 out.

    One hand port a stall, ``stall<i>``, at its workstation's cell, met
    from above through the window, its stand the aisle floor before it,
    ``(x, -1, 0)``; the walk to each starts at :attr:`DOORSTEP`, the ground
    one out of the aisle's west end. No net and no stroke. A hall of one
    profession declares its tiles -- step ``(2, 0, 0)``, the unit a stall
    and the wall east of it, the head the west wall -- and a hall of more
    than one declares none. It keeps a villager a stall, and the block
    entity of a lectern with no book, a barrel, a blast furnace and a
    smoker, each empty, where it holds one.

    **The twin** (:meth:`twin`) is the hall with its middle stall's
    workstation moved into the aisle before it, its old cell casing: 2.0
    from the villager and past a wall, so that villager never takes its
    profession. No check of what a villager reaches refuses it, since that
    is not judged statically; the writer's walk refuses it only because the
    moved stall's port keeps its stand on the aisle floor before its old
    cell, which the workstation moved into the aisle now stands on, so
    nobody can stand there. The probe walks nothing, so the game's run of
    it is not touched. It declares no tiles. Only the mixed three's twin is
    run (:meth:`cases`).

    **Proof.** On stone with plains villagers, ``run`` for the samples the
    game has run -- librarian rows of :attr:`ROWS`, the mixed three
    (:attr:`MIXED`) and the twelve (:attr:`TWELVE`) -- and ``tiled`` for a
    librarian row of any other length. Any other hall, casing or type at
    ``proof="static"``, whose result names what each villager offers and
    what comes for it not judged -- but for a hall holding a farmer or a
    leatherworker (:attr:`RUN_ONLY`), which the static checks refuse, the
    signal model having no rest rule for a composter or a cauldron, and a
    hall holding a librarian (:attr:`NO_NET`), which they refuse too, a
    lectern being a signal source in a hall that declares no net, so what
    it reaches is not judged. A librarian is therefore written only in a
    sample or, on stone with plains villagers, a librarian row at
    ``tiled``: not in another casing or type, nor beside another
    profession but as the mixed three or the twelve. So another casing or
    type is written, at ``proof="static"``, only for a hall of the nine
    other professions, and the twelve with its type or casing changed is
    refused: the group's owner question 5, which is the owner's to widen.
    No trade is run.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: ``professions`` that are a
    string or no sequence, or hold anything but text (a ``TypeError``); no
    stall, more than :attr:`MOST`, the cleric (naming the group's owner
    question 4), or a word that is none of the twelve (an ``NBTError``);
    a ``type`` the contents value refuses; and for ``casing``:
    ``FROM_PALETTE``, ``None``, a Mix, a Material or anything that is no
    block (a ``TypeError``); text that does not parse (the parser's
    ``ValueError``); a block, property or value the game does not have
    (``check_state``'s :class:`~heaton_voxel.craft.errors.IllegalBlock`);
    and, as an ``NBTError`` naming why, a job site -- any workstation or
    cauldron -- a bed, a magma block, a block that cannot play the role
    ``course`` (:func:`.casing.unfit`) or is no plain block, and a block
    that is no full cube.

    Immutable and hashable: equal to another when its professions, casing
    and type are. A copy is the value itself, and a pickle rebuilds it
    through its constructor.
    """

    #: The twelve professions a stall holds, by word.
    PROFESSIONS = _TWELVE
    #: The professions a hall is written with only as a sample the game
    #: has run: the static model has no rest rule for a composter or a
    #: cauldron.
    RUN_ONLY = _RUN_ONLY
    #: The professions a hall is written with only as a sample the game
    #: has run or, a row of them alone on stone with plains villagers, at
    #: ``tiled``: a lectern is a signal source, and the hall declares no
    #: net, so the static check leaves what it reaches not judged.
    NO_NET = _NO_NET
    #: The lengths of the librarian rows the catalog samples, which the
    #: game runs; any other length is ``tiled``.
    ROWS = (1, 2, 3, 8)
    #: The mixed hall the catalog samples, which ``night`` is asked of and
    #: whose twin is run.
    MIXED = ("librarian", "farmer", "fletcher")
    #: The hall of all twelve, one stall of each.
    TWELVE = _TWELVE
    #: Every hall the catalog samples, by its professions.
    SAMPLES = tuple(("librarian",) * n for n in ROWS) + (MIXED, _TWELVE)
    #: The most stalls a hall lays.
    MOST = _MOST
    #: The glowstone at the back of each stall: the mechanism's.
    LAMP = _LAMP
    #: The step from one stall to the next.
    STEP = (_PITCH, 0, 0)
    #: Where the walk to the stalls starts: the ground one out of the
    #: aisle's west end, local (across, up, out), designed facing south.
    DOORSTEP = (0, -1, -1)

    __slots__ = ("_professions", "_casing", "_type", "_memo")

    def __init__(self, professions, *, casing=_STONE,
                 type=_PLAINS):  # noqa: A002 -- the game's word
        set_ = object.__setattr__
        set_(self, "_professions", _words(professions))
        set_(self, "_casing", _kept_casing(casing))
        set_(self, "_type", _kept_type(type))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a TradingHall is immutable")

    def __delattr__(self, name):
        raise AttributeError("a TradingHall is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "TradingHall":
        return self

    def __deepcopy__(self, memo) -> "TradingHall":
        return self

    def __reduce__(self):
        return _rebuilt, (self._professions, self._casing, self._type)

    # -- what it is ----------------------------------------------------------

    @property
    def professions(self) -> tuple:
        """The stalls' professions, by word, stall 0's first."""
        return self._professions

    @property
    def count(self) -> int:
        """How many stalls."""
        return len(self._professions)

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def type(self) -> str:  # noqa: A003 -- the game's word
        """The villagers' type, its whole id."""
        return self._type

    @property
    def run_only(self) -> tuple:
        """The words of :attr:`RUN_ONLY` and :attr:`NO_NET` this hall
        holds, in its stalls' order, each once: what keeps it from
        ``proof="static"``, ``()`` where it holds none of them."""
        found = []
        for word in self._professions:
            if word in _HELD_BY and word not in found:
                found.append(word)
        return tuple(found)

    @property
    def stalls(self) -> tuple:
        """Each villager's cell, local, stall 0's first."""
        return tuple((_PITCH * i + 1, 0, 2) for i in range(self.count))

    @property
    def workstations(self) -> tuple:
        """Each workstation's cell, local, stall 0's first."""
        return tuple((_PITCH * i + 1, 0, 1) for i in range(self.count))

    @property
    def windows(self) -> tuple:
        """Each trading window's cell, local, stall 0's first."""
        return tuple((_PITCH * i + 1, 1, 1) for i in range(self.count))

    @property
    def stands(self) -> tuple:
        """Each stall's stand, the aisle floor before it, local, stall 0's
        first."""
        return tuple((_PITCH * i + 1, -1, 0) for i in range(self.count))

    @property
    def lamps(self) -> tuple:
        """Each stall's glowstone, local, stall 0's first."""
        return tuple((_PITCH * i + 1, 1, 3) for i in range(self.count))

    @property
    def aisle(self) -> tuple:
        """The aisle's two corners, local, ``((0, 0, 0), (2 n, 1, 0))``:
        its two levels the length of the hall."""
        return ((0, 0, 0), (_PITCH * self.count, 1, 0))

    @property
    def middle(self) -> int:
        """The stall the twin moves the workstation of, ``count // 2``."""
        return self.count // 2

    def _key(self) -> tuple:
        casing = self._casing
        return (self._professions, casing.name,
                tuple(sorted(casing.properties.items())), self._type)

    def __eq__(self, other) -> bool:
        if not isinstance(other, TradingHall):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((TradingHall, self._key()))

    def __repr__(self) -> str:
        return (f"<TradingHall professions={self._professions!r} "
                f"casing={self._casing} type={self._type}>")

    # -- its circuits --------------------------------------------------------

    def _made(self, name: str, twin: int | None) -> Circuit:
        """The layout of :class:`TradingHall`'s docstring, stall ``twin``'s
        workstation in the aisle where ``twin`` is an index, with its tiles
        where it holds one profession and is no twin."""
        parts, volume = _layout(self._professions, self._casing,
                                self._type, twin)
        n = self.count
        ports = [Port(f"stall{i}", work, "up", HAND, stand=stand)
                 for i, (work, stand) in enumerate(zip(self.workstations,
                                                       self.stands))]
        tiles = None
        if twin is None and len(set(self._professions)) == 1:
            cells = {part.at for part in parts} | set(volume)
            unit = tuple(sorted(c for c in cells if c[0] in (1, 2)))
            tiles = Tiles(n, self.STEP, unit)
        return Circuit(parts, name=name, ports=ports, volume=volume,
                       tiles=tiles)

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def circuit(self) -> Circuit:
        """The hall, unplaced, named ``"trading hall"``: what a session
        places and what the game runs (:meth:`cases`). It declares its tiles
        where it holds one profession."""
        return self._memoized("circuit", lambda: self._made(_NAME, None))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"trading hall, its
        middle workstation in the aisle"``: the middle stall's
        (:attr:`middle`) workstation moved to the aisle before it, its old
        cell casing. It declares no tiles."""
        return self._memoized("twin",
                              lambda: self._made(_TWIN_NAME, self.middle))

    # -- what the game is asked ----------------------------------------------

    def _reads(self, label: str) -> list:
        """One ``Present`` a stall, named ``<label>_<i>``: exactly one
        villager whose box meets its cell and the cell over it, the one the
        layout placed there, holding its stall's profession."""
        steps = []
        for i, (cell, word) in enumerate(zip(self.stalls,
                                             self._professions)):
            head = (cell[0], cell[1] + 1, cell[2])
            steps.append(Present(
                _VILLAGER, cell, head,
                {"key": _key(cell),
                 "nbt": {_PROFESSION: profession_id(word)}},
                count=1, name=f"{label}_{i}"))
        return steps

    def _aisle_empty(self) -> Present:
        return Present(_VILLAGER, *self.aisle, count=0, name="none_out")

    def scenarios(self) -> tuple:
        """What the game is asked of the hall, in the cells of the unturned
        circuit -- the probe maps them through each frame: ``(stays,)``,
        and for the mixed three (:attr:`MIXED`) ``(stays, night)``.

        ``stays``: ``Snapshot("rest")``, a ``Wake()`` and
        ``Unchanged("rest")``; ``Wait(400)``; for each stall a
        ``Present`` of exactly one villager in its cell and the cell over
        it, the one the layout placed there, holding its stall's profession
        (``claims_<i>``); ``Wait(600)`` and the same again
        (``stays_<i>``); no villager in the aisle's two levels
        (``none_out``); and ``Unchanged("rest", name="as_written")``. Each
        read is at a fixed tick after a wait, never by a window: when a
        villager claims its job site is chance, and a fixed read keeps one
        trace a case.

        ``night``, under ``Plan(environment="turning")``: ``SetTime(12000)``
        as step 0, then the same rest, and the stalls read at 400, 7,000,
        13,000, 20,000 and 26,000 ticks (``t<ticks>_<i>``) -- through a
        night and a day -- then ``none_out`` and ``as_written``."""
        found = (_stays(self),)
        if self._professions == self.MIXED:
            found += (_night(self),)
        return found

    def twin_scenarios(self) -> tuple:
        """What the game asks the twin, ``(stays,)``: :meth:`scenarios`'
        ``stays``, which it fails at ``claims_<middle>``, its middle
        villager never taking its profession."""
        return (_stays(self),)

    def _case_id(self) -> str:
        words = self._professions
        if words == self.MIXED:
            label = "mixed"
        elif words == _TWELVE:
            label = "twelve"
        elif len(set(words)) == 1:
            label = f"{words[0]}_{len(words)}"
        else:
            label = "_".join(words)
        found = f"trading_hall_{label}"
        bare = self._type.split(":", 1)[1]
        return found if bare == _PLAINS else f"{found}_{bare}"

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``trading_hall_<label>``, which must pass in every frame -- the
        label ``librarian_<n>`` for a row, ``mixed`` and ``twelve`` -- and,
        for the mixed three only, ``trading_hall_mixed_twin``, its twin,
        asked :meth:`twin_scenarios`, which must fail."""
        case_id = self._case_id()
        found = ((case_id, self.circuit(), self.scenarios(), "pass"),)
        if self._professions == self.MIXED:
            found += ((f"{case_id}_twin", self.twin(), self.twin_scenarios(),
                       "fail"),)
        return found

    def describe(self) -> str:
        """What the hall asks of whoever keeps it, one sentence a line:
        how it is worked, what a villager keeps, what comes for it, what
        it is proven by, and why a librarian, a farmer or a leatherworker
        is written only as the game has run it."""
        n = self.count
        stalls = "1 stall" if n == 1 else f"{n} stalls"
        lines = [
            f"A trading hall of {stalls}: walk the aisle and trade through "
            f"the window over each workstation; each villager is written "
            f"unemployed and takes its stall's profession within seconds of "
            f"the chunk loading, its own workstation being the one job site "
            f"its path reaches.",
            "Until its first trade a villager whose workstation is broken "
            "forgets its job, which is how its trades are rolled again; "
            "after it, it keeps the job.",
            "A hall is a village to the game: its claimed job sites make "
            "one, so light the ground round it and expect a zombie siege or "
            "a raid as at any village.",
            "A baby zombie is under a block tall and fits through a trading "
            "window: nothing here keeps one out of a stall, and a fence or "
            "a door at the aisle's ends is the owner's to add.",
            "There are no beds, so no golem and no children: a golem needs a "
            "villager that has slept.",
            "No trade is run: what a villager offers is not judged, and the "
            "test server runs with trade_rebalance on where a vanilla world "
            "has it off.",
            "On stone with plains villagers the game has run librarian rows "
            "of 1, 2, 3 and 8, the mixed three and the twelve, and a "
            "librarian row of another length is written at tiled; any other "
            "hall, casing or type is written at proof='static', unless it "
            "holds a librarian, a farmer or a leatherworker.",
        ]
        held = self.run_only
        if "librarian" in held:
            lines.append(
                "This hall holds a librarian's lectern: a lectern is a "
                "signal source and the hall declares no net, so the static "
                "check leaves what it reaches not judged and the writer "
                "refuses it at proof='static'; a librarian is written only "
                "in one of the samples the game has run, or in a librarian "
                "row on stone with plains villagers at tiled.")
            lines.append(
                "So in another casing, or with villagers of another type, "
                "this hall is written by no proof: another casing or type is "
                "written at proof='static' only for a hall of the nine other "
                "professions, and widening it is the owner's (the group's "
                "owner question 5).")
        rest = tuple(word for word in held if word in _RUN_ONLY)
        if rest:
            said = " and ".join(_HELD_BY[word] for word in rest)
            either = "either block" if len(rest) > 1 else "it"
            lines.append(
                f"This hall holds {said}: the static signal model has no "
                f"rest rule for {either}, so the writer refuses it at "
                f"proof='static' as not judged, and it is written only as "
                f"one of the samples the game has run, the mixed three or "
                f"the twelve.")
        if not held:
            lines.append(
                "A hall holding a farmer's composter or a leatherworker's "
                "cauldron is written only as one of the samples the game "
                "has run, the mixed three or the twelve: the static signal "
                "model has no rest rule for either block; and one holding "
                "a librarian's lectern only as a sample or a librarian row "
                "at tiled: a lectern is a signal source, and the hall "
                "declares no net.")
        lines.append("No cleric: no part writes a brewing stand, its "
                     "workstation.")
        return "\n".join(lines)

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The hall stood on the ground block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, its floor course at ``y``, stall
        0's villager at ``(x + 1, y + 1, z + 2)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The hall placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the aisle's west end:
        ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


def _rest() -> list:
    return [Snapshot("rest"), Wake(), Unchanged("rest")]


def _stays(hall: TradingHall) -> Scenario:
    """TradingHall's ``stays`` for ``hall``, built once a value."""
    return _stays_of(hall._professions)


@lru_cache(maxsize=None)
def _stays_of(words: tuple) -> Scenario:
    hall = TradingHall(words)
    steps = _rest() + [Wait(_FIRST)]
    steps += hall._reads("claims")
    steps += [Wait(_STAY)]
    steps += hall._reads("stays")
    steps += [hall._aisle_empty(), Unchanged("rest", name="as_written")]
    return Scenario("stays", tuple(steps))


def _night(hall: TradingHall) -> Scenario:
    """TradingHall's ``night`` for ``hall``, built once a value."""
    return _night_of(hall._professions)


@lru_cache(maxsize=None)
def _night_of(words: tuple) -> Scenario:
    hall = TradingHall(words)
    steps = [SetTime(_DUSK)] + _rest()
    now = 0
    for mark in _MARKS:
        steps.append(Wait(mark - now))
        now = mark
        steps += hall._reads(f"t{mark}")
    steps += [hall._aisle_empty(), Unchanged("rest", name="as_written")]
    return Scenario("night", tuple(steps), Plan(environment="turning"))


def _rebuilt(professions, casing, type_) -> TradingHall:
    """A hall rebuilt through its constructor, which is how one
    unpickles."""
    return TradingHall(professions, casing=casing, type=type_)
