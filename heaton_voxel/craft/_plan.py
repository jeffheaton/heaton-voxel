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

What a container holds is one reading too, :func:`stored_items`: its
block entity's ``Items`` as the game's own ``ContainerHelper.loadAllItems``
loads them, by the stack codec's lenient defaults, each stack with the
size a comparator divides it by. What it cannot say -- a loot table, a
stack stored before item components, a chunk at a DataVersion the item
registry was not read at, a jukebox or a decorated pot, which keep what
they hold under keys of their own -- it says it cannot, and guesses
none of it.

:class:`PlanView` is the one reader of a plan laid over a world: the state
of any cell as the game would load it, the plan's first; the block entity
a cell holds once the plan is written, by the paste's rule, and what a
container there holds (:meth:`PlanView.stored_items`); the DataVersion of
the chunk a cell stands in; the entities in a box; the world's bounds,
the floor and top of the chunk a cell stands in and whether the world
border holds it, where the game's walls stand being :func:`border_walls`'s
alone; and what the world's
``level.dat`` turns on (:class:`WorldFlags`, :func:`read_flags`), which
decides whether the world's redstone is the one the machine program models
at all. A view reads and never writes, and what it has read it keeps: it
is a snapshot.
"""

from __future__ import annotations

import math
import unicodedata
from types import MappingProxyType
from typing import NamedTuple

from ..block_defaults import BLOCK_DEFAULTS
from ..blocks import BlockState
from ..nbt import NBTError, TagByte, TagCompound, TagInt, TagList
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
    "StoredStack",
    "StoredItems",
    "stored_items",
    "BORDER_REACH",
    "BORDER_CENTER_REACH",
    "border_walls",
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
# What a container holds, as the game loads it
# --------------------------------------------------------------------------


class StoredStack(NamedTuple):
    """One stack a container holds, as the game loads it
    (:func:`stored_items`).

    ``slot`` is the slot it stands in, from 0; ``item`` its item, by the id
    the game parses (one with no namespace is minecraft's); ``count`` how
    many it holds, 1 to 99, which may be more than its size -- the game
    keeps 64 of an item that stacks to 16 as they are, and a comparator
    reads them whole; ``size`` how many it holds when full, which is what a
    comparator divides its count by: its item's default
    (:func:`~heaton_voxel.craft.item_registry.max_stack_size`), or its own
    ``max_stack_size`` component, and 1 where it removes that component
    (``ItemInstance.getMaxStackSize``, javap, 26.3, 0-19: the component's
    value, 1 where the stack has none).
    """

    slot: int
    item: str
    count: int
    size: int


class StoredItems(NamedTuple):
    """What a container holds, as the game loads it (:func:`stored_items`).

    ``slots`` is the container's size, and 0 for a cell nothing is read at;
    ``stacks`` the :class:`StoredStack` s it holds, in slot order;
    ``dropped`` each entry of its stored ``Items`` the game leaves out as it
    loads them, as ``"entry <n>: <why>"`` in entry order, ``n`` counted from
    0; ``unread`` why what the game loads cannot be said here, sorted, and
    ``()`` where it can. Where ``unread`` says anything, nothing else is
    said: ``stacks`` and ``dropped`` are empty, and a reader that wants the
    container's contents has none to read, never a part of them.
    """

    slots: int
    stacks: tuple
    dropped: tuple
    unread: tuple


#: The data component that sets how many of an item one stack holds, by
#: its bare name: component keys are spelled bare here and namespaced at
#: the call.
_MAX_STACK_SIZE = "max_stack_size"

#: The container block entities whose ``loadAdditional`` loads what they
#: hold from ``Items`` through ``ContainerHelper.loadAllItems`` (javap, 26.3
#: and 26.2): the barrel, the chest -- the copper chests' type too -- and
#: the trapped chest, the crafter, the dispenser and the dropper, the
#: hopper, the shulker box (through its ``loadFromTag``), the furnace, the
#: smoker and the blast furnace (``AbstractFurnaceBlockEntity``), the
#: brewing stand, the chiseled bookshelf and the shelf. By bare type,
#: namespaced at the call as a component key is. Every type
#: :func:`~heaton_voxel.craft.block_facts.block_entity_of` counts slots for
#: is here or in :data:`_HELD_ELSEWHERE`, and ``test_plan_view`` names any
#: type a game update adds.
_LOADS_ITEMS = frozenset((
    "barrel", "blast_furnace", "brewing_stand", "chest", "chiseled_bookshelf",
    "crafter", "dispenser", "dropper", "furnace", "hopper", "shelf",
    "shulker_box", "smoker", "trapped_chest"))

#: Those of them that ask ``RandomizableContainer.tryLoadLootTable`` first,
#: and load no ``Items`` where it reads a loot table's id from ``LootTable``
#: (javap, 26.3 and 26.2: ``tryLoadLootTable`` 0-50, and each type's
#: ``loadAdditional`` -- ``ChestBlockEntity``'s 19-32 -- or a shulker box's
#: ``loadFromTag``). The furnace family, the brewing stand, the chiseled
#: bookshelf and the shelf read no ``LootTable`` at all
#: (``BaseContainerBlockEntity.loadAdditional`` reads only ``lock`` and
#: ``CustomName``, 0-23, and ``BlockEntity``'s nothing), so beside one they
#: load their ``Items`` as ever.
_ROLLS_LOOT = frozenset((
    "barrel", "chest", "crafter", "dispenser", "dropper", "hopper",
    "shulker_box", "trapped_chest"))

#: The container block entities that keep what they hold under a key of
#: their own and never call ``loadAllItems`` (javap, 26.3 and 26.2): a
#: jukebox its disc in ``RecordItem`` (``JukeboxBlockEntity.loadAdditional``
#: 5-25), and a decorated pot its one stack in ``item``, read where
#: ``tryLoadLootTable`` finds no table
#: (``DecoratedPotBlockEntity.loadAdditional`` 29-58). Read as ``Items``,
#: either would hold nothing whatever it holds, so neither is read.
_HELD_ELSEWHERE = MappingProxyType({"decorated_pot": "item",
                                    "jukebox": "RecordItem"})

#: The characters an id's namespace may hold, and its path, which may hold
#: a ``/`` as well (``Identifier.validNamespaceChar`` and ``validPathChar``,
#: javap, 26.3).
_NAMESPACE_CHARS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789_-.")
_PATH_CHARS = _NAMESPACE_CHARS | {"/"}


def _readable(text: str) -> bool:
    """Whether the game reads ``text`` as an id (``Identifier.parse``, by
    ``bySeparator``, javap, 26.3): split at its first ``:``, a namespace of
    :data:`_NAMESPACE_CHARS` that is not ``..`` -- or none, which is
    minecraft's -- and a path of :data:`_PATH_CHARS`."""
    namespace, colon, path = text.partition(":")
    if not colon:
        namespace, path = "", text
    return (namespace != ".."
            and all(char in _NAMESPACE_CHARS for char in namespace)
            and all(char in _PATH_CHARS for char in path))


def _a(kind: str) -> str:
    """``kind`` with its article, for words that name it."""
    return f"{'an' if kind[:1].lower() in 'aeiou' else 'a'} {kind}"


def stored_items(tag, *, slots, data_version=None) -> StoredItems:
    """What a container's block entity holds, as the game loads it.

    ``tag`` is the block entity as stored, a ``TagCompound``, or None for
    one the game makes fresh: empty, whatever the version. ``slots`` is the
    container's size. ``data_version`` is the DataVersion of the chunk it is
    stored in, or None for a plan alone, written as the current game writes
    one; at a DataVersion the item registry was not read at
    (``item_registry.VERSIONS``) nothing is read, and ``unread`` says so.

    Its ``id``, where it carries one, is the type that decides what loads.
    A type whose block entity loads ``Items`` through
    ``ContainerHelper.loadAllItems`` (:data:`_LOADS_ITEMS`) is read as
    below, and so is a block entity that names no type. A jukebox or a
    decorated pot keeps what it holds under a key of its own
    (:data:`_HELD_ELSEWHERE`), and any other type is no container read
    here: neither is read, since read as ``Items`` each would hold nothing,
    whatever it holds.

    The entries of ``Items`` are read as ``ContainerHelper.loadAllItems``
    reads them (javap, 26.3, 0-63): each in order through
    ``ItemStackWithSlot.CODEC`` and set in its slot where ``0 <= slot <
    slots`` (``isValidInContainer``, 0-20), so a later entry at one slot
    replaces an earlier one. The slot is ``Slot`` read as an unsigned byte,
    and 0 where it is left out (the codec, 0-44); the stack is
    ``ItemStack.MAP_CODEC`` (``lambda$static$1``, 0-78): its ``id`` an item
    the game has, and never ``minecraft:air``, which ``Item.CODEC`` refuses
    (``lambda$static$0``, 0-30); its ``count`` 1 where it is left out or
    outside 1 to 99, as below; its size its item's default unless its
    ``components`` set ``max_stack_size``, 1 to 99 (``DataComponents``
    registers it as ``intRange(1, 99)``, ``lambda$static$1``, 0-16), or
    remove it (``!max_stack_size``: size 1), bare or namespaced (a key is
    read by ``Identifier.tryParse`` past a leading ``!``,
    ``DataComponentPatch$PatchKey.lambda$static$0``, 0-30). Any other
    component is ignored. The count is the bytecode's: the field is
    ``optionalAlwaysPresentFieldOf(intRange(1, 99), "count", 1)``
    (``ItemStack.lambda$static$1``, 20-33), so a count left out is its
    default, 1; the range refuses a count outside 1 to 99 with no partial
    value (``ExtraCodecs.lambda$intRangeWithMessage$0``, 27-37), so the
    field's partial value is the field left out, its default again
    (DataFixerUpper 10.0.21's ``OptionalFieldCodec.decode``, 59-83); and
    the list keeps an entry's partial value
    (``TagValueInput$TypedListWrapper$1.computeNext``, 122-159).
    ``fixtures/redstone.json``'s ``the_game_loads_a_lenient_count`` is
    consistent with it -- four full stacks of iron ingots and a count of
    120 read 12, as with a count of 1 -- but does not single 1 out: with
    that entry dropped they read 12 as well. An entry the game leaves out
    is ``dropped``, saying why: an item the game does not have, the empty
    stack's item, a slot past the container, or a later entry at its slot.
    An entry whose item the codec refuses is dropped whatever its ``Slot``,
    ``count`` or ``components`` say: the codec leaves it no partial stack,
    and the list it is read through skips such an entry
    (``TagValueInput$TypedListWrapper$1.computeNext``, 122-159), so it sets
    no slot and an earlier entry at its slot stands. An entry at a slot
    past the container is dropped however its stack reads. Only a stack
    stored as before item components, and an ``id`` left out or no
    string, are read before the item.

    At either version read an item is named by the current game's registry
    (``item_registry.ITEM_IDS``) and sized by its default there, since the
    current game reads a chunk of the older one only once its own fixer has
    upgraded it, and that fixer leaves a stack's item as stored unless it
    renames it. So an item an older game read had and the current game does
    not (``item_registry.last_held``), in a chunk of that game or an older
    one, is not read: its fixer may rename it, which nothing here follows.
    Where no fixer runs -- a chunk of the current game, a plan alone -- it
    is dropped, as any item the game lacks is.

    A type that asks ``RandomizableContainer.tryLoadLootTable`` first
    (:data:`_ROLLS_LOOT`: the barrel, the chests, the crafter, the
    dispenser, the dropper, the hopper and the shulker box), carrying a
    ``LootTable`` the game reads as an id, loads no items at all: the game
    rolls them from the table the first time anything reads the container
    (``tryLoadLootTable``, 0-50, and ``ChestBlockEntity.loadAdditional``,
    19-32), which no rule here follows. The other types read no
    ``LootTable``, and beside one load their ``Items`` as ever.

    What cannot be said is ``unread``, and then nothing else is: an ``id``
    that is no string, a type that keeps what it holds elsewhere or loads
    no ``Items``, a loot table that a type rolling one carries or that no
    type is named beside, a ``LootTable`` the game does not read as an id,
    ``Items`` that is no list, an entry that is no compound, a stack stored
    as before item components (``Count`` or ``tag``, which the game's fixer
    converts and this does not), a ``Slot`` that is no byte, an ``id`` left
    out or no string, an item an older game had whose fixer may rename it,
    a ``count`` that is no int, ``components`` that are no compound,
    ``max_stack_size`` given twice or as anything but those values, and an
    unread version. Each is refused rather than guessed: nothing here reads
    what the game makes of it, and a guess would put into a comparator's
    reading a count or a slot the game may not.

    The game's own answers are vendored: what a comparator read of what the
    game loaded, in ``fixtures/redstone.json``'s hand cases
    ``a_comparator_reads_a_hopper_by_the_formula``,
    ``the_game_loads_a_lenient_count`` (consistent with the count above, as
    a dropped entry would be),
    ``a_later_entry_at_one_slot_replaces_the_first``,
    ``an_unknown_item_and_a_slot_past_the_container_are_dropped``,
    ``a_stack_over_its_size_counts_whole`` (64 ender pearls in one slot,
    kept as they are), ``the_stack_size_component_rounds_as_float32`` and
    ``a_removed_stack_size_is_one``; and what the game loaded and saved, in
    ``fixtures/contents.json``'s witnesses ``w.unknown_item``,
    ``w.slot_past_size`` and ``w.overstack``, with
    ``w.chest_cart_slot_past_size`` and ``w.hopper_cart_slot_past_size``,
    slot 27 of a chest minecart's 27 and slot 5 of a hopper minecart's 5,
    dropped: a container minecart loads its ``Items`` through the same
    ``loadAllItems`` (``ContainerEntity.readChestVehicleSaveData``, 47-58).
    The rest is read off the jar (javap, 26.3). The stack codec validates
    nothing: ``ItemStack.MAP_CODEC`` is ``MapCodec.recursive`` over the
    record codec (``<clinit>``, 85-96), whose constructor,
    ``ItemStack(Holder, int, DataComponentPatch)``, applies the components
    as given (0-16), and ``validateComponents``, which refuses a stack that
    has ``max_damage`` and stacks past 1 (0-43), runs only through
    ``validateStrict`` -- so a damageable stack given a size of 64 is kept
    at 64. And a stack stored with ``Count`` is the fixer's to
    convert: ``ItemStackComponentizationFix$ItemStackData.read`` takes
    ``Count`` (15-21) and ``write`` writes it as ``count`` (23-36).

    Refused (``NBTError``): ``slots`` that is no whole number of at least 1,
    a ``tag`` that is no ``TagCompound``, and a ``data_version`` that is no
    whole number.
    """
    from .item_registry import (EMPTY_ITEM, GAME_VERSION, ITEM_IDS,
                                VERSIONS, game_of, last_held,
                                max_stack_size)  # at first use (test_plan_view)

    if isinstance(slots, bool) or not isinstance(slots, int) or slots < 1:
        raise NBTError(f"a container has at least one slot, not {slots!r}")
    if data_version is not None and (isinstance(data_version, bool)
                                     or not isinstance(data_version, int)):
        raise NBTError(f"data_version={data_version!r} is no DataVersion: "
                       f"pass the chunk's, or None for a plan alone")
    if tag is None:
        return StoredItems(slots, (), (), ())
    if not isinstance(tag, TagCompound):
        raise NBTError(f"a block entity is a TagCompound, not "
                       f"{_a(type(tag).__name__)}")
    if data_version is not None and data_version not in VERSIONS:
        read_at = ", ".join(f"{version} ({game_of(version)})"
                            for version in VERSIONS)
        return StoredItems(slots, (), (), (
            f"a container in a chunk at DataVersion {data_version}: stored "
            f"items are read only at {read_at}",))
    named = tag.get("id")
    rolls = None        # no type named: whether it rolls a table is not known
    if named is not None:
        if not isinstance(named, str):
            return StoredItems(slots, (), (), (
                f"its id is {_a(_kind(named))}, not a block entity's type: "
                f"what the game makes of it is not read here",))
        kind = _game_id(str(named))
        namespace, _, bare = kind.partition(":")
        if namespace == "minecraft" and bare in _HELD_ELSEWHERE:
            return StoredItems(slots, (), (), (
                f"{_a(kind)} keeps what it holds in {_HELD_ELSEWHERE[bare]}, "
                f"not in Items: what it holds is not read before phase 4",))
        if namespace != "minecraft" or bare not in _LOADS_ITEMS:
            return StoredItems(slots, (), (), (
                f"{_a(kind)} is no container whose Items any rule here reads: "
                f"what it holds is not read here",))
        rolls = bare in _ROLLS_LOOT
    if "LootTable" in tag and rolls is not False:
        table = tag["LootTable"]
        if not isinstance(table, str) or not _readable(str(table)):
            shown = (repr(str(table)) if isinstance(table, str)
                     else _a(_kind(table)))
            why = (f"its LootTable is {shown}, not a loot table's id: what "
                   f"the game loads beside it is not read here")
        elif rolls:
            why = (f"it rolls its items from the loot table "
                   f"{_game_id(str(table))} the first time anything reads it "
                   f"in the game, which no rule here follows")
        else:
            why = (f"it names the loot table {_game_id(str(table))} and no "
                   f"block entity type: whether the game rolls its items from "
                   f"it or loads its Items is not read here")
        return StoredItems(slots, (), (), (why,))
    items = tag.get("Items")
    if items is None:
        return StoredItems(slots, (), (), ())
    if not isinstance(items, TagList):
        return StoredItems(slots, (), (), (
            f"its Items is {_a(_kind(items))}, not a TAG_List: what the game "
            f"makes of it is not read here",))
    size_key = _game_id(_MAX_STACK_SIZE)
    held: dict[int, tuple[int, StoredStack]] = {}
    dropped: list[tuple[int, str]] = []
    unread: list[str] = []
    for n, entry in enumerate(items):
        if not isinstance(entry, TagCompound):
            unread.append(f"entry {n} is {_a(_kind(entry))}, not a compound: "
                          f"what the game makes of it is not read here")
            continue
        if "Count" in entry or "tag" in entry:
            unread.append(f"entry {n} is an item stack stored as before "
                          f"1.20.5 (Count, tag), which the game's own fixer "
                          f"reads, not this model")
            continue
        ident = entry.get("id")
        if not isinstance(ident, str):
            unread.append(
                f"entry {n} has no id: what the game makes of it is not read "
                f"here" if ident is None else
                f"entry {n}'s id is {_a(_kind(ident))}, not a string: what "
                f"the game makes of it is not read here")
            continue
        item = _game_id(str(ident))
        # The empty stack's item, then an item the game lacks: either fails
        # the stack's codec, so the entry sets no slot, whatever else it
        # says, and an earlier entry at its slot stands.
        if item == EMPTY_ITEM:
            dropped.append((n, f"entry {n}: the game refuses a stack of "
                               f"{item}, the empty stack's item"))
            continue
        if item not in ITEM_IDS:
            # An item an older game read had and the current game lacks, in
            # a chunk of that game or an older one: the current game's fixer
            # reads the chunk up, and may rename the item on the way.
            # last_held names no version of the current game's, and a plan
            # alone is read as the current game writes one: no fixer runs.
            had = None if data_version is None else last_held("item", item)
            if had is not None and had >= data_version:
                unread.append(
                    f"entry {n} holds {item}, which Minecraft {game_of(had)} "
                    f"(DataVersion {had}) had and Minecraft {GAME_VERSION} "
                    f"does not: what the game's own fixer makes of it is not "
                    f"read here")
                continue
            dropped.append((n, f"entry {n}: the game has no item {item}"))
            continue
        given = entry.get("Slot")
        if given is not None and not isinstance(given, TagByte):
            unread.append(f"entry {n}'s Slot is {_a(_kind(given))}, not a "
                          f"TAG_Byte: what the game makes of it is not read "
                          f"here")
            continue
        slot = 0 if given is None else int(given) & 255
        # A slot past the container is left out however its stack reads.
        if slot >= slots:
            dropped.append((n, f"entry {n}: slot {slot} is outside the "
                               f"container's {_count(slots, 'slot', 'slots')}"))
            continue
        count = entry.get("count")
        if count is not None and not isinstance(count, TagInt):
            unread.append(f"entry {n}'s count is {_a(_kind(count))}, not a "
                          f"TAG_Int: what the game makes of it is not read "
                          f"here")
            continue
        size = _stack_size(entry, n, item, size_key, max_stack_size, unread)
        if size is None:
            continue
        stack = StoredStack(slot, item,
                            int(count) if count is not None and 1 <= count <= 99
                            else 1, size)
        earlier = held.get(slot)
        if earlier is not None:
            dropped.append((earlier[0], f"entry {earlier[0]}: entry {n} at slot "
                                        f"{slot} replaces it"))
        held[slot] = (n, stack)
    if unread:
        return StoredItems(slots, (), (), tuple(sorted(unread)))
    return StoredItems(slots,
                       tuple(stack for _, (_, stack) in sorted(held.items())),
                       tuple(why for _, why in sorted(dropped,
                                                      key=lambda pair: pair[0])),
                       ())


def _stack_size(entry, n: int, item: str, size_key: str, default_size,
                unread: list) -> int | None:
    """How many entry ``n``'s stack holds when full: ``item``'s default
    (``default_size``, the registry's), or what its ``components`` say of
    ``max_stack_size``. None where that cannot be said, the reason added to
    ``unread``: components that are no compound, the size given twice
    (bare and namespaced, or set and removed, which the game keeps one of
    by an order no rule here reads), a size that is no int from 1 to 99,
    or a removal whose value is no compound."""
    components = entry.get("components")
    if components is None:
        return default_size(item)
    if not isinstance(components, TagCompound):
        unread.append(f"entry {n}'s components are {_a(_kind(components))}, "
                      f"not a compound: what the game makes of them is not "
                      f"read here")
        return None
    sizes = [(key, value) for key, value in components.items()
             if _game_id(key[1:] if key.startswith("!") else key) == size_key]
    if not sizes:
        return default_size(item)
    if len(sizes) > 1:
        unread.append(f"entry {n} gives {_MAX_STACK_SIZE} as "
                      f"{' and '.join(key for key, _ in sizes)}: which of them "
                      f"the game keeps is not read here")
        return None
    key, value = sizes[0]
    if key.startswith("!"):
        if isinstance(value, TagCompound):
            return 1
        unread.append(f"entry {n}'s {key} is {_a(_kind(value))}, not a "
                      f"compound: what the game makes of it is not read here")
        return None
    if isinstance(value, TagInt) and 1 <= value <= 99:
        return int(value)
    shown = str(int(value)) if isinstance(value, TagInt) else _a(_kind(value))
    unread.append(f"entry {n}'s {key} is {shown}, not a TAG_Int from 1 to "
                  f"99: what the game makes of it is not read here")
    return None


# --------------------------------------------------------------------------
# Where a world border's walls stand
# --------------------------------------------------------------------------

#: How far from the origin, on either axis, a world border's walls may
#: stand: ``WorldBorder.absoluteMaxSize``, which the game sets from
#: ``MinecraftServer.getAbsoluteMaxWorldSize`` (javap 26.3). A dedicated
#: server takes it from ``max-world-size`` in its server.properties
#: instead (``DedicatedServer.getAbsoluteMaxWorldSize``), a file no save
#: holds, so a server that lowers it is not judged here: this is the
#: game's default, in single player and on a server that leaves it, and no
#: constant of the game's.
BORDER_REACH = 29_999_984

#: How far from the origin, on either axis, the game reads a world border's
#: center. ``WorldBorder.Settings.CODEC`` reads ``center_x`` and
#: ``center_z`` each through ``Codec.doubleRange(-2.9999984E7,
#: 2.9999984E7)``, the figure ``WorldBorder.MAX_CENTER_COORDINATE`` holds,
#: whose check (``Codec.checkRange``, by ``Comparable.compareTo``) takes
#: both ends and refuses a value past either, an infinite one among them,
#: and NaN, which ``Double.compareTo`` ranks above every number. A file it
#: refuses is no border the game stands: ``SavedDataStorage.readSavedData``
#: keeps only what the codec reads, which a refused figure leaves nothing
#: of (``DataResult.error``), and ``computeIfAbsent`` then stands a border
#: of ``WorldBorder.Settings.DEFAULT`` in its place (javap 26.3). The same
#: figure as :data:`BORDER_REACH`, by another rule of the game's.
BORDER_CENTER_REACH = 29_999_984


def border_walls(center_x, center_z, size) -> tuple:
    """``(min_x, max_x, min_z, max_z)``: where a world border centered at
    ``(center_x, center_z)`` stands at ``size`` blocks across, each wall
    half of that from its center and none further from the origin than
    :data:`BORDER_REACH` (``StaticBorderExtent.updateBox``,
    ``MovingBorderExtent.getMinX`` and its kin, ``Mth.clamp``; javap
    26.3). A wall is a coordinate, not a block: the game holds a block
    within the border where ``min_x <= x < max_x`` and ``min_z <= z <
    max_z`` (``WorldBorder.isWithinBounds``), and its collision is
    everything past the whole blocks its walls stand in. Nothing here
    judges the figures: a NaN one stands a wall at NaN, as ``Mth.clamp``
    does."""
    reach = float(BORDER_REACH)

    def clamped(value: float) -> float:
        return -reach if value < -reach else min(value, reach)

    return (clamped(center_x - size / 2),
            clamped(center_x + size / 2),
            clamped(center_z - size / 2),
            clamped(center_z + size / 2))


def _number(value) -> bool:
    """Whether ``value`` is a number as a figure is given: an int or a
    float, never a bool."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _read_border(save, name: str):
    """``(walls, why)`` of dimension ``name``'s world border as the lower
    tier reads it (``save.world_border``): its walls (:func:`border_walls`)
    where the game stands it still, or ``None`` and why not -- its file
    could not be read; it holds a figure the game's own reading refuses, a
    center, a size or the size it moves to that is no number, or a center
    past :data:`BORDER_CENTER_REACH` either way (the game then stands its
    default border in place of the file, which is not read here as the
    save's); or it is on the move, a lerp time above 0 toward another size
    (``WorldBorder.applyInitialSettings`` 69-118 and ``lerpSizeBetween``
    0-33: a lerp toward the size it already has is a border standing
    still, javap 26.3). The figures are asked in the order the game's codec
    reads them, and the first that fails is named.

    Not every file the game's reading refuses is found here. Its codec
    (``WorldBorder.Settings.CODEC``, javap 26.3) requires all nine keys and
    reads each as a number tag, while the lower tier takes a key that is
    missing at its default and a figure stored as numeric text at its
    number; such a file is judged by the walls the lower tier reads, where
    the game would stand its default border. The lower tier does not say
    which keys were stored or as what, and it is not changed in phase 3."""
    try:
        border = save.world_border(name)
        center_x = float(border.center_x)
        center_z = float(border.center_z)
        size = float(border.size)
        lerp_time = int(border.lerp_time)
        lerp_target = float(border.lerp_target)
    except (NBTError, OSError, EOFError, TypeError, ValueError,
            OverflowError) as caught:
        # The lower tier's own words; a file that is no gzip is an OSError
        # from the decompressor, one cut short an EOFError, a figure stored
        # as text a ValueError from float(), and a lerp_time stored as an
        # infinite double an OverflowError from int().
        return None, f"the world border of {name} could not be read: {caught}"
    centers = {"center_x": center_x, "center_z": center_z}
    reach = BORDER_CENTER_REACH
    for figure, value in {**centers, "size": size}.items():
        if math.isnan(value):
            return None, (f"the world border of {name} holds {figure} "
                          f"{value}, which is no number, so where its walls "
                          f"stand cannot be said")
        if figure in centers and not -reach <= value <= reach:
            return None, (f"the world border of {name} holds {figure} "
                          f"{value}, which the game's own reading refuses -- "
                          f"it reads a center only from -{reach} to {reach} "
                          f"(WorldBorder.Settings.CODEC) -- so the game "
                          f"stands its default border in place of this "
                          f"one, which is not read as the save's")
    if lerp_time > 0 and lerp_target != size:
        if math.isnan(lerp_target):
            return None, (f"the world border of {name} holds lerp_target "
                          f"{lerp_target}, which is no number, so where its "
                          f"walls stand cannot be said")
        start = border_walls(center_x, center_z, size)
        end = border_walls(center_x, center_z, lerp_target)
        return None, (f"the world border of {name} is on the move: it runs "
                      f"from {_walls_said(start)} to {_walls_said(end)} once "
                      f"the world loads (lerp_time {lerp_time}), so where its "
                      f"walls stand at any moment cannot be said")
    return border_walls(center_x, center_z, size), None


def _figure(value: float) -> str:
    """A coordinate of a border's wall in words: a whole one without its
    point."""
    return str(int(value)) if value.is_integer() else repr(value)


def _walls_said(walls) -> str:
    """Where a border's walls stand (:func:`border_walls`), in words."""
    x0, x1, z0, z1 = walls
    return (f"x {_figure(x0)} to {_figure(x1)} and z {_figure(z0)} to "
            f"{_figure(z1)}")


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

#: The floor and top of each vanilla dimension, ``(min_y, max_y)``: the
#: game's own dimension types (``-64`` and ``384`` high in the overworld,
#: ``0`` and ``256`` in the nether and the end), the heights the lower
#: tier's ``Dimension.section_range`` falls back on, held equal to its
#: sections by ``tests/test_plan_view.py``.
_VANILLA_HEIGHTS = MappingProxyType({
    "minecraft:overworld": (-64, 319),
    "minecraft:the_nether": (0, 255),
    "minecraft:the_end": (0, 255),
})


class _World:
    """The world one view reads, and all of it read so far, shared by that
    view and every view made from it by :meth:`PlanView.with_cells`."""

    __slots__ = ("save", "dim", "accessors", "reasons", "unread", "states",
                 "tiles", "boxes", "border", "finished")

    def __init__(self, save, dim):
        self.save = save
        self.dim = dim
        self.border = _UNSEEN       # (walls | None, why | None), read once
        self.finished = None        # (min_y, max_y) over finished chunks read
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
            elif not found.legacy and found.finished:
                low, high = found.min_y, found.max_y
                if self.finished is not None:
                    low = min(low, self.finished[0])
                    high = max(high, self.finished[1])
                self.finished = (low, high)
        self.accessors[chunk] = found
        return found

    def level_heights(self, accessor):
        """``((min_y, max_y), None)``: the dimension's floor and top, the
        game's ``getMinY()`` and ``getMaxY()``, where ``accessor`` is the
        chunk of the cell asked about, already read; ``(None, why)`` where
        they are not known.

        Read off nothing but what the view has already read, so an ask of
        the heights opens no region and decodes no chunk the view's own
        reads did not: a dimension of chunks Minecraft 1.13 to 1.17 saved
        holds no chunk to read them off, and searching it for one would be
        a pass over the whole world. A data pack can give a dimension any
        height, so the finished chunks the 1.18 or later game saved that
        the view has read (``Blocks.min_y``, the floor the chunk records,
        and ``max_y``, the top of its highest section) speak first. In a
        vanilla dimension (:data:`_VANILLA_HEIGHTS`) a floor those chunks
        agree with is the vanilla floor, and the top is the vanilla top or
        any higher one they hold, since a chunk another tool stored without
        its upper sections tops out at the highest it stored; a floor they
        do not agree with is a data pack's, and they are all there is. A
        dimension that is not vanilla is what those chunks say; where the
        view has read none, a chunk of the 1.18 or later game's own
        heights are answered, and a chunk Minecraft 1.13 to 1.17 saved,
        whose ``(0, 255)`` is no level's but the game's then, answers none,
        with why."""
        read = self.finished
        vanilla = _VANILLA_HEIGHTS.get(self.dim.name)
        if vanilla is not None:
            if read is None:
                return vanilla, None
            if read[0] == vanilla[0]:
                return (vanilla[0], max(vanilla[1], read[1])), None
            return read, None
        if read is not None:
            return read, None
        if not accessor.legacy:
            return (accessor.min_y, accessor.max_y), None
        return None, (f"{self.dim.name} has no vanilla height, and no "
                      f"finished chunk the 1.18 or later game saved has been "
                      f"read in it to read one off; a chunk Minecraft 1.13 "
                      f"to 1.17 saved stores its own 0 to 255, not the "
                      f"level's")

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

    def walls(self):
        """``(walls, why)`` of the dimension's world border
        (:func:`_read_border`), read at the first ask and kept."""
        if self.border is _UNSEEN:
            self.border = _read_border(self.save, self.dim.name)
        return self.border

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
      (``paste=``), and the world's elsewhere; and :meth:`block_entity_why`
      -- why that is not read, where what stands under the plan is
      answered and is not read;
    * :meth:`stored_items` -- what a container at a cell holds once the
      plan is written, as the game loads it (:func:`stored_items`), and
      :meth:`chunk_version` -- the DataVersion of the chunk a cell stands
      in, which that reading is made at;
    * :meth:`entities` -- the plan's entities in a box, then the world's;
    * :meth:`y_range` -- the level's floor and top, the dimension's
      heights, where the chunk holding a cell is read (and
      :meth:`y_range_why` why they are not known where they are not), and
      :meth:`in_border` -- whether a cell is inside the dimension's world
      border, with :meth:`border_why` saying
      why that is not known where it is not: the world's bounds, which a
      plan alone (:meth:`of`) has only where it is given them;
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
                 "_elsewhere", "_base", "_sorted", "_y_range", "_walls")

    def __init__(self, world, overlay, tiles, beings, paste, flags, elsewhere,
                 base=None, y_range=None, walls=None):
        """Made by :meth:`over`, :meth:`of` or :meth:`with_cells`, which
        check what they are given; nothing here does. ``y_range`` and
        ``walls`` are a plan alone's: the bounds :meth:`of` was given, the
        border as :func:`border_walls` stands it."""
        self._world = world
        self._overlay = overlay
        self._tiles = tiles
        self._beings = beings
        self._paste = paste
        self._flags = flags
        self._elsewhere = elsewhere
        self._y_range = y_range
        self._walls = walls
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
           flags: WorldFlags = VANILLA_FLAGS, y_range=None,
           border=None) -> "PlanView":
        """``cells``, the whole of a plan, with no world under it.

        A cell the plan does not lay reads as ``elsewhere`` -- air, by
        default: a plan alone in empty space, as the game's test server
        places one -- or, with ``elsewhere=None``, as not read: ``None``,
        with :meth:`why` saying so. ``flags`` stands for the world's
        ``level.dat``. ``y_range=(lo, hi)`` stands for the world's lowest
        and highest y, which :meth:`y_range` answers at every cell, and
        ``border=(center_x, center_z, size)`` for its world border, which
        :meth:`in_border` judges by; with neither, the plan has no floor,
        no top and no border. Refused as :meth:`over` refuses a plan, and as
        ``NBTError`` ``elsewhere`` that is no block state, a ``y_range``
        that is not two whole numbers, the lower first, and a ``border``
        that is not three finite numbers with a size above 0.
        """
        plan = _plan_of(cells)
        tiles = _plan_tiles(block_entities, plan)
        beings = _plan_entities(entities)
        if y_range is not None:
            if not (isinstance(y_range, (tuple, list)) and len(y_range) == 2
                    and all(isinstance(v, int) and not isinstance(v, bool)
                            for v in y_range)
                    and y_range[0] <= y_range[1]):
                raise NBTError(f"y_range={y_range!r}: give the world's lowest "
                               f"and highest y, two whole numbers")
            y_range = (int(y_range[0]), int(y_range[1]))
        walls = None
        if border is not None:
            figures = None
            if (isinstance(border, (tuple, list)) and len(border) == 3
                    and all(_number(v) for v in border)):
                try:
                    # A whole number too large for a float overflows here.
                    figures = tuple(float(v) for v in border)
                except OverflowError:
                    figures = None
            if not (figures is not None
                    and all(math.isfinite(v) for v in figures)
                    and figures[2] > 0):
                raise NBTError(f"border={border!r}: give the border's center "
                               f"x, center z and size, three numbers")
            walls = border_walls(*figures)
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
        return cls(None, plan, tiles, beings, True, flags, elsewhere,
                   y_range=y_range, walls=walls)

    def with_cells(self, cells) -> "PlanView":
        """This view with ``cells`` laid over its plan, later cells winning.

        The new view shares this one's world and all of it read so far, its
        flags, its bounds (:meth:`y_range`, :meth:`in_border`), its plan's
        entities and its block entities: a cell laid here
        keeps the block entity this view answered there, since a reader that
        lays cells to work out where a plan settles changes how a block
        stands, never which block it is. Refused as :meth:`over` refuses an
        overlay.
        """
        laid = _plan_of(cells)
        return PlanView(self._world, {**self._overlay, **laid}, self._tiles,
                        self._beings, self._paste, self._flags,
                        self._elsewhere, base=self._base,
                        y_range=self._y_range, walls=self._walls)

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
        change it. ``None`` where the cell is not read, which
        :meth:`block_entity_why` tells from none stored. Whether a block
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

    def block_entity_why(self, cell) -> str | None:
        """Why what :meth:`block_entity` answers at ``cell`` is not read, or
        ``None`` where it is.

        Its answer is what stands under the plan wherever the plan neither
        gives a block entity there nor clears one: at a cell the plan does
        not lay; under a block a set (``paste=False``) lays that holds a
        block entity, with none of the plan's there; and at a cell a view
        made by :meth:`with_cells` lays where the view it came from answers
        so. Under the plan is the world, and where the world's chunk there
        is not read -- never generated, or not readable -- whether a block
        entity is stored there is not known, so a ``None`` there is not the
        fresh one the game makes where none is stored. The words name the
        cell and the chunk's reason as :meth:`why` gives it, after ``the
        plan keeps the world's there`` where the plan lays the cell. A plan
        alone (:meth:`of`) with ``elsewhere=None`` reads nothing outside the
        plan it was made with, and says so the same way. ``None`` wherever
        the answer is read: the plan's own block entity, or none where a
        paste clears the world's or a set lays a block that holds none; the
        world's from a chunk that was read, whether one is stored there or
        not; and a plan alone's ``elsewhere``. A malformed cell is an
        ``NBTError``.
        """
        cell = _cell(cell)
        base = self._base
        if cell in base._overlay:
            if (base._paste or self._world is None
                    or base._tiles.get(cell) is not None
                    or block_entity_of(base._overlay[cell].name) is None):
                # The plan's own, or none: a paste clears the world's, and a
                # set drops it under a block that holds none.
                return None
        elif self._world is None:
            if self._elsewhere is not None:
                return None
            if cell in self._overlay:
                return (f"what the block entity at {cell} holds is not read: "
                        f"the plan keeps what stands there, and a view of a "
                        f"plan alone reads nothing outside the plan it was "
                        f"made with")
            return (f"what the block entity at {cell} holds is not read: "
                    f"{cell} is not in the plan, and a view of a plan alone "
                    f"reads nothing else")
        if self.chunk_version(cell) is not None:
            return None
        reason = self._world.why(cell) or "its chunk cannot be read"
        if cell in self._overlay:
            return (f"what the block entity at {cell} holds is not read: the "
                    f"plan keeps the world's there, and {reason}")
        return f"what the block entity at {cell} holds is not read: {reason}"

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

    def stored_items(self, cell) -> StoredItems | None:
        """What the container at ``cell`` holds once the plan is written, as
        the game loads it (:func:`stored_items`).

        ``None`` where the cell's block holds no container: no block entity
        (:func:`~heaton_voxel.craft.block_facts.block_entity_of`), or one
        that is no ``Container`` or whose slots the probe could not count.
        Where nothing is read at the cell, ``StoredItems(0, (), (), (why,))``,
        ``why`` being :meth:`why`'s. Where the block holds a container and no
        block entity is stored there, the game makes a fresh one the first
        time anything asks the level for it, and it is empty:
        ``StoredItems(slots, (), (), ())`` (javap, 26.3,
        ``Level.getBlockEntity`` 29-41 and ``LevelChunk.getBlockEntity``
        55-81, ``IMMEDIATE``), a jukebox's and a decorated pot's as much as
        any. But where the block entity answered there is not read
        (:meth:`block_entity_why`) -- one a set (``paste=False``) keeps under
        the plan's block, or one a view made by :meth:`with_cells` keeps
        under a cell it lays, where the world's chunk there is not read, or
        where the view it was made from is a plan alone that reads nothing
        there -- whether one is stored is not known: it is not read, and
        ``unread`` is that member's reason. A stored one of
        another type than the block holds is not read, and ``unread`` names
        both: what the game makes of that is not judged before phase 4.
        Otherwise :func:`stored_items` of :meth:`block_entity` at
        :meth:`chunk_version` -- the plan's block entity where the plan lays
        the cell, read at the version of the chunk it is laid in, since the
        writer pastes at each chunk's own -- which reads no stored jukebox
        or decorated pot, since each keeps what it holds under a key of its
        own. A block entity the plan lays in a chunk that is not read has no
        version to be read at, so it is not read either, and ``unread``
        names the chunk. A chunk whose block entities cannot be read at all
        is an ``NBTError`` naming it, as :meth:`block_entity` refuses it; a
        malformed cell is one too.
        """
        cell = _cell(cell)
        state = self.state(cell)
        if state is None:
            return StoredItems(0, (), (), (self.why(cell)
                                           or f"{cell} cannot be read",))
        holds = block_entity_of(state.name)
        if holds is None or holds[1] is None or holds[1] < 1:
            return None
        kind, slots = holds
        tile = self.block_entity(cell)
        if tile is None:
            # None stored, and the game makes a fresh one -- unless what is
            # answered here is what stands under the plan and that is not
            # read, so that none is stored there is not known.
            why = self.block_entity_why(cell)
            return StoredItems(slots, (), (), () if why is None else (why,))
        stored = tile.get("id")
        if not isinstance(stored, str) or _game_id(str(stored)) != kind:
            what = (f"is {_a(_game_id(str(stored)))}" if isinstance(stored, str)
                    else "has no id")
            return StoredItems(slots, (), (), (
                f"the block entity at {cell} {what}, and {_a(state.name)} "
                f"holds {_a(kind)}: what the game makes of that is not judged "
                f"before phase 4",))
        version = self.chunk_version(cell)
        if version is None and self._world is not None:
            reason = self._world.why(cell) or "its chunk cannot be read"
            return StoredItems(slots, (), (), (
                f"what the block entity at {cell} holds is not read: "
                f"{reason}, so the DataVersion it is stored at is not known",))
        return stored_items(tile, slots=slots, data_version=version)

    def chunk_version(self, cell) -> int | None:
        """The DataVersion of the chunk holding ``cell``, as the lower tier
        reads it (``Blocks.data_version``, the one the machine writer pastes
        at), for a cell the plan lays as much as for any other, since the
        writer pastes at each chunk's own version. ``None`` for a plan alone
        (:meth:`of`) and for a chunk that is not read: never generated, or
        not readable. A malformed cell is an ``NBTError``."""
        x, _, z = _cell(cell)
        if self._world is None:
            return None
        accessor = self._world.accessor((x >> 4, z >> 4))
        return None if accessor is None else accessor.data_version

    # -- the world's bounds --------------------------------------------------

    def y_range(self, cell) -> tuple[int, int] | None:
        """``(min_y, max_y)``: the level's floor and top where ``cell``
        stands, the game's ``Level.getMinY()`` and ``getMaxY()``
        (``LevelHeightAccessor``; ``getMaxY`` is ``getMinY + getHeight -
        1``), which are the dimension's and not the chunk's: ``(-64, 319)``
        in a vanilla overworld, ``(0, 255)`` in the nether and the end.

        Over a save, for a cell whose chunk is read, the dimension's
        heights as :meth:`_World.level_heights` reads them off what the view
        has read and nothing else: never a region the view did not open.
        A chunk's own ``Blocks.min_y`` and ``max_y`` are the level's only
        for a chunk the 1.18 or later game saved whole: a chunk Minecraft
        1.13 to 1.17 saved stores ``(0, 255)`` where the game loading it
        stands the overworld's ``-64`` floor, and a chunk some other tool
        stored without its upper sections tops out at the highest one it
        stored. In a vanilla dimension the vanilla heights stand unless a
        finished chunk read says a data pack moved them; in a dimension a
        data pack made, the finished chunks read say them, and with none
        read, the cell's own chunk does where the 1.18 or later game saved
        it, and nothing does where Minecraft 1.13 to 1.17 did
        (:meth:`y_range_why`).

        ``None`` for a chunk not read -- never generated, or not readable
        -- or whose dimension's heights are not known, and for a plan alone
        (:meth:`of`) made with no ``y_range=``, which has no floor and no
        top unless it is given them; a plan alone made with one answers it
        at every cell. A malformed cell is an ``NBTError``."""
        x, _, z = _cell(cell)
        if self._world is None:
            return self._y_range
        accessor = self._world.accessor((x >> 4, z >> 4))
        if accessor is None:
            return None
        return self._world.level_heights(accessor)[0]

    def y_range_why(self, cell) -> str | None:
        """Why :meth:`y_range` is ``None`` at ``cell`` over a save: the
        chunk holding it is not read (:meth:`why` names how), or the
        dimension's heights are not known, in words saying why. ``None``
        where :meth:`y_range` answers, and for a plan alone (:meth:`of`),
        whose heights are what it was given or none. A malformed cell is an
        ``NBTError``."""
        x, _, z = _cell(cell)
        if self._world is None:
            return None
        accessor = self._world.accessor((x >> 4, z >> 4))
        if accessor is None:
            return "the chunk holding it is not read"
        return self._world.level_heights(accessor)[1]

    def in_border(self, cell) -> bool | None:
        """Whether ``cell`` is inside the world border: the game's
        ``WorldBorder.isWithinBounds(BlockPos)`` (javap, 26.3,
        ``isWithinBounds(DDD)`` 0-53), ``min_x <= x < max_x`` and ``min_z <=
        z < max_z``, the walls :func:`border_walls` of the border's center
        and size, each clamped to :data:`BORDER_REACH`
        (``StaticBorderExtent.updateBox``). y is not asked.

        Over a save, the border of the dimension read
        (``save.world_border``), read once at the first ask; ``None`` where
        that is not known -- the border is on the move, its file could not
        be read, or it holds a figure the game's own reading refuses that
        the view finds (a center or a size that is no number, a center past
        :data:`BORDER_CENTER_REACH`: the game stands its default border in
        place of such a file, and the view does not read that default as
        the save's) -- which :meth:`border_why` then says. A key missing
        from the file, or a figure stored as numeric text, the game also
        refuses and the view does not find: it judges by the walls the
        lower tier reads there (:func:`_read_border`). A plan alone
        (:meth:`of`) with no ``border=`` has no border, so every cell is
        inside it: ``True``, as it has no floor and no top; with one, the
        rule above.

        :data:`BORDER_REACH` is the game's default reach, not a constant of
        the game's: a dedicated server sets its own from ``max-world-size``
        in its ``server.properties``, a file no save holds, and that is not
        read, so a cell this answers ``True`` for may be outside the border
        of a server that lowers it. A malformed cell is an ``NBTError``."""
        x, _, z = _cell(cell)
        if self._world is None:
            walls = self._walls
            if walls is None:
                return True
        else:
            walls, _ = self._world.walls()
            if walls is None:
                return None
        min_x, max_x, min_z, max_z = walls
        return min_x <= x < max_x and min_z <= z < max_z

    def border_why(self) -> str | None:
        """Why :meth:`in_border` is ``None``, in words naming the dimension
        and the figure: the border's file could not be read (the lower
        tier's own words), a figure of it the game's reading refuses, or
        the border is on the move. ``None`` where the border is known, and
        for a plan alone (:meth:`of`), whose border is what it was given or
        none."""
        if self._world is None:
            return None
        return self._world.walls()[1]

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
