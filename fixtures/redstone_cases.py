"""The questions the redstone fixture asks, and the fixture read back.

``fixtures/redstone.json`` is what ``tools/probe_redstone.py`` vendors: a
committed sample of the cases it put to the game's own redstone code, each
with the game's answers, which the static model
(:mod:`heaton_voxel.craft.redstone`) must give token for token.

A question is a token (the 1d spec, 4.2): a kind, its arguments joined by
``:``, and optionally ``@x,y,z``, the cell it is asked at, a case's center
where none is given. ``w:east`` is the signal the center receives from the
cell east of it; ``shape:down@1,0,0`` what a shape update from below does to
the block at ``(1, 0, 0)``. :data:`KINDS` lists them all. The answer is a
token too: a number, ``0`` or ``1`` for a yes or no, a state's text, or for
an update ``same``, ``air``, ``none``, ``set:<state>``,
``tick:<delay>:<priority>`` or ``remove``.

:func:`answer` is the one dispatcher from a token to a model call. The
probe asks the model through it, and so do the tests over the committed
sample, so the two cannot drift. An answer the model cannot give -- an
:class:`~heaton_voxel.craft.redstone.Unknown`, a cell it does not judge, a
question it refuses -- is a token the game never gives, saying why, so it
can only ever disagree.

:func:`read_redstone` reads the fixture back, refusing whatever it could
only half understand: a key missing or of the wrong kind, a cell naming a
state the table does not hold, a case whose answers do not match its
asks. :func:`inputs_line` and :func:`answers_line` are the canonical lines
the sweep digests are taken over.

Kept apart from ``fixtures/__init__.py``, which reads the other vendored
files and imports nothing of the library: this one answers through the
model, so it imports it.
"""

from __future__ import annotations

import hashlib
import json
import os
from types import MappingProxyType
from typing import NamedTuple

from heaton_voxel.blocks import BlockState
from heaton_voxel.craft import redstone
from heaton_voxel.craft._plan import PlanView, loads_as
from heaton_voxel.craft.block_facts import classes_of
from heaton_voxel.craft.errors import Refused
from heaton_voxel.nbt import NBTError

_HERE = os.path.dirname(os.path.abspath(__file__))

#: Where the probe writes the committed sample.
FIXTURE_REDSTONE = os.path.join(_HERE, "redstone.json")

#: The six sides, as a token names them: the game's ``Direction``, lowercase.
SIDES = redstone.SIDES
#: The four sides a dust has, and a diode's side inputs come from.
HORIZONTAL = redstone.HORIZONTAL

#: Every kind of question and the arguments it takes, each from a list.
KINDS = MappingProxyType({
    "conn": (),
    "side": (HORIZONTAL,),
    "shape": (SIDES,),
    "neighbor": (),
    "w": (SIDES,),
    "s": (SIDES,),
    "ci": (HORIZONTAL, ("t", "f")),
    "own": (SIDES,),
    "owns": (SIDES,),
    "into": (),
    "best": (),
    "has": (),
    "block": (),
    "target": (),
    "incoming": (),
    "locked": (),
    "input": (),
    "alt": (),
    "prio": (),
    "fed": (),
    "survives": (),
})

#: The sweeps a fixture holds, in the order it holds them.
SWEEPS = ("hand", "wire_shape", "signal", "update", "settle")

#: What a settle case is: the circuit at rest as the model settled it, a
#: lever thrown and settled again, or that with its spine's end lamp
#: flipped, which the game must not find at rest.
SETTLE_KINDS = ("rest", "worked", "twin")

_AIR = "minecraft:air"

#: The families whose ``fed`` is a torch's; any other block's is a lamp's.
_TORCH_CLASSES = ("RedstoneTorchBlock", "RedstoneWallTorchBlock")


class Ask(NamedTuple):
    """A question, read: its kind, its arguments, and the cell it is asked
    at (None for the case's center)."""

    kind: str
    args: tuple
    cell: tuple | None


def parse_ask(token: str) -> Ask:
    """A token read as an :class:`Ask`; ``NBTError`` naming it where it is
    no question :data:`KINDS` lists."""
    if not isinstance(token, str) or not token:
        raise NBTError(f"{token!r} is not a question")
    question, at, where = token.partition("@")
    kind, *args = question.split(":")
    takes = KINDS.get(kind)
    if takes is None:
        raise NBTError(f"{token!r} asks {kind!r}, which is no kind of question: "
                       f"those are {', '.join(KINDS)}")
    if len(args) != len(takes) or any(arg not in choices
                                      for arg, choices in zip(args, takes)):
        raise NBTError(f"{token!r}: {kind} takes "
                       f"{' then '.join('one of ' + '/'.join(c) for c in takes) or 'nothing'}")
    cell = None
    if at:
        parts = where.split(",")
        try:
            cell = tuple(int(part) for part in parts)
        except ValueError:
            cell = ()
        if len(cell) != 3 or not where:
            raise NBTError(f"{token!r}: {where!r} is no cell; a cell is x,y,z")
    return Ask(kind, tuple(args), cell)


