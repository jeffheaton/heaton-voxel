"""Parts: the cells a machine is made of, each named by what it does.

A machine is built of parts -- a lever, dust, a repeater, a lamp, and the
plain blocks they stand on -- and a :class:`Part` is one of them: one cell
in the circuit's own coordinates, holding one complete canonical state
(every property its block has, defaults filled, in name order, as
:meth:`~heaton_voxel.blocks.BlockState.canonical` writes it), and the
intent it was named by. :class:`~.circuit.Circuit` gathers parts into a
machine, settles what its neighbors decide -- a dust's sides and power, a
fence's or a stair's shape -- and places it.

**No part takes a raw facing.** A wrong facing is invisible in every
render, and the game's word for a direction is not always the word a
builder means: a repeater's ``facing`` is its *input* side
(``DiodeBlock.getInputSignal`` reads ``pos.relative(FACING)``, javap 26.3),
and a wall torch, a wall lever and a wall button each face *away* from the
block they hang on. So each constructor takes its direction by intent, and
a raw property keyword (``facing=``, ``face=``, ``axis=``, ``rotation=``,
``orientation=``, ``shape=``, ``half=``, ``hinge=``, ``type=``,
``attachment=``, ``north=`` to ``down=``) is a ``TypeError`` naming the
intent argument to use:

* ``Part.block(at, block, casing=False)``: ``block``, every property it
  does not name at its default -- casing, a carrier, a floor, glass;
* ``Part.dust(at, dot=False)``: ``minecraft:redstone_wire``, power 0, all
  four sides ``side`` -- a cross -- or ``none`` with ``dot=True``; the
  circuit derives the sides and settles the power;
* ``Part.repeater(at, toward=d, delay=1, powered=False, locked=False)``:
  ``minecraft:repeater`` whose ``facing`` is the side opposite ``d``, so
  its signal leaves by ``d``;
* ``Part.torch(at, on=x, lit=True)``: ``minecraft:redstone_torch`` on the
  block below (``on="down"``), or ``minecraft:redstone_wall_torch`` on the
  block to its side ``x``, facing away from it;
* ``Part.lever(at, on=x, handle=None, powered=False)``:
  ``minecraft:lever``, ``face=floor`` on ``down``, ``ceiling`` on ``up``,
  and ``wall`` on a block beside it, facing away from that block;
* ``Part.button(at, on=x, block=b, handle=None)``: the button ``b``, hung
  as the lever, unpressed;
* ``Part.plate(at, block=b)``: the pressure plate ``b``, unpressed;
* ``Part.lamp(at, lit=False)``: ``minecraft:redstone_lamp``.

``on=`` is the block a part stands or hangs on. ``handle=`` is which way a
lever or a button on a floor or ceiling lies, the four compass words,
north when left out (the block's own default): its ``facing`` there
decides no signal and no footing, only the shape
(``FaceAttachedHorizontalDirectionalBlock.getConnectedDirection`` reads
``facing`` only for a wall), yet it turns with a frame, so without it a
part could not be turned and stay a part. On a wall the facing follows
from ``on=`` and ``handle=`` is refused.

``powered``, ``locked`` and ``lit`` are the part's **rest values**: play
properties a rule declares, which the circuit keeps as given and the
writer's rest check judges. A button and a plate are written unpressed,
always: a pressed one with no scheduled tick never releases, and a machine
is written with none. Dust power is the one play value the circuit
settles itself, since no rule can be asked to spell it cell by cell.

**What ``Part.block`` takes** is a plain block. The first of these that
applies to a block is why it is not one (:func:`_plain`): any of the
game's airs (a cell kept empty is volume); ``minecraft:structure_void``; a
block that holds a block entity (phase 2's, a comparator among them); one
that holds fluid, a waterlogged state included; a block a part here
writes; any other block that reads a signal -- a piston, a door, TNT, a
rail, a note block -- which is a part with a rest rule of its own when its
phase brings one; a signal source the game aims (an observer, a lightning
rod, a tripwire hook); a target holding the power a hit leaves it, which
only a scheduled tick takes away again, so a target is written at power 0
as a button is written unpressed; slime and honey; a piston arm; and a
block naming a property a block update derives -- a fence's sides, a
stair's shape -- which the circuit settles from its neighbors.

Each mapping is held three ways: to the generated facts of
:mod:`~heaton_voxel.craft.block_facts` (what each state gives off, which
way, what it stands on, what dust joins), to every frame a circuit is
placed by, and to the game itself, by a rig per heading run in its test
server with a twin built to fail (:mod:`.rigs`).

A part read off a world or a schematic is the part its state is
(:func:`_inferred`); a legal state no constructor names -- a pressed
button, a door, an observer -- is kept **as found** (:func:`_found`), a
part no session types.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

from types import MappingProxyType

from ....blocks import BlockState
from ....nbt import NBTError
from ....schem.structure import STRUCTURE_VOID
from ..._plan import as_state, refuse_many
from ...block_facts import (block_entity_of, classes_of, family_of,
                            holds_fluid, mechanics)
from ...block_registry import properties_of
from ...blockinfo import check_state
from ...geometry import COMPASS, OPPOSITE
from ...style import FROM_PALETTE
from .._common import _derived, _empty

__all__ = ["PART_KINDS", "Part"]

#: Every kind of part, in the order :meth:`Circuit.describe` counts them.
#: Append-only: a later phase adds a kind at the end.
PART_KINDS = ("block", "dust", "repeater", "torch", "lever", "button",
              "plate", "lamp", "found")

#: What a torch stands or hangs on: the block below it, or one beside it.
_TORCH_ON = ("down", "north", "south", "east", "west")

#: What a lever or a button hangs on: any of the six.
_HUNG_ON = ("down", "up", "north", "south", "east", "west")

#: The game's own properties a part sets from its intent, refused as
#: keywords so that no direction is ever given in the game's words.
_RAW = frozenset(("facing", "face", "axis", "rotation", "orientation",
                  "shape", "half", "hinge", "type", "attachment", "north",
                  "south", "east", "west", "up", "down"))

#: For each constructor: what it takes, said in its refusal; why a raw
#: property is no argument of it; and its arguments, for any other word.
_TAKES = {
    "block": (
        "the block, its own properties written in it, and casing=",
        "a block's own properties go in the block itself, as "
        "minecraft:oak_stairs[facing=east] names its facing, and the ones "
        "a block update derives -- a fence's sides, a stair's shape -- the "
        "circuit settles from its neighbors",
        "the block and casing="),
    "dust": (
        "dot=, whether a lone dust stays a dot",
        "the circuit derives a dust's sides and power from its neighbors",
        "dot="),
    "repeater": (
        "toward=, the side its signal leaves by",
        "a repeater's facing is its input side in the game, which a facing "
        "given by hand gets backwards",
        "toward=, delay=, powered= and locked="),
    "torch": (
        "on=, the block it stands on or hangs on",
        "a wall torch's facing points away from the block it hangs on, "
        "which a facing given by hand gets backwards",
        "on= and lit="),
    "lever": (
        "on=, the block it hangs on, and handle=, which way it lies on a "
        "floor or ceiling",
        "a lever's face and facing follow from the block it hangs on, and "
        "on a wall it faces away from it, which a facing given by hand gets "
        "backwards",
        "on=, handle= and powered="),
    "button": (
        "on=, the block it hangs on, and handle=, which way it lies on a "
        "floor or ceiling",
        "a button's face and facing follow from the block it hangs on, and "
        "on a wall it faces away from it, which a facing given by hand gets "
        "backwards",
        "on=, block= and handle="),
    "plate": (
        "block=, one of the game's pressure plates",
        "a plate stands on the block below it and has no side to aim",
        "block="),
    "lamp": (
        "lit=, its rest value",
        "a lamp has no side to aim",
        "lit="),
}

#: The rest values each constructor takes as a flag, at their defaults:
#: what a part's repr leaves out.
_REST = {
    ("block", "casing"): False,
    ("dust", "dot"): False,
    ("repeater", "powered"): False,
    ("repeater", "locked"): False,
    ("torch", "lit"): True,
    ("lever", "powered"): False,
    ("lamp", "lit"): False,
}

#: The classes whose blocks a part here writes, each to the part that
#: writes it: what Part.block sends to that part instead.
_PART_CLASSES = MappingProxyType({
    "RedstoneWireBlock": "dust",
    "RepeaterBlock": "repeater",
    "RedstoneTorchBlock": "torch",
    "RedstoneWallTorchBlock": "torch",
    "LeverBlock": "lever",
    "ButtonBlock": "button",
    "BasePressurePlateBlock": "plate",
    "RedstoneLampBlock": "lamp",
})

#: The comparator's class: a signal reader holding a block entity, whose
#: part comes in phase 2 with the block entity.
_COMPARATOR = "ComparatorBlock"

#: A piston's arm, which stands only with its piston.
_PISTON_HEAD = "PistonHeadBlock"

#: The signal readers a later phase brings a part for, by a class in each
#: one's chain: the part and the phase.
_READERS_PLANNED = MappingProxyType({
    "PistonBaseBlock": "Part.piston, phase 3",
    "NoteBlock": "Part.note, phase M1",
    "CopperBulbBlock": "Part.bulb, phase M1",
    "TntBlock": "Part.tnt, phase M6",
    "BaseRailBlock": "Part.rails, phase M4",
    "DoorBlock": "doors, trapdoors and gates, phase M1",
    "TrapDoorBlock": "doors, trapdoors and gates, phase M1",
    "FenceGateBlock": "doors, trapdoors and gates, phase M1",
})

#: The aimed signal sources a later phase brings a part for.
_SOURCES_PLANNED = MappingProxyType({
    "ObserverBlock": "Part.observer, phase 4 or M1",
})

#: The properties that aim a block: a signal source that has one gives
#: its signal some way, which only an intent can name.
_AIMED = frozenset(("facing", "face", "axis", "rotation", "orientation"))

#: A target's class. Its ``power`` is what a projectile's hit leaves it,
#: and only the tick the hit schedules takes it away (``TargetBlock.tick``;
#: ``onPlace`` clears it too, telling no neighbor, where no tick is
#: scheduled; javap 26.3). So a target written here with power stays
#: powered, since no tick is written with it, while the game's own
#: structure placement puts it at 0: a circuit writes one at rest, at power
#: 0. It is the one plain signal source with a state that gives another
#: signal than its block does at rest.
_TARGET = "TargetBlock"


class _Needed:
    """The default of an intent argument a constructor cannot do without,
    so that leaving it out says which one it is."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "<needed>"


