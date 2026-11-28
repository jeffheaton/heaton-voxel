"""What an item is, as the judged tier reads it: the item half of what
:mod:`~heaton_voxel.craft.blockinfo` is for blocks.

What a container, a stack or an entity holds is named by the ids of four of
the game's registries (:data:`KINDS`): its items, its entity types, its
block entity types and its data components. What the game does with an id
it lacks is shown for an item: given a container holding a stack of an item
it does not have, it leaves that stack out of the container and logs it
(:class:`~heaton_voxel.craft.errors.IllegalItem` names the witness). These
checks refuse such an id before it is written, each by the tables
:mod:`~heaton_voxel.craft.item_registry` holds, which
``tools/generate_item_registry.py`` reads out of the game's own data
generator and its jar.

Each check takes a whole id or a bare one, which is minecraft's, as is one
with nothing before its colon: the game's own reader splits a name at its
first colon and gives the default namespace to what has nothing before it
(``Identifier.bySeparator``, javap, 26.3 and 26.2). It gives back the whole
id, and raises :class:`~heaton_voxel.craft.errors.IllegalItem`, a
:class:`~heaton_voxel.craft.errors.Refused`, naming the id whole however it
was given (a name the game cannot read, as it was given), with the registry
it was held to in ``.kind`` and the real ids nearest it in
``.suggestions``::

    check_item("redstone")                      # 'minecraft:redstone'
    check_item("minecraft:redstone_wire")       # IllegalItem: a block, not an
                                                # item; the item it makes is
                                                # minecraft:redstone
    check_entity("minecraft:hopper_minecart")   # 'minecraft:hopper_minecart'
    check_component("minecraft:custom_name")    # 'minecraft:custom_name'
    check_item("minecraft:poplar_boat", data_version=4903)
                                                # IllegalItem: Minecraft 26.2
                                                # (DataVersion 4903) does not
                                                # have it
    stack_size("redstone")                      # 64

What is refused, in the order :func:`check_id` asks: a name the game's own
reader cannot read, with its lowercase spelling where that is an id of the
kind; one of another namespace, since only the game's own ids are read here;
the empty stack's item, the item registry's default air, which no slot holds
-- told by the registry's own default, ``EMPTY_ITEM``, and never by asking
whether a cell holds air; an id only an older game read had, naming that
game; a block named as an item, told the item the game makes of it, or that
it makes none; any other id the game does not have, with the nearest real
spellings, best first, by the rule
:func:`~heaton_voxel.craft.blockinfo.check_state` finds them by; an entity
type the game never saves in a chunk, and a data component it never saves;
and, given the DataVersion of the chunk an id goes into, an id that chunk's
game lacks. A DataVersion the registry was not read at is a plain
:class:`~heaton_voxel.craft.errors.Refused`: what another game's chunks hold
is never guessed at. No suggestion, a lowercase spelling or a nearest one,
is an entity type or a component the game never saves.

:func:`stack_size` is how many of an item one stack holds when the stack
says nothing else, the item's default ``max_stack_size`` component; a stack
written with its own component of that name holds what that says, which
nothing here reads. A component patch's removal key, an id after a ``!``,
is the caller's to strip before :func:`check_component`.
"""

from __future__ import annotations

import difflib
import re
from functools import lru_cache

from .block_registry import BLOCK_IDS
from .errors import IllegalItem, Refused
from .item_registry import (
    DATA_VERSION,
    EMPTY_ITEM,
    GAME_VERSION,
    KINDS,
    TRANSIENT_COMPONENTS,
    UNSAVED_ENTITIES,
    VERSIONS,
    game_of,
    ids,
    item_of,
    lacks,
    last_held,
    max_stack_size,
)

__all__ = ["KINDS", "check_id", "check_item", "check_entity",
           "check_block_entity", "check_component", "stack_size"]

#: How a refusal names each kind of id.
_WORDS = {
    "item": "an item",
    "entity": "an entity type",
    "block_entity": "a block entity type",
    "component": "a data component",
}