def state_text(state) -> str:
    """A state's text as the probe and its Java both write it: the id, then
    every property the block has, sorted by name -- ``str()`` of the state
    as the game loads it."""
    return str(loads_as(state))


def view_of(cells) -> PlanView:
    """A view of ``cells`` alone, every other cell air: the grid the game was
    asked over."""
    return PlanView.of(cells)


def _step(cell, side: str) -> tuple:
    dx, dy, dz = redstone.STEP[side]
    return (cell[0] + dx, cell[1] + dy, cell[2] + dz)


def _value(found) -> str:
    """A model answer as a token: a yes or no as ``1`` or ``0``, a number as
    itself, a state as its text, and an unknown as a token no game gives."""
    if isinstance(found, redstone.Unknown):
        return f"unknown({found.reason})"
    if isinstance(found, bool):
        return "1" if found else "0"
    if isinstance(found, BlockState):
        return str(found)
    return str(found)


def _update(view, cell, memo):
    """:func:`~heaton_voxel.craft.redstone.next_update` at ``cell``, worked
    out once a case."""
    key = ("update", cell)
    if memo is not None and key in memo:
        return memo[key]
    found = redstone.next_update(view, cell)
    if memo is not None:
        memo[key] = found
    return found


def _shape(update, side: str) -> str:
    if isinstance(update, redstone.Unjudged):
        return f"unjudged({update.reason})"
    for changed, result in update.shape:
        if changed == side:
            return "air" if result is None else str(result)
    return "same"


def _neighbor(update) -> str:
    if isinstance(update, redstone.Unjudged):
        return f"unjudged({update.reason})"
    action = update.neighbor
    if not action:
        return "none"
    if action[0] == "set":
        return f"set:{action[1]}"
    if action[0] == "tick":
        return f"tick:{action[1]}:{action[2]}"
    if action[0] == "remove":
        return "remove"
    return f"unread({action!r})"


def _is_torch(view, cell) -> bool:
    state = view.state(cell)
    if state is None:
        return False
    chain = classes_of(state.name)
    return bool(chain) and chain[0] in _TORCH_CLASSES


def answer(view, token: str, center, memo: dict | None = None) -> str:
    """The model's answer to ``token`` over ``view``, as the token the game
    answers with (the 1d spec, 4.2, gives each kind's game call and model
    call side by side).

    The center is the cell a token with no ``@x,y,z`` is asked at. ``memo``,
    a dict kept for one case, holds the one :func:`next_update` each cell's
    ``shape`` and ``neighbor`` questions share. What the model refuses
    (``NBTError``, ``Refused``) comes back as a ``refused(...)`` token, so a
    disagreement names it rather than stopping the run."""
    ask = parse_ask(token)
    c = tuple(center) if ask.cell is None else ask.cell
    kind, args = ask.kind, ask.args
    r = redstone
    try:
        if kind == "conn":
            return _value(r.wire_sides(view, c))
        if kind == "side":
            return _value(r.wire_side(view, c, args[0]))
        if kind == "shape":
            return _shape(_update(view, c, memo), args[0])
        if kind == "neighbor":
            return _neighbor(_update(view, c, memo))
        if kind == "w":
            d = args[0]
            return _value(r.signal(view, _step(c, d), r.OPPOSITE[d]))
        if kind == "s":
            d = args[0]
            return _value(r.strong(view, _step(c, d), r.OPPOSITE[d]))
        if kind == "ci":
            d = args[0]
            return _value(r.control_input(view, _step(c, d), r.OPPOSITE[d],
                                          diodes_only=args[1] == "t"))
        if kind == "own":
            return _value(r.emission(view, c, r.OPPOSITE[args[0]]))
        if kind == "owns":
            return _value(r.strong(view, c, r.OPPOSITE[args[0]]))
        if kind == "into":
            return _value(r.strong_into(view, c))
        if kind == "best":
            return _value(r.power_into(view, c))
        if kind == "has":
            return _value(r.powered(view, c))
        if kind == "block":
            return _value(r.power_into(view, c, for_wire=True))
        if kind == "target":
            return _value(r.wire_target(view, c))
        if kind == "incoming":
            return _value(r.incoming_wire(view, c))
        if kind == "locked":
            return _value(r.locked(view, c))
        if kind == "input":
            return _value(r.diode_input(view, c))
        if kind == "alt":
            return _value(r.alternate(view, c))
        if kind == "prio":
            return _value(r.prioritized(view, c))
        if kind == "fed":
            if _is_torch(view, c):
                return _value(r.torch_fed(view, c))
            return _value(r.powered(view, c))
        if kind == "survives":
            return _value(r.survives(view, c))
    except (NBTError, Refused) as refused:
        return f"refused({refused})"
    raise NBTError(f"{token!r}: no model call for {kind}")  # pragma: no cover