_NEEDED = _Needed()


def _cell(value, what: str) -> tuple[int, int, int]:
    """``value`` as three whole numbers, or an NBTError naming ``what``
    (a bool is no whole number)."""
    try:
        a, b, c = value
    except (TypeError, ValueError):
        raise NBTError(f"{what} must be three whole numbers, got "
                       f"{value!r}") from None
    for part in (a, b, c):
        if isinstance(part, bool) or not isinstance(part, int):
            raise NBTError(f"{what} must be three whole numbers, got "
                           f"{value!r}")
    return a, b, c


def _flag(value, what: str) -> bool:
    """``value`` if it is True or False, else an NBTError naming ``what``."""
    if not isinstance(value, bool):
        raise NBTError(f"{what} must be True or False, got {value!r}")
    return value


def _text(flag: bool) -> str:
    """A flag as the game writes it in a state."""
    return "true" if flag else "false"


def _bare(text: str) -> str:
    """A block's text without the ``minecraft:`` namespace, as a circuit
    says it in words."""
    return text[len("minecraft:"):] if text.startswith("minecraft:") else text


def _refuse_raw(kind: str, raw: dict) -> None:
    """Refuse every keyword a constructor does not take, a raw property
    above all, naming the intent argument to use instead."""
    if not raw:
        return
    keys = sorted(raw)
    takes, why, arguments = _TAKES[kind]
    named = " or ".join(f"{key}=" for key in keys)
    if not _RAW.intersection(keys):
        why = f"Part.{kind}'s arguments are {arguments}"
    raise TypeError(f"Part.{kind} takes {takes}, and no {named}: {why}")


