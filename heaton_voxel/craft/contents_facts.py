"""What every block entity and entity a contents value writes holds empty,
as the game itself saves it, by kind and DataVersion. GENERATED.

Written by tools/probe_contents.py from Minecraft 26.2 (DataVersion 4903),
26.3 (DataVersion 5023), 26.4 (DataVersion 5136) and 26.4.1 (DataVersion
5141): what each of the 18 block entity kinds holds empty, loaded and saved
by each game, each container's slots, and whether 26.4.1's own chunk fixer
turns each older game's cases into its own; and what each of the 10 entity
kinds holds empty, saved inside 26.4.1's test server through
tools/gametest/Bench.java, whose digest is BENCH. Regenerate rather than
edit: rerun the probe after a game update, and after any change to
tools/gametest/Bench.java.

Templates are SNBT text, parsed once a process and copied on every call, so
a caller may change what it is given. A leaf over the SNBT reader.
"""

from __future__ import annotations

from functools import lru_cache

from ..nbt import TagByteArray, TagCompound, TagIntArray, TagList, TagLongArray
from ..snbt import parse_snbt

#: Every game read, ``(DataVersion, version id)``, oldest first.
GAMES: tuple = (
    (4903, '26.2'),
    (5023, '26.3'),
    (5136, '26.4'),
    (5141, '26.4.1'),
)
#: Every DataVersion a block entity's contents were read at, ascending.
PROBED_VERSIONS: tuple = (
    4903,
    5023,
    5136,
    5141,
)
#: The newest DataVersion read: the one the older cases are fixed toward,
#: and the game whose test server the entities were read in.
NEWEST = 5141
#: Every DataVersion an entity was read at.
ENTITY_VERSIONS: tuple = (
    5141,
)
#: sha256 of ``tools/gametest/Bench.java`` as the entity answers were read
#: through it; None until they are.
BENCH = '65a6f7373fb843811da436ef73f5748373573433d3bdc7166fa8bcebf543a429'
#: The block entity types a contents value writes, as read.
KINDS: tuple = (
    'minecraft:barrel',
    'minecraft:beehive',
    'minecraft:bell',
    'minecraft:blast_furnace',
    'minecraft:brewing_stand',
    'minecraft:chest',
    'minecraft:chiseled_bookshelf',
    'minecraft:comparator',
    'minecraft:crafter',
    'minecraft:daylight_detector',
    'minecraft:dispenser',
    'minecraft:dropper',
    'minecraft:furnace',
    'minecraft:hopper',
    'minecraft:lectern',
    'minecraft:skull',
    'minecraft:smoker',
    'minecraft:trapped_chest',
)
#: The entity types a contents value writes, as read.
ENTITY_KINDS: tuple = (
    'minecraft:chest_minecart',
    'minecraft:chicken',
    'minecraft:cow',
    'minecraft:glow_item_frame',
    'minecraft:hopper_minecart',
    'minecraft:item_frame',
    'minecraft:minecart',
    'minecraft:painting',
    'minecraft:sheep',
    'minecraft:villager',
)
#: The item components a stack carries.
COMPONENTS: tuple = (
    'minecraft:custom_name',
    'minecraft:fireworks',
    'minecraft:writable_book_content',
    'minecraft:written_book_content',
)
#: What the game's ``saveWithFullMetadata`` adds to a block entity that a
#: paste supplies: its position.
SAVE_ADDS: tuple = (
    'x',
    'y',
    'z',
)