def answers(view, asks, center) -> tuple:
    """Every question of a case answered over ``view``, in order."""
    memo: dict = {}
    return tuple(answer(view, token, center, memo) for token in asks)


# --------------------------------------------------------------------------
# The canonical lines the sweep digests are taken over
# --------------------------------------------------------------------------


def _ordered(cells) -> list:
    """``cells`` as ``[x, y, z, text]`` items, air left out (a cell not
    listed is air), in ``(y, z, x)`` order."""
    out = []
    for cell in sorted(cells, key=lambda c: (c[1], c[2], c[0])):
        text = state_text(cells[cell])
        if text != _AIR:
            out.append([cell[0], cell[1], cell[2], text])
    return out


def inputs_line(sweep: str, index: int, center, cells, asks) -> str:
    """The canonical text of a case's inputs: ``[sweep, index, center,
    cells, asks]`` as compact JSON, each cell ``[x, y, z, state text]``,
    air left out, in ``(y, z, x)`` order. A sweep's ``inputs`` digest is
    taken over these lines, in index order."""
    return json.dumps([sweep, index, list(center), _ordered(cells), list(asks)],
                      separators=(",", ":"))


def answers_line(sweep: str, index: int, game) -> str:
    """The canonical text of a case's game answers, as the probe's Java
    writes them: the sweep, the index and each answer, tab-separated."""
    return "\t".join([sweep, str(index), *game])


def digest(lines) -> str:
    """The sha256 of ``lines``, each ended by a newline."""
    sha = hashlib.sha256()
    for line in lines:
        sha.update(line.encode("utf-8"))
        sha.update(b"\n")
    return sha.hexdigest()


# --------------------------------------------------------------------------
# The fixture, read back
# --------------------------------------------------------------------------


class Case(NamedTuple):
    """One committed case: which sweep and index it is, the cell its
    questions are asked at by default, its cells (``{(x, y, z):
    BlockState}``, air left out), its questions and the game's answers in
    their order. A hand case has its ``name`` and the answers a person
    stated (``expect``); a settle case its ``circuit``, its ``kind``, the
    lever thrown (``driver``), the circuit as written before the model
    settled it (``written``, the rest case's alone) and every lamp's
    reading (``loads``, ``{(x, y, z): "lit" | "dark"}``)."""

    sweep: str
    index: int
    center: tuple
    cells: dict
    asks: tuple
    game: tuple
    name: str | None = None
    expect: dict | None = None
    circuit: int | None = None
    kind: str | None = None
    driver: tuple | None = None
    written: dict | None = None
    loads: dict | None = None


class Redstone(NamedTuple):
    """The fixture, read back: the game it was asked of and the facts the
    model read, the stages that ran, the premises (each ported method's
    bytecode digest), the probe's pools as generated, the state table, each
    sweep's record and the committed cases."""

    game: str
    data_version: int
    facts_game: str
    stages: dict
    premises: dict
    pools: dict
    states: tuple
    sweeps: dict
    cases: tuple


_TOP = ("generated_by", "game", "data_version", "facts_game", "stages",
        "premises", "pools", "states", "sweeps", "cases")


def _need(document, key, kind, where):
    if not isinstance(document, dict) or key not in document:
        raise NBTError(f"{where}: no {key!r}")
    value = document[key]
    if kind is int:
        ok = isinstance(value, int) and not isinstance(value, bool)
    else:
        ok = isinstance(value, kind)
    if not ok:
        raise NBTError(f"{where}: {key!r} is {type(value).__name__}, not "
                       f"{getattr(kind, '__name__', kind)}")
    return value


def _cell_of(value, where) -> tuple:
    if (not isinstance(value, list) or len(value) != 3
            or not all(isinstance(v, int) and not isinstance(v, bool) for v in value)):
        raise NBTError(f"{where}: {value!r} is no cell")
    return tuple(value)


def _cells_of(items, states, where) -> dict:
    if not isinstance(items, list):
        raise NBTError(f"{where}: cells are a list")
    cells = {}
    for item in items:
        if (not isinstance(item, list) or len(item) != 4
                or not all(isinstance(v, int) and not isinstance(v, bool) for v in item)):
            raise NBTError(f"{where}: {item!r} is no [x, y, z, state] cell")
        x, y, z, n = item
        if not 0 <= n < len(states):
            raise NBTError(f"{where}: {item!r} names state {n}, which the table "
                           f"({len(states)} states) does not hold")
        if (x, y, z) in cells:
            raise NBTError(f"{where}: {(x, y, z)} is listed twice")
        cells[(x, y, z)] = states[n]
    return cells