def _needed(value, kind: str, argument: str, what: str) -> None:
    """Refuse an intent argument left out, saying what it is for."""
    if value is _NEEDED:
        raise TypeError(f"Part.{kind} needs {argument}=, {what}")


def _toward(value, kind: str) -> str:
    """``value`` if it is a compass word, the side a signal leaves by."""
    if not isinstance(value, str) or value not in COMPASS:
        raise NBTError(f"Part.{kind}'s toward is one of north, south, east, "
                       f"west -- the side its signal leaves by -- not "
                       f"{value!r}")
    return value


def _hung(on, handle, noun: str) -> tuple[str, str, str | None]:
    """``(face, facing, handle)`` for a lever or a button hung ``on`` a
    block: ``handle`` the way it lies on a floor or ceiling (north if left
    out), and None on a wall, where it faces away from the block."""
    if not isinstance(on, str) or on not in _HUNG_ON:
        raise NBTError(f"a {noun} hangs on the block below it, above it or "
                       f"beside it, so on= is down, up, north, south, east "
                       f"or west, not {on!r}")
    if on in ("down", "up"):
        if handle is None:
            handle = "north"
        elif not isinstance(handle, str) or handle not in COMPASS:
            raise NBTError(f"handle= is one of north, south, east, west -- "
                           f"which way a {noun} on a floor or ceiling lies "
                           f"-- not {handle!r}")
        return ("floor" if on == "down" else "ceiling"), handle, handle
    if handle is not None:
        raise NBTError("handle= says which way a lever or button on a floor "
                       "or ceiling lies; one on a wall faces away from it, "
                       "so leave handle out")
    return "wall", OPPOSITE[on], None