#: ``{kind: slots}``: a container's size, None for a kind that is none.
_SLOTS: dict = {
    'minecraft:barrel': 27,
    'minecraft:beehive': None,
    'minecraft:bell': None,
    'minecraft:blast_furnace': 3,
    'minecraft:brewing_stand': 5,
    'minecraft:chest': 27,
    'minecraft:chiseled_bookshelf': 6,
    'minecraft:comparator': None,
    'minecraft:crafter': 9,
    'minecraft:daylight_detector': None,
    'minecraft:dispenser': 9,
    'minecraft:dropper': 9,
    'minecraft:furnace': 3,
    'minecraft:hopper': 5,
    'minecraft:lectern': None,
    'minecraft:skull': None,
    'minecraft:smoker': 3,
    'minecraft:trapped_chest': 27,
}
#: ``{(kind, DataVersion): SNBT}``: the game's own save of ``{id: kind}``,
#: less ``x``, ``y`` and ``z``.
_EMPTY: dict = {
    ('minecraft:barrel', 4903): '{Items:[],components:{},id:"minecraft:barrel"}',
    ('minecraft:barrel', 5023): '{Items:[],components:{},id:"minecraft:barrel"}',
    ('minecraft:barrel', 5136): '{Items:[],components:{},id:"minecraft:barrel"}',
    ('minecraft:barrel', 5141): '{Items:[],components:{},id:"minecraft:barrel"}',
    ('minecraft:beehive', 4903): '{bees:[],components:{},id:"minecraft:beehive"}',
    ('minecraft:beehive', 5023): '{bees:[],components:{},id:"minecraft:beehive"}',
    ('minecraft:beehive', 5136): '{bees:[],components:{},id:"minecraft:beehive"}',
    ('minecraft:beehive', 5141): '{bees:[],components:{},id:"minecraft:beehive"}',
    ('minecraft:bell', 4903): '{components:{},id:"minecraft:bell"}',
    ('minecraft:bell', 5023): '{components:{},id:"minecraft:bell"}',
    ('minecraft:bell', 5136): '{components:{},id:"minecraft:bell"}',
    ('minecraft:bell', 5141): '{components:{},id:"minecraft:bell"}',
    ('minecraft:blast_furnace', 4903): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0s,cooking_total_time:0s,id:"minecraft:blast_furnace",lit_time_remaining:0s,lit_total_time:0s}',
    ('minecraft:blast_furnace', 5023): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:blast_furnace",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:blast_furnace', 5136): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:blast_furnace",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:blast_furnace', 5141): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:blast_furnace",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:brewing_stand', 4903): '{BrewTime:0s,Fuel:0b,Items:[],components:{},id:"minecraft:brewing_stand"}',
    ('minecraft:brewing_stand', 5023): '{BrewTime:0,Fuel:0,Items:[],components:{},id:"minecraft:brewing_stand",speed_multiplier:1.0f,total_brew_time:400,total_fuel:20}',
    ('minecraft:brewing_stand', 5136): '{BrewTime:0,Fuel:0,Items:[],components:{},id:"minecraft:brewing_stand",speed_multiplier:1.0f,total_brew_time:400,total_fuel:20}',
    ('minecraft:brewing_stand', 5141): '{BrewTime:0,Fuel:0,Items:[],components:{},id:"minecraft:brewing_stand",speed_multiplier:1.0f,total_brew_time:400,total_fuel:20}',
    ('minecraft:chest', 4903): '{Items:[],components:{},id:"minecraft:chest"}',
    ('minecraft:chest', 5023): '{Items:[],components:{},id:"minecraft:chest"}',
    ('minecraft:chest', 5136): '{Items:[],components:{},id:"minecraft:chest"}',
    ('minecraft:chest', 5141): '{Items:[],components:{},id:"minecraft:chest"}',
    ('minecraft:chiseled_bookshelf', 4903): '{Items:[],components:{},id:"minecraft:chiseled_bookshelf",last_interacted_slot:-1}',
    ('minecraft:chiseled_bookshelf', 5023): '{Items:[],components:{},id:"minecraft:chiseled_bookshelf",last_interacted_slot:-1}',
    ('minecraft:chiseled_bookshelf', 5136): '{Items:[],components:{},id:"minecraft:chiseled_bookshelf",last_interacted_slot:-1}',
    ('minecraft:chiseled_bookshelf', 5141): '{Items:[],components:{},id:"minecraft:chiseled_bookshelf",last_interacted_slot:-1}',
    ('minecraft:comparator', 4903): '{OutputSignal:0,components:{},id:"minecraft:comparator"}',
    ('minecraft:comparator', 5023): '{OutputSignal:0,components:{},id:"minecraft:comparator"}',
    ('minecraft:comparator', 5136): '{OutputSignal:0,components:{},id:"minecraft:comparator"}',
    ('minecraft:comparator', 5141): '{OutputSignal:0,components:{},id:"minecraft:comparator"}',
    ('minecraft:crafter', 4903): '{Items:[],components:{},crafting_ticks_remaining:0,disabled_slots:[I;],id:"minecraft:crafter",triggered:0}',
    ('minecraft:crafter', 5023): '{Items:[],components:{},crafting_ticks_remaining:0,disabled_slots:[I;],id:"minecraft:crafter",triggered:0}',
    ('minecraft:crafter', 5136): '{Items:[],components:{},crafting_ticks_remaining:0,disabled_slots:[I;],id:"minecraft:crafter",triggered:0}',
    ('minecraft:crafter', 5141): '{Items:[],components:{},crafting_ticks_remaining:0,disabled_slots:[I;],id:"minecraft:crafter",triggered:0}',
    ('minecraft:daylight_detector', 4903): '{components:{},id:"minecraft:daylight_detector"}',
    ('minecraft:daylight_detector', 5023): '{components:{},id:"minecraft:daylight_detector"}',
    ('minecraft:daylight_detector', 5136): '{components:{},id:"minecraft:daylight_detector"}',
    ('minecraft:daylight_detector', 5141): '{components:{},id:"minecraft:daylight_detector"}',
    ('minecraft:dispenser', 4903): '{Items:[],components:{},id:"minecraft:dispenser"}',
    ('minecraft:dispenser', 5023): '{Items:[],components:{},id:"minecraft:dispenser"}',
    ('minecraft:dispenser', 5136): '{Items:[],components:{},id:"minecraft:dispenser"}',
    ('minecraft:dispenser', 5141): '{Items:[],components:{},id:"minecraft:dispenser"}',
    ('minecraft:dropper', 4903): '{Items:[],components:{},id:"minecraft:dropper"}',
    ('minecraft:dropper', 5023): '{Items:[],components:{},id:"minecraft:dropper"}',
    ('minecraft:dropper', 5136): '{Items:[],components:{},id:"minecraft:dropper"}',
    ('minecraft:dropper', 5141): '{Items:[],components:{},id:"minecraft:dropper"}',
    ('minecraft:furnace', 4903): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0s,cooking_total_time:0s,id:"minecraft:furnace",lit_time_remaining:0s,lit_total_time:0s}',
    ('minecraft:furnace', 5023): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:furnace",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:furnace', 5136): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:furnace",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:furnace', 5141): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:furnace",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:hopper', 4903): '{Items:[],TransferCooldown:-1,components:{},id:"minecraft:hopper"}',
    ('minecraft:hopper', 5023): '{Items:[],TransferCooldown:-1,components:{},id:"minecraft:hopper"}',
    ('minecraft:hopper', 5136): '{Items:[],TransferCooldown:-1,components:{},id:"minecraft:hopper"}',
    ('minecraft:hopper', 5141): '{Items:[],TransferCooldown:-1,components:{},id:"minecraft:hopper"}',
    ('minecraft:lectern', 4903): '{components:{},id:"minecraft:lectern"}',
    ('minecraft:lectern', 5023): '{components:{},id:"minecraft:lectern"}',
    ('minecraft:lectern', 5136): '{components:{},id:"minecraft:lectern"}',
    ('minecraft:lectern', 5141): '{components:{},id:"minecraft:lectern"}',
    ('minecraft:skull', 4903): '{components:{},id:"minecraft:skull"}',
    ('minecraft:skull', 5023): '{components:{},id:"minecraft:skull"}',
    ('minecraft:skull', 5136): '{components:{},id:"minecraft:skull"}',
    ('minecraft:skull', 5141): '{components:{},id:"minecraft:skull"}',
    ('minecraft:smoker', 4903): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0s,cooking_total_time:0s,id:"minecraft:smoker",lit_time_remaining:0s,lit_total_time:0s}',
    ('minecraft:smoker', 5023): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:smoker",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:smoker', 5136): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:smoker",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:smoker', 5141): '{Items:[],RecipesUsed:{},components:{},cooking_time_spent:0,cooking_total_time:0,id:"minecraft:smoker",lit_time_remaining:0,lit_total_time:0,speed_multiplier:1.0f}',
    ('minecraft:trapped_chest', 4903): '{Items:[],components:{},id:"minecraft:trapped_chest"}',
    ('minecraft:trapped_chest', 5023): '{Items:[],components:{},id:"minecraft:trapped_chest"}',
    ('minecraft:trapped_chest', 5136): '{Items:[],components:{},id:"minecraft:trapped_chest"}',
    ('minecraft:trapped_chest', 5141): '{Items:[],components:{},id:"minecraft:trapped_chest"}',
}
#: ``{(kind, DataVersion): SNBT}``: a block entity the game made fresh, only
#: where it saves otherwise than the one it read.
_FRESH: dict = {
    ('minecraft:brewing_stand', 5023): '{BrewTime:0,Fuel:0,Items:[],components:{},id:"minecraft:brewing_stand",speed_multiplier:1.0f,total_brew_time:0,total_fuel:0}',
    ('minecraft:brewing_stand', 5136): '{BrewTime:0,Fuel:0,Items:[],components:{},id:"minecraft:brewing_stand",speed_multiplier:1.0f,total_brew_time:0,total_fuel:0}',
    ('minecraft:brewing_stand', 5141): '{BrewTime:0,Fuel:0,Items:[],components:{},id:"minecraft:brewing_stand",speed_multiplier:1.0f,total_brew_time:0,total_fuel:0}',
}
#: ``{(kind, DataVersion): bool}``, for every older DataVersion: whether the
#: newest game's fixer turned every case of the kind into its own.
_CARRIED: dict = {
    ('minecraft:barrel', 4903): True,
    ('minecraft:barrel', 5023): True,
    ('minecraft:barrel', 5136): True,
    ('minecraft:beehive', 4903): True,
    ('minecraft:beehive', 5023): True,
    ('minecraft:beehive', 5136): True,
    ('minecraft:bell', 4903): True,
    ('minecraft:bell', 5023): True,
    ('minecraft:bell', 5136): True,
    ('minecraft:blast_furnace', 4903): True,
    ('minecraft:blast_furnace', 5023): True,
    ('minecraft:blast_furnace', 5136): True,
    ('minecraft:brewing_stand', 4903): True,
    ('minecraft:brewing_stand', 5023): True,
    ('minecraft:brewing_stand', 5136): True,
    ('minecraft:chest', 4903): True,
    ('minecraft:chest', 5023): True,
    ('minecraft:chest', 5136): True,
    ('minecraft:chiseled_bookshelf', 4903): True,
    ('minecraft:chiseled_bookshelf', 5023): True,
    ('minecraft:chiseled_bookshelf', 5136): True,
    ('minecraft:comparator', 4903): True,
    ('minecraft:comparator', 5023): True,
    ('minecraft:comparator', 5136): True,
    ('minecraft:crafter', 4903): True,
    ('minecraft:crafter', 5023): True,
    ('minecraft:crafter', 5136): True,
    ('minecraft:daylight_detector', 4903): True,
    ('minecraft:daylight_detector', 5023): True,
    ('minecraft:daylight_detector', 5136): True,
    ('minecraft:dispenser', 4903): True,
    ('minecraft:dispenser', 5023): True,
    ('minecraft:dispenser', 5136): True,
    ('minecraft:dropper', 4903): True,
    ('minecraft:dropper', 5023): True,
    ('minecraft:dropper', 5136): True,
    ('minecraft:furnace', 4903): True,
    ('minecraft:furnace', 5023): True,
    ('minecraft:furnace', 5136): True,
    ('minecraft:hopper', 4903): True,
    ('minecraft:hopper', 5023): True,
    ('minecraft:hopper', 5136): True,
    ('minecraft:lectern', 4903): True,
    ('minecraft:lectern', 5023): True,
    ('minecraft:lectern', 5136): True,
    ('minecraft:skull', 4903): True,
    ('minecraft:skull', 5023): True,
    ('minecraft:skull', 5136): True,
    ('minecraft:smoker', 4903): True,
    ('minecraft:smoker', 5023): True,
    ('minecraft:smoker', 5136): True,
    ('minecraft:trapped_chest', 4903): True,
    ('minecraft:trapped_chest', 5023): True,
    ('minecraft:trapped_chest', 5136): True,
}
#: ``{(kind, DataVersion): SNBT}``: the game's own save of an empty entity
#: of ``kind``, less the keys its placement writes and the intent every
#: value of its kind writes (a painting's ``variant``).
_ENTITY_EMPTY: dict = {
    ('minecraft:chest_minecart', 5141): '{Air:300s,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,Items:[],Motion:[0.0d,0.0d,0.0d],PortalCooldown:0,Rotation:[0.0f,0.0f],fall_distance:0.0d,id:"minecraft:chest_minecart"}',
    ('minecraft:chicken', 5141): '{AbsorptionAmount:0.0f,AgeLocked:0b,Air:300s,Brain:{memories:{}},DeathTime:0s,FallFlying:0b,Fire:0s,ForcedAge:0,Health:4.0f,HurtTime:0s,InLove:0,Invulnerable:0b,IsChickenJockey:0b,LeftHanded:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,attributes:[],current_impulse_context_reset_grace_time:0,fall_distance:0.0d,id:"minecraft:chicken",sound_variant:"minecraft:classic"}',
    ('minecraft:cow', 5141): '{AbsorptionAmount:0.0f,AgeLocked:0b,Air:300s,Brain:{memories:{}},DeathTime:0s,FallFlying:0b,Fire:0s,ForcedAge:0,Health:10.0f,HurtTime:0s,InLove:0,Invulnerable:0b,LeftHanded:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,attributes:[],current_impulse_context_reset_grace_time:0,fall_distance:0.0d,id:"minecraft:cow",sound_variant:"minecraft:classic"}',
    ('minecraft:glow_item_frame', 5141): '{Air:300s,Fire:0s,Fixed:0b,Invisible:0b,Invulnerable:0b,ItemDropChance:1.0f,ItemRotation:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PortalCooldown:0,fall_distance:0.0d,id:"minecraft:glow_item_frame"}',
    ('minecraft:hopper_minecart', 5141): '{Air:300s,Enabled:1b,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,Items:[],Motion:[0.0d,0.0d,0.0d],PortalCooldown:0,Rotation:[0.0f,0.0f],fall_distance:0.0d,id:"minecraft:hopper_minecart"}',
    ('minecraft:item_frame', 5141): '{Air:300s,Fire:0s,Fixed:0b,Invisible:0b,Invulnerable:0b,ItemDropChance:1.0f,ItemRotation:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PortalCooldown:0,fall_distance:0.0d,id:"minecraft:item_frame"}',
    ('minecraft:minecart', 5141): '{Air:300s,Fire:0s,FlippedRotation:0b,HasTicked:0b,Invulnerable:0b,Motion:[0.0d,0.0d,0.0d],PortalCooldown:0,Rotation:[0.0f,0.0f],fall_distance:0.0d,id:"minecraft:minecart"}',
    ('minecraft:painting', 5141): '{Air:300s,Fire:0s,Invulnerable:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PortalCooldown:0,fall_distance:0.0d,id:"minecraft:painting"}',
    ('minecraft:sheep', 5141): '{AbsorptionAmount:0.0f,AgeLocked:0b,Air:300s,Brain:{memories:{}},DeathTime:0s,FallFlying:0b,Fire:0s,ForcedAge:0,Health:8.0f,HurtTime:0s,InLove:0,Invulnerable:0b,LeftHanded:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,attributes:[],current_impulse_context_reset_grace_time:0,fall_distance:0.0d,id:"minecraft:sheep"}',
    ('minecraft:villager', 5141): '{AbsorptionAmount:0.0f,Age:0,AgeLocked:0b,Air:300s,Brain:{memories:{}},DeathTime:0s,FallFlying:0b,Fire:0s,FoodLevel:0b,ForcedAge:0,Gossips:[],Health:20.0f,HurtTime:0s,Inventory:[],Invulnerable:0b,LastGossipDecay:0L,LastRestock:0L,LeftHanded:0b,Motion:[0.0d,0.0d,0.0d],OnGround:0b,PersistenceRequired:0b,PortalCooldown:0,RestocksToday:0,VillagerDataFinalized:1b,Xp:0,attributes:[],current_impulse_context_reset_grace_time:0,fall_distance:0.0d,id:"minecraft:villager"}',
}
#: ``{kind: slots}``: an entity's container size, None for one that is none.
_ENTITY_SLOTS: dict = {
    'minecraft:chest_minecart': 27,
    'minecraft:chicken': None,
    'minecraft:cow': None,
    'minecraft:glow_item_frame': None,
    'minecraft:hopper_minecart': 5,
    'minecraft:item_frame': None,
    'minecraft:minecart': None,
    'minecraft:painting': None,
    'minecraft:sheep': None,
    'minecraft:villager': None,
}


