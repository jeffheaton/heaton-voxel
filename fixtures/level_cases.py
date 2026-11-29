"""The questions the level stage asks, the one adapter to the model, and the
fixture read back.

``fixtures/level_stage.json`` is what ``tools/probe_level.py`` vendors: a
committed sample of the cases it put to the game's own piston code --
``PistonBaseBlock.isPushable``, ``PistonStructureResolver``, a piston's
quasi-power and its update, a piston arm's -- each with the game's
answers, which the model (:mod:`heaton_voxel.craft.motion` and
:mod:`heaton_voxel.craft.redstone`) must give token for token.

A question is a token, as in :mod:`fixtures.redstone_cases`: a kind, its
arguments joined by ``:``, and optionally ``@x,y,z``. :data:`KINDS` is that
module's and three more:

* ``push:<dir>:<0|1>:<facing>`` -- ``isPushable`` of the state at the cell,
  pushed toward ``dir``, breaking it allowed (``1``) or not, by a piston
  facing ``facing``: ``0`` or ``1``;
* ``resolve:<facing>:<e|r>`` -- ``PistonStructureResolver`` for a piston at
  the cell facing ``facing``, extending or retracting: ``<0|1>|<pushed>|
  <destroyed>``, whether ``resolve()`` held and then both of its lists, each
  its cells ``x,y,z`` joined by ``;`` in the game's own order, given whether
  or not it held, so a structure that does not resolve is held to where it
  stopped (``1|1,0,0;2,0,0|`` pushes two and breaks none, ``1||1,0,0`` breaks
  one, ``0||`` fails at its start);
* ``quasi:<facing>`` -- the piston's private ``getNeighborSignal``: ``0`` or
  ``1``.

An update (``shape``, ``neighbor``) of a piston records the block event its
``checkIfExtend`` sends as the action ``event:<type>:<dir>``, ``type`` 0 to
extend, 1 to contract and 2 to contract where the cell two ahead is a
moving piston still extending (or one ticked this game tick), and ``dir``
the direction's name; the model's
``("event", type, facing)`` is rendered so by
``fixtures.redstone_cases``, which answers every question but the three
above, the piston's and the arm's updates and ``survives`` among them.

The world a case is asked in is a :class:`World`: its floor, its top and
its border, which :func:`view_of` states to the view, as ``isPushable``
reads them of its level (javap, 26.3, ``PistonBaseBlock.isPushable`` 0-83).

Kept apart from ``fixtures/__init__.py``, which reads the other vendored
files and imports nothing of the library: this one answers through the
model. It imports ``heaton_voxel.craft.motion`` only inside the functions
that call it.
"""

from __future__ import annotations

import itertools
import json
import os
from types import MappingProxyType
from typing import NamedTuple

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView, loads_as
from heaton_voxel.craft.block_registry import BLOCK_IDS, properties_of
from heaton_voxel.craft.errors import Refused
from heaton_voxel.nbt import NBTError
from heaton_voxel.schem.structure import STRUCTURE_VOID
from fixtures import redstone_cases
from fixtures.redstone_cases import (
    Ask,
    _cell_of,
    _cells_of,
    _digest_text,
    _need,
    _record_of,
    _whole,
    state_text,
)

_HERE = os.path.dirname(os.path.abspath(__file__))

#: Where the level stage writes its committed sample.
FIXTURE_LEVEL_STAGE = os.path.join(_HERE, "level_stage.json")

#: The six sides, as a token names them: the game's ``Direction``, lowercase.
SIDES = redstone.SIDES

#: The three kinds of question the level stage adds to the signal model's.
MOTION_KINDS = frozenset(("push", "resolve", "quasi"))

#: Every kind of question and the arguments it takes, each from a list: the
#: signal model's (``fixtures.redstone_cases.KINDS``) and the three of
#: :data:`MOTION_KINDS`.
KINDS = MappingProxyType({
    **redstone_cases.KINDS,
    "push": (SIDES, ("0", "1"), SIDES),
    "resolve": (SIDES, ("e", "r")),
    "quasi": (SIDES,),
})

#: The kinds whose game call may write: an update and a tick. Every other
#: kind is a read, and is asked again of the test server's own level.
WRITING = frozenset(("shape", "neighbor", "tick"))

#: The sweeps the fixture holds, in its order.
SWEEPS = ("hand", "pushable", "rows", "resolver", "piston")