def _given(block, where: str) -> BlockState:
    """One exact block, as a caller names it: an id, a
    :class:`~heaton_voxel.blocks.BlockState` or ``(name, properties)``,
    held to the game's own registry (:func:`~heaton_voxel.craft.blockinfo.
    check_state`, whose IllegalBlock names what is wrong and the nearest
    real spellings). A :class:`~heaton_voxel.craft.style.Mix`, a
    :class:`~heaton_voxel.craft.style.Material`, ``FROM_PALETTE`` and None
    are a TypeError: a part is one block, named at the call. Malformed
    text raises the parser's ValueError."""
    if block is FROM_PALETTE:
        raise TypeError(f"{where} is named at the call, not read from a "
                        f"Builder's palette: pass the block's id")
    if block is None:
        raise TypeError(f"{where} is None, which names no block")
    refuse_many(block)
    if not isinstance(block, (str, BlockState, tuple)):
        raise TypeError(f"{where} is a block -- an id, a BlockState or "
                        f"(name, properties) -- not {block!r}")
    return check_state(block)


def _unsaid(state: BlockState, keys, where: str, why: str) -> None:
    """Refuse a block naming a property the part sets itself."""
    named = [key for key in keys if key in state.properties]
    if named:
        raise NBTError(f"{where} {state} names {', '.join(named)}, which the "
                       f"part sets: {why}")


def _without_derived(state: BlockState) -> BlockState:
    """``state`` less the properties a block update derives
    (:func:`~heaton_voxel.craft.build._common._derived`), which a circuit
    settles from its neighbors."""
    skip = _derived(state.name)
    if not skip:
        return state
    return BlockState(state.name, {key: value for key, value
                                   in state.properties.items()
                                   if key not in skip})


def _plain(state) -> str | None:
    """Why :meth:`Part.block` refuses ``state``, or None for a plain block
    it takes: the first of these that applies, read off the generated
    facts.

    1. any of the game's airs: a cell kept empty is volume;
    2. ``minecraft:structure_void``;
    3. a block that holds a block entity, which a circuit carries from
       phase 2 -- for the comparator, which holds one, named as
       ``Part.comparator``, its own part in that phase;
    4. a state that holds fluid, a waterlogged one included;
    5. a block a part here writes, named by the part to use;
    6. any other block that reads a signal (``family_of``), with the part
       and phase that bring one where one is planned;
    7. a signal source the game aims: one with a ``facing``, ``face``,
       ``axis``, ``rotation`` or ``orientation`` among its block's
       properties (an observer, a lightning rod, a tripwire hook);
    8. a target with power: what a hit leaves it, which only a scheduled
       tick takes away, and a circuit writes none, as a button is written
       unpressed;
    9. a sticky block, slime and honey;
    10. a piston's arm;
    11. a state naming a property a block update derives
        (:func:`~heaton_voxel.craft.build._common._derived`): the circuit
        settles those from its neighbors.

    A signal source with nothing to aim -- a block of redstone, a target
    at power 0 -- is plain, and so are a block that takes random ticks and
    one that falls: whether it stands is the writer's audit."""
    state = as_state(state)
    name = state.name
    if _empty(state):
        return "a cell kept empty is volume"
    if name == STRUCTURE_VOID:
        return ("a circuit leaves no cell to the world: a cell kept empty "
                "is volume, and one the world must hold waits for expects")
    classes = classes_of(name)
    if _COMPARATOR in classes:
        return ("use Part.comparator, phase 2: it holds a block entity, "
                "which a circuit carries from phase 2")
    if block_entity_of(name) is not None:
        return "it holds a block entity, which a circuit carries from phase 2"
    if holds_fluid(name, state.properties):
        return ("water a circuit holds is captured from the game (phase 5, "
                "M3); lava, never")
    part = next((_PART_CLASSES[simple] for simple in classes
                 if simple in _PART_CLASSES), None)
    if part is not None:
        return f"use Part.{part}"
    if family_of(name) is not None:
        why = ("a block that reads a signal is a part with a rest rule; "
               "none for it yet")
        planned = next((_READERS_PLANNED[simple] for simple in classes
                        if simple in _READERS_PLANNED), None)
        return why if planned is None else f"{why}: {planned}"
    found = mechanics(name, state.properties)
    if found.source and _AIMED.intersection(properties_of(name) or ()):
        why = ("a signal source with a facing is named by intent; not a "
               "part yet")
        planned = next((_SOURCES_PLANNED[simple] for simple in classes
                        if simple in _SOURCES_PLANNED), None)
        return why if planned is None else f"{why}: {planned}"
    if (_TARGET in classes
            and state.canonical().properties.get("power") != "0"):
        return ("a target's power is what a hit leaves it, and with no "
                "scheduled tick it stays powered: write it at power 0")
    if found.sticky:
        return "use Part.slime or Part.honey, phase 3"
    if _PISTON_HEAD in classes:
        return "a piston arm stands with its piston: phase 3"
    derived = _derived(name)
    named = sorted(key for key in state.properties if key in derived)
    if named:
        return (f"it names {', '.join(named)}, which the circuit derives "
                f"from its neighbors")
    return None


