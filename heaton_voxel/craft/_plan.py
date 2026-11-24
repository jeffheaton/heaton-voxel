"""A plan laid over the world, read the same way by everything that reads one.

A plan is ``{(x, y, z): block}`` -- the blocks a build is about to write --
and the walk check (:class:`~heaton_voxel.craft.survey.StepSpace`), the
light simulation (:func:`~heaton_voxel.craft.light.simulate_block_light`),
the water's checks (:func:`~heaton_voxel.craft.survey.contained`,
:func:`~heaton_voxel.craft.survey.water_body`,
:func:`~heaton_voxel.craft.survey.starved`) and
:meth:`~heaton_voxel.craft.build.Railway.verify` each take one, so a
plan can be checked before a block of it exists. A block may be a name
(``"minecraft:oak_slab[type=top]"``), a :class:`BlockState`, or a
``(name, properties)`` pair. They used to accept different subsets of
those, so one plan could pass one check and crash another. That reading,
:func:`as_state` with :func:`read_overlay` and :func:`refuse_many`, lives
in :mod:`~heaton_voxel.craft._plan_entry`, a leaf that geometry and
blockinfo stand on, and is re-exported here.

What a block *is*, once the game has loaded it, is one rule as well,
:func:`loads_as`: an id with no namespace is minecraft's, a retired name
is the block it became, an id the game does not have is air, and every
property the block has holds the value given where the block takes it and
its default otherwise -- the palette codec's own reading, a number read as
``Integer.parseInt`` reads it. A value that is not text is refused: no
chunk stores one, and read as the default the game would put in its place
it would be another block than the plan's. Its two older
halves, :func:`_game_reads` (the namespace) and :func:`_as_loaded` (the
left-out property), came here from ``light`` and ``survey`` so that every
reader shares one copy of each.

:class:`PlanView` is the one reader of a plan laid over a world: the state
of any cell as the game would load it, the plan's first; the block entity
a cell holds once the plan is written, by the paste's rule; the entities
in a box; and what the world's ``level.dat`` turns on (:class:`WorldFlags`,
:func:`read_flags`), which decides whether the world's redstone is the one
the machine program models at all. A view reads and never writes, and
what it has read it keeps: it is a snapshot.
"""

from __future__ import annotations

import math
import unicodedata
from typing import NamedTuple

from ..block_defaults import BLOCK_DEFAULTS
from ..blocks import BlockState
from ..nbt import NBTError, TagCompound
from ..schem.structure import STRUCTURE_VOID
from .block_facts import block_entity_of
from .block_registry import properties_of
from ._plan_entry import as_state, read_overlay, refuse_many

__all__ = [
    "as_state",
    "read_overlay",
    "refuse_many",
    "loads_as",
    "WorldFlags",
    "VANILLA_FLAGS",
    "read_flags",
    "PlanView",
]


# --------------------------------------------------------------------------
# A block as the game loads it
# --------------------------------------------------------------------------


def _as_loaded(state: BlockState) -> BlockState:
    """``state`` as the game loads it: a property the state leaves out
    takes its block's default, because the palette codec fills it from the
    default state (``StateDefinition.appendPropertyCodec``, ``orElseGet``).
    So a bare ``wall_torch`` faces north and hangs on the block to its
    south, a bare stone button is on a wall facing north, and a bare iron
    door is a closed lower half facing north. A block the defaults table
    does not name is left as it is."""
    defaults = BLOCK_DEFAULTS.get(state.name)
    if not defaults:
        return state
    props = state.properties
    if all(key in props for key in defaults):
        return state
    return BlockState(state.name, {**defaults, **props})


def _game_reads(state: BlockState) -> BlockState:
    """``state`` under the id the game reads its name as. An id with no
    namespace, or an empty one, is minecraft's (``Identifier.parse``): a
    bare ``stone`` in a palette loads as ``minecraft:stone``, and is a wall
    to light, not the air of an id nobody has."""
    namespace, colon, path = state.name.partition(":")
    if colon and namespace:
        return state
    return BlockState(f"minecraft:{path if colon else state.name}",
                      state.properties)


def _game_id(text: str) -> str:
    """An id as the game parses one (``Identifier.parse``): with no
    namespace, or an empty one, it is minecraft's. :func:`_game_reads`'s
    rule, for an id that names no block -- a feature flag, a block
    entity's type."""
    namespace, colon, path = text.partition(":")
    if colon and namespace:
        return text
    return f"minecraft:{path if colon else text}"