#: The sweeps asked of a state at a cell with nothing placed: they ask
#: ``push`` alone, which takes the state as an argument and reads no block.
VIRTUAL = ("pushable", "rows")

#: The sweeps whose cases a person wrote down, each with the answers it
#: expects and the twin it names.
HAND_SWEEPS = ("hand",)


class World(NamedTuple):
    """The level a case is asked in: its name, its floor and top (the
    game's ``getMinY`` and ``getMaxY``) and its border, ``(center_x,
    center_z, size)``."""

    name: str
    floor: int
    top: int
    border: tuple


#: The overworld as the game makes it, the default border round it.
OVERWORLD = World("minecraft:overworld", -64, 319, (0.0, 0.0, 59999968.0))
#: The nether: another floor and top, so a model that read the overworld's
#: everywhere would part from the game there.
NETHER = World("minecraft:the_nether", 0, 255, (0.0, 0.0, 59999968.0))
#: A world the test server does not have, asked of the grid alone: a border
#: five wide whose walls fall at -2.0 and 3.0, so the half-open rule is held
#: away from the default border's clamp.
SMALL = World("small", -64, 319, (0.5, 0.5, 5.0))

#: Every world a case may be asked in, by name.
WORLDS = MappingProxyType({world.name: world for world in (OVERWORLD, NETHER, SMALL)})


def parse_ask(token: str) -> Ask:
    """A token read as a ``fixtures.redstone_cases.Ask``; ``NBTError``
    naming it where it is no question :data:`KINDS` lists. The signal
    model's kinds are read by ``redstone_cases.parse_ask``."""
    if not isinstance(token, str) or not token:
        raise NBTError(f"{token!r} is not a question")
    question, at, where = token.partition("@")
    kind, *args = question.split(":")
    if kind not in MOTION_KINDS:
        if kind not in KINDS:
            raise NBTError(f"{token!r} asks {kind!r}, which is no kind of question: "
                           f"those are {', '.join(KINDS)}")
        return redstone_cases.parse_ask(token)
    takes = KINDS[kind]
    if len(args) != len(takes) or any(arg not in choices
                                      for arg, choices in zip(args, takes)):
        raise NBTError(f"{token!r}: {kind} takes "
                       f"{' then '.join('one of ' + '/'.join(c) for c in takes)}")
    cell = None
    if at:
        try:
            cell = tuple(int(part) for part in where.split(","))
        except ValueError:
            cell = ()
        if len(cell) != 3 or not where:
            raise NBTError(f"{token!r}: {where!r} is no cell; a cell is x,y,z")
    return Ask(kind, tuple(args), cell)


class _Holding:
    """A plan alone that holds a structure void at the cells of ``voids``:
    ``view`` member for member, but that :meth:`state` answers the void
    there and :meth:`why` nothing. The game's grid holds a structure void
    as any block, and ``isPushable`` asks of the state alone; a
    ``PlanView`` refuses one in a plan, since a paste leaves the cell as the
    world has it. Only the ``pushable`` sweep's case of the void needs it."""

    __slots__ = ("_view", "_voids")

    def __init__(self, view, voids: dict):
        self._view = view
        self._voids = voids

    def state(self, cell):
        found = self._voids.get(tuple(cell))
        return self._view.state(cell) if found is None else found

    def why(self, cell):
        return None if tuple(cell) in self._voids else self._view.why(cell)

    def __getattr__(self, name):
        return getattr(self._view, name)


def view_of(cells, world: World = OVERWORLD, tiles=None):
    """A view of ``cells`` alone, every other cell air, in ``world``: its
    floor and top as the view's ``y_range`` and its border as the view's
    border (``PlanView.of(cells, y_range=(floor, top), border=border)``),
    holding ``tiles`` (``{(x, y, z): TagCompound}``, or None) as their
    block entities -- the grid the game was asked over. A structure void
    among the cells is held by a view of its own (:class:`_Holding`)."""
    voids = {}
    laid = {}
    for cell, state in cells.items():
        loaded = loads_as(state)
        if loaded.name == STRUCTURE_VOID:
            voids[tuple(cell)] = loaded
        else:
            laid[cell] = state
    view = PlanView.of(laid, block_entities=tiles, y_range=(world.floor, world.top),
                       border=world.border)
    return _Holding(view, voids) if voids else view


def _cells_text(cells) -> str:
    return ";".join(",".join(str(v) for v in cell) for cell in cells)