#: An id as the game's own reader takes one (``Identifier.read``, javap,
#: 26.3 and 26.2): a namespace and a path of the characters its
#: ``validNamespaceChar`` and ``validPathChar`` take, ``/`` in the path too,
#: and an empty path a path (``isValidPath`` is true of one). Its one other
#: refusal, the namespace ``..``, is left to the namespace check, whose words
#: say nothing of reading.
_READABLE = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]*")

#: The one namespace whose ids the registry holds, and the default
#: namespace, which the game's reader gives a name with no colon or with
#: nothing before its first.
_NAMESPACE = "minecraft"


def _listed(parts: list[str]) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    if len(parts) < 2:
        return "".join(parts)
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


@lru_cache(maxsize=None)
def _candidates(kind: str) -> tuple[str, ...]:
    """The ids a refusal of ``kind`` may suggest, sorted: every id of the
    kind but an entity type or a component the game never saves, which no
    suggestion should send a caller to."""
    never = {"entity": UNSAVED_ENTITIES,
             "component": TRANSIENT_COMPONENTS}.get(kind, frozenset())
    return tuple(sorted(ids(kind) - never))


def _nearest(full: str, kind: str) -> list[str]:
    """The real ids of ``kind`` nearest ``full``, best first:
    :mod:`difflib`'s three closest at 0.8, the rule
    :func:`~heaton_voxel.craft.blockinfo.check_state` suggests by."""
    return difflib.get_close_matches(full, _candidates(kind), 3, 0.8)


def _illegal(fault: str, kind: str, suggestions=()) -> IllegalItem:
    """The refusal of one id, its one fault the message."""
    return IllegalItem(fault, [fault], kind=kind, suggestions=suggestions)