class Part:
    """One cell of a machine, named by what it does.

    Made by its constructors -- :meth:`block`, :meth:`dust`,
    :meth:`repeater`, :meth:`torch`, :meth:`lever`, :meth:`button`,
    :meth:`plate`, :meth:`lamp` -- each writing exactly one cell, ``at``, a
    local ``(across, up, out)`` of the circuit, with one complete canonical
    state; the module docstring has what each writes. ``at`` is
    positional and every intent argument keyword-only. A cell that is not
    three whole numbers is an ``NBTError``; a raw property keyword, any
    other keyword, and an intent argument left out are a ``TypeError``
    naming the intent argument to use; a word, a delay or a flag a part
    does not take is an ``NBTError`` naming the ones it does; a block the
    game lacks, or a property or value its block does not take, is an
    :class:`~heaton_voxel.craft.errors.IllegalBlock`.

    ``kind`` is one of :data:`PART_KINDS`; ``cells`` maps ``at`` to the
    state written, read-only; ``casing`` marks a plain block as the casing
    a rule may swap for another of its class; ``intent`` is the intent
    arguments, as given and defaulted, read-only -- ``handle`` only for a
    lever or a button on a floor or ceiling, and a plain block's ``block``
    as the state it writes, less the properties the circuit derives, so
    two spellings of one block are one part.

    Immutable and hashable: two parts are equal when their kind, cells,
    casing and intent are. A copy is the part itself, and a pickle
    rebuilds it through its constructor.
    """

    __slots__ = ("_kind", "_at", "_cells", "_casing", "_intent")

    def __init__(self, *args, **kwargs):
        raise TypeError("a part is made by what it does: Part.block, "
                        "Part.dust, Part.repeater, Part.torch, Part.lever, "
                        "Part.button, Part.plate or Part.lamp")

    def __setattr__(self, name, value):
        raise AttributeError("a Part is immutable")

    def __delattr__(self, name):
        raise AttributeError("a Part is immutable")

    # A value copies as itself, and pickles through its constructor.
    def __copy__(self) -> "Part":
        return self

    def __deepcopy__(self, memo) -> "Part":
        return self

    def __reduce__(self):
        return _rebuilt_part, (self._kind, self._at,
                               tuple(self._intent.items()))

    # -- what it is ----------------------------------------------------------

    @property
    def kind(self) -> str:
        """Which constructor made it: one of :data:`PART_KINDS`."""
        return self._kind

    @property
    def at(self) -> tuple[int, int, int]:
        """The cell it was made at, local to its circuit."""
        return self._at

    @property
    def cells(self):
        """``{local cell: BlockState}``: the one cell it writes, with its
        complete canonical state. Read-only."""
        return self._cells

    @property
    def casing(self) -> bool:
        """Whether its cell is casing: a plain block a rule may swap for
        another the generated facts cannot tell from it."""
        return self._casing

    @property
    def intent(self):
        """The intent arguments it was made with, as given and defaulted.
        Read-only."""
        return self._intent

    # -- comparing -----------------------------------------------------------

    def _key(self) -> tuple:
        return (self._kind, tuple(self._cells.items()), self._casing,
                tuple(sorted(self._intent.items())))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Part):
            return NotImplemented
        return self._key() == other._key()

    def __hash__(self) -> int:
        return hash((Part, self._key()))

    # -- words ---------------------------------------------------------------

    def describe(self) -> str:
        """The part in words, its block without the ``minecraft:``
        namespace: ``"repeater at (3, 0, 0) toward east, delay 1"``."""
        at, intent, kind = self._at, self._intent, self._kind
        if kind == "block":
            text = f"{_bare(intent['block'])} at {at}"
            return f"{text}, casing" if self._casing else text
        if kind == "dust":
            text = f"dust at {at}"
            return f"{text}, kept a dot" if intent["dot"] else text
        if kind == "repeater":
            text = (f"repeater at {at} toward {intent['toward']}, "
                    f"delay {intent['delay']}")
            if intent["powered"]:
                text += ", powered"
            if intent["locked"]:
                text += ", locked"
            return text
        if kind == "torch":
            text = f"torch at {at} {_resting(intent['on'])}"
            return text if intent["lit"] else f"{text}, unlit"
        if kind == "lever":
            text = f"lever at {at} {_resting(intent['on'])}"
            if "handle" in intent:
                text += f", handle {intent['handle']}"
            return f"{text}, on" if intent["powered"] else f"{text}, off"
        if kind == "button":
            text = f"{_bare(intent['block'])} at {at} {_resting(intent['on'])}"
            if "handle" in intent:
                text += f", handle {intent['handle']}"
            return text
        if kind == "plate":
            return f"{_bare(intent['block'])} at {at}"
        if kind == "lamp":
            return f"lamp at {at}, lit" if intent["lit"] else f"lamp at {at}"
        return f"{_bare(intent['state'])} at {at}, as found"

    def __repr__(self) -> str:
        if self._kind == "found":
            return f"<Part as found at {self._at}: {self._intent['state']}>"
        shown = [repr(self._at)]
        for key, value in self._intent.items():
            if _REST.get((self._kind, key), None) is value:
                continue
            if self._kind == "block" and key == "block":
                shown.append(repr(value))
            else:
                shown.append(f"{key}={value!r}")
        return f"Part.{self._kind}({', '.join(shown)})"

    # -- the constructors ----------------------------------------------------

    @classmethod
    def block(cls, at, block=_NEEDED, *, casing: bool = False,
              **raw) -> "Part":
        """A plain block -- casing, a carrier, a floor, glass -- at ``at``:
        ``block``, an id, a :class:`~heaton_voxel.blocks.BlockState` or
        ``(name, properties)``, with every property it does not name at
        its default. A property a block update derives -- a fence's sides,
        a stair's shape -- is the circuit's to settle, so the block may not
        name one. ``casing=True`` marks the cell as casing: a rule's
        declaration that any block the generated facts cannot tell from
        this one would do (``Circuit.class_digest``).

        A block that is not plain is an ``NBTError`` saying why and which
        part to use instead (the module docstring lists them)."""
        _refuse_raw("block", raw)
        if block is _NEEDED:
            raise TypeError("Part.block needs the block it writes: "
                            "Part.block(at, block)")
        cell = _cell(at, "a part's cell")
        casing = _flag(casing, "casing")
        state = _given(block, "Part.block's block")
        why = _plain(state)
        if why is not None:
            raise NBTError(f"Part.block takes a plain block -- casing, a "
                           f"carrier, a floor, glass -- and {state} is not "
                           f"one: {why}")
        written = state.canonical()
        return _made("block", cell, written,
                     {"block": str(_without_derived(written)),
                      "casing": casing}, casing=casing)

    @classmethod
    def dust(cls, at, *, dot: bool = False, **raw) -> "Part":
        """Redstone dust at ``at``, written provisionally: power 0, and all
        four sides ``side`` -- a cross, which powers the blocks beside it
        -- or, with ``dot=True``, all four ``none``, the game's own default
        and a dust that powers nothing beside it. The circuit derives the
        sides from its neighbors by the game's wire rule and settles the
        power; a dot that anything joins is refused there."""
        _refuse_raw("dust", raw)
        cell = _cell(at, "a part's cell")
        dot = _flag(dot, "dot")
        side = "none" if dot else "side"
        state = BlockState("minecraft:redstone_wire", {
            "east": side, "north": side, "power": "0", "south": side,
            "west": side}).canonical()
        return _made("dust", cell, state, {"dot": dot})

    @classmethod
    def repeater(cls, at, *, toward=_NEEDED, delay: int = 1,
                 powered: bool = False, locked: bool = False,
                 **raw) -> "Part":
        """A repeater at ``at`` whose signal leaves by ``toward``, one of
        the four compass words: its ``facing`` is the side opposite, since
        the game's ``facing`` is a repeater's input side. ``delay`` is 1
        to 4, two to eight game ticks; ``powered`` and ``locked`` are rest
        values, kept as given."""
        _refuse_raw("repeater", raw)
        _needed(toward, "repeater", "toward", "the side its signal leaves by")
        cell = _cell(at, "a part's cell")
        toward = _toward(toward, "repeater")
        if isinstance(delay, bool) or not isinstance(delay, int) \
                or not 1 <= delay <= 4:
            raise NBTError(f"a repeater's delay is 1 to 4 -- two to eight "
                           f"game ticks -- not {delay!r}")
        powered = _flag(powered, "powered")
        locked = _flag(locked, "locked")
        state = BlockState("minecraft:repeater", {
            "delay": str(delay), "facing": OPPOSITE[toward],
            "locked": _text(locked), "powered": _text(powered)}).canonical()
        return _made("repeater", cell, state,
                     {"toward": toward, "delay": delay, "powered": powered,
                      "locked": locked})

    @classmethod
    def torch(cls, at, *, on=_NEEDED, lit: bool = True, **raw) -> "Part":
        """A redstone torch at ``at``, standing on the block below it
        (``on="down"``, ``minecraft:redstone_torch``) or hanging on the
        block to its side ``on`` (``minecraft:redstone_wall_torch``, facing
        away from it). ``lit`` is its rest value, kept as given."""
        _refuse_raw("torch", raw)
        _needed(on, "torch", "on", "the block it stands on or hangs on")
        cell = _cell(at, "a part's cell")
        if not isinstance(on, str) or on not in _TORCH_ON:
            raise NBTError(f"a redstone torch stands on the block below it "
                           f"or hangs on the side of one, so on= is down, "
                           f"north, south, east or west, not {on!r}")
        lit = _flag(lit, "lit")
        if on == "down":
            state = BlockState("minecraft:redstone_torch", {"lit": _text(lit)})
        else:
            state = BlockState("minecraft:redstone_wall_torch", {
                "facing": OPPOSITE[on], "lit": _text(lit)})
        return _made("torch", cell, state.canonical(), {"on": on, "lit": lit})

    @classmethod
    def lever(cls, at, *, on=_NEEDED, handle: str | None = None,
              powered: bool = False, **raw) -> "Part":
        """A lever at ``at``, hanging on the block ``on`` -- below it on a
        floor, above it on a ceiling, or on the side of one, facing away
        from it. ``handle`` is which way a floor or ceiling lever lies,
        north if left out, and refused on a wall. ``powered`` is its rest
        value: off unless said."""
        _refuse_raw("lever", raw)
        _needed(on, "lever", "on", "the block it hangs on")
        cell = _cell(at, "a part's cell")
        face, facing, handle = _hung(on, handle, "lever")
        powered = _flag(powered, "powered")
        state = BlockState("minecraft:lever", {
            "face": face, "facing": facing,
            "powered": _text(powered)}).canonical()
        intent = {"on": on}
        if handle is not None:
            intent["handle"] = handle
        intent["powered"] = powered
        return _made("lever", cell, state, intent)

    @classmethod
    def button(cls, at, *, on=_NEEDED, block=_NEEDED,
               handle: str | None = None, **raw) -> "Part":
        """A button at ``at``: ``block``, one of the game's buttons, hung
        as :meth:`lever` hangs, on ``on`` with ``handle``. It is written
        unpressed, always: a pressed button with no scheduled tick never
        releases."""
        _refuse_raw("button", raw)
        _needed(on, "button", "on", "the block it hangs on")
        _needed(block, "button", "block", "one of the game's buttons")
        cell = _cell(at, "a part's cell")
        face, facing, handle = _hung(on, handle, "button")
        given = _given(block, "Part.button's block")
        if "ButtonBlock" not in classes_of(given.name):
            raise NBTError(f"Part.button's block is a button, and "
                           f"{given.name} is not one")
        _unsaid(given, ("face", "facing", "powered"), "Part.button's block",
                "on= says where it hangs, and a button is written unpressed")
        state = BlockState(given.name, {
            "face": face, "facing": facing, "powered": "false"}).canonical()
        intent = {"on": on, "block": given.name}
        if handle is not None:
            intent["handle"] = handle
        return _made("button", cell, state, intent)

    @classmethod
    def plate(cls, at, *, block=_NEEDED, **raw) -> "Part":
        """A pressure plate at ``at``, standing on the block below it:
        ``block``, one of the game's pressure plates, at its block's
        defaults -- unpressed, ``powered=false`` or ``power=0``."""
        _refuse_raw("plate", raw)
        _needed(block, "plate", "block", "one of the game's pressure plates")
        cell = _cell(at, "a part's cell")
        given = _given(block, "Part.plate's block")
        if "BasePressurePlateBlock" not in classes_of(given.name):
            raise NBTError(f"Part.plate's block is a pressure plate, and "
                           f"{given.name} is not one")
        _unsaid(given, ("powered", "power"), "Part.plate's block",
                "a plate is written unpressed, at its block's defaults")
        state = BlockState(given.name).canonical()
        return _made("plate", cell, state, {"block": given.name})

    @classmethod
    def lamp(cls, at, *, lit: bool = False, **raw) -> "Part":
        """A redstone lamp at ``at``. ``lit`` is its rest value, kept as
        given: unlit unless said."""
        _refuse_raw("lamp", raw)
        cell = _cell(at, "a part's cell")
        lit = _flag(lit, "lit")
        state = BlockState("minecraft:redstone_lamp", {"lit": _text(lit)})
        return _made("lamp", cell, state.canonical(), {"lit": lit})