#: What the game loads an id it does not have as, and what a view reads
#: past the world's floor or top. A block to answer with, never a test.
_AIR = BlockState("minecraft:air")

#: :func:`loads_as`'s answers, by the state asked about: one look at the
#: tables per distinct state, however often a reader asks.
_LOADED: dict[BlockState, BlockState] = {}


def loads_as(state) -> BlockState:
    """``state`` as the game loads it, every property it has spelled out.

    One rule, applied in the order the game applies it:

    * an id with no namespace, or an empty one, is minecraft's
      (:func:`_game_reads`, the game's ``Identifier.parse``);
    * a retired name is the block it became
      (:data:`~heaton_voxel.craft.blockinfo.RENAMED`, read at first use),
      as the game's own fixer renames it in a chunk saved before the
      rename;
    * an id the game does not have is ``minecraft:air``, which is what the
      game loads it as, and writes back;
    * then each property the block has takes the value given where the
      block takes that value, and its default otherwise -- left out, or a
      value the block does not have, as the palette codec reads them
      (``StateDefinition.appendPropertyCodec``, ``orElseGet``) -- and a key
      the block does not have is dropped. Which text a property takes is
      its ``getValue``'s to say (:func:`_taken`): a name or ``true`` and
      ``false`` exactly, and a number as ``Integer.parseInt`` reads it, so
      ``power=015`` is power 15 and ``delay=+2`` delay 2.

    The result is complete, its properties in name order, so ``str()`` of
    it is the canonical text and :meth:`BlockState.canonical` returns it
    as it is. ``state`` is anything :func:`as_state` reads; a
    :class:`~heaton_voxel.craft.style.Mix` or a
    :class:`~heaton_voxel.craft.style.Material` is a ``TypeError``, and a
    property whose name or value is not text -- a ``(name, properties)``
    pair holding ``{"delay": 3}`` or ``{"powered": True}`` -- an
    ``NBTError`` naming it, as :func:`~heaton_voxel.craft.blockinfo.check_state`
    refuses it: a chunk stores a property as text, and the game reads a
    value it cannot read as the block's default, which would make the
    state another block than the one meant.
    Answers are kept, so a reader may ask for every cell it reads.

    The older readers each applied part of this: survey's
    :func:`_as_loaded` (the defaults half) and light's :func:`_game_reads`
    (the namespace half). Where both apply, this agrees with them; it adds
    a value the block does not take, read as its default, which neither
    did.
    """
    state = as_state(state)
    found = _LOADED.get(state)
    if found is None:
        found = _LOADED[state] = _loaded(state)
    return found


def _loaded(state: BlockState) -> BlockState:
    """:func:`loads_as`, worked out for one state."""
    from .blockinfo import _current      # at first use (test_plan_view)

    read = _game_reads(state)
    given = read.properties
    for key, value in given.items():
        if not isinstance(key, str) or not isinstance(value, str):
            odd = value if isinstance(key, str) else key
            kind = type(odd).__name__
            raise NBTError(
                f"{state.name}[{key}={value!r}]: {odd!r} is "
                f"{'an' if kind[:1] in 'aeiou' else 'a'} {kind}, not text. A "
                f"chunk stores a block's properties as text, and the game reads "
                f"a value it cannot read as the block's default -- another "
                f"block than the one meant: write it as text")
    name = _current(read.name)
    takes = properties_of(name)
    if takes is None:
        return _AIR
    defaults = BLOCK_DEFAULTS.get(name, {})
    return BlockState(name, {key: _taken(given.get(key), values, defaults[key])
                             for key, values in takes.items()})


def _taken(text: str | None, values: tuple, default: str) -> str:
    """The one of ``values`` -- a property's, as the registry lists them --
    that the palette codec reads ``text`` as, and ``default`` where it reads
    none: ``text`` left out (None), or text the property's ``getValue``
    does not take.

    An ``EnumProperty`` or a ``BooleanProperty`` takes its names exactly.
    An ``IntegerProperty`` reads the text with ``Integer.parseInt`` and
    then holds it to its range (``IntegerProperty.getValue``, javap,
    26.3), so a sign and leading zeros are read through and any decimal
    digit Java knows is a digit (:func:`_parse_int`). In 26.3 a property
    is an integer one exactly where every value it takes is a number: the
    names ``BlockStateProperties`` creates as ``IntegerProperty`` are the
    registry's all-numeric properties, and no other."""
    if text is None:
        return default
    if text in values:
        return values[values.index(text)]
    if all(value.isdecimal() for value in values):
        number = _parse_int(text)
        if number is not None and str(number) in values:
            return str(number)
    return default


