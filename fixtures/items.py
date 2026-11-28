"""The item fixture read back: every item, entity type, block entity type and
data component of each game the item registry was read from.

``fixtures/items.json`` is what ``tools/generate_item_registry.py`` vendors.
For the game the registry is written from, and for each older game it is
read at, it holds every item the game's item registry lists, with the stack
size its default components give it (``minecraft:max_stack_size``, a whole
number 1 to 99), the registry's default among them -- the item of an empty
stack; every entity type and whether the game saves it
(``EntityType.canSerialize``); every block entity type; every data component
and whether the game saves it (``DataComponentType.isTransient``); and, for
the current game alone, every block whose item is not the item of its own
name (``Item.byBlock``), with that item, or null where the game makes none
of it. The generated ``heaton_voxel/craft/item_registry.py`` is composed from
it, and ``tests/test_item_registry.py`` holds the two to each other.

:func:`parse_item_fixture` reads the text and :func:`item_fixture` the file,
each refusing with a ``ValueError`` naming the key whatever it could only
half read: a format it does not know, a key missing or extra at the top or
in a game's section, a key twice, ``games`` other than the sections in the
order they stand or not ending with the current game, DataVersions not
strictly ascending or not ending with the current game's, a stack size that
is no whole number 1 to 99, a flag it does not know, block items on an older
game or none on the current one, a block's item that is none of the game's
items, the registry's default none of them, and an id the game could not
read.

Kept apart from ``fixtures/__init__.py``, as ``fixtures/redstone_cases.py``
is, and like that package it reads only the standard library.
"""

from __future__ import annotations

import functools
import json
import os
import re
from types import MappingProxyType
from typing import Mapping, NamedTuple

_HERE = os.path.dirname(os.path.abspath(__file__))

#: Where the generator writes the fixture.
FIXTURE_ITEMS = os.path.join(_HERE, "items.json")

#: The one format this reader reads.
FORMAT = 1

#: An id as the game reads one: a lowercase namespace and a path, with
#: ``/`` in the path too.
ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")

#: The keys at the top of the file, in the order written, before the games'
#: sections.
TOP = ("format", "generator", "game", "data_version", "games")

#: A game's section, in the order written; the current game's ends with
#: :data:`CURRENT_ONLY` besides.
SECTION = ("data_version", "item_default", "items", "entities",
           "block_entities", "components")

#: What only the current game's section holds: the older games' block
#: items are read and checked, never vendored, since nothing reads them.
CURRENT_ONLY = ("block_items",)

#: Whether the game saves an entity type: ``EntityType.canSerialize``.
ENTITY_FLAGS = ("saved", "unsaved")

#: Whether the game saves a data component: a transient one has no codec
#: (``DataComponentType.isTransient``).
COMPONENT_FLAGS = ("persistent", "transient")

#: The stack sizes the game gives: ``minecraft:max_stack_size`` takes a whole
#: number 1 to 99 (``ExtraCodecs.intRange(1, 99)``, javap).
STACK_SIZES = range(1, 100)


class ItemGame(NamedTuple):
    """One game's registries, as the fixture holds them."""

    #: The game, by its ``version.json`` id; its section's key.
    game: str
    #: Its DataVersion, ``version.json``'s ``world_version``.
    data_version: int
    #: The item registry's default: the item of an empty stack.
    item_default: str
    #: Every item the registry lists, the default included, with its stack
    #: size.
    items: Mapping[str, int]
    #: Every entity type, ``"saved"`` or ``"unsaved"``.
    entities: Mapping[str, str]
    #: Every block entity type.
    block_entities: frozenset[str]
    #: Every data component type, ``"persistent"`` or ``"transient"``.
    components: Mapping[str, str]
    #: Every block whose item is not the item of its own name, with that
    #: item, or None where the game makes no item of it; the current game's
    #: alone, and None for an older one.
    block_items: Mapping[str, str | None] | None


class ItemFixture(NamedTuple):
    """The fixture: the game the registry is written from, and every game
    read, oldest first, the current one last."""

    #: The game the registry is written from.
    game: str
    #: Its DataVersion.
    data_version: int
    #: Every game read, by ascending DataVersion; the last is :attr:`game`.
    games: tuple[ItemGame, ...]


def _pairs(pairs) -> dict:
    """A JSON object, refusing a key it holds twice, which ``json`` would
    otherwise read as the last of them alone."""
    found: dict = {}
    for key, value in pairs:
        if key in found:
            raise ValueError(f"the item fixture holds the key {key!r} twice")
        found[key] = value
    return found


def _whole(value, where: str) -> int:
    """``value`` where it is a whole number, never a ``bool``."""
    if type(value) is not int:
        raise ValueError(f"{where} is {json.dumps(value)}, not a whole number")
    return value


def _id(value, where: str) -> str:
    """``value`` where it is an id the game could read."""
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError(f"{where} is {json.dumps(value)}, which is no id the "
                         f"game can read")
    return value