def _resting(on: str) -> str:
    """Where a part stands or hangs, in words."""
    if on == "down":
        return "on the block below it"
    if on == "up":
        return "on the block above it"
    return f"on the block to its {on}"


def _made(kind: str, cell, state: BlockState, intent: dict, *,
          casing: bool = False) -> Part:
    """A part, its slots set past the immutability guard."""
    part = object.__new__(Part)
    set_ = object.__setattr__
    set_(part, "_kind", kind)
    set_(part, "_at", cell)
    set_(part, "_cells", MappingProxyType({cell: state}))
    set_(part, "_casing", casing)
    set_(part, "_intent", MappingProxyType(dict(intent)))
    return part


def _rebuilt_part(kind: str, at, intent) -> Part:
    """A part rebuilt through the constructor named by ``kind``, which is
    how one unpickles: a found part through :func:`_found`."""
    intent = dict(intent)
    if kind == "found":
        return _found(at, intent["state"])
    return getattr(Part, kind)(at, **intent)


def _found(at, state) -> Part:
    """A part of kind ``"found"``: ``state``, a block the game has, kept at
    ``at`` as it stands -- what :meth:`Circuit.read` and
    :meth:`Circuit.from_schematic` give a block no constructor names, a
    pressed button, a door, an observer. Its state is complete and
    canonical, and its intent ``{"state": <that state's text>}``.

    Not a constructor a session types: the rule against raw facings
    stands. Refused: an id the game lacks, or a property or value its
    block does not take (IllegalBlock); any of the game's airs, a
    structure void and a block that holds a block entity (``NBTError``),
    none of which a phase-1 circuit holds."""
    cell = _cell(at, "a part's cell")
    state = check_state(state).canonical()
    if _empty(state):
        raise NBTError(f"{cell} holds {state.name}, which is no part: a cell "
                       f"kept empty is volume")
    if state.name == STRUCTURE_VOID:
        raise NBTError(f"{cell} holds {state.name}, which is no part: a "
                       f"circuit leaves no cell to the world")
    if block_entity_of(state.name) is not None:
        raise NBTError(f"{cell} holds {state}, which holds a block entity: "
                       f"a circuit carries one from phase 2")
    return _made("found", cell, state, {"state": str(state)})


