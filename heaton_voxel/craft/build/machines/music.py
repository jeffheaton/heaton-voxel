"""Music: a tune played by note blocks standing in one line of repeaters,
family ``notes``.

Each rule here is a value, as every machine rule is: named by the materials
it asks for, it gives the :class:`~.circuit.Circuit` it lays, the twin
built to fail beside it, and the scenario the game's test server is asked,
so the probe (``tools/probe_machines.py --rule NoteSequencer``) and the
writer (``Builder.machine``) read one description. One rule stands here,
:class:`NoteSequencer`, which answers the catalog's request "note block
music", with the values its tune is written in, :class:`Beat` and
:class:`Note`, and :data:`INSTRUMENTS`, the block that gives each
instrument.

**Where the design came from.** Note blocks along a repeater line are the
common practice of anyone who has played a tune in the game; this layout is
the later track's group 8 design's (``later/group8/DESIGN.md`` 4.1), drawn
from the game's own ``NoteBlock``, ``RepeaterBlock`` and ``LeverBlock``
(javap 26.4) and run in its ``lines`` prototype of 2026-12-11. No grid was
consulted. Every note block *is* a block of the line (:mod:`.sequence`):
the repeater before it powers it strongly, so it plays, the note blocks
beside it read it in the same tick, and the repeater after it carries the
line on.

**What a note block does** (``NoteBlock``, javap 26.4). At a neighbor
update it reads ``hasNeighborSignal``; where that is not its ``powered``, a
rising signal plays its note and both write ``powered`` in that tick with
no tick scheduled. It sounds only where the cell over it is air (or a head
stands there, which no rule here lays), so the rule keeps that cell
``clear``. Its ``instrument`` is set by a shape update from below: the
block under it gives it (:data:`INSTRUMENTS`), and a note block stored with
another instrument is corrected at the bench's wake (the ``lines`` run's
wrong-instrument case, a wake of 1), which the static model calls a fault
at rest and the writer refuses.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from functools import lru_cache
from types import MappingProxyType
from typing import NamedTuple

from ....blocks import BlockState
from ....nbt import NBTError
from ...blockinfo import falls
from .circuit import HAND, Circuit, Net, Port
from .parts import Part
from .scenario import Expect, Scenario, Snapshot, Unchanged, Use, Wait, Wake
from .sequence import DOORSTEP, LEVER, MOST_STATIONS, STAND, kept_casing, spine

__all__ = ["Beat", "INSTRUMENTS", "Note", "NoteSequencer"]

#: The rule's name, as its refusals say it.
_RULE = "NoteSequencer"

#: The circuit's name.
_NAME = "note sequencer"

#: The casing role of the block under a station's instrument block where
#: that one falls (``casing.ROLES``).
_COURSE = "course"

#: One block for each instrument a block under a note block gives it, in
#: the order the game's registry lists a note block's ``instrument``
#: values, each the block the rule lays under a note of that instrument:
#: every one a block that gives its own name by ``block_facts.instrument_of``,
#: does not work above a note block, and takes no random tick -- so copper
#: is waxed, since copper that is not weathers into the next trumpet. Soul
#: sand, cow_bell's only block, is the one that is no full cube, 14/16
#: high, which ``NoteBlock.setInstrument`` reads all the same; sand falls,
#: so the rule lays a casing block under it. The mob heads' seven
#: instruments are not here: a head sounds from over a note block, the cell
#: the rule keeps clear.
INSTRUMENTS = MappingProxyType({
    "banjo": "minecraft:hay_block",
    "basedrum": "minecraft:stone",
    "bass": "minecraft:oak_planks",
    "bell": "minecraft:gold_block",
    "bit": "minecraft:emerald_block",
    "chime": "minecraft:packed_ice",
    "cow_bell": "minecraft:soul_sand",
    "didgeridoo": "minecraft:pumpkin",
    "flute": "minecraft:clay",
    "guitar": "minecraft:white_wool",
    "harp": "minecraft:dirt",
    "hat": "minecraft:glass",
    "iron_xylophone": "minecraft:iron_block",
    "pling": "minecraft:glowstone",
    "snare": "minecraft:sand",
    "trumpet": "minecraft:waxed_copper_block",
    "trumpet_exposed": "minecraft:waxed_exposed_copper",
    "trumpet_oxidized": "minecraft:waxed_oxidized_copper",
    "trumpet_weathered": "minecraft:waxed_weathered_copper",
    "xylophone": "minecraft:bone_block",
})

#: A note block's pitches, its ``note``: two octaves of semitones.
_PITCHES = range(25)

#: The beat whose repeater the twin turns round, where the tune has one;
#: a shorter tune's twin turns its last beat's.
_TWIN_BEAT = 4

#: The ticks the scenario waits once every note has played, before the
#: lever is pushed back.
_HOLD = 10


class Note(NamedTuple):
    """One note: ``pitch``, 0 to 24 -- a note block's ``note``, two
    octaves of semitones from F sharp -- and ``instrument``, a name of
    :data:`INSTRUMENTS`. A value with nothing checked; a
    :class:`NoteSequencer` holds every note of its tune as it is made."""

    pitch: int
    instrument: str


class Beat(NamedTuple):
    """One beat of a tune: ``after``, the redstone ticks since the beat
    before (since the lever, for the first), 1 or more, a redstone tick
    being two game ticks; and ``notes``, one to three :class:`Note` played
    together. A value with nothing checked; a :class:`NoteSequencer` holds
    every beat of its tune as it is made."""

    after: int
    notes: tuple


def _note(value, beat: int, n: int) -> Note:
    """``value``, a :class:`Note` or ``(pitch, instrument)`` -- a tuple or
    a list of two, as a tune read from JSON holds it -- as the rule keeps
    it, or the refusal naming beat ``beat``'s note ``n``."""
    what = f"{_RULE}'s beat {beat}, note {n}"
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise TypeError(f"{what} is a Note(pitch, instrument), not "
                        f"{value!r}")
    pitch, instrument = value
    if isinstance(pitch, bool) or not isinstance(pitch, int):
        raise TypeError(f"{what}: its pitch is a whole number, 0 to 24, not "
                        f"{pitch!r}")
    if pitch not in _PITCHES:
        raise NBTError(f"{what}: its pitch is a note block's note, 0 to 24 "
                       f"-- two octaves of semitones -- not {pitch}")
    if not isinstance(instrument, str):
        raise TypeError(f"{what}: its instrument is a name of INSTRUMENTS, "
                        f"not {instrument!r}")
    if instrument not in INSTRUMENTS:
        raise NBTError(f"{what}: its instrument is one a block under a note "
                       f"block gives it -- {', '.join(INSTRUMENTS)} -- not "
                       f"{instrument!r}; a mob head's sounds only from over "
                       f"the note block, a cell the rule keeps clear")
    return Note(pitch, instrument)