def _value(found) -> str:
    """A model answer as a token: a yes or no as ``1`` or ``0``, and what
    the model cannot say as a token no game gives, saying why."""
    if isinstance(found, redstone.Unknown):
        return f"unknown({found.reason})"
    if isinstance(found, redstone.Unjudged):
        return f"unjudged({found.reason})"
    if isinstance(found, bool):
        return "1" if found else "0"
    return str(found)


def resolve_token(found) -> str:
    """A model structure (``motion.structure``'s answer) as the token the
    game's resolver answers with: ``<0|1>|<pushed>|<destroyed>``, both
    lists in their order whether or not it resolved; an ``Unknown`` as
    ``unknown(<reason>)``."""
    if isinstance(found, (redstone.Unknown, redstone.Unjudged)):
        return _value(found)
    return (("1" if found.resolves else "0") + "|" + _cells_text(found.to_push) + "|"
            + _cells_text(found.to_destroy))


def _list_of(text: str, token: str) -> tuple:
    if not text:
        return ()
    out = []
    for item in text.split(";"):
        try:
            cell = tuple(int(part) for part in item.split(","))
        except ValueError:
            cell = ()
        if len(cell) != 3:
            raise NBTError(f"{token!r}: {item!r} is no cell; a cell is x,y,z")
        out.append(cell)
    return tuple(out)


def parse_resolve(token: str) -> tuple:
    """A ``resolve`` answer read: ``(resolves, pushed, destroyed)``, the two
    lists tuples of cells in their order. ``NBTError`` where it is no such
    answer."""
    if not isinstance(token, str):
        raise NBTError(f"{token!r} is no resolve answer")
    parts = token.split("|")
    if len(parts) != 3 or parts[0] not in ("0", "1"):
        raise NBTError(f"{token!r} is no resolve answer: <0|1>|<pushed>|<destroyed>")
    return parts[0] == "1", _list_of(parts[1], token), _list_of(parts[2], token)


def without_seen(token: str) -> str:
    """``token`` less every ``+saw:...`` part: the entity queries only a
    level that records them can note."""
    return "+".join(part for part in token.split("+") if not part.startswith("saw:"))


def answer(view, token: str, center, world: World = OVERWORLD, memo=None) -> str:
    """The model's answer to ``token`` over ``view``, as the token the game
    answers with: the one adapter to the model, which the probe and the
    tests both ask through. ``world`` is the world ``view`` was made for
    (:func:`view_of` states it to the view, which every call reads); no
    call reads it here.

    * ``push`` -- ``motion.pushable(view, cell, dir, allow_destroy=...,
      piston_facing=...)``;
    * ``resolve`` -- :func:`resolve_token` of ``motion.structure(view, cell,
      facing, extending=...)``, the raw resolver over the view as given, the
      token's own facing passed on;
    * ``quasi`` -- ``redstone.quasi_powered(view, cell, facing)``;
    * any other -- ``fixtures.redstone_cases.answer``, which reaches a
      piston's and an arm's ``shape``, ``neighbor`` and ``survives``
      through ``redstone.next_update`` and ``redstone.survives``.

    What the model refuses (``NBTError``, ``Refused``) comes back as a
    ``refused(...)`` token, so a disagreement names it rather than stopping
    the run."""
    ask = parse_ask(token)
    if ask.kind not in MOTION_KINDS:
        return redstone_cases.answer(view, token, center, memo)
    cell = tuple(center) if ask.cell is None else ask.cell
    try:
        if ask.kind == "push":
            from heaton_voxel.craft import motion
            return _value(motion.pushable(view, cell, ask.args[0],
                                          allow_destroy=ask.args[1] == "1",
                                          piston_facing=ask.args[2]))
        if ask.kind == "resolve":
            from heaton_voxel.craft import motion
            return resolve_token(motion.structure(view, cell, ask.args[0],
                                                  extending=ask.args[1] == "e"))
        return _value(redstone.quasi_powered(view, cell, ask.args[0]))
    except (NBTError, Refused) as refused:
        return f"refused({refused})"


def answers(view, asks, center, world: World = OVERWORLD) -> tuple:
    """Every question of a case answered over ``view``, in order."""
    memo: dict = {}
    return tuple(answer(view, token, center, world, memo) for token in asks)


def _unordered(self, added, hit):
    """A stand-in for the resolver's ``reorder``: the list left as it
    stands, as an append-only walk leaves it."""