def _object(value, where: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{where} is no JSON object")
    return value


def _flags(value, where: str, flags) -> Mapping[str, str]:
    """An object of ids, each with one of ``flags``."""
    table = {}
    for key, flag in _object(value, where).items():
        _id(key, f"{where} key")
        if flag not in flags:
            raise ValueError(f"{where}[{key!r}] is {json.dumps(flag)}, not "
                             f"{' or '.join(flags)}")
        table[key] = flag
    return MappingProxyType(table)


def _game(name: str, section, current: bool) -> ItemGame:
    """One game's section."""
    section = _object(section, repr(name))
    expected = SECTION + (CURRENT_ONLY if current else ())
    for key in section:
        if key not in expected:
            if key in CURRENT_ONLY:
                raise ValueError(f"{name}.{key}: only the current game's "
                                 f"section holds block items")
            raise ValueError(f"{name}.{key} is no key of a game's section")
    for key in expected:
        if key not in section:
            raise ValueError(f"{name}.{key} is missing")
    data_version = _whole(section["data_version"], f"{name}.data_version")
    default = _id(section["item_default"], f"{name}.item_default")
    items = {}
    for item, size in _object(section["items"], f"{name}.items").items():
        _id(item, f"{name}.items key")
        if type(size) is not int or size not in STACK_SIZES:
            raise ValueError(f"{name}.items[{item!r}] is {json.dumps(size)}, "
                             f"which is no stack size the game gives (a whole "
                             f"number 1 to 99)")
        items[item] = size
    if default not in items:
        raise ValueError(f"{name}.item_default {default} is none of its items")
    entities = _flags(section["entities"], f"{name}.entities", ENTITY_FLAGS)
    listed = section["block_entities"]
    if not isinstance(listed, list):
        raise ValueError(f"{name}.block_entities is no JSON list")
    for found in listed:
        _id(found, f"{name}.block_entities entry")
    if len(set(listed)) != len(listed):
        raise ValueError(f"{name}.block_entities lists an id twice")
    components = _flags(section["components"], f"{name}.components",
                        COMPONENT_FLAGS)
    block_items = None
    if current:
        block_items = {}
        where = f"{name}.block_items"
        for block, item in _object(section["block_items"], where).items():
            _id(block, f"{where} key")
            if item is not None:
                _id(item, f"{where}[{block!r}]")
                if item not in items or item == default:
                    raise ValueError(f"{where}[{block!r}] is {item}, which is "
                                     f"none of the game's items a stack holds")
            block_items[block] = item
        block_items = MappingProxyType(block_items)
    return ItemGame(name, data_version, default, MappingProxyType(items),
                    entities, frozenset(listed), components, block_items)


def parse_item_fixture(text: str) -> ItemFixture:
    """The fixture's text read back, or a ``ValueError`` naming the key of
    whatever it could only half read (the module's docstring lists them)."""
    try:
        document = json.loads(text, object_pairs_hook=_pairs)
    except json.JSONDecodeError as error:
        raise ValueError(f"the item fixture is no JSON document: {error}") \
            from None
    document = _object(document, "the item fixture")
    for key in TOP:
        if key not in document:
            raise ValueError(f"the item fixture has no {key!r}")
    if _whole(document["format"], "'format'") != FORMAT:
        raise ValueError(f"'format' is {document['format']}, and this reader "
                         f"reads format {FORMAT}")
    if not isinstance(document["generator"], str):
        raise ValueError("'generator' is no text")
    game = document["game"]
    if not isinstance(game, str):
        raise ValueError("'game' is no text")
    data_version = _whole(document["data_version"], "'data_version'")
    games = document["games"]
    if not (isinstance(games, list) and games
            and all(isinstance(name, str) for name in games)):
        raise ValueError("'games' is not a list of the games read")
    sections = [key for key in document if key not in TOP]
    if games != sections:
        raise ValueError(f"'games' lists {games}, and the file's sections are "
                         f"{sections}")
    if games[-1] != game:
        raise ValueError(f"'games' ends with {games[-1]!r}, not the current "
                         f"game {game!r}")
    read = tuple(_game(name, document[name], name == game) for name in games)
    versions = [found.data_version for found in read]
    if any(later <= earlier for earlier, later in zip(versions, versions[1:])):
        raise ValueError(f"'games' are at DataVersions {versions}, not "
                         f"strictly ascending")
    if versions[-1] != data_version:
        raise ValueError(f"'data_version' is {data_version}, and the current "
                         f"game {game!r} is at {versions[-1]}")
    return ItemFixture(game, data_version, read)


def item_fixture(path: str = FIXTURE_ITEMS) -> ItemFixture:
    """The fixture at ``path``, read as :func:`parse_item_fixture` reads it.

    The file's bytes are read on every call and parsed once per content, so
    a file rewritten at the same path (the generator reading back what it
    has just written) is parsed anew, and every caller of one content shares
    one :class:`ItemFixture`, whose mappings are read-only: a caller's change
    reaches no other caller.
    """
    with open(path, "rb") as handle:
        raw = handle.read()
    return _parsed(raw)


@functools.lru_cache(maxsize=2)
def _parsed(raw: bytes) -> ItemFixture:
    """:func:`item_fixture`'s fixture for one content of the file."""
    return parse_item_fixture(raw.decode("utf-8"))