def _beat(value, beat: int) -> Beat:
    """``value``, a :class:`Beat` or ``(after, notes)`` -- a tuple or a
    list of two, as a tune read from JSON holds it -- as the rule keeps it,
    or the refusal naming beat ``beat``."""
    what = f"{_RULE}'s beat {beat}"
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise TypeError(f"{what} is a Beat(after, notes), not {value!r}")
    after, notes = value
    if isinstance(after, bool) or not isinstance(after, int):
        raise TypeError(f"{what}: its after is a whole number of redstone "
                        f"ticks since the beat before, not {after!r}")
    if after < 1:
        raise NBTError(f"{what}: its after is 1 redstone tick or more -- "
                       f"each beat stands behind a repeater of its own -- "
                       f"not {after}")
    if isinstance(notes, (str, bytes)) or not isinstance(notes, (tuple,
                                                                 list)):
        raise TypeError(f"{what}: its notes are a tuple of one to "
                        f"{MOST_STATIONS} Notes, not {notes!r}")
    if not 1 <= len(notes) <= MOST_STATIONS:
        raise NBTError(f"{what} plays 1 to {MOST_STATIONS} notes -- one in "
                       f"the line and one each side -- not {len(notes)}")
    return Beat(after, tuple(_note(note, beat, n)
                             for n, note in enumerate(notes)))