def reordered(view, cell, facing: str, extending: bool) -> bool:
    """Whether the game's ``reorderListAtCollision`` changes the pushed list
    of a piston at ``cell`` facing ``facing`` over ``view``: the list
    ``motion.structure`` gives, against the list it gives with
    ``redstone._Resolver.reorder`` swapped for a method that leaves the list
    as it stands. The swap is made and undone here. A structure the model
    cannot work out either way is no reorder."""
    from heaton_voxel.craft import motion
    ported = motion.structure(view, cell, facing, extending=extending)
    resolver = redstone._Resolver
    own = "reorder" in vars(resolver)
    held = vars(resolver).get("reorder")
    resolver.reorder = _unordered
    try:
        walked = motion.structure(view, cell, facing, extending=extending)
    finally:
        if own:
            resolver.reorder = held
        else:
            del resolver.reorder
    unknown = (redstone.Unknown, redstone.Unjudged)
    if isinstance(ported, unknown) or isinstance(walked, unknown):
        return False
    return tuple(ported.to_push) != tuple(walked.to_push)


# --------------------------------------------------------------------------
# Every state, and the pushable table
# --------------------------------------------------------------------------

_EVERY: dict = {}


def states_of(name: str) -> tuple:
    """Every state of a block as the game loads it, its properties in name
    order and each property's values in the registry's order: the order
    ``tools/probe_redstone.py``'s ``every_state`` gives them in."""
    found = _EVERY.get(name)
    if found is None:
        takes = properties_of(name)
        if takes is None:
            raise NBTError(f"the game has no block {name}")
        keys = sorted(takes)
        found = _EVERY[name] = tuple(
            loads_as(BlockState(name, dict(zip(keys, combo))))
            for combo in itertools.product(*(takes[key] for key in keys)))
    return found


#: How many answers a state's ``pushable`` pattern holds: six push
#: directions by breaking allowed or not by the piston's facing the same
#: or opposite.
PATTERN_LENGTH = 24


def _pattern(value, where) -> str:
    if (not isinstance(value, str) or len(value) != PATTERN_LENGTH
            or set(value) - {"0", "1"}):
        raise NBTError(f"{where}: {value!r} is no pattern of {PATTERN_LENGTH} answers, "
                       f"each 0 or 1")
    return value


def expand_pushable(table: dict) -> dict:
    """``{state text: pattern}`` for every state the table holds: each
    block of ``blocks`` for every one of its states (:func:`states_of`),
    each state of ``split`` as listed. ``NBTError`` where a pattern
    number is not in ``patterns``."""
    patterns = table["patterns"]
    out = {}

    def numbered(n, where):
        if not _whole(n) or n >= len(patterns):
            raise NBTError(f"{where}: pattern {n!r}, which the table "
                           f"({len(patterns)} patterns) does not hold")
        return patterns[n]

    for block, n in table["blocks"].items():
        for state in states_of(block):
            out[state_text(state)] = numbered(n, f"the pushable table's {block}")
    for block, states in table["split"].items():
        for text, n in states.items():
            out[text] = numbered(n, f"the pushable table's {block} {text}")
    return out


# --------------------------------------------------------------------------
# The canonical lines the sweep digests are taken over
# --------------------------------------------------------------------------


def inputs_line(case) -> str:
    """The canonical text of a case's inputs:
    ``fixtures.redstone_cases.inputs_line`` of it, with its world appended
    where that is not the overworld."""
    line = redstone_cases.inputs_line(case.sweep, case.index, case.center, case.cells,
                                      case.asks, getattr(case, "tiles", None))
    world = getattr(case, "world", OVERWORLD.name)
    if world != OVERWORLD.name:
        line = line[:-1] + "," + json.dumps(world) + "]"
    return line


def answers_line(case, game=None) -> str:
    """The canonical text of a case's game answers
    (``fixtures.redstone_cases.answers_line``): ``game``, or the case's
    own where none is given."""
    return redstone_cases.answers_line(case.sweep, case.index,
                                       case.game if game is None else game)


# --------------------------------------------------------------------------
# The fixture, read back
# --------------------------------------------------------------------------


class Case(NamedTuple):
    """One committed case: its sweep and index, the cell its questions are
    asked at by default, its cells (``{(x, y, z): BlockState}``, air left
    out), its questions and the game's answers in their order, and the
    world it was asked in. A hand case has its ``name``, the answers a
    person stated (``expect``) and the hand case it is the twin of."""

    sweep: str
    index: int
    center: tuple
    cells: dict
    asks: tuple
    game: tuple
    world: str = OVERWORLD.name
    name: str | None = None
    expect: dict | None = None
    twin: str | None = None


