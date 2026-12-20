"""The questions the redstone fixture asks, and the fixture read back.

``fixtures/redstone.json`` is what ``tools/probe_redstone.py`` vendors: a
committed sample of the cases it put to the game's own redstone code, each
with the game's answers, which the static model
(:mod:`heaton_voxel.craft.redstone`) must give token for token.

A question is a token: a kind, its arguments joined by ``:``, and
optionally ``@x,y,z``, the cell it is asked at, a case's center where none
is given. ``w:east`` is the signal the center receives from the cell east of
it; ``shape:down@1,0,0`` what a shape update from below does to the block at
``(1, 0, 0)``. :data:`KINDS` lists them all, and the probe's Java ``ask``
makes the game's call for each. The answer is a token too: a number, ``0``
or ``1`` for a yes or no, a state's text, or for an update ``same``,
``air``, ``none``, ``set:<state>``, ``tick:<delay>:<priority>`` or
``remove``, the actions one update takes joined by ``+`` in the order it
takes them (a dispenser's rising edge is ``tick:4:NORMAL+set:<state>``);
a shape update is the state it leaves, then any tick it schedules at the
asked cell, written with no cell (an unpowered observer's from the side it
faces is ``same+tick:2:NORMAL``).
A comparator's tick is ``same``, or ``set:<state>`` where it turns and
``out:<n>`` where its block entity's output moves, joined the same way; the
container a hopper finds is ``none``, ``block:x,y,z``,
``double:x,y,z;x,y,z`` (its first half first) or ``worldly:<class>``, the
class the game makes the container of.

The game's own code asks the level for entities in a few places -- an item
frame past a comparator's conductor, a cat sitting on a chest, a container
entity where a hopper finds no block -- and the probe's grid answers each
with none and records where it was asked. An answer whose question made any
ends with ``+saw:<kind>@x,y,z`` for each distinct one, the kind the class the
game asked for (``Entity`` for any) and the cell the low corner of the box it
asked over, sorted by kind and then by the numbers. The model answers the
questions that can (:data:`SEEING`) over a view that keeps every place it
asks for entities, and ends its answer the same way, so the two are held to
asking exactly where each other does.

A case may carry tiles: the block entity of a cell it lists, as the tag a
chunk stores it by (``{(x, y, z): TagCompound}``), from which the game's own
``BlockEntity.loadStatic`` makes that cell's block entity afresh before each
question, and which the model reads through the view it answers over
(:func:`view_of`). The fixture and the probe's exchange write a tile as the
game's ``Tag.toString()`` writes it (:func:`tile_items`, by
:func:`heaton_voxel.snbt.to_snbt`); :func:`read_redstone` reads it back with
:func:`heaton_voxel.snbt.parse_snbt`. A case with no block entity carries no
tiles, and its canonical line is what it was before cases could carry any.

:func:`answer` is the one dispatcher from a token to a model call. The
probe asks the model through it, and so do the tests over the committed
sample, so the two cannot drift. An answer the model cannot give -- an
:class:`~heaton_voxel.craft.redstone.Unknown`, a cell it does not judge, a
question it refuses -- is a token the game never gives, saying why, so it
can only ever disagree.

:func:`read_redstone` reads the fixture back, refusing whatever it could
only half understand: a key missing or of the wrong kind, a cell naming a
state the table does not hold, a tile at a cell the case does not list or
written otherwise than the game writes a compound, a case whose answers do
not match its asks. :func:`inputs_line` and :func:`answers_line` are the
canonical lines the sweep digests are taken over.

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
from heaton_voxel.craft.block_facts import classes_of, mechanics
from heaton_voxel.craft.errors import Refused
from heaton_voxel.nbt import NBTError, TagCompound
from heaton_voxel.schem.transforms import properties_mirrored, properties_rotated_cw
from heaton_voxel.snbt import parse_snbt, to_snbt

_HERE = os.path.dirname(os.path.abspath(__file__))

#: Where the probe writes the committed sample.
FIXTURE_REDSTONE = os.path.join(_HERE, "redstone.json")

#: The six sides, as a token names them: the game's ``Direction``, lowercase.
SIDES = redstone.SIDES
#: The four sides a dust has, and a diode's side inputs come from.
HORIZONTAL = redstone.HORIZONTAL

#: The five turns a ``turn`` question asks of a state, by the game's own
#: names: ``BlockState.rotate`` by ``Rotation.CLOCKWISE_90``,
#: ``CLOCKWISE_180`` and ``COUNTERCLOCKWISE_90``, and ``BlockState.mirror``
#: by ``Mirror.LEFT_RIGHT`` and ``FRONT_BACK``, each lowercase -- the turns
#: a structure is placed by. Each maps to the schematic vocabulary's turn
#: the model answers by (:mod:`heaton_voxel.schem.transforms`): a quarter
#: turn clockwise seen from above once, twice or three times, and a mirror
#: along ``z`` (``LEFT_RIGHT`` turns north into south, ``Mirror.mirror``
#: reversing a direction on the Z axis) or along ``x`` (``FRONT_BACK``, east
#: into west).
TURN_OPS = MappingProxyType({
    "clockwise_90": ("rotate", 1),
    "clockwise_180": ("rotate", 2),
    "counterclockwise_90": ("rotate", 3),
    "left_right": ("mirror", "z"),
    "front_back": ("mirror", "x"),
})
TURNS = tuple(TURN_OPS)

#: Every kind of question and the arguments it takes, each from a list.
#: ``chain:f`` and ``chain:b`` are ``PoweredRailBlock.findPoweredRailSignal``
#: of a powered or an activator rail at depth 0, forward (the game's
#: ``true``) and back; ``turn:<turn>`` is the state turned as a structure
#: turns it (:data:`TURN_OPS`), which reads no level.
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
    "cout": (),
    "con": (),
    "out": (),
    "tick": (),
    "analog": (SIDES,),
    "ticks": (),
    "cont": (),
    "chain": (("f", "b"),),
    "turn": (TURNS,),
})

#: The kinds whose game answer can end with the entity queries it made
#: (``+saw:<kind>@x,y,z``): the comparator's input and everything that
#: reads it -- its output, whether it turns on, its tick and the neighbor
#: update that schedules one -- a block's analog signal (a chest's cat) and
#: the container a hopper finds (a container entity). The model answers
#: each over a view that records where it asks for entities. A shape
#: question never ends so, though the model works a cell's shape and
#: neighbor updates out together: in the game its own update reads no
#: entity, so the queries are kept beside the update and only the neighbor
#: question's answer ends with them.
SEEING = frozenset(("neighbor", "input", "cout", "con", "tick", "analog", "cont"))

#: The sweeps a fixture holds, in the order it holds them: the five phase 1
#: vendored, then the five that ask of comparators, hoppers, dispensers,
#: droppers and the containers they read, then the two that ask of the
#: observer and the daylight detector, then the two that ask of the
#: trapdoor, then the three that ask of the lectern and the waxed copper
#: bulb, then the two that ask of the note block, then the three that ask
#: of the rails, then the one that asks of the TNT.
SWEEPS = ("hand", "wire_shape", "signal", "update", "settle",
          "hand_items", "analog", "item_update", "containers", "item_settle",
          "sensor_update", "sensor_settle", "trapdoor_update", "trapdoor_settle",
          "lectern_analog", "lectern_settle", "bulb_update",
          "note_update", "note_settle",
          "rail_update", "rail_settle", "rail_turn",
          "tnt_update")

#: The sweeps of :data:`SWEEPS` the committed fixture may not hold yet: added
#: to the probe before the run that vendors them. The probe's gate 4 lets a
#: sweep be absent from the fixture it would replace only where this names
#: it, and holds it as any other from the first fixture that records it; and
#: the tests that hold the committed fixture's sweeps to the code expect
#: :func:`expected_sweeps`. Emptied once the fixture holds them: the two
#: sensor sweeps, ``sensor_update`` and ``sensor_settle``, stood here until
#: ``python tools/probe_redstone.py --version 26.3`` vendored both on
#: 2026-11-30, and the two trapdoor sweeps, ``trapdoor_update`` and
#: ``trapdoor_settle``, until the same command vendored both later that
#: day, and the three that ask of the lectern and the waxed copper bulb,
#: ``lectern_analog``, ``lectern_settle`` and ``bulb_update``, until the
#: same command vendored all three on 2026-12-03, and the two that ask of
#: the note block, ``note_update`` and ``note_settle``, until ``python
#: tools/probe_redstone.py --version 26.4`` vendored both on 2026-12-11.
#: The three that ask of the rails, ``rail_update``, ``rail_settle`` and
#: ``rail_turn``, stood here until the same command vendored all three on
#: 2026-12-15. The one that asks of the TNT, ``tnt_update``, stood here
#: until the same command vendored it on 2026-12-20.
NEW_SWEEPS = ()

#: The sweeps whose cases a person wrote down, each with the answers it
#: expects (``name`` and ``expect``).
HAND_SWEEPS = ("hand", "hand_items")

#: The sweeps whose cases are the configurations of a circuit (``circuit``,
#: ``kind``, ``driver``, ``written`` and ``loads``).
SETTLE_SWEEPS = ("settle", "item_settle", "sensor_settle", "trapdoor_settle",
                 "lectern_settle", "note_settle", "rail_settle")


def expected_sweeps(held) -> tuple:
    """The sweeps a fixture that holds the sweeps ``held`` (their names) is
    expected to hold, in :data:`SWEEPS` order: every one, less each of
    :data:`NEW_SWEEPS` it does not hold yet. Of :data:`SWEEPS` alone, so a
    sweep it holds that the code does not name is no more expected for
    being held."""
    held = set(held)
    return tuple(name for name in SWEEPS if name in held or name not in NEW_SWEEPS)

#: What a settle case is: the circuit at rest as the model settled it, a
#: lever thrown and settled again, or that with its spine's end load
#: flipped, which the game must not find at rest; or, in a trapdoor settle
#: circuit whose dust stands on a trapdoor its line opens, that lever
#: thrown with the trapdoor open, which the model does not settle and the
#: game is asked only whether the dust survives (``stood``, its loads read
#: none).
SETTLE_KINDS = ("rest", "worked", "twin", "stood")

#: What a settle case's loads read: a lamp lit or dark, a hopper locked or
#: unlocked (its ``enabled`` false or true), a dropper triggered or not, a
#: trapdoor open or shut, a powered or an activator rail powered or not.
LOAD_READINGS = ("lit", "dark", "locked", "unlocked", "triggered", "untriggered",
                 "open", "shut", "powered", "unpowered")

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


def view_of(cells, tiles=None) -> PlanView:
    """A view of ``cells`` alone, every other cell air, holding ``tiles``
    (``{(x, y, z): TagCompound}``, or None) as their block entities: the
    grid the game was asked over."""
    return PlanView.of(cells, block_entities=tiles)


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
    """``(update, seeing)``: :func:`~heaton_voxel.craft.redstone.next_update`
    at ``cell``, worked out once a case over a :class:`_Seeing` view, and
    that view, which holds every entity query it made. The shape questions
    read the update alone;
    the neighbor question, which can make an entity query in the game, the
    queries with it -- the same ones a fresh view would record, since the
    update is worked out whole, one shape question or another first."""
    key = ("update", cell)
    if memo is not None and key in memo:
        return memo[key]
    seeing = _Seeing(view)
    found = (redstone.next_update(seeing, cell), seeing)
    if memo is not None:
        memo[key] = found
    return found


def _shape(update, side: str) -> str:
    """A shape update from ``side`` as the grid records it: the state it
    leaves (``same``, ``air`` or the state's text), then the tick it
    schedules at the asked cell, where the update watches that side
    (:attr:`~heaton_voxel.craft.redstone.Update.watch`: an unpowered
    observer's, from the side it faces), as ``+tick:<delay>:<priority>``
    with no ``@x,y,z``, since the grid writes none for the asked cell
    (``RedstoneProbe.java``'s ``where``): ``same+tick:2:NORMAL``."""
    if isinstance(update, redstone.Unjudged):
        return f"unjudged({update.reason})"
    for changed, result in update.shape:
        if changed == side:
            return "air" if result is None else str(result)
    if update.watch and side == _watched(update.stored):
        return f"same+{_action(update.watch)}"
    return "same"


def _watched(state) -> str | None:
    """The side a block with a watch watches: an observer's ``facing``, the
    one block :func:`~heaton_voxel.craft.redstone.next_update` gives a
    watch."""
    return loads_as(state).properties.get("facing")


def _action(action) -> str:
    """One action of a neighbor update, as the probe's grid records it."""
    if action[0] == "set":
        return f"set:{action[1]}"
    if action[0] == "tick":
        return f"tick:{action[1]}:{action[2]}"
    if action[0] == "remove":
        return "remove"
    if action[0] == "event":
        # A piston's block event (Level.blockEvent, sent by checkIfExtend):
        # its type -- 0 to extend, 1 to contract, 2 to contract where the
        # cell two ahead is a moving piston still extending (or ticked this
        # game tick) -- and its facing's name.
        return f"event:{action[1]}:{action[2]}"
    return f"unread({action!r})"


def _neighbor(update) -> str:
    """A neighbor update as the grid records it: ``none``, or every action
    it takes, in the game's order, joined by ``+`` -- a dispenser's
    ``tick`` and then the ``set`` that triggers it."""
    if isinstance(update, redstone.Unjudged):
        return f"unjudged({update.reason})"
    if not update.neighbor:
        return "none" if not update.more else "+".join(map(_action, update.more))
    return "+".join(_action(action) for action in (update.neighbor, *update.more))


class _Seeing:
    """The view a :data:`SEEING` question is answered over: ``view`` itself,
    member for member -- each member the model reads of a view (a cell's
    state and why it was not read, its block entity and why that was not
    read, what a container holds, its chunk's version, the entities in a
    box, the cells laid, the world's flags, its floor and top, its border
    and why that is not known) -- and a ``seen`` list, which
    the model appends ``(kind, cell)`` to wherever it asks the view for
    entities. Made fresh for each question."""

    __slots__ = ("_view", "seen", "state", "why", "block_entity", "block_entity_why",
                 "stored_items", "chunk_version", "entities", "y_range", "in_border",
                 "border_why")

    def __init__(self, view):
        self._view = view
        self.seen = []
        # The view's own members, bound here: a read through this view is a
        # read of the view, with no step between.
        self.state = view.state
        self.why = view.why
        self.block_entity = view.block_entity
        self.block_entity_why = view.block_entity_why
        self.stored_items = view.stored_items
        self.chunk_version = view.chunk_version
        self.entities = view.entities
        self.y_range = view.y_range
        self.in_border = view.in_border
        self.border_why = view.border_why

    @property
    def cells(self):
        return self._view.cells

    @property
    def flags(self):
        return self._view.flags

    @property
    def experimental(self):
        return self._view.experimental

    def saw(self) -> str:
        """Every distinct entity query made over this view, as the grid
        ends an answer with them: ``+saw:<kind>@x,y,z`` each, sorted by
        kind and then by the cell's numbers as numbers."""
        return "".join(f"+saw:{kind}@{x},{y},{z}"
                       for kind, (x, y, z) in sorted(set(self.seen)))


def _tick(view, cell) -> str:
    """A comparator's tick (``refreshOutputState``) as the grid records it:
    ``set:<state>`` where it turns, then ``out:<n>`` where its block
    entity's output moves, or ``same``."""
    found = redstone.comparator_tick(view, cell)
    if isinstance(found, redstone.Unknown):
        return _value(found)
    after, output = found
    stored = redstone.stored_output(view, cell)
    if isinstance(stored, redstone.Unknown):
        return _value(stored)
    parts = []
    if after != view.state(cell):
        parts.append(f"set:{after}")
    if output != stored:
        parts.append(f"out:{output}")
    return "+".join(parts) or "same"


#: The container the composter makes of itself at each level, by the
#: class the game names it (javap, 26.3, ``ComposterBlock.getContainer``
#: 0-68): full, at 8, the bone meal it gives; ready, at 7, nothing; below
#: that, room for what it takes.
_COMPOSTER_CONTAINERS = {"8": "OutputContainer", "7": "EmptyContainer"}


def _worldly(state) -> str:
    """The class of the container a block that is a container by itself
    makes of itself: the composter's, by its level."""
    if state is None or state.name != "minecraft:composter":
        return f"unread({state} makes a container of itself no rule here names)"
    return _COMPOSTER_CONTAINERS.get(state.properties.get("level"), "InputContainer")


def _container(view, cell) -> str:
    """The container a hopper finds at ``cell`` as the grid answers it:
    ``none``, ``block:x,y,z``, ``double:x,y,z;x,y,z`` or
    ``worldly:<class>``."""
    found = redstone.item_container(view, cell)
    if isinstance(found, redstone.Unknown):
        return _value(found)
    if found.kind == "none":
        return "none"
    if found.kind == "worldly":
        return f"worldly:{_worldly(view.state(cell))}"
    return f"{found.kind}:" + ";".join(",".join(map(str, each)) for each in found.cells)


def _analog(view, cell, side: str) -> str:
    """What a comparator on ``side`` of the block at ``cell`` reads of it,
    or ``none`` for a block that has no analog signal (the game's
    ``hasAnalogOutputSignal``)."""
    state = view.state(cell)
    if state is not None and not mechanics(state.name, state.properties).analog:
        return "none"
    return _value(redstone.analog_signal(view, cell, side))


def _turned(view, cell, turn: str) -> str:
    """The state at ``cell`` turned by ``turn`` (:data:`TURN_OPS`) in the
    schematic vocabulary -- a quarter turn clockwise
    (:func:`~heaton_voxel.schem.transforms.properties_rotated_cw`) as many
    times as the turn names, or a mirror along an axis
    (:func:`~heaton_voxel.schem.transforms.properties_mirrored`, told the
    block) -- as the game's text of a state: what a frame's turn of the
    state rests on, held to ``BlockState.rotate`` and ``mirror``."""
    state = view.state(cell)
    if state is None:
        return f"unread({cell}: {view.why(cell)})"
    how, by = TURN_OPS[turn]
    properties = dict(state.properties)
    if how == "rotate":
        for _quarter in range(by):
            properties = properties_rotated_cw(properties)
    else:
        properties = properties_mirrored(properties, by, block=state.name)
    return state_text(BlockState(state.name, properties))


def _is_torch(view, cell) -> bool:
    state = view.state(cell)
    if state is None:
        return False
    chain = classes_of(state.name)
    return bool(chain) and chain[0] in _TORCH_CLASSES


def answer(view, token: str, center, memo: dict | None = None) -> str:
    """The model's answer to ``token`` over ``view``, as the token the game
    answers with: the probe's Java ``ask`` makes each kind's call of the
    game, and this the model call it is held to.

    The center is the cell a token with no ``@x,y,z`` is asked at. ``memo``,
    a dict kept for one case, holds the one :func:`next_update` each cell's
    ``shape`` and ``neighbor`` questions share, worked out over a view that
    keeps the entity queries it made. A :data:`SEEING` question's answer
    ends with every entity query the model made for it, as the game's does:
    the neighbor question's those its update made, any other's those it
    makes over a fresh :class:`_Seeing` view of its own. What the model
    refuses (``NBTError``, ``Refused``) comes back as a ``refused(...)``
    token, so a disagreement names it rather than stopping the run."""
    ask = parse_ask(token)
    c = tuple(center) if ask.cell is None else ask.cell
    if ask.kind in SEEING and ask.kind != "neighbor":
        seeing = _Seeing(view)
        return _answer(seeing, ask.kind, ask.args, c, None) + seeing.saw()
    return _answer(view, ask.kind, ask.args, c, memo)


def _answer(view, kind: str, args: tuple, c, memo) -> str:
    """:func:`answer` for the question ``kind`` with ``args`` at the cell
    ``c``."""
    r = redstone
    try:
        if kind == "conn":
            return _value(r.wire_sides(view, c))
        if kind == "side":
            return _value(r.wire_side(view, c, args[0]))
        if kind == "shape":
            return _shape(_update(view, c, memo)[0], args[0])
        if kind == "neighbor":
            update, seeing = _update(view, c, memo)
            return _neighbor(update) + seeing.saw()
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
        if kind == "cout":
            return _value(r.comparator_output(view, c))
        if kind == "con":
            return _value(r.turns_on(view, c))
        if kind == "out":
            return _value(r.stored_output(view, c))
        if kind == "tick":
            return _tick(view, c)
        if kind == "analog":
            return _analog(view, c, args[0])
        if kind == "ticks":
            return _value(r.ticker(view, c))
        if kind == "cont":
            return _container(view, c)
        if kind == "chain":
            return _value(r.rail_chain(view, c, args[0] == "f"))
        if kind == "turn":
            return _turned(view, c, args[0])
    except (NBTError, Refused) as refused:
        return f"refused({refused})"
    raise NBTError(f"{kind!r}: no model call for it")  # pragma: no cover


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


def tile_items(tiles) -> list:
    """``tiles`` (``{(x, y, z): TagCompound}``, or None) as the fixture and
    the probe's exchange write them: ``[x, y, z, snbt]`` items in ``(y, z,
    x)`` order, each tag in the game's own ``Tag.toString()`` form
    (:func:`heaton_voxel.snbt.to_snbt`); empty for no tiles."""
    return [[cell[0], cell[1], cell[2], to_snbt(tiles[cell])]
            for cell in sorted(tiles or {}, key=lambda c: (c[1], c[2], c[0]))]


def inputs_line(sweep: str, index: int, center, cells, asks, tiles=None) -> str:
    """The canonical text of a case's inputs: ``[sweep, index, center,
    cells, asks]`` as compact JSON, each cell ``[x, y, z, state text]``,
    air left out, in ``(y, z, x)`` order, and where the case carries tiles
    their :func:`tile_items` after the asks. A case with none is the line it
    was before a case could carry tiles, so a sweep with none keeps its
    digest. A sweep's ``inputs`` digest is taken over these lines, in index
    order."""
    line = [sweep, index, list(center), _ordered(cells), list(asks)]
    if tiles:
        line.append(tile_items(tiles))
    return json.dumps(line, separators=(",", ":"))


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
    their order. A case of a hand sweep (:data:`HAND_SWEEPS`) has its
    ``name`` and the answers a person stated (``expect``); a case of a
    settle sweep (:data:`SETTLE_SWEEPS`) its ``circuit``, its ``kind``, the
    lever thrown (``driver``), the circuit as written before the model
    settled it (``written``, the rest case's alone) and every load's
    reading (``loads``, ``{(x, y, z): reading}``, one of
    :data:`LOAD_READINGS`). A case holding a block entity carries its
    ``tiles`` (``{(x, y, z): TagCompound}``, each at a cell it lists),
    which the game loaded before each question; None where it holds
    none. An ``item_settle`` rest case's ``written`` cells were written
    with the same tiles but for its comparators', which the grammar writes
    at an ``OutputSignal`` of 0: its ``tiles`` hold what the model settled
    them to."""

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
    tiles: dict | None = None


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


def _tiles_of(items, cells, where) -> dict:
    """A case's tiles, read: ``[x, y, z, snbt]`` items, each at a cell the
    case lists, once, its text a compound written as the game writes it."""
    if not isinstance(items, list) or not items:
        raise NBTError(f"{where}: tiles are a list of [x, y, z, snbt] tiles, "
                       f"left out where a case has none")
    tiles = {}
    for item in items:
        if (not isinstance(item, list) or len(item) != 4
                or not all(isinstance(v, int) and not isinstance(v, bool)
                           for v in item[:3])
                or not isinstance(item[3], str)):
            raise NBTError(f"{where}: {item!r} is no [x, y, z, snbt] tile")
        cell = (item[0], item[1], item[2])
        if cell not in cells:
            raise NBTError(f"{where}: a tile at {cell}, a cell the case does not "
                           f"list")
        if cell in tiles:
            raise NBTError(f"{where}: two tiles at {cell}")
        try:
            tag = parse_snbt(item[3])
        except NBTError as broken:
            raise NBTError(f"{where}: the tile at {cell} is no tag: {broken}") from None
        if not isinstance(tag, TagCompound):
            raise NBTError(f"{where}: the tile at {cell} is a {type(tag).__name__}, "
                           f"not a compound")
        if to_snbt(tag) != item[3]:
            raise NBTError(f"{where}: the tile at {cell} is not as the game writes "
                           f"it ({to_snbt(tag)})")
        tiles[cell] = tag
    return tiles


def _whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _digest_text(value) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value))


def _record_of(record, where) -> dict:
    """A sweep's record, checked: a mapping whose ``seed`` is a whole number
    or null, whose ``count``, ``sample`` and ``configurations`` are whole
    numbers, whose ``inputs`` and ``answers`` are sha256 digests as
    :func:`digest` writes them and whose ``strata`` are a list of texts.
    A key may be left out -- a record composed by hand holds what it was
    given -- and one this does not know is kept as it stands."""
    if not isinstance(record, dict):
        raise NBTError(f"{where} is {type(record).__name__}, not a mapping")
    seed = record.get("seed")
    if seed is not None and not _whole(seed):
        raise NBTError(f"{where}: its seed {seed!r} is no whole number")
    for key in ("count", "sample", "configurations"):
        if key in record and not _whole(record[key]):
            raise NBTError(f"{where}: its {key} {record[key]!r} is no whole number")
    for key in ("inputs", "answers"):
        if key in record and not _digest_text(record[key]):
            raise NBTError(f"{where}: its {key} {record[key]!r} is no sha256 digest")
    strata = record.get("strata", [])
    if not isinstance(strata, list):
        raise NBTError(f"{where}: its strata are {type(strata).__name__}, not a list of "
                       f"texts")
    for each in strata:
        if not isinstance(each, str):
            raise NBTError(f"{where}: its strata hold {each!r}, which is no text")
    return record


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
        if len(cell) != 3 or reading not in LOAD_READINGS:
            raise NBTError(f"{where}: {key!r}: {reading!r} is no load's reading: "
                           f"those are {', '.join(LOAD_READINGS)}")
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
    fields = {}
    if "tiles" in raw:
        fields["tiles"] = _tiles_of(raw["tiles"], cells, where)
    asks = _need(raw, "asks", list, where)
    for token in asks:
        parse_ask(token)
    game = _need(raw, "game", list, where)
    if len(game) != len(asks) or not all(isinstance(token, str) for token in game):
        raise NBTError(f"{where}: {len(game)} answers to {len(asks)} questions")
    if sweep in HAND_SWEEPS:
        fields["name"] = _need(raw, "name", str, where)
        expect = _need(raw, "expect", dict, where)
        for token, value in expect.items():
            if token not in asks or not isinstance(value, str):
                raise NBTError(f"{where}: expects {token!r}, which it does not ask")
        fields["expect"] = dict(expect)
    if sweep in SETTLE_SWEEPS:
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
    :class:`Redstone`, every case's cells as states and its tiles as tags.
    ``NBTError`` naming what it cannot read: a key missing or of the wrong
    kind, a sweep or a question it does not know, a sweep's record that is
    no mapping or whose seed, counts, digests or strata are not of their
    kind, a cell naming no state of the table, a tile at a cell the case
    does not list, twice, or that is no compound as the game writes one (an
    empty list of tiles among them: a case with none leaves the key out),
    answers that do not match their questions, a case listed twice."""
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