def _hanging(properties: dict) -> dict:
    """The ``on`` and ``handle`` a lever's or a button's state was hung
    by: a floor or ceiling one lies its ``facing`` way, and a wall one
    faces away from the block it hangs on."""
    face, facing = properties["face"], properties["facing"]
    if face == "floor":
        return {"on": "down", "handle": facing}
    if face == "ceiling":
        return {"on": "up", "handle": facing}
    return {"on": OPPOSITE[facing]}


def _named_part(cell, state: BlockState, classes) -> Part | None:
    """The part a constructor makes of ``state`` (canonical), or None for
    a block no part between the repeater and the lamp writes -- or one
    whose state that part's constructor will not write, a pressed button
    or a pressed plate."""
    p = state.properties
    if "RepeaterBlock" in classes:
        return Part.repeater(cell, toward=OPPOSITE[p["facing"]],
                             delay=int(p["delay"]),
                             powered=p["powered"] == "true",
                             locked=p["locked"] == "true")
    if "RedstoneWallTorchBlock" in classes:
        return Part.torch(cell, on=OPPOSITE[p["facing"]],
                          lit=p["lit"] == "true")
    if "RedstoneTorchBlock" in classes:
        return Part.torch(cell, on="down", lit=p["lit"] == "true")
    if "LeverBlock" in classes:
        return Part.lever(cell, **_hanging(p), powered=p["powered"] == "true")
    if "ButtonBlock" in classes and p.get("powered") == "false":
        return Part.button(cell, block=state.name, **_hanging(p))
    if ("BasePressurePlateBlock" in classes
            and p.get("powered", "false") == "false"
            and p.get("power", "0") == "0"):
        return Part.plate(cell, block=state.name)
    if "RedstoneLampBlock" in classes:
        return Part.lamp(cell, lit=p["lit"] == "true")
    return None