class LevelStage(NamedTuple):
    """The fixture, read back: the game it was asked of, its DataVersion
    and the facts the model read; the digests of the three driver files and
    the protocol; each stage and whether it was asked; the premises; the probe's pools; the
    state table; each sweep's record; the ``pushable`` table; the record of
    the re-ask; what an older game was asked (``older``); and the committed
    cases."""

    game: str
    data_version: int
    facts_game: str
    drivers: dict
    stages: dict
    premises: dict
    pool: dict
    states: tuple
    sweeps: dict
    pushable: dict
    reask: dict
    older: dict
    cases: tuple


_TOP = ("generated_by", "game", "data_version", "facts_game", "drivers", "stages",
        "premises", "pool", "states", "sweeps", "pushable", "reask", "older", "cases")

#: The keys each record of ``older`` holds.
OLDER_KEYS = ("data_version", "states", "raw_differ", "blocks", "reactions")


def _case_of(raw, states, where) -> Case:
    if not isinstance(raw, dict):
        raise NBTError(f"{where}: a case is a mapping")
    sweep = _need(raw, "sweep", str, where)
    if sweep not in SWEEPS:
        raise NBTError(f"{where}: {sweep!r} is no sweep: those are {', '.join(SWEEPS)}")
    index = _need(raw, "index", int, where)
    where = f"{where} ({sweep} {index})"
    fields = {}
    if "world" in raw:
        world = _need(raw, "world", str, where)
        if world not in WORLDS:
            raise NBTError(f"{where}: {world!r} is no world: those are "
                           f"{', '.join(WORLDS)}")
        fields["world"] = world
    center = _cell_of(_need(raw, "center", list, where), where)
    cells = _cells_of(_need(raw, "cells", list, where), states, where)
    asks = _need(raw, "asks", list, where)
    for token in asks:
        parse_ask(token)
    game = _need(raw, "game", list, where)
    if len(game) != len(asks) or not all(isinstance(token, str) for token in game):
        raise NBTError(f"{where}: {len(game)} answers to {len(asks)} questions")
    if sweep in HAND_SWEEPS:
        fields["name"] = _need(raw, "name", str, where)
        fields["twin"] = _need(raw, "twin", str, where)
        expect = _need(raw, "expect", dict, where)
        for token, value in expect.items():
            if token not in asks or not isinstance(value, str):
                raise NBTError(f"{where}: expects {token!r}, which it does not ask")
        fields["expect"] = dict(expect)
    return Case(sweep, index, center, cells, tuple(asks), tuple(game), **fields)


def _pushable_of(table, where) -> dict:
    """The ``pushable`` table, checked: its asks, every pattern 24 answers
    of 0 and 1, every pattern number one it holds, and its blocks -- those
    whose states answer alike and those whose states part -- exactly the
    blocks ``block_registry`` has, each once."""
    if not isinstance(table, dict):
        raise NBTError(f"{where} is no mapping")
    asks = _need(table, "asks", list, where)
    if len(asks) != PATTERN_LENGTH:
        raise NBTError(f"{where}: {len(asks)} asks, not {PATTERN_LENGTH}")
    for token in asks:
        if parse_ask(token).kind != "push":
            raise NBTError(f"{where}: asks {token!r}, which is no push")
    patterns = _need(table, "patterns", list, where)
    for n, value in enumerate(patterns):
        _pattern(value, f"{where}, pattern {n}")
    blocks = _need(table, "blocks", dict, where)
    split = _need(table, "split", dict, where)
    for block, states in split.items():
        if not isinstance(states, dict) or not states:
            raise NBTError(f"{where}: the split block {block} lists no states")
    both = sorted(set(blocks) & set(split))
    if both:
        raise NBTError(f"{where}: {both[0]} is listed whole and split")
    held = set(blocks) | set(split)
    lacks = sorted(held - BLOCK_IDS)
    if lacks:
        raise NBTError(f"{where}: {lacks[0]} is no block block_registry has")
    missing = sorted(BLOCK_IDS - held)
    if missing:
        raise NBTError(f"{where}: block_registry has {missing[0]}, which the table "
                       f"does not hold")
    for block, states in split.items():
        every = {state_text(state) for state in states_of(block)}
        if set(states) != every:
            raise NBTError(f"{where}: the split block {block} lists "
                           f"{len(states)} states, not its {len(every)}")
    expand_pushable(table)
    return table