def _parse_int(text: str) -> int | None:
    """``text`` as ``Integer.parseInt`` reads it, None where it throws: an
    optional ``+`` or ``-``, then one or more digits, each a decimal digit
    of Unicode's Basic Multilingual Plane (``Character.digit``; Java reads
    a ``String`` a ``char`` at a time, so a digit past that plane is two
    halves, neither a digit) -- and nothing else, no space and no
    underscore. A number past an int, which Java refuses, is past every
    property's range too, so no bound is kept here (run on the launcher's
    JDK 25, 2026-11-23: ``015`` is 15, ``+2`` 2, Arabic-Indic and fullwidth
    digits their values; `` 2``, ``1_5``, ``+``, a mathematical bold digit
    and ``99999999999`` throw)."""
    sign, digits = 1, text
    if text[:1] in ("+", "-"):
        sign, digits = (-1 if text[0] == "-" else 1), text[1:]
    if not digits:
        return None
    number = 0
    for char in digits:
        digit = unicodedata.decimal(char, None) if ord(char) < 0x10000 else None
        if digit is None:
            return None
        number = number * 10 + digit
    return sign * number


# --------------------------------------------------------------------------
# What level.dat turns on
# --------------------------------------------------------------------------

#: The game's experiments, each a feature flag and a built-in data pack of
#: the same name (``FeatureFlags``: ``trade_rebalance``,
#: ``redstone_experiments``, ``minecart_improvements``), by bare name.
_EXPERIMENTS = ("minecart_improvements", "redstone_experiments", "trade_rebalance")


class WorldFlags(NamedTuple):
    """What a world's ``level.dat`` turns on: the feature flags the game
    runs it with and the data packs it lists, read by :func:`read_flags`.

    ``features`` is ``Data.enabled_features``, each id as the game parses
    it, so one written with no namespace is minecraft's;
    ``packs_enabled`` and ``packs_disabled`` are ``Data.DataPacks``'
    ``Enabled`` and ``Disabled``, as listed. Loading a world, the game seeds
    its features from ``enabled_features`` alone and disables, with a
    warning, an enabled pack that asks for a feature the world lacks
    (``MinecraftServer.configurePackRepository``), so the features are what
    runs. :attr:`experiments` counts an experiment's pack too: a world that
    lists one was meant to be experimental by somebody, and taking it for
    one costs a refusal at most.
    """

    features: frozenset[str]
    packs_enabled: tuple[str, ...]
    packs_disabled: tuple[str, ...]

    @property
    def experiments(self) -> frozenset[str]:
        """The bare names of the game's experiments this world turns on, by
        either source: the feature ``minecraft:<name>`` among
        :attr:`features`, or the pack ``<name>`` among
        :attr:`packs_enabled`."""
        features = {_game_id(str(feature)) for feature in self.features}
        return frozenset(name for name in _EXPERIMENTS
                         if f"minecraft:{name}" in features
                         or name in self.packs_enabled)

    @property
    def experimental(self) -> bool:
        """Whether the world runs the experimental redstone, whose dust
        settles by other rules (the game's ``useExperimentalEvaluator``):
        ``redstone_experiments`` is among :attr:`experiments`."""
        return "redstone_experiments" in self.experiments


#: The flags of a world that names none, and of every :meth:`PlanView.of`:
#: the game's defaults for both keys, ``FeatureFlags.DEFAULT_FLAGS`` (the
#: vanilla set alone) and ``DataPackConfig.DEFAULT`` (the vanilla pack
#: enabled, nothing disabled).
VANILLA_FLAGS = WorldFlags(frozenset({"minecraft:vanilla"}), ("vanilla",), ())


def _kind(value) -> str:
    """What a tag is, for a refusal that names it."""
    return getattr(value, "tag_name", None) or type(value).__name__