def _inferred(at, state) -> Part:
    """The part ``state`` is, at ``at``: the first of these that applies.

    1. dust: :meth:`Part.dust`, a dot where all four of its sides are
       ``none``. Its sides and power are the circuit's to settle.
    2. to 8. a repeater, a wall torch, a standing torch, a lever, an
       unpressed button, an unpressed plate or a lamp: the constructor that
       writes it, its intent read off the state -- taken only when what the
       constructor writes is ``state`` exactly, so a state no constructor
       writes is kept as found, never forced.
    9. a plain block (:func:`_plain`), once the properties a block update
       derives are left to the circuit: :meth:`Part.block`.
    10. anything else: :func:`_found`.

    ``state`` is held to the game's registry first (IllegalBlock), and an
    air, a structure void or a block entity is the ``NBTError`` of
    :func:`_found`."""
    cell = _cell(at, "a part's cell")
    state = check_state(state).canonical()
    classes = classes_of(state.name)
    if "RedstoneWireBlock" in classes:
        properties = state.properties
        return Part.dust(cell, dot=all(properties[side] == "none"
                                       for side in COMPASS))
    try:
        named = _named_part(cell, state, classes)
    except NBTError:
        named = None
    if named is not None:
        return named if named.cells[cell] == state else _found(cell, state)
    reset = _without_derived(state)
    if _plain(reset) is None:
        return Part.block(cell, reset)
    return _found(cell, state)