def _loads_of(value, where) -> dict:
    if not isinstance(value, dict):
        raise NBTError(f"{where}: loads are a mapping")
    loads = {}
    for key, reading in value.items():
        parts = key.split(",")
        try:
            cell = tuple(int(part) for part in parts)
        except ValueError:
            cell = ()
        if len(cell) != 3 or reading not in ("lit", "dark"):
            raise NBTError(f"{where}: {key!r}: {reading!r} is no lamp reading")
        loads[cell] = reading
    return loads


def _case_of(raw, states, where) -> Case:
    if not isinstance(raw, dict):
        raise NBTError(f"{where}: a case is a mapping")
    sweep = _need(raw, "sweep", str, where)
    if sweep not in SWEEPS:
        raise NBTError(f"{where}: {sweep!r} is no sweep: those are {', '.join(SWEEPS)}")
    index = _need(raw, "index", int, where)
    where = f"{where} ({sweep} {index})"
    center = _cell_of(_need(raw, "center", list, where), where)
    cells = _cells_of(_need(raw, "cells", list, where), states, where)
    asks = _need(raw, "asks", list, where)
    for token in asks:
        parse_ask(token)
    game = _need(raw, "game", list, where)
    if len(game) != len(asks) or not all(isinstance(token, str) for token in game):
        raise NBTError(f"{where}: {len(game)} answers to {len(asks)} questions")
    fields = {}
    if sweep == "hand":
        fields["name"] = _need(raw, "name", str, where)
        expect = _need(raw, "expect", dict, where)
        for token, value in expect.items():
            if token not in asks or not isinstance(value, str):
                raise NBTError(f"{where}: expects {token!r}, which it does not ask")
        fields["expect"] = dict(expect)
    if sweep == "settle":
        fields["circuit"] = _need(raw, "circuit", int, where)
        kind = _need(raw, "kind", str, where)
        if kind not in SETTLE_KINDS:
            raise NBTError(f"{where}: {kind!r} is no settle case: those are "
                           f"{', '.join(SETTLE_KINDS)}")
        fields["kind"] = kind
        driver = raw.get("driver")
        if kind == "rest":
            if driver is not None:
                raise NBTError(f"{where}: a rest case throws no lever")
            fields["written"] = _cells_of(_need(raw, "written", list, where), states, where)
        else:
            fields["driver"] = _cell_of(driver, where)
            if raw.get("written") is not None:
                raise NBTError(f"{where}: only a rest case keeps the circuit as written")
        fields["loads"] = _loads_of(_need(raw, "loads", dict, where), where)
    return Case(sweep, index, center, cells, tuple(asks), tuple(game), **fields)


def read_redstone(path: str = FIXTURE_REDSTONE, *, text: str | None = None) -> Redstone:
    """The fixture at ``path`` (or the fixture ``text``), read back as a
    :class:`Redstone`, every case's cells as states. ``NBTError`` naming
    what it cannot read: a key missing or of the wrong kind, a sweep or a
    question it does not know, a cell naming no state of the table, answers
    that do not match their questions, a case listed twice."""
    if text is None:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    try:
        document = json.loads(text)
    except ValueError as broken:
        raise NBTError(f"the redstone fixture is no JSON: {broken}") from None
    where = "the redstone fixture"
    if not isinstance(document, dict):
        raise NBTError(f"{where} is no mapping")
    missing = [key for key in _TOP if key not in document]
    if missing:
        raise NBTError(f"{where} has no {', '.join(missing)}")
    states_raw = _need(document, "states", list, where)
    states = []
    for text_ in states_raw:
        if not isinstance(text_, str):
            raise NBTError(f"{where}: the state table holds {text_!r}")
        state = BlockState.parse(text_)
        if state_text(state) != text_:
            raise NBTError(f"{where}: the state table's {text_!r} is not as the game "
                           f"loads it ({state_text(state)})")
        states.append(state)
    sweeps = _need(document, "sweeps", dict, where)
    for name in sweeps:
        if name not in SWEEPS:
            raise NBTError(f"{where}: {name!r} is no sweep")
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
    return Redstone(
        _need(document, "game", str, where),
        _need(document, "data_version", int, where),
        _need(document, "facts_game", str, where),
        _need(document, "stages", dict, where),
        _need(document, "premises", dict, where),
        _need(document, "pools", dict, where),
        tuple(states_raw),
        sweeps,
        tuple(cases))