def _older_of(older, where) -> dict:
    """``older``, checked: each game's record a mapping of
    :data:`OLDER_KEYS`, its DataVersion and its count of states whole
    numbers."""
    if not isinstance(older, dict):
        raise NBTError(f"{where} is no mapping")
    for game, record in older.items():
        at = f"{where}: {game}'s record"
        for key in OLDER_KEYS:
            _need(record, key, object, at)
        for key in ("data_version", "states", "raw_differ"):
            if not _whole(record[key]):
                raise NBTError(f"{at}: its {key} {record[key]!r} is no whole number")
    return older


def read_level_stage(path: str = FIXTURE_LEVEL_STAGE, *, text: str | None = None) -> LevelStage:
    """The fixture at ``path`` (or the fixture ``text``), read back as a
    :class:`LevelStage`, every case's cells as states. ``NBTError`` naming
    what it cannot read, as ``fixtures.redstone_cases.read_redstone``
    refuses: a key missing or of the wrong kind, a sweep, a world or a
    question it does not know, a sweep's record that is not of its kind,
    a cell naming no state of the table, a case whose answers do not match
    its asks or listed twice, a hand case naming no twin or one that is no
    hand case it holds, a ``pushable``
    pattern that is not 24 answers of 0 and 1, a block in ``pushable`` that
    ``block_registry`` lacks or one it has that ``pushable`` does not, a
    driver digest that is no sha256, an ``older`` record short of its
    keys."""
    if text is None:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    try:
        document = json.loads(text)
    except ValueError as broken:
        raise NBTError(f"the level stage fixture is no JSON: {broken}") from None
    where = "the level stage fixture"
    if not isinstance(document, dict):
        raise NBTError(f"{where} is no mapping")
    missing = [key for key in _TOP if key not in document]
    if missing:
        raise NBTError(f"{where} has no {', '.join(missing)}")
    drivers = _need(document, "drivers", dict, where)
    for key in ("bench", "level_stage", "probe"):
        if not _digest_text(drivers.get(key)):
            raise NBTError(f"{where}: its drivers' {key} {drivers.get(key)!r} is no "
                           f"sha256 digest")
    states_raw = _need(document, "states", list, where)
    states = []
    for text_ in states_raw:
        if not isinstance(text_, str):
            raise NBTError(f"{where}: the state table holds {text_!r}")
        try:
            state = BlockState.parse(text_)
        except ValueError:
            raise NBTError(f"{where}: the state table's {text_!r} is no block "
                           f"state") from None
        if state_text(state) != text_:
            raise NBTError(f"{where}: the state table's {text_!r} is not as the game "
                           f"loads it ({state_text(state)})")
        states.append(state)
    sweeps = _need(document, "sweeps", dict, where)
    for name, record in sweeps.items():
        if name not in SWEEPS:
            raise NBTError(f"{where}: {name!r} is no sweep")
        _record_of(record, f"{where}: the {name} sweep's record")
    pushable = _pushable_of(_need(document, "pushable", dict, where),
                            f"{where}: the pushable table")
    older = _older_of(_need(document, "older", dict, where), f"{where}: older")
    cases = []
    seen = set()
    for n, raw in enumerate(_need(document, "cases", list, where)):
        case = _case_of(raw, tuple(states), f"{where}, case {n}")
        if (case.sweep, case.index) in seen:
            raise NBTError(f"{where}: {case.sweep} {case.index} is listed twice")
        if case.sweep not in sweeps:
            raise NBTError(f"{where}: case {n} is of the sweep {case.sweep}, which "
                           f"the fixture does not describe")
        seen.add((case.sweep, case.index))
        cases.append(case)
    names = {case.name for case in cases if case.sweep in HAND_SWEEPS}
    for case in cases:
        if case.sweep in HAND_SWEEPS and case.twin not in names:
            raise NBTError(f"{where}: the hand case {case.name} names the twin "
                           f"{case.twin}, which is no hand case the fixture holds")
    return LevelStage(
        _need(document, "game", str, where),
        _need(document, "data_version", int, where),
        _need(document, "facts_game", str, where),
        drivers,
        _need(document, "stages", dict, where),
        _need(document, "premises", dict, where),
        _need(document, "pool", dict, where),
        tuple(states_raw),
        sweeps,
        pushable,
        _need(document, "reask", dict, where),
        older,
        tuple(cases))