@lru_cache(maxsize=None)
def _parsed(text: str):
    """The tag ``text`` spells, parsed once a process."""
    return parse_snbt(text)


def _copied(tag):
    """A copy of ``tag`` that shares nothing a caller can change: every
    compound, list and array made anew, each scalar (immutable) as it is."""
    if isinstance(tag, TagCompound):
        return TagCompound((key, _copied(value)) for key, value in tag.items())
    if isinstance(tag, TagList):
        return TagList([_copied(item) for item in tag], tag.element_type)
    if isinstance(tag, (TagByteArray, TagIntArray, TagLongArray)):
        return type(tag)(tag)
    return tag


def _template(table: dict, key: tuple):
    """A fresh copy of the template ``table`` holds at ``key``, or None."""
    text = table.get(key)
    return None if text is None else _copied(_parsed(text))


def empty(kind: str, data_version: int):
    """The game's own empty block entity of ``kind`` at ``data_version``,
    less ``x``, ``y`` and ``z``, as a fresh ``TagCompound``; None where
    none was read."""
    return _template(_EMPTY, (kind, data_version))


def fresh(kind: str, data_version: int):
    """A block entity of ``kind`` the game made fresh at ``data_version``,
    as a fresh ``TagCompound``, only where it saves otherwise than the one
    it read; None elsewhere."""
    return _template(_FRESH, (kind, data_version))


def container_slots(kind: str) -> int | None:
    """How many slots a block entity of ``kind`` has; None for one that is
    no container, and for a kind not read."""
    return _SLOTS.get(kind)


def carried(kind: str, data_version: int) -> bool:
    """Whether the newest game reads ``kind``'s cases at ``data_version`` as
    its own: True at :data:`NEWEST` for a kind read there, and at an older
    DataVersion where its fixer turned every case of the kind into the
    newest game's; False for anything not read."""
    if NEWEST is not None and data_version == NEWEST:
        return (kind, data_version) in _EMPTY
    return bool(_CARRIED.get((kind, data_version), False))


def entity_empty(kind: str, data_version: int):
    """The game's own empty entity of ``kind`` at ``data_version``, less the
    keys its placement writes and the intent every value of its kind
    writes (a painting's ``variant``), as a fresh ``TagCompound``; None
    where none was read."""
    return _template(_ENTITY_EMPTY, (kind, data_version))


def entity_slots(kind: str) -> int | None:
    """How many slots an entity of ``kind`` has; None for one that is no
    container, and for a kind not read."""
    return _ENTITY_SLOTS.get(kind)