def _names(holder: TagCompound, key: str, where: str) -> tuple[str, ...] | None:
    """The list of names ``holder[key]`` holds, None where it is left out,
    or a refusal naming ``where`` when it is no list of names."""
    value = holder.get(key)
    if value is None:
        return None
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise NBTError(
            f"level.dat's {where} is a {_kind(value)}, not a list of names: "
            f"what the world turns on cannot be read from it, and nothing "
            f"here takes it for vanilla")
    return tuple(str(item) for item in value)


def read_flags(save) -> WorldFlags:
    """What ``save``'s ``level.dat`` turns on, as :class:`WorldFlags`.

    Read where the game reads it (``WorldDataConfiguration.MAP_CODEC``), at
    the top of ``Data``: ``enabled_features``, a list of ids, and
    ``DataPacks``, a compound of ``Enabled`` and ``Disabled`` lists. A key
    left out takes the game's default -- the vanilla feature set, the
    vanilla pack enabled and nothing disabled -- so a world that names none
    is :data:`VANILLA_FLAGS`. Both fixture worlds list the three
    experiments' packs as disabled and no features, and are vanilla.

    Refused (``NBTError``): a save with nothing loaded, a ``Data`` that is
    not a compound, and a key whose tag is not the kind the game stores
    there, named. The game falls back to its default for a key it cannot
    read, which would take a damaged world for vanilla; this says so
    instead.
    """
    level = getattr(save, "level", None)
    if level is None:
        raise NBTError("nothing is loaded: open the world with "
                       "MinecraftSave.load(path)")
    root = level.root
    data = root.get("Data") if isinstance(root, TagCompound) else None
    if not isinstance(data, TagCompound):
        kind = "missing" if data is None else f"a {_kind(data)}"
        raise NBTError(f"level.dat's Data is {kind}, not a compound: what the "
                       f"world turns on cannot be read")
    features = _names(data, "enabled_features", "Data.enabled_features")
    packs = data.get("DataPacks")
    enabled = disabled = None
    if packs is not None:
        if not isinstance(packs, TagCompound):
            raise NBTError(f"level.dat's Data.DataPacks is a {_kind(packs)}, "
                           f"not a compound: what the world turns on cannot "
                           f"be read from it")
        enabled = _names(packs, "Enabled", "Data.DataPacks.Enabled")
        disabled = _names(packs, "Disabled", "Data.DataPacks.Disabled")
    return WorldFlags(
        VANILLA_FLAGS.features if features is None
        else frozenset(_game_id(feature) for feature in features),
        VANILLA_FLAGS.packs_enabled if enabled is None else enabled,
        VANILLA_FLAGS.packs_disabled if disabled is None else disabled)


# --------------------------------------------------------------------------
# The view
# --------------------------------------------------------------------------


def _cell(cell) -> tuple[int, int, int]:
    """``cell`` as a tuple of three ints, or a refusal naming it."""
    if type(cell) is tuple and len(cell) == 3:
        x, y, z = cell
        if type(x) is int and type(y) is int and type(z) is int:
            return cell
    if (isinstance(cell, (tuple, list)) and len(cell) == 3
            and all(isinstance(v, int) and not isinstance(v, bool) for v in cell)):
        return (int(cell[0]), int(cell[1]), int(cell[2]))
    raise NBTError(f"{cell!r} is not a cell: a cell is three whole numbers, "
                   f"(x, y, z)")


def _named(cells) -> str:
    """Some cells, for a refusal: the first eight and how many more."""
    cells = list(cells)
    shown = ", ".join(str(cell) for cell in cells[:8])
    return shown + (f" and {len(cells) - 8} more" if len(cells) > 8 else "")