def _tune(tune) -> tuple:
    """``tune`` as the rule keeps it, a tuple of :class:`Beat`, or the
    refusal."""
    if isinstance(tune, (str, bytes)) or not isinstance(tune, (tuple, list)):
        raise TypeError(f"{_RULE}'s tune is a tuple of Beat(after, notes), "
                        f"not {tune!r}")
    if not tune:
        raise NBTError(f"{_RULE}'s tune has one beat or more, and this one "
                       f"has none")
    return tuple(_beat(beat, k) for k, beat in enumerate(tune))


class NoteSequencer:
    """A floor lever and one line of repeaters in which every note block is
    a block of the line, up to three notes a beat, each over the block that
    gives its instrument: pull the lever and the tune plays once, push it
    back and it re-arms in silence. The catalog's "note block music".

    ``tune`` is a sequence of :class:`Beat` (or ``(after, notes)`` pairs),
    each ``after`` redstone ticks behind the one before and playing one to
    three :class:`Note` (or ``(pitch, instrument)`` pairs), a pair a tuple
    or a list of two, so a tune read from JSON is taken; each instrument
    a name of :data:`INSTRUMENTS`. ``casing`` names the block under the
    lever and every repeater, an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    ``minecraft:stone`` unless said, kept as its canonical state less what
    a block update derives. Every casing cell plays the role ``course``,
    and the casing is held to the role ``line`` besides, since the lever
    and the repeaters stand on it. The note blocks and the blocks under
    them are the tune's, never the caller's.

    **The layout**, local ``(across, up, out)`` designed facing south --
    across +x, out +z -- with ``up=0`` the feet cell and ``up=-1`` the
    floor course the machine writes: the spine of :mod:`.sequence`, the
    lever at ``(0, 0, 0)`` and the line running along across, each beat's
    repeaters then its stations. A station is a note block at up 0, its
    pitch and instrument the note's, written unpowered; under it at up -1
    the instrument's block of :data:`INSTRUMENTS`; and where that block
    falls (sand, the snare's), casing under it at up -2. The cell over
    every note block is ``clear``. A beat's first note stands in the line,
    its second at out +1 and its third at out -1.

    One port, ``start``, the lever, worked by hand from the west, the
    player standing on :data:`.sequence.STAND`. One net, ``start``, the
    lever to every note block, which the static model judges: every cell
    is a family it knows, so any tune is writable at ``proof="static"``.
    No stroke, no block entity. No dust, no piston: one copy an
    execution, every site.

    **When each note plays.** Beat ``k`` plays ``T_k = 2 x (after_0 + ...
    + after_k)`` game ticks after the pull (:attr:`ticks`), its side notes
    in the same tick, and its note blocks fall unpowered ``T_k`` after the
    push back, silently. That is the bytecode's arithmetic, which the
    ``lines`` prototype measured exactly; the game runs the sample alone.

    **The twin** (:meth:`twin`) is the line with the repeater right before
    beat 4 turned round (a tune of fewer beats: its last beat's): that beat
    and every one after it never play. The static check refuses it as a
    net no lever reaches.

    **Proof.** :attr:`SAMPLE` is ``run`` where the game ran it. Any other
    tune is ``static``: ``proof="static"`` writes it, leaving out that no
    tick is counted and nothing here hears a note.

    **What a sculk sensor hears.** A note block that plays sends
    ``GameEvent.NOTE_BLOCK_PLAY`` (``NoteBlock.playNote``, javap 26.4),
    which a sculk sensor hears within 8 blocks, a calibrated one within
    16. The writer's sensor rule counts the lever and no note block
    (``standing._HEARD``), as it counts no trapdoor, so a sensor in
    hearing of a note and out of hearing of the lever is not found;
    :meth:`describe` says so.

    :meth:`circuit` and :meth:`twin` are unplaced circuits, built once a
    value; :meth:`at` and :meth:`turned` place the first.

    Refused as it is made, with nothing read: a ``tune`` that is no
    sequence, a beat or a note that is no pair, an ``after`` or a pitch
    that is no whole number or an instrument that is no text (a
    ``TypeError``); no beats, an ``after`` under 1, a beat of no notes or
    more than three, a pitch outside 0 to 24, or an instrument not in
    :data:`INSTRUMENTS`, a mob head's among them (an ``NBTError`` naming
    the beat and the note). For ``casing``: ``FROM_PALETTE``, ``None``, a
    Mix, a Material or anything that is no block (a ``TypeError``); text
    that does not parse (the parser's ``ValueError``); a block, property
    or value the game does not have (``check_state``'s
    :class:`~heaton_voxel.craft.errors.IllegalBlock`); and, as an
    ``NBTError`` naming why, a casing that cannot play the role ``line``
    or ``course`` (:func:`.casing.unfit`) or is no plain block.

    Immutable and hashable: equal to another when its tune and casing are.
    A copy is the value itself, and a pickle rebuilds it through its
    constructor.
    """

    #: The tune the game runs: eight beats, ``after`` 1, 2, 4, 3, 6, 1, 8
    #: and 5, so they play at 2, 6, 14, 20, 32, 34, 50 and 60 game ticks; a
    #: chord of two at beat 3 and of three at beat 7; harp, bass, basedrum,
    #: bell, snare and pling. Eleven repeaters, a line 20 long and 3 wide,
    #: three seconds. An original figure, not a known tune.
    SAMPLE = (
        Beat(1, (Note(6, "harp"),)),
        Beat(2, (Note(10, "bass"),)),
        Beat(4, (Note(1, "basedrum"),)),
        Beat(3, (Note(13, "bell"), Note(18, "harp"))),
        Beat(6, (Note(4, "snare"),)),
        Beat(1, (Note(20, "pling"),)),
        Beat(8, (Note(8, "bass"),)),
        Beat(5, (Note(6, "harp"), Note(13, "bell"), Note(18, "pling"))),
    )
    #: The lever, the port ``start``.
    LEVER = LEVER
    #: The floor block a player stands on to work the lever.
    STAND = STAND
    #: A floor block a session may walk from to the stand.
    DOORSTEP = DOORSTEP
    #: The beat whose repeater the twin turns round.
    TWIN_BEAT = _TWIN_BEAT

    __slots__ = ("_tune", "_casing", "_memo")

    def __init__(self, tune, *, casing="minecraft:stone"):
        set_ = object.__setattr__
        set_(self, "_tune", _tune(tune))
        set_(self, "_casing", kept_casing(casing, _RULE))
        set_(self, "_memo", {})

    def __setattr__(self, name, value):
        raise AttributeError("a NoteSequencer is immutable")

    def __delattr__(self, name):
        raise AttributeError("a NoteSequencer is immutable")

    # A value copies as itself, and pickles through its constructor: the
    # default slot-by-slot rebuild would go through __setattr__, and the
    # memo of circuits is a cache, not part of the value.
    def __copy__(self) -> "NoteSequencer":
        return self

    def __deepcopy__(self, memo) -> "NoteSequencer":
        return self

    def __reduce__(self):
        return _rebuilt, (self._tune, self._casing)

    # -- what it is ----------------------------------------------------------

    @property
    def tune(self) -> tuple:
        """The tune, a tuple of :class:`Beat`, each holding a tuple of
        :class:`Note`."""
        return self._tune

    @property
    def casing(self) -> BlockState:
        """The casing block: its canonical state less the properties a
        block update derives."""
        return self._casing

    @property
    def ticks(self) -> tuple:
        """The game tick each beat plays at, counted from the pull, and
        falls silent at, counted from the push back."""
        return self._spine().ticks

    @property
    def notes(self) -> tuple:
        """Each beat's note blocks, local, beat 0's first: the one in the
        line, then out +1, then out -1."""
        return self._spine().stations

    @property
    def twin_beat(self) -> int:
        """The beat whose repeater the twin turns round: beat 4, or the
        last beat of a shorter tune."""
        return min(_TWIN_BEAT, len(self._tune) - 1)

    def _key(self) -> tuple:
        casing = self._casing
        return (self._tune, casing.name,
                tuple(sorted(casing.properties.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, NoteSequencer):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((NoteSequencer, self._key()))

    def __repr__(self) -> str:
        return (f"<NoteSequencer beats={len(self._tune)} "
                f"casing={self._casing}>")

    # -- its circuits --------------------------------------------------------

    def _memoized(self, key: str, make):
        found = self._memo.get(key)
        if found is None:
            found = self._memo[key] = make()
        return found

    def _spine(self, turned=None):
        return self._memoized(("spine", turned), lambda: spine(
            [beat.after for beat in self._tune],
            [len(beat.notes) for beat in self._tune],
            self._casing, turned=turned))

    def _made(self, name: str, turned) -> Circuit:
        """The layout of :class:`NoteSequencer`'s docstring, the repeater
        right before beat ``turned`` turned round where it is not None."""
        laid = self._spine(turned)
        parts = list(laid.parts)
        volume = {}
        for beat, cells in zip(self._tune, laid.stations):
            for note, cell in zip(beat.notes, cells):
                x, _, z = cell
                under = INSTRUMENTS[note.instrument]
                parts += [Part.note(cell, pitch=note.pitch,
                                    instrument=note.instrument),
                          Part.block((x, -1, z), under)]
                if falls(under):
                    parts.append(Part.block((x, -2, z), self._casing,
                                            casing=_COURSE))
                volume[(x, 1, z)] = "clear"
        sinks = tuple(cell for cells in laid.stations for cell in cells)
        return Circuit(
            parts, name=name,
            ports=[Port("start", LEVER, "west", HAND, stand=STAND)],
            nets=[Net("start", (LEVER,), sinks)],
            volume=volume)

    def circuit(self) -> Circuit:
        """The sequencer, unplaced, named ``"note sequencer"``: what a
        session places and, for :attr:`SAMPLE`, what the game runs
        (:meth:`cases`)."""
        return self._memoized("circuit", lambda: self._made(_NAME, None))

    def twin(self) -> Circuit:
        """The twin built to fail, unplaced, named ``"note sequencer, the
        repeater before beat 4 turned round"`` (the beat :attr:`twin_beat`
        names): the same parts with that one repeater's signal leaving
        west, so that beat and every one after it never play."""
        beat = self.twin_beat
        return self._memoized("twin", lambda: self._made(
            f"{_NAME}, the repeater before beat {beat} turned round", beat))

    # -- what the game is asked ----------------------------------------------

    def measures(self) -> dict:
        """What :meth:`scenarios` measures exactly, ``{scenario: {name:
        ticks}}``: each beat's ``beat_<k>``, the tick its note in the line
        is powered after the pull, and ``off_<k>``, the tick it is
        unpowered after the push back, both ``T_k``."""
        found = {}
        for k, tick in enumerate(self.ticks):
            found[f"beat_{k}"] = tick
        for k, tick in enumerate(self.ticks):
            found[f"off_{k}"] = tick
        return {"play": found}

    def scenarios(self) -> tuple:
        """What the game is asked of it, ``(play,)``, in the cells of the
        unturned circuit -- the probe maps them through each frame. Every
        tick below counts from the use of the lever before it:

        1. ``Snapshot("rest")``, then a ``Wake()``, which holds only when no
           cell of the box changes, and ``Unchanged("rest")``;
        2. the lever is used; for each beat in order, its note in the line
           unpowered, then powered by ``T_k`` (``beat_<k>``), and its side
           notes powered at once;
        3. a ``Wait(10)``, and the lever used again; for each beat in order,
           its note in the line unpowered by ``T_k`` (``off_<k>``), and its
           side notes unpowered at once;
        4. every cell of the box as it was at rest (``Unchanged("rest",
           name="restored")``).

        No step needs a player, the sky or a dimension."""
        return (_play(self.ticks, self.notes),)

    def cases(self) -> tuple:
        """What ``tools/probe_machines.py`` runs for this rule, each
        ``(case id, unplaced circuit, scenarios, expect)``:
        ``note_sequencer``, which must pass in every frame, and
        ``note_sequencer_twin``, its twin, asked the same, which must fail
        at ``beat_<twin beat>``. The catalog samples :attr:`SAMPLE`
        alone."""
        scenarios = self.scenarios()
        return (("note_sequencer", self.circuit(), scenarios, "pass"),
                ("note_sequencer_twin", self.twin(), scenarios, "fail"))

    def describe(self) -> str:
        """What the sequencer asks of whoever plays it, one sentence a
        line: how it is played, how long it lasts, what silences it, what
        retuning by hand does, and what it is proven by."""
        n = len(self._tune)
        beats = "1 beat" if n == 1 else f"{n} beats"
        last = self.ticks[-1]
        count = sum(len(beat.notes) for beat in self._tune)
        notes = "1 note block" if count == 1 else f"{count} note blocks"
        return "\n".join((
            f"A note sequencer of {beats} and {notes}: pull "
            f"the lever (start) and the tune plays once, its last beat "
            f"{last} game ticks ({last / 20:g} s) after the pull; push it "
            f"back and the note blocks fall silent one by one, playing "
            f"nothing, ready for the next pull.",
            "Keep the cell over every note block empty: anything standing "
            "there silences it.",
            "Each note's instrument is the block under its note block: "
            "break or swap that block and the note changes instrument.",
            "Retuning a note block by hand (using it) makes it another "
            "tune than the one written, and verify() names it.",
            "Anything else that powers a note block or a repeater of the "
            "line plays it too.",
            "A sculk sensor within 8 blocks of a note block (16 for a "
            "calibrated one) hears it play and answers with a signal of "
            "its own, and the writer's sensor rule counts the lever and no "
            "note block, so it will not find one: keep sensors out of that "
            "reach.",
            "The sample tune is written at run, where a verdict of the "
            "game covers it; any other tune is written at "
            "proof='static', on the static signal model alone: no tick is "
            "counted there, and nothing here hears a note.",
        ))

    # -- placing it ----------------------------------------------------------

    def at(self, x: int, y: int, z: int) -> Circuit:
        """The sequencer stood on the floor block ``(x, y, z)``, unturned:
        ``self.circuit().at(x, y, z)``, the lever at ``(x, y + 1, z)``."""
        return self.circuit().at(x, y, z)

    def turned(self, frame) -> Circuit:
        """The sequencer placed by ``frame``, a
        :class:`~heaton_voxel.craft.geometry.Frame` whose origin is the
        floor block under the lever: ``self.circuit().turned(frame)``."""
        return self.circuit().turned(frame)


@lru_cache(maxsize=None)
def _play(ticks: tuple, notes: tuple) -> Scenario:
    """NoteSequencer's ``play`` (:meth:`NoteSequencer.scenarios`) for beats
    playing at ``ticks`` in the note blocks ``notes``, built once a
    line."""
    off, on = {"powered": "false"}, {"powered": "true"}
    steps = [Snapshot("rest"), Wake(), Unchanged("rest"), Use(LEVER)]
    for k, (tick, cells) in enumerate(zip(ticks, notes)):
        steps += [Expect(cells[0], off),
                  Expect(cells[0], on, within=tick, name=f"beat_{k}")]
        steps += [Expect(cell, on) for cell in cells[1:]]
    steps += [Wait(_HOLD), Use(LEVER)]
    for k, (tick, cells) in enumerate(zip(ticks, notes)):
        steps.append(Expect(cells[0], off, within=tick, name=f"off_{k}"))
        steps += [Expect(cell, off) for cell in cells[1:]]
    steps.append(Unchanged("rest", name="restored"))
    return Scenario("play", tuple(steps))


def _rebuilt(tune, casing) -> NoteSequencer:
    """A sequencer rebuilt through its constructor, which is how one
    unpickles."""
    return NoteSequencer(tune, casing=casing)