def check_id(name: str, kind: str, *, data_version: int | None = None) -> str:
    """``name`` as the whole id of ``kind``, one of :data:`KINDS`, refused
    unless the game has it and keeps it where it would be written.

    ``name`` is a whole id or a bare one, which is minecraft's, as is one
    with nothing before its first ``:``, as the game reads it; the whole id
    comes back either way. ``data_version`` is the DataVersion of the chunk
    the id goes into: an id that chunk's game lacks is refused too, and a
    DataVersion the registry was not read at is refused whatever the id,
    once the id itself has passed.

    Raises ``ValueError`` for a kind that is none of :data:`KINDS`,
    ``TypeError`` for a name that is no text, a plain
    :class:`~heaton_voxel.craft.errors.Refused` for a DataVersion the
    registry was not read at, and
    :class:`~heaton_voxel.craft.errors.IllegalItem` for the rest, the first
    that applies of: an id the game cannot read; one of another namespace;
    the empty stack's item (an item only); an id only an older game had; a
    block named as an item, which makes another item or none; an id the
    game does not have; an entity type or a data component the game never
    saves; and an id the chunk's game lacks. Each but the first names the
    id whole, where the first quotes the name as it was given. Its
    ``.suggestions`` are the name in lowercase, where the game cannot read
    it and that is an id of the kind; the item a block makes, where a block
    was named as an item, then the nearest real spellings; and never an
    entity type or a data component the game never saves.
    """
    if kind not in KINDS:
        raise ValueError(f"a kind is one of {', '.join(KINDS)}, not {kind!r}")
    words = _WORDS[kind]
    if not isinstance(name, str):
        raise TypeError(f"{words} id is text, not {type(name).__name__}")
    namespace, colon, path = name.partition(":")
    full = (f"{namespace or _NAMESPACE}:{path}" if colon
            else f"{_NAMESPACE}:{name}")
    if _READABLE.fullmatch(full) is None:
        lower = full.lower()
        raise _illegal(
            f"{name!r} is not an id the game can read: an id is a lowercase "
            f"namespace and path, of a-z, 0-9, '_', '-' and '.', with '/' in "
            f"the path too", kind,
            (lower,) if lower in _candidates(kind) else ())
    if full.partition(":")[0] != _NAMESPACE:
        raise _illegal(f"{full} is not {words} Minecraft {GAME_VERSION} has: "
                       f"only the game's own ids are read here", kind)
    if kind == "item" and full == EMPTY_ITEM:
        raise _illegal(f"{full} is the item of an empty stack, which no slot "
                       f"holds: the game's item codec refuses it", kind)
    if full not in ids(kind):
        held = last_held(kind, full)
        if held is not None:
            raise _illegal(
                f"{full} is not {words} Minecraft {GAME_VERSION} has; "
                f"Minecraft {game_of(held)} (DataVersion {held}) had one by "
                f"that name", kind)
        if kind == "item" and full in BLOCK_IDS:
            made = item_of(full)
            if made is None:
                raise _illegal(f"{full} is a block the game makes no item of, "
                               f"so no stack holds it", kind)
            raise _illegal(
                f"{full} is a block, not an item: the item it makes is {made}",
                kind, [made] + [found for found in _nearest(full, kind)
                                if found != made])
        near = _nearest(full, kind)
        hint = f"; nearest: {', '.join(near)}" if near else ""
        raise _illegal(f"{full} is not {words} Minecraft {GAME_VERSION} has, "
                       f"so the game would read it as nothing{hint}", kind,
                       near)
    if kind == "entity" and full in UNSAVED_ENTITIES:
        raise _illegal(f"{full} is an entity type the game never saves in a "
                       f"chunk, so none is written here", kind)
    if kind == "component" and full in TRANSIENT_COMPONENTS:
        raise _illegal(f"{full} is a data component the game never saves, so "
                       f"a stack written with it does not load as written",
                       kind)
    if data_version is not None and data_version != DATA_VERSION:
        lacking = lacks(data_version, kind)
        if lacking is None:
            read = _listed([f"Minecraft {game_of(version)} (DataVersion "
                            f"{version})" for version in VERSIONS])
            fault = (f"DataVersion {data_version!r} is no game the item "
                     f"registry was read from: it was read from {read}, and "
                     f"what another game's chunks hold is never guessed at")
            raise Refused(fault, [fault])
        if full in lacking:
            raise _illegal(
                f"{full} is {words} Minecraft {GAME_VERSION} has and Minecraft "
                f"{game_of(data_version)} (DataVersion {data_version}) does "
                f"not, so a chunk at DataVersion {data_version} would read it "
                f"as nothing", kind)
    return full


def check_item(name: str, *, data_version: int | None = None) -> str:
    """``name`` as the whole id of an item a stack can hold:
    :func:`check_id` with ``kind="item"``."""
    return check_id(name, "item", data_version=data_version)


def check_entity(name: str, *, data_version: int | None = None) -> str:
    """``name`` as the whole id of an entity type the game saves in a chunk:
    :func:`check_id` with ``kind="entity"``."""
    return check_id(name, "entity", data_version=data_version)


def check_block_entity(name: str, *, data_version: int | None = None) -> str:
    """``name`` as the whole id of a block entity type, the ``id`` a block
    entity is saved with: :func:`check_id` with ``kind="block_entity"``.
    That id is not always its block's."""
    return check_id(name, "block_entity", data_version=data_version)


def check_component(name: str, *, data_version: int | None = None) -> str:
    """``name`` as the whole id of a data component the game saves:
    :func:`check_id` with ``kind="component"``. A removal key's ``!`` is
    the caller's to strip first."""
    return check_id(name, "component", data_version=data_version)


def stack_size(item: str, *, data_version: int | None = None) -> int:
    """How many of ``item`` one stack holds when the stack says nothing
    else -- the item's default ``max_stack_size`` component -- in the game
    of ``data_version``, this game when None. Refused as :func:`check_item`
    refuses, so it is never None; a stack written with its own
    ``max_stack_size`` component holds what that says, which this does not
    read."""
    return max_stack_size(check_item(item, data_version=data_version),
                          data_version)