def _count(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _plan_of(overlay) -> dict[tuple[int, int, int], BlockState]:
    """A plan as a view holds it: :func:`read_overlay`'s, each block as the
    game loads it, and never a structure void."""
    if overlay is not None and not hasattr(overlay, "items"):
        raise NBTError(f"a plan is a mapping of cells to blocks, not a "
                       f"{type(overlay).__name__}")
    plan = {cell: loads_as(state) for cell, state in read_overlay(overlay).items()}
    voids = sorted(cell for cell, state in plan.items()
                   if state.name == STRUCTURE_VOID)
    if voids:
        raise NBTError(f"the overlay holds {STRUCTURE_VOID} at {_named(voids)}: "
                       f"a paste's hole, not a block: leave the cell out of the "
                       f"overlay")
    return plan


def _plan_tiles(block_entities, plan) -> dict[tuple[int, int, int], TagCompound]:
    """The plan's block entities by cell, each at a cell the plan writes."""
    if block_entities is not None and not hasattr(block_entities, "items"):
        raise NBTError(f"block_entities= maps cells to block entities, and is "
                       f"no {type(block_entities).__name__}")
    tiles: dict[tuple[int, int, int], TagCompound] = {}
    for cell, tag in (block_entities or {}).items():
        where = (int(cell[0]), int(cell[1]), int(cell[2]))
        if not isinstance(tag, TagCompound):
            raise NBTError(f"the block entity at {where} is a "
                           f"{type(tag).__name__}, not a TagCompound")
        tiles[where] = tag
    stray = sorted(cell for cell in tiles if cell not in plan)
    if stray:
        raise NBTError(f"a block entity at {_named(stray)} where the plan "
                       f"writes no block")
    return tiles


def _plan_entities(entities) -> tuple:
    """The plan's entities as ``(id, x, y, z, tag)``, each with an id and a
    position, as entity storage holds them."""
    if isinstance(entities, dict):
        raise NBTError("entities= is one compound: pass a sequence of the "
                       "entity compounds the plan writes")
    found = []
    for index, tag in enumerate(entities or ()):
        if not isinstance(tag, dict):
            raise NBTError(f"entity {index} of the plan is a "
                           f"{type(tag).__name__}, not a compound")
        ident = tag.get("id")
        if not isinstance(ident, str) or not ident:
            raise NBTError(f"entity {index} of the plan has no id: entity "
                           f"storage holds none without one")
        pos = tag.get("Pos")
        numbers = list(pos) if isinstance(pos, (list, tuple)) else []
        if not (len(numbers) == 3
                and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                        and math.isfinite(v) for v in numbers)):
            raise NBTError(f"entity {index} of the plan ({ident}) has no "
                           f"three-number Pos: where it stands cannot be "
                           f"read")
        x, y, z = (float(v) for v in numbers)
        found.append((str(ident), x, y, z, tag))
    return tuple(found)


def _box(corner1, corner2):
    """Two corners as the low and the high corner of the box they span."""
    a, b = _cell(corner1), _cell(corner2)
    low = (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]))
    high = (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))
    return low, high


#: Not looked up yet, apart from looked up and found to be nothing.
_UNSEEN = object()


class _World:
    """The world one view reads, and all of it read so far, shared by that
    view and every view made from it by :meth:`PlanView.with_cells`."""

    __slots__ = ("save", "dim", "accessors", "reasons", "unread", "states",
                 "tiles", "boxes")

    def __init__(self, save, dim):
        self.save = save
        self.dim = dim
        self.accessors: dict = {}   # chunk -> Blocks | None
        self.reasons: dict = {}     # chunk -> why it was not read
        self.unread: dict = {}      # cell -> why, where its chunk was read
        self.states: dict = {}      # cell -> BlockState | None, as loaded
        self.tiles: dict = {}       # chunk -> {cell: stored block entity}
        self.boxes: dict = {}       # (low, high) -> the world's entities

    def accessor(self, chunk):
        found = self.accessors.get(chunk, _UNSEEN)
        if found is not _UNSEEN:
            return found
        try:
            found = self.dim.blocks(chunk[0], chunk[1])
        except NBTError as caught:
            found = None
            self.reasons[chunk] = f"chunk {chunk} could not be read: {caught}"
        else:
            if found is None:
                self.reasons[chunk] = f"chunk {chunk} is not generated"
        self.accessors[chunk] = found
        return found

    def state(self, cell):
        found = self.states.get(cell, _UNSEEN)
        if found is not _UNSEEN:
            return found
        x, y, z = cell
        accessor = self.accessor((x >> 4, z >> 4))
        if accessor is None:
            found = None
        else:
            try:
                found = loads_as(accessor.get(x & 15, y, z & 15))
            except IndexError:
                # Past the world's floor or top: the game answers its void
                # air there, which every rule read through a view reads as
                # air, and a view answers with the block it writes.
                found = _AIR
            except NBTError as caught:
                found = None
                self.unread[cell] = (f"chunk {(x >> 4, z >> 4)} could not be "
                                     f"read at {cell}: {caught}")
        self.states[cell] = found
        return found

    def why(self, cell):
        return self.unread.get(cell) or self.reasons.get((cell[0] >> 4, cell[2] >> 4))

    def block_entity(self, cell):
        chunk = (cell[0] >> 4, cell[2] >> 4)
        index = self.tiles.get(chunk, _UNSEEN)
        if index is _UNSEEN:
            index = self.tiles[chunk] = self._tiles_of(chunk)
        return None if index is None else index.get(cell)

    def _tiles_of(self, chunk):
        """The chunk's stored block entities by cell, as stored: under
        ``block_entities`` at its root, or ``Level.TileEntities`` in a chunk
        the accessor reads as one Minecraft 1.13 to 1.17 saved. None where
        the chunk is not read."""
        accessor = self.accessor(chunk)
        if accessor is None:
            return None
        terrain = self.dim.chunk(chunk[0], chunk[1])
        data = terrain.data if terrain is not None else None
        key = "TileEntities" if accessor.legacy else "block_entities"
        holder = data.get("Level") if accessor.legacy and data is not None else data
        stored = holder.get(key) if isinstance(holder, TagCompound) else None
        if stored is not None and not isinstance(stored, list):
            raise NBTError(f"chunk {chunk} stores its block entities as a "
                           f"{_kind(stored)}, not a list: what stands there "
                           f"cannot be read")
        index: dict = {}
        for entry in stored or ():
            if not isinstance(entry, TagCompound):
                continue
            where = (entry.get("x"), entry.get("y"), entry.get("z"))
            if all(isinstance(v, int) and not isinstance(v, bool) for v in where):
                # A later entry at one cell replaces an earlier one, as the
                # game's chunk load puts them in a map by position.
                index[(int(where[0]), int(where[1]), int(where[2]))] = entry
        return index

    def entities(self, low, high):
        found = self.boxes.get((low, high))
        if found is None:
            result = self.save.entities_in(low, high, dimension=self.dim.name,
                                           keep_loaded=True)
            if result.unreadable_chunks:
                named = "; ".join(f"chunk {chunk}: {why}"
                                  for chunk, why in result.unreadable_chunks)
                raise NBTError(f"the entities in {low}..{high} cannot all be "
                               f"read, so none are answered: {named}")
            found = self.boxes[(low, high)] = tuple(result.entities)
        return found


class PlanView:
    """A plan laid over a world -- or a plan alone -- read as the game
    would load it.

    Made by :meth:`over` (a save's dimension with a plan laid over it: the
    machine writer's checks read one) or :meth:`of` (a plan with no world:
    a circuit alone, a unit test, a corpus case). Each answers:

    * :meth:`state` -- the block at a cell as the game would load it
      (:func:`loads_as`), the plan's where it lays one and the world's
      elsewhere; complete, every property spelled out. A cell past the
      world's floor or top is ``minecraft:air``, and ``None`` is only for a
      cell nothing can be read at -- its chunk not generated, or not
      readable -- which :meth:`why` then names;
    * :meth:`block_entity` -- the block entity a cell holds once the plan
      is written: the plan's where it lays the cell, by the paste's rule
      (``paste=``), and the world's elsewhere;
    * :meth:`entities` -- the plan's entities in a box, then the world's;
    * :attr:`flags` and :attr:`experimental` -- what the world's
      ``level.dat`` turns on (:func:`read_flags`).

    A view is a snapshot: whatever it reads of the world it keeps, and a
    caller that changes the save after making one makes another. It reads
    and never writes. :meth:`with_cells` lays more cells over it, sharing
    everything read so far, which is how a reader works out where a plan
    settles without reading the world again. It imports nothing from the
    readers that use it -- redstone, survey, light, the builders, geometry.
    """

    __slots__ = ("_world", "_overlay", "_tiles", "_beings", "_paste", "_flags",
                 "_elsewhere", "_base", "_sorted")

    def __init__(self, world, overlay, tiles, beings, paste, flags, elsewhere,
                 base=None):
        """Made by :meth:`over`, :meth:`of` or :meth:`with_cells`, which
        check what they are given; nothing here does."""
        self._world = world
        self._overlay = overlay
        self._tiles = tiles
        self._beings = beings
        self._paste = paste
        self._flags = flags
        self._elsewhere = elsewhere
        # The view whose block entities this one answers with: itself, or
        # the one it was made from by with_cells.
        self._base = self if base is None else base
        self._sorted: tuple | None = None

    @classmethod
    def over(cls, save, *, overlay=None, block_entities=None, entities=(),
             dimension: str | None = None, paste: bool = True) -> "PlanView":
        """``save``'s ``dimension`` with ``overlay`` laid over it.

        ``overlay`` is a plan in any form :func:`read_overlay` reads; a cell
        the plan clears is in it as ``minecraft:air``. ``block_entities``
        maps a cell the overlay writes to the ``TagCompound`` the plan
        writes there; ``entities`` is a sequence of entity compounds as
        entity storage holds them, ``Pos`` in world doubles.

        ``paste=True`` (the default, the machine writer's) reads every
        overlay cell as the lower tier's paste leaves it: the world's block
        entity there is cleared, as ``schem/copy.py``'s paste clears it
        wherever it writes, and the plan's stands in its place.
        ``paste=False`` (a plan written by ``set``) keeps a world block
        entity under an overlay block that holds one of the same type, and
        drops it under any other.

        The world's ``level.dat`` is read once, here (:attr:`flags`).
        Refused: a :class:`~heaton_voxel.craft.style.Mix` or a
        :class:`~heaton_voxel.craft.style.Material` in the overlay
        (``TypeError``); and as ``NBTError`` a structure void in it, a
        property in it that is not text (:func:`loads_as`), a block entity
        at a cell it does not write, an entity with no ``id`` or no
        three-number ``Pos``, and a save with nothing loaded.
        """
        flags = read_flags(save)
        if not isinstance(paste, bool):
            raise NBTError(f"paste={paste!r}: say True or False")
        dim = save.dimension(dimension)
        plan = _plan_of(overlay)
        return cls(_World(save, dim), plan, _plan_tiles(block_entities, plan),
                   _plan_entities(entities), paste, flags, None)

    @classmethod
    def of(cls, cells, *, block_entities=None, entities=(),
           elsewhere="minecraft:air",
           flags: WorldFlags = VANILLA_FLAGS) -> "PlanView":
        """``cells``, the whole of a plan, with no world under it.

        A cell the plan does not lay reads as ``elsewhere`` -- air, by
        default: a plan alone in empty space, as the game's test server
        places one -- or, with ``elsewhere=None``, as not read: ``None``,
        with :meth:`why` saying so. ``flags`` stands for the world's
        ``level.dat``. Refused as :meth:`over` refuses a plan, and
        ``elsewhere`` that is no block state (``NBTError``).
        """
        plan = _plan_of(cells)
        tiles = _plan_tiles(block_entities, plan)
        beings = _plan_entities(entities)
        if elsewhere is not None:
            refuse_many(elsewhere)
            try:
                elsewhere = as_state(elsewhere)
            except (TypeError, ValueError):
                raise NBTError(f"elsewhere={elsewhere!r} is not a block "
                               f"state") from None
            elsewhere = loads_as(elsewhere)
            if elsewhere.name == STRUCTURE_VOID:
                raise NBTError(f"elsewhere={STRUCTURE_VOID}: a paste's hole, "
                               f"not a block a cell can hold")
        if not isinstance(flags, WorldFlags):
            raise NBTError(f"flags={flags!r} is no WorldFlags: read a world's "
                           f"with read_flags(save), or pass VANILLA_FLAGS")
        return cls(None, plan, tiles, beings, True, flags, elsewhere)

    def with_cells(self, cells) -> "PlanView":
        """This view with ``cells`` laid over its plan, later cells winning.

        The new view shares this one's world and all of it read so far, its
        flags, its plan's entities and its block entities: a cell laid here
        keeps the block entity this view answered there, since a reader that
        lays cells to work out where a plan settles changes how a block
        stands, never which block it is. Refused as :meth:`over` refuses an
        overlay.
        """
        laid = _plan_of(cells)
        return PlanView(self._world, {**self._overlay, **laid}, self._tiles,
                        self._beings, self._paste, self._flags,
                        self._elsewhere, base=self._base)

    # -- reading -------------------------------------------------------------

    def state(self, cell) -> BlockState | None:
        """The block at ``cell`` as the game would load it: the plan's where
        it lays the cell, the world's elsewhere (or :meth:`of`'s
        ``elsewhere``). ``minecraft:air`` past the world's floor or top --
        the game answers its void air there, which no rule a view serves
        tells from air -- and ``None`` only where nothing can be read
        (:meth:`why`). A malformed cell is an ``NBTError``."""
        cell = _cell(cell)
        found = self._overlay.get(cell)
        if found is not None:
            return found
        if self._world is None:
            return self._elsewhere
        return self._world.state(cell)

    def why(self, cell) -> str | None:
        """Why :meth:`state` is ``None`` at ``cell``: its chunk is not
        generated, or could not be read (with the reason), or the view is a
        plan alone that reads nothing outside it. ``None`` for a cell that
        was read."""
        cell = _cell(cell)
        if cell in self._overlay:
            return None
        if self._world is None:
            if self._elsewhere is not None:
                return None
            return (f"{cell} is not in the plan, and a view of a plan alone "
                    f"reads nothing else")
        if self._world.state(cell) is not None:
            return None
        return self._world.why(cell)

    def written(self, cell) -> bool:
        """Whether the plan lays ``cell``."""
        return _cell(cell) in self._overlay

    def block_entity(self, cell) -> TagCompound | None:
        """The block entity ``cell`` holds once the plan is written.

        Where the plan lays the cell, the plan's block entity there, or
        ``None`` where it gives none -- the paste clears the world's -- but
        with ``paste=False`` the world's is kept under a block of the same
        block-entity type (:func:`~heaton_voxel.craft.block_facts.block_entity_of`).
        Elsewhere, the world's, as its chunk stores it: callers must not
        change it. ``None`` where the cell is not read. Whether a block
        entity's type matches its block is not judged here.
        """
        return self._base._block_entity(_cell(cell))

    def _block_entity(self, cell):
        """:meth:`block_entity` by this view's own plan, which a view made
        by :meth:`with_cells` asks of the view it came from."""
        if cell in self._overlay:
            tile = self._tiles.get(cell)
            if tile is not None or self._paste or self._world is None:
                return tile
            found = self._world.block_entity(cell)
            if found is None:
                return None
            holds = block_entity_of(self._overlay[cell].name)
            same = holds is not None and holds[0] == _game_id(str(found.get("id", "")))
            return found if same else None
        if self._world is None:
            return None
        return self._world.block_entity(cell)

    def entities(self, corner1, corner2) -> tuple:
        """Every entity standing in the box, as ``(id, x, y, z, tag)``: the
        plan's whose floored ``Pos`` is inside, in the order given, then
        the world's
        (:meth:`~heaton_voxel.world.MinecraftSave.entities_in`, in its
        order). Entity storage in the box that cannot be read is an
        ``NBTError`` naming every such chunk: an answer that left them out
        would read as a box with nobody in it."""
        low, high = _box(corner1, corner2)
        planned = tuple(
            entity for entity in self._beings
            if low[0] <= math.floor(entity[1]) <= high[0]
            and low[1] <= math.floor(entity[2]) <= high[1]
            and low[2] <= math.floor(entity[3]) <= high[2])
        if self._world is None:
            return planned
        return planned + self._world.entities(low, high)

    # -- what it is ------------------------------------------------------------

    @property
    def cells(self) -> tuple:
        """The cells the plan lays, sorted."""
        if self._sorted is None:
            self._sorted = tuple(sorted(self._overlay))
        return self._sorted

    @property
    def flags(self) -> WorldFlags:
        """What the world's ``level.dat`` turns on (:func:`read_flags`), read
        once when the view was made; :meth:`of`'s ``flags=``."""
        return self._flags

    @property
    def experimental(self) -> bool:
        """Whether the world runs the experimental redstone
        (:attr:`WorldFlags.experimental`)."""
        return self._flags.experimental

    @property
    def dimension(self) -> str | None:
        """The dimension read, as its id; ``None`` for a plan alone."""
        return None if self._world is None else self._world.dim.name

    @property
    def save(self):
        """The save read; ``None`` for a plan alone."""
        return None if self._world is None else self._world.save

    def __repr__(self) -> str:
        if self._world is None:
            return f"<PlanView of {_count(len(self._overlay), 'cell', 'cells')}>"
        return (f"<PlanView over {self._world.save.path} {self._world.dim.name}, "
                f"{_count(len(self._overlay), 'planned cell', 'planned cells')}, "
                f"{_count(len(self._base._tiles), 'block entity', 'block entities')}, "
                f"{_count(len(self._beings), 'entity', 'entities')}>")
